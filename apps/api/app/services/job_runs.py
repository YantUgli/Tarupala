"""Record of the worker jobs (A12): what ran last, whether it worked, and which schedule period it covered.

`record` runs in the caller's transaction (so a schedule's `last_period` moves together with its alerts);
`record_safely` is for the failure path and for the 2–10 s jobs: own session, never raises (a failed record must
not stop the job it describes).
"""

import logging
import uuid
from datetime import datetime

from sqlalchemy.orm import Session, sessionmaker

from app.repositories import job_runs as repo

logger = logging.getLogger(__name__)

# Jobs that cover every cooperative (cooperative_id null) and jobs kept per cooperative.
GLOBAL_JOBS = ("device_offline", "message_queue", "monthly_report")
COOPERATIVE_JOBS = ("daily_evaluation", "weekly_evaluation")
ALL_JOBS = tuple(sorted(GLOBAL_JOBS + COOPERATIVE_JOBS))
MAX_ERROR_CHARS = 300


def short_error(exc: BaseException) -> str:
    text = f"{type(exc).__name__}: {exc}".strip().rstrip(":")
    return text[:MAX_ERROR_CHARS]


def record(
    session: Session,
    name: str,
    now: datetime,
    *,
    cooperative_id: uuid.UUID | None = None,
    error: str | None = None,
    period: str | None = None,
) -> None:
    repo.upsert(
        session,
        name=name,
        cooperative_id=cooperative_id,
        now=now,
        status="error" if error else "ok",
        error=error,
        period=None if error else period,
    )


def record_safely(
    factory: sessionmaker[Session],
    name: str,
    now: datetime,
    *,
    cooperative_id: uuid.UUID | None = None,
    error: str | None = None,
    period: str | None = None,
) -> None:
    try:
        with factory() as session, session.begin():
            record(session, name, now, cooperative_id=cooperative_id, error=error, period=period)
    except Exception:
        logger.exception("catatan jalannya tugas gagal ditulis", extra={"job": name})
