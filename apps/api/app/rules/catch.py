"""4.1 `catch_yellow` from the weekly level (P0). Pure: the snapshot and `now` come from the caller."""

import uuid
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.rules.intents import AlertIntent, RuleSettings, fmt_dec, fmt_num, iso_week, json_number


@dataclass(frozen=True)
class SentinelWeek:
    """One active sentinel: catch of the running week (04 §3c) and the state of its current device."""

    code: str
    block_code: str
    catch: Decimal
    online: bool
    simulated: bool


@dataclass(frozen=True)
class CatchSnapshot:
    cooperative_id: uuid.UUID
    timezone: str
    sentinels: tuple[SentinelWeek, ...]  # active sentinels, ordered by code


def running_week_average(sentinels: tuple[SentinelWeek, ...]) -> Decimal | None:
    """04 §3c running week: total catch of the online sentinels divided by their number; None when there are none.

    The one definition used by the rule (4.1), the dashboard summary and the weekly chart (A05)."""
    counted = [s for s in sentinels if s.online]
    if not counted:
        return None
    return sum((s.catch for s in counted), Decimal(0)) / len(counted)


def evaluate_catch_level(snap: CatchSnapshot, settings: RuleSettings, now: datetime) -> list[AlertIntent]:
    """Yellow when the running-week average over online sentinels is MORE than the threshold (10.0 is not)."""
    counted = [s for s in snap.sentinels if s.online]
    avg = running_week_average(snap.sentinels)
    if avg is None:  # denominator 0: the rule does not run
        return []
    if avg <= settings.catch_yellow_per_trap_week:
        return []
    top = max(counted, key=lambda s: s.catch)  # first by code on a tie
    week = iso_week(now, snap.timezone)
    evidence = {
        "trigger": ["level"],
        "week": week,
        "avg_per_trap": round(float(avg), 2),
        "thresholds": {"catch_yellow_per_trap_week": json_number(settings.catch_yellow_per_trap_week)},
        "points": [
            {"code": s.code, "block": s.block_code, "catch": json_number(s.catch), "simulated": s.simulated}
            for s in snap.sentinels
        ],
        "top_point": top.code,
        "simulated_points": [s.code for s in counted if s.simulated],
        "offline_points": [s.code for s in snap.sentinels if not s.online],
        "low_coverage": len(counted) < 2,
    }
    title = (
        f"Rata-rata tangkapan {fmt_dec(avg)} ekor/perangkap; "
        f"tertinggi {top.code} blok {top.block_code} ({fmt_num(top.catch)})"
    )
    return [
        AlertIntent(
            action="raise",
            type="catch_yellow",
            level="yellow",
            dedupe_key=f"catch_yellow:{snap.cooperative_id}",
            period_key=week,
            cooperative_id=snap.cooperative_id,
            block_id=None,
            monitoring_point_id=None,
            device_id=None,
            title=title,
            evidence=evidence,
        )
    ]
