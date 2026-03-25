"""Create resume analysis tables.

Revision ID: 20260324_0001
Revises:
Create Date: 2026-03-24 00:00:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "20260324_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the initial persistence tables for resume analysis."""

    op.create_table(
        "resumes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("stored_file_path", sa.String(length=500), nullable=True),
        sa.Column("content_type", sa.String(length=120), nullable=True),
        sa.Column("file_size_bytes", sa.Integer(), nullable=True),
        sa.Column("extracted_text", sa.Text(), nullable=False),
        sa.Column("processing_status", sa.String(length=50), server_default="processed", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_resumes")),
    )
    op.create_index(op.f("ix_resumes_created_at"), "resumes", ["created_at"], unique=False)
    op.create_index(op.f("ix_resumes_file_name"), "resumes", ["file_name"], unique=False)

    op.create_table(
        "extracted_profiles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("resume_id", sa.Integer(), nullable=False),
        sa.Column("candidate_name", sa.String(length=255), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("phone", sa.String(length=50), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("skills", sa.JSON(), nullable=False),
        sa.Column("experience_years", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["resume_id"], ["resumes.id"], name=op.f("fk_extracted_profiles_resume_id_resumes"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_extracted_profiles")),
        sa.UniqueConstraint("resume_id", name=op.f("uq_extracted_profiles_resume_id")),
    )
    op.create_index(op.f("ix_extracted_profiles_resume_id"), "extracted_profiles", ["resume_id"], unique=True)

    op.create_table(
        "analysis_reports",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("resume_id", sa.Integer(), nullable=False),
        sa.Column("report_type", sa.String(length=50), server_default="match_score", nullable=False),
        sa.Column("job_description", sa.Text(), nullable=True),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("matched_keywords", sa.JSON(), nullable=False),
        sa.Column("missing_keywords", sa.JSON(), nullable=False),
        sa.Column("report_text", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["resume_id"], ["resumes.id"], name=op.f("fk_analysis_reports_resume_id_resumes"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_analysis_reports")),
    )
    op.create_index(op.f("ix_analysis_reports_created_at"), "analysis_reports", ["created_at"], unique=False)
    op.create_index(op.f("ix_analysis_reports_resume_id"), "analysis_reports", ["resume_id"], unique=False)


def downgrade() -> None:
    """Drop the initial persistence tables."""

    op.drop_index(op.f("ix_analysis_reports_resume_id"), table_name="analysis_reports")
    op.drop_index(op.f("ix_analysis_reports_created_at"), table_name="analysis_reports")
    op.drop_table("analysis_reports")

    op.drop_index(op.f("ix_extracted_profiles_resume_id"), table_name="extracted_profiles")
    op.drop_table("extracted_profiles")

    op.drop_index(op.f("ix_resumes_file_name"), table_name="resumes")
    op.drop_index(op.f("ix_resumes_created_at"), table_name="resumes")
    op.drop_table("resumes")