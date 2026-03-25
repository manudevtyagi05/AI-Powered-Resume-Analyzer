from ai_powered_resume_analyzer.app.services.profile_extraction import (
    ResumeProfileExtractionService,
)


def test_profile_extraction_parses_structured_resume_sections() -> None:
    service = ResumeProfileExtractionService()
    resume_text = """JANE DOE
jane.doe@example.com | +1 (555) 123-4567 | linkedin.com/in/janedoe

Professional Summary
Backend engineer with 5+ years of experience building Python APIs and AWS services.

Skills
Python, FastAPI, SQLAlchemy, PostgreSQL
AWS | Docker | Git

Education
B.Tech in Computer Science, ABC University, 2020

Experience
Senior Software Engineer, Example Corp, 2022-Present
Software Engineer, Startup Inc, 2020-2022

Projects
Resume Analyzer Platform
Skill Matching API

Certifications
AWS Certified Developer - Associate
"""

    profile = service.extract(resume_text)

    assert profile.candidate_name == "Jane Doe"
    assert profile.email == "jane.doe@example.com"
    assert profile.phone == "+1 (555) 123-4567"
    assert profile.summary == "Backend engineer with 5+ years of experience building Python APIs and AWS services."
    assert profile.skills == [
        "Python",
        "FastAPI",
        "SQLAlchemy",
        "PostgreSQL",
        "AWS",
        "Docker",
        "Git",
    ]
    assert profile.education == ["B.Tech in Computer Science, ABC University, 2020"]
    assert profile.experience == [
        "Senior Software Engineer, Example Corp, 2022-Present",
        "Software Engineer, Startup Inc, 2020-2022",
    ]
    assert profile.projects == ["Resume Analyzer Platform", "Skill Matching API"]
    assert profile.certifications == ["AWS Certified Developer - Associate"]
    assert profile.experience_years == 5.0


def test_profile_extraction_infers_summary_and_supports_section_aliases() -> None:
    service = ResumeProfileExtractionService()
    resume_text = """Jane Doe
jane.doe@example.com
Backend engineer focused on Python APIs, cloud systems, and workflow automation for distributed teams.

Technical Skills: Python, Django, AWS
Work History - Senior Engineer, Example Corp
Academic Background
B.Sc. in Computer Science, ABC University
Certifications | AWS Certified Developer
"""

    profile = service.extract(resume_text)

    assert profile.candidate_name == "Jane Doe"
    assert profile.email == "jane.doe@example.com"
    assert (
        profile.summary
        == "Backend engineer focused on Python APIs, cloud systems, and workflow automation for distributed teams."
    )
    assert profile.skills == ["Python", "Django", "AWS"]
    assert profile.experience == ["Senior Engineer, Example Corp"]
    assert profile.education == ["B.Sc. in Computer Science, ABC University"]
    assert profile.certifications == ["AWS Certified Developer"]


def test_profile_extraction_detects_keyword_skills_and_deduplicates_entries() -> None:
    service = ResumeProfileExtractionService()
    resume_text = """JANE DOE
jane.doe@example.com | +1 555-123-4567

Experience
Built Python APIs with FastAPI and Docker on AWS for 7+ years.

Projects
Machine learning pipeline using scikit learn, NumPy, and pandas.

Skills
Languages: Python, FastAPI, PYTHON, Leading cross-functional backend delivery across enterprise programs.
"""

    profile = service.extract(resume_text)

    assert profile.candidate_name == "Jane Doe"
    assert profile.phone == "+1 555-123-4567"
    assert profile.experience_years == 7.0
    assert "Python" in profile.skills
    assert profile.skills.count("Python") == 1
    assert "FastAPI" in profile.skills
    assert "AWS" in profile.skills
    assert "Docker" in profile.skills
    assert "Machine Learning" in profile.skills
    assert "scikit-learn" in profile.skills
    assert "NumPy" in profile.skills
    assert "Pandas" in profile.skills
    assert (
        "Leading cross-functional backend delivery across enterprise programs."
        not in profile.skills
    )
