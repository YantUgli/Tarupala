"""Monthly report: data for the printable page (A06) and the PDF files (A09). Roles come from x-roles."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Path
from fastapi.responses import FileResponse

from app.config import Settings, get_settings
from app.problems import PROBLEM_MEDIA_TYPE
from app.routers.deps import CurrentAccess, DbSession, Now
from app.schemas.reports import MonthlyReportData, MonthlyReportFile, MonthlyReportFileList
from app.services import report_pdf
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


@router.get(
    "/reports/monthly",
    operation_id="listMonthlyReportFiles",
    response_model=MonthlyReportFileList,
    responses={
        401: {"description": "unauthenticated", **_PROBLEM},
        403: {"description": "forbidden", **_PROBLEM},
        404: {"description": "not_found", **_PROBLEM},
    },
)
def list_monthly_report_files(
    cooperative_id: uuid.UUID, access: CurrentAccess, session: DbSession
) -> MonthlyReportFileList:
    assert access.cooperative_id is not None
    return MonthlyReportFileList.model_validate({"items": report_pdf.list_files(session, access.cooperative_id)})


@router.get(
    "/reports/monthly/{period}/pdf",
    operation_id="downloadMonthlyReportPdf",
    response_class=FileResponse,
    responses={
        200: {"content": {"application/pdf": {}}, "description": "Berkas PDF"},
        401: {"description": "unauthenticated", **_PROBLEM},
        403: {"description": "forbidden", **_PROBLEM},
        404: {"description": "not_found", **_PROBLEM},
    },
)
def download_monthly_report_pdf(
    cooperative_id: uuid.UUID,
    period: Period,
    access: CurrentAccess,
    session: DbSession,
    settings: Annotated[Settings, Depends(get_settings)],
) -> FileResponse:
    assert access.cooperative_id is not None
    path = report_pdf.file_path(session, access.cooperative_id, period, settings)
    return FileResponse(
        path,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="rekap-tarupala-{period}.pdf"'},
    )


@router.post(
    "/reports/monthly/{period}/pdf",
    operation_id="generateMonthlyReportPdf",
    status_code=201,
    response_model=MonthlyReportFile,
    responses={
        401: {"description": "unauthenticated", **_PROBLEM},
        403: {"description": "forbidden", **_PROBLEM},
        404: {"description": "not_found", **_PROBLEM},
    },
)
def generate_monthly_report_pdf(
    cooperative_id: uuid.UUID,
    period: Period,
    access: CurrentAccess,
    session: DbSession,
    now: Now,
    settings: Annotated[Settings, Depends(get_settings)],
) -> MonthlyReportFile:
    """Renders now (sync def: FastAPI runs it in the threadpool, 01 §3e). No reminder is sent from here."""
    assert access.cooperative_id is not None and access.user is not None
    row = report_pdf.generate(session, access.cooperative_id, period, now, settings, generated_by=access.user.id)
    return MonthlyReportFile.model_validate(row)
