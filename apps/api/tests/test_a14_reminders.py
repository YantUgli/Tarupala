"""A14: census_due (4.7) and pheromone_due (4.8) reminders — pure rules and integration tests.

Pure: PS-01..04, PF-01..05 (04 §9g).
Integration: merge, recipients, auto-close, K57, demo fixture (no reminders at T).
"""

import uuid
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import Engine, delete, func, select
from sqlalchemy.orm import sessionmaker

from app.config import Settings
from app.models import Action, Alert, CensusSurvey, Notification
from app.models.enums import ActionType, AlertStatus, AlertType, NotificationStatus
from app.rules.intents import RuleSettings
from app.rules.reminders import CensusDueBlock, PheromoneDueBlock, evaluate_census_due, evaluate_pheromone_due
from app.services import evaluation
from tests.a06_helpers import call, client_as
from tests.alert_helpers import B3, B5, COOP
from tests.conftest import FakeClock, T
from tests.demo_helpers import load_demo

JKT = ZoneInfo("Asia/Jakarta")
B4 = uuid.UUID("b0000000-0000-4000-8000-000000000004")
B6 = uuid.UUID("b0000000-0000-4000-8000-000000000006")
SETTINGS = Settings(app_env="dev", wa_sender="preview")


def local(y, m, d, hh=6, mm=0) -> datetime:
    return datetime(y, m, d, hh, mm, tzinfo=JKT)


# ---------- fixtures ----------


@pytest.fixture
def db(engine: Engine) -> Engine:
    load_demo(engine, T)
    return engine


def factory(engine: Engine):
    return sessionmaker(bind=engine)


def daily(engine: Engine, now: datetime) -> evaluation.Counts:
    with sessionmaker(bind=engine)() as session, session.begin():
        return evaluation.run_daily(session, COOP, now, SETTINGS)


def census_due_alerts(engine: Engine) -> list[Alert]:
    with sessionmaker(bind=engine)() as session:
        return list(session.scalars(select(Alert).where(Alert.type == AlertType.CENSUS_DUE)))


def pheromone_due_alerts(engine: Engine) -> list[Alert]:
    with sessionmaker(bind=engine)() as session:
        return list(session.scalars(select(Alert).where(Alert.type == AlertType.PHEROMONE_DUE)))


def reminder_messages(engine: Engine, template: str) -> list[Notification]:
    with sessionmaker(bind=engine)() as session:
        return list(session.scalars(select(Notification).where(Notification.template_name == template)))


def set_last_surveyed(engine: Engine, block_id: uuid.UUID, days_ago: int) -> None:
    surveyed = T.astimezone(JKT).date() - timedelta(days=days_ago)
    with sessionmaker(bind=engine)() as session, session.begin():
        session.execute(
            delete(CensusSurvey).where(CensusSurvey.cooperative_id == COOP, CensusSurvey.block_id == block_id)
        )
        if days_ago >= 0:
            survey = CensusSurvey(
                id=uuid.uuid4(),
                cooperative_id=COOP,
                block_id=block_id,
                surveyed_at=surveyed,
                surveyor_user_id=uuid.UUID("f0000000-0000-4000-8000-000000000004"),
                palms_observed=136,
                palms_attacked=0,
                area_observed_ha="1",
                fronds_observed=100,
                fronds_damaged=0,
                damaged_frond_pct=None,
                attacked_palms_per_ha="0",
                notes=None,
                client_created_at=T,
                received_at=T,
            )
            session.add(survey)


def add_pheromone_action(engine: Engine, block_id: uuid.UUID | None, days_ago: int) -> None:
    performed_at = T - timedelta(days=days_ago)
    with sessionmaker(bind=engine)() as session, session.begin():
        session.add(
            Action(
                id=uuid.uuid4(),
                cooperative_id=COOP,
                block_id=block_id,
                action_type=ActionType.PHEROMONE_REPLACED,
                performed_at=performed_at,
                performed_by=uuid.UUID("f0000000-0000-4000-8000-000000000004"),
                quantity=None,
                unit=None,
                description="",
                created_at=T,
            )
        )


# ---------- pure rule tests ----------

COOP_ID = uuid.UUID("c0000000-0000-4000-8000-000000000001")
BLOCK_ID = uuid.UUID("b0000000-0000-4000-8000-000000000003")
TZ = "Asia/Jakarta"


def census_block(last: date | None, open_key: str | None = None) -> CensusDueBlock:
    return CensusDueBlock(COOP_ID, BLOCK_ID, "B3", last, open_key)


def pheromone_block(last_block: date | None, last_coop: date | None, open_key: str | None = None) -> PheromoneDueBlock:
    return PheromoneDueBlock(COOP_ID, BLOCK_ID, "B3", last_block, last_coop, open_key)


@pytest.mark.parametrize(
    ("case", "last", "today_offset", "fires"),
    [
        ("PS-01 h-1", date(2026, 11, 20), -1, False),  # 19 Dec: not yet due
        ("PS-01", date(2026, 11, 20), 0, True),  # 20 Dec: exactly due
        ("PS-02 no prior", None, 0, True),  # never surveyed → due today
    ],
)
def test_ps_pure_cases(case, last, today_offset, fires):
    # today = 20 Dec 2026 for PS-01, 19 Dec for PS-01 h-1
    today_base = date(2026, 12, 20)
    now = datetime(today_base.year, today_base.month, today_base.day, 6, 0, tzinfo=JKT)
    now = now + timedelta(days=today_offset)
    intents = evaluate_census_due((census_block(last),), RuleSettings(), TZ, now)
    assert bool(intents) is fires, case
    if fires:
        (intent,) = intents
        assert intent.type == "census_due"
        assert intent.level == "info"
        assert intent.action == "raise"
        assert intent.dedupe_key == f"census_due:{BLOCK_ID}"
        assert intent.evidence["last_surveyed_at"] == (last.isoformat() if last else None)
        due_date = last + timedelta(days=30) if last else now.astimezone(JKT).date()
        assert intent.evidence["due_date"] == due_date.isoformat()
        # K57: never-surveyed uses "none" (same as pheromone_due) so the notice is not retriggered each day
        assert intent.period_key == (due_date.isoformat() if last is not None else "none")


def test_ps01_title_contains_due_date():
    now = datetime(2026, 12, 20, 6, 0, tzinfo=JKT)
    (intent,) = evaluate_census_due((census_block(date(2026, 11, 20)),), RuleSettings(), TZ, now)
    assert "20 Des 2026" in intent.title
    assert "B3" in intent.title


@pytest.mark.parametrize(
    ("case", "last_block", "last_coop", "today_str", "fires"),
    [
        ("PF-01 h-1", date(2026, 10, 20), None, "2026-12-07", False),
        ("PF-01", date(2026, 10, 20), None, "2026-12-08", True),
        ("PF-02 coop basis", None, date(2026, 10, 20), "2026-12-08", True),
        ("PF-03 no record", None, None, "2026-12-09", True),
        ("PF-05 blok newer", date(2026, 11, 1), date(2026, 10, 20), "2026-12-08", False),
        ("PF-05 jatuh tempo", date(2026, 11, 1), date(2026, 10, 20), "2026-12-20", True),
    ],
)
def test_pf_pure_cases(case, last_block, last_coop, today_str, fires):
    today = date.fromisoformat(today_str)
    now = datetime(today.year, today.month, today.day, 6, 0, tzinfo=JKT)
    intents = evaluate_pheromone_due((pheromone_block(last_block, last_coop),), RuleSettings(), TZ, now)
    assert bool(intents) is fires, case
    if fires:
        (intent,) = intents
        assert intent.type == "pheromone_due"
        assert intent.level == "info"


def test_pf03_no_record_period_key_is_none():
    now = datetime(2026, 12, 9, 6, 0, tzinfo=JKT)
    (intent,) = evaluate_pheromone_due((pheromone_block(None, None),), RuleSettings(), TZ, now)
    assert intent.period_key == "none"
    assert intent.evidence["basis"] is None


def test_pf01_period_key_is_due_date():
    now = datetime(2026, 12, 8, 6, 0, tzinfo=JKT)
    (intent,) = evaluate_pheromone_due((pheromone_block(date(2026, 10, 20), None),), RuleSettings(), TZ, now)
    assert intent.period_key == "2026-12-15"  # due = 20 Oct + 8 weeks
    assert intent.evidence["basis"] == "2026-10-20"


def test_pf02_coop_basis_used():
    now = datetime(2026, 12, 8, 6, 0, tzinfo=JKT)
    (intent,) = evaluate_pheromone_due((pheromone_block(None, date(2026, 10, 20)),), RuleSettings(), TZ, now)
    assert intent.evidence["basis"] == "2026-10-20"


# ---------- schedule integration tests (04 §6, 05 §6) ----------


def test_demo_fixture_no_reminders_at_t(db):
    """Data contoh: sensus 20 hari lalu, feromon 30 hari lalu → evaluasi di T tidak memunculkan pengingat."""
    counts = daily(db, local(2026, 12, 16, 6))
    assert counts.created == 0  # only high_risk_period (B3) was already in fixture
    assert census_due_alerts(db) == []
    assert pheromone_due_alerts(db) == []


def test_ps01_census_due_opens_and_messages_on_due_date(db):
    """PS-01: sensus 26 Nov, jatuh tempo 26 Des → evaluasi 26 Des membuat pengingat + pesan."""
    set_last_surveyed(db, B3, 20)  # surveyed 26 Nov
    daily(db, local(2026, 12, 25, 6))  # 25 Dec: not yet
    assert len(census_due_alerts(db)) == 0
    daily(db, local(2026, 12, 26, 6))  # 26 Dec: due
    alerts = census_due_alerts(db)
    assert len(alerts) >= 1
    b3_alert = next(a for a in alerts if a.block_id == B3)
    assert b3_alert.type == AlertType.CENSUS_DUE
    assert b3_alert.level.value == "info"
    assert b3_alert.period_key == "2026-12-26"
    # message sent
    msgs = reminder_messages(db, "tarupala_census_reminder")
    assert len(msgs) >= 1
    assert all(m.status == NotificationStatus.QUEUED for m in msgs)
    # demo_mode=True → no quiet hours hold
    assert all(m.next_attempt_at == local(2026, 12, 26, 6) for m in msgs)


def test_ps02_never_surveyed_block_gets_reminder_on_first_daily(db):
    """PS-02: blok belum pernah disensus → pengingat saat evaluasi pertama."""
    # Remove all census surveys for B4
    with sessionmaker(bind=db)() as session, session.begin():
        session.execute(delete(CensusSurvey).where(CensusSurvey.block_id == B4))
    daily(db, local(2026, 12, 16, 6))
    alerts = [a for a in census_due_alerts(db) if a.block_id == B4]
    assert len(alerts) == 1
    assert alerts[0].evidence["last_surveyed_at"] is None


def test_ps03_census_submit_closes_census_due(db):
    """PS-03: sensus blok B3 masuk → census_due B3 ditutup, B4 tetap terbuka."""
    with sessionmaker(bind=db)() as session, session.begin():
        session.execute(delete(CensusSurvey).where(CensusSurvey.block_id == B3))
        session.execute(delete(CensusSurvey).where(CensusSurvey.block_id == B4))
    daily(db, local(2026, 12, 16, 6))
    # Both B3 and B4 should have open census_due notices now
    b3_before = next(a for a in census_due_alerts(db) if a.block_id == B3)
    b4_before = next(a for a in census_due_alerts(db) if a.block_id == B4)
    assert b3_before.status == AlertStatus.OPEN
    assert b4_before.status == AlertStatus.OPEN

    # Submit a census survey for B3
    client = client_as(db, FakeClock(T), "field_officer")
    survey_id = str(uuid.uuid4())
    call(
        client,
        "POST",
        "/census-surveys",
        201,
        json={
            "id": survey_id,
            "block_id": str(B3),
            "surveyed_at": "2026-12-16",
            "palms_observed": 10,
            "palms_attacked": 0,
            "area_observed_ha": "1.0",
            "fronds_observed": 50,
            "fronds_damaged": 0,
            "notes": None,
            "client_created_at": "2026-12-16T01:55:00Z",
        },
    )

    with sessionmaker(bind=db)() as session:
        b3_after = session.scalar(select(Alert).where(Alert.id == b3_before.id))
        b4_after = session.scalar(select(Alert).where(Alert.id == b4_before.id))
    assert b3_after.status == AlertStatus.RESOLVED
    assert b3_after.resolved_by is None  # auto-closed
    assert "diterima" in b3_after.resolution_note
    assert b4_after.status == AlertStatus.OPEN  # other block untouched


def test_ps03_duplicate_survey_does_not_reclose(db):
    """PS-03: kiriman ulang UUID sama tidak mengubah apa pun (K49)."""
    with sessionmaker(bind=db)() as session, session.begin():
        session.execute(delete(CensusSurvey).where(CensusSurvey.block_id == B3))
    daily(db, local(2026, 12, 16, 6))
    client = client_as(db, FakeClock(T), "field_officer")
    survey_id = str(uuid.uuid4())
    body = {
        "id": survey_id,
        "block_id": str(B3),
        "surveyed_at": "2026-12-16",
        "palms_observed": 10,
        "palms_attacked": 0,
        "area_observed_ha": "1.0",
        "fronds_observed": 50,
        "fronds_damaged": 0,
        "notes": None,
        "client_created_at": "2026-12-16T01:55:00Z",
    }
    call(client, "POST", "/census-surveys", 201, json=body)
    # Submit same survey again
    call(client, "POST", "/census-surveys", 200, json=body)
    # Confirm only one census_due alert for B3 (not a second one)
    b3_alerts = [a for a in census_due_alerts(db) if a.block_id == B3]
    assert len(b3_alerts) == 1


def test_ps04_k57_second_daily_does_not_change_open_notice(db):
    """PS-04: evaluasi harian kedua saat pengingat terbuka → tidak ada yang baru, trigger_count tetap 1."""
    with sessionmaker(bind=db)() as session, session.begin():
        session.execute(delete(CensusSurvey).where(CensusSurvey.block_id == B3))
    daily(db, local(2026, 12, 16, 6))
    b3_before = next(a for a in census_due_alerts(db) if a.block_id == B3)
    assert b3_before.trigger_count == 1

    daily(db, local(2026, 12, 17, 6))
    with sessionmaker(bind=db)() as session:
        b3_after = session.scalar(select(Alert).where(Alert.id == b3_before.id))
    assert b3_after.trigger_count == 1
    assert b3_after.last_triggered_at == b3_before.last_triggered_at


def test_pf01_pheromone_due_opens_on_remind_date(db):
    """PF-01: feromon B3 diganti 20 Okt → jatuh tempo 15 Des → pengingat 8 Des."""
    # Set pheromone_replaced for coop 56 days ago (= 21 Oct 2026)
    # We need exactly: replaced 20 Oct 2026
    replaced_date = date(2026, 10, 20)
    days_ago = (T.astimezone(JKT).date() - replaced_date).days
    # Remove existing coop-level action and replace with block-level
    with sessionmaker(bind=db)() as session, session.begin():
        session.execute(
            delete(Action).where(Action.cooperative_id == COOP, Action.action_type == ActionType.PHEROMONE_REPLACED)
        )
    add_pheromone_action(db, B3, days_ago)  # block B3 replaced 20 Oct
    # 7 Dec: not yet (remind is 8 Dec)
    daily(db, local(2026, 12, 7, 6))
    b3_phem = [a for a in pheromone_due_alerts(db) if a.block_id == B3]
    assert b3_phem == []
    # 8 Dec: remind day
    daily(db, local(2026, 12, 8, 6))
    b3_phem = [a for a in pheromone_due_alerts(db) if a.block_id == B3]
    assert len(b3_phem) == 1
    assert b3_phem[0].period_key == "2026-12-15"  # due date
    msgs = reminder_messages(db, "tarupala_pheromone_reminder")
    assert len(msgs) >= 1


def test_pf03_no_record_shows_in_dashboard_no_whatsapp(db):
    """PF-03: belum ada catatan penggantian → pemberitahuan ada, pesan tidak ada (05 §3.2)."""
    with sessionmaker(bind=db)() as session, session.begin():
        session.execute(
            delete(Action).where(Action.cooperative_id == COOP, Action.action_type == ActionType.PHEROMONE_REPLACED)
        )
    daily(db, local(2026, 12, 16, 6))
    phem_alerts = pheromone_due_alerts(db)
    assert len(phem_alerts) > 0
    # All have period_key = "none" (no replacement)
    no_record_alerts = [a for a in phem_alerts if a.period_key == "none"]
    assert len(no_record_alerts) == len(phem_alerts)
    # No WhatsApp messages for these
    msgs = reminder_messages(db, "tarupala_pheromone_reminder")
    assert msgs == []


def test_pf04_pheromone_replaced_action_closes_pheromone_due(db):
    """PF-04: createAction pheromone_replaced blok B3 → ditutup otomatis, tanpa pesan."""
    with sessionmaker(bind=db)() as session, session.begin():
        session.execute(
            delete(Action).where(Action.cooperative_id == COOP, Action.action_type == ActionType.PHEROMONE_REPLACED)
        )
    daily(db, local(2026, 12, 16, 6))
    b3_phem = next(a for a in pheromone_due_alerts(db) if a.block_id == B3)
    assert b3_phem.status == AlertStatus.OPEN
    before_msgs = len(reminder_messages(db, "tarupala_pheromone_reminder"))

    # Create pheromone_replaced action for B3
    client = client_as(db, FakeClock(T), "ics_officer")
    call(
        client,
        "POST",
        "/actions",
        201,
        json={
            "action_type": "pheromone_replaced",
            "block_id": str(B3),
            "performed_at": "2026-12-16T01:55:00Z",
            "quantity": None,
            "unit": None,
            "description": "Penggantian rutin",
        },
    )
    with sessionmaker(bind=db)() as session:
        b3_after = session.scalar(select(Alert).where(Alert.id == b3_phem.id))
    assert b3_after.status == AlertStatus.RESOLVED
    assert b3_after.resolved_by is None
    assert len(reminder_messages(db, "tarupala_pheromone_reminder")) == before_msgs  # no new message on close


def test_pheromone_replaced_coop_level_closes_all(db):
    """createAction pheromone_replaced tingkat koperasi → semua pheromone_due terbuka ditutup."""
    with sessionmaker(bind=db)() as session, session.begin():
        session.execute(
            delete(Action).where(Action.cooperative_id == COOP, Action.action_type == ActionType.PHEROMONE_REPLACED)
        )
    daily(db, local(2026, 12, 16, 6))
    open_before = pheromone_due_alerts(db)
    assert len(open_before) > 1

    client = client_as(db, FakeClock(T), "ics_officer")
    call(
        client,
        "POST",
        "/actions",
        201,
        json={
            "action_type": "pheromone_replaced",
            "block_id": None,
            "performed_at": "2026-12-16T01:55:00Z",
            "quantity": None,
            "unit": None,
            "description": "Penggantian rutin tingkat koperasi",
        },
    )
    with sessionmaker(bind=db)() as session:
        still_open = session.scalar(
            select(func.count()).where(Alert.type == AlertType.PHEROMONE_DUE, Alert.status != AlertStatus.RESOLVED)
        )
    assert still_open == 0


def test_resolve_alert_with_pheromone_action_closes_pheromone_due(db):
    """resolveAlert with pheromone_replaced action on another alert → pheromone_due also closed."""
    with sessionmaker(bind=db)() as session, session.begin():
        session.execute(
            delete(Action).where(Action.cooperative_id == COOP, Action.action_type == ActionType.PHEROMONE_REPLACED)
        )
    daily(db, local(2026, 12, 16, 6))
    b3_phem = next(a for a in pheromone_due_alerts(db) if a.block_id == B3)

    # Find the high_risk_period alert for B3 (admin can resolve info)
    with sessionmaker(bind=db)() as session:
        risk_alert = session.scalar(select(Alert).where(Alert.type == AlertType.HIGH_RISK_PERIOD, Alert.block_id == B3))
    assert risk_alert is not None

    client = client_as(db, FakeClock(T), "tarupala_admin")
    call(
        client,
        "POST",
        f"/alerts/{risk_alert.id}/resolve",
        200,
        json={
            "resolution_note": "test",
            "action": {
                "action_type": "pheromone_replaced",
                "block_id": str(B3),
                "performed_at": "2026-12-16T01:55:00Z",
                "quantity": None,
                "unit": None,
                "description": "Penggantian rutin",
            },
        },
    )
    with sessionmaker(bind=db)() as session:
        b3_after = session.scalar(select(Alert).where(Alert.id == b3_phem.id))
    assert b3_after.status == AlertStatus.RESOLVED


# ---------- merge tests ----------


def test_merge_three_census_due_same_day(db):
    """3 blok jatuh tempo di hari yang sama → 1 pesan per penerima, daftar_blok = blok B3, B4 dan B5, alert_id null."""
    for block_id in (B3, B4, B5):
        set_last_surveyed(db, block_id, 20)  # all surveyed 26 Nov → due 26 Dec
    daily(db, local(2026, 12, 26, 6))
    msgs = reminder_messages(db, "tarupala_census_reminder")
    assert len(msgs) > 0
    # daftar_blok has all three blocks
    assert all("B3" in m.variables["daftar_blok"] and "B4" in m.variables["daftar_blok"] for m in msgs)
    assert all("B5" in m.variables["daftar_blok"] for m in msgs)
    # merged messages have alert_id null
    assert all(m.alert_id is None for m in msgs)


def test_single_census_due_keeps_alert_id(db):
    """Satu blok jatuh tempo → alert_id terisi di pesan."""
    set_last_surveyed(db, B3, 20)  # due Dec 26
    for block_id in (B4, B5, B6):
        set_last_surveyed(db, block_id, 0)  # surveyed Dec 16 → due Jan 15, not yet due on Dec 26
    daily(db, local(2026, 12, 26, 6))
    msgs = [m for m in reminder_messages(db, "tarupala_census_reminder") if m.alert_id is not None]
    assert len(msgs) > 0


def test_pheromone_all_blocks_says_semua_blok(db):
    """Feromon semua blok aktif → daftar_blok = 'semua blok'."""
    with sessionmaker(bind=db)() as session, session.begin():
        session.execute(
            delete(Action).where(Action.cooperative_id == COOP, Action.action_type == ActionType.PHEROMONE_REPLACED)
        )
    # Add same replacement date for all blocks
    for block_id in (B3, B4, B5, B6):
        add_pheromone_action(db, block_id, 60)  # replaced 60 days ago → all past lead
    daily(db, local(2026, 12, 16, 6))
    msgs = reminder_messages(db, "tarupala_pheromone_reminder")
    assert len(msgs) > 0
    assert all(m.variables["daftar_blok"] == "semua blok" for m in msgs)
    assert all(m.alert_id is None for m in msgs)


# ---------- recipients ----------


def test_only_subscribed_recipients_get_message(db):
    """Hanya penerima berlangganan census_reminder / pheromone_reminder yang mendapat pesan."""
    with sessionmaker(bind=db)() as session, session.begin():
        session.execute(delete(CensusSurvey).where(CensusSurvey.block_id == B3))
    daily(db, local(2026, 12, 16, 6))
    msgs = reminder_messages(db, "tarupala_census_reminder")
    assert len(msgs) > 0
    # From fixture: Petugas ICS and Petugas Lapangan subscribe to census_reminder
    # Pengurus and Pendamping do not
    with sessionmaker(bind=db)() as session:
        from app.models import Recipient

        subscribed = session.scalars(
            select(Recipient).where(
                Recipient.cooperative_id == COOP,
                Recipient.is_active.is_(True),
                Recipient.wa_opt_in_at.is_not(None),
            )
        ).all()
    census_subscribed_ids = {str(r.id) for r in subscribed if "census_reminder" in r.subscribed_types}
    msg_recipient_ids = {str(m.recipient_id) for m in msgs}
    assert msg_recipient_ids == census_subscribed_ids


# ---------- timezone: schedule runs at 06:00 WIB ----------


def test_daily_census_reminder_uses_wib_date(db):
    """Tanggal WIB dipakai: satu tes lewat schedule.run_due pada 06.00 WIB."""
    from app.services import schedule

    with sessionmaker(bind=db)() as session, session.begin():
        session.execute(delete(CensusSurvey).where(CensusSurvey.block_id == B3))

    # 05:59 WIB on 16 Dec = no daily yet
    before_wib = datetime(2026, 12, 15, 22, 59, tzinfo=UTC)
    schedule.run_due(factory(db), before_wib, SETTINGS)
    assert census_due_alerts(db) == []

    # 06:00 WIB on 16 Dec
    at_six_wib = datetime(2026, 12, 15, 23, 0, tzinfo=UTC)
    schedule.run_due(factory(db), at_six_wib, SETTINGS)
    # B3 survey was deleted → census_due should open
    alerts = census_due_alerts(db)
    assert len(alerts) > 0
