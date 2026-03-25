from ai_powered_resume_analyzer.app.services.ats_compatibility import (
    ResumeAtsCompatibilityService,
)
from ai_powered_resume_analyzer.app.services.profile_extraction import StructuredResumeProfile


def test_ats_service_returns_clean_result_for_well_structured_resume() -> None:
    service = ResumeAtsCompatibilityService()
    raw_text = """Jane Doe
jane@example.com | +1 555-123-4567

Professional Summary
Backend engineer with 5+ years of experience building APIs and automation tools.

Skills
Python, FastAPI, SQLAlchemy

Experience
Senior Software Engineer, Example Corp

Education
B.Tech in Computer Science, ABC University
"""
    profile = StructuredResumeProfile(
        candidate_name="Jane Doe",
        email="jane@example.com",
        phone="+1 555-123-4567",
        summary="Backend engineer with 5+ years of experience building APIs and automation tools.",
        skills=["Python", "FastAPI", "SQLAlchemy"],
        education=["B.Tech in Computer Science, ABC University"],
        experience=["Senior Software Engineer, Example Corp"],
    )

    result = service.evaluate(raw_text=raw_text, cleaned_text=raw_text, profile=profile)

    assert result.score == 10.0
    assert result.warnings == []
    assert result.metrics["warning_count"] == 0
    assert result.metrics["contact_fields_found"] == 3


def test_ats_service_flags_missing_sections_contact_and_formatting_issues() -> None:
    service = ResumeAtsCompatibilityService()
    raw_text = """PROFILE | CONTACT | LINKS
Python | SQL | AWS
Portfolio | GitHub | LinkedIn
"""
    profile = StructuredResumeProfile(skills=["Python", "SQL", "AWS"])

    result = service.evaluate(raw_text=raw_text, cleaned_text=raw_text, profile=profile)
    codes = {warning.code for warning in result.warnings}

    assert result.score < 10.0
    assert "missing_candidate_name" in codes
    assert "missing_email" in codes
    assert "missing_phone" in codes
    assert "missing_experience_section" in codes
    assert "missing_education_section" in codes
    assert "possible_multi_column_layout" in codes
    assert "resume_too_short" in codes


def test_ats_service_flags_high_severity_low_extractability() -> None:
    service = ResumeAtsCompatibilityService()
    raw_text = "Jane Doe " + ("visual-block " * 80)
    cleaned_text = "Jane Doe"
    profile = StructuredResumeProfile(candidate_name="Jane Doe")

    result = service.evaluate(raw_text=raw_text, cleaned_text=cleaned_text, profile=profile)
    low_extractability = next(
        warning for warning in result.warnings if warning.code == "low_extractability"
    )

    assert low_extractability.severity == "high"
    assert result.metrics["extractability_ratio"] < 0.5


def test_ats_service_flags_medium_extractability_when_structure_is_sparse() -> None:
    service = ResumeAtsCompatibilityService()
    cleaned_text = " ".join(f"word{i}" for i in range(90))
    profile = StructuredResumeProfile()

    result = service.evaluate(
        raw_text=cleaned_text,
        cleaned_text=cleaned_text,
        profile=profile,
    )
    low_extractability = next(
        warning for warning in result.warnings if warning.code == "low_extractability"
    )

    assert low_extractability.severity == "medium"
    assert result.metrics["word_count"] == 90


def test_ats_service_flags_overly_long_resumes() -> None:
    service = ResumeAtsCompatibilityService()
    cleaned_text = " ".join(["python"] * 1301)
    profile = StructuredResumeProfile(
        candidate_name="Jane Doe",
        email="jane@example.com",
        phone="+1 555-123-4567",
        skills=["Python"],
        education=["B.Tech in Computer Science"],
        experience=["Software Engineer"],
    )

    result = service.evaluate(
        raw_text=cleaned_text,
        cleaned_text=cleaned_text,
        profile=profile,
    )
    codes = {warning.code for warning in result.warnings}

    assert codes == {"resume_too_long"}
    assert result.metrics["word_count"] == 1301
