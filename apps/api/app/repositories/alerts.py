"""Queries of the alert applier (04 §5b) and of the message queue (01 §3c, 05 §4)."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import any_, select
from sqlalchemy.orm import Session

from app.models import Alert, Block, MonitoringPoint, Notification, Recipient
from app.models.enums import AlertStatus, NotificationStatus


def open_alert(session: Session, cooperative_id: uuid.UUID, dedupe_key: str) -> Alert | None:
    """The open (not resolved) alert of this key, row-locked so concurrent appliers update it one at a time."""
    stmt = (
        select(Alert)
        .where(
            Alert.cooperative_id == cooperative_id,
            Alert.dedupe_key == dedupe_key,
            Alert.status != AlertStatus.RESOLVED,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return session.scalar(stmt)


def period_used(session: Session, cooperative_id: uuid.UUID, dedupe_key: str, period_key: str) -> bool:
    stmt = select(Alert.id).where(
        Alert.cooperative_id == cooperative_id, Alert.dedupe_key == dedupe_key, Alert.period_key == period_key
    )
    return session.scalar(stmt.limit(1)) is not None


def insert_alert(session: Session, alert: Alert) -> None:
    """Flush inside a savepoint; raises IntegrityError (savepoint rolled back) when a unique index refuses it."""
    with session.begin_nested():
        session.add(alert)
        session.flush()


def subscribed_recipients(session: Session, cooperative_id: uuid.UUID, message_type: str) -> list[Recipient]:
    """05 §4: active, subscribed to the message type, opted in to WhatsApp."""
    stmt = (
        select(Recipient)
        .where(
            Recipient.cooperative_id == cooperative_id,
            Recipient.is_active.is_(True),
            any_(Recipient.subscribed_types) == message_type,
            Recipient.wa_opt_in_at.is_not(None),
        )
        .order_by(Recipient.id)
    )
    return list(session.scalars(stmt))


def point_with_block_code(session: Session, point_id: uuid.UUID) -> tuple[MonitoringPoint, str]:
    row = session.execute(
        select(MonitoringPoint, Block.code)
        .join(Block, Block.id == MonitoringPoint.block_id)
        .where(MonitoringPoint.id == point_id)
    ).one()
    return row[0], row[1]


def block_code(session: Session, block_id: uuid.UUID) -> str:
    code = session.scalar(select(Block.code).where(Block.id == block_id))
    assert code is not None
    return code


def add_notifications(session: Session, rows: list[dict[str, Any]]) -> list[Notification]:
    items = [Notification(**row) for row in rows]
    session.add_all(items)
    session.flush()
    return items


# ---------- worker side ----------


def claim_queued(session: Session, now: datetime, limit: int) -> list[tuple[Notification, Recipient, Alert | None]]:
    """Queued messages due at `now`, locked with SKIP LOCKED: two workers never take the same row (01 §3c)."""
    due = (
        select(Notification.id)
        .where(Notification.status == NotificationStatus.QUEUED, Notification.next_attempt_at <= now)
        .order_by(Notification.next_attempt_at, Notification.id)
        .limit(limit)
        .with_for_update(skip_locked=True)
    )
    ids = list(session.scalars(due))
    if not ids:
        return []
    stmt = (
        select(Notification, Recipient, Alert)
        .join(Recipient, Recipient.id == Notification.recipient_id)
        .outerjoin(Alert, Alert.id == Notification.alert_id)
        .where(Notification.id.in_(ids))
        .order_by(Notification.next_attempt_at, Notification.id)
        .execution_options(populate_existing=True)
    )
    return [(n, r, a) for n, r, a in session.execute(stmt)]
