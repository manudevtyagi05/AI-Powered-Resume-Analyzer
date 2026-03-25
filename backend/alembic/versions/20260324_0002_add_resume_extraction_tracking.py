"""Add resume extraction tracking fields.

Revision ID: 20260324_0002
Revises: 20260324_0001
Create Date: 2026-03-24 00:30:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "20260324_0002"
down_revision: str | None = "20260324_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add raw extracted text and extraction error tracking to resumes."""

    op.add_column(
        "resumes",
        sa.Column("raw_extracted_text", sa.Text(), server_default="", nullable=False),
    )
    op.add_column(
        "resumes",
        sa.Column("extraction_error", sa.Text(), nullable=True),
    )
    op.execute("UPDATE resumes SET raw_extracted_text = extracted_text")


def downgrade() -> None:
    """Remove extraction tracking fields from resumes."""

    op.drop_column("resumes", "extraction_error")
    op.drop_column("resumes", "raw_extracted_text")