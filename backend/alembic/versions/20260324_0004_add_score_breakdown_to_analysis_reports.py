"""Add score breakdown to analysis reports.

Revision ID: 20260324_0004
Revises: 20260324_0003
Create Date: 2026-03-24 01:00:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "20260324_0004"
down_revision: str | None = "20260324_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


EMPTY_JSON_OBJECT = sa.text("'{}'")


def upgrade() -> None:
    """Add structured score breakdown storage to analysis reports."""

    op.add_column(
        "analysis_reports",
        sa.Column("score_breakdown", sa.JSON(), server_default=EMPTY_JSON_OBJECT, nullable=False),
    )


def downgrade() -> None:
    """Remove structured score breakdown storage from analysis reports."""

    op.drop_column("analysis_reports", "score_breakdown")
