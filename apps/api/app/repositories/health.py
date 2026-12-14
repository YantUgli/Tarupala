import uuid

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.models import Notification
from app.models.enums import NotificationStatus


def ping(session: Session) -> None:
    """Round-trip to the database; raises on failure."""
    session.execute(text("SELECT 1"))


def notification_counts(session: Session, cooperative_id: uuid.UUID) -> dict[str, int]:
    """Messages waiting now (`queued`) and every `failed` one of the cooperative."""
    rows = session.execute(
        select(Notification.status, func.count())
        .where(
            Notification.cooperative_id == cooperative_id,
            Notification.status.in_([NotificationStatus.QUEUED, NotificationStatus.FAILED]),
        )
        .group_by(Notification.status)
    ).all()
    counts = {status.value: n for status, n in rows}
    return {"queued": counts.get("queued", 0), "failed": counts.get("failed", 0)}
