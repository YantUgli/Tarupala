"""Daily 06:00 and weekly Monday 00:05 evaluations per cooperative (04 §6, A12).

The worker calls `run_due` every minute. A cooperative is due when its local clock has passed the slot of the
current period and `job_runs.last_period` is not that period yet, so a worker that was down at 06:00 runs the
evaluation once when it starts again (catch-up), and a period never runs twice. `period_key` keeps even a repeated
run from doubling alerts. One cooperative failing never stops the others. `now` always comes from the caller.
"""

import logging
import uuid
from datetime import datetime, time
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings
from app.repositories import job_runs as job_repo
from app.repositories import rule_snapshots as snapshots
from app.services import evaluation
from app.services import job_runs as jobs

logger = logging.getLogger(__name__)

DAILY_AT = time(6, 0)
WEEKLY_AT = time(0, 5)  # Monday


def daily_due(local: datetime, last_period: str | None) -> str | None:
    """Period (local date) to run now, or None. `local` is `now` in the cooperative timezone."""
    period = local.date().isoformat()
    if local.time() < DAILY_AT or last_period == period:
        return None
    return period


def weekly_due(local: datetime, last_period: str | None) -> str | None:
    """Period (ISO week of the run) to run now, or None: Monday before 00:05 is not yet due."""
    if local.weekday() == 0 and local.time() < WEEKLY_AT:
        return None
    year, week, _ = local.isocalendar()
    period = f"{year}-W{week:02d}"
    return None if last_period == period else period


def _run_one(
    factory: sessionmaker[Session],
    name: str,
    cooperative_id: uuid.UUID,
    period: str,
    now: datetime,
    settings: Settings,
) -> evaluation.Counts | None:
    """One job of one cooperative in one transaction, together with its `job_runs` row. On failure the transaction
    is rolled back, the error is recorded in its own session and the period stays unhandled (next tick retries)."""
    runner = evaluation.run_daily if name == "daily_evaluation" else evaluation.run_weekly
    try:
        with factory() as session, session.begin():
            counts = runner(session, cooperative_id, now, settings)
            jobs.record(session, name, now, cooperative_id=cooperative_id, period=period)
        return counts
    except Exception as exc:
        logger.exception("evaluasi terjadwal gagal", extra={"job": name, "cooperative_id": str(cooperative_id)})
        jobs.record_safely(factory, name, now, cooperative_id=cooperative_id, error=jobs.short_error(exc))
        return None


def run_due(factory: sessionmaker[Session], now: datetime, settings: Settings) -> list[str]:
    """Run what is due at `now`. Returns "<cooperative_id>:<job>:<period>" for what ran."""
    handled: list[str] = []
    with factory() as session:
        cooperative_ids = snapshots.cooperative_ids(session)
    for cooperative_id in cooperative_ids:
        try:
            with factory() as session:
                local = now.astimezone(ZoneInfo(snapshots.cooperative_timezone(session, cooperative_id)))
                due = {
                    "weekly_evaluation": weekly_due(
                        local, job_repo.last_period(session, "weekly_evaluation", cooperative_id)
                    ),
                    "daily_evaluation": daily_due(
                        local, job_repo.last_period(session, "daily_evaluation", cooperative_id)
                    ),
                }
        except Exception:
            logger.exception(
                "jadwal evaluasi: status koperasi gagal dibaca", extra={"cooperative_id": str(cooperative_id)}
            )
            continue
        for name, period in due.items():
            if period is not None and _run_one(factory, name, cooperative_id, period, now, settings) is not None:
                handled.append(f"{cooperative_id}:{name}:{period}")
    return handled
