"""Monthly report data (A06): getMonthlyReportData for the printable page. Roles come from x-roles."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Path

from app.problems import PROBLEM_MEDIA_TYPE
from app.routers.deps import CurrentAccess, DbSession, Now
from app.schemas.reports import MonthlyReportData
from app.services import reports as service

router = APIRouter(prefix="/cooperatives/{cooperative_id}", tags=["reports"])

_PROBLEM = {"content": {PROBLEM_MEDIA_TYPE: {}}}

Period = Annotated[str, Path(pattern=r"^[0-9]{4}-(0[1-9]|1[0-2])$")]


@router.get(
    "/reports/monthly/{period}",
    operation_id="getMonthlyReportData",
    response_model=MonthlyReportData,
    responses={
        401: {"description": "unauthenticated", **_PROBLEM},
        403: {"description": "forbidden", **_PROBLEM},
        404: {"description": "not_found", **_PROBLEM},
        422: {"description": "validation_error", **_PROBLEM},
    },
)
def get_monthly_report_data(
    cooperative_id: uuid.UUID, period: Period, access: CurrentAccess, session: DbSession, now: Now
) -> MonthlyReportData:
    assert access.cooperative_id is not None
    return MonthlyReportData.model_validate(service.monthly_report(session, access.cooperative_id, period, now))
