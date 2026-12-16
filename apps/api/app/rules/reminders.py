"""Census and pheromone reminders (04 §4.7, §4.8). Pure: `today` comes from the caller."""

import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from app.rules.intents import AlertIntent, RuleSettings

_MONTHS = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")


def _fmt_date(d: date) -> str:
    return f"{d.day} {_MONTHS[d.month - 1]} {d.year}"


# ---------- 4.7 census_due ----------


@dataclass(frozen=True)
class CensusDueBlock:
    """One active block for the daily census reminder evaluation."""

    cooperative_id: uuid.UUID
    block_id: uuid.UUID
    code: str
    last_surveyed_at: date | None
    open_period_key: str | None  # period_key of the open census_due notice, if any


def evaluate_census_due(
    blocks: tuple["CensusDueBlock", ...], settings: RuleSettings, timezone: str, now: datetime
) -> list[AlertIntent]:
    """Daily 06:00: open census_due for blocks past due; K57: do not retrigger an open notice. Pure."""
    today = now.astimezone(ZoneInfo(timezone)).date()
    intents: list[AlertIntent] = []
    for block in blocks:
        if block.last_surveyed_at is not None:
            due = block.last_surveyed_at + timedelta(days=settings.census_interval_days)
        else:
            due = today
        if today < due:
            continue
        dedupe_key = f"census_due:{block.block_id}"
        # K57: never-surveyed blocks use "none" (same as pheromone_due without records) so the same
        # open notice is not retriggered each day.
        period_key = due.isoformat() if block.last_surveyed_at is not None else "none"
        # K57: open notice with the same period_key -> leave it alone (applier handles this)
        intents.append(
            AlertIntent(
                action="raise",
                type="census_due",
                level="info",
                dedupe_key=dedupe_key,
                period_key=period_key,
                cooperative_id=block.cooperative_id,
                block_id=block.block_id,
                monitoring_point_id=None,
                device_id=None,
                title=f"Sensus blok {block.code} jatuh tempo {_fmt_date(due)}",
                evidence={
                    "last_surveyed_at": block.last_surveyed_at.isoformat() if block.last_surveyed_at else None,
                    "due_date": due.isoformat(),
                },
            )
        )
    return intents


# ---------- 4.8 pheromone_due ----------


@dataclass(frozen=True)
class PheromoneDueBlock:
    """One active block for the daily pheromone reminder evaluation."""

    cooperative_id: uuid.UUID
    block_id: uuid.UUID
    code: str
    last_block_replaced: date | None  # most recent pheromone_replaced for this block
    last_coop_replaced: date | None  # most recent cooperative-level pheromone_replaced
    open_period_key: str | None  # period_key of the open pheromone_due notice, if any


def evaluate_pheromone_due(
    blocks: tuple["PheromoneDueBlock", ...], settings: RuleSettings, timezone: str, now: datetime
) -> list[AlertIntent]:
    """Daily 06:00: open pheromone_due for blocks whose ferotrap feromon is near or past due. Pure."""
    today = now.astimezone(ZoneInfo(timezone)).date()
    intents: list[AlertIntent] = []
    for block in blocks:
        candidates = [d for d in (block.last_block_replaced, block.last_coop_replaced) if d is not None]
        if not candidates:
            # 4.8: no replacement record -> remind immediately, period_key = "none"
            due = today
            remind_on = today
            basis = None
        else:
            basis = max(candidates)
            due = basis + timedelta(weeks=settings.pheromone_interval_weeks)
            remind_on = due - timedelta(days=settings.pheromone_lead_days)
            if today < remind_on:
                continue

        dedupe_key = f"pheromone_due:{block.block_id}"
        period_key = "none" if basis is None else due.isoformat()
        intents.append(
            AlertIntent(
                action="raise",
                type="pheromone_due",
                level="info",
                dedupe_key=dedupe_key,
                period_key=period_key,
                cooperative_id=block.cooperative_id,
                block_id=block.block_id,
                monitoring_point_id=None,
                device_id=None,
                title=(
                    f"Feromon blok {block.code} perlu diganti paling lambat {_fmt_date(due)}"
                    if basis is not None
                    else f"Blok {block.code} belum ada catatan penggantian feromon"
                ),
                evidence={
                    "basis": basis.isoformat() if basis is not None else None,
                    "due_date": due.isoformat(),
                },
            )
        )
    return intents
