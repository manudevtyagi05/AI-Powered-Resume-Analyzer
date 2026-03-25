from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from ..core.pipeline import ANALYSIS_STATUS_COMPLETED


class ResumeUploadResponse(BaseModel):
    """API response schema returned after a resume upload is stored."""

    id: int | None = None
    file_name: str
    stored_file_path: str
    content_type: str | None = None
    file_size_bytes: int
    processing_status: str
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class ExtractedProfileResponse(BaseModel):
    """Structured candidate profile returned by the analysis API."""

    candidate_name: str | None = None
    email: str | None = None
    phone: str | None = None
    summary: str | None = None
    skills: list[str] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    experience: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    experience_years: float | None = None

    model_config = ConfigDict(from_attributes=True)


class AnalysisArtifactResponse(BaseModel):
    """Intermediate pipeline artifact returned for observability and future upgrades."""

    id: int | None = None
    stage: str
    provider: str
    status: str
    provider_version: str | None = None
    model_name: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    artifact_metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class AtsWarningResponse(BaseModel):
    """Single ATS issue exposed to API consumers."""

    code: str
    severity: str
    message: str


class AtsAnalysisResponse(BaseModel):
    """ATS compatibility summary returned alongside the main score."""

    score: float = Field(default=0.0, ge=0, le=10)
    warnings: list[AtsWarningResponse] = Field(default_factory=list)
    metrics: dict[str, float | int] = Field(default_factory=dict)


class JobMatchResponse(BaseModel):
    """Job-description matching result returned by the analysis API."""

    overall_score: float = Field(default=0.0, ge=0, le=100)
    text_similarity_score: float = Field(default=0.0, ge=0, le=100)
    skill_match_score: float = Field(default=0.0, ge=0, le=100)
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    explanation: str | None = None


class ImprovementSuggestionResponse(BaseModel):
    """Actionable coaching suggestion returned by the analysis API."""

    code: str
    category: str
    priority: str
    title: str
    reason: str
    action: str


class CanonicalAnalysisReportResponse(BaseModel):
    """Shared analysis report payload returned by all analysis endpoints."""

    score: float = Field(default=0.0, ge=0, le=100)
    breakdown: dict[str, float] = Field(default_factory=dict)
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    suggestions: list[ImprovementSuggestionResponse] = Field(default_factory=list)
    ats_warnings: list[AtsWarningResponse] = Field(default_factory=list)
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)


class AnalysisCreateRequest(BaseModel):
    """Request body for creating a persisted analysis from an uploaded resume."""

    resume_id: int = Field(gt=0)
    job_description_text: str | None = None


class ResumeExtractionStateResponse(BaseModel):
    """Parsing/extraction visibility returned by the details API."""

    processing_status: str
    extraction_error: str | None = None
    raw_text_available: bool
    cleaned_text_available: bool
    extracted_text_preview: str = ""


class ResumeDetailsResponse(BaseModel):
    """Full persisted resume details returned by the details API."""

    id: int
    file_name: str
    stored_file_path: str
    content_type: str | None = None
    file_size_bytes: int
    extraction: ResumeExtractionStateResponse
    profile: ExtractedProfileResponse | None = None
    artifacts: list[AnalysisArtifactResponse] = Field(default_factory=list)
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class ResumeAnalysisResponse(BaseModel):
    """API response schema returned after analyzing a resume."""

    id: int | None = None
    file_name: str
    candidate_name: str | None = None
    processing_status: str = ANALYSIS_STATUS_COMPLETED
    error_message: str | None = None
    report: CanonicalAnalysisReportResponse
    score: float = Field(default=0.0, ge=0, le=100)
    score_breakdown: dict[str, float] = Field(default_factory=dict)
    score_explanation: str | None = None
    extracted_text_preview: str = ""
    profile: ExtractedProfileResponse | None = None
    ats: AtsAnalysisResponse | None = None
    job_match: JobMatchResponse | None = None
    improvement_suggestions: list[ImprovementSuggestionResponse] = Field(default_factory=list)
    artifacts: list[AnalysisArtifactResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class AnalysisReportResponse(ResumeAnalysisResponse):
    """Persisted full analysis response returned by the analyses endpoint."""

    id: int
    resume_id: int
    report_type: str
    job_description_text: str | None = None
    matched_keywords: list[str] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
