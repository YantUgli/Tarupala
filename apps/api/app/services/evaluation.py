"""Rule evaluation entry points (04 §6): snapshot (repositories) -> pure rule (rules) -> applier -> messages.

Both hooks run in the caller's transaction and never commit, so an alert and its queued messages are stored
together with the readings or the census survey that caused them (01 §3a step 3).
"""

import logging
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.models import Reading
from app.models.enums import AlertType, ReadingKind
from app.repositories import alerts as alert_repo
from app.repositories import rule_snapshots as snapshots
from app.rules.catch import evaluate_catch_level, evaluate_catch_rising
from app.rules.census_red import evaluate_census_red
from app.rules.device_offline import evaluate_device_offline
from app.rules.high_risk import evaluate_high_risk
from app.rules.intents import AlertIntent
from app.rules.peat import evaluate_peat
from app.rules.reminders import evaluate_census_due, evaluate_pheromone_due
from app.services import alert_applier, messages

logger = logging.getLogger(__name__)


def _apply_all(
    session: Session,
    intents: list[AlertIntent],
    *,
    now: datetime,
    timezone: str,
    demo_mode: bool,
    settings: Settings,
) -> list[alert_applier.Applied]:
    results = []
    for intent in intents:
        applied = alert_applier.apply_intent(session, intent, now)
        if applied.needs_message and applied.alert is not None:
            messages.queue_alert_messages(
                session,
                applied.alert,
                intent.evidence,
                now=now,
                timezone=timezone,
                demo_mode=demo_mode,
                settings=settings,
            )
        logger.info(
            "aturan diterapkan",
            extra={"type": intent.type, "outcome": applied.outcome, "level": intent.level},
        )
        results.append(applied)
    return results


def on_readings_stored(
    session: Session,
    *,
    cooperative_id: uuid.UUID,
    monitoring_point_ids: Sequence[uuid.UUID],
    readings: Sequence[Reading],
    now: datetime,
    settings: Settings | None = None,
) -> list[alert_applier.Applied]:
    """Called by the ingest service after `readings` are flushed, inside the same transaction (02 §6 step 8).

    P0: 4.1 when catch arrived, 4.4 for every affected peat well. P1 rules (4.6 rain, 4.9 resolve) come later.
    """
    settings = settings or get_settings()
    coop = snapshots.cooperative_settings(session, cooperative_id)
    rule_settings = snapshots.rule_settings(coop)
    timezone = snapshots.cooperative_timezone(session, cooperative_id)
    kinds_by_point: dict[uuid.UUID, set[ReadingKind]] = {}
    for r in readings:
        kinds_by_point.setdefault(r.monitoring_point_id, set()).add(ReadingKind(r.kind))

    intents: list[AlertIntent] = []
    if any(ReadingKind.CATCH in kinds for kinds in kinds_by_point.values()):
        intents += evaluate_catch_level(snapshots.catch_snapshot(session, cooperative_id, now), rule_settings, now)
    for point_id in monitoring_point_ids:
        if ReadingKind.WATER_DEPTH_CM not in kinds_by_point.get(point_id, set()):
            continue
        point = snapshots.peat_point(session, point_id)
        if point is not None:
            intents += evaluate_peat(snapshots.peat_snapshot(session, point, rule_settings), rule_settings, now)
    return _apply_all(session, intents, now=now, timezone=timezone, demo_mode=coop.demo_mode, settings=settings)


def on_census_stored(
    session: Session, *, survey_id: uuid.UUID, now: datetime, settings: Settings | None = None
) -> list[alert_applier.Applied]:
    """4.3 for a stored census survey (derived values already computed). For submitCensusSurvey (A06), which
    must call it only for a newly stored survey, not for a resent one (CR-07). The 4.7 resolve is P1."""
    settings = settings or get_settings()
    snap = snapshots.census_snapshot(session, survey_id)
    coop = snapshots.cooperative_settings(session, snap.cooperative_id)
    intents = evaluate_census_red(snap, snapshots.rule_settings(coop), now)
    return _apply_all(
        session,
        intents,
        now=now,
        timezone=snapshots.cooperative_timezone(session, snap.cooperative_id),
        demo_mode=coop.demo_mode,
        settings=settings,
    )


def check_devices_offline(
    session: Session, cooperative_id: uuid.UUID, now: datetime, *, only_device: uuid.UUID | None = None
) -> list[alert_applier.Applied]:
    """4.9 for the devices of a cooperative (or one device): raise, or resolve what is open. Never queues a
    message (04 §5c, 05: `device_offline` has no template). Called by the worker every 10 s and, for one device,
    by ingest right after data arrived. Does not commit."""
    results = []
    for snap in snapshots.device_snapshots(session, cooperative_id, now, only_device):
        intent = evaluate_device_offline(snap, now)
        applied = alert_applier.apply_intent(session, intent, now)
        if applied.outcome in ("create", "resolve"):
            logger.info(
                "aturan diterapkan",
                extra={"type": intent.type, "outcome": applied.outcome, "device": snap.device_uid},
            )
        results.append(applied)
    return results


# ---------- scheduled evaluations (04 §6): daily 06:00, weekly Monday 00:05, "Jalankan evaluasi sekarang" ----------

Scope = Literal["daily", "weekly", "all"]


@dataclass
class Counts:
    """What the applier did: new alerts, alerts refreshed or escalated, alerts closed."""

    created: int = 0
    updated: int = 0
    resolved: int = 0

    def add(self, results: Sequence[alert_applier.Applied]) -> None:
        for applied in results:
            if applied.outcome == "create":
                self.created += 1
            elif applied.outcome in ("update", "escalate"):
                self.updated += 1
            elif applied.outcome == "resolve":
                self.resolved += 1

    def __iadd__(self, other: "Counts") -> "Counts":
        self.created += other.created
        self.updated += other.updated
        self.resolved += other.resolved
        return self


def run_daily(session: Session, cooperative_id: uuid.UUID, now: datetime, settings: Settings | None = None) -> Counts:
    """The daily evaluation of one cooperative: 4.5, 4.7 and 4.8 over every block, then merged messages per
    recipient for the notices opened in this run. Does not commit."""
    settings = settings or get_settings()
    coop = snapshots.cooperative_settings(session, cooperative_id)
    rule_settings = snapshots.rule_settings(coop)
    timezone = snapshots.cooperative_timezone(session, cooperative_id)
    counts = Counts()

    # 4.5 high_risk_period
    intents = evaluate_high_risk(snapshots.high_risk_blocks(session, cooperative_id), timezone, now)
    results = _apply_all(session, intents, now=now, timezone=timezone, demo_mode=coop.demo_mode, settings=settings)
    counts.add(results)
    opened = [r.alert for r in results if r.outcome == "create" and r.alert is not None]
    messages.queue_risk_period_messages(
        session,
        [a for a in opened if a.type == AlertType.HIGH_RISK_PERIOD],
        now=now,
        timezone=timezone,
        demo_mode=coop.demo_mode,
        settings=settings,
    )

    # 4.7 census_due
    census_intents = evaluate_census_due(
        snapshots.census_due_blocks(session, cooperative_id), rule_settings, timezone, now
    )
    census_results = _apply_all(
        session, census_intents, now=now, timezone=timezone, demo_mode=coop.demo_mode, settings=settings
    )
    counts.add(census_results)
    new_census_alerts = [r.alert for r in census_results if r.outcome == "create" and r.alert is not None]
    if new_census_alerts:
        messages.queue_census_reminder_messages(
            session,
            new_census_alerts,
            now=now,
            timezone=timezone,
            demo_mode=coop.demo_mode,
            settings=settings,
        )

    # 4.8 pheromone_due
    pheromone_intents = evaluate_pheromone_due(
        snapshots.pheromone_due_blocks(session, cooperative_id), rule_settings, timezone, now
    )
    pheromone_results = _apply_all(
        session, pheromone_intents, now=now, timezone=timezone, demo_mode=coop.demo_mode, settings=settings
    )
    counts.add(pheromone_results)
    new_pheromone_alerts = [r.alert for r in pheromone_results if r.outcome == "create" and r.alert is not None]
    if new_pheromone_alerts:
        messages.queue_pheromone_reminder_messages(
            session,
            new_pheromone_alerts,
            now=now,
            timezone=timezone,
            demo_mode=coop.demo_mode,
            settings=settings,
        )

    return counts


def _add_rising_to_open_level_alert(session: Session, intent: AlertIntent, now: datetime) -> bool | None:
    """04 §4.2: when the threshold yellow of the same week is still open, the trend only adds "rising" to the
    `trigger` of its `latest_evidence` (no new message, no count change). Returns True when it changed the alert,
    False when "rising" was there already, None when there is no open alert of that week (apply normally)."""
    current = alert_repo.open_alert(session, intent.cooperative_id, intent.dedupe_key)
    if current is None or current.period_key != intent.period_key:
        return None
    trigger = list(current.latest_evidence.get("trigger", []))
    if "rising" in trigger:
        return False
    current.latest_evidence = {**current.latest_evidence, "trigger": [*trigger, "rising"]}
    session.flush()
    return True


def run_weekly(session: Session, cooperative_id: uuid.UUID, now: datetime, settings: Settings | None = None) -> Counts:
    """The weekly evaluation: 4.2 over the week that just finished. Does not commit."""
    settings = settings or get_settings()
    coop = snapshots.cooperative_settings(session, cooperative_id)
    rule_settings = snapshots.rule_settings(coop)
    timezone = snapshots.cooperative_timezone(session, cooperative_id)
    counts = Counts()
    history = snapshots.catch_history(session, cooperative_id, now, rule_settings.catch_rising_weeks)
    for intent in evaluate_catch_rising(history, rule_settings, now):
        merged = _add_rising_to_open_level_alert(session, intent, now)
        if merged is not None:
            counts.updated += int(merged)
            continue
        results = _apply_all(session, [intent], now=now, timezone=timezone, demo_mode=coop.demo_mode, settings=settings)
        counts.add(results)
    return counts


def run_scope(
    session: Session, cooperative_id: uuid.UUID, scope: Scope, now: datetime, settings: Settings | None = None
) -> Counts:
    """Daily and/or weekly, the same code the worker schedule runs. Does not commit."""
    counts = Counts()
    if scope in ("daily", "all"):
        counts += run_daily(session, cooperative_id, now, settings)
    if scope in ("weekly", "all"):
        counts += run_weekly(session, cooperative_id, now, settings)
    return counts
