import uuid
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from app.schemas.common import Number, UtcDateTime


class DemoResetResult(BaseModel):
    reset_at: UtcDateTime
    fixtures_loaded: bool


class SourceUpdate(BaseModel):
    device_id: uuid.UUID
    sensor_key: Annotated[str, Field(pattern=r"^[a-z0-9_]{1,16}$")]


class DemoInjectRequest(BaseModel):
    """catch and rain_tip need `count` (1–50); water_depth needs `depth_cm` (contract if/then/else, checked by
    services/sources.inject so the error names the missing field)."""

    monitoring_point_id: uuid.UUID
    kind: Literal["catch", "rain_tip", "water_depth"]
    count: Annotated[int | None, Field(ge=1, le=50)] = None
    depth_cm: Annotated[float | None, Field(ge=-50, le=300)] = None


class InjectedReading(BaseModel):
    monitoring_point_code: str
    kind: Literal["catch", "rain_mm", "water_depth_cm"]
    value: Number


class DemoInjectResult(BaseModel):
    device_uid: str
    seq: int
    readings: list[InjectedReading]


class DemoEvaluateRequest(BaseModel):
    scope: Literal["daily", "weekly", "all"]


class DemoEvaluateResult(BaseModel):
    evaluated_at: UtcDateTime
    scope: Literal["daily", "weekly", "all"]
    alerts_created: Annotated[int, Field(ge=0)]
    alerts_updated: Annotated[int, Field(ge=0)]
    alerts_resolved: Annotated[int, Field(ge=0)]
