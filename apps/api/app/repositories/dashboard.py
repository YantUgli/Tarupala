"""Read queries of the dashboard (A05): overview, weekly catch series, alerts, notifications.

Every list query is scoped by `cooperative_id`. Recipient phone numbers are never selected (only id, name,
role_label), so they cannot leak into a response.
"""

import uuid
from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import Select, func, literal_column, select
from sqlalchemy.orm import Session, aliased

from app.models import Action, Alert, Block, MonitoringPoint, Notification, Reading, Recipient, User
from app.models.enums import AlertLevel, AlertStatus, AlertType, NotificationStatus, ReadingKind


def _second(column: Any) -> Any:
    """Time key of the list paging: the API sends date-times at second precision, so pages cut at seconds."""
    return func.date_trunc("second", column)


def keyset_page(
    session: Session,
    stmt: Select[Any],
    time_column: Any,
    tie_breakers: Sequence[Any],
    before: datetime | None,
    limit: int,
) -> tuple[list[Any], datetime | None]:
    """One page of `stmt`, newest first, for the `limit` + `before` convention (contract info.description).

    `before` keeps rows whose time (truncated to the second) is older. A page always ends on a whole second,
    so rows sharing the last second are never split across two pages (they would be lost by `before`):
    the trailing second is moved to the next page, or, when the whole page is one second, the page takes
    every row of that second even beyond `limit`. Returns the rows and `next_before` (None = last page).
    """
    sec = _second(time_column)
    if before is not None:
        stmt = stmt.where(sec < before)
    rows = list(session.execute(stmt.add_columns(sec).order_by(sec.desc(), *tie_breakers).limit(limit + 1)))
    if len(rows) <= limit:
        return [r[:-1] for r in rows], None
    boundary = rows[limit][-1]
    page = [r for r in rows[:limit] if r[-1] != boundary]
    if page:
        return [r[:-1] for r in page], page[-1][-1]
    whole = list(session.execute(stmt.where(sec == boundary).order_by(*tie_breakers)))
    older = session.execute(stmt.with_only_columns(literal_column("1")).where(sec < boundary).limit(1)).first()
    return [tuple(r) for r in whole], boundary if older is not None else None


# ---------- overview ----------


def active_points(session: Session, cooperative_id: uuid.UUID) -> list[tuple[MonitoringPoint, str]]:
    stmt = (
        select(MonitoringPoint, Block.code)
        .join(Block, Block.id == MonitoringPoint.block_id)
        .where(MonitoringPoint.cooperative_id == cooperative_id, MonitoringPoint.is_active.is_(True))
        .order_by(MonitoringPoint.kind, MonitoringPoint.code)  # enum order: sentinel, rain_gauge, peat_well
    )
    return [(p, code) for p, code in session.execute(stmt)]


def last_reading_at(session: Session, point_ids: Sequence[uuid.UUID]) -> dict[uuid.UUID, datetime]:
    stmt = (
        select(Reading.monitoring_point_id, func.max(Reading.measured_at))
        .where(Reading.monitoring_point_id.in_(point_ids))
        .group_by(Reading.monitoring_point_id)
    )
    return {pid: at for pid, at in session.execute(stmt)}


def sum_since(
    session: Session, point_ids: Sequence[uuid.UUID], kind: ReadingKind, start: datetime, end: datetime
) -> dict[uuid.UUID, Decimal]:
    stmt = (
        select(Reading.monitoring_point_id, func.sum(Reading.value))
        .where(
            Reading.monitoring_point_id.in_(point_ids),
            Reading.kind == kind,
            Reading.measured_at >= start,
            Reading.measured_at < end,
        )
        .group_by(Reading.monitoring_point_id)
    )
    return {pid: Decimal(total) for pid, total in session.execute(stmt)}


def latest_reading(session: Session, point_id: uuid.UUID, kind: ReadingKind) -> Reading | None:
    stmt = (
        select(Reading)
        .where(Reading.monitoring_point_id == point_id, Reading.kind == kind)
        .order_by(Reading.measured_at.desc(), Reading.id.desc())
        .limit(1)
    )
    return session.scalar(stmt)


def weekly_catch(
    session: Session, cooperative_id: uuid.UUID, timezone: str, start: datetime, end: datetime
) -> dict[tuple[uuid.UUID, datetime], tuple[Decimal, int]]:
    """(sentinel id, local Monday 00:00 as naive datetime) -> (catch total, number of catch rows) in [start, end)."""
    local_week = func.date_trunc("week", func.timezone(timezone, Reading.measured_at))
    stmt = (
        select(Reading.monitoring_point_id, local_week, func.sum(Reading.value), func.count())
        .join(MonitoringPoint, MonitoringPoint.id == Reading.monitoring_point_id)
        .where(
            MonitoringPoint.cooperative_id == cooperative_id,
            Reading.kind == ReadingKind.CATCH,
            Reading.measured_at >= start,
            Reading.measured_at < end,
        )
        .group_by(Reading.monitoring_point_id, local_week)
    )
    return {(pid, week): (Decimal(total), count) for pid, week, total, count in session.execute(stmt)}


# ---------- alerts ----------

_LEVEL_ORDER = {AlertLevel.RED: 0, AlertLevel.YELLOW: 1, AlertLevel.INFO: 2}


def _alert_summary_select() -> Select[Any]:
    point = aliased(MonitoringPoint)
    return (
        select(Alert, Block.code, point.code)
        .outerjoin(Block, Block.id == Alert.block_id)
        .outerjoin(point, point.id == Alert.monitoring_point_id)
    )


def unresolved_alerts(session: Session, cooperative_id: uuid.UUID) -> list[tuple[Alert, str | None, str | None]]:
    """Alerts still open (open or acknowledged), red first, then yellow, then info; newest first in a level."""
    stmt = _alert_summary_select().where(Alert.cooperative_id == cooperative_id, Alert.status != AlertStatus.RESOLVED)
    rows = [(a, b, p) for a, b, p in session.execute(stmt)]
    rows.sort(key=lambda r: (r[0].opened_at, r[0].id), reverse=True)
    rows.sort(key=lambda r: _LEVEL_ORDER[r[0].level])  # stable: keeps time order inside a level
    return rows


def alert_page(
    session: Session,
    cooperative_id: uuid.UUID,
    *,
    statuses: Sequence[AlertStatus],
    levels: Sequence[AlertLevel],
    types: Sequence[AlertType],
    before: datetime | None,
    limit: int,
) -> tuple[list[tuple[Alert, str | None, str | None]], datetime | None]:
    stmt = _alert_summary_select().where(Alert.cooperative_id == cooperative_id)
    if statuses:
        stmt = stmt.where(Alert.status.in_(statuses))
    if levels:
        stmt = stmt.where(Alert.level.in_(levels))
    if types:
        stmt = stmt.where(Alert.type.in_(types))
    rows, next_before = keyset_page(session, stmt, Alert.opened_at, [Alert.id.desc()], before, limit)
    return [(a, b, p) for a, b, p in rows], next_before


def alert_with_codes(
    session: Session, cooperative_id: uuid.UUID, alert_id: uuid.UUID
) -> tuple[Alert, str | None, str | None] | None:
    stmt = _alert_summary_select().where(Alert.cooperative_id == cooperative_id, Alert.id == alert_id)
    row = session.execute(stmt).first()
    return None if row is None else (row[0], row[1], row[2])


def people(session: Session, user_ids: Sequence[uuid.UUID]) -> dict[uuid.UUID, str]:
    if not user_ids:
        return {}
    return {uid: name for uid, name in session.execute(select(User.id, User.name).where(User.id.in_(user_ids)))}


def alert_actions(session: Session, alert_id: uuid.UUID) -> list[tuple[Action, str | None, str]]:
    stmt = (
        select(Action, Block.code, User.name)
        .outerjoin(Block, Block.id == Action.block_id)
        .join(User, User.id == Action.performed_by)
        .where(Action.alert_id == alert_id)
        .order_by(Action.performed_at.desc(), Action.id)
    )
    return [(a, b, n) for a, b, n in session.execute(stmt)]


# ---------- notifications ----------

_RECIPIENT = (Recipient.id, Recipient.name, Recipient.role_label)  # never phone_e164


def _notification_select() -> Select[Any]:
    return select(Notification, *_RECIPIENT).join(Recipient, Recipient.id == Notification.recipient_id)


NotificationRow = tuple[Notification, uuid.UUID, str, str]


def latest_notifications(session: Session, cooperative_id: uuid.UUID, limit: int) -> list[NotificationRow]:
    stmt = (
        _notification_select()
        .where(Notification.cooperative_id == cooperative_id)
        .order_by(_second(Notification.created_at).desc(), Recipient.id, Notification.id)
        .limit(limit)
    )
    return [tuple(r) for r in session.execute(stmt)]  # type: ignore[misc]


def alert_notifications(session: Session, alert_id: uuid.UUID) -> list[NotificationRow]:
    stmt = (
        _notification_select()
        .where(Notification.alert_id == alert_id)
        .order_by(_second(Notification.created_at).desc(), Recipient.id, Notification.id)
    )
    return [tuple(r) for r in session.execute(stmt)]  # type: ignore[misc]


def notification_page(
    session: Session,
    cooperative_id: uuid.UUID,
    *,
    statuses: Sequence[NotificationStatus],
    alert_id: uuid.UUID | None,
    before: datetime | None,
    limit: int,
) -> tuple[list[NotificationRow], datetime | None]:
    stmt = _notification_select().where(Notification.cooperative_id == cooperative_id)
    if statuses:
        stmt = stmt.where(Notification.status.in_(statuses))
    if alert_id is not None:
        stmt = stmt.where(Notification.alert_id == alert_id)
    rows, next_before = keyset_page(
        session, stmt, Notification.created_at, [Recipient.id, Notification.id], before, limit
    )
    return [tuple(r) for r in rows], next_before  # type: ignore[misc]
