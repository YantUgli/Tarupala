"""Dashboard reads (A05): overview, weekly catch series, alerts and notifications. Roles come from x-roles."""

import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Query

from app.models.enums import AlertLevel, AlertStatus, AlertType, NotificationStatus
from app.problems import PROBLEM_MEDIA_TYPE
from app.routers.deps import CurrentAccess, DbSession, Now
from app.schemas.dashboard import AlertDetail, AlertList, CatchWeeklySeries, NotificationList, Overview
from app.services import dashboard as service

router = APIRouter(prefix="/cooperatives/{cooperative_id}", tags=["dashboard"])

_PROBLEM = {"content": {PROBLEM_MEDIA_TYPE: {}}}
_ERRORS = {
    401: {"description": "unauthenticated", **_PROBLEM},
    403: {"description": "forbidden", **_PROBLEM},
    404: {"description": "not_found", **_PROBLEM},
}

Limit = Annotated[int, Query(ge=1, le=100)]
Before = Annotated[datetime | None, Query()]


def _coop(access: CurrentAccess) -> uuid.UUID:
    assert access.cooperative_id is not None
    return access.cooperative_id


def _user(access: CurrentAccess):  # noqa: ANN202
    assert access.user is not None
    return access.user


def _utc(value: datetime | None) -> datetime | None:
    """`before` without an offset is read as UTC (the API sends UTC with Z)."""
    if value is None or value.tzinfo is not None:
        return value
    return value.replace(tzinfo=UTC)


@router.get("/overview", operation_id="getOverview", response_model=Overview, responses=_ERRORS)
def get_overview(cooperative_id: uuid.UUID, access: CurrentAccess, session: DbSession, now: Now) -> Overview:
    return Overview.model_validate(service.overview(session, _coop(access), _user(access), now))


@router.get(
    "/series/catch-weekly", operation_id="getCatchWeeklySeries", response_model=CatchWeeklySeries, responses=_ERRORS
)
def get_catch_weekly_series(
    cooperative_id: uuid.UUID,
    access: CurrentAccess,
    session: DbSession,
    now: Now,
    weeks: Annotated[int, Query(ge=1, le=52)] = 12,
) -> CatchWeeklySeries:
    return CatchWeeklySeries.model_validate(service.catch_weekly_series(session, _coop(access), weeks, now))


@router.get("/alerts", operation_id="listAlerts", response_model=AlertList, responses=_ERRORS)
def list_alerts(
    cooperative_id: uuid.UUID,
    access: CurrentAccess,
    session: DbSession,
    status: Annotated[list[AlertStatus] | None, Query()] = None,
    level: Annotated[list[AlertLevel] | None, Query()] = None,
    type: Annotated[list[AlertType] | None, Query()] = None,  # noqa: A002 (contract parameter name)
    limit: Limit = 50,
    before: Before = None,
) -> AlertList:
    result = service.list_alerts(
        session,
        _coop(access),
        statuses=status or [],
        levels=level or [],
        types=type or [],
        before=_utc(before),
        limit=limit,
    )
    return AlertList.model_validate(result)


@router.get("/alerts/{alert_id}", operation_id="getAlert", response_model=AlertDetail, responses=_ERRORS)
def get_alert(cooperative_id: uuid.UUID, alert_id: str, access: CurrentAccess, session: DbSession) -> AlertDetail:
    return AlertDetail.model_validate(service.get_alert(session, _coop(access), alert_id, _user(access)))


@router.get("/notifications", operation_id="listNotifications", response_model=NotificationList, responses=_ERRORS)
def list_notifications(
    cooperative_id: uuid.UUID,
    access: CurrentAccess,
    session: DbSession,
    status: Annotated[list[NotificationStatus] | None, Query()] = None,
    alert_id: Annotated[uuid.UUID | None, Query()] = None,
    limit: Limit = 50,
    before: Before = None,
) -> NotificationList:
    result = service.list_notifications(
        session, _coop(access), statuses=status or [], alert_id=alert_id, before=_utc(before), limit=limit
    )
    return NotificationList.model_validate(result)
