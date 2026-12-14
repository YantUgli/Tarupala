"""Queries of `job_runs` (A12): one row per worker job, updated in place."""

import uuid
from datetime import datetime

from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import JobRun


def upsert(
    session: Session,
    *,
    name: str,
    cooperative_id: uuid.UUID | None,
    now: datetime,
    status: str,
    error: str | None,
    period: str | None,
) -> None:
    """INSERT the first time, UPDATE afterwards. `period` None keeps the stored `last_period` (a failed run does
    not count as handled). Does not commit."""
    values = {
        "name": name,
        "cooperative_id": cooperative_id,
        "last_run_at": now,
        "last_status": status,
        "last_error": error,
        "last_period": period,
    }
    stmt = insert(JobRun).values(**values)
    updates = {k: stmt.excluded[k] for k in ("last_run_at", "last_status", "last_error")}
    if period is not None:
        updates["last_period"] = stmt.excluded.last_period
    if cooperative_id is None:
        stmt = stmt.on_conflict_do_update(
            index_elements=["name"], index_where=text("cooperative_id IS NULL"), set_=updates
        )
    else:
        stmt = stmt.on_conflict_do_update(
            index_elements=["name", "cooperative_id"], index_where=text("cooperative_id IS NOT NULL"), set_=updates
        )
    session.execute(stmt)


def last_period(session: Session, name: str, cooperative_id: uuid.UUID) -> str | None:
    return session.scalar(
        select(JobRun.last_period).where(JobRun.name == name, JobRun.cooperative_id == cooperative_id)
    )


def for_cooperative(session: Session, cooperative_id: uuid.UUID) -> list[JobRun]:
    """Jobs of every cooperative (cooperative_id null) plus the jobs of this one, ordered by name."""
    stmt = (
        select(JobRun)
        .where((JobRun.cooperative_id.is_(None)) | (JobRun.cooperative_id == cooperative_id))
        .order_by(JobRun.name)
    )
    return list(session.scalars(stmt))
