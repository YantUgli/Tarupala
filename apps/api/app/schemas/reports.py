"""getMonthlyReportData shape: the contract's core structure only (06 adds fields later, never changes these)."""

import uuid
from typing import Literal

from pydantic import BaseModel

from app.schemas.common import UtcDateTime
from app.schemas.dashboard import Action, AlertSummary, CatchWeeklySeries, PersonRef
from app.schemas.field import CensusSurvey
from app.schemas.master_data import Cooperative


class ReportSummary(BaseModel):
    alerts_total: int
    alerts_resolved: int
    alerts_unresolved: int
    actions_total: int
    census_total: int
    catch_total: int
    rain_total_mm: float | None


class ReportAlert(AlertSummary):
    follow_up: Literal["resolved", "unresolved"]
    resolution_note: str | None


class MonthlyReportData(BaseModel):
    period: str
    cooperative: Cooperative
    generated_at: UtcDateTime
    summary: ReportSummary
    alerts: list[ReportAlert]
    actions: list[Action]
    census_surveys: list[CensusSurvey]
    catch_weekly: CatchWeeklySeries


class MonthlyReportFile(BaseModel):
    id: uuid.UUID
    period: str
    generated_at: UtcDateTime
    generated_by: PersonRef | None
    download_url: str


class MonthlyReportFileList(BaseModel):
    items: list[MonthlyReportFile]
