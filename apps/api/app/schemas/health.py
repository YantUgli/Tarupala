from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, field_serializer

from app.schemas.common import UtcDateTime
from app.timeutil import to_api_datetime


class Health(BaseModel):
    status: Literal["ok"]
    db: Literal["ok"]
    server_time: datetime

    @field_serializer("server_time")
    def _utc_z(self, value: datetime) -> str:
        return to_api_datetime(value)


class SystemDevice(BaseModel):
    device_uid: str
    is_simulated: bool
    is_offline: bool
    last_seen_at: UtcDateTime | None


class SystemNotifications(BaseModel):
    queued: Annotated[int, Field(ge=0)]
    failed: Annotated[int, Field(ge=0)]


class SystemJob(BaseModel):
    name: str
    last_run_at: UtcDateTime | None
    last_status: Literal["ok", "error"] | None


class SystemHealth(BaseModel):
    server_time: UtcDateTime
    devices: list[SystemDevice]
    notifications: SystemNotifications
    jobs: list[SystemJob]
