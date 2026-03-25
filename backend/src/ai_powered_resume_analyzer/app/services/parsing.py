import logging
from dataclasses import dataclass
import re
from io import BytesIO
from pathlib import Path
from typing import Callable

import fitz
from docx import Document

from ..core.pipeline import RESUME_STATUS_EXTRACTION_FAILED, RESUME_STATUS_TEXT_EXTRACTED

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class ResumeExtractionResult:
    """Captured output of the resume text extraction step."""

    raw_text: str
    cleaned_text: str
    processing_status: str
    error_message: str | None = None


class ResumeParserService:
    """Extract and normalize text from supported resume file formats."""

    EMPTY_EXTRACTION_ERROR = (
        "No readable text could be extracted from the uploaded resume."
    )

    def extract(self, file_name: str, content: bytes) -> ResumeExtractionResult:
        logger.info("resume extraction started file_name=%s", file_name)
        extractor = self._select_extractor(file_name)

        try:
            raw_text = extractor(content)
        except Exception as exc:
            logger.warning("resume extraction failed file_name=%s error=%s", file_name, exc)
            return ResumeExtractionResult(
                raw_text="",
                cleaned_text="",
                processing_status=RESUME_STATUS_EXTRACTION_FAILED,
                error_message=f"Failed to extract text from the uploaded resume: {exc}",
            )

        cleaned_text = self._normalize_text(raw_text)
        if not cleaned_text:
            logger.warning("resume extraction produced no readable text file_name=%s", file_name)
            return ResumeExtractionResult(
                raw_text=raw_text,
                cleaned_text="",
                processing_status=RESUME_STATUS_EXTRACTION_FAILED,
                error_message=self.EMPTY_EXTRACTION_ERROR,
            )

        logger.info(
            "resume extraction completed file_name=%s extracted_chars=%s",
            file_name,
            len(cleaned_text),
        )
        return ResumeExtractionResult(
            raw_text=raw_text,
            cleaned_text=cleaned_text,
            processing_status=RESUME_STATUS_TEXT_EXTRACTED,
        )

    def extract_text(self, file_name: str, content: bytes) -> str:
        result = self.extract(file_name=file_name, content=content)
        if result.processing_status != RESUME_STATUS_TEXT_EXTRACTED:
            raise ValueError(
                result.error_message
                or "Failed to extract text from the uploaded resume."
            )
        return result.cleaned_text

    def _select_extractor(self, file_name: str) -> Callable[[bytes], str]:
        suffix = Path(file_name).suffix.lower()

        if suffix == ".pdf":
            return self._extract_pdf_text
        if suffix == ".docx":
            return self._extract_docx_text
        if suffix == ".txt":
            return self._extract_txt_text

        raise ValueError(
            "Unsupported file type. Please upload a PDF, DOCX, or TXT resume."
        )

    def _extract_pdf_text(self, content: bytes) -> str:
        with fitz.open(stream=content, filetype="pdf") as document:
            return "\n".join(page.get_text("text") for page in document)

    def _extract_docx_text(self, content: bytes) -> str:
        with BytesIO(content) as buffer:
            document = Document(buffer)
            text_parts = [
                paragraph.text
                for paragraph in document.paragraphs
                if paragraph.text.strip()
            ]

            for table in document.tables:
                for row in table.rows:
                    for cell in row.cells:
                        cell_text = cell.text.strip()
                        if cell_text:
                            text_parts.append(cell_text)

            return "\n".join(text_parts)

    def _extract_txt_text(self, content: bytes) -> str:
        return content.decode("utf-8", errors="ignore")

    def _normalize_text(self, text: str) -> str:
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = text.replace("\u00a0", " ").replace("\x0c", "\n")

        normalized_lines = []
        for line in text.split("\n"):
            cleaned_line = re.sub(r"\s+", " ", line).strip()
            if cleaned_line:
                normalized_lines.append(cleaned_line)

        return "\n".join(normalized_lines).strip()
