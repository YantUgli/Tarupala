"""job_runs: last run of every worker job (A12).

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-14
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "job_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("cooperative_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("last_run_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_status", sa.Text(), nullable=False),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("last_period", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["cooperative_id"], ["cooperatives.id"], name="fk_job_runs_cooperative_id_cooperatives"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_job_runs"),
    )
    op.create_index(
        "uq_job_runs_name_cooperative",
        "job_runs",
        ["name", "cooperative_id"],
        unique=True,
        postgresql_where=sa.text("cooperative_id IS NOT NULL"),
    )
    op.create_index(
        "uq_job_runs_name_global",
        "job_runs",
        ["name"],
        unique=True,
        postgresql_where=sa.text("cooperative_id IS NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_job_runs_name_global", table_name="job_runs", postgresql_where=sa.text("cooperative_id IS NULL"))
    op.drop_index(
        "uq_job_runs_name_cooperative", table_name="job_runs", postgresql_where=sa.text("cooperative_id IS NOT NULL")
    )
    op.drop_table("job_runs")
