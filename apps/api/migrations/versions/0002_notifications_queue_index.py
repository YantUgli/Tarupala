"""Partial index for the worker's queue scan: notifications (next_attempt_at) WHERE status = 'queued' (K47).

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-11
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(
        "ix_notifications_queued_next_attempt_at",
        "notifications",
        ["next_attempt_at"],
        unique=False,
        postgresql_where=sa.text("status = 'queued'"),
    )


def downgrade() -> None:
    op.drop_index(
        "ix_notifications_queued_next_attempt_at",
        table_name="notifications",
        postgresql_where=sa.text("status = 'queued'"),
    )
