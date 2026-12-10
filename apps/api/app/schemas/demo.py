from pydantic import BaseModel

from app.schemas.common import UtcDateTime


class DemoResetResult(BaseModel):
    reset_at: UtcDateTime
    fixtures_loaded: bool
