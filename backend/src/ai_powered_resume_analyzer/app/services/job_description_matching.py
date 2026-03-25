from __future__ import annotations

from dataclasses import asdict, dataclass, field
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .ai_extension_points import (
    ARTIFACT_STAGE_JOB_MATCHING,
    ARTIFACT_STATUS_SKIPPED,
    PipelineArtifact,
    PipelineStepResult,
)
from .profile_extraction import ResumeProfileExtractionService, StructuredResumeProfile


@dataclass(slots=True)
class JobMatchResult:
    """Structured result of matching a resume against a target job description."""

    overall_score: float
    text_similarity_score: float
    skill_match_score: float
    matched_skills: list[str] = field(default_factory=list)
    missing_skills: list[str] = field(default_factory=list)
    explanation: str = ""


class ResumeJobDescriptionMatchingService:
    """Compare resume content against a target role using text and shared-skill signals."""

    PROVIDER_NAME = "tfidf_skill_overlap_matcher"
    PROVIDER_VERSION = "1.0"
    TEXT_WEIGHT = 0.7
    SKILL_WEIGHT = 0.3
    WORD_PATTERN = re.compile(r"[A-Za-z0-9+#.]+")

    def match(
        self,
        resume_text: str,
        profile: StructuredResumeProfile,
        job_description_text: str,
    ) -> JobMatchResult | None:
        return self.match_with_artifact(
            resume_text=resume_text,
            profile=profile,
            job_description_text=job_description_text,
        ).value

    def match_with_artifact(
        self,
        resume_text: str,
        profile: StructuredResumeProfile,
        job_description_text: str,
    ) -> PipelineStepResult[JobMatchResult | None]:
        if not job_description_text.strip():
            artifact = PipelineArtifact(
                stage=ARTIFACT_STAGE_JOB_MATCHING,
                provider=self.PROVIDER_NAME,
                provider_version=self.PROVIDER_VERSION,
                status=ARTIFACT_STATUS_SKIPPED,
                payload={},
                artifact_metadata={"reason": "job_description_missing"},
            )
            return PipelineStepResult(value=None, artifact=artifact)

        cleaned_resume_text = self._normalize_text(resume_text)
        cleaned_job_text = self._normalize_text(job_description_text)

        text_similarity_score = self._calculate_text_similarity(
            cleaned_resume_text,
            cleaned_job_text,
        )
        matched_skills, missing_skills, skill_match_score = self._calculate_skill_match(
            profile,
            cleaned_resume_text,
            cleaned_job_text,
        )
        overall_score = self._calculate_overall_score(
            text_similarity_score=text_similarity_score,
            skill_match_score=skill_match_score,
            job_skills_present=bool(matched_skills or missing_skills),
        )

        result = JobMatchResult(
            overall_score=overall_score,
            text_similarity_score=text_similarity_score,
            skill_match_score=skill_match_score,
            matched_skills=matched_skills,
            missing_skills=missing_skills,
            explanation=self._build_explanation(
                overall_score=overall_score,
                text_similarity_score=text_similarity_score,
                skill_match_score=skill_match_score,
                matched_skills=matched_skills,
                missing_skills=missing_skills,
            ),
        )
        artifact = PipelineArtifact(
            stage=ARTIFACT_STAGE_JOB_MATCHING,
            provider=self.PROVIDER_NAME,
            provider_version=self.PROVIDER_VERSION,
            payload={"job_match": asdict(result)},
            artifact_metadata={
                "resume_characters": len(cleaned_resume_text),
                "job_description_characters": len(cleaned_job_text),
                "matched_skill_count": len(matched_skills),
                "missing_skill_count": len(missing_skills),
            },
        )
        return PipelineStepResult(value=result, artifact=artifact)

    def _calculate_text_similarity(self, resume_text: str, job_description_text: str) -> float:
        if not resume_text.strip() or not job_description_text.strip():
            return 0.0

        try:
            vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
            matrix = vectorizer.fit_transform([resume_text, job_description_text])
        except ValueError:
            return 0.0

        similarity = cosine_similarity(matrix[0:1], matrix[1:2])[0][0]
        return round(float(similarity) * 100, 2)

    def _calculate_skill_match(
        self,
        profile: StructuredResumeProfile,
        resume_text: str,
        job_description_text: str,
    ) -> tuple[list[str], list[str], float]:
        resume_skills = self._extract_resume_skills(profile, resume_text)
        job_skills = self._extract_shared_skills(job_description_text)

        if not job_skills:
            return [], [], 0.0

        normalized_resume_skills = {
            self._normalize_skill_key(skill): skill
            for skill in resume_skills
        }
        matched_skills = [
            skill
            for skill in job_skills
            if self._normalize_skill_key(skill) in normalized_resume_skills
        ]
        missing_skills = [
            skill
            for skill in job_skills
            if self._normalize_skill_key(skill) not in normalized_resume_skills
        ]
        skill_match_score = round((len(matched_skills) / len(job_skills)) * 100, 2)
        return matched_skills, missing_skills, skill_match_score

    def _extract_resume_skills(
        self,
        profile: StructuredResumeProfile,
        resume_text: str,
    ) -> list[str]:
        shared_resume_skills = self._extract_shared_skills(resume_text)
        skill_map = {
            self._normalize_skill_key(skill): skill
            for skill in shared_resume_skills
        }
        for skill in profile.skills:
            normalized_skill = self._normalize_skill_key(skill)
            if normalized_skill in {
                self._normalize_skill_key(display_name)
                for display_name in ResumeProfileExtractionService.SKILL_KEYWORDS.values()
            }:
                skill_map.setdefault(normalized_skill, skill)
        return list(skill_map.values())

    def _extract_shared_skills(self, text: str) -> list[str]:
        normalized_text = self._normalize_skill_key(text)
        ordered_matches: list[tuple[int, str]] = []
        for keyword, display_name in ResumeProfileExtractionService.SKILL_KEYWORDS.items():
            pattern = rf"(?<![a-z0-9]){re.escape(keyword)}(?![a-z0-9])"
            match = re.search(pattern, normalized_text)
            if match is not None:
                ordered_matches.append((match.start(), display_name))

        shared_skills: list[str] = []
        for _, display_name in sorted(ordered_matches, key=lambda item: item[0]):
            if display_name.casefold() not in {value.casefold() for value in shared_skills}:
                shared_skills.append(display_name)
        return shared_skills

    def _calculate_overall_score(
        self,
        text_similarity_score: float,
        skill_match_score: float,
        job_skills_present: bool,
    ) -> float:
        if not job_skills_present:
            return text_similarity_score
        return round(
            (text_similarity_score * self.TEXT_WEIGHT)
            + (skill_match_score * self.SKILL_WEIGHT),
            2,
        )

    def _build_explanation(
        self,
        overall_score: float,
        text_similarity_score: float,
        skill_match_score: float,
        matched_skills: list[str],
        missing_skills: list[str],
    ) -> str:
        explanation = (
            f"Overall job match {overall_score:.2f}/100. "
            f"Text similarity {text_similarity_score:.2f}/100."
        )
        if matched_skills or missing_skills:
            explanation += f" Shared skills match {skill_match_score:.2f}/100."
        else:
            explanation += " No shared skills from the built-in skill list were detected in the job description."
        if matched_skills:
            explanation += f" Matched skills: {', '.join(matched_skills)}."
        if missing_skills:
            explanation += f" Missing skills: {', '.join(missing_skills)}."
        return explanation

    def _normalize_text(self, text: str) -> str:
        return re.sub(r"\s+", " ", text).strip()

    def _normalize_skill_key(self, value: str) -> str:
        return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()
