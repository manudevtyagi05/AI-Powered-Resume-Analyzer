from ai_powered_resume_analyzer.app.services.job_description_matching import (
    ResumeJobDescriptionMatchingService,
)
from ai_powered_resume_analyzer.app.services.profile_extraction import StructuredResumeProfile


def test_job_match_service_combines_text_similarity_and_skill_overlap() -> None:
    service = ResumeJobDescriptionMatchingService()
    profile = StructuredResumeProfile(
        candidate_name="Jane Doe",
        skills=["Python", "FastAPI", "SQLAlchemy"],
        experience=["Senior Software Engineer, Example Corp"],
    )
    resume_text = (
        "Jane Doe backend engineer with experience building Python FastAPI APIs, "
        "SQLAlchemy data layers, and deployment pipelines."
    )
    job_description_text = (
        "We are hiring a backend engineer with Python, FastAPI, AWS, and Docker experience "
        "to build APIs and cloud services."
    )

    result = service.match(
        resume_text=resume_text,
        profile=profile,
        job_description_text=job_description_text,
    )

    assert result is not None
    assert result.text_similarity_score > 0.0
    assert result.skill_match_score == 50.0
    assert result.overall_score > 0.0
    assert result.matched_skills == ["Python", "FastAPI"]
    assert result.missing_skills == ["AWS", "Docker"]
    assert "Overall job match" in result.explanation


def test_job_match_service_returns_none_without_job_description() -> None:
    service = ResumeJobDescriptionMatchingService()
    profile = StructuredResumeProfile(skills=["Python"])

    result = service.match(
        resume_text="Python developer",
        profile=profile,
        job_description_text="   ",
    )

    assert result is None


def test_job_match_service_uses_profile_skills_even_when_resume_text_is_sparse() -> None:
    service = ResumeJobDescriptionMatchingService()
    profile = StructuredResumeProfile(skills=["Python", "AWS"])

    result = service.match(
        resume_text="Backend engineer building APIs and integrations.",
        profile=profile,
        job_description_text="Python AWS API development for cloud platforms.",
    )

    assert result is not None
    assert result.matched_skills == ["Python", "AWS"]
    assert result.missing_skills == []
    assert result.skill_match_score == 100.0


def test_job_match_service_falls_back_to_text_similarity_without_known_job_skills() -> None:
    service = ResumeJobDescriptionMatchingService()
    profile = StructuredResumeProfile(skills=["Python"])

    result = service.match(
        resume_text="leadership stakeholder communication",
        profile=profile,
        job_description_text="stakeholder communication leadership roadmap",
    )

    assert result is not None
    assert result.matched_skills == []
    assert result.missing_skills == []
    assert result.skill_match_score == 0.0
    assert result.overall_score == result.text_similarity_score
    assert "No shared skills from the built-in skill list were detected" in result.explanation
