"""Health check (01 §8)."""

import logging
from datetime import datetime

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.problems import ProblemError
from app.repositories import health as health_repo

logger = logging.getLogger(__name__)


def check(session: Session, now: datetime) -> dict[str, object]:
    try:
        health_repo.ping(session)
    except SQLAlchemyError as exc:
        logger.warning("database unreachable", extra={"error": type(exc).__name__})
        raise ProblemError(503, "db_unavailable", "Basis data tidak terjangkau.") from exc
    return {"status": "ok", "db": "ok", "server_time": now}
