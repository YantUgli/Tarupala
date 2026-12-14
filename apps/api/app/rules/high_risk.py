"""High-risk window after felling (04 §4.5). Pure: `today` comes from the caller (cooperative timezone)."""

import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from dateutil.relativedelta import relativedelta

from app.rules.intents import AlertIntent

# (months after felling when the window starts, months when it ends (exclusive), label) — K23 reading.
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")
WINDOWS = ((13, 18, "14-18"), (23, 28, "24-28"))


@dataclass(frozen=True)
class HighRiskWindow:
    window: str
    month_no: int
    starts_on: date
    ends_on: date  # last day inside the window


def full_months_between(start: date, end: date) -> int:
    delta = relativedelta(end, start)
    return delta.years * 12 + delta.months


def current_window(felling_date: date, today: date) -> HighRiskWindow | None:
    """Window running on `today`, or None. Calendar month addition clamps to month end (31 Jan + 13 = 28 Feb)."""
    for start_months, end_months, label in WINDOWS:
        starts_on = felling_date + relativedelta(months=start_months)
        end_exclusive = felling_date + relativedelta(months=end_months)
        if starts_on <= today < end_exclusive:
            return HighRiskWindow(
                window=label,
                month_no=full_months_between(felling_date, today) + 1,
                starts_on=starts_on,
                ends_on=end_exclusive - timedelta(days=1),
            )
    return None


# ---------- 4.5 as a rule (daily 06:00 evaluation) ----------


@dataclass(frozen=True)
class HighRiskBlock:
    """One block for the daily evaluation: `open_period_key` is the window of its open notice, if any."""

    cooperative_id: uuid.UUID
    block_id: uuid.UUID
    code: str
    felling_date: date
    open_period_key: str | None


def _ends_on_of(felling_date: date, label: str) -> date:
    for _start, end_months, name in WINDOWS:
        if name == label:
            return felling_date + relativedelta(months=end_months) - timedelta(days=1)
    raise ValueError(f"unknown window {label}")


def evaluate_high_risk(blocks: tuple[HighRiskBlock, ...], timezone: str, now: datetime) -> list[AlertIntent]:
    """Daily 06:00 over every block: a notice for the running window, and the close (no message) of a notice whose
    window is over. Resolve comes before raise so a block never holds two open notices. Pure: `now` from the caller."""
    today = now.astimezone(ZoneInfo(timezone)).date()
    intents: list[AlertIntent] = []
    for block in blocks:
        window = current_window(block.felling_date, today)
        dedupe_key = f"high_risk_period:{block.block_id}"
        if block.open_period_key is not None and (window is None or window.window != block.open_period_key):
            ended = _ends_on_of(block.felling_date, block.open_period_key)
            intents.append(
                AlertIntent(
                    action="resolve",
                    type="high_risk_period",
                    level=None,
                    dedupe_key=dedupe_key,
                    period_key=block.open_period_key,
                    cooperative_id=block.cooperative_id,
                    block_id=block.block_id,
                    monitoring_point_id=None,
                    device_id=None,
                    title="",
                    evidence={},
                    resolution_note=f"Masa rawan {block.open_period_key} blok {block.code} berakhir "
                    f"{ended.day} {_MONTHS[ended.month - 1]} {ended.year}",
                )
            )
        if window is None:
            continue
        intents.append(
            AlertIntent(
                action="raise",
                type="high_risk_period",
                level="info",
                dedupe_key=dedupe_key,
                period_key=window.window,
                cooperative_id=block.cooperative_id,
                block_id=block.block_id,
                monitoring_point_id=None,
                device_id=None,
                title=f"Blok {block.code} masuk masa rawan kumbang (bulan ke-{window.month_no} setelah tumbang)",
                evidence={
                    "window": window.window,
                    "month_no": window.month_no,
                    "felling_date": block.felling_date.isoformat(),
                    "starts_on": window.starts_on.isoformat(),
                    "ends_on": window.ends_on.isoformat(),
                },
            )
        )
    return intents
