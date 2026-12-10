"""Dependencies shared by every router: clock, DB session and the role guard (K33).

`require_access` is installed once on the whole app (main.py), so no route can skip it. It first applies the
CSRF Content-Type rule (app/csrf.py), then looks up the
matched route's operationId in the contract's `x-roles`:
- `public` / `device`: no session check here (device keys are checked by ingest);
- `any`: any signed-in user;
- role names: the user's role must be listed; with `{cooperative_id}` in the path the user must also belong to
  that cooperative (tarupala_admin: any existing cooperative).
"""

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated

from fastapi import Depends, Request, Response
from fastapi.routing import APIRoute
from sqlalchemy.orm import Session

from app.config import get_settings
from app.csrf import check_content_type
from app.db import get_session
from app.models import User
from app.problems import ProblemError
from app.services import access as access_service
from app.services import auth as auth_service
from app.spec import operation_roles
from app.timeutil import utc_now

API_PREFIX = "/api/v1"
NO_SESSION_ROLES = frozenset({"public", "device"})


def get_now() -> datetime:
    """Request time; tests override this dependency with a fake clock."""
    return utc_now()


DbSession = Annotated[Session, Depends(get_session)]
Now = Annotated[datetime, Depends(get_now)]


@dataclass(frozen=True)
class Access:
    user: User | None  # None on public routes
    token: str | None
    cooperative_id: uuid.UUID | None  # set when the path has {cooperative_id}


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        auth_service.SESSION_COOKIE,
        token,
        max_age=int(auth_service.SESSION_TTL.total_seconds()),
        path="/",
        httponly=True,
        samesite="lax",
        secure=get_settings().app_env == "prod",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        auth_service.SESSION_COOKIE,
        path="/",
        httponly=True,
        samesite="lax",
        secure=get_settings().app_env == "prod",
    )


def roles_for(request: Request) -> frozenset[str]:
    route = request.scope.get("route")
    operation_id = route.operation_id if isinstance(route, APIRoute) else None
    roles = operation_roles().get(operation_id or "")
    if not roles:  # fail closed: a route without x-roles in the contract is a programming error
        raise RuntimeError(f"route {request.url.path} has no x-roles in the contract (operationId={operation_id})")
    return roles


def require_access(request: Request, response: Response, session: DbSession, now: Now) -> Access:
    check_content_type(request, API_PREFIX)  # CSRF (01 §7), before anything else
    roles = roles_for(request)
    if roles & NO_SESSION_ROLES:
        return Access(user=None, token=None, cooperative_id=None)

    token = request.cookies.get(auth_service.SESSION_COOKIE)
    auth = auth_service.authenticate(session, token, now)
    if auth is None or token is None:
        raise ProblemError(401, "unauthenticated", "Silakan masuk terlebih dahulu.")
    if auth.extended:
        set_session_cookie(response, token)

    access_service.check_role(auth.user, roles)
    cooperative_id = None
    if "cooperative_id" in request.path_params:
        cooperative_id = access_service.check_cooperative(session, auth.user, request.path_params["cooperative_id"])
    return Access(user=auth.user, token=token, cooperative_id=cooperative_id)


CurrentAccess = Annotated[Access, Depends(require_access)]
