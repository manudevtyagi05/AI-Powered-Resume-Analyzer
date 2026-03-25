from ai_powered_resume_analyzer.app.services.ats_compatibility import AtsCheckResult, AtsWarning
from ai_powered_resume_analyzer.app.services.improvement_suggestions import (
    ResumeImprovementSuggestionService,
)
from ai_powered_resume_analyzer.app.services.profile_extraction import StructuredResumeProfile
from ai_powered_resume_analyzer.app.services.scoring import ResumeScoreResult


def test_suggestion_service_maps_score_gaps_to_actionable_feedback() -> None:
    service = ResumeImprovementSuggestionService()
    profile = StructuredResumeProfile(
        candidate_name="Jane Doe",
        email="jane@example.com",
        phone="+1 555-123-4567",
        skills=["Python"],
        education=["B.Tech in Computer Science"],
        experience=["Software Engineer, Example Corp"],
    )
    score_result = ResumeScoreResult(
        total_score=61.0,
        score_breakdown={
            "skills": 14.0,
            "experience": 18.0,
            "projects": 0.0,
            "education": 10.0,
            "ats_compatibility": 10.0,
        },
        matched_keywords=["Python"],
        missing_keywords=["FastAPI", "AWS"],
        explanation="",
    )
    ats_result = AtsCheckResult(score=10.0, warnings=[], metrics={})

    result = service.generate(profile=profile, score_result=score_result, ats_result=ats_result)
    codes = {suggestion.code for suggestion in result.suggestions}

    assert "add_relevant_skills" in codes
    assert "add_measurable_achievements" in codes
    assert "add_relevant_projects" in codes


def test_suggestion_service_maps_ats_findings_to_coaching() -> None:
    service = ResumeImprovementSuggestionService()
    profile = StructuredResumeProfile(skills=["Python", "SQL"])
    score_result = ResumeScoreResult(
        total_score=22.0,
        score_breakdown={
            "skills": 8.0,
            "experience": 0.0,
            "projects": 0.0,
            "education": 0.0,
            "ats_compatibility": 2.0,
        },
        matched_keywords=[],
        missing_keywords=[],
        explanation="",
    )
    ats_result = AtsCheckResult(
        score=2.0,
        warnings=[
            AtsWarning(code="missing_email", severity="high", message=""),
            AtsWarning(code="missing_phone", severity="medium", message=""),
            AtsWarning(code="missing_experience_section", severity="medium", message=""),
            AtsWarning(code="missing_education_section", severity="medium", message=""),
            AtsWarning(code="possible_multi_column_layout", severity="medium", message=""),
        ],
        metrics={},
    )

    result = service.generate(profile=profile, score_result=score_result, ats_result=ats_result)
    codes = {suggestion.code for suggestion in result.suggestions}

    assert "complete_contact_details" in codes
    assert "add_experience_section" in codes
    assert "add_education_section" in codes
    assert "simplify_formatting" in codes


def test_suggestion_service_recommends_skill_expansion_and_project_detail_improvements() -> None:
    service = ResumeImprovementSuggestionService()
    profile = StructuredResumeProfile(
        candidate_name="Jane Doe",
        email="jane@example.com",
        phone="+1 555-123-4567",
        skills=["Python", "Git"],
        experience=["Built internal APIs for the finance team"],
        projects=["API", "CLI app"],
    )
    score_result = ResumeScoreResult(
        total_score=48.0,
        score_breakdown={
            "skills": 12.0,
            "experience": 18.0,
            "projects": 8.0,
            "education": 0.0,
            "ats_compatibility": 10.0,
        },
        matched_keywords=["Python"],
        missing_keywords=[],
        explanation="",
    )

    result = service.generate(profile=profile, score_result=score_result, ats_result=None)
    codes = {suggestion.code for suggestion in result.suggestions}

    assert "expand_skills_coverage" in codes
    assert "add_measurable_achievements" in codes
    assert "improve_project_details" in codes


def test_suggestion_service_prioritizes_high_priority_items_and_limits_output() -> None:
    service = ResumeImprovementSuggestionService()
    profile = StructuredResumeProfile(skills=["Python"])
    score_result = ResumeScoreResult(
        total_score=20.0,
        score_breakdown={
            "skills": 12.0,
            "experience": 0.0,
            "projects": 0.0,
            "education": 0.0,
            "ats_compatibility": 1.0,
        },
        matched_keywords=["Python"],
        missing_keywords=["AWS", "Docker", "Kubernetes"],
        explanation="",
    )
    ats_result = AtsCheckResult(
        score=1.0,
        warnings=[
            AtsWarning(code="missing_candidate_name", severity="medium", message=""),
            AtsWarning(code="missing_email", severity="high", message=""),
            AtsWarning(code="missing_phone", severity="medium", message=""),
            AtsWarning(code="missing_skills_section", severity="medium", message=""),
            AtsWarning(code="missing_experience_section", severity="medium", message=""),
            AtsWarning(code="missing_education_section", severity="medium", message=""),
            AtsWarning(code="possible_multi_column_layout", severity="medium", message=""),
            AtsWarning(code="low_extractability", severity="high", message=""),
            AtsWarning(code="resume_too_short", severity="medium", message=""),
        ],
        metrics={},
    )

    result = service.generate(profile=profile, score_result=score_result, ats_result=ats_result)

    assert [suggestion.code for suggestion in result.suggestions] == [
        "complete_contact_details",
        "add_experience_section",
        "improve_extractability",
        "add_relevant_skills",
        "add_skills_section",
    ]
    assert len(result.suggestions) == 5
