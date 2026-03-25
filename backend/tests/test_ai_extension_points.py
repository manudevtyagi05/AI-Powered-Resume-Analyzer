from ai_powered_resume_analyzer.app.services.ai_extension_points import (
    ARTIFACT_STAGE_JOB_MATCHING,
    ARTIFACT_STAGE_PROFILE_EXTRACTION,
    ARTIFACT_STAGE_SUGGESTION_GENERATION,
    ARTIFACT_STATUS_SKIPPED,
)
from ai_powered_resume_analyzer.app.services.ats_compatibility import AtsCheckResult
from ai_powered_resume_analyzer.app.services.improvement_suggestions import ResumeImprovementSuggestionService
from ai_powered_resume_analyzer.app.services.job_description_matching import ResumeJobDescriptionMatchingService
from ai_powered_resume_analyzer.app.services.profile_extraction import (
    ResumeProfileExtractionService,
    StructuredResumeProfile,
)
from ai_powered_resume_analyzer.app.services.scoring import ResumeScoreResult



def test_profile_extractor_exposes_structured_artifact() -> None:
    service = ResumeProfileExtractionService()

    step = service.extract_with_artifact(
        "Jane Doe\njane@example.com\nSkills\nPython, FastAPI\nExperience\nBuilt APIs for 5+ years."
    )

    assert step.value.candidate_name == "Jane Doe"
    assert step.artifact.stage == ARTIFACT_STAGE_PROFILE_EXTRACTION
    assert step.artifact.provider == "rule_based_profile_extractor"
    assert step.artifact.payload["profile"]["candidate_name"] == "Jane Doe"
    assert "skills" in step.artifact.payload["profile"]



def test_suggestion_generator_exposes_artifact_payload() -> None:
    service = ResumeImprovementSuggestionService()
    profile = StructuredResumeProfile(skills=["Python"], experience=["Built internal APIs"])
    score_result = ResumeScoreResult(
        total_score=55.0,
        score_breakdown={
            "skills": 12.0,
            "experience": 18.0,
            "projects": 0.0,
            "education": 0.0,
            "ats_compatibility": 10.0,
        },
        matched_keywords=["Python"],
        missing_keywords=["FastAPI"],
        explanation="",
    )

    step = service.generate_with_artifact(
        profile=profile,
        score_result=score_result,
        ats_result=AtsCheckResult(score=10.0, warnings=[], metrics={}),
    )

    assert step.artifact.stage == ARTIFACT_STAGE_SUGGESTION_GENERATION
    assert step.artifact.provider == "rule_based_suggestion_generator"
    assert step.artifact.payload["suggestion_result"]["suggestions"]
    assert step.artifact.artifact_metadata["generated_suggestion_count"] == len(step.value.suggestions)



def test_matcher_exposes_skipped_artifact_when_job_description_is_missing() -> None:
    service = ResumeJobDescriptionMatchingService()

    step = service.match_with_artifact(
        resume_text="Python FastAPI backend engineer",
        profile=StructuredResumeProfile(skills=["Python", "FastAPI"]),
        job_description_text="   ",
    )

    assert step.value is None
    assert step.artifact.stage == ARTIFACT_STAGE_JOB_MATCHING
    assert step.artifact.status == ARTIFACT_STATUS_SKIPPED
    assert step.artifact.artifact_metadata["reason"] == "job_description_missing"
