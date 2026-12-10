from pydantic import BaseModel

from app.schemas.common import UtcDateTime


class IngestResponse(BaseModel):
    accepted: bool
    duplicate: bool
    next_interval_s: int
    server_time: UtcDateTime
