"""Add structured extracted profile fields.

Revision ID: 20260324_0003
Revises: 20260324_0002
Create Date: 2026-03-24 00:45:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "20260324_0003"
down_revision: str | None = "20260324_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


EMPTY_JSON_ARRAY = sa.text("'[]'")


def upgrade() -> None:
    """Add structured profile list fields to extracted_profiles."""

    op.add_column(
        "extracted_profiles",
        sa.Column("education", sa.JSON(), server_default=EMPTY_JSON_ARRAY, nullable=False),
    )
    op.add_column(
        "extracted_profiles",
        sa.Column("experience", sa.JSON(), server_default=EMPTY_JSON_ARRAY, nullable=False),
    )
    op.add_column(
        "extracted_profiles",
        sa.Column("projects", sa.JSON(), server_default=EMPTY_JSON_ARRAY, nullable=False),
    )
    op.add_column(
        "extracted_profiles",
        sa.Column("certifications", sa.JSON(), server_default=EMPTY_JSON_ARRAY, nullable=False),
    )


def downgrade() -> None:
    """Remove structured profile list fields from extracted_profiles."""

    op.drop_column("extracted_profiles", "certifications")
    op.drop_column("extracted_profiles", "projects")
    op.drop_column("extracted_profiles", "experience")
    op.drop_column("extracted_profiles", "education")
