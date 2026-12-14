"""4.1 `catch_yellow` from the weekly level (P0) and 4.2 from the trend (P1). Pure: snapshot and `now` are passed in."""

import uuid
from dataclasses import dataclass
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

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


# ---------- 4.2 `catch_yellow` from the trend (P1, Monday 00:05) ----------


@dataclass(frozen=True)
class WeekAverage:
    """Average catch per trap of a finished week (04 §3c); None when no sentinel had a catch reading that week."""

    week: str
    avg: Decimal | None


@dataclass(frozen=True)
class CatchHistory:
    """Finished weeks W-n..W (oldest first) and the sentinels of week W: `online` = had a catch reading in W
    (offline_points are the others), `catch` = their total in W."""

    cooperative_id: uuid.UUID
    weeks: tuple[WeekAverage, ...]
    sentinels: tuple[SentinelWeek, ...]


def _growth_pct(first: Decimal, last: Decimal) -> float | None:
    if first == 0:
        return None
    return float(((last - first) / first * 100).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def evaluate_catch_rising(history: CatchHistory, settings: RuleSettings, now: datetime) -> list[AlertIntent]:
    """Yellow when the weekly average rose n times in a row (equal is not rising), by at least the minimum growth
    and to at least the minimum average. A week without sentinel data stops the rule. `now` is unused: the weeks
    are in the snapshot, which the caller built for the week that just ended."""
    n = settings.catch_rising_weeks
    if len(history.weeks) != n + 1 or any(w.avg is None for w in history.weeks):
        return []
    avgs = [w.avg for w in history.weeks if w.avg is not None]
    if not all(a < b for a, b in zip(avgs, avgs[1:], strict=False)):
        return []
    if avgs[-1] < avgs[0] * (1 + settings.catch_rising_min_growth_pct / 100):
        return []
    if avgs[-1] < settings.catch_rising_min_avg:
        return []
    counted = [s for s in history.sentinels if s.online]
    if not counted:
        return []
    week = history.weeks[-1].week
    top = max(counted, key=lambda s: s.catch)
    evidence = {
        "trigger": ["rising"],
        "week": week,
        "weeks": [w.week for w in history.weeks],
        "avgs": [round(float(a), 2) for a in avgs],
        "growth_pct": _growth_pct(avgs[0], avgs[-1]),
        "avg_per_trap": round(float(avgs[-1]), 2),
        "thresholds": {
            "catch_rising_weeks": n,
            "catch_rising_min_growth_pct": json_number(settings.catch_rising_min_growth_pct),
            "catch_rising_min_avg": json_number(settings.catch_rising_min_avg),
        },
        "points": [
            {"code": s.code, "block": s.block_code, "catch": json_number(s.catch), "simulated": s.simulated}
            for s in history.sentinels
        ],
        "top_point": top.code,
        "simulated_points": [s.code for s in counted if s.simulated],
        "offline_points": [s.code for s in history.sentinels if not s.online],
        "low_coverage": len(counted) < 2,
    }
    title = (
        f"Rata-rata tangkapan naik {n} minggu berturut-turut, dari {fmt_dec(avgs[0])} menjadi "
        f"{fmt_dec(avgs[-1])} ekor/perangkap; tertinggi {top.code} blok {top.block_code} ({fmt_num(top.catch)})"
    )
    return [
        AlertIntent(
            action="raise",
            type="catch_yellow",
            level="yellow",
            dedupe_key=f"catch_yellow:{history.cooperative_id}",
            period_key=week,
            cooperative_id=history.cooperative_id,
            block_id=None,
            monitoring_point_id=None,
            device_id=None,
            title=title,
            evidence=evidence,
        )
    ]
