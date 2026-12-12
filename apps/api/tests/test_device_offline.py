"""A07: 04 §4.9 `device_offline` and group DO of 04 §9h (DO-01..DO-07)."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import Engine, select, update
from sqlalchemy.orm import sessionmaker

from app.models import Alert, Device, Notification
from app.models.enums import AlertLevel, AlertStatus, AlertType
from app.rules.device_offline import DeviceSnapshot, evaluate_device_offline, title
from app.services import alert_applier, evaluation
from tests.alert_helpers import COOP, alerts, demo_board
from tests.conftest import T
from tests.rules_ref import rules_ref
from tests.test_alert_applier import WED, catch_intent
from tests.test_dashboard import client_as, get

JKT = "Asia/Jakarta"
DEVICE = uuid.UUID("d0000000-0000-4000-8000-0000000000aa")
NOW = datetime(2026, 12, 16, 2, 30, tzinfo=UTC)  # 09.30 WIB


def snap(**kw) -> DeviceSnapshot:
    base = {
        "cooperative_id": COOP,
        "device_id": DEVICE,
        "device_uid": "TRP-D01",
        "is_simulated": False,
        "is_active": True,
        "last_seen_at": NOW - timedelta(seconds=40),
        "created_at": NOW - timedelta(days=3),
        "interval_s": 5,
        "offline_factor": 2.0,
        "offline_min_s": 30,
        "timezone": JKT,
        "affected_points": ("G1", "H1", "S1"),
    }
    return DeviceSnapshot(**{**base, **kw})


# ---------- pure rule ----------


@pytest.mark.parametrize(
    ("case", "demo_mode", "silent_s"),
    [
        ("DO-01", True, 25),
        ("DO-02", True, 31),
        ("DO-03a", False, 47 * 3600),
        ("DO-03b", False, 49 * 3600),
    ],
)
def test_do_thresholds_match_the_reference(case, demo_mode, silent_s):
    ref = rules_ref()
    settings = dict(ref.DEF, demo_mode=demo_mode)
    expected = silent_s > ref.offline_threshold_s(settings)
    intent = evaluate_device_offline(
        snap(last_seen_at=NOW - timedelta(seconds=silent_s), interval_s=5 if demo_mode else 86400), NOW
    )
    assert (intent.action == "raise") is expected, case
    if expected:
        assert intent.evidence["threshold_s"] == ref.offline_threshold_s(settings)


def test_do02_intent_shape_and_evidence():
    intent = evaluate_device_offline(snap(last_seen_at=NOW - timedelta(seconds=31)), NOW)
    assert (intent.type, intent.level, intent.action) == ("device_offline", "info", "raise")
    assert intent.dedupe_key == f"device_offline:{DEVICE}"
    assert intent.period_key == "2026-12-16T02:29:29Z"
    assert (intent.block_id, intent.monitoring_point_id, intent.device_id) == (None, None, DEVICE)
    assert intent.title == "TRP-D01 tidak mengirim data sejak 09.29"
    assert intent.evidence == {
        "device_uid": "TRP-D01",
        "is_simulated": False,
        "last_seen_at": "2026-12-16T02:29:29Z",
        "threshold_s": 30,
        "affected_points": ["G1", "H1", "S1"],
        "simulated_points": [],
    }


def test_simulated_device_lists_its_points_as_simulated():
    intent = evaluate_device_offline(snap(device_uid="TRP-SIM-02", is_simulated=True, affected_points=("S2",)), NOW)
    assert intent.evidence["simulated_points"] == ["S2"]


@pytest.mark.parametrize(
    ("last_seen", "expected"),
    [
        (datetime(2026, 12, 16, 2, 12, tzinfo=UTC), "TRP-D01 tidak mengirim data sejak 09.12"),
        (datetime(2026, 12, 15, 2, 12, tzinfo=UTC), "TRP-D01 tidak mengirim data sejak 15 Des 09.12"),
        (datetime(2026, 12, 15, 17, 30, tzinfo=UTC), "TRP-D01 tidak mengirim data sejak 00.30"),  # 16 Dec WIB
        (datetime(2026, 12, 15, 16, 59, tzinfo=UTC), "TRP-D01 tidak mengirim data sejak 15 Des 23.59"),
        (None, "TRP-D01 belum pernah mengirim data"),
    ],
)
def test_title_same_day_other_day_and_never(last_seen, expected):
    assert title("TRP-D01", last_seen, NOW, JKT) == expected


def test_do06_never_sent_uses_created_at():
    intent = evaluate_device_offline(snap(last_seen_at=None, created_at=NOW - timedelta(seconds=40)), NOW)
    assert intent.action == "raise"
    assert intent.period_key == "never"
    assert intent.title == "TRP-D01 belum pernah mengirim data"
    assert intent.evidence["last_seen_at"] is None
    young = evaluate_device_offline(snap(last_seen_at=None, created_at=NOW - timedelta(seconds=20)), NOW)
    assert young.action == "resolve"


def test_do04_and_do05_resolve_intents():
    back = evaluate_device_offline(snap(last_seen_at=NOW), NOW)
    assert (back.action, back.resolution_note) == ("resolve", "Perangkat mengirim data lagi.")
    off = evaluate_device_offline(snap(is_active=False), NOW)
    assert (off.action, off.resolution_note) == ("resolve", "Perangkat dinonaktifkan.")


# ---------- applier, worker check, ingest ----------


def run_check(engine: Engine, now: datetime):
    with sessionmaker(bind=engine)() as session, session.begin():
        return evaluation.check_devices_offline(session, COOP, now)


def offline_alerts(engine: Engine):
    return alerts(engine, AlertType.DEVICE_OFFLINE)


def by_uid(engine: Engine) -> dict[str, list[Alert]]:
    with sessionmaker(bind=engine)() as session:
        uids = {d.id: d.device_uid for d in session.scalars(select(Device))}
    out: dict[str, list[Alert]] = {}
    for a in offline_alerts(engine):
        out.setdefault(uids[a.device_id], []).append(a)
    return out


def test_demo_board_never_sent_gets_a_notice_and_repeated_checks_do_not_duplicate(engine):
    board = demo_board(engine)
    now = T + timedelta(seconds=35)
    run_check(engine, now)
    run_check(engine, now + timedelta(seconds=10))
    run_check(engine, now + timedelta(seconds=20))
    notices = by_uid(engine)
    assert set(notices) == {"TRP-D01", "TRP-SIM-02", "TRP-SIM-03", "TRP-SIM-04"}  # SIM-01 never (a year)
    (d01,) = notices["TRP-D01"]
    assert (d01.level, d01.status) == (AlertLevel.INFO, AlertStatus.OPEN)
    assert d01.title == "TRP-D01 belum pernah mengirim data"
    assert d01.trigger_count == 1  # K51: repeated checks leave the open notice untouched
    assert d01.last_triggered_at == d01.created_at
    assert d01.evidence["affected_points"] == ["G1", "H1", "S1"]
    sim02 = notices["TRP-SIM-02"][0]
    assert sim02.evidence["simulated_points"] == ["S2"]
    assert sim02.title == "TRP-SIM-02 tidak mengirim data sejak 08.55"
    assert board.clock.now < now  # the board never posted


def test_k51_open_notice_is_not_retriggered(engine):
    """K51: same dedupe_key + period_key while open -> no trigger_count, last_triggered_at or latest_evidence change."""
    demo_board(engine)
    first = T + timedelta(seconds=35)
    run_check(engine, first)
    (before,) = by_uid(engine)["TRP-D01"]
    for i in range(1, 10):  # ±90 s of worker ticks
        run_check(engine, first + timedelta(seconds=10 * i))
    (after,) = by_uid(engine)["TRP-D01"]
    assert after.id == before.id
    assert after.trigger_count == 1
    assert after.last_triggered_at == before.last_triggered_at == first
    assert after.latest_evidence == before.latest_evidence == before.evidence


def test_k51_does_not_leak_to_other_rules(engine):
    """5b still applies to every other type: a catch_yellow re-trigger at the same level is an update (+1)."""
    demo_board(engine)
    with sessionmaker(bind=engine)() as session, session.begin():
        assert alert_applier.apply_intent(session, catch_intent("2026-W51"), WED).outcome == "create"
    with sessionmaker(bind=engine)() as session, session.begin():
        again = alert_applier.apply_intent(session, catch_intent("2026-W51", 12.0), WED + timedelta(seconds=5))
        assert again.outcome == "update"
    (alert,) = alerts(engine, AlertType.CATCH_YELLOW)
    assert alert.trigger_count == 2


def test_trp_sim_01_is_never_offline_with_the_fixture(engine):
    demo_board(engine)
    run_check(engine, T + timedelta(days=300))
    assert "TRP-SIM-01" not in by_uid(engine)


def test_no_notification_rows_are_created(engine):
    demo_board(engine)
    with sessionmaker(bind=engine)() as session:
        before = len(list(session.scalars(select(Notification.id))))
    run_check(engine, T + timedelta(seconds=40))
    assert len(offline_alerts(engine)) == 4
    with sessionmaker(bind=engine)() as session:
        assert len(list(session.scalars(select(Notification.id)))) == before


def test_do04_data_closes_the_notice_in_the_ingest_transaction(engine):
    board = demo_board(engine)
    run_check(engine, T + timedelta(seconds=40))
    assert by_uid(engine)["TRP-D01"][0].status == AlertStatus.OPEN
    board.clock.now = T + timedelta(seconds=45)
    board.baseline()
    (d01,) = by_uid(engine)["TRP-D01"]
    assert d01.status == AlertStatus.RESOLVED
    assert d01.resolved_by is None
    assert d01.resolution_note == "Perangkat mengirim data lagi."
    assert by_uid(engine)["TRP-SIM-02"][0].status == AlertStatus.OPEN  # other devices stay


def test_do07_down_up_down_makes_two_rows(engine):
    board = demo_board(engine)
    board.baseline()  # last_seen = T + 6 s
    run_check(engine, board.clock.now + timedelta(seconds=40))
    board.clock.now += timedelta(seconds=45)
    board.drop(1)
    run_check(engine, board.clock.now + timedelta(seconds=40))
    rows = by_uid(engine)["TRP-D01"]
    assert [r.status for r in rows] == [AlertStatus.RESOLVED, AlertStatus.OPEN]
    assert rows[0].period_key != rows[1].period_key
    assert rows[0].title.startswith("TRP-D01 tidak mengirim data sejak 08.55")
    # A resolved period is not raised again for the same last_seen_at.
    run_check(engine, board.clock.now + timedelta(seconds=60))
    assert len(by_uid(engine)["TRP-D01"]) == 2


def test_do05_deactivated_device_is_closed_and_not_checked_again(engine):
    demo_board(engine)
    run_check(engine, T + timedelta(seconds=40))
    with sessionmaker(bind=engine)() as session, session.begin():
        session.execute(update(Device).where(Device.device_uid == "TRP-D01").values(is_active=False))
    run_check(engine, T + timedelta(seconds=50))
    run_check(engine, T + timedelta(seconds=60))
    (d01,) = by_uid(engine)["TRP-D01"]
    assert d01.status == AlertStatus.RESOLVED
    assert d01.resolution_note == "Perangkat dinonaktifkan."


def test_overview_lists_info_notices_after_yellow_and_counts_them(engine):
    board = demo_board(engine)
    board.baseline()
    board.drop(13)  # S1 13 -> yellow
    board.clock.now = T + timedelta(seconds=60)
    board.drop(1)
    run_check(engine, board.clock.now)
    ov = get(client_as(engine, board.clock, "manager"), "/overview")
    items = ov["open_alerts"]["items"]
    levels = [i["level"] for i in items]
    assert levels == sorted(levels, key=["red", "yellow", "info"].index)
    assert "yellow" in levels
    offline = [i for i in items if i["type"] == "device_offline"]
    assert {i["title"].split()[0] for i in offline} == {"TRP-SIM-02", "TRP-SIM-03", "TRP-SIM-04"}
    assert all(i["level"] == "info" and i["involves_simulated"] for i in offline)
    counts = ov["open_alerts"]["count_by_level"]
    assert counts["info"] >= 3
    assert counts["yellow"] == 1
