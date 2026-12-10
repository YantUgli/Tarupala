from datetime import datetime
from typing import Literal

from pydantic import BaseModel, field_serializer

from app.timeutil import to_api_datetime


class Health(BaseModel):
    status: Literal["ok"]
    db: Literal["ok"]
    server_time: datetime

    @field_serializer("server_time")
    def _utc_z(self, value: datetime) -> str:
        return to_api_datetime(value)
