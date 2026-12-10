import uuid
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import UserRole


class LoginRequest(BaseModel):
    phone_e164: Annotated[str, Field(pattern=r"^\+[1-9][0-9]{7,14}$")]
    password: Annotated[str, Field(min_length=1)]


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    phone_e164: str
    role: UserRole
    cooperative_id: uuid.UUID | None
    is_active: bool


class CooperativeRef(BaseModel):
    id: uuid.UUID
    name: str
    timezone: str
    demo_mode: bool


class Me(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user: UserOut
    cooperatives: list[CooperativeRef]
