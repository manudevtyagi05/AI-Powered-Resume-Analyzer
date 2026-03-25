from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..models import Resume
from ..schemas.resume import ResumeDetailsResponse
from .storage import ResumeStorageService


class ResumeDetailsService:
    """Load persisted resumes and shape them for details responses."""

    def __init__(self, storage: ResumeStorageService | None = None) -> None:
        self.storage = storage or ResumeStorageService()

    def get_resume(self, resume_id: int, db_session: Session) -> Resume | None:
        statement = (
            select(Resume)
            .options(selectinload(Resume.profile), selectinload(Resume.artifacts))
            .where(Resume.id == resume_id)
        )
        return db_session.execute(statement).scalar_one_or_none()

    def to_response(self, record: Resume) -> ResumeDetailsResponse:
        return self.storage.to_detail_response(record)
