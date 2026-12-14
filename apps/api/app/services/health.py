"""Health check (01 §8)."""

import logging
import uuid
from datetime import datetime

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.problems import ProblemError
from app.repositories import health as health_repo
from app.repositories import job_runs as job_repo
from app.services import job_runs as jobs
from app.services import master_data

logger = logging.getLogger(__name__)


def check(session: Session, now: datetime) -> dict[str, object]:
    try:
        health_repo.ping(session)
    except SQLAlchemyError as exc:
        logger.warning("database unreachable", extra={"error": type(exc).__name__})
        raise ProblemError(503, "db_unavailable", "Basis data tidak terjangkau.") from exc
    return {"status": "ok", "db": "ok", "server_time": now}


def system_health(session: Session, cooperative_id: uuid.UUID, now: datetime) -> dict[str, object]:
    """getSystemHealth (01 §8). Devices come from the function behind listDevices, so `is_offline` is the one
    definition of 04 §3b. `failed` counts every failed message of the cooperative (the demo reset clears them),
    `queued` the ones waiting now. Jobs not yet run still appear, with null fields."""
    devices = sorted(master_data.list_devices(session, cooperative_id, now), key=lambda d: d["device_uid"])
    stored = {row.name: row for row in job_repo.for_cooperative(session, cooperative_id)}
    return {
        "server_time": now,
        "devices": [{k: d[k] for k in ("device_uid", "is_simulated", "is_offline", "last_seen_at")} for d in devices],
        "notifications": health_repo.notification_counts(session, cooperative_id),
        "jobs": [
            {
                "name": name,
                "last_run_at": stored[name].last_run_at if name in stored else None,
                "last_status": stored[name].last_status if name in stored else None,
            }
            for name in sorted(set(jobs.ALL_JOBS) | set(stored))
        ],
    }
