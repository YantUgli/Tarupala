"""Shared shapes of the rule engine (04 §7): rule settings, alert intents, level order, Indonesian numbers.

Pure: no database, no system clock.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Literal
from zoneinfo import ZoneInfo

Level = Literal["info", "yellow", "red"]
LEVEL_RANK: dict[str, int] = {"info": 0, "yellow": 1, "red": 2}


@dataclass(frozen=True)
class RuleSettings:
    """The `cooperative_settings` values the rules read (04 §3d)."""

    catch_yellow_per_trap_week: Decimal = Decimal(10)
    census_red_frond_pct: Decimal = Decimal(5)
    census_red_palms_per_ha: Decimal = Decimal(5)
    peat_max_depth_cm: Decimal = Decimal(40)
    peat_warning_margin_cm: Decimal = Decimal(5)
    peat_confirm_readings: int = 2
    catch_rising_weeks: int = 2
    catch_rising_min_growth_pct: Decimal = Decimal(50)
    catch_rising_min_avg: Decimal = Decimal(5)
    census_interval_days: int = 30
    pheromone_interval_weeks: int = 8
    pheromone_lead_days: int = 7

    @property
    def peat_warning_line_cm(self) -> Decimal:
        return self.peat_max_depth_cm - self.peat_warning_margin_cm


@dataclass(frozen=True)
class AlertIntent:
    action: Literal["raise", "resolve"]
    type: str
    level: Level | None  # None for resolve
    dedupe_key: str
    period_key: str | None
    cooperative_id: uuid.UUID
    block_id: uuid.UUID | None
    monitoring_point_id: uuid.UUID | None
    device_id: uuid.UUID | None
    title: str  # Indonesian, for the dashboard
    evidence: dict[str, Any]
    resolution_note: str | None = None


# ---------- JSON numbers and Indonesian display numbers ----------


def json_number(value: Decimal | int | float) -> int | float:
    """Evidence numbers: whole thresholds and counts stay integers (10), measurements are floats (6.0)."""
    d = Decimal(str(value))
    return int(d) if d == d.to_integral_value() else float(d)


def as_float(value: Decimal | int | float) -> float:
    return float(Decimal(str(value)))


def fmt_dec(value: Decimal | int | float, places: int = 1) -> str:
    """Dashboard titles: 10.25 -> '10,3' (half up, decimal comma), same as `fmt_dec` in whatsapp/templates.py."""
    q = Decimal(str(value)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    return str(q).replace(".", ",")


def fmt_num(value: Decimal | int | float) -> str:
    """Whole number without decimals, otherwise one decimal: 37.0 -> '37', 37.5 -> '37,5'."""
    d = Decimal(str(value))
    return str(int(d)) if d == d.to_integral_value() else fmt_dec(d, 1)


# ---------- ISO weeks in the cooperative timezone (04 §3a) ----------


def iso_week(now: datetime, timezone: str) -> str:
    year, week, _ = now.astimezone(ZoneInfo(timezone)).isocalendar()
    return f"{year}-W{week:02d}"


def week_bounds(now: datetime, timezone: str) -> tuple[datetime, datetime]:
    """[Monday 00:00, next Monday 00:00) of the week of `now`, local time, returned in UTC."""
    tz = ZoneInfo(timezone)
    local: date = now.astimezone(tz).date()
    monday = local - timedelta(days=local.weekday())
    start = datetime(monday.year, monday.month, monday.day, tzinfo=tz)
    end_day = monday + timedelta(days=7)
    end = datetime(end_day.year, end_day.month, end_day.day, tzinfo=tz)
    return start.astimezone(UTC), end.astimezone(UTC)


def utc_z(value: datetime) -> str:
    """Date-times inside evidence: UTC, second precision, `Z` (same as the API format)."""
    if value.tzinfo is None:
        raise ValueError("naive datetime")
    return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
