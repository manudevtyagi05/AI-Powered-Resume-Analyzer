from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.database import Base
from ..core.pipeline import RESUME_STATUS_UPLOAD_RECEIVED

if TYPE_CHECKING:
    from .analysis_artifact import AnalysisArtifact
    from .analysis_report import AnalysisReport
    from .extracted_profile import ExtractedProfile


class Resume(Base):
    """Uploaded resume, extracted text, and processing trace."""

    __tablename__ = "resumes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    stored_file_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    content_type: Mapped[str | None] = mapped_column(String(120), nullable=True)
    file_size_bytes: Mapped[int | None] = mapped_column(nullable=True)
    raw_extracted_text: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    extracted_text: Mapped[str] = mapped_column(Text, nullable=False)
    extraction_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    processing_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=RESUME_STATUS_UPLOAD_RECEIVED,
        server_default=RESUME_STATUS_UPLOAD_RECEIVED,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    profile: Mapped[ExtractedProfile | None] = relationship(
        back_populates="resume",
        cascade="all, delete-orphan",
        uselist=False,
    )
    analysis_reports: Mapped[list[AnalysisReport]] = relationship(
        back_populates="resume",
        cascade="all, delete-orphan",
        order_by="AnalysisReport.created_at",
    )
    artifacts: Mapped[list[AnalysisArtifact]] = relationship(
        back_populates="resume",
        order_by="AnalysisArtifact.created_at",
    )
