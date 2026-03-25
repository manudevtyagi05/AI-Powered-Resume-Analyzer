from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Generic, Protocol, TypeVar

if TYPE_CHECKING:
    from .ats_compatibility import AtsCheckResult
    from .improvement_suggestions import SuggestionResult
    from .job_description_matching import JobMatchResult
    from .profile_extraction import StructuredResumeProfile
    from .scoring import ResumeScoreResult


ARTIFACT_STATUS_COMPLETED = "completed"
ARTIFACT_STATUS_SKIPPED = "skipped"

ARTIFACT_STAGE_PROFILE_EXTRACTION = "profile_extraction"
ARTIFACT_STAGE_JOB_MATCHING = "job_matching"
ARTIFACT_STAGE_SUGGESTION_GENERATION = "suggestion_generation"

T = TypeVar("T")


@dataclass(slots=True)
class PipelineArtifact:
    """Serializable description of an intermediate AI-capable pipeline step."""

    stage: str
    provider: str
    status: str = ARTIFACT_STATUS_COMPLETED
    provider_version: str | None = None
    model_name: str | None = None
    payload: dict[str, Any] = field(default_factory=dict)
    artifact_metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class PipelineStepResult(Generic[T]):
    """Wrap a service result together with its persisted artifact payload."""

    value: T
    artifact: PipelineArtifact


class ResumeProfileExtractor(Protocol):
    """Stable contract for turning resume text into a structured profile."""

    def extract_with_artifact(self, text: str) -> PipelineStepResult["StructuredResumeProfile"]:
        """Return the extracted profile together with provider metadata."""


class ResumeSuggestionGenerator(Protocol):
    """Stable contract for deriving resume suggestions from analysis signals."""

    def generate_with_artifact(
        self,
        profile: "StructuredResumeProfile",
        score_result: "ResumeScoreResult",
        ats_result: "AtsCheckResult | None" = None,
    ) -> PipelineStepResult["SuggestionResult"]:
        """Return suggestions together with provider metadata."""


class ResumeMatcher(Protocol):
    """Stable contract for comparing resume content to a target role."""

    def match_with_artifact(
        self,
        resume_text: str,
        profile: "StructuredResumeProfile",
        job_description_text: str,
    ) -> PipelineStepResult["JobMatchResult | None"]:
        """Return a match result together with provider metadata."""
