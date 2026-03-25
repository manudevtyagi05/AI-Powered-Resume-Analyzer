from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.orm import Session

from ...core.database import get_db_session
from ...schemas.resume import AnalysisCreateRequest, AnalysisReportResponse
from ...services.analyses import ResumeAnalysesService

router = APIRouter()
analyses_service = ResumeAnalysesService()


@router.post("", response_model=AnalysisReportResponse, status_code=status.HTTP_201_CREATED)
def create_analysis(
    payload: AnalysisCreateRequest,
    db_session: Annotated[Session, Depends(get_db_session)],
) -> AnalysisReportResponse:
    try:
        return analyses_service.create_analysis(payload, db_session)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc


@router.get("/{analysis_id}", response_model=AnalysisReportResponse, status_code=status.HTTP_200_OK)
def get_analysis(
    analysis_id: Annotated[int, Path(gt=0)],
    db_session: Annotated[Session, Depends(get_db_session)],
) -> AnalysisReportResponse:
    report = analyses_service.get_analysis(analysis_id=analysis_id, db_session=db_session)
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")

    return report
