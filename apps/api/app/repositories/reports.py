"""Monthly report queries (getMonthlyReportData). Every query is scoped by cooperative and [start, end) in UTC."""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session, aliased

from app.models import Action, Alert, Block, MonitoringPoint, Reading, User
from app.models.enums import AlertLevel, ReadingKind


def alerts_opened(
    session: Session, cooperative_id: uuid.UUID, start: datetime, end: datetime
) -> list[tuple[Alert, str | None, str | None]]:
    """Yellow and red alerts opened in [start, end), oldest first, with block and point codes."""
    point = aliased(MonitoringPoint)
    stmt = (
        select(Alert, Block.code, point.code)
        .outerjoin(Block, Block.id == Alert.block_id)
        .outerjoin(point, point.id == Alert.monitoring_point_id)
        .where(
            Alert.cooperative_id == cooperative_id,
            Alert.level.in_([AlertLevel.YELLOW, AlertLevel.RED]),
            Alert.opened_at >= start,
            Alert.opened_at < end,
        )
        .order_by(Alert.opened_at, Alert.id)
    )
    return [(a, b, p) for a, b, p in session.execute(stmt)]


def actions_performed(
    session: Session, cooperative_id: uuid.UUID, start: datetime, end: datetime
) -> list[tuple[Action, str | None, str]]:
    """Actions performed in [start, end), oldest first, with block code and performer name."""
    stmt = (
        select(Action, Block.code, User.name)
        .outerjoin(Block, Block.id == Action.block_id)
        .join(User, User.id == Action.performed_by)
        .where(Action.cooperative_id == cooperative_id, Action.performed_at >= start, Action.performed_at < end)
        .order_by(Action.performed_at, Action.id)
    )
    return [(a, b, n) for a, b, n in session.execute(stmt)]


def reading_total(
    session: Session, cooperative_id: uuid.UUID, kind: ReadingKind, start: datetime, end: datetime
) -> Decimal | None:
    """Sum of normalised readings of one kind measured in [start, end); None when there is none."""
    stmt = (
        select(func.sum(Reading.value))
        .join(MonitoringPoint, MonitoringPoint.id == Reading.monitoring_point_id)
        .where(
            MonitoringPoint.cooperative_id == cooperative_id,
            Reading.kind == kind,
            Reading.measured_at >= start,
            Reading.measured_at < end,
        )
    )
    return session.scalar(stmt)
