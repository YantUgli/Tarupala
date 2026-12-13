"""Field input (A06): submitCensusSurvey. Roles come from x-roles; the surveyor is the signed-in user."""

import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Query, Response, status

from app.problems import PROBLEM_MEDIA_TYPE
from app.routers.deps import CurrentAccess, DbSession, Now
from app.schemas.field import CensusSurvey, CensusSurveyCreate, CensusSurveyList
from app.services import census as service

router = APIRouter(prefix="/cooperatives/{cooperative_id}", tags=["field"])

_PROBLEM = {"content": {PROBLEM_MEDIA_TYPE: {}}}


@router.post(
    "/census-surveys",
    operation_id="submitCensusSurvey",
    status_code=status.HTTP_201_CREATED,
    response_model=CensusSurvey,
    responses={
        200: {"description": "already stored (resent)", "model": CensusSurvey},
        401: {"description": "unauthenticated", **_PROBLEM},
        403: {"description": "forbidden", **_PROBLEM},
        404: {"description": "not_found", **_PROBLEM},
        409: {"description": "census_id_conflict", **_PROBLEM},
        422: {"description": "validation_error", **_PROBLEM},
    },
)
def submit_census_survey(
    cooperative_id: uuid.UUID,
    body: CensusSurveyCreate,
    access: CurrentAccess,
    session: DbSession,
    now: Now,
    response: Response,
) -> CensusSurvey:
    assert access.cooperative_id is not None and access.user is not None
    result = service.submit(session, access.cooperative_id, access.user, body, now)
    if not result.created:
        response.status_code = status.HTTP_200_OK
    return CensusSurvey.model_validate(result.survey)


@router.get(
    "/census-surveys",
    operation_id="listCensusSurveys",
    response_model=CensusSurveyList,
    responses={
        401: {"description": "unauthenticated", **_PROBLEM},
        403: {"description": "forbidden", **_PROBLEM},
        404: {"description": "not_found", **_PROBLEM},
        422: {"description": "validation_error", **_PROBLEM},
    },
)
def list_census_surveys(
    cooperative_id: uuid.UUID,
    access: CurrentAccess,
    session: DbSession,
    block_id: Annotated[uuid.UUID | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    before: Annotated[datetime | None, Query()] = None,
) -> CensusSurveyList:
    assert access.cooperative_id is not None
    if before is not None and before.tzinfo is None:
        before = before.replace(tzinfo=UTC)  # the API sends UTC with Z
    result = service.list_surveys(session, access.cooperative_id, block_id=block_id, before=before, limit=limit)
    return CensusSurveyList.model_validate(result)
