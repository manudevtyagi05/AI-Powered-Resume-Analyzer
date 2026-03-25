from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, ForeignKey, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.database import Base
from ..core.pipeline import ANALYSIS_STATUS_COMPLETED

if TYPE_CHECKING:
    from .analysis_artifact import AnalysisArtifact
    from .resume import Resume


class AnalysisReport(Base):
    """Stored analysis report generated for a resume."""

    __tablename__ = "analysis_reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    resume_id: Mapped[int] = mapped_column(
        ForeignKey("resumes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    report_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="match_score",
        server_default="match_score",
    )
    processing_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=ANALYSIS_STATUS_COMPLETED,
        server_default=ANALYSIS_STATUS_COMPLETED,
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    job_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    score_breakdown: Mapped[dict[str, float]] = mapped_column(JSON, nullable=False, default=dict)
    matched_keywords: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    missing_keywords: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    ats_analysis: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False, default=dict)
    job_match: Mapped[dict[str, object] | None] = mapped_column(JSON, nullable=True)
    improvement_suggestions: Mapped[list[dict[str, object]]] = mapped_column(
        JSON,
        nullable=False,
        default=list,
    )
    report_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True,
    )

    resume: Mapped[Resume] = relationship(back_populates="analysis_reports")
    artifacts: Mapped[list[AnalysisArtifact]] = relationship(
        back_populates="analysis_report",
        order_by="AnalysisArtifact.created_at",
    )
