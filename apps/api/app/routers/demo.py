"""Demo tools: reset (04 §8c) and simulated input (01 §3f).
Role (tarupala_admin) and cooperative checks come from the app-wide guard."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.config import Settings, get_settings
from app.problems import PROBLEM_MEDIA_TYPE
from app.routers.deps import CurrentAccess, DbSession, Now
from app.schemas.demo import DemoInjectRequest, DemoInjectResult, DemoResetResult
from app.services import demo as service
from app.services import sources

router = APIRouter(prefix="/cooperatives/{cooperative_id}/demo", tags=["demo"])

_PROBLEM = {"content": {PROBLEM_MEDIA_TYPE: {}}}


@router.post(
    "/reset",
    operation_id="resetDemo",
    response_model=DemoResetResult,
    responses={
        401: {"description": "unauthenticated", **_PROBLEM},
        403: {"description": "forbidden / demo_mode_off", **_PROBLEM},
        404: {"description": "not_found", **_PROBLEM},
    },
)
def reset_demo(
    cooperative_id: uuid.UUID,
    access: CurrentAccess,
    session: DbSession,
    now: Now,
    settings: Annotated[Settings, Depends(get_settings)],
) -> DemoResetResult:
    assert access.cooperative_id is not None
    reset_at = service.reset_demo(session, access.cooperative_id, now, settings)
    return DemoResetResult(reset_at=reset_at, fixtures_loaded=True)


@router.post(
    "/inject",
    operation_id="injectDemoReading",
    response_model=DemoInjectResult,
    responses={
        401: {"description": "unauthenticated", **_PROBLEM},
        403: {"description": "forbidden / demo_mode_off", **_PROBLEM},
        404: {"description": "not_found", **_PROBLEM},
        409: {"description": "point_not_simulated", **_PROBLEM},
        422: {"description": "validation_error", **_PROBLEM},
    },
)
def inject_demo_reading(
    cooperative_id: uuid.UUID,
    body: DemoInjectRequest,
    access: CurrentAccess,
    session: DbSession,
    now: Now,
    settings: Annotated[Settings, Depends(get_settings)],
) -> DemoInjectResult:
    assert access.cooperative_id is not None
    result = sources.inject(
        session,
        access.cooperative_id,
        point_id=body.monitoring_point_id,
        kind=body.kind,
        count=body.count,
        depth_cm=body.depth_cm,
        now=now,
        settings=settings,
    )
    return DemoInjectResult.model_validate(vars(result))
