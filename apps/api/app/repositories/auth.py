import uuid
from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import Cooperative, CooperativeSettings, User, UserSession


def user_by_phone(session: Session, phone_e164: str) -> User | None:
    return session.scalar(select(User).where(User.phone_e164 == phone_e164))


def add_session(
    session: Session, user_id: uuid.UUID, token_hash: str, now: datetime, expires_at: datetime, user_agent: str | None
) -> None:
    session.add(
        UserSession(
            user_id=user_id, token_hash=token_hash, last_used_at=now, expires_at=expires_at, user_agent=user_agent
        )
    )


def session_with_user(session: Session, token_hash: str) -> tuple[UserSession, User] | None:
    row = session.execute(
        select(UserSession, User).join(User, User.id == UserSession.user_id).where(UserSession.token_hash == token_hash)
    ).first()
    return (row[0], row[1]) if row else None


def delete_session(session: Session, token_hash: str) -> int:
    return session.execute(delete(UserSession).where(UserSession.token_hash == token_hash)).rowcount


def cooperative_refs(session: Session, cooperative_id: uuid.UUID | None) -> list[tuple[Cooperative, bool]]:
    """(cooperative, demo_mode) for one cooperative, or for all when `cooperative_id` is None."""
    stmt = (
        select(Cooperative, CooperativeSettings.demo_mode)
        .outerjoin(CooperativeSettings, CooperativeSettings.cooperative_id == Cooperative.id)
        .order_by(Cooperative.name)
    )
    if cooperative_id is not None:
        stmt = stmt.where(Cooperative.id == cooperative_id)
    return [(coop, bool(demo)) for coop, demo in session.execute(stmt)]


def cooperative_exists(session: Session, cooperative_id: uuid.UUID) -> bool:
    return session.scalar(select(Cooperative.id).where(Cooperative.id == cooperative_id)) is not None
