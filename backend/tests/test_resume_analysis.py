from fastapi.testclient import TestClient

from ai_powered_resume_analyzer.app.core.config import get_settings



def test_resume_analysis_extracts_structured_profile_data_and_artifacts(client: TestClient) -> None:
    resume_text = b"""Jane Doe
jane.doe@example.com | +1 (555) 123-4567

Professional Summary
Backend engineer with 5+ years of experience building Python APIs, improving deployment workflows, and shipping internal tools for distributed teams.

Skills
Python, FastAPI, SQLAlchemy

Experience
Senior Software Engineer, Example Corp

Education
B.Tech in Computer Science, ABC University
"""

    response = client.post(
        "/api/v1/resumes/analyze",
        files={"file": ("resume.txt", resume_text, "text/plain")},
        data={"job_description_text": "Python FastAPI SQLAlchemy testing"},
    )

    assert response.status_code == 200

    payload = response.json()
    report = payload["report"]
    suggestion_codes = {suggestion["code"] for suggestion in report["suggestions"]}

    assert payload["file_name"] == "resume.txt"
    assert payload["candidate_name"] == "Jane Doe"
    assert payload["processing_status"] == "analysis_completed"
    assert payload["error_message"] is None
    assert payload["score"] == 81.0
    assert payload["score_breakdown"] == {
        "skills": 40.0,
        "experience": 21.0,
        "projects": 0.0,
        "education": 10.0,
        "ats_compatibility": 10.0,
    }
    assert "Jane Doe scored 81.00/100" in payload["score_explanation"]
    assert payload["profile"]["email"] == "jane.doe@example.com"
    assert payload["profile"]["phone"] == "+1 (555) 123-4567"
    assert payload["profile"]["skills"] == ["Python", "FastAPI", "SQLAlchemy"]
    assert payload["profile"]["education"] == ["B.Tech in Computer Science, ABC University"]
    assert payload["profile"]["experience"] == ["Senior Software Engineer, Example Corp"]
    assert payload["profile"]["experience_years"] == 5.0
    assert payload["ats"]["score"] == 10.0
    assert payload["ats"]["warnings"] == []
    assert payload["ats"]["metrics"]["warning_count"] == 0
    assert payload["job_match"]["overall_score"] > 0.0
    assert payload["job_match"]["text_similarity_score"] > 0.0
    assert payload["job_match"]["matched_skills"] == ["Python", "FastAPI", "SQLAlchemy"]
    assert payload["job_match"]["missing_skills"] == []
    assert "Overall job match" in payload["job_match"]["explanation"]
    assert report["score"] == payload["score"]
    assert report["breakdown"] == payload["score_breakdown"]
    assert report["matched_skills"] == ["Python", "FastAPI", "SQLAlchemy"]
    assert report["missing_skills"] == []
    assert report["ats_warnings"] == []
    assert any("Matched role-relevant skills" in item for item in report["strengths"])
    assert any("ATS readability looks strong" in item for item in report["strengths"])
    assert any("Project evidence is missing" in item for item in report["weaknesses"])
    assert "add_measurable_achievements" in suggestion_codes
    assert "add_relevant_projects" in suggestion_codes
    assert payload["improvement_suggestions"] == report["suggestions"]
    assert [artifact["stage"] for artifact in payload["artifacts"]] == [
        "profile_extraction",
        "job_matching",
        "suggestion_generation",
    ]
    assert payload["artifacts"][1]["provider"] == "tfidf_skill_overlap_matcher"
    assert payload["artifacts"][2]["provider"] == "rule_based_suggestion_generator"



def test_resume_analysis_returns_ats_warnings_for_readability_risks(client: TestClient) -> None:
    resume_text = b"""PROFILE | CONTACT | LINKS
Python | SQL | AWS
Portfolio | GitHub | LinkedIn
"""

    response = client.post(
        "/api/v1/resumes/analyze",
        files={"file": ("resume.txt", resume_text, "text/plain")},
    )

    assert response.status_code == 200

    payload = response.json()
    report = payload["report"]
    ats_codes = {warning["code"] for warning in report["ats_warnings"]}
    suggestion_codes = {suggestion["code"] for suggestion in report["suggestions"]}
    artifact_by_stage = {artifact["stage"]: artifact for artifact in payload["artifacts"]}

    assert payload["processing_status"] == "analysis_completed"
    assert payload["error_message"] is None
    assert payload["ats"]["score"] == payload["score_breakdown"]["ats_compatibility"]
    assert payload["ats"]["score"] < 10.0
    assert payload["job_match"] is None
    assert report["score"] == payload["score"]
    assert report["breakdown"] == payload["score_breakdown"]
    assert report["matched_skills"] == []
    assert report["missing_skills"] == []
    assert "missing_email" in ats_codes
    assert "missing_phone" in ats_codes
    assert "missing_experience_section" in ats_codes
    assert "missing_education_section" in ats_codes
    assert "possible_multi_column_layout" in ats_codes
    assert any("ATS warning:" in item for item in report["weaknesses"])
    assert "complete_contact_details" in suggestion_codes
    assert "add_experience_section" in suggestion_codes
    assert "simplify_formatting" in suggestion_codes
    assert payload["improvement_suggestions"] == report["suggestions"]
    assert artifact_by_stage["job_matching"]["status"] == "skipped"
    assert artifact_by_stage["job_matching"]["artifact_metadata"]["reason"] == "job_description_missing"



def test_resume_analysis_rejects_empty_extraction_results(client: TestClient) -> None:
    response = client.post(
        "/api/v1/resumes/analyze",
        files={"file": ("resume.txt", b" \n\t \r\n", "text/plain")},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "No readable text could be extracted from the uploaded resume."



def test_resume_analysis_rejects_malformed_supported_files(client: TestClient) -> None:
    response = client.post(
        "/api/v1/resumes/analyze",
        files={"file": ("resume.pdf", b"not a real pdf", "application/pdf")},
    )

    assert response.status_code == 400
    assert "Failed to extract text" in response.json()["detail"]



def test_resume_analysis_rejects_unsupported_file_types(client: TestClient) -> None:
    response = client.post(
        "/api/v1/resumes/analyze",
        files={"file": ("resume.exe", b"Jane Doe", "application/octet-stream")},
    )

    assert response.status_code == 400
    assert "Allowed types" in response.json()["detail"]



def test_resume_analysis_rejects_large_files(client: TestClient, monkeypatch) -> None:
    monkeypatch.setenv("MAX_FILE_SIZE_BYTES", "10")
    get_settings.cache_clear()

    try:
        response = client.post(
            "/api/v1/resumes/analyze",
            files={"file": ("resume.txt", b"Jane Doe\nPython FastAPI SQLAlchemy", "text/plain")},
        )
    finally:
        get_settings.cache_clear()

    assert response.status_code == 400
    assert "File too large" in response.json()["detail"]



def test_resume_analysis_logs_pipeline_stages(client: TestClient, caplog) -> None:
    with caplog.at_level("INFO"):
        response = client.post(
            "/api/v1/resumes/analyze",
            files={"file": ("resume.txt", b"Jane Doe\nPython FastAPI SQLAlchemy", "text/plain")},
            data={"job_description_text": "Python FastAPI"},
        )

    assert response.status_code == 200
    messages = "\n".join(caplog.messages)
    assert "transient analysis started" in messages
    assert "resume extraction started" in messages
    assert "resume extraction completed" in messages
    assert "transient analysis completed" in messages
