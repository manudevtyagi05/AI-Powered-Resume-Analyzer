from ai_powered_resume_analyzer.app.core.database import Base
from ai_powered_resume_analyzer.app.models import AnalysisArtifact, AnalysisReport, ExtractedProfile, Resume
from ai_powered_resume_analyzer.app.services.ai_extension_points import (
    ARTIFACT_STAGE_JOB_MATCHING,
    ARTIFACT_STAGE_PROFILE_EXTRACTION,
    PipelineArtifact,
)
from ai_powered_resume_analyzer.app.services.profile_extraction import StructuredResumeProfile
from ai_powered_resume_analyzer.app.services.scoring import ResumeScoreResult
from ai_powered_resume_analyzer.app.services.storage import ResumeStorageService


def test_database_metadata_contains_expected_tables() -> None:
    assert {"resumes", "extracted_profiles", "analysis_reports", "analysis_artifacts"}.issubset(
        Base.metadata.tables
    )



def test_storage_service_builds_related_models_and_artifacts() -> None:
    service = ResumeStorageService()

    record = service.build_record(
        file_name="resume.txt",
        extracted_text="Jane Doe\nPython FastAPI SQLAlchemy",
        raw_extracted_text=" Jane Doe\nPython   FastAPI SQLAlchemy ",
        profile_data=StructuredResumeProfile(
            candidate_name="Jane Doe",
            email="jane@example.com",
            phone="+1 555-123-4567",
            skills=["Python", "FastAPI", "SQLAlchemy"],
            education=["B.Tech in Computer Science"],
            experience=["Software Engineer, Example Corp"],
            projects=["Resume Analyzer Platform"],
            certifications=["AWS Certified Developer"],
            experience_years=4.0,
        ),
        score_result=ResumeScoreResult(
            total_score=88.0,
            score_breakdown={
                "skills": 40.0,
                "experience": 21.0,
                "projects": 7.0,
                "education": 10.0,
                "ats_compatibility": 10.0,
            },
            matched_keywords=["Python", "FastAPI", "SQLAlchemy"],
            missing_keywords=[],
            explanation="Jane Doe scored 88.00/100.",
        ),
        job_description="Python SQLAlchemy testing",
        content_size=128,
        resume_artifacts=[
            PipelineArtifact(
                stage=ARTIFACT_STAGE_PROFILE_EXTRACTION,
                provider="rule_based_profile_extractor",
                payload={"profile": {"candidate_name": "Jane Doe"}},
            )
        ],
        analysis_artifacts=[
            PipelineArtifact(
                stage=ARTIFACT_STAGE_JOB_MATCHING,
                provider="tfidf_skill_overlap_matcher",
                payload={"job_match": {"overall_score": 88.0}},
            )
        ],
    )

    assert isinstance(record, Resume)
    assert isinstance(record.profile, ExtractedProfile)
    assert isinstance(record.analysis_reports[0], AnalysisReport)
    assert isinstance(record.artifacts[0], AnalysisArtifact)
    assert record.raw_extracted_text == " Jane Doe\nPython   FastAPI SQLAlchemy "
    assert record.extracted_text == "Jane Doe\nPython FastAPI SQLAlchemy"
    assert record.extraction_error is None
    assert record.processing_status == "text_extracted"
    assert record.profile.candidate_name == "Jane Doe"
    assert record.profile.email == "jane@example.com"
    assert record.profile.skills == ["Python", "FastAPI", "SQLAlchemy"]
    assert record.profile.education == ["B.Tech in Computer Science"]
    assert record.profile.projects == ["Resume Analyzer Platform"]
    assert record.profile.certifications == ["AWS Certified Developer"]
    assert record.analysis_reports[0].processing_status == "analysis_completed"
    assert record.analysis_reports[0].error_message is None
    assert record.analysis_reports[0].score == 88.0
    assert record.analysis_reports[0].score_breakdown == {
        "skills": 40.0,
        "experience": 21.0,
        "projects": 7.0,
        "education": 10.0,
        "ats_compatibility": 10.0,
    }
    assert record.analysis_reports[0].matched_keywords == ["Python", "FastAPI", "SQLAlchemy"]
    assert [artifact.stage for artifact in record.artifacts] == [
        ARTIFACT_STAGE_PROFILE_EXTRACTION,
        ARTIFACT_STAGE_JOB_MATCHING,
    ]
    assert [artifact.stage for artifact in record.analysis_reports[0].artifacts] == [
        ARTIFACT_STAGE_JOB_MATCHING
    ]
