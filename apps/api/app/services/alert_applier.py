"""Alert applier (04 §5b): turns rule intents into `alerts` rows and decides when a message is due (04 §5c).

    open alert, higher level   -> escalate: level, escalated_at, latest_evidence, last_triggered_at, +1, message
    open alert, same or lower  -> update: latest_evidence, last_triggered_at, +1, no message
    open alert, same period, type in NOT_RETRIGGERED -> unchanged: nothing written (K51, K57)
    no open alert, period used -> skip
    otherwise                  -> create (evidence = latest_evidence, trigger_count 1), message
    resolve intent             -> resolved_at, resolved_by null, note, no message

A unique index refusing the insert (two evaluations at once) restarts from the first step.
"""

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Alert
from app.models.enums import AlertLevel, AlertStatus, AlertType
from app.repositories import alerts as repo
from app.rules.intents import LEVEL_RANK, AlertIntent

logger = logging.getLogger(__name__)

Outcome = Literal["create", "update", "escalate", "unchanged", "skip_period", "resolve", "nothing_open"]
MAX_ATTEMPTS = 3

# K51: an open notice of these types with the same period_key is left exactly as it is, so the 10 s check does
# not bump trigger_count / last_triggered_at (which would make the web reload the alert list every 10 s).
# K57: the daily reminders (high_risk_period, census_due, pheromone_due) are the same kind: a standing notice that
# does not change from day to day, nor when "evaluate now" is pressed repeatedly. Rules 4.7 / 4.8 do not exist
# yet; they are listed so the tickets that add them behave correctly from the start. The outcome is "unchanged",
# which `evaluation.Counts` does not count as created or updated.
NOT_RETRIGGERED: frozenset[str] = frozenset({"device_offline", "high_risk_period", "census_due", "pheromone_due"})


@dataclass(frozen=True)
class Applied:
    outcome: Outcome
    alert: Alert | None

    @property
    def needs_message(self) -> bool:
        return self.outcome in ("create", "escalate")


def _raise(session: Session, intent: AlertIntent, now: datetime) -> Applied:
    assert intent.level is not None
    for _ in range(MAX_ATTEMPTS):
        current = repo.open_alert(session, intent.cooperative_id, intent.dedupe_key)
        if current is not None:
            if intent.type in NOT_RETRIGGERED and current.period_key == intent.period_key:
                return Applied("unchanged", current)
            current.latest_evidence = intent.evidence
            current.last_triggered_at = now
            current.trigger_count = current.trigger_count + 1
            if LEVEL_RANK[intent.level] > LEVEL_RANK[current.level.value]:
                current.level = AlertLevel(intent.level)
                current.escalated_at = now
                current.title = intent.title
                session.flush()
                return Applied("escalate", current)
            session.flush()
            return Applied("update", current)
        if intent.period_key is not None and repo.period_used(
            session, intent.cooperative_id, intent.dedupe_key, intent.period_key
        ):
            return Applied("skip_period", None)
        alert = Alert(
            cooperative_id=intent.cooperative_id,
            block_id=intent.block_id,
            monitoring_point_id=intent.monitoring_point_id,
            device_id=intent.device_id,
            type=AlertType(intent.type),
            level=AlertLevel(intent.level),
            status=AlertStatus.OPEN,
            dedupe_key=intent.dedupe_key,
            period_key=intent.period_key,
            title=intent.title,
            evidence=intent.evidence,
            latest_evidence=intent.evidence,
            trigger_count=1,
            last_triggered_at=now,
            opened_at=now,
            created_at=now,
        )
        try:
            repo.insert_alert(session, alert)
        except IntegrityError:
            logger.info("indeks unik menolak peringatan, diulang", extra={"dedupe_key": intent.dedupe_key})
            continue
        return Applied("create", alert)
    raise RuntimeError(f"alert applier gave up after {MAX_ATTEMPTS} attempts for {intent.dedupe_key}")


def _resolve(session: Session, intent: AlertIntent, now: datetime) -> Applied:
    current = repo.open_alert(session, intent.cooperative_id, intent.dedupe_key)
    if current is None:
        return Applied("nothing_open", None)
    current.status = AlertStatus.RESOLVED
    current.resolved_at = now
    current.resolved_by = None
    current.resolution_note = intent.resolution_note
    session.flush()
    return Applied("resolve", current)


def apply_intent(session: Session, intent: AlertIntent, now: datetime) -> Applied:
    """One intent in the caller's transaction; does not commit."""
    if intent.action == "resolve":
        return _resolve(session, intent, now)
    return _raise(session, intent, now)
