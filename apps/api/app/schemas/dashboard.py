"""Response shapes of the dashboard reads (A05), field for field from contracts/openapi.yaml. No extra fields."""

import uuid
from datetime import date
from typing import Any

from pydantic import BaseModel

from app.models.enums import (
    ActionType,
    AlertLevel,
    AlertStatus,
    AlertType,
    MonitoringPointKind,
    NotificationChannel,
    NotificationStatus,
)
from app.schemas.common import Number, UtcDateTime


class PersonRef(BaseModel):
    id: uuid.UUID
    name: str


class CooperativeRef(BaseModel):
    id: uuid.UUID
    name: str
    timezone: str
    demo_mode: bool


class PointCatch(BaseModel):
    week_to_date: int
    above_threshold: bool


class PointRain(BaseModel):
    today_mm: float
    week_to_date_mm: float


class PointPeat(BaseModel):
    depth_cm: float
    zone: str
    measured_at: UtcDateTime


class PointStatus(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    kind: MonitoringPointKind
    block_code: str
    is_simulated: bool
    is_offline: bool
    last_reading_at: UtcDateTime | None
    catch: PointCatch | None
    rain: PointRain | None
    peat: PointPeat | None


class CatchSummary(BaseModel):
    week: str
    avg_per_trap: float | None
    threshold: int
    above_threshold: bool
    sentinels_counted: int
    offline_points: list[str]


class RecipientRef(BaseModel):
    """Never the phone number (A05 step 5)."""

    id: uuid.UUID
    name: str
    role_label: str


class Notification(BaseModel):
    id: uuid.UUID
    recipient: RecipientRef
    alert_id: uuid.UUID | None
    message_type: str
    template_name: str
    channel: NotificationChannel
    status: NotificationStatus
    rendered_text: str
    attempt_count: int
    error: str | None
    sent_at: UtcDateTime | None
    status_updated_at: UtcDateTime | None
    created_at: UtcDateTime


class AlertSummary(BaseModel):
    id: uuid.UUID
    type: AlertType
    level: AlertLevel
    status: AlertStatus
    title: str
    block_code: str | None
    monitoring_point_code: str | None
    opened_at: UtcDateTime
    last_triggered_at: UtcDateTime
    trigger_count: int
    involves_simulated: bool


class Action(BaseModel):
    id: uuid.UUID
    alert_id: uuid.UUID | None
    block_id: uuid.UUID | None
    block_code: str | None
    monitoring_point_id: uuid.UUID | None
    action_type: ActionType
    performed_at: UtcDateTime
    performed_by: PersonRef
    quantity: Number | None
    unit: str | None
    description: str
    created_at: UtcDateTime


class AlertDetail(AlertSummary):
    block_id: uuid.UUID | None
    monitoring_point_id: uuid.UUID | None
    device_id: uuid.UUID | None
    dedupe_key: str
    period_key: str | None
    evidence: dict[str, Any]
    latest_evidence: dict[str, Any]
    escalated_at: UtcDateTime | None
    acknowledged_at: UtcDateTime | None
    acknowledged_by: PersonRef | None
    resolved_at: UtcDateTime | None
    resolved_by: PersonRef | None
    resolution_note: str | None
    actions: list[Action]
    notifications: list[Notification]


class CountByLevel(BaseModel):
    red: int
    yellow: int
    info: int


class OpenAlerts(BaseModel):
    count_by_level: CountByLevel
    items: list[AlertSummary]


class Overview(BaseModel):
    cooperative: CooperativeRef
    server_time: UtcDateTime
    demo_mode: bool
    catch: CatchSummary
    points: list[PointStatus]
    open_alerts: OpenAlerts
    latest_notifications: list[Notification]


class SeriesSentinel(BaseModel):
    monitoring_point_id: uuid.UUID
    code: str
    is_simulated: bool
    values: list[int | None]


class CatchWeeklySeries(BaseModel):
    threshold: int
    weeks: list[str]
    average: list[float | None]
    sentinels: list[SeriesSentinel]


class AlertList(BaseModel):
    items: list[AlertSummary]
    next_before: UtcDateTime | None


class NotificationList(BaseModel):
    items: list[Notification]
    next_before: UtcDateTime | None


class ActionList(BaseModel):
    items: list[Action]
    next_before: UtcDateTime | None


class RainGauge(BaseModel):
    monitoring_point_id: uuid.UUID
    code: str
    is_simulated: bool
    values_mm: list[float | None]


class RainDailySeries(BaseModel):
    days: list[date]
    gauges: list[RainGauge]


class PeatDepthReading(BaseModel):
    measured_at: UtcDateTime
    depth_cm: float


class PeatDepthSeries(BaseModel):
    monitoring_point_id: uuid.UUID
    code: str
    is_simulated: bool
    warning_line_cm: Number
    max_depth_cm: Number
    readings: list[PeatDepthReading]
