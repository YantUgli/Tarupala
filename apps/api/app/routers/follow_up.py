"""Alert follow-up (A10): acknowledgeAlert, resolveAlert, createAction, listActions. Roles come from x-roles."""

import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.models.enums import ActionType
from app.problems import PROBLEM_MEDIA_TYPE
from app.routers.deps import CurrentAccess, DbSession, Now
from app.schemas.dashboard import Action, ActionList, AlertDetail
from app.schemas.follow_up import ActionCreate, ResolveAlertRequest
from app.services import follow_up as service

router = APIRouter(prefix="/cooperatives/{cooperative_id}", tags=["alerts", "field"])

_PROBLEM = {"content": {PROBLEM_MEDIA_TYPE: {}}}
_ERRORS = {
    401: {"description": "unauthenticated", **_PROBLEM},
    403: {"description": "forbidden, auto_resolve_only", **_PROBLEM},
    404: {"description": "not_found", **_PROBLEM},
}
_CONFLICT = {409: {"description": "alert_already_resolved", **_PROBLEM}}
_INVALID = {422: {"description": "validation_error", **_PROBLEM}}


def _who(access: CurrentAccess):  # noqa: ANN202
    assert access.cooperative_id is not None and access.user is not None
    return access.cooperative_id, access.user


@router.post(
    "/alerts/{alert_id}/acknowledge",
    operation_id="acknowledgeAlert",
    response_model=AlertDetail,
    responses={**_ERRORS, **_CONFLICT},
)
def acknowledge_alert(
    cooperative_id: uuid.UUID, alert_id: str, access: CurrentAccess, session: DbSession, now: Now
) -> AlertDetail:
    coop, user = _who(access)
    return AlertDetail.model_validate(service.acknowledge(session, coop, alert_id, user, now))


@router.post(
    "/alerts/{alert_id}/resolve",
    operation_id="resolveAlert",
    response_model=AlertDetail,
    responses={**_ERRORS, **_CONFLICT, **_INVALID},
)
def resolve_alert(
    cooperative_id: uuid.UUID,
    alert_id: str,
    body: ResolveAlertRequest,
    access: CurrentAccess,
    session: DbSession,
    now: Now,
) -> AlertDetail:
    coop, user = _who(access)
    return AlertDetail.model_validate(service.resolve(session, coop, alert_id, body, user, now))


@router.get("/actions", operation_id="listActions", response_model=ActionList, responses=_ERRORS | _INVALID)
def list_actions(
    cooperative_id: uuid.UUID,
    access: CurrentAccess,
    session: DbSession,
    block_id: Annotated[uuid.UUID | None, Query()] = None,
    action_type: Annotated[ActionType | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    before: Annotated[datetime | None, Query()] = None,
) -> ActionList:
    coop, _ = _who(access)
    if before is not None and before.tzinfo is None:
        before = before.replace(tzinfo=UTC)
    result = service.list_actions(session, coop, block_id=block_id, action_type=action_type, before=before, limit=limit)
    return ActionList.model_validate(result)


@router.post(
    "/actions",
    operation_id="createAction",
    status_code=status.HTTP_201_CREATED,
    response_model=Action,
    responses=_ERRORS | _INVALID,
)
def create_action(
    cooperative_id: uuid.UUID, body: ActionCreate, access: CurrentAccess, session: DbSession, now: Now
) -> Action:
    coop, user = _who(access)
    return Action.model_validate(service.create_action(session, coop, body, user, now))
