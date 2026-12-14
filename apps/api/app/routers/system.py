"""Admin page of the system's health (01 §8). Role (tarupala_admin) and cooperative checks come from the guard."""

import uuid

from fastapi import APIRouter

from app.problems import PROBLEM_MEDIA_TYPE
from app.routers.deps import CurrentAccess, DbSession, Now
from app.schemas.health import SystemHealth
from app.services import health as health_service

router = APIRouter(prefix="/cooperatives/{cooperative_id}", tags=["system"])

_PROBLEM = {"content": {PROBLEM_MEDIA_TYPE: {}}}


@router.get(
    "/system-health",
    operation_id="getSystemHealth",
    response_model=SystemHealth,
    responses={
        401: {"description": "unauthenticated", **_PROBLEM},
        403: {"description": "forbidden", **_PROBLEM},
        404: {"description": "not_found", **_PROBLEM},
    },
)
def get_system_health(cooperative_id: uuid.UUID, access: CurrentAccess, session: DbSession, now: Now) -> SystemHealth:
    assert access.cooperative_id is not None
    return SystemHealth.model_validate(health_service.system_health(session, access.cooperative_id, now))
