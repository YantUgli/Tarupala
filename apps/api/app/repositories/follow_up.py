"""Queries of the alert follow-up (A10): alert row lock, ownership checks, actions and their pages."""

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Action, Alert, Block, MonitoringPoint, User
from app.models.enums import ActionType
from app.repositories.dashboard import keyset_page


def locked_alert(session: Session, cooperative_id: uuid.UUID, alert_id: uuid.UUID) -> Alert | None:
    """The alert row, locked until commit so two people closing it at once are handled one after the other."""
    stmt = (
        select(Alert)
        .where(Alert.cooperative_id == cooperative_id, Alert.id == alert_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return session.scalar(stmt)


def alert_of_cooperative(session: Session, cooperative_id: uuid.UUID, alert_id: uuid.UUID) -> bool:
    stmt = select(Alert.id).where(Alert.cooperative_id == cooperative_id, Alert.id == alert_id)
    return session.scalar(stmt) is not None


def point_of_cooperative(session: Session, cooperative_id: uuid.UUID, point_id: uuid.UUID) -> bool:
    stmt = select(MonitoringPoint.id).where(
        MonitoringPoint.cooperative_id == cooperative_id, MonitoringPoint.id == point_id
    )
    return session.scalar(stmt) is not None


def add_action(session: Session, action: Action) -> None:
    session.add(action)
    session.flush()


def action_row(session: Session, action_id: uuid.UUID) -> tuple[Action, str | None, str]:
    stmt = (
        select(Action, Block.code, User.name)
        .outerjoin(Block, Block.id == Action.block_id)
        .join(User, User.id == Action.performed_by)
        .where(Action.id == action_id)
    )
    row = session.execute(stmt).one()
    return row[0], row[1], row[2]


def action_page(
    session: Session,
    cooperative_id: uuid.UUID,
    *,
    block_id: uuid.UUID | None,
    action_type: ActionType | None,
    before: datetime | None,
    limit: int,
) -> tuple[Sequence[tuple[Action, str | None, str]], datetime | None]:
    stmt = (
        select(Action, Block.code, User.name)
        .outerjoin(Block, Block.id == Action.block_id)
        .join(User, User.id == Action.performed_by)
        .where(Action.cooperative_id == cooperative_id)
    )
    if block_id is not None:
        stmt = stmt.where(Action.block_id == block_id)
    if action_type is not None:
        stmt = stmt.where(Action.action_type == action_type)
    rows, next_before = keyset_page(session, stmt, Action.performed_at, [Action.id], before, limit)
    return [(a, b, n) for a, b, n in rows], next_before
