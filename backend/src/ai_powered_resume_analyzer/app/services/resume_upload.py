from __future__ import annotations

import logging
import re
from pathlib import Path
from uuid import uuid4

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..core.config import Settings, ensure_upload_dir
from ..core.pipeline import (
    RESUME_STATUS_EXTRACTION_FAILED,
    RESUME_STATUS_EXTRACTION_STARTED,
    RESUME_STATUS_UPLOAD_RECEIVED,
)
from ..models import Resume
from ..schemas.resume import ResumeUploadResponse
from .ai_extension_points import ResumeProfileExtractor
from .parsing import ResumeParserService
from .profile_extraction import ResumeProfileExtractionService
from .storage import ResumeStorageService

logger = logging.getLogger(__name__)


class ResumeUploadService:
    """Validate, store, extract, structure, and persist uploaded resumes."""

    def __init__(
        self,
        storage: ResumeStorageService | None = None,
        parser: ResumeParserService | None = None,
        profile_extractor: ResumeProfileExtractor | None = None,
    ) -> None:
        self.storage = storage or ResumeStorageService()
        self.parser = parser or ResumeParserService()
        self.profile_extractor = profile_extractor or ResumeProfileExtractionService()

    def validate_upload(self, file_name: str, content: bytes, settings: Settings) -> None:
        if not file_name:
            raise ValueError("Uploaded file must have a name.")

        file_type = Path(file_name).suffix.lower()
        if file_type not in settings.allowed_file_types:
            raise ValueError(
                f"Unsupported file type. Allowed types: {settings.allowed_file_types_display}."
            )

        if not content:
            raise ValueError("Uploaded file is empty.")

        if len(content) > settings.max_file_size_bytes:
            raise ValueError(f"File too large. Max size: {settings.max_file_size_mb} MB.")

    def upload_resume(
        self,
        file_name: str,
        content: bytes,
        content_type: str | None,
        settings: Settings,
        db_session: Session,
    ) -> Resume:
        self.validate_upload(file_name=file_name, content=content, settings=settings)
        logger.info(
            "resume upload accepted file_name=%s size_bytes=%s",
            file_name,
            len(content),
        )

        destination = self._build_destination_path(file_name=file_name, settings=settings)
        destination.write_bytes(content)
        logger.info(
            "resume file stored file_name=%s stored_file_path=%s",
            file_name,
            destination.as_posix(),
        )

        record = self.storage.build_upload_record(
            file_name=file_name,
            stored_file_path=destination.as_posix(),
            content_type=content_type,
            content_size=len(content),
            raw_extracted_text="",
            extracted_text="",
            processing_status=RESUME_STATUS_UPLOAD_RECEIVED,
            extraction_error=None,
            profile_data=None,
        )

        try:
            self._persist_new_record(record, db_session, "Failed to save uploaded resume.")
        except RuntimeError:
            if destination.exists():
                destination.unlink()
            raise

        logger.info(
            "resume record created resume_id=%s status=%s",
            record.id,
            record.processing_status,
        )

        try:
            record.processing_status = RESUME_STATUS_EXTRACTION_STARTED
            record.extraction_error = None
            self._persist_existing_record(
                record,
                db_session,
                "Failed to update resume processing status.",
            )
            logger.info(
                "resume processing status updated resume_id=%s status=%s",
                record.id,
                record.processing_status,
            )

            extraction_result = self.parser.extract(file_name=file_name, content=content)
            if extraction_result.processing_status != "text_extracted":
                record.raw_extracted_text = extraction_result.raw_text
                record.extracted_text = ""
                record.processing_status = extraction_result.processing_status
                record.extraction_error = extraction_result.error_message
                self._persist_existing_record(
                    record,
                    db_session,
                    "Failed to save resume extraction failure.",
                )
                logger.warning(
                    "resume upload failed resume_id=%s status=%s error=%s",
                    record.id,
                    record.processing_status,
                    record.extraction_error,
                )
                raise ValueError(
                    extraction_result.error_message
                    or "Failed to extract text from the uploaded resume."
                )

            profile_step = self.profile_extractor.extract_with_artifact(extraction_result.cleaned_text)
            profile_data = profile_step.value
            record.raw_extracted_text = extraction_result.raw_text
            record.extracted_text = extraction_result.cleaned_text
            record.processing_status = extraction_result.processing_status
            record.extraction_error = None
            record.profile = self.storage.build_profile_model(profile_data)
            self.storage.attach_resume_artifact(record, profile_step.artifact)
            self._persist_existing_record(
                record,
                db_session,
                "Failed to finalize uploaded resume.",
            )
            logger.info(
                "resume upload completed resume_id=%s status=%s",
                record.id,
                record.processing_status,
            )
            return record
        except ValueError:
            raise
        except Exception as exc:
            logger.exception(
                "resume upload encountered an unexpected error resume_id=%s",
                record.id,
            )
            record.processing_status = RESUME_STATUS_EXTRACTION_FAILED
            record.extraction_error = f"Failed to process uploaded resume: {exc}"
            self._persist_existing_record(
                record,
                db_session,
                "Failed to save resume processing failure.",
            )
            raise RuntimeError("Failed to process uploaded resume.") from exc

    def to_response(self, record: Resume) -> ResumeUploadResponse:
        return self.storage.to_upload_response(record)

    def _persist_new_record(
        self,
        record: Resume,
        db_session: Session,
        error_message: str,
    ) -> None:
        try:
            db_session.add(record)
            db_session.commit()
            db_session.refresh(record)
        except SQLAlchemyError as exc:
            db_session.rollback()
            raise RuntimeError(error_message) from exc

    def _persist_existing_record(
        self,
        record: Resume,
        db_session: Session,
        error_message: str,
    ) -> None:
        try:
            db_session.add(record)
            db_session.commit()
            db_session.refresh(record)
        except SQLAlchemyError as exc:
            db_session.rollback()
            raise RuntimeError(error_message) from exc

    def _build_destination_path(self, file_name: str, settings: Settings) -> Path:
        upload_dir = ensure_upload_dir(settings)
        extension = Path(file_name).suffix.lower()
        safe_stem = self._safe_stem(file_name)
        return upload_dir / f"{uuid4().hex}_{safe_stem}{extension}"

    def _safe_stem(self, file_name: str) -> str:
        safe_name = re.sub(r"[^A-Za-z0-9_-]+", "-", Path(file_name).stem).strip("-_")
        return safe_name or "resume"
