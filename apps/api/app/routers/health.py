from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_session
from app.problems import PROBLEM_MEDIA_TYPE
from app.schemas.health import Health
from app.services import health as health_service
from app.timeutil import utc_now

router = APIRouter(tags=["system"])

DbSession = Annotated[Session, Depends(get_session)]


@router.get(
    "/health",
    operation_id="getHealth",
    response_model=Health,
    responses={
        503: {
            "description": "Basis data tidak terjangkau (db_unavailable)",
            "content": {PROBLEM_MEDIA_TYPE: {}},
        }
    },
)
def get_health(session: DbSession) -> Health:
    return Health.model_validate(health_service.check(session, utc_now()))
