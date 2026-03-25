from __future__ import annotations

from dataclasses import dataclass, field
import re

from .profile_extraction import StructuredResumeProfile


@dataclass(slots=True)
class AtsWarning:
    """Single ATS compatibility issue detected during resume analysis."""

    code: str
    severity: str
    message: str


@dataclass(slots=True)
class AtsCheckResult:
    """ATS compatibility result returned by the rule-based analyzer."""

    score: float
    warnings: list[AtsWarning] = field(default_factory=list)
    metrics: dict[str, float | int] = field(default_factory=dict)


class ResumeAtsCompatibilityService:
    """Detect resume traits that can reduce ATS readability or extractability."""

    SCORE_MAX = 10.0
    MIN_WORD_COUNT = 30
    MAX_WORD_COUNT = 1200
    PENALTIES = {
        "high": 2.5,
        "medium": 1.5,
        "low": 1.0,
    }
    WORD_PATTERN = re.compile(r"[A-Za-z0-9%+#.]+")
    SPECIAL_CHARACTER_PATTERN = re.compile(r"[^A-Za-z0-9\s.,()\-+/@:&]")

    def evaluate(
        self,
        raw_text: str,
        cleaned_text: str,
        profile: StructuredResumeProfile,
    ) -> AtsCheckResult:
        warnings: list[AtsWarning] = []
        warnings.extend(self._check_missing_sections(profile))
        warnings.extend(self._check_missing_contact_info(profile))
        warnings.extend(self._check_suspicious_formatting(raw_text))
        warnings.extend(self._check_low_extractability(raw_text, cleaned_text, profile))
        warnings.extend(self._check_abnormal_length(cleaned_text))

        deduplicated_warnings = self._deduplicate_warnings(warnings)
        metrics = self._build_metrics(raw_text, cleaned_text, profile, deduplicated_warnings)

        return AtsCheckResult(
            score=self._calculate_score(deduplicated_warnings),
            warnings=deduplicated_warnings,
            metrics=metrics,
        )

    def _check_missing_sections(
        self,
        profile: StructuredResumeProfile,
    ) -> list[AtsWarning]:
        warnings: list[AtsWarning] = []
        if not profile.skills:
            warnings.append(
                AtsWarning(
                    code="missing_skills_section",
                    severity="medium",
                    message="Skills section is missing or could not be identified.",
                )
            )
        if not profile.experience:
            warnings.append(
                AtsWarning(
                    code="missing_experience_section",
                    severity="medium",
                    message="Experience section is missing or could not be identified.",
                )
            )
        if not profile.education:
            warnings.append(
                AtsWarning(
                    code="missing_education_section",
                    severity="medium",
                    message="Education section is missing or could not be identified.",
                )
            )
        return warnings

    def _check_missing_contact_info(
        self,
        profile: StructuredResumeProfile,
    ) -> list[AtsWarning]:
        warnings: list[AtsWarning] = []
        if not profile.candidate_name:
            warnings.append(
                AtsWarning(
                    code="missing_candidate_name",
                    severity="medium",
                    message="Candidate name is missing from the resume header.",
                )
            )
        if not profile.email:
            warnings.append(
                AtsWarning(
                    code="missing_email",
                    severity="high",
                    message="Email address is missing, which can block recruiter follow-up.",
                )
            )
        if not profile.phone:
            warnings.append(
                AtsWarning(
                    code="missing_phone",
                    severity="medium",
                    message="Phone number is missing from the contact information.",
                )
            )
        return warnings

    def _check_suspicious_formatting(self, raw_text: str) -> list[AtsWarning]:
        lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
        if not lines:
            return []

        warnings: list[AtsWarning] = []
        separator_heavy_lines = sum(
            line.count("|") >= 2 or line.count("\t") >= 1
            for line in lines
        )
        short_lines = sum(len(line) <= 3 for line in lines)
        special_character_ratio = len(self.SPECIAL_CHARACTER_PATTERN.findall(raw_text)) / max(
            len(raw_text),
            1,
        )

        if separator_heavy_lines >= 2:
            warnings.append(
                AtsWarning(
                    code="possible_multi_column_layout",
                    severity="medium",
                    message="Formatting appears to rely on columns, tables, or separator-heavy lines.",
                )
            )

        if short_lines / max(len(lines), 1) > 0.35 or special_character_ratio > 0.15:
            warnings.append(
                AtsWarning(
                    code="suspicious_formatting",
                    severity="low",
                    message="Formatting looks irregular and may reduce ATS readability.",
                )
            )

        return warnings

    def _check_low_extractability(
        self,
        raw_text: str,
        cleaned_text: str,
        profile: StructuredResumeProfile,
    ) -> list[AtsWarning]:
        if not cleaned_text.strip():
            return [
                AtsWarning(
                    code="low_extractability",
                    severity="high",
                    message="Very little readable text could be extracted from the resume.",
                )
            ]

        warnings: list[AtsWarning] = []
        extractability_ratio = len(cleaned_text) / max(len(raw_text), 1)
        recognized_signal_count = sum(
            bool(value)
            for value in (
                profile.candidate_name,
                profile.email,
                profile.phone,
                profile.summary,
                profile.skills,
                profile.experience,
                profile.education,
            )
        )

        if len(raw_text.strip()) >= 200 and extractability_ratio < 0.5:
            warnings.append(
                AtsWarning(
                    code="low_extractability",
                    severity="high",
                    message="Only a limited portion of the original resume could be normalized into readable text.",
                )
            )
        elif self._count_words(cleaned_text) >= 80 and recognized_signal_count <= 2:
            warnings.append(
                AtsWarning(
                    code="low_extractability",
                    severity="medium",
                    message="Text was extracted, but very little structured content could be identified.",
                )
            )

        return warnings

    def _check_abnormal_length(self, cleaned_text: str) -> list[AtsWarning]:
        word_count = self._count_words(cleaned_text)
        if word_count == 0:
            return []

        if word_count < self.MIN_WORD_COUNT:
            return [
                AtsWarning(
                    code="resume_too_short",
                    severity="medium",
                    message="Resume content is unusually short and may undersell experience in ATS screening.",
                )
            ]

        if word_count > self.MAX_WORD_COUNT:
            return [
                AtsWarning(
                    code="resume_too_long",
                    severity="medium",
                    message="Resume content is unusually long and may be harder for recruiters and ATS systems to scan.",
                )
            ]

        return []

    def _build_metrics(
        self,
        raw_text: str,
        cleaned_text: str,
        profile: StructuredResumeProfile,
        warnings: list[AtsWarning],
    ) -> dict[str, float | int]:
        section_count = sum(
            bool(section)
            for section in (
                profile.summary,
                profile.skills,
                profile.education,
                profile.experience,
                profile.projects,
                profile.certifications,
            )
        )
        contact_fields_found = sum(
            bool(value)
            for value in (profile.candidate_name, profile.email, profile.phone)
        )

        return {
            "word_count": self._count_words(cleaned_text),
            "line_count": len([line for line in raw_text.splitlines() if line.strip()]),
            "section_count": section_count,
            "contact_fields_found": contact_fields_found,
            "extractability_ratio": round(len(cleaned_text) / max(len(raw_text), 1), 2),
            "warning_count": len(warnings),
        }

    def _calculate_score(self, warnings: list[AtsWarning]) -> float:
        score = self.SCORE_MAX - sum(
            self.PENALTIES.get(warning.severity, 1.0)
            for warning in warnings
        )
        return round(max(0.0, min(self.SCORE_MAX, score)), 2)

    def _count_words(self, text: str) -> int:
        return len(self.WORD_PATTERN.findall(text))

    def _deduplicate_warnings(self, warnings: list[AtsWarning]) -> list[AtsWarning]:
        deduplicated: list[AtsWarning] = []
        seen_codes: set[str] = set()
        for warning in warnings:
            if warning.code in seen_codes:
                continue
            seen_codes.add(warning.code)
            deduplicated.append(warning)
        return deduplicated
