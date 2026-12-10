"""Normalisation of one payload item (02 §4 kind table, §6 step 6). Pure: no DB, no clock.

Counters are compared with the previous raw value of the same mapping (K29):
- no previous value -> baseline, delta 0;
- total went down -> counter was reset, delta = value, `counter_reset` = True (never negative).
"""

from dataclasses import dataclass
from decimal import Decimal

DEFAULT_MM_PER_TIP = Decimal("0.2")  # 03 monitoring_points.mm_per_tip default
COUNTER_KINDS = frozenset({"catch_total", "rain_tips_total"})


@dataclass(frozen=True)
class Normalized:
    kind: str  # readings.kind: catch, rain_mm, water_depth_cm
    value: Decimal
    counter_reset: bool


def counter_delta(raw: Decimal, previous_raw: Decimal | None) -> tuple[Decimal, bool]:
    if previous_raw is None:
        return Decimal(0), False
    if raw < previous_raw:
        return raw, True
    return raw - previous_raw, False


def normalize(
    payload_kind: str,
    raw: Decimal,
    previous_raw: Decimal | None,
    *,
    mm_per_tip: Decimal | None,
    sensor_offset_cm: Decimal | None,
) -> Normalized | None:
    """None when the kind has no conversion yet (`water_column_cm`: calibration comes with the field device)."""
    if payload_kind == "catch_total":
        delta, reset = counter_delta(raw, previous_raw)
        return Normalized("catch", delta, reset)
    if payload_kind == "rain_tips_total":
        delta, reset = counter_delta(raw, previous_raw)
        return Normalized("rain_mm", delta * (mm_per_tip if mm_per_tip is not None else DEFAULT_MM_PER_TIP), reset)
    if payload_kind == "water_distance_cm":
        return Normalized("water_depth_cm", raw - (sensor_offset_cm or Decimal(0)), False)
    return None
