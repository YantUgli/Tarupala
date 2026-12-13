"""Request shapes of the alert follow-up (A10): ActionCreate and ResolveAlertRequest, from contracts/openapi.yaml."""

import uuid
from decimal import Decimal
from typing import Annotated

from pydantic import AwareDatetime, BaseModel, Field, StringConstraints

from app.models.enums import ActionType

Description = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
ResolutionNote = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class ActionCreate(BaseModel):
    action_type: ActionType
    performed_at: AwareDatetime
    block_id: uuid.UUID | None = None
    monitoring_point_id: uuid.UUID | None = None
    alert_id: uuid.UUID | None = None
    quantity: Annotated[Decimal | None, Field(ge=0)] = None
    unit: str | None = None
    description: Description


class ResolveAlertRequest(BaseModel):
    resolution_note: ResolutionNote
    action: ActionCreate | None = None
