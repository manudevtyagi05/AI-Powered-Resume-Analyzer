from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_powered_resume_analyzer.app.models import AnalysisArtifact, AnalysisReport, Resume



def test_create_analysis_runs_full_pipeline_persists_report_and_artifacts(
    client: TestClient,
    db_session: Session,
) -> None:
    upload_response = client.post(
        "/api/v1/resumes",
        files={
            "file": (
                "resume.txt",
                b"""Jane Doe
jane.doe@example.com | +1 (555) 123-4567

Professional Summary
Backend engineer with 5+ years of experience building Python APIs and deployment workflows.

Skills
Python, FastAPI, SQLAlchemy

Experience
Senior Software Engineer, Example Corp

Education
B.Tech in Computer Science, ABC University
""",
                "text/plain",
            )
        },
    )
    resume_id = upload_response.json()["id"]

    response = client.post(
        "/api/v1/analyses",
        json={
            "resume_id": resume_id,
            "job_description_text": "Python FastAPI AWS Docker backend APIs",
        },
    )

    assert response.status_code == 201

    payload = response.json()
    report_payload = payload["report"]
    assert payload["resume_id"] == resume_id
    assert payload["report_type"] == "full_analysis"
    assert payload["processing_status"] == "analysis_completed"
    assert payload["error_message"] is None
    assert payload["file_name"] == "resume.txt"
    assert payload["score"] > 0.0
    assert payload["ats"]["score"] == payload["score_breakdown"]["ats_compatibility"]
    assert payload["job_match"]["overall_score"] > 0.0
    assert payload["job_match"]["matched_skills"] == ["Python", "FastAPI"]
    assert payload["job_match"]["missing_skills"] == ["AWS", "Docker"]
    assert report_payload["score"] == payload["score"]
    assert report_payload["breakdown"] == payload["score_breakdown"]
    assert report_payload["matched_skills"] == ["Python", "FastAPI"]
    assert report_payload["missing_skills"] == ["AWS", "Docker"]
    assert any("Matched role-relevant skills" in item for item in report_payload["strengths"])
    assert any("Missing target skills" in item for item in report_payload["weaknesses"])
    assert any(
        suggestion["code"] == "add_relevant_skills"
        for suggestion in report_payload["suggestions"]
    )
    assert payload["improvement_suggestions"] == report_payload["suggestions"]
    assert [artifact["stage"] for artifact in payload["artifacts"]] == [
        "profile_extraction",
        "job_matching",
        "suggestion_generation",
    ]

    report = db_session.execute(select(AnalysisReport)).scalar_one()
    artifacts = db_session.execute(
        select(AnalysisArtifact)
        .where(AnalysisArtifact.resume_id == resume_id)
        .order_by(AnalysisArtifact.created_at)
    ).scalars().all()
    assert report.resume_id == resume_id
    assert report.report_type == "full_analysis"
    assert report.processing_status == "analysis_completed"
    assert report.error_message is None
    assert report.job_description == "Python FastAPI AWS Docker backend APIs"
    assert report.ats_analysis["score"] == payload["ats"]["score"]
    assert report.job_match["matched_skills"] == ["Python", "FastAPI"]
    assert report.improvement_suggestions[0]["code"] == payload["improvement_suggestions"][0]["code"]
    assert [artifact.stage for artifact in artifacts] == [
        "profile_extraction",
        "job_matching",
        "suggestion_generation",
    ]
    assert artifacts[0].analysis_report_id is None
    assert artifacts[1].analysis_report_id == report.id
    assert artifacts[2].analysis_report_id == report.id



def test_get_analysis_returns_stored_report_and_artifacts(client: TestClient) -> None:
    upload_response = client.post(
        "/api/v1/resumes",
        files={
            "file": (
                "resume.txt",
                b"""Jane Doe
jane.doe@example.com | +1 (555) 123-4567

Professional Summary
Backend engineer with 5+ years of experience building Python APIs and deployment workflows.

Skills
Python, FastAPI, SQLAlchemy

Experience
Senior Software Engineer, Example Corp

Education
B.Tech in Computer Science, ABC University
""",
                "text/plain",
            )
        },
    )
    resume_id = upload_response.json()["id"]

    create_response = client.post(
        "/api/v1/analyses",
        json={
            "resume_id": resume_id,
            "job_description_text": "Python FastAPI AWS Docker backend APIs",
        },
    )
    analysis_id = create_response.json()["id"]

    response = client.get(f"/api/v1/analyses/{analysis_id}")

    assert response.status_code == 200

    payload = response.json()
    report_payload = payload["report"]
    assert payload["id"] == analysis_id
    assert payload["resume_id"] == resume_id
    assert payload["report_type"] == "full_analysis"
    assert payload["processing_status"] == "analysis_completed"
    assert payload["error_message"] is None
    assert payload["job_description_text"] == "Python FastAPI AWS Docker backend APIs"
    assert payload["file_name"] == "resume.txt"
    assert payload["candidate_name"] == "Jane Doe"
    assert payload["score"] > 0.0
    assert payload["score_breakdown"]["ats_compatibility"] == payload["ats"]["score"]
    assert payload["job_match"]["matched_skills"] == ["Python", "FastAPI"]
    assert payload["job_match"]["missing_skills"] == ["AWS", "Docker"]
    assert payload["matched_keywords"] == ["Python", "FastAPI"]
    assert payload["missing_keywords"] == ["AWS", "Docker"]
    assert report_payload["score"] == payload["score"]
    assert report_payload["breakdown"] == payload["score_breakdown"]
    assert report_payload["matched_skills"] == ["Python", "FastAPI"]
    assert report_payload["missing_skills"] == ["AWS", "Docker"]
    assert any("Matched role-relevant skills" in item for item in report_payload["strengths"])
    assert any("Missing target skills" in item for item in report_payload["weaknesses"])
    assert any(
        suggestion["code"] == "add_relevant_skills"
        for suggestion in report_payload["suggestions"]
    )
    assert payload["improvement_suggestions"] == report_payload["suggestions"]
    assert [artifact["stage"] for artifact in payload["artifacts"]] == [
        "profile_extraction",
        "job_matching",
        "suggestion_generation",
    ]



def test_get_analysis_rejects_non_positive_ids(client: TestClient) -> None:
    response = client.get("/api/v1/analyses/0")

    assert response.status_code == 422
    payload = response.json()
    assert payload["detail"] == "Invalid request."
    assert payload["errors"][0]["field"] == "path.analysis_id"
    assert "greater than 0" in payload["errors"][0]["message"]



def test_get_analysis_returns_not_found_for_unknown_analysis(client: TestClient) -> None:
    response = client.get("/api/v1/analyses/9999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Analysis not found."



def test_create_analysis_rejects_non_positive_resume_id(client: TestClient) -> None:
    response = client.post(
        "/api/v1/analyses",
        json={"resume_id": 0, "job_description_text": "Python FastAPI"},
    )

    assert response.status_code == 422
    payload = response.json()
    assert payload["detail"] == "Invalid request."
    assert payload["errors"][0]["field"] == "body.resume_id"
    assert "greater than 0" in payload["errors"][0]["message"]



def test_create_analysis_returns_not_found_for_unknown_resume(client: TestClient) -> None:
    response = client.post(
        "/api/v1/analyses",
        json={"resume_id": 9999, "job_description_text": "Python FastAPI"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Resume not found."



def test_create_analysis_persists_failed_status_for_unreadable_resume(
    client: TestClient,
    db_session: Session,
) -> None:
    record = Resume(
        file_name="resume.txt",
        stored_file_path="uploads/resume.txt",
        content_type="text/plain",
        file_size_bytes=12,
        raw_extracted_text="",
        extracted_text="",
        extraction_error="No readable text could be extracted from the uploaded resume.",
        processing_status="extraction_failed",
    )
    db_session.add(record)
    db_session.commit()
    db_session.refresh(record)

    response = client.post(
        "/api/v1/analyses",
        json={"resume_id": record.id},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Resume text is not available for analysis."

    failed_report = db_session.execute(
        select(AnalysisReport).where(AnalysisReport.resume_id == record.id)
    ).scalar_one()
    assert failed_report.processing_status == "analysis_failed"
    assert failed_report.error_message == "Resume text is not available for analysis."
    assert failed_report.score == 0.0



def test_create_analysis_logs_pipeline_stages(client: TestClient, caplog) -> None:
    upload_response = client.post(
        "/api/v1/resumes",
        files={"file": ("resume.txt", b"Jane Doe\nPython FastAPI", "text/plain")},
    )
    resume_id = upload_response.json()["id"]

    with caplog.at_level("INFO"):
        response = client.post(
            "/api/v1/analyses",
            json={"resume_id": resume_id, "job_description_text": "Python FastAPI"},
        )

    assert response.status_code == 201
    messages = "\n".join(caplog.messages)
    assert "persisted analysis requested" in messages
    assert "persisted analysis started" in messages
    assert "persisted analysis completed" in messages
