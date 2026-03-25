from ai_powered_resume_analyzer.app.services.profile_extraction import StructuredResumeProfile
from ai_powered_resume_analyzer.app.services.scoring import ResumeScoringService


def test_scoring_engine_returns_weighted_breakdown() -> None:
    service = ResumeScoringService()
    profile = StructuredResumeProfile(
        candidate_name="Jane Doe",
        email="jane@example.com",
        phone="+1 555-123-4567",
        summary="Backend engineer with 5+ years of experience.",
        skills=["Python", "FastAPI", "SQLAlchemy"],
        education=["B.Tech in Computer Science"],
        experience=["Senior Software Engineer, Example Corp"],
        projects=["FastAPI Resume Analyzer", "Matching API"],
        experience_years=5.0,
    )

    result = service.score_resume(
        resume_text="Jane Doe Python FastAPI SQLAlchemy FastAPI Resume Analyzer",
        profile=profile,
        job_description="Python FastAPI SQLAlchemy 4+ years bachelor's degree",
    )

    assert result.total_score == 95.0
    assert result.score_breakdown == {
        "skills": 40.0,
        "experience": 23.0,
        "projects": 12.0,
        "education": 10.0,
        "ats_compatibility": 10.0,
    }
    assert result.matched_keywords == ["Python", "FastAPI", "SQLAlchemy"]
    assert result.missing_keywords == []
    assert "Jane Doe scored 95.00/100" in result.explanation


def test_scoring_engine_uses_profile_completeness_without_job_description() -> None:
    service = ResumeScoringService()
    profile = StructuredResumeProfile(
        candidate_name="John Smith",
        email="john@example.com",
        skills=["Python", "SQL"],
        experience=["Developer"],
        experience_years=2.0,
    )

    result = service.score_resume(
        resume_text="John Smith Python SQL",
        profile=profile,
        job_description="",
    )

    assert result.score_breakdown == {
        "skills": 16.0,
        "experience": 13.0,
        "projects": 0.0,
        "education": 0.0,
        "ats_compatibility": 8.0,
    }
    assert result.total_score == 37.0
    assert result.matched_keywords == ["Python", "SQL"]
    assert result.missing_keywords == []


def test_scoring_engine_uses_explicit_ats_score_when_available() -> None:
    service = ResumeScoringService()
    profile = StructuredResumeProfile(
        candidate_name="Jane Doe",
        email="jane@example.com",
        phone="+1 555-123-4567",
        skills=["Python", "FastAPI"],
        education=["B.Tech in Computer Science"],
        experience=["Software Engineer"],
        experience_years=3.0,
    )

    result = service.score_resume(
        resume_text="Jane Doe Python FastAPI",
        profile=profile,
        job_description="Python FastAPI",
        ats_score=6.5,
    )

    assert result.score_breakdown["ats_compatibility"] == 6.5


def test_scoring_engine_falls_back_to_token_overlap_for_non_skill_job_descriptions() -> None:
    service = ResumeScoringService()
    profile = StructuredResumeProfile(candidate_name="Alex Doe")

    result = service.score_resume(
        resume_text="collaboration leadership",
        profile=profile,
        job_description="collaboration leadership stakeholder management",
    )

    assert result.score_breakdown["skills"] == 0.0
    assert result.matched_keywords == ["collaboration", "leadership"]
    assert result.missing_keywords == ["management", "stakeholder"]
    assert "Matched keywords: collaboration, leadership." in result.explanation
    assert "Missing keywords: management, stakeholder." in result.explanation



def test_scoring_engine_treats_masters_degree_as_meeting_bachelor_requirement() -> None:
    service = ResumeScoringService()
    profile = StructuredResumeProfile(
        education=["M.Tech in Computer Science"],
        experience=["Software Engineer"],
        experience_years=3.0,
    )

    result = service.score_resume(
        resume_text="Software engineer with M.Tech in Computer Science",
        profile=profile,
        job_description="Requires 3+ years of experience and a bachelor's degree.",
    )

    assert result.score_breakdown["education"] == 10.0
    assert result.score_breakdown["experience"] == 23.0
