"""Upserts used by the fixture loader (keyed by the fixture's fixed ids, so reruns give the same rows)."""

from collections.abc import Sequence
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import Base, User


def upsert(session: Session, model: type[Base], rows: Sequence[dict[str, Any]], key: str = "id") -> None:
    """INSERT … ON CONFLICT (key) DO UPDATE every given column except `created_at` (kept from the first load)."""
    if not rows:
        return
    stmt = insert(model).values(list(rows))
    columns = [c for c in rows[0] if c not in (key, "created_at")]
    stmt = stmt.on_conflict_do_update(index_elements=[key], set_={c: stmt.excluded[c] for c in columns})
    session.execute(stmt)


def password_hashes(session: Session, user_ids: Sequence[Any]) -> dict[Any, str]:
    rows = session.execute(select(User.id, User.password_hash).where(User.id.in_(user_ids)))
    return {user_id: password_hash for user_id, password_hash in rows}
