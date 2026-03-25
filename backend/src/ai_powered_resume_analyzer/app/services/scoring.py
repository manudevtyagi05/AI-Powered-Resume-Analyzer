from __future__ import annotations

from dataclasses import dataclass, field
import re

from .profile_extraction import ResumeProfileExtractionService, StructuredResumeProfile


@dataclass(slots=True)
class ResumeScoreResult:
    """Deterministic weighted scoring output for a resume."""

    total_score: float
    score_breakdown: dict[str, float] = field(default_factory=dict)
    matched_keywords: list[str] = field(default_factory=list)
    missing_keywords: list[str] = field(default_factory=list)
    explanation: str = ""


class ResumeScoringService:
    """Compute an explainable weighted score from structured resume data."""

    WEIGHTS = {
        "skills": 40.0,
        "experience": 25.0,
        "projects": 15.0,
        "education": 10.0,
        "ats_compatibility": 10.0,
    }
    EXPERIENCE_PATTERN = re.compile(
        r"(\d+(?:\.\d+)?)\+?\s*(?:years|year|yrs|yr)\b",
        flags=re.IGNORECASE,
    )
    EDUCATION_LEVELS = {
        "master": ("master", "mtech", "m tech", "ms", "msc", "mba"),
        "bachelor": ("bachelor", "btech", "b tech", "bs", "bsc", "be"),
        "degree": ("degree",),
    }

    def score_resume(
        self,
        resume_text: str,
        profile: StructuredResumeProfile,
        job_description: str = "",
        ats_score: float | None = None,
    ) -> ResumeScoreResult:
        target_skills = self._extract_target_skills(job_description)
        matched_skills, missing_skills, skills_score = self._score_skills(
            profile.skills,
            target_skills,
        )
        required_years = self._extract_required_years(job_description)
        required_education = self._extract_required_education(job_description)

        breakdown = {
            "skills": round(skills_score, 2),
            "experience": round(
                self._score_experience(profile, required_years),
                2,
            ),
            "projects": round(self._score_projects(profile, target_skills), 2),
            "education": round(
                self._score_education(profile, required_education),
                2,
            ),
            "ats_compatibility": round(
                ats_score if ats_score is not None else self._score_ats_compatibility(profile),
                2,
            ),
        }
        total_score = round(sum(breakdown.values()), 2)

        if matched_skills or missing_skills:
            matched_keywords = matched_skills
            missing_keywords = missing_skills
        else:
            matched_keywords, missing_keywords = self._token_overlap(
                resume_text,
                job_description,
            )

        explanation = self._build_explanation(
            profile=profile,
            total_score=total_score,
            breakdown=breakdown,
            matched_keywords=matched_keywords,
            missing_keywords=missing_keywords,
        )
        return ResumeScoreResult(
            total_score=total_score,
            score_breakdown=breakdown,
            matched_keywords=matched_keywords,
            missing_keywords=missing_keywords,
            explanation=explanation,
        )

    def _score_skills(
        self,
        resume_skills: list[str],
        target_skills: list[str],
    ) -> tuple[list[str], list[str], float]:
        if target_skills:
            normalized_resume_skills = {
                self._normalize_skill_key(skill): skill for skill in resume_skills
            }
            matched_skills = [
                skill
                for skill in target_skills
                if self._normalize_skill_key(skill) in normalized_resume_skills
            ]
            missing_skills = [
                skill
                for skill in target_skills
                if self._normalize_skill_key(skill) not in normalized_resume_skills
            ]
            score = self.WEIGHTS["skills"] * (len(matched_skills) / len(target_skills))
            return matched_skills, missing_skills, score

        if not resume_skills:
            return [], [], 0.0

        skill_coverage = min(len(resume_skills), 5) / 5
        score = self.WEIGHTS["skills"] * skill_coverage
        return list(resume_skills[:15]), [], score

    def _score_experience(
        self,
        profile: StructuredResumeProfile,
        required_years: float | None,
    ) -> float:
        years = profile.experience_years or 0.0
        experience_entries = len(profile.experience)

        if required_years is not None:
            if years >= required_years:
                base_score = 20.0
            elif years >= max(required_years - 1, 0.0):
                base_score = 16.0
            elif years > 0:
                base_score = 10.0
            else:
                base_score = 0.0
        else:
            if years >= 5:
                base_score = 18.0
            elif years >= 3:
                base_score = 15.0
            elif years >= 1:
                base_score = 10.0
            elif experience_entries > 0:
                base_score = 6.0
            else:
                base_score = 0.0

        if experience_entries >= 2:
            bonus = 5.0
        elif experience_entries == 1:
            bonus = 3.0
        elif years > 0:
            bonus = 2.0
        else:
            bonus = 0.0

        return min(self.WEIGHTS["experience"], base_score + bonus)

    def _score_projects(
        self,
        profile: StructuredResumeProfile,
        target_skills: list[str],
    ) -> float:
        project_count = len(profile.projects)
        if project_count == 0:
            return 0.0

        if project_count == 1:
            base_score = 7.0
        elif project_count == 2:
            base_score = 11.0
        else:
            base_score = 13.0

        project_text = self._normalize_skill_key(" ".join(profile.projects))
        relevant_mentions = 0
        for skill in target_skills:
            normalized_skill = self._normalize_skill_key(skill)
            pattern = rf"(?<![a-z0-9]){re.escape(normalized_skill)}(?![a-z0-9])"
            if re.search(pattern, project_text):
                relevant_mentions += 1

        bonus = min(float(relevant_mentions), 2.0)
        if not target_skills:
            bonus = min(float(project_count), 2.0)

        return min(self.WEIGHTS["projects"], base_score + bonus)

    def _score_education(
        self,
        profile: StructuredResumeProfile,
        required_education: str | None,
    ) -> float:
        if not profile.education:
            return 0.0

        education_text = self._normalize_skill_key(" ".join(profile.education))
        has_degree = self._contains_any_keyword(
            education_text,
            self.EDUCATION_LEVELS["bachelor"] + self.EDUCATION_LEVELS["master"],
        )

        if required_education is None:
            return self.WEIGHTS["education"] if has_degree else 6.0

        if required_education == "degree":
            return self.WEIGHTS["education"]

        if self._contains_any_keyword(
            education_text,
            self.EDUCATION_LEVELS[required_education],
        ):
            return self.WEIGHTS["education"]

        if required_education == "bachelor" and self._contains_any_keyword(
            education_text,
            self.EDUCATION_LEVELS["master"],
        ):
            return self.WEIGHTS["education"]

        return 4.0

    def _score_ats_compatibility(self, profile: StructuredResumeProfile) -> float:
        score = 0.0
        if profile.candidate_name:
            score += 2.0
        if profile.email:
            score += 2.0
        if profile.phone:
            score += 1.0
        if profile.summary:
            score += 1.0
        if profile.skills:
            score += 2.0
        if profile.experience or profile.education:
            score += 2.0
        return min(self.WEIGHTS["ats_compatibility"], score)

    def _extract_target_skills(self, job_description: str) -> list[str]:
        if not job_description.strip():
            return []

        normalized_job_description = self._normalize_skill_key(job_description)
        ordered_matches: list[tuple[int, str]] = []
        for keyword, display_name in ResumeProfileExtractionService.SKILL_KEYWORDS.items():
            pattern = rf"(?<![a-z0-9]){re.escape(keyword)}(?![a-z0-9])"
            match = re.search(pattern, normalized_job_description)
            if match is not None:
                ordered_matches.append((match.start(), display_name))

        target_skills: list[str] = []
        for _, display_name in sorted(ordered_matches, key=lambda item: item[0]):
            self._append_unique(target_skills, display_name)
        return target_skills

    def _extract_required_years(self, job_description: str) -> float | None:
        matches = self.EXPERIENCE_PATTERN.findall(job_description)
        if not matches:
            return None
        return max(float(match) for match in matches)

    def _extract_required_education(self, job_description: str) -> str | None:
        normalized_description = self._normalize_skill_key(job_description)
        for education_level in ("master", "bachelor", "degree"):
            if self._contains_any_keyword(
                normalized_description,
                self.EDUCATION_LEVELS[education_level],
            ):
                return education_level
        return None

    def _token_overlap(
        self,
        resume_text: str,
        job_description: str,
    ) -> tuple[list[str], list[str]]:
        if not job_description.strip():
            return [], []

        resume_tokens = set(self._tokenize(resume_text))
        job_tokens = set(self._tokenize(job_description))
        matched = sorted(resume_tokens & job_tokens)
        missing = sorted(job_tokens - resume_tokens)
        return matched[:15], missing[:15]

    def _build_explanation(
        self,
        profile: StructuredResumeProfile,
        total_score: float,
        breakdown: dict[str, float],
        matched_keywords: list[str],
        missing_keywords: list[str],
    ) -> str:
        display_name = profile.candidate_name or "Candidate"
        explanation = (
            f"{display_name} scored {total_score:.2f}/100. "
            f"Skills {breakdown['skills']:.2f}/40, "
            f"Experience {breakdown['experience']:.2f}/25, "
            f"Projects {breakdown['projects']:.2f}/15, "
            f"Education {breakdown['education']:.2f}/10, "
            f"ATS compatibility {breakdown['ats_compatibility']:.2f}/10."
        )
        if matched_keywords:
            explanation += f" Matched keywords: {', '.join(matched_keywords)}."
        if missing_keywords:
            explanation += f" Missing keywords: {', '.join(missing_keywords)}."
        return explanation

    def _contains_any_keyword(self, text: str, keywords: tuple[str, ...]) -> bool:
        return any(
            re.search(rf"(?<![a-z0-9]){re.escape(keyword)}(?![a-z0-9])", text)
            for keyword in keywords
        )

    def _normalize_skill_key(self, value: str) -> str:
        return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()

    def _tokenize(self, text: str) -> list[str]:
        return re.findall(r"[A-Za-z0-9+#.]+", text.lower())

    def _append_unique(self, values: list[str], value: str) -> None:
        if value.casefold() not in {item.casefold() for item in values}:
            values.append(value)
