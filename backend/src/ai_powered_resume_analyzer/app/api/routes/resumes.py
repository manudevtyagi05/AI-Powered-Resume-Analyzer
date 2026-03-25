from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Path, UploadFile, status
from sqlalchemy.orm import Session

from ...core.config import get_settings
from ...core.database import get_db_session
from ...schemas.resume import (
    ResumeAnalysisResponse,
    ResumeDetailsResponse,
    ResumeUploadResponse,
)
from ...services.resume_analysis import ResumeAnalysisService
from ...services.resume_details import ResumeDetailsService
from ...services.resume_upload import ResumeUploadService

router = APIRouter()
analysis_service = ResumeAnalysisService()
details_service = ResumeDetailsService()
upload_service = ResumeUploadService()


@router.post("", response_model=ResumeUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: Annotated[UploadFile, File(...)],
    db_session: Annotated[Session, Depends(get_db_session)],
) -> ResumeUploadResponse:
    settings = get_settings()
    content = await file.read()

    try:
        record = upload_service.upload_resume(
            file_name=file.filename or "",
            content=content,
            content_type=file.content_type,
            settings=settings,
            db_session=db_session,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc

    return upload_service.to_response(record)


@router.post("/analyze", response_model=ResumeAnalysisResponse, status_code=status.HTTP_200_OK)
async def analyze_resume(
    file: Annotated[UploadFile, File(...)],
    job_description_text: Annotated[str | None, Form()] = None,
    job_description: Annotated[str | None, Form()] = None,
) -> ResumeAnalysisResponse:
    settings = get_settings()
    content = await file.read()
    resolved_job_description = job_description_text or job_description or ""

    try:
        upload_service.validate_upload(
            file_name=file.filename or "",
            content=content,
            settings=settings,
        )
        return analysis_service.analyze(
            file_name=file.filename or "",
            content=content,
            job_description_text=resolved_job_description,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/{resume_id}", response_model=ResumeDetailsResponse, status_code=status.HTTP_200_OK)
def get_resume_details(
    resume_id: Annotated[int, Path(gt=0)],
    db_session: Annotated[Session, Depends(get_db_session)],
) -> ResumeDetailsResponse:
    record = details_service.get_resume(resume_id=resume_id, db_session=db_session)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    return details_service.to_response(record)
