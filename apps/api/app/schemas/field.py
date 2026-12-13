"""Census survey shapes (submitCensusSurvey), field for field from contracts/openapi.yaml."""

import uuid
from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import AwareDatetime, BaseModel, Field

from app.schemas.common import Number, UtcDateTime
from app.schemas.dashboard import PersonRef

Count = Annotated[int, Field(ge=0)]


class CensusSurveyCreate(BaseModel):
    """Raw numbers (K24). Cross-field rules (attacked ≤ observed) are checked by the service."""

    id: uuid.UUID
    block_id: uuid.UUID
    surveyed_at: date
    palms_observed: Count
    palms_attacked: Count
    area_observed_ha: Annotated[Decimal, Field(gt=0)]
    fronds_observed: Count
    fronds_damaged: Count
    notes: Annotated[str | None, Field(max_length=2000)] = None
    client_created_at: AwareDatetime


class CensusSurvey(BaseModel):
    id: uuid.UUID
    block_id: uuid.UUID
    block_code: str
    surveyed_at: date
    palms_observed: int
    palms_attacked: int
    area_observed_ha: Number
    fronds_observed: int
    fronds_damaged: int
    damaged_frond_pct: float | None
    attacked_palms_per_ha: float
    notes: str | None
    client_created_at: UtcDateTime
    surveyor: PersonRef
    received_at: UtcDateTime


class CensusSurveyList(BaseModel):
    items: list[CensusSurvey]
    next_before: UtcDateTime | None
