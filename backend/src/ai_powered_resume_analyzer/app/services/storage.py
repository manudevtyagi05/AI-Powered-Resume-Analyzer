from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from ..core.pipeline import ANALYSIS_STATUS_COMPLETED, RESUME_STATUS_TEXT_EXTRACTED
from ..models import AnalysisArtifact, AnalysisReport, ExtractedProfile, Resume
from ..schemas.resume import (
    AnalysisArtifactResponse,
    AnalysisReportResponse,
    AtsAnalysisResponse,
    AtsWarningResponse,
    CanonicalAnalysisReportResponse,
    ExtractedProfileResponse,
    ImprovementSuggestionResponse,
    JobMatchResponse,
    ResumeAnalysisResponse,
    ResumeDetailsResponse,
    ResumeExtractionStateResponse,
    ResumeUploadResponse,
)
from .ai_extension_points import PipelineArtifact
from .ats_compatibility import AtsCheckResult
from .improvement_suggestions import SuggestionResult
from .job_description_matching import JobMatchResult
from .profile_extraction import StructuredResumeProfile
from .scoring import ResumeScoreResult


class ResumeStorageService:
    """Prepare persistence-ready models and convert them into API responses."""

    ATS_SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}

    def build_upload_record(
        self,
        file_name: str,
        stored_file_path: str,
        content_type: str | None,
        content_size: int,
        raw_extracted_text: str,
        extracted_text: str,
        processing_status: str,
        extraction_error: str | None = None,
        profile_data: StructuredResumeProfile | None = None,
        resume_artifacts: list[PipelineArtifact] | None = None,
    ) -> Resume:
        resume = Resume(
            file_name=file_name,
            stored_file_path=stored_file_path,
            content_type=content_type or self._guess_content_type(file_name),
            file_size_bytes=content_size,
            raw_extracted_text=raw_extracted_text,
            extracted_text=extracted_text,
            extraction_error=extraction_error,
            processing_status=processing_status,
        )
        if profile_data is not None:
            resume.profile = self.build_profile_model(profile_data)
        for artifact in resume_artifacts or []:
            self.attach_resume_artifact(resume, artifact)
        return resume

    def build_record(
        self,
        file_name: str,
        extracted_text: str,
        score_result: ResumeScoreResult,
        job_description: str = "",
        content_size: int | None = None,
        raw_extracted_text: str | None = None,
        profile_data: StructuredResumeProfile | None = None,
        resume_artifacts: list[PipelineArtifact] | None = None,
        analysis_artifacts: list[PipelineArtifact] | None = None,
    ) -> Resume:
        profile = profile_data or StructuredResumeProfile(
            candidate_name=self._guess_candidate_name(extracted_text)
        )
        candidate_name = profile.candidate_name or self._guess_candidate_name(extracted_text)

        resume = Resume(
            file_name=file_name,
            stored_file_path=None,
            content_type=self._guess_content_type(file_name),
            file_size_bytes=content_size,
            raw_extracted_text=raw_extracted_text if raw_extracted_text is not None else extracted_text,
            extracted_text=extracted_text,
            extraction_error=None,
            processing_status=RESUME_STATUS_TEXT_EXTRACTED,
        )
        resume.profile = self.build_profile_model(
            StructuredResumeProfile(
                candidate_name=candidate_name,
                email=profile.email,
                phone=profile.phone,
                summary=profile.summary,
                skills=profile.skills,
                education=profile.education,
                experience=profile.experience,
                projects=profile.projects,
                certifications=profile.certifications,
                experience_years=profile.experience_years,
            )
        )
        report = AnalysisReport(
            report_type="match_score",
            processing_status=ANALYSIS_STATUS_COMPLETED,
            error_message=None,
            job_description=job_description or None,
            score=score_result.total_score,
            score_breakdown=score_result.score_breakdown,
            matched_keywords=score_result.matched_keywords,
            missing_keywords=score_result.missing_keywords,
            ats_analysis={},
            job_match=None,
            improvement_suggestions=[],
            report_text=score_result.explanation,
        )
        resume.analysis_reports = [report]
        for artifact in resume_artifacts or []:
            self.attach_resume_artifact(resume, artifact)
        for artifact in analysis_artifacts or []:
            self.attach_analysis_artifact(report, resume, artifact)
        return resume

    def build_profile_model(self, profile: StructuredResumeProfile) -> ExtractedProfile:
        return ExtractedProfile(
            candidate_name=profile.candidate_name,
            email=profile.email,
            phone=profile.phone,
            summary=profile.summary,
            skills=list(profile.skills),
            education=list(profile.education),
            experience=list(profile.experience),
            projects=list(profile.projects),
            certifications=list(profile.certifications),
            experience_years=profile.experience_years,
        )

    def build_artifact_model(self, artifact: PipelineArtifact) -> AnalysisArtifact:
        return AnalysisArtifact(
            stage=artifact.stage,
            provider=artifact.provider,
            status=artifact.status,
            provider_version=artifact.provider_version,
            model_name=artifact.model_name,
            payload=dict(artifact.payload),
            artifact_metadata=dict(artifact.artifact_metadata),
        )

    def attach_resume_artifact(self, resume: Resume, artifact: PipelineArtifact) -> AnalysisArtifact:
        artifact_model = self.build_artifact_model(artifact)
        resume.artifacts.append(artifact_model)
        return artifact_model

    def attach_analysis_artifact(
        self,
        report: AnalysisReport,
        resume: Resume,
        artifact: PipelineArtifact,
    ) -> AnalysisArtifact:
        artifact_model = self.build_artifact_model(artifact)
        resume.artifacts.append(artifact_model)
        report.artifacts.append(artifact_model)
        return artifact_model

    def to_upload_response(self, record: Resume) -> ResumeUploadResponse:
        return ResumeUploadResponse(
            id=getattr(record, "id", None),
            file_name=record.file_name,
            stored_file_path=record.stored_file_path or "",
            content_type=record.content_type,
            file_size_bytes=record.file_size_bytes or 0,
            processing_status=record.processing_status,
            created_at=getattr(record, "created_at", None),
        )

    def to_detail_response(self, record: Resume) -> ResumeDetailsResponse:
        profile = record.profile
        extraction = ResumeExtractionStateResponse(
            processing_status=record.processing_status,
            extraction_error=record.extraction_error,
            raw_text_available=bool(record.raw_extracted_text.strip()),
            cleaned_text_available=bool(record.extracted_text.strip()),
            extracted_text_preview=record.extracted_text[:200].strip(),
        )

        return ResumeDetailsResponse(
            id=record.id,
            file_name=record.file_name,
            stored_file_path=record.stored_file_path or "",
            content_type=record.content_type,
            file_size_bytes=record.file_size_bytes or 0,
            extraction=extraction,
            profile=self._build_profile_response(profile),
            artifacts=self._build_artifact_responses(record.artifacts),
            created_at=record.created_at,
            updated_at=record.updated_at,
        )

    def to_response(
        self,
        record: Resume,
        ats_result: AtsCheckResult | dict[str, Any] | None = None,
        job_match_result: JobMatchResult | dict[str, Any] | None = None,
        suggestion_result: SuggestionResult | list[dict[str, Any]] | None = None,
        profile_data: StructuredResumeProfile | None = None,
    ) -> ResumeAnalysisResponse:
        report = record.analysis_reports[0] if record.analysis_reports else None
        profile_source = profile_data or record.profile
        score = report.score if report is not None else 0.0
        breakdown = report.score_breakdown if report is not None else {}
        ats_response = self._build_ats_response(ats_result)
        job_match_response = self._build_job_match_response(job_match_result)
        suggestion_responses = self._build_suggestion_responses(suggestion_result)

        return ResumeAnalysisResponse(
            id=getattr(record, "id", None),
            file_name=record.file_name,
            candidate_name=self._candidate_name_from_profile(profile_source),
            processing_status=(
                getattr(report, "processing_status", ANALYSIS_STATUS_COMPLETED)
                if report is not None
                else ANALYSIS_STATUS_COMPLETED
            ),
            error_message=getattr(report, "error_message", None) if report is not None else None,
            report=self._build_canonical_report(
                score=score,
                breakdown=breakdown,
                suggestions=suggestion_responses,
                ats=ats_response,
                job_match=job_match_response,
            ),
            score=round(score, 2),
            score_breakdown=dict(breakdown),
            score_explanation=report.report_text if report is not None else None,
            extracted_text_preview=record.extracted_text[:200].strip(),
            profile=self._build_profile_response(profile_source),
            ats=ats_response,
            job_match=job_match_response,
            improvement_suggestions=suggestion_responses,
            artifacts=self._build_artifact_responses(self._current_analysis_artifacts(record, report)),
        )

    def to_analysis_report_response(
        self,
        report: AnalysisReport,
        record: Resume,
        profile_data: StructuredResumeProfile | None = None,
    ) -> AnalysisReportResponse:
        profile_source = profile_data or record.profile
        breakdown = dict(report.score_breakdown)
        ats_response = self._build_ats_response(report.ats_analysis)
        job_match_response = self._build_job_match_response(report.job_match)
        suggestion_responses = self._build_suggestion_responses(report.improvement_suggestions)
        return AnalysisReportResponse(
            id=report.id,
            resume_id=report.resume_id,
            report_type=report.report_type,
            job_description_text=report.job_description,
            file_name=record.file_name,
            candidate_name=self._candidate_name_from_profile(profile_source),
            processing_status=report.processing_status,
            error_message=report.error_message,
            report=self._build_canonical_report(
                score=report.score,
                breakdown=breakdown,
                suggestions=suggestion_responses,
                ats=ats_response,
                job_match=job_match_response,
            ),
            score=round(report.score, 2),
            score_breakdown=breakdown,
            score_explanation=report.report_text,
            matched_keywords=list(report.matched_keywords),
            missing_keywords=list(report.missing_keywords),
            extracted_text_preview=record.extracted_text[:200].strip(),
            profile=self._build_profile_response(profile_source),
            ats=ats_response,
            job_match=job_match_response,
            improvement_suggestions=suggestion_responses,
            artifacts=self._build_artifact_responses(self._current_analysis_artifacts(record, report)),
            created_at=report.created_at,
        )

    def _build_profile_response(
        self,
        profile_source: ExtractedProfile | StructuredResumeProfile | None,
    ) -> ExtractedProfileResponse | None:
        if profile_source is None:
            return None
        return ExtractedProfileResponse.model_validate(profile_source)

    def _build_artifact_responses(
        self,
        artifacts: list[AnalysisArtifact | PipelineArtifact] | None,
    ) -> list[AnalysisArtifactResponse]:
        if not artifacts:
            return []
        return [self._build_artifact_response(artifact) for artifact in artifacts]

    def _build_artifact_response(
        self,
        artifact: AnalysisArtifact | PipelineArtifact,
    ) -> AnalysisArtifactResponse:
        if isinstance(artifact, PipelineArtifact):
            return AnalysisArtifactResponse(
                stage=artifact.stage,
                provider=artifact.provider,
                status=artifact.status,
                provider_version=artifact.provider_version,
                model_name=artifact.model_name,
                payload=dict(artifact.payload),
                artifact_metadata=dict(artifact.artifact_metadata),
            )
        return AnalysisArtifactResponse.model_validate(artifact)

    def _build_ats_response(
        self,
        ats_result: AtsCheckResult | dict[str, Any] | None,
    ) -> AtsAnalysisResponse | None:
        if ats_result is None:
            return None

        if isinstance(ats_result, AtsCheckResult):
            return AtsAnalysisResponse(
                score=ats_result.score,
                warnings=[
                    AtsWarningResponse(
                        code=warning.code,
                        severity=warning.severity,
                        message=warning.message,
                    )
                    for warning in ats_result.warnings
                ],
                metrics=dict(ats_result.metrics),
            )

        if not ats_result:
            return None
        return AtsAnalysisResponse.model_validate(ats_result)

    def _build_job_match_response(
        self,
        job_match_result: JobMatchResult | dict[str, Any] | None,
    ) -> JobMatchResponse | None:
        if job_match_result is None:
            return None

        if isinstance(job_match_result, JobMatchResult):
            return JobMatchResponse(
                overall_score=job_match_result.overall_score,
                text_similarity_score=job_match_result.text_similarity_score,
                skill_match_score=job_match_result.skill_match_score,
                matched_skills=list(job_match_result.matched_skills),
                missing_skills=list(job_match_result.missing_skills),
                explanation=job_match_result.explanation,
            )

        if not job_match_result:
            return None
        return JobMatchResponse.model_validate(job_match_result)

    def _build_suggestion_responses(
        self,
        suggestion_result: SuggestionResult | list[dict[str, Any]] | None,
    ) -> list[ImprovementSuggestionResponse]:
        if suggestion_result is None:
            return []

        if isinstance(suggestion_result, SuggestionResult):
            return [
                ImprovementSuggestionResponse(
                    code=suggestion.code,
                    category=suggestion.category,
                    priority=suggestion.priority,
                    title=suggestion.title,
                    reason=suggestion.reason,
                    action=suggestion.action,
                )
                for suggestion in suggestion_result.suggestions
            ]

        return [
            ImprovementSuggestionResponse.model_validate(suggestion)
            for suggestion in suggestion_result
        ]

    def _build_canonical_report(
        self,
        *,
        score: float,
        breakdown: dict[str, float],
        suggestions: list[ImprovementSuggestionResponse],
        ats: AtsAnalysisResponse | None,
        job_match: JobMatchResponse | None,
    ) -> CanonicalAnalysisReportResponse:
        matched_skills = list(job_match.matched_skills) if job_match is not None else []
        missing_skills = list(job_match.missing_skills) if job_match is not None else []
        ats_warnings = list(ats.warnings) if ats is not None else []

        return CanonicalAnalysisReportResponse(
            score=round(score, 2),
            breakdown=dict(breakdown),
            strengths=self._build_strengths(
                breakdown=breakdown,
                matched_skills=matched_skills,
                ats=ats,
            ),
            weaknesses=self._build_weaknesses(
                breakdown=breakdown,
                missing_skills=missing_skills,
                ats=ats,
            ),
            suggestions=list(suggestions),
            ats_warnings=ats_warnings,
            matched_skills=matched_skills,
            missing_skills=missing_skills,
        )

    def _build_strengths(
        self,
        *,
        breakdown: dict[str, float],
        matched_skills: list[str],
        ats: AtsAnalysisResponse | None,
    ) -> list[str]:
        strengths: list[str] = []

        if matched_skills:
            self._append_unique(
                strengths,
                f"Matched role-relevant skills: {', '.join(matched_skills[:5])}.",
            )
        if breakdown.get("experience", 0.0) >= 18.0:
            self._append_unique(
                strengths,
                "Experience depth is a strong signal in this report.",
            )
        if breakdown.get("projects", 0.0) >= 10.0:
            self._append_unique(
                strengths,
                "Projects add credible hands-on evidence.",
            )
        if breakdown.get("education", 0.0) >= 10.0:
            self._append_unique(
                strengths,
                "Education coverage meets the evaluated bar.",
            )
        if ats is not None and ats.score >= 9.0 and not ats.warnings:
            self._append_unique(
                strengths,
                "ATS readability looks strong with no active warnings.",
            )
        if not strengths and breakdown.get("skills", 0.0) >= 20.0:
            self._append_unique(
                strengths,
                "Core skills coverage is a useful baseline strength.",
            )

        return strengths[:5]

    def _build_weaknesses(
        self,
        *,
        breakdown: dict[str, float],
        missing_skills: list[str],
        ats: AtsAnalysisResponse | None,
    ) -> list[str]:
        weaknesses: list[str] = []

        if missing_skills:
            self._append_unique(
                weaknesses,
                f"Missing target skills: {', '.join(missing_skills[:5])}.",
            )

        if ats is not None:
            ordered_warnings = sorted(
                ats.warnings,
                key=lambda warning: (
                    self.ATS_SEVERITY_ORDER.get(warning.severity, 99),
                    warning.code,
                ),
            )
            for warning in ordered_warnings[:3]:
                self._append_unique(weaknesses, f"ATS warning: {warning.message}")

        if breakdown.get("projects", 0.0) == 0.0:
            self._append_unique(
                weaknesses,
                "Project evidence is missing from the evaluated content.",
            )
        elif breakdown.get("projects", 0.0) < 10.0:
            self._append_unique(
                weaknesses,
                "Project details are still thin compared with stronger resumes.",
            )

        if breakdown.get("experience", 0.0) < 15.0:
            self._append_unique(
                weaknesses,
                "Experience depth could be stronger for this evaluation.",
            )
        if breakdown.get("skills", 0.0) < 20.0 and not missing_skills:
            self._append_unique(
                weaknesses,
                "Skills coverage is still limited for the evaluated role.",
            )

        return weaknesses[:5]

    def _current_analysis_artifacts(
        self,
        record: Resume,
        report: AnalysisReport | None,
    ) -> list[AnalysisArtifact]:
        resume_only_artifacts = [
            artifact
            for artifact in getattr(record, "artifacts", [])
            if getattr(artifact, "analysis_report", None) is None
            and getattr(artifact, "analysis_report_id", None) is None
        ]
        if report is None:
            return resume_only_artifacts
        return resume_only_artifacts + list(report.artifacts)

    def _candidate_name_from_profile(
        self,
        profile_source: ExtractedProfile | StructuredResumeProfile | None,
    ) -> str | None:
        if profile_source is None:
            return None
        return getattr(profile_source, "candidate_name", None)

    def _guess_candidate_name(self, extracted_text: str) -> str | None:
        first_non_empty_line = next(
            (line.strip() for line in extracted_text.splitlines() if line.strip()),
            "",
        )
        return first_non_empty_line[:120] or None

    def _guess_content_type(self, file_name: str) -> str | None:
        extension_map = {
            ".pdf": "application/pdf",
            ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            ".txt": "text/plain",
        }
        return extension_map.get(Path(file_name).suffix.lower())

    def _tokenize(self, text: str) -> list[str]:
        return re.findall(r"[A-Za-z0-9+#.]+", text.lower())

    def _append_unique(self, values: list[str], value: str) -> None:
        normalized_value = value.casefold()
        if normalized_value not in {item.casefold() for item in values}:
            values.append(value)

