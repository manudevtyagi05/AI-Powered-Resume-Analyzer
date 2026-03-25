from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from ..core.pipeline import (
    ANALYSIS_STATUS_COMPLETED,
    ANALYSIS_STATUS_FAILED,
    ANALYSIS_STATUS_STARTED,
    RESUME_STATUS_TEXT_EXTRACTED,
)
from ..models import AnalysisReport, Resume
from ..schemas.resume import AnalysisCreateRequest, AnalysisReportResponse
from .ai_extension_points import ResumeMatcher, ResumeProfileExtractor, ResumeSuggestionGenerator
from .ats_compatibility import AtsCheckResult, ResumeAtsCompatibilityService
from .improvement_suggestions import ResumeImprovementSuggestionService, SuggestionResult
from .job_description_matching import JobMatchResult, ResumeJobDescriptionMatchingService
from .profile_extraction import ResumeProfileExtractionService, StructuredResumeProfile
from .scoring import ResumeScoringService
from .storage import ResumeStorageService

logger = logging.getLogger(__name__)


class ResumeAnalysesService:
    """Run the full persisted analysis pipeline for an uploaded resume."""

    def __init__(
        self,
        storage: ResumeStorageService | None = None,
        profile_extractor: ResumeProfileExtractor | None = None,
        ats_checker: ResumeAtsCompatibilityService | None = None,
        scorer: ResumeScoringService | None = None,
        matcher: ResumeMatcher | None = None,
        suggester: ResumeSuggestionGenerator | None = None,
    ) -> None:
        self.storage = storage or ResumeStorageService()
        self.profile_extractor = profile_extractor or ResumeProfileExtractionService()
        self.ats_checker = ats_checker or ResumeAtsCompatibilityService()
        self.scorer = scorer or ResumeScoringService()
        self.matcher = matcher or ResumeJobDescriptionMatchingService()
        self.suggester = suggester or ResumeImprovementSuggestionService()

    def create_analysis(
        self,
        request: AnalysisCreateRequest,
        db_session: Session,
    ) -> AnalysisReportResponse:
        logger.info("persisted analysis requested resume_id=%s", request.resume_id)
        resume = self._get_resume(request.resume_id, db_session)
        if resume is None:
            logger.warning("persisted analysis requested for missing resume resume_id=%s", request.resume_id)
            raise LookupError("Resume not found.")

        report = AnalysisReport(
            resume_id=resume.id,
            report_type="full_analysis",
            processing_status=ANALYSIS_STATUS_STARTED,
            error_message=None,
            job_description=request.job_description_text or None,
            score=0.0,
            score_breakdown={},
            matched_keywords=[],
            missing_keywords=[],
            ats_analysis={},
            job_match=None,
            improvement_suggestions=[],
            report_text=None,
        )
        self._persist_report(report, db_session, "Failed to save analysis report.")
        logger.info(
            "persisted analysis started analysis_id=%s resume_id=%s status=%s",
            report.id,
            report.resume_id,
            report.processing_status,
        )

        try:
            if resume.processing_status != RESUME_STATUS_TEXT_EXTRACTED or not resume.extracted_text.strip():
                failure_message = "Resume text is not available for analysis."
                self._mark_report_failed(report, failure_message, db_session)
                logger.warning(
                    "persisted analysis failed analysis_id=%s resume_id=%s error=%s",
                    report.id,
                    report.resume_id,
                    failure_message,
                )
                raise ValueError(failure_message)

            profile_data = self._ensure_profile_data(resume, db_session)
            ats_result = self.ats_checker.evaluate(
                raw_text=resume.raw_extracted_text,
                cleaned_text=resume.extracted_text,
                profile=profile_data,
            )
            score_result = self.scorer.score_resume(
                resume.extracted_text,
                profile_data,
                request.job_description_text or "",
                ats_score=ats_result.score,
            )
            job_match_step = self.matcher.match_with_artifact(
                resume_text=resume.extracted_text,
                profile=profile_data,
                job_description_text=request.job_description_text or "",
            )
            suggestion_step = self.suggester.generate_with_artifact(
                profile=profile_data,
                score_result=score_result,
                ats_result=ats_result,
            )

            report.score = score_result.total_score
            report.score_breakdown = score_result.score_breakdown
            report.matched_keywords = score_result.matched_keywords
            report.missing_keywords = score_result.missing_keywords
            report.ats_analysis = self._serialize_ats_result(ats_result)
            report.job_match = self._serialize_job_match_result(job_match_step.value)
            report.improvement_suggestions = self._serialize_suggestion_result(suggestion_step.value)
            report.report_text = score_result.explanation
            report.processing_status = ANALYSIS_STATUS_COMPLETED
            report.error_message = None
            self.storage.attach_analysis_artifact(report, resume, job_match_step.artifact)
            self.storage.attach_analysis_artifact(report, resume, suggestion_step.artifact)
            self._persist_report(report, db_session, "Failed to save analysis report.")
            logger.info(
                "persisted analysis completed analysis_id=%s resume_id=%s score=%s",
                report.id,
                report.resume_id,
                report.score,
            )

            return self.storage.to_analysis_report_response(
                report=report,
                record=resume,
                profile_data=profile_data,
            )
        except ValueError:
            raise
        except Exception as exc:
            logger.exception(
                "persisted analysis encountered an unexpected error analysis_id=%s resume_id=%s",
                report.id,
                report.resume_id,
            )
            self._mark_report_failed(report, "Failed to generate analysis report.", db_session)
            raise RuntimeError("Failed to generate analysis report.") from exc

    def get_analysis(
        self,
        analysis_id: int,
        db_session: Session,
    ) -> AnalysisReportResponse | None:
        statement = (
            select(AnalysisReport)
            .options(
                selectinload(AnalysisReport.resume).selectinload(Resume.profile),
                selectinload(AnalysisReport.resume).selectinload(Resume.artifacts),
                selectinload(AnalysisReport.artifacts),
            )
            .where(AnalysisReport.id == analysis_id)
        )
        report = db_session.execute(statement).scalar_one_or_none()
        if report is None:
            return None

        profile_data = None
        if report.resume.profile is None and report.resume.extracted_text.strip():
            profile_data = self.profile_extractor.extract_with_artifact(report.resume.extracted_text).value

        return self.storage.to_analysis_report_response(
            report=report,
            record=report.resume,
            profile_data=profile_data,
        )

    def _get_resume(self, resume_id: int, db_session: Session) -> Resume | None:
        statement = (
            select(Resume)
            .options(selectinload(Resume.profile), selectinload(Resume.artifacts))
            .where(Resume.id == resume_id)
        )
        return db_session.execute(statement).scalar_one_or_none()

    def _persist_report(
        self,
        report: AnalysisReport,
        db_session: Session,
        error_message: str,
    ) -> None:
        try:
            db_session.add(report)
            db_session.commit()
            db_session.refresh(report)
        except SQLAlchemyError as exc:
            db_session.rollback()
            raise RuntimeError(error_message) from exc

    def _persist_resume(
        self,
        resume: Resume,
        db_session: Session,
        error_message: str,
    ) -> None:
        try:
            db_session.add(resume)
            db_session.commit()
            db_session.refresh(resume)
        except SQLAlchemyError as exc:
            db_session.rollback()
            raise RuntimeError(error_message) from exc

    def _mark_report_failed(
        self,
        report: AnalysisReport,
        error_message: str,
        db_session: Session,
    ) -> None:
        report.processing_status = ANALYSIS_STATUS_FAILED
        report.error_message = error_message
        report.score = 0.0
        report.score_breakdown = {}
        report.matched_keywords = []
        report.missing_keywords = []
        report.ats_analysis = {}
        report.job_match = None
        report.improvement_suggestions = []
        report.report_text = None
        self._persist_report(report, db_session, "Failed to save analysis report.")

    def _ensure_profile_data(
        self,
        resume: Resume,
        db_session: Session,
    ) -> StructuredResumeProfile:
        if resume.profile is not None:
            return StructuredResumeProfile(
                candidate_name=resume.profile.candidate_name,
                email=resume.profile.email,
                phone=resume.profile.phone,
                summary=resume.profile.summary,
                skills=list(resume.profile.skills),
                education=list(resume.profile.education),
                experience=list(resume.profile.experience),
                projects=list(resume.profile.projects),
                certifications=list(resume.profile.certifications),
                experience_years=resume.profile.experience_years,
            )

        profile_step = self.profile_extractor.extract_with_artifact(resume.extracted_text)
        resume.profile = self.storage.build_profile_model(profile_step.value)
        self.storage.attach_resume_artifact(resume, profile_step.artifact)
        self._persist_resume(resume, db_session, "Failed to save extracted profile.")
        return profile_step.value

    def _serialize_ats_result(self, ats_result: AtsCheckResult) -> dict[str, Any]:
        return {
            "score": ats_result.score,
            "warnings": [
                {
                    "code": warning.code,
                    "severity": warning.severity,
                    "message": warning.message,
                }
                for warning in ats_result.warnings
            ],
            "metrics": dict(ats_result.metrics),
        }

    def _serialize_job_match_result(
        self,
        job_match_result: JobMatchResult | None,
    ) -> dict[str, Any] | None:
        if job_match_result is None:
            return None
        return {
            "overall_score": job_match_result.overall_score,
            "text_similarity_score": job_match_result.text_similarity_score,
            "skill_match_score": job_match_result.skill_match_score,
            "matched_skills": list(job_match_result.matched_skills),
            "missing_skills": list(job_match_result.missing_skills),
            "explanation": job_match_result.explanation,
        }

    def _serialize_suggestion_result(
        self,
        suggestion_result: SuggestionResult,
    ) -> list[dict[str, Any]]:
        return [
            {
                "code": suggestion.code,
                "category": suggestion.category,
                "priority": suggestion.priority,
                "title": suggestion.title,
                "reason": suggestion.reason,
                "action": suggestion.action,
            }
            for suggestion in suggestion_result.suggestions
        ]
