"""Rule evaluation entry points (04 §6): snapshot (repositories) -> pure rule (rules) -> applier -> messages.

Both hooks run in the caller's transaction and never commit, so an alert and its queued messages are stored
together with the readings or the census survey that caused them (01 §3a step 3).
"""

import logging
import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.models import Reading
from app.models.enums import ReadingKind
from app.repositories import rule_snapshots as snapshots
from app.rules.catch import evaluate_catch_level
from app.rules.census_red import evaluate_census_red
from app.rules.device_offline import evaluate_device_offline
from app.rules.intents import AlertIntent
from app.rules.peat import evaluate_peat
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
