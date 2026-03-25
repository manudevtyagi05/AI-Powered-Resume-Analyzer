from __future__ import annotations

from dataclasses import asdict, dataclass, field
import re

from .ai_extension_points import (
    ARTIFACT_STAGE_PROFILE_EXTRACTION,
    PipelineArtifact,
    PipelineStepResult,
)


@dataclass(slots=True)
class StructuredResumeProfile:
    """Structured candidate information extracted from resume text."""

    candidate_name: str | None = None
    email: str | None = None
    phone: str | None = None
    summary: str | None = None
    skills: list[str] = field(default_factory=list)
    education: list[str] = field(default_factory=list)
    experience: list[str] = field(default_factory=list)
    projects: list[str] = field(default_factory=list)
    certifications: list[str] = field(default_factory=list)
    experience_years: float | None = None


class ResumeProfileExtractionService:
    """Extract structured candidate fields from cleaned resume text."""

    PROVIDER_NAME = "rule_based_profile_extractor"
    PROVIDER_VERSION = "1.0"

    SECTION_ALIASES = {
        "summary": {
            "summary",
            "professional summary",
            "profile",
            "career summary",
            "objective",
        },
        "skills": {
            "skills",
            "technical skills",
            "core skills",
            "core competencies",
            "technical proficiencies",
            "technologies",
        },
        "education": {
            "education",
            "academic background",
            "academics",
            "qualifications",
        },
        "experience": {
            "experience",
            "work experience",
            "professional experience",
            "employment history",
            "work history",
        },
        "projects": {
            "projects",
            "personal projects",
            "selected projects",
            "project experience",
        },
        "certifications": {
            "certifications",
            "certification",
            "licenses",
            "certificates",
        },
    }
    SKILL_KEYWORDS = {
        "python": "Python",
        "fastapi": "FastAPI",
        "sqlalchemy": "SQLAlchemy",
        "postgresql": "PostgreSQL",
        "sql": "SQL",
        "aws": "AWS",
        "docker": "Docker",
        "git": "Git",
        "django": "Django",
        "flask": "Flask",
        "rest api": "REST API",
        "rest apis": "REST APIs",
        "ci cd": "CI/CD",
        "machine learning": "Machine Learning",
        "scikit learn": "scikit-learn",
        "spacy": "spaCy",
        "react": "React",
        "typescript": "TypeScript",
        "javascript": "JavaScript",
        "java": "Java",
        "kubernetes": "Kubernetes",
        "mongodb": "MongoDB",
        "pandas": "Pandas",
        "numpy": "NumPy",
    }
    PHONE_PATTERN = re.compile(
        r"(?:\+?\d{1,3}[\s().-]*)?(?:\(?\d{3}\)?[\s.-]*)\d{3}[\s.-]*\d{4}"
    )
    EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
    EXPERIENCE_YEARS_PATTERN = re.compile(
        r"(\d+(?:\.\d+)?)\+?\s*(?:years|year|yrs|yr)\b",
        flags=re.IGNORECASE,
    )
    SECTION_LABEL_PREFIX = re.compile(
        r"^(languages|frameworks|libraries|databases|tools|cloud|platforms|technologies)\s*:\s*",
        flags=re.IGNORECASE,
    )

    def extract(self, text: str) -> StructuredResumeProfile:
        return self.extract_with_artifact(text).value

    def extract_with_artifact(self, text: str) -> PipelineStepResult[StructuredResumeProfile]:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        sections = self._parse_sections(lines)

        profile = StructuredResumeProfile(
            candidate_name=self._extract_candidate_name(lines),
            email=self._extract_email(text),
            phone=self._extract_phone(text),
            summary=self._extract_summary(lines, sections),
            skills=self._extract_skills(text, sections.get("skills", [])),
            education=self._extract_list_section(sections.get("education", [])),
            experience=self._extract_list_section(sections.get("experience", [])),
            projects=self._extract_list_section(sections.get("projects", [])),
            certifications=self._extract_list_section(sections.get("certifications", [])),
            experience_years=self._extract_experience_years(text),
        )
        artifact = PipelineArtifact(
            stage=ARTIFACT_STAGE_PROFILE_EXTRACTION,
            provider=self.PROVIDER_NAME,
            provider_version=self.PROVIDER_VERSION,
            payload={"profile": asdict(profile)},
            artifact_metadata={
                "input_characters": len(text),
                "line_count": len(lines),
                "detected_sections": sorted(sections),
            },
        )
        return PipelineStepResult(value=profile, artifact=artifact)

    def _parse_sections(self, lines: list[str]) -> dict[str, list[str]]:
        sections = {section: [] for section in self.SECTION_ALIASES}
        current_section: str | None = None

        for line in lines:
            section_name, remainder = self._match_section_heading(line)
            if section_name is not None:
                current_section = section_name
                if remainder:
                    sections[current_section].append(self._clean_entry(remainder))
                continue

            if current_section is not None:
                cleaned_line = self._clean_entry(line)
                if cleaned_line:
                    sections[current_section].append(cleaned_line)

        return {key: value for key, value in sections.items() if value}

    def _match_section_heading(self, line: str) -> tuple[str | None, str]:
        for separator in (":", "-", "|"):
            if separator in line:
                heading, remainder = line.split(separator, 1)
                mapped_heading = self._map_heading(heading)
                if mapped_heading is not None:
                    return mapped_heading, remainder.strip()

        mapped_heading = self._map_heading(line)
        if mapped_heading is not None:
            return mapped_heading, ""
        return None, ""

    def _map_heading(self, value: str) -> str | None:
        normalized_value = self._normalize_heading(value)
        for section_name, aliases in self.SECTION_ALIASES.items():
            if normalized_value in aliases:
                return section_name
        return None

    def _normalize_heading(self, value: str) -> str:
        return re.sub(r"[^a-z]+", " ", value.lower()).strip()

    def _extract_candidate_name(self, lines: list[str]) -> str | None:
        for line in lines[:5]:
            if self._map_heading(line) is not None or self._looks_like_contact_line(line):
                continue
            if re.search(r"\d", line):
                continue

            words = re.findall(r"[A-Za-z][A-Za-z'\-]*", line)
            if not 2 <= len(words) <= 4:
                continue

            candidate_name = " ".join(words)
            if line.isupper():
                candidate_name = candidate_name.title()
            return candidate_name

        return None

    def _extract_email(self, text: str) -> str | None:
        match = self.EMAIL_PATTERN.search(text)
        return match.group(0) if match else None

    def _extract_phone(self, text: str) -> str | None:
        match = self.PHONE_PATTERN.search(text)
        if match is None:
            return None

        phone = match.group(0).strip(" |,;")
        digits = re.sub(r"\D", "", phone)
        if not 10 <= len(digits) <= 15:
            return None
        return re.sub(r"\s+", " ", phone)

    def _extract_summary(
        self,
        lines: list[str],
        sections: dict[str, list[str]],
    ) -> str | None:
        summary_lines = sections.get("summary", [])
        if summary_lines:
            return " ".join(summary_lines)

        inferred_lines: list[str] = []
        for line in lines[1:6]:
            if self._match_section_heading(line)[0] is not None:
                break
            if self._looks_like_contact_line(line):
                continue
            if len(line.split()) >= 6:
                inferred_lines.append(line)

        return " ".join(inferred_lines) or None

    def _extract_skills(self, text: str, skill_lines: list[str]) -> list[str]:
        skills: list[str] = []

        for line in skill_lines:
            cleaned_line = self.SECTION_LABEL_PREFIX.sub("", line)
            for part in re.split(r"[,|/;]", cleaned_line):
                self._append_skill(skills, part)

        normalized_text = self._normalize_skill_key(text)
        for keyword, display_name in sorted(
            self.SKILL_KEYWORDS.items(),
            key=lambda item: len(item[0]),
            reverse=True,
        ):
            pattern = rf"(?<![a-z0-9]){re.escape(keyword)}(?![a-z0-9])"
            if re.search(pattern, normalized_text):
                self._append_unique(skills, display_name)

        return skills

    def _append_skill(self, skills: list[str], candidate: str) -> None:
        cleaned_candidate = self._clean_entry(candidate)
        if not cleaned_candidate:
            return

        normalized_key = self._normalize_skill_key(cleaned_candidate)
        mapped_skill = self.SKILL_KEYWORDS.get(normalized_key)
        if mapped_skill is not None:
            self._append_unique(skills, mapped_skill)
            return

        if len(cleaned_candidate.split()) > 4 or cleaned_candidate.endswith("."):
            return

        self._append_unique(skills, cleaned_candidate)

    def _extract_list_section(self, lines: list[str]) -> list[str]:
        entries: list[str] = []
        for line in lines:
            cleaned_line = self._clean_entry(line)
            if cleaned_line:
                self._append_unique(entries, cleaned_line)
        return entries

    def _extract_experience_years(self, text: str) -> float | None:
        matches = self.EXPERIENCE_YEARS_PATTERN.findall(text)
        if not matches:
            return None
        return max(float(match) for match in matches)

    def _looks_like_contact_line(self, line: str) -> bool:
        lower_line = line.lower()
        return any(
            marker in lower_line
            for marker in ("@", "linkedin", "github", "http://", "https://", "www.")
        ) or self.PHONE_PATTERN.search(line) is not None

    def _normalize_skill_key(self, value: str) -> str:
        return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()

    def _clean_entry(self, value: str) -> str:
        value = re.sub(r"^[\-•*]+\s*", "", value)
        return re.sub(r"\s+", " ", value).strip()

    def _append_unique(self, values: list[str], value: str) -> None:
        normalized_value = value.casefold()
        if normalized_value not in {item.casefold() for item in values}:
            values.append(value)
