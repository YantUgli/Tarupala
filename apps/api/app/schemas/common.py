"""Shared field types matching the contract conventions (info.description)."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import PlainSerializer

from app.timeutil import to_api_datetime


def _number(value: Decimal | float | int) -> int | float:
    """NUMERIC columns come back as Decimal; send 25 as 25 and 0.2 as 0.2 (JSON number)."""
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    return value


Number = Annotated[Decimal | float | int, PlainSerializer(_number, return_type=int | float)]
UtcDateTime = Annotated[datetime, PlainSerializer(to_api_datetime, return_type=str)]
