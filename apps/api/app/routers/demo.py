"""Demo tools (04 §8c). Role (tarupala_admin) and cooperative checks come from the app-wide guard."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.config import Settings, get_settings
from app.problems import PROBLEM_MEDIA_TYPE
from app.routers.deps import CurrentAccess, DbSession, Now
from app.schemas.demo import DemoResetResult
from app.services import demo as service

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
