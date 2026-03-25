from io import BytesIO

import fitz
import pytest
from docx import Document

from ai_powered_resume_analyzer.app.services.parsing import ResumeParserService


def _build_pdf_bytes() -> bytes:
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), "Jane Doe")
    page.insert_text((72, 90), "Python   FastAPI")
    pdf_bytes = document.tobytes()
    document.close()
    return pdf_bytes


def _build_docx_bytes() -> bytes:
    document = Document()
    document.add_paragraph("Jane Doe")
    document.add_paragraph("Backend Engineer")
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Python"
    table.cell(0, 1).text = "FastAPI"

    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def test_extract_returns_raw_and_cleaned_text() -> None:
    parser = ResumeParserService()
    content = " Jane Doe \r\n\r\n Python\tFastAPI\u00a0SQLAlchemy ".encode("utf-8")

    extraction_result = parser.extract("resume.txt", content)

    assert extraction_result.raw_text == " Jane Doe \r\n\r\n Python\tFastAPI\u00a0SQLAlchemy "
    assert extraction_result.cleaned_text == "Jane Doe\nPython FastAPI SQLAlchemy"
    assert extraction_result.processing_status == "text_extracted"
    assert extraction_result.error_message is None


def test_extract_text_from_pdf() -> None:
    parser = ResumeParserService()

    extracted_text = parser.extract_text("resume.pdf", _build_pdf_bytes())

    assert extracted_text == "Jane Doe\nPython FastAPI"


def test_extract_text_from_docx_includes_table_content() -> None:
    parser = ResumeParserService()

    extracted_text = parser.extract_text("resume.docx", _build_docx_bytes())

    assert extracted_text == "Jane Doe\nBackend Engineer\nPython\nFastAPI"


def test_extract_marks_failures_for_bad_supported_files() -> None:
    parser = ResumeParserService()

    extraction_result = parser.extract("resume.pdf", b"not a real pdf")

    assert extraction_result.processing_status == "extraction_failed"
    assert extraction_result.raw_text == ""
    assert extraction_result.cleaned_text == ""
    assert extraction_result.error_message is not None


def test_extract_marks_empty_text_as_failed_extraction() -> None:
    parser = ResumeParserService()

    extraction_result = parser.extract("resume.txt", b" \n\t \r\n")

    assert extraction_result.processing_status == "extraction_failed"
    assert extraction_result.raw_text == " \n\t \r\n"
    assert extraction_result.cleaned_text == ""
    assert extraction_result.error_message == "No readable text could be extracted from the uploaded resume."


def test_extract_text_rejects_unsupported_file_types() -> None:
    parser = ResumeParserService()

    with pytest.raises(ValueError, match="Unsupported file type"):
        parser.extract_text("resume.exe", b"Jane Doe")
