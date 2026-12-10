"""Group PN of 04 §9i that concerns the applier (04 §5b, §5c), plus the KL/CR/GB rows that need stored alerts.

PN-01..03 (closing through the API, P1 endpoint), PN-07 and PN-08 (reset, covered by test_demo_reset.py) are
not here.
"""

import threading
import time
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import Engine, update
from sqlalchemy.orm import Session, sessionmaker

from app.models import CooperativeSettings
from app.models.enums import AlertType
from app.repositories import rule_snapshots as snapshots
from app.rules.catch import evaluate_catch_level
from app.rules.intents import AlertIntent, RuleSettings
from app.services import alert_applier, evaluation
from tests.alert_helpers import B3, B5, COOP, alerts, census_row, demo_board, notifications
from tests.conftest import T
from tests.demo_helpers import load_demo

WED = T + timedelta(minutes=10)  # Wed 16 Dec 2026, week 2026-W51
THU = T + timedelta(days=1)
NEXT_MON = datetime(2026, 12, 21, 2, 0, tzinfo=UTC)  # Mon 21 Dec 09:00 WIB, week 2026-W52


def catch_intent(period: str, avg: float = 10.25) -> AlertIntent:
    return AlertIntent(
        action="raise",
        type="catch_yellow",
        level="yellow",
        dedupe_key=f"catch_yellow:{COOP}",
        period_key=period,
        cooperative_id=COOP,
        block_id=None,
        monitoring_point_id=None,
        device_id=None,
        title="Rata-rata tangkapan",
        evidence={"week": period, "avg_per_trap": avg, "thresholds": {"catch_yellow_per_trap_week": 10}},
    )


def resolve_intent(dedupe_key: str = f"catch_yellow:{COOP}") -> AlertIntent:
    return AlertIntent(
        action="resolve",
        type="catch_yellow",
        level=None,
        dedupe_key=dedupe_key,
        period_key=None,
        cooperative_id=COOP,
        block_id=None,
        monitoring_point_id=None,
        device_id=None,
        title="",
        evidence={},
        resolution_note="Ditutup otomatis",
    )


def apply(engine: Engine, intent: AlertIntent, now: datetime) -> str:
    with sessionmaker(bind=engine)() as session, session.begin():
        return alert_applier.apply_intent(session, intent, now).outcome


@pytest.fixture
def loaded(engine: Engine) -> Engine:
    load_demo(engine, T)
    return engine


def test_create_then_retrigger_updates_without_a_message(loaded):
    """KL-01 apply / KL-05 against rules_ref.Store: create, then update."""
    assert apply(loaded, catch_intent("2026-W51"), WED) == "create"
    assert apply(loaded, catch_intent("2026-W51", 12.0), WED + timedelta(seconds=5)) == "update"
    (alert,) = alerts(loaded)
    assert alert.trigger_count == 2
    assert alert.evidence["avg_per_trap"] == 10.25
    assert alert.latest_evidence["avg_per_trap"] == 12.0
    assert alert.last_triggered_at == WED + timedelta(seconds=5)


def test_kl06_period_already_used_after_close_is_skipped(loaded):
    apply(loaded, catch_intent("2026-W51"), WED)
    assert apply(loaded, resolve_intent(), WED) == "resolve"
    assert apply(loaded, catch_intent("2026-W51"), THU) == "skip_period"
    assert len(alerts(loaded)) == 1


def test_kl07_open_previous_week_is_updated_not_duplicated(loaded):
    apply(loaded, catch_intent("2026-W51"), WED)
    assert apply(loaded, catch_intent("2026-W52"), NEXT_MON) == "update"
    (alert,) = alerts(loaded)
    assert (alert.period_key, alert.trigger_count) == ("2026-W51", 2)


def test_kl08_closed_previous_week_lets_next_week_create(loaded):
    apply(loaded, catch_intent("2026-W51"), WED)
    apply(loaded, resolve_intent(), WED)
    assert apply(loaded, catch_intent("2026-W52"), NEXT_MON) == "create"
    assert [a.period_key for a in alerts(loaded)] == ["2026-W51", "2026-W52"]


def test_resolve_intent_closes_without_a_message_and_nothing_open_is_harmless(loaded):
    apply(loaded, catch_intent("2026-W51"), WED)
    assert apply(loaded, resolve_intent(), THU) == "resolve"
    (alert,) = alerts(loaded)
    assert (alert.status.value, alert.resolved_at, alert.resolved_by) == ("resolved", THU, None)
    assert alert.resolution_note == "Ditutup otomatis"
    assert apply(loaded, resolve_intent(), THU) == "nothing_open"
    assert notifications(loaded) == []  # the applier never queues; evaluation queues only create/escalate


def test_messages_only_on_create_and_escalate(engine):
    """04 §5c through the evaluation hook: create -> 3 messages, update -> none (GB-02, GB-06)."""
    board = demo_board(engine)
    board.depth(41)
    board.depth(43)  # GB-05: red at once
    (alert,) = alerts(engine)
    assert alert.level.value == "red"
    assert len(notifications(engine)) == 3
    board.depth(45)
    board.depth(46)  # GB-06
    assert alerts(engine)[0].trigger_count == 3
    assert len(notifications(engine)) == 3


def test_gb08_gb09_rearm_only_after_a_safe_reading(engine):
    board = demo_board(engine)
    board.depth(41)
    board.depth(42)
    (red,) = alerts(engine)
    apply(engine, resolve_intent(red.dedupe_key), board.clock.now)
    board.depth(44)
    board.depth(45)  # GB-08: closed while still over the limit -> not armed
    assert len(alerts(engine)) == 1
    board.depth(30)
    board.depth(36)
    board.depth(37)  # GB-09: a safe reading in between -> new yellow
    first, second = alerts(engine)
    assert (first.status.value, second.status.value, second.level.value) == ("resolved", "open", "yellow")
    assert len(notifications(engine, second.id)) == 3


def survey(engine: Engine, survey_id: uuid.UUID, now: datetime, **values) -> list[str]:
    with sessionmaker(bind=engine)() as session, session.begin():
        session.add(census_row(survey_id=survey_id, now=now, **values))
        session.flush()
        return [a.outcome for a in evaluation.on_census_stored(session, survey_id=survey_id, now=now)]


def test_census_cr05_cr06_cr08(loaded):
    first, second, third, b5 = (uuid.uuid4() for _ in range(4))
    assert survey(loaded, first, WED) == ["create"]
    # CR-05: B3 still open, new B3 survey 7.0 % fronds -> update, no message
    assert survey(
        loaded, second, WED + timedelta(hours=1), palms_attacked=0, fronds_observed=100, fronds_damaged=7
    ) == ["update"]
    # CR-08: B5 is its own scope
    assert survey(loaded, b5, WED + timedelta(hours=2), block_id=B5, palms_attacked=0, fronds_observed=100,
                  fronds_damaged=6) == ["create"]  # fmt: skip
    b3_red = next(a for a in alerts(loaded) if a.block_id == B3)
    assert (b3_red.trigger_count, b3_red.latest_evidence["triggered_by"]) == (2, ["damaged_frond_pct"])
    assert len(notifications(loaded)) == 6
    # CR-06: B3 closed, new survey -> new red with the new survey id as period_key, message sent
    apply(loaded, resolve_intent(b3_red.dedupe_key), THU)
    assert survey(loaded, third, THU, palms_attacked=0, fronds_observed=100, fronds_damaged=7) == ["create"]
    newest = alerts(loaded)[-1]
    assert newest.period_key == str(third)
    assert len(notifications(loaded)) == 9
    # below both thresholds (CR-03): no intent at all
    assert survey(loaded, uuid.uuid4(), THU, palms_attacked=4, fronds_observed=100, fronds_damaged=4) == []


def test_pn04_old_evidence_keeps_the_threshold_it_was_raised_with(engine):
    board = demo_board(engine)
    board.baseline()
    board.drop(13)
    with sessionmaker(bind=engine)() as session, session.begin():
        session.execute(
            update(CooperativeSettings)
            .where(CooperativeSettings.cooperative_id == COOP)
            .values(catch_yellow_per_trap_week=15)
        )
    board.drop(1)  # average 10.5 is under 15 now: no intent, nothing changes
    (alert,) = alerts(engine, AlertType.CATCH_YELLOW)
    assert alert.evidence["thresholds"] == {"catch_yellow_per_trap_week": 10}
    assert alert.trigger_count == 1


def test_offline_simulators_leave_s1_alone_with_low_coverage(engine):
    """KL-04 on the database: 40 s after the reset S2–S4 (TRP-SIM-02..04, last seen at T) are offline."""
    load_demo(engine, T)
    now = T + timedelta(seconds=40)
    with sessionmaker(bind=engine)() as session:
        snap = snapshots.catch_snapshot(session, COOP, now)
    assert [(s.code, float(s.catch), s.online, s.simulated) for s in snap.sentinels] == [
        ("S1", 0.0, False, False),  # TRP-D01 never sent: offline
        ("S2", 9.0, False, True),
        ("S3", 10.0, False, True),
        ("S4", 9.0, False, True),
    ]
    assert evaluate_catch_level(snap, RuleSettings(), now) == []  # denominator 0


# ---------- PN-05: two evaluations at once ----------


def test_pn05_unique_index_race_keeps_one_alert_and_retries_as_update(loaded):
    """Session A inserts and holds its transaction; session B's insert waits on the unique index, fails when A
    commits, and the applier restarts from step 1 and updates A's alert instead."""
    factory = sessionmaker(bind=loaded)
    outcomes: dict[str, str] = {}
    errors: list[BaseException] = []

    def second() -> None:
        try:
            with factory() as session, session.begin():
                outcomes["b"] = alert_applier.apply_intent(session, catch_intent("2026-W51", 11.0), WED).outcome
        except BaseException as exc:  # pragma: no cover - reported below
            errors.append(exc)

    session_a: Session = factory()
    with session_a.begin():
        outcomes["a"] = alert_applier.apply_intent(session_a, catch_intent("2026-W51"), WED).outcome
        thread = threading.Thread(target=second)
        thread.start()
        time.sleep(0.5)  # B is now blocked on the index entry of A's uncommitted row
        assert thread.is_alive()
    thread.join(timeout=10)
    session_a.close()
    assert not errors, errors
    assert outcomes == {"a": "create", "b": "update"}
    (alert,) = alerts(loaded)
    assert alert.trigger_count == 2
    assert alert.latest_evidence["avg_per_trap"] == 11.0
