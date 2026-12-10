from fastapi import APIRouter, Request, Response
from fastapi.responses import Response as PlainResponse

from app.problems import PROBLEM_MEDIA_TYPE
from app.routers.deps import CurrentAccess, DbSession, Now, clear_session_cookie, set_session_cookie
from app.schemas.auth import LoginRequest, Me
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["auth"])

_PROBLEM = {"content": {PROBLEM_MEDIA_TYPE: {}}}


@router.post(
    "/login",
    operation_id="login",
    response_model=Me,
    responses={401: {"description": "invalid_credentials", **_PROBLEM}},
)
def login(body: LoginRequest, request: Request, response: Response, session: DbSession, now: Now) -> Me:
    token, user = auth_service.login(session, body.phone_e164, body.password, now, request.headers.get("user-agent"))
    set_session_cookie(response, token)
    return Me.model_validate(auth_service.me(session, user))


@router.post(
    "/logout",
    operation_id="logout",
    status_code=204,
    response_class=PlainResponse,
    responses={401: {"description": "unauthenticated", **_PROBLEM}},
)
def logout(access: CurrentAccess, session: DbSession) -> PlainResponse:
    assert access.token is not None  # the guard guarantees a session for x-roles "any"
    auth_service.logout(session, access.token)
    response = PlainResponse(status_code=204)
    clear_session_cookie(response)
    return response


@router.get(
    "/me",
    operation_id="getMe",
    response_model=Me,
    responses={401: {"description": "unauthenticated", **_PROBLEM}},
)
def get_me(access: CurrentAccess, session: DbSession) -> Me:
    assert access.user is not None
    return Me.model_validate(auth_service.me(session, access.user))
