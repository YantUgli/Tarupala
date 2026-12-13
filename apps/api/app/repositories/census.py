"""Census survey queries (submitCensusSurvey, monthly report)."""

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import Block, CensusSurvey, User
from app.repositories.dashboard import keyset_page

CensusRow = tuple[CensusSurvey, str, str]  # survey, block code, surveyor name


def block_of_cooperative(session: Session, cooperative_id: uuid.UUID, block_id: uuid.UUID) -> Block | None:
    return session.scalar(select(Block).where(Block.id == block_id, Block.cooperative_id == cooperative_id))


def insert_if_new(session: Session, values: dict[str, Any]) -> bool:
    """True when the row was inserted; False when a survey with this id already exists (any cooperative)."""
    stmt = insert(CensusSurvey).values(**values).on_conflict_do_nothing(index_elements=["id"])
    return session.execute(stmt.returning(CensusSurvey.id)).first() is not None


def _select() -> Any:
    return (
        select(CensusSurvey, Block.code, User.name)
        .join(Block, Block.id == CensusSurvey.block_id)
        .join(User, User.id == CensusSurvey.surveyor_user_id)
    )


def survey(session: Session, survey_id: uuid.UUID) -> CensusRow | None:
    row = session.execute(_select().where(CensusSurvey.id == survey_id).execution_options(populate_existing=True))
    found = row.first()
    return None if found is None else (found[0], found[1], found[2])


def surveys_between(session: Session, cooperative_id: uuid.UUID, first: date, last: date) -> list[CensusRow]:
    """Surveys with `first <= surveyed_at <= last`, oldest first."""
    stmt = (
        _select()
        .where(
            CensusSurvey.cooperative_id == cooperative_id,
            CensusSurvey.surveyed_at >= first,
            CensusSurvey.surveyed_at <= last,
        )
        .order_by(CensusSurvey.surveyed_at, CensusSurvey.received_at, CensusSurvey.id)
    )
    return [(s, code, name) for s, code, name in session.execute(stmt)]


def survey_page(
    session: Session, cooperative_id: uuid.UUID, *, block_id: uuid.UUID | None, before: datetime | None, limit: int
) -> tuple[list[CensusRow], datetime | None]:
    """One page of surveys, newest `received_at` first then `id` (same paging as listAlerts, K49)."""
    stmt = _select().where(CensusSurvey.cooperative_id == cooperative_id)
    if block_id is not None:
        stmt = stmt.where(CensusSurvey.block_id == block_id)
    rows, next_before = keyset_page(session, stmt, CensusSurvey.received_at, [CensusSurvey.id.desc()], before, limit)
    return [(s, code, name) for s, code, name in rows], next_before
