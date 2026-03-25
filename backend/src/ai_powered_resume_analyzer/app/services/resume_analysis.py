import logging

from ..schemas.resume import ResumeAnalysisResponse
from .ai_extension_points import ResumeMatcher, ResumeProfileExtractor, ResumeSuggestionGenerator
from .ats_compatibility import ResumeAtsCompatibilityService
from .improvement_suggestions import ResumeImprovementSuggestionService
from .job_description_matching import ResumeJobDescriptionMatchingService
from .parsing import ResumeParserService
from .profile_extraction import ResumeProfileExtractionService
from .scoring import ResumeScoringService
from .storage import ResumeStorageService

logger = logging.getLogger(__name__)


class ResumeAnalysisService:
    """Coordinate parsing, structured extraction, scoring, and response shaping."""

    def __init__(
        self,
        parser: ResumeParserService | None = None,
        profile_extractor: ResumeProfileExtractor | None = None,
        ats_checker: ResumeAtsCompatibilityService | None = None,
        scorer: ResumeScoringService | None = None,
        matcher: ResumeMatcher | None = None,
        suggester: ResumeSuggestionGenerator | None = None,
        storage: ResumeStorageService | None = None,
    ) -> None:
        self.parser = parser or ResumeParserService()
        self.profile_extractor = profile_extractor or ResumeProfileExtractionService()
        self.ats_checker = ats_checker or ResumeAtsCompatibilityService()
        self.scorer = scorer or ResumeScoringService()
        self.matcher = matcher or ResumeJobDescriptionMatchingService()
        self.suggester = suggester or ResumeImprovementSuggestionService()
        self.storage = storage or ResumeStorageService()

    def analyze(
        self,
        file_name: str,
        content: bytes,
        job_description_text: str = "",
    ) -> ResumeAnalysisResponse:
        logger.info("transient analysis started file_name=%s", file_name)
        extraction_result = self.parser.extract(file_name=file_name, content=content)
        if extraction_result.processing_status != "text_extracted":
            logger.warning(
                "transient analysis failed during extraction file_name=%s error=%s",
                file_name,
                extraction_result.error_message,
            )
            raise ValueError(
                extraction_result.error_message
                or "Failed to extract text from the uploaded resume."
            )

        profile_step = self.profile_extractor.extract_with_artifact(extraction_result.cleaned_text)
        profile_data = profile_step.value
        ats_result = self.ats_checker.evaluate(
            raw_text=extraction_result.raw_text,
            cleaned_text=extraction_result.cleaned_text,
            profile=profile_data,
        )
        score_result = self.scorer.score_resume(
            extraction_result.cleaned_text,
            profile_data,
            job_description_text,
            ats_score=ats_result.score,
        )
        job_match_step = self.matcher.match_with_artifact(
            resume_text=extraction_result.cleaned_text,
            profile=profile_data,
            job_description_text=job_description_text,
        )
        suggestion_step = self.suggester.generate_with_artifact(
            profile=profile_data,
            score_result=score_result,
            ats_result=ats_result,
        )
        record = self.storage.build_record(
            file_name=file_name,
            extracted_text=extraction_result.cleaned_text,
            raw_extracted_text=extraction_result.raw_text,
            profile_data=profile_data,
            score_result=score_result,
            job_description=job_description_text,
            content_size=len(content),
            resume_artifacts=[profile_step.artifact],
            analysis_artifacts=[job_match_step.artifact, suggestion_step.artifact],
        )
        logger.info(
            "transient analysis completed file_name=%s score=%s",
            file_name,
            score_result.total_score,
        )
        return self.storage.to_response(
            record,
            ats_result=ats_result,
            job_match_result=job_match_step.value,
            suggestion_result=suggestion_step.value,
        )
