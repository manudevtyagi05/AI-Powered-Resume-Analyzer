"""Add analysis artifact storage for AI extension points.

Revision ID: 20260325_0007
Revises: 20260324_0006
Create Date: 2026-03-25 01:00:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "20260325_0007"
down_revision: str | None = "20260324_0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create a table for intermediate extraction, matching, and suggestion artifacts."""

    op.create_table(
        "analysis_artifacts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("resume_id", sa.Integer(), nullable=False),
        sa.Column("analysis_report_id", sa.Integer(), nullable=True),
        sa.Column("stage", sa.String(length=80), nullable=False),
        sa.Column("provider", sa.String(length=120), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("provider_version", sa.String(length=50), nullable=True),
        sa.Column("model_name", sa.String(length=120), nullable=True),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("artifact_metadata", sa.JSON(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(["analysis_report_id"], ["analysis_reports.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["resume_id"], ["resumes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_analysis_artifacts")),
    )
    op.create_index(op.f("ix_analysis_artifacts_analysis_report_id"), "analysis_artifacts", ["analysis_report_id"], unique=False)
    op.create_index(op.f("ix_analysis_artifacts_created_at"), "analysis_artifacts", ["created_at"], unique=False)
    op.create_index(op.f("ix_analysis_artifacts_resume_id"), "analysis_artifacts", ["resume_id"], unique=False)
    op.create_index(op.f("ix_analysis_artifacts_stage"), "analysis_artifacts", ["stage"], unique=False)


def downgrade() -> None:
    """Drop the intermediate artifact table."""

    op.drop_index(op.f("ix_analysis_artifacts_stage"), table_name="analysis_artifacts")
    op.drop_index(op.f("ix_analysis_artifacts_resume_id"), table_name="analysis_artifacts")
    op.drop_index(op.f("ix_analysis_artifacts_created_at"), table_name="analysis_artifacts")
    op.drop_index(op.f("ix_analysis_artifacts_analysis_report_id"), table_name="analysis_artifacts")
    op.drop_table("analysis_artifacts")
