"""Login sessions (01 §7, K30): random token in the `trp_session` cookie, only its SHA-256 in `sessions`.

A session is valid for 7 days since it was last used; each use extends it. `now` always comes from the caller.
"""

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.models import User
from app.models.enums import UserRole
from app.problems import ProblemError
from app.repositories import auth as auth_repo
from app.services.security import new_session_token, sha256_hex, verify_password

logger = logging.getLogger(__name__)

SESSION_COOKIE = "trp_session"
SESSION_TTL = timedelta(days=7)
# Extend (write) a session at most once a minute: the dashboard polls every 3 s (K34).
TOUCH_EVERY = timedelta(minutes=1)
USER_AGENT_MAX = 300

INVALID_CREDENTIALS = "Nomor HP atau kata sandi salah."


@dataclass(frozen=True)
class Authenticated:
    user: User
    extended: bool  # True when expiry moved forward, so the cookie should be refreshed


def login(session: Session, phone_e164: str, password: str, now: datetime, user_agent: str | None) -> tuple[str, User]:
    """Return (token, user). Unknown number, wrong password and inactive user all give the same 401."""
    user = auth_repo.user_by_phone(session, phone_e164)
    ok = verify_password(user.password_hash if user else None, password)
    if user is None or not ok or not user.is_active:
        logger.info("masuk gagal")
        raise ProblemError(401, "invalid_credentials", INVALID_CREDENTIALS)
    token = new_session_token()
    agent = user_agent[:USER_AGENT_MAX] if user_agent else None
    auth_repo.add_session(session, user.id, sha256_hex(token), now, now + SESSION_TTL, agent)
    session.commit()
    logger.info("masuk", extra={"user_id": str(user.id), "role": user.role.value})
    return token, user


def authenticate(session: Session, token: str | None, now: datetime) -> Authenticated | None:
    """The signed-in user for a cookie token, extending the session; None when missing, unknown or expired."""
    if not token:
        return None
    found = auth_repo.session_with_user(session, sha256_hex(token))
    if found is None:
        return None
    row, user = found
    if now >= row.expires_at:
        auth_repo.delete_session(session, row.token_hash)
        session.commit()
        return None
    if not user.is_active:
        return None
    extended = now - row.last_used_at >= TOUCH_EVERY
    if extended:
        row.last_used_at = now
        row.expires_at = now + SESSION_TTL
        session.commit()
    return Authenticated(user=user, extended=extended)


def logout(session: Session, token: str) -> None:
    auth_repo.delete_session(session, sha256_hex(token))
    session.commit()


def me(session: Session, user: User) -> dict[str, Any]:
    """Shape of `Me`: one cooperative for cooperative users, all cooperatives for tarupala_admin."""
    if user.role == UserRole.TARUPALA_ADMIN:
        refs = auth_repo.cooperative_refs(session, None)
    elif user.cooperative_id is not None:
        refs = auth_repo.cooperative_refs(session, user.cooperative_id)
    else:
        refs = []
    return {
        "user": user,
        "cooperatives": [
            {"id": coop.id, "name": coop.name, "timezone": coop.timezone, "demo_mode": demo} for coop, demo in refs
        ],
    }
