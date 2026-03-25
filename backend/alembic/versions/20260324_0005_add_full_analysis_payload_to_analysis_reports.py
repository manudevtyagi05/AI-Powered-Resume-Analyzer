"""Add full analysis payload fields to analysis reports.

Revision ID: 20260324_0005
Revises: 20260324_0004
Create Date: 2026-03-24 02:00:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "20260324_0005"
down_revision: str | None = "20260324_0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


EMPTY_JSON_ARRAY = sa.text("'[]'")
EMPTY_JSON_OBJECT = sa.text("'{}'")


def upgrade() -> None:
    """Add ATS, job match, and suggestion payload storage to analysis reports."""

    op.add_column(
        "analysis_reports",
        sa.Column("ats_analysis", sa.JSON(), server_default=EMPTY_JSON_OBJECT, nullable=False),
    )
    op.add_column(
        "analysis_reports",
        sa.Column("job_match", sa.JSON(), nullable=True),
    )
    op.add_column(
        "analysis_reports",
        sa.Column(
            "improvement_suggestions",
            sa.JSON(),
            server_default=EMPTY_JSON_ARRAY,
            nullable=False,
        ),
    )


def downgrade() -> None:
    """Remove ATS, job match, and suggestion payload storage from analysis reports."""

    op.drop_column("analysis_reports", "improvement_suggestions")
    op.drop_column("analysis_reports", "job_match")
    op.drop_column("analysis_reports", "ats_analysis")
