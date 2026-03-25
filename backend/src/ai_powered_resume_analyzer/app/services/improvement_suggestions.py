from __future__ import annotations

from dataclasses import asdict, dataclass, field
import re

from .ai_extension_points import (
    ARTIFACT_STAGE_SUGGESTION_GENERATION,
    PipelineArtifact,
    PipelineStepResult,
)
from .ats_compatibility import AtsCheckResult
from .profile_extraction import StructuredResumeProfile
from .scoring import ResumeScoreResult


@dataclass(slots=True)
class ImprovementSuggestion:
    """Single actionable coaching suggestion derived from analysis signals."""

    code: str
    category: str
    priority: str
    title: str
    reason: str
    action: str


@dataclass(slots=True)
class SuggestionResult:
    """Rule-based improvement suggestions returned to the API layer."""

    suggestions: list[ImprovementSuggestion] = field(default_factory=list)


class ResumeImprovementSuggestionService:
    """Translate ATS warnings and score gaps into concrete next-step advice."""

    PROVIDER_NAME = "rule_based_suggestion_generator"
    PROVIDER_VERSION = "1.0"
    MAX_SUGGESTIONS = 5
    PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}
    METRIC_PATTERN = re.compile(r"\d")

    def generate(
        self,
        profile: StructuredResumeProfile,
        score_result: ResumeScoreResult,
        ats_result: AtsCheckResult | None = None,
    ) -> SuggestionResult:
        return self.generate_with_artifact(
            profile=profile,
            score_result=score_result,
            ats_result=ats_result,
        ).value

    def generate_with_artifact(
        self,
        profile: StructuredResumeProfile,
        score_result: ResumeScoreResult,
        ats_result: AtsCheckResult | None = None,
    ) -> PipelineStepResult[SuggestionResult]:
        suggestions: list[ImprovementSuggestion] = []
        suggestions.extend(self._suggest_from_ats(ats_result))
        suggestions.extend(self._suggest_from_score_gaps(profile, score_result))

        deduplicated_suggestions = self._deduplicate_suggestions(suggestions)
        ordered_suggestions = sorted(
            deduplicated_suggestions,
            key=lambda suggestion: self.PRIORITY_ORDER.get(suggestion.priority, 99),
        )
        result = SuggestionResult(suggestions=ordered_suggestions[: self.MAX_SUGGESTIONS])
        artifact = PipelineArtifact(
            stage=ARTIFACT_STAGE_SUGGESTION_GENERATION,
            provider=self.PROVIDER_NAME,
            provider_version=self.PROVIDER_VERSION,
            payload={"suggestion_result": asdict(result)},
            artifact_metadata={
                "generated_suggestion_count": len(result.suggestions),
                "missing_keyword_count": len(score_result.missing_keywords),
                "ats_warning_count": len(ats_result.warnings) if ats_result is not None else 0,
            },
        )
        return PipelineStepResult(value=result, artifact=artifact)

    def _suggest_from_score_gaps(
        self,
        profile: StructuredResumeProfile,
        score_result: ResumeScoreResult,
    ) -> list[ImprovementSuggestion]:
        suggestions: list[ImprovementSuggestion] = []
        breakdown = score_result.score_breakdown
        missing_keywords = score_result.missing_keywords[:5]

        if missing_keywords:
            suggestions.append(
                ImprovementSuggestion(
                    code="add_relevant_skills",
                    category="skills",
                    priority="high",
                    title="Add missing role-relevant skills",
                    reason=(
                        "The resume does not mention some skills emphasized by the target role: "
                        f"{', '.join(missing_keywords)}."
                    ),
                    action=(
                        "Add only the skills you genuinely have, and reinforce them inside experience "
                        "or project bullets instead of listing them once in isolation."
                    ),
                )
            )
        elif breakdown.get("skills", 0.0) < 20.0 and len(profile.skills) < 5:
            suggestions.append(
                ImprovementSuggestion(
                    code="expand_skills_coverage",
                    category="skills",
                    priority="medium",
                    title="Broaden the skills coverage",
                    reason="The skills section looks thin compared with the rest of the resume.",
                    action=(
                        "Add a focused technical skills section that groups languages, frameworks, "
                        "databases, cloud tools, and testing tools you actually use."
                    ),
                )
            )

        if profile.experience and not self._has_measurable_achievements(profile.experience):
            suggestions.append(
                ImprovementSuggestion(
                    code="add_measurable_achievements",
                    category="experience",
                    priority="medium",
                    title="Quantify the impact of experience bullets",
                    reason="Experience entries are present, but they do not show measurable outcomes or scale.",
                    action=(
                        "Rewrite 2-3 bullets using action + tool + result, such as reduced latency by 35%, "
                        "automated 20+ manual steps, or supported 10k+ monthly users."
                    ),
                )
            )

        if not profile.projects:
            suggestions.append(
                ImprovementSuggestion(
                    code="add_relevant_projects",
                    category="projects",
                    priority="medium",
                    title="Add relevant projects",
                    reason="No project section was found, so the resume misses a place to prove hands-on skills.",
                    action=(
                        "Add 1-2 projects relevant to the target role and describe the problem, stack, "
                        "your contribution, and the result or learning outcome."
                    ),
                )
            )
        elif breakdown.get("projects", 0.0) < 10.0 or self._projects_need_more_detail(profile.projects):
            suggestions.append(
                ImprovementSuggestion(
                    code="improve_project_details",
                    category="projects",
                    priority="medium",
                    title="Strengthen project details",
                    reason="Projects were found, but they look too brief to show technical depth or business impact.",
                    action=(
                        "For each project, mention what you built, the technologies used, why it mattered, "
                        "and at least one measurable result or clear outcome."
                    ),
                )
            )

        return suggestions

    def _suggest_from_ats(self, ats_result: AtsCheckResult | None) -> list[ImprovementSuggestion]:
        if ats_result is None:
            return []

        warning_codes = {warning.code for warning in ats_result.warnings}
        suggestions: list[ImprovementSuggestion] = []

        missing_contact_fields: list[str] = []
        if "missing_candidate_name" in warning_codes:
            missing_contact_fields.append("full name")
        if "missing_email" in warning_codes:
            missing_contact_fields.append("email")
        if "missing_phone" in warning_codes:
            missing_contact_fields.append("phone number")
        if missing_contact_fields:
            suggestions.append(
                ImprovementSuggestion(
                    code="complete_contact_details",
                    category="ats",
                    priority="high",
                    title="Complete the resume header",
                    reason=(
                        "ATS checks could not reliably find these contact details: "
                        f"{', '.join(missing_contact_fields)}."
                    ),
                    action="Place your name, email, and phone number in plain text at the top of the resume.",
                )
            )

        if "missing_skills_section" in warning_codes:
            suggestions.append(
                ImprovementSuggestion(
                    code="add_skills_section",
                    category="ats",
                    priority="medium",
                    title="Add a dedicated skills section",
                    reason="ATS could not identify a clear skills section.",
                    action=(
                        "Create a simple skills section with role-relevant tools grouped in plain text, "
                        "such as Languages, Frameworks, Databases, and Cloud."
                    ),
                )
            )

        if "missing_experience_section" in warning_codes:
            suggestions.append(
                ImprovementSuggestion(
                    code="add_experience_section",
                    category="ats",
                    priority="high",
                    title="Add a clear experience section",
                    reason="ATS could not identify a recognizable work experience section.",
                    action=(
                        "Add a reverse-chronological experience section with job title, employer, dates, "
                        "and bullet points describing impact."
                    ),
                )
            )

        if "missing_education_section" in warning_codes:
            suggestions.append(
                ImprovementSuggestion(
                    code="add_education_section",
                    category="ats",
                    priority="medium",
                    title="Add an education section",
                    reason="ATS could not identify an education section.",
                    action=(
                        "List your degree, institution, and graduation year or add relevant certifications "
                        "if formal education is not the strongest signal."
                    ),
                )
            )

        if {"possible_multi_column_layout", "suspicious_formatting"} & warning_codes:
            suggestions.append(
                ImprovementSuggestion(
                    code="simplify_formatting",
                    category="ats",
                    priority="medium",
                    title="Simplify the layout for ATS readability",
                    reason="The layout appears separator-heavy or formatting-heavy for ATS parsing.",
                    action=(
                        "Use a single-column layout, standard headings, and plain text instead of tables, "
                        "text boxes, or separator-heavy rows."
                    ),
                )
            )

        if "low_extractability" in warning_codes:
            suggestions.append(
                ImprovementSuggestion(
                    code="improve_extractability",
                    category="ats",
                    priority="high",
                    title="Improve text extractability",
                    reason="The parser struggled to recover readable structure from the resume.",
                    action=(
                        "Avoid image-only content, decorative icons, unusual fonts, and complex layouts. "
                        "Export the resume as a standard text-based PDF or DOCX."
                    ),
                )
            )

        if "resume_too_short" in warning_codes:
            suggestions.append(
                ImprovementSuggestion(
                    code="expand_resume_detail",
                    category="content",
                    priority="medium",
                    title="Add more evidence of your work",
                    reason="The resume is very short, so it may not provide enough context for screening.",
                    action=(
                        "Add concrete bullets for experience and projects, including responsibilities, tools, "
                        "and outcomes, so the resume better represents your actual work."
                    ),
                )
            )

        if "resume_too_long" in warning_codes:
            suggestions.append(
                ImprovementSuggestion(
                    code="trim_resume_length",
                    category="content",
                    priority="medium",
                    title="Trim low-value content",
                    reason="The resume is long enough to become harder to scan quickly.",
                    action=(
                        "Condense older or less relevant bullets, remove repetition, and keep the strongest, "
                        "most role-relevant evidence near the top."
                    ),
                )
            )

        return suggestions

    def _has_measurable_achievements(self, experience_entries: list[str]) -> bool:
        return any(self.METRIC_PATTERN.search(entry) for entry in experience_entries)

    def _projects_need_more_detail(self, project_entries: list[str]) -> bool:
        if not project_entries:
            return False
        short_entries = sum(len(entry.split()) < 5 for entry in project_entries)
        return short_entries >= max(1, len(project_entries))

    def _deduplicate_suggestions(
        self,
        suggestions: list[ImprovementSuggestion],
    ) -> list[ImprovementSuggestion]:
        deduplicated: list[ImprovementSuggestion] = []
        seen_codes: set[str] = set()
        for suggestion in suggestions:
            if suggestion.code in seen_codes:
                continue
            seen_codes.add(suggestion.code)
            deduplicated.append(suggestion)
        return deduplicated
