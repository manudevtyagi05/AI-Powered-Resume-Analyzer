from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from ai_powered_resume_analyzer.app.models import Resume



def test_get_resume_details_returns_metadata_extraction_state_profile_and_artifacts(client: TestClient) -> None:
    upload_response = client.post(
        "/api/v1/resumes",
        files={
            "file": (
                "resume.txt",
                b"""Jane Doe
jane.doe@example.com | +1 (555) 123-4567

Skills
Python, FastAPI, SQLAlchemy

Projects
Resume Analyzer Platform
""",
                "text/plain",
            )
        },
    )
    resume_id = upload_response.json()["id"]

    response = client.get(f"/api/v1/resumes/{resume_id}")

    assert response.status_code == 200
    payload = response.json()
    assert payload["id"] == resume_id
    assert payload["file_name"] == "resume.txt"
    assert payload["content_type"] == "text/plain"
    assert payload["file_size_bytes"] > 0
    assert payload["extraction"]["processing_status"] == "text_extracted"
    assert payload["extraction"]["raw_text_available"] is True
    assert payload["extraction"]["cleaned_text_available"] is True
    assert payload["extraction"]["extraction_error"] is None
    assert payload["extraction"]["extracted_text_preview"].startswith("Jane Doe")
    assert payload["profile"]["candidate_name"] == "Jane Doe"
    assert payload["profile"]["email"] == "jane.doe@example.com"
    assert payload["profile"]["skills"] == ["Python", "FastAPI", "SQLAlchemy"]
    assert payload["profile"]["projects"] == ["Resume Analyzer Platform"]
    assert [artifact["stage"] for artifact in payload["artifacts"]] == ["profile_extraction"]
    assert payload["artifacts"][0]["provider"] == "rule_based_profile_extractor"



def test_get_resume_details_shows_failed_extraction_state_for_existing_failed_record(
    client: TestClient,
    db_session: Session,
) -> None:
    record = Resume(
        file_name="resume.pdf",
        stored_file_path="uploads/resume.pdf",
        content_type="application/pdf",
        file_size_bytes=128,
        raw_extracted_text="",
        extracted_text="",
        extraction_error="Failed to extract text from the uploaded resume: broken pdf",
        processing_status="extraction_failed",
    )
    db_session.add(record)
    db_session.commit()
    db_session.refresh(record)

    response = client.get(f"/api/v1/resumes/{record.id}")

    assert response.status_code == 200
    payload = response.json()
    assert payload["extraction"]["processing_status"] == "extraction_failed"
    assert payload["extraction"]["raw_text_available"] is False
    assert payload["extraction"]["cleaned_text_available"] is False
    assert payload["extraction"]["extraction_error"] is not None
    assert payload["profile"] is None
    assert payload["artifacts"] == []



def test_get_resume_details_rejects_non_positive_ids(client: TestClient) -> None:
    response = client.get("/api/v1/resumes/0")

    assert response.status_code == 422
    payload = response.json()
    assert payload["detail"] == "Invalid request."
    assert payload["errors"][0]["field"] == "path.resume_id"
    assert "greater than 0" in payload["errors"][0]["message"]



def test_get_resume_details_returns_not_found_for_unknown_id(client: TestClient) -> None:
    response = client.get("/api/v1/resumes/9999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Resume not found."
