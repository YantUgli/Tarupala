"""Role and cooperative checks (K33). Allowed roles come from the contract's `x-roles`, never retyped here."""

import uuid
from collections.abc import Collection

from sqlalchemy.orm import Session

from app.models import User
from app.models.enums import UserRole
from app.problems import ProblemError
from app.repositories import auth as auth_repo

FORBIDDEN = "Peran Anda tidak boleh membuka ini."
NOT_FOUND = "Koperasi tidak ditemukan."


def check_role(user: User, roles: Collection[str]) -> None:
    if "any" not in roles and user.role.value not in roles:
        raise ProblemError(403, "forbidden", FORBIDDEN)


def check_cooperative(session: Session, user: User, raw_cooperative_id: str) -> uuid.UUID:
    """Members only see their own cooperative (403 otherwise, whether it exists or not, so ids do not leak);
    tarupala_admin sees all, and gets 404 for one that does not exist."""
    try:
        cooperative_id = uuid.UUID(raw_cooperative_id)
    except ValueError:
        cooperative_id = None
    if user.role != UserRole.TARUPALA_ADMIN:
        if cooperative_id is None or user.cooperative_id != cooperative_id:
            raise ProblemError(403, "forbidden", FORBIDDEN)
        return cooperative_id
    if cooperative_id is None or not auth_repo.cooperative_exists(session, cooperative_id):
        raise ProblemError(404, "not_found", NOT_FOUND)
    return cooperative_id
