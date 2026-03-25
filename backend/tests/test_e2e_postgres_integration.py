from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_powered_resume_analyzer.app.models import AnalysisArtifact, AnalysisReport, Resume


pytestmark = pytest.mark.integration


SUCCESS_RESUME = b"""JANE DOE
jane.doe@example.com | +1 (555) 123-4567 | linkedin.com/in/janedoe

Professional Summary
Backend engineer with 5+ years of experience building Python APIs and AWS services.

Skills
Python, FastAPI, SQLAlchemy
AWS | Docker | Git

Education
B.Tech in Computer Science, ABC University, 2020

Experience
Senior Software Engineer, Example Corp, 2022-Present
Software Engineer, Startup Inc, 2020-2022

Projects
Resume Analyzer Platform
Skill Matching API

Certifications
AWS Certified Developer - Associate
"""



def test_postgres_e2e_workflow_persists_upload_profile_analysis_and_artifacts(
    postgres_client: TestClient,
    postgres_db_session: Session,
    postgres_upload_dir: Path,
) -> None:
    assert postgres_db_session.bind is not None
    assert postgres_db_session.bind.dialect.name == "postgresql"

    upload_response = postgres_client.post(
        "/api/v1/resumes",
        files={"file": ("integration-resume.txt", SUCCESS_RESUME, "text/plain")},
    )

    assert upload_response.status_code == 201
    upload_payload = upload_response.json()
    resume_id = upload_payload["id"]
    stored_file_path = Path(upload_payload["stored_file_path"])

    assert upload_payload["processing_status"] == "text_extracted"
    assert stored_file_path.exists()
    assert stored_file_path.parent == postgres_upload_dir
    assert stored_file_path.read_bytes() == SUCCESS_RESUME

    details_response = postgres_client.get(f"/api/v1/resumes/{resume_id}")

    assert details_response.status_code == 200
    details_payload = details_response.json()
    assert details_payload["id"] == resume_id
    assert details_payload["extraction"]["processing_status"] == "text_extracted"
    assert details_payload["profile"]["candidate_name"] == "Jane Doe"
    assert details_payload["profile"]["email"] == "jane.doe@example.com"
    assert details_payload["profile"]["skills"] == [
        "Python",
        "FastAPI",
        "SQLAlchemy",
        "AWS",
        "Docker",
        "Git",
    ]
    assert details_payload["profile"]["experience_years"] == 5.0
    assert [artifact["stage"] for artifact in details_payload["artifacts"]] == ["profile_extraction"]

    analysis_response = postgres_client.post(
        "/api/v1/analyses",
        json={
            "resume_id": resume_id,
            "job_description_text": "Python FastAPI SQLAlchemy AWS Docker 5+ years bachelor's degree",
        },
    )

    assert analysis_response.status_code == 201
    analysis_payload = analysis_response.json()
    analysis_id = analysis_payload["id"]

    assert analysis_payload["resume_id"] == resume_id
    assert analysis_payload["processing_status"] == "analysis_completed"
    assert analysis_payload["error_message"] is None
    assert analysis_payload["score"] > 0.0
    assert analysis_payload["candidate_name"] == "Jane Doe"
    assert analysis_payload["ats"]["score"] == analysis_payload["score_breakdown"]["ats_compatibility"]
    assert analysis_payload["job_match"] is not None
    assert analysis_payload["job_match"]["overall_score"] > 0.0
    assert analysis_payload["job_match"]["matched_skills"] == [
        "Python",
        "FastAPI",
        "SQLAlchemy",
        "AWS",
        "Docker",
    ]
    assert analysis_payload["job_match"]["missing_skills"] == []
    assert analysis_payload["report"]["score"] == analysis_payload["score"]
    assert analysis_payload["report"]["breakdown"] == analysis_payload["score_breakdown"]
    assert [artifact["stage"] for artifact in analysis_payload["artifacts"]] == [
        "profile_extraction",
        "job_matching",
        "suggestion_generation",
    ]

    fetch_response = postgres_client.get(f"/api/v1/analyses/{analysis_id}")

    assert fetch_response.status_code == 200
    fetched_payload = fetch_response.json()
    assert fetched_payload["id"] == analysis_id
    assert fetched_payload["resume_id"] == resume_id
    assert fetched_payload["processing_status"] == "analysis_completed"
    assert fetched_payload["candidate_name"] == "Jane Doe"
    assert fetched_payload["job_match"] == analysis_payload["job_match"]
    assert fetched_payload["report"] == analysis_payload["report"]
    assert fetched_payload["improvement_suggestions"] == analysis_payload["improvement_suggestions"]
    assert fetched_payload["artifacts"] == analysis_payload["artifacts"]

    stored_resume = postgres_db_session.execute(
        select(Resume).where(Resume.id == resume_id)
    ).scalar_one()
    stored_report = postgres_db_session.execute(
        select(AnalysisReport).where(AnalysisReport.id == analysis_id)
    ).scalar_one()
    stored_artifacts = postgres_db_session.execute(
        select(AnalysisArtifact)
        .where(AnalysisArtifact.resume_id == resume_id)
        .order_by(AnalysisArtifact.created_at)
    ).scalars().all()

    assert stored_resume.processing_status == "text_extracted"
    assert stored_resume.stored_file_path == stored_file_path.as_posix()
    assert stored_resume.profile is not None
    assert stored_resume.profile.candidate_name == "Jane Doe"
    assert stored_resume.profile.skills == [
        "Python",
        "FastAPI",
        "SQLAlchemy",
        "AWS",
        "Docker",
        "Git",
    ]
    assert stored_report.resume_id == resume_id
    assert stored_report.processing_status == "analysis_completed"
    assert stored_report.error_message is None
    assert stored_report.score == analysis_payload["score"]
    assert stored_report.ats_analysis["score"] == analysis_payload["ats"]["score"]
    assert stored_report.job_match == analysis_payload["job_match"]
    assert stored_report.improvement_suggestions == analysis_payload["improvement_suggestions"]
    assert [artifact.stage for artifact in stored_artifacts] == [
        "profile_extraction",
        "job_matching",
        "suggestion_generation",
    ]



def test_postgres_e2e_persists_failed_upload_and_failed_analysis_report(
    postgres_client: TestClient,
    postgres_db_session: Session,
) -> None:
    upload_response = postgres_client.post(
        "/api/v1/resumes",
        files={"file": ("broken-resume.pdf", b"not a real pdf", "application/pdf")},
    )

    assert upload_response.status_code == 400
    assert "Failed to extract text" in upload_response.json()["detail"]

    failed_resume = postgres_db_session.execute(
        select(Resume).where(Resume.file_name == "broken-resume.pdf")
    ).scalar_one()
    assert failed_resume.processing_status == "extraction_failed"
    assert failed_resume.extraction_error is not None
    assert failed_resume.profile is None

    details_response = postgres_client.get(f"/api/v1/resumes/{failed_resume.id}")

    assert details_response.status_code == 200
    details_payload = details_response.json()
    assert details_payload["extraction"]["processing_status"] == "extraction_failed"
    assert details_payload["profile"] is None
    assert details_payload["artifacts"] == []

    analysis_response = postgres_client.post(
        "/api/v1/analyses",
        json={"resume_id": failed_resume.id},
    )

    assert analysis_response.status_code == 400
    assert analysis_response.json()["detail"] == "Resume text is not available for analysis."

    failed_report = postgres_db_session.execute(
        select(AnalysisReport).where(AnalysisReport.resume_id == failed_resume.id)
    ).scalar_one()
    assert failed_report.processing_status == "analysis_failed"
    assert failed_report.error_message == "Resume text is not available for analysis."
    assert failed_report.score == 0.0
