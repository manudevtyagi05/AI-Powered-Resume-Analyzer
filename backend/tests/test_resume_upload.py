from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_powered_resume_analyzer.app.models import Resume



def test_upload_resume_saves_file_and_structured_profile(
    client: TestClient,
    db_session: Session,
    upload_dir: Path,
) -> None:
    file_content = b"""Jane Doe
jane.doe@example.com | +1 (555) 123-4567

Professional Summary
Backend engineer with 5+ years of experience building Python APIs.

Skills
Python, FastAPI, SQLAlchemy

Projects
Resume Analyzer Platform
"""

    response = client.post(
        "/api/v1/resumes",
        files={"file": ("resume.txt", file_content, "text/plain")},
    )

    assert response.status_code == 201

    payload = response.json()
    stored_file_path = Path(payload["stored_file_path"])

    assert payload["file_name"] == "resume.txt"
    assert payload["content_type"] == "text/plain"
    assert payload["file_size_bytes"] == len(file_content)
    assert payload["processing_status"] == "text_extracted"
    assert stored_file_path.exists()
    assert upload_dir == stored_file_path.parent
    assert stored_file_path.read_bytes() == file_content

    record = db_session.execute(select(Resume)).scalar_one()
    assert record.file_name == "resume.txt"
    assert record.stored_file_path == stored_file_path.as_posix()
    assert record.file_size_bytes == len(file_content)
    assert record.processing_status == "text_extracted"
    assert record.extracted_text.startswith("Jane Doe\njane.doe@example.com")
    assert record.extraction_error is None
    assert record.profile is not None
    assert record.profile.candidate_name == "Jane Doe"
    assert record.profile.email == "jane.doe@example.com"
    assert record.profile.skills == ["Python", "FastAPI", "SQLAlchemy"]
    assert record.profile.projects == ["Resume Analyzer Platform"]
    assert record.profile.experience_years == 5.0
    assert len(record.artifacts) == 1
    assert record.artifacts[0].stage == "profile_extraction"
    assert record.artifacts[0].provider == "rule_based_profile_extractor"



def test_upload_resume_persists_extraction_failures_for_observability(
    client: TestClient,
    db_session: Session,
) -> None:
    response = client.post(
        "/api/v1/resumes",
        files={"file": ("resume.pdf", b"not a real pdf", "application/pdf")},
    )

    assert response.status_code == 400
    assert "Failed to extract text" in response.json()["detail"]

    record = db_session.execute(select(Resume).where(Resume.file_name == "resume.pdf")).scalar_one()
    assert record.processing_status == "extraction_failed"
    assert record.raw_extracted_text == ""
    assert record.extracted_text == ""
    assert record.extraction_error is not None
    assert record.profile is None
    assert record.artifacts == []
    assert Path(record.stored_file_path).exists()



def test_upload_resume_persists_empty_extraction_failures(
    client: TestClient,
    db_session: Session,
) -> None:
    response = client.post(
        "/api/v1/resumes",
        files={"file": ("resume.txt", b" \n\t \r\n", "text/plain")},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "No readable text could be extracted from the uploaded resume."

    record = db_session.execute(select(Resume).where(Resume.file_name == "resume.txt")).scalar_one()
    assert record.processing_status == "extraction_failed"
    assert record.raw_extracted_text == " \n\t \r\n"
    assert record.extracted_text == ""
    assert record.extraction_error == "No readable text could be extracted from the uploaded resume."
    assert record.artifacts == []



def test_upload_resume_rejects_unsupported_files(client: TestClient) -> None:
    response = client.post(
        "/api/v1/resumes",
        files={"file": ("resume.exe", b"Jane Doe", "application/octet-stream")},
    )

    assert response.status_code == 400
    assert "Allowed types" in response.json()["detail"]



def test_upload_resume_logs_pipeline_stages(client: TestClient, caplog) -> None:
    with caplog.at_level("INFO"):
        response = client.post(
            "/api/v1/resumes",
            files={"file": ("resume.txt", b"Jane Doe\nPython FastAPI", "text/plain")},
        )

    assert response.status_code == 201
    messages = "\n".join(caplog.messages)
    assert "resume upload accepted" in messages
    assert "resume record created" in messages
    assert "resume extraction started" in messages
    assert "resume extraction completed" in messages
    assert "resume upload completed" in messages
