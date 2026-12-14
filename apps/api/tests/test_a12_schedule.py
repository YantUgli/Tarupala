"""A12: daily/weekly evaluations on the database, the schedule (catch-up, timezone), job_runs, evaluateNow, health."""

import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import Engine, delete, func, select, update
from sqlalchemy.orm import sessionmaker

from app.config import Settings
from app.models import Alert, Block, Cooperative, CooperativeSettings, JobRun, Notification, Reading
from app.models.enums import AlertStatus, AlertType, NotificationStatus
from app.services import evaluation, report_pdf, schedule
from app.services import job_runs as jobs
from app.worker import run_monthly_reports, run_scheduled_evaluations
from tests.a06_helpers import BASE, call, client_as
from tests.alert_helpers import COOP
from tests.conftest import FakeClock, T
from tests.demo_helpers import load_demo

JKT = ZoneInfo("Asia/Jakarta")
B3 = uuid.UUID("b0000000-0000-4000-8000-000000000003")
B4 = uuid.UUID("b0000000-0000-4000-8000-000000000004")
B6 = uuid.UUID("b0000000-0000-4000-8000-000000000006")
SETTINGS = Settings(app_env="dev", wa_sender="preview")
WED = T  # Wed 16 Dec 2026 08:55 WIB, ISO week 2026-W51


@pytest.fixture
def db(engine: Engine) -> Engine:
    load_demo(engine, T)
    with sessionmaker(bind=engine)() as session, session.begin():
        session.execute(delete(JobRun))
    return engine


def factory(engine: Engine):
    return sessionmaker(bind=engine)


def local(y, m, d, hh=0, mm=0) -> datetime:
    return datetime(y, m, d, hh, mm, tzinfo=JKT)


def set_felling(engine: Engine, block_id: uuid.UUID, day: date) -> None:
    with sessionmaker(bind=engine)() as session, session.begin():
        session.execute(update(Block).where(Block.id == block_id).values(felling_date=day))


def risk_alerts(engine: Engine) -> list[Alert]:
    with sessionmaker(bind=engine)() as session:
        stmt = select(Alert).where(Alert.type == AlertType.HIGH_RISK_PERIOD).order_by(Alert.dedupe_key)
        return list(session.scalars(stmt))


def risk_messages(engine: Engine) -> list[Notification]:
    with sessionmaker(bind=engine)() as session:
        stmt = select(Notification).where(Notification.template_name == "tarupala_risk_period")
        return [n for n in session.scalars(stmt) if not str(n.id).startswith("90000000-")]


def daily(engine: Engine, now: datetime) -> evaluation.Counts:
    with sessionmaker(bind=engine)() as session, session.begin():
        return evaluation.run_daily(session, COOP, now, SETTINGS)


def weekly(engine: Engine, now: datetime) -> evaluation.Counts:
    with sessionmaker(bind=engine)() as session, session.begin():
        return evaluation.run_weekly(session, COOP, now, SETTINGS)


# ---------- 4.5 on the database ----------


def test_daily_does_not_duplicate_the_fixture_notice_of_b3(db):
    counts = daily(db, local(2026, 12, 16, 6))
    assert counts.created == 0
    assert len(risk_alerts(db)) == 1
    assert risk_messages(db) == []


def test_daily_opens_for_new_blocks_and_merges_equal_month_and_end(db):
    set_felling(db, B4, date(2025, 10, 15))
    set_felling(db, B6, date(2025, 10, 15))
    counts = daily(db, local(2026, 12, 16, 6))
    assert counts.created == 2
    messages = risk_messages(db)
    assert len(messages) >= 1
    assert {m.variables["blok"] for m in messages} == {"B4 dan B6"}
    assert {m.alert_id for m in messages} == {None}
    assert {m.variables["bulan"] for m in messages} == {"15"}
    assert all("Blok B4 dan B6 memasuki bulan ke-15" in m.rendered_text for m in messages)
    assert all(m.status == NotificationStatus.QUEUED for m in messages)


def test_daily_keeps_messages_apart_when_month_or_end_differ(db):
    set_felling(db, B4, date(2025, 10, 15))
    set_felling(db, B6, date(2025, 10, 20))  # same month number, window ends 5 days later
    daily(db, local(2026, 12, 16, 6))
    messages = risk_messages(db)
    assert {m.variables["blok"] for m in messages} == {"B4", "B6"}
    assert all(m.alert_id is not None for m in messages)


def test_daily_twice_makes_no_second_notice_or_message(db):
    set_felling(db, B4, date(2025, 10, 15))
    daily(db, local(2026, 12, 16, 6))
    before = len(risk_messages(db))
    counts = daily(db, local(2026, 12, 17, 6))
    assert counts.created == 0
    assert len(risk_messages(db)) == before
    assert len(risk_alerts(db)) == 2


def b3_notice(engine: Engine) -> Alert:
    (alert,) = [a for a in risk_alerts(engine) if a.block_id == B3]
    return alert


def test_mr03_next_day_leaves_the_open_notice_untouched(db):
    before = b3_notice(db)
    counts = daily(db, local(2026, 12, 17, 6))
    after = b3_notice(db)
    assert (counts.created, counts.updated, counts.resolved) == (0, 0, 0)
    assert (after.trigger_count, after.last_triggered_at, after.latest_evidence) == (
        before.trigger_count,
        before.last_triggered_at,
        before.latest_evidence,
    )
    assert after.trigger_count == 1
    assert risk_messages(db) == []


def test_evaluate_now_twice_leaves_the_fixture_notice_of_b3_as_it_was(db):
    before = b3_notice(db)
    assert str(before.id) == "a0000000-0000-4000-8000-0000000000f2"
    client = admin(db)
    for _ in range(2):
        result = call(client, "POST", "/demo/evaluate", 200, json={"scope": "all"})
        assert (result["alerts_created"], result["alerts_updated"]) == (0, 0)
    after = b3_notice(db)
    assert (after.trigger_count, after.last_triggered_at) == (before.trigger_count, before.last_triggered_at)


def test_mr05_then_mr06_opens_the_next_window_as_a_new_notice(db):
    daily(db, local(2027, 4, 16, 6))  # MR-05: 14-18 closes
    assert b3_notice(db).status == AlertStatus.RESOLVED
    daily(db, local(2027, 9, 16, 6))  # MR-06: month 24 begins
    (alert,) = [a for a in risk_alerts(db) if a.block_id == B3 and a.status == AlertStatus.OPEN]
    assert (alert.period_key, alert.trigger_count) == ("24-28", 1)


def test_daily_closes_after_the_window_without_a_message(db):
    # B3 felled 2025-10-16: the window ends 2027-04-15; the first run after that closes the notice
    def b3() -> list[Alert]:
        return [a for a in risk_alerts(db) if a.block_id == B3]

    daily(db, local(2027, 4, 15, 6))
    assert [a.status for a in b3()] == [AlertStatus.OPEN]
    counts = daily(db, local(2027, 4, 16, 6))
    assert counts.resolved == 1
    (alert,) = b3()
    assert (alert.status, alert.resolved_by) == (AlertStatus.RESOLVED, None)
    assert "berakhir" in (alert.resolution_note or "")
    assert all(m.variables["blok"] != "B3" for m in risk_messages(db))  # closing sends nothing


# ---------- 4.2 on the database ----------


def set_week_catch(engine: Engine, values: dict[date, int], sentinels=("S1", "S2", "S3", "S4")) -> None:
    """Replace the catch readings of the given sentinels by one reading per week (Monday date -> value)."""
    from app.models import MonitoringPoint

    with sessionmaker(bind=engine)() as session, session.begin():
        points = list(session.scalars(select(MonitoringPoint).where(MonitoringPoint.code.in_(sentinels))))
        for point in points:
            template = session.scalars(
                select(Reading).where(Reading.monitoring_point_id == point.id, Reading.kind == "catch").limit(1)
            ).first()
            assert template is not None
            keep = (template.message_id, template.device_sensor_id)
            session.execute(delete(Reading).where(Reading.monitoring_point_id == point.id, Reading.kind == "catch"))
            for monday, value in values.items():
                session.add(
                    Reading(
                        monitoring_point_id=point.id,
                        message_id=keep[0],
                        device_sensor_id=keep[1],
                        measured_at=datetime(monday.year, monday.month, monday.day, 12, tzinfo=JKT),
                        kind="catch",
                        raw_value=Decimal(value),
                        value=Decimal(value),
                        counter_reset=False,
                    )
                )


RISING = {date(2026, 11, 30): 3, date(2026, 12, 7): 4, date(2026, 12, 14): 5}  # W49, W50, W51 -> 3,0 / 4,0 / 5,0
MON = local(2026, 12, 21, 0, 5)  # Monday 00:05, W51 just finished


def catch_alerts(engine: Engine) -> list[Alert]:
    with sessionmaker(bind=engine)() as session:
        stmt = select(Alert).where(Alert.type == AlertType.CATCH_YELLOW, Alert.id.not_in(_fixture_ids()))
        return list(session.scalars(stmt.order_by(Alert.opened_at)))


def _fixture_ids():
    return select(Alert.id).where(Alert.id.in_([uuid.UUID("a0000000-0000-4000-8000-0000000000f1")]))


def drop_fixture_catch_alert(engine: Engine) -> None:
    """The fixture's yellow is a closed past one; only make sure no open yellow is in the way."""
    with sessionmaker(bind=engine)() as session, session.begin():
        open_yellow = Alert.type == AlertType.CATCH_YELLOW, Alert.status != AlertStatus.RESOLVED
        assert session.scalar(select(func.count()).select_from(Alert).where(*open_yellow)) == 0


def test_kt01_trend_opens_a_yellow_with_the_trend_message_held_until_six(db):
    drop_fixture_catch_alert(db)
    set_week_catch(db, RISING)
    with sessionmaker(bind=db)() as session, session.begin():
        session.execute(update(CooperativeSettings).values(demo_mode=False))  # quiet hours count
    counts = weekly(db, MON)
    assert (counts.created, counts.updated) == (1, 0)
    (alert,) = catch_alerts(db)
    assert alert.period_key == "2026-W51"
    assert alert.evidence["trigger"] == ["rising"]
    assert alert.evidence["growth_pct"] == 66.7
    with sessionmaker(bind=db)() as session:
        sent = list(session.scalars(select(Notification).where(Notification.alert_id == alert.id)))
    assert sent and {n.template_name for n in sent} == {"tarupala_alert_catch_trend"}
    assert {n.next_attempt_at for n in sent} == {local(2026, 12, 21, 6)}
    assert "dari 3,0 menjadi 5,0 ekor per perangkap pada minggu 14–20 Des 2026" in sent[0].rendered_text


def test_trend_in_demo_mode_is_not_held(db):
    drop_fixture_catch_alert(db)
    set_week_catch(db, RISING)
    weekly(db, MON)
    with sessionmaker(bind=db)() as session:
        due = set(
            session.scalars(
                select(Notification.next_attempt_at).where(Notification.template_name == "tarupala_alert_catch_trend")
            )
        )
    assert due == {MON}


def test_kt10_fixture_yellow_of_w50_is_closed_so_the_trend_for_w50_is_skipped(db):
    set_week_catch(db, {date(2026, 11, 23): 3, date(2026, 11, 30): 4, date(2026, 12, 7): 5})
    assert weekly(db, local(2026, 12, 14, 0, 5)).created == 0
    assert catch_alerts(db) == []


def test_weekly_twice_makes_no_second_alert(db):
    drop_fixture_catch_alert(db)
    set_week_catch(db, RISING)
    weekly(db, MON)
    counts = weekly(db, MON + timedelta(minutes=1))
    assert counts.created == 0
    assert len(catch_alerts(db)) == 1


def test_kt09_open_level_yellow_of_the_same_week_only_gets_rising(db):
    drop_fixture_catch_alert(db)
    set_week_catch(db, RISING)
    with sessionmaker(bind=db)() as session, session.begin():
        from app.services import alert_applier
        from tests.test_alert_applier import catch_intent

        intent = catch_intent("2026-W51")
        intent.evidence["trigger"] = ["level"]  # what 4.1 always writes
        alert_applier.apply_intent(session, intent, MON)
    with sessionmaker(bind=db)() as session:
        before_messages = session.scalar(select(func.count()).select_from(Notification))
    counts = weekly(db, MON)
    assert (counts.created, counts.updated) == (0, 1)
    (alert,) = catch_alerts(db)
    assert alert.latest_evidence["trigger"] == ["level", "rising"]
    assert alert.latest_evidence["avg_per_trap"] == 10.25  # nothing else changed
    assert alert.trigger_count == 1
    with sessionmaker(bind=db)() as session:
        assert session.scalar(select(func.count()).select_from(Notification)) == before_messages
    assert weekly(db, MON).updated == 0  # "rising" is there already


def test_kt10_closed_level_yellow_of_the_same_week_blocks_the_trend(db):
    drop_fixture_catch_alert(db)
    set_week_catch(db, RISING)
    with sessionmaker(bind=db)() as session, session.begin():
        from app.services import alert_applier
        from tests.test_alert_applier import catch_intent

        alert_applier.apply_intent(session, catch_intent("2026-W51"), MON)
        session.execute(update(Alert).where(Alert.type == AlertType.CATCH_YELLOW).values(status=AlertStatus.RESOLVED))
    assert weekly(db, MON).created == 0
    assert len(catch_alerts(db)) == 1


def test_week_without_data_does_not_run(db):
    drop_fixture_catch_alert(db)
    set_week_catch(db, {date(2026, 12, 7): 4, date(2026, 12, 14): 5})  # W49 has no readings
    assert weekly(db, MON).created == 0


def test_flat_or_small_growth_does_not_open(db):
    drop_fixture_catch_alert(db)
    set_week_catch(db, {date(2026, 11, 30): 4, date(2026, 12, 7): 5, date(2026, 12, 14): 5})  # 5 = 5, not rising
    assert weekly(db, MON).created == 0
    set_week_catch(db, {date(2026, 11, 30): 4, date(2026, 12, 7): 5, date(2026, 12, 14): 6})  # +50% and 6 >= 5
    assert weekly(db, MON).created == 1


def test_five_trap_minimum_average(db):
    drop_fixture_catch_alert(db)
    set_week_catch(db, {date(2026, 11, 30): 2, date(2026, 12, 7): 3, date(2026, 12, 14): 4})  # +100% but 4 < 5
    assert weekly(db, MON).created == 0


# ---------- schedule ----------


def run_due(engine: Engine, now: datetime) -> set[str]:
    return {h.split(":", 1)[1] for h in schedule.run_due(factory(engine), now, SETTINGS)}


def job(engine: Engine, name: str) -> JobRun | None:
    with sessionmaker(bind=engine)() as session:
        return session.scalar(select(JobRun).where(JobRun.name == name, JobRun.cooperative_id == COOP))


def test_daily_runs_at_0600_cooperative_time_not_utc(db):
    assert "daily_evaluation:2026-12-17" not in run_due(db, datetime(2026, 12, 16, 22, 59, tzinfo=UTC))  # 05:59 WIB
    ran = run_due(db, datetime(2026, 12, 16, 23, 0, tzinfo=UTC))  # 06:00 WIB on the 17th
    assert "daily_evaluation:2026-12-17" in ran
    # 06:00 UTC is 13:00 WIB: the period of the 17th is done, nothing new until the next local day
    assert "daily_evaluation:2026-12-17" not in run_due(db, datetime(2026, 12, 17, 6, 0, tzinfo=UTC))
    assert job(db, "daily_evaluation").last_period == "2026-12-17"


def test_weekly_runs_monday_0005_cooperative_time(db):
    run_due(db, local(2026, 12, 14, 0, 5))  # W51 handled
    sunday_before = datetime(2026, 12, 20, 17, 4, tzinfo=UTC)  # Monday 00:04 WIB
    assert not any(r.startswith("weekly") for r in run_due(db, sunday_before))
    assert "weekly_evaluation:2026-W52" in run_due(db, datetime(2026, 12, 20, 17, 5, tzinfo=UTC))


def test_catch_up_once_after_the_worker_was_down_and_never_twice(db):
    first = run_due(db, local(2026, 12, 16, 6, 0))
    assert {"daily_evaluation:2026-12-16", "weekly_evaluation:2026-W51"} <= first
    assert run_due(db, local(2026, 12, 16, 6, 1)) == set()
    # worker down for three days; first tick after it starts again runs the current period once
    back = run_due(db, local(2026, 12, 19, 10, 0))
    assert back == {"daily_evaluation:2026-12-19"}
    assert run_due(db, local(2026, 12, 19, 10, 1)) == set()


def test_first_start_after_the_slot_runs_at_once(db):
    ran = run_due(db, local(2026, 12, 16, 14, 0))
    assert {"daily_evaluation:2026-12-16", "weekly_evaluation:2026-W51"} <= ran
    assert job(db, "weekly_evaluation").last_status == "ok"


def test_one_cooperative_failing_does_not_stop_the_other(db, monkeypatch):
    other = uuid.UUID("c0000000-0000-4000-8000-0000000000e1")
    with sessionmaker(bind=db)() as session, session.begin():
        session.add(Cooperative(id=other, name="Koperasi Dua", district="d", province="p", total_area_ha=1))
        session.flush()
        session.add(CooperativeSettings(cooperative_id=other))
    real = evaluation.run_daily

    def flaky(session, cooperative_id, now, settings=None):
        if cooperative_id == COOP:
            raise RuntimeError("boom")
        return real(session, cooperative_id, now, settings)

    monkeypatch.setattr(evaluation, "run_daily", flaky)
    try:
        ran = schedule.run_due(factory(db), local(2026, 12, 16, 7), SETTINGS)
        assert f"{other}:daily_evaluation:2026-12-16" in ran
        assert f"{COOP}:daily_evaluation:2026-12-16" not in ran
        failed = job(db, "daily_evaluation")
        assert (failed.last_status, failed.last_period) == ("error", None)
        assert failed.last_error == "RuntimeError: boom"
        # the failed period is retried by the next tick
        monkeypatch.setattr(evaluation, "run_daily", real)
        assert f"{COOP}:daily_evaluation:2026-12-16" in schedule.run_due(
            factory(db), local(2026, 12, 16, 7, 1), SETTINGS
        )
        assert job(db, "daily_evaluation").last_status == "ok"
    finally:
        with sessionmaker(bind=db)() as session, session.begin():
            session.execute(delete(JobRun).where(JobRun.cooperative_id == other))
            session.execute(delete(CooperativeSettings).where(CooperativeSettings.cooperative_id == other))
            session.execute(delete(Cooperative).where(Cooperative.id == other))


def test_worker_wrapper_takes_now_and_factory(db):
    assert run_scheduled_evaluations(local(2026, 12, 16, 7), factory(db), SETTINGS)


# ---------- job_runs ----------


def test_record_updates_one_row_and_keeps_period_on_error(db):
    session_factory = factory(db)
    for i in range(3):
        jobs.record_safely(session_factory, "message_queue", T + timedelta(seconds=i))
    jobs.record_safely(session_factory, "message_queue", T + timedelta(seconds=5), error="IOError: down")
    with session_factory() as session:
        rows = list(session.scalars(select(JobRun).where(JobRun.name == "message_queue")))
    assert len(rows) == 1
    assert (rows[0].last_status, rows[0].last_error, rows[0].cooperative_id) == ("error", "IOError: down", None)
    jobs.record_safely(session_factory, "message_queue", T + timedelta(seconds=9))
    with session_factory() as session:
        row = session.scalar(select(JobRun).where(JobRun.name == "message_queue"))
    assert (row.last_status, row.last_error) == ("ok", None)


def test_record_failure_never_raises():
    class Broken:
        def __call__(self):
            raise RuntimeError("no database")

    jobs.record_safely(Broken(), "message_queue", T)  # must not raise


def test_monthly_job_records_ok_and_error(db, monkeypatch):
    run_monthly_reports(local(2026, 12, 16, 9), factory(db), SETTINGS)
    assert job_global(db, "monthly_report").last_status == "ok"

    def boom(*a, **k):
        raise RuntimeError("render gagal")

    monkeypatch.setattr(report_pdf, "run_monthly", boom)
    run_monthly_reports(local(2026, 12, 16, 9, 15), factory(db), SETTINGS)
    row = job_global(db, "monthly_report")
    assert (row.last_status, row.last_error) == ("error", "RuntimeError: render gagal")


def job_global(engine: Engine, name: str) -> JobRun:
    with sessionmaker(bind=engine)() as session:
        return session.scalar(select(JobRun).where(JobRun.name == name, JobRun.cooperative_id.is_(None)))


# ---------- evaluateNow ----------


def admin(engine: Engine, clock: FakeClock | None = None):
    return client_as(engine, clock or FakeClock(T), "tarupala_admin")


def test_evaluate_now_counts_and_can_be_repeated(db):
    set_felling(db, B4, date(2025, 10, 15))
    client = admin(db)
    first = call(client, "POST", "/demo/evaluate", 200, json={"scope": "all"})
    assert first["scope"] == "all"
    assert first["alerts_created"] == 1  # B4; B3 already has its notice
    assert first["alerts_updated"] == 0  # B3's standing notice is not retriggered (K57)
    assert first["alerts_resolved"] == 0
    second = call(client, "POST", "/demo/evaluate", 200, json={"scope": "all"})
    assert (second["alerts_created"], second["alerts_updated"]) == (0, 0)
    assert len(risk_alerts(db)) == 2
    assert job(db, "daily_evaluation") is None  # the schedule's last_period is untouched


@pytest.mark.parametrize("scope", ["daily", "weekly"])
def test_evaluate_now_scopes(db, scope):
    set_felling(db, B4, date(2025, 10, 15))
    result = call(admin(db), "POST", "/demo/evaluate", 200, json={"scope": scope})
    assert result["alerts_created"] == (1 if scope == "daily" else 0)


def test_evaluate_now_needs_demo_mode(db):
    with sessionmaker(bind=db)() as session, session.begin():
        session.execute(update(CooperativeSettings).values(demo_mode=False))
    body = call(admin(db), "POST", "/demo/evaluate", 403, json={"scope": "all"})
    assert body["code"] == "demo_mode_off"


@pytest.mark.parametrize("role", ["manager", "ics_officer", "field_officer"])
def test_evaluate_now_is_admin_only(db, role):
    call(client_as(db, FakeClock(T), role), "POST", "/demo/evaluate", 403, json={"scope": "all"})


def test_evaluate_now_rejects_unknown_scope(db):
    response = admin(db).post(f"{BASE}/demo/evaluate", json={"scope": "monthly"})
    assert response.status_code == 422


# ---------- getSystemHealth ----------


def test_health_lists_jobs_not_yet_run_as_null(db):
    data = call(admin(db), "GET", "/system-health", 200)
    assert [j["name"] for j in data["jobs"]] == [
        "daily_evaluation",
        "device_offline",
        "message_queue",
        "monthly_report",
        "weekly_evaluation",
    ]
    assert all(j["last_run_at"] is None and j["last_status"] is None for j in data["jobs"])
    assert data["server_time"].startswith("2026-12-16T01:55:00")


def test_health_devices_match_list_devices_and_notification_counts(db):
    client = admin(db, FakeClock(T + timedelta(minutes=10)))
    health = call(client, "GET", "/system-health", 200)
    devices = call(client, "GET", "/devices", 200)["items"]
    expected = sorted(
        ({k: d[k] for k in ("device_uid", "is_simulated", "is_offline", "last_seen_at")} for d in devices),
        key=lambda d: d["device_uid"],
    )
    assert health["devices"] == expected
    assert [d["device_uid"] for d in health["devices"]][0] == "TRP-D01"
    with sessionmaker(bind=db)() as session:
        count = lambda status: session.scalar(  # noqa: E731
            select(func.count()).select_from(Notification).where(Notification.status == status)
        )
        assert health["notifications"] == {"queued": count("queued"), "failed": count("failed")}


def test_health_shows_recorded_jobs(db):
    run_due(db, local(2026, 12, 16, 7))
    jobs.record_safely(factory(db), "message_queue", local(2026, 12, 16, 7), error="x")
    data = call(admin(db), "GET", "/system-health", 200)
    by_name = {j["name"]: j for j in data["jobs"]}
    assert by_name["daily_evaluation"]["last_status"] == "ok"
    assert by_name["weekly_evaluation"]["last_status"] == "ok"
    assert by_name["message_queue"]["last_status"] == "error"
    assert by_name["device_offline"]["last_run_at"] is None


@pytest.mark.parametrize("role", ["manager", "ics_officer", "field_officer"])
def test_health_is_admin_only(db, role):
    call(client_as(db, FakeClock(T), role), "GET", "/system-health", 403)
