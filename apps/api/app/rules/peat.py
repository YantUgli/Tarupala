"""4.4 `peat_water_low` (P0), including escalation and re-arming. Pure."""

import uuid
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal

from app.rules.intents import AlertIntent, Level, RuleSettings, as_float, fmt_num, json_number, utc_z

Zone = Literal["safe", "near_limit", "over_limit"]
ZONE_TEXT = {"near_limit": "mendekati batas", "over_limit": "melewati batas"}


@dataclass(frozen=True)
class PeatReading:
    measured_at: datetime
    depth_cm: Decimal  # below the peat surface; negative = flooded


@dataclass(frozen=True)
class PeatSnapshot:
    cooperative_id: uuid.UUID
    block_id: uuid.UUID
    monitoring_point_id: uuid.UUID
    point_code: str
    readings: tuple[PeatReading, ...]  # the last `peat_confirm_readings` readings, oldest first
    has_open_alert: bool
    # Re-arming (04 §4.4), only read when nothing is open: did this point ever have an alert, and the
    # smallest depth measured after the last trigger of the latest alert (None = no reading since).
    had_alert: bool = False
    min_depth_since_last_alert: Decimal | None = None
    simulated: bool = False  # some of the readings came from a simulated device (K9)


def zone(depth: Decimal, settings: RuleSettings) -> Zone:
    if depth > settings.peat_max_depth_cm:
        return "over_limit"
    if depth >= settings.peat_warning_line_cm:
        return "near_limit"
    return "safe"


def is_armed(snap: PeatSnapshot, settings: RuleSettings) -> bool:
    """A new alert needs (a) no alert ever for this point or (b) a safe reading after the last trigger."""
    if not snap.had_alert:
        return True
    low = snap.min_depth_since_last_alert
    return low is not None and low < settings.peat_warning_line_cm


def peat_level(depths: list[Decimal], settings: RuleSettings) -> Level | None:
    n = settings.peat_confirm_readings
    if len(depths) < n:
        return None
    zones = [zone(d, settings) for d in depths[-n:]]
    if "safe" in zones:
        return None
    return "red" if all(z == "over_limit" for z in zones) else "yellow"


def evaluate_peat(snap: PeatSnapshot, settings: RuleSettings, now: datetime) -> list[AlertIntent]:
    readings = list(snap.readings)[-settings.peat_confirm_readings :]
    level = peat_level([r.depth_cm for r in readings], settings)
    if level is None:
        return []
    if not snap.has_open_alert and not is_armed(snap, settings):
        return []
    last = readings[-1]
    last_zone = zone(last.depth_cm, settings)
    evidence: dict = {
        "readings": [{"measured_at": utc_z(r.measured_at), "depth_cm": as_float(r.depth_cm)} for r in readings],
        "zone": last_zone,
        "thresholds": {
            "peat_max_depth_cm": json_number(settings.peat_max_depth_cm),
            "peat_warning_margin_cm": json_number(settings.peat_warning_margin_cm),
            "peat_confirm_readings": settings.peat_confirm_readings,
        },
    }
    if snap.simulated:
        evidence["simulated_points"] = [snap.point_code]
    title = (
        f"Muka air {snap.point_code} {fmt_num(last.depth_cm)} cm di bawah permukaan, "
        f"{ZONE_TEXT[last_zone]} {fmt_num(settings.peat_max_depth_cm)} cm"
    )
    return [
        AlertIntent(
            action="raise",
            type="peat_water_low",
            level=level,
            dedupe_key=f"peat_water_low:{snap.monitoring_point_id}",
            period_key=None,
            cooperative_id=snap.cooperative_id,
            block_id=snap.block_id,
            monitoring_point_id=snap.monitoring_point_id,
            device_id=None,
            title=title,
            evidence=evidence,
        )
    ]
