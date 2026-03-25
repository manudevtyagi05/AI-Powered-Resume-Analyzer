"""Add pipeline status fields for analysis reports and resume defaults.

Revision ID: 20260324_0006
Revises: 20260324_0005
Create Date: 2026-03-24 03:00:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "20260324_0006"
down_revision: str | None = "20260324_0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


ANALYSIS_STATUS_COMPLETED = "analysis_completed"
RESUME_STATUS_UPLOAD_RECEIVED = "upload_received"


def upgrade() -> None:
    """Add persisted pipeline statuses for analyses and refresh resume defaults."""

    op.add_column(
        "analysis_reports",
        sa.Column(
            "processing_status",
            sa.String(length=50),
            server_default=ANALYSIS_STATUS_COMPLETED,
            nullable=False,
        ),
    )
    op.add_column(
        "analysis_reports",
        sa.Column("error_message", sa.Text(), nullable=True),
    )
    op.alter_column(
        "resumes",
        "processing_status",
        existing_type=sa.String(length=50),
        server_default=RESUME_STATUS_UPLOAD_RECEIVED,
        existing_nullable=False,
    )


def downgrade() -> None:
    """Remove analysis pipeline status fields and restore resume defaults."""

    op.alter_column(
        "resumes",
        "processing_status",
        existing_type=sa.String(length=50),
        server_default="processed",
        existing_nullable=False,
    )
    op.drop_column("analysis_reports", "error_message")
    op.drop_column("analysis_reports", "processing_status")
