"""resetDemo (04 §8c, fixtures/README.md §5–8): the database after a reset equals the reference resolver."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select, update
from sqlalchemy.orm import sessionmaker

from app.config import Settings, get_settings
from app.main import create_app
from app.models import (
    Action,
    Alert,
    CensusSurvey,
    CooperativeSettings,
    Device,
    IngestMessage,
    MonthlyReport,
    Notification,
)
from app.routers.deps import get_now
from app.services import evaluation
from app.spec import load_demo_fixture, load_fixture_resolver
from tests.conftest import COOP_ID, OTHER_COOP_ID, FakeClock, T, make_client, sign_in
from tests.contract import assert_matches_contract
from tests.demo_helpers import (
    D01_KEY,
    JKT,
    average_per_trap,
    catch,
    catch_this_week,
    load_demo,
    payload,
    readings,
)
from tests.test_seed import plain

RESET = f"/api/v1/cooperatives/{COOP_ID}/demo/reset"
# The six reset moments of fixtures/README.md §8 (same as fixtures/tools/verify_fixtures.py).
RESET_TIMES = [
    datetime.fromisoformat(s)
    for s in (
        "2026-12-16T09:20:00+07:00",
        "2027-01-11T08:00:00+07:00",
        "2027-01-13T13:00:00+07:00",
        "2027-01-17T23:30:00+07:00",
        "2027-01-01T00:30:00+07:00",
        "2027-03-31T10:00:00+07:00",
    )
]


def client_at(engine: Engine, now: datetime, settings: Settings | None = None) -> TestClient:
    clock = FakeClock(now)
    app = create_app()
    app.dependency_overrides[get_now] = clock
    if settings is not None:
        app.dependency_overrides[get_settings] = lambda: settings
    client = make_client(engine, app)
    client.clock = clock  # type: ignore[attr-defined]
    return client


def reset(client: TestClient):
    response = client.post(RESET, headers={"Content-Type": "application/json"})
    assert_matches_contract(response, "resetDemo")
    return response


def rows(engine: Engine, model, order) -> list[dict[str, Any]]:
    with sessionmaker(bind=engine)() as session:
        columns = model.__table__.columns
        result = session.execute(select(*columns).order_by(order)).all()
        return [dict(zip(columns.keys(), row, strict=True)) for row in result]


def same(ours: dict[str, Any], ref: dict[str, Any]) -> None:
    for key, value in ref.items():
        assert plain(ours[key]) == plain(value), f"{key}: {ours[key]!r} != {value!r}"


@pytest.fixture
def admin(engine: Engine) -> TestClient:
    """Signed-in tarupala_admin at T on a freshly loaded demo cooperative."""
    load_demo(engine, T)
    client = client_at(engine, T)
    sign_in(client, "tarupala_admin")
    return client


# ---------- same data as the reference resolver, for every reset moment ----------


@pytest.mark.parametrize("now", RESET_TIMES, ids=lambda d: d.strftime("%Y-%m-%dT%H%M"))
def test_reset_equals_reference_resolver(engine, now, monkeypatch):
    load_demo(engine, T)
    client = client_at(engine, now)
    sign_in(client, "tarupala_admin")

    def no_rules(*_, **__):
        raise AssertionError("rules must be off during the history replay")

    monkeypatch.setattr(evaluation, "on_readings_stored", no_rules)
    response = reset(client)
    assert response.status_code == 200
    assert response.json() == {
        "reset_at": now.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fixtures_loaded": True,
    }

    ref = load_fixture_resolver().Resolver(load_demo_fixture(), now).run()

    # ingest_messages: the replayed payloads, byte for byte
    messages = rows(engine, IngestMessage, IngestMessage.id)
    assert [m["raw_payload"] for m in messages] == ref["ingest_messages"]
    # readings: per point, per week/day (the full list, in order)
    ours = readings(engine)
    assert len(ours) == len(ref["readings"])
    for mine, theirs in zip(ours, ref["readings"], strict=True):
        same(mine, theirs)

    for model, key in ((Alert, "alerts"), (Action, "actions"), (CensusSurvey, "census_surveys")):
        got = {str(r["id"]): r for r in rows(engine, model, model.id)}
        assert set(got) == {r["id"] for r in ref[key]}
        for theirs in ref[key]:
            same(got[theirs["id"]], theirs)
    notes = {str(r["id"]): r for r in rows(engine, Notification, Notification.id)}
    assert set(notes) == {n["id"] for n in ref["notifications"]}
    for theirs in ref["notifications"]:
        mine = notes[theirs["id"]]
        same(mine, theirs)  # includes rendered_text from whatsapp/templates.py
        assert mine["next_attempt_at"] == mine["created_at"]

    # derived census values computed by the server (03)
    for survey in rows(engine, CensusSurvey, CensusSurvey.id):
        assert survey["damaged_frond_pct"] == Decimal(survey["fronds_damaged"]) * 100 / survey["fronds_observed"]
        assert survey["attacked_palms_per_ha"] == survey["palms_attacked"] / survey["area_observed_ha"]

    # last_seq: TRP-SIM-01 = last history seq, others empty (README §5 step 5)
    last = {d["device_uid"]: d["last_seq"] for d in rows(engine, Device, Device.device_uid)}
    sim01 = max(m["seq"] for m in ref["ingest_messages"] if m["device_id"] == "TRP-SIM-01")
    assert last == {"TRP-D01": None, "TRP-SIM-01": sim01, "TRP-SIM-02": None, "TRP-SIM-03": None, "TRP-SIM-04": None}
    seen = {d["device_uid"]: plain(d["last_seen_at"]) for d in rows(engine, Device, Device.device_uid)}
    assert seen == {d["device_uid"]: d["last_seen_at"] for d in ref["devices"]}

    # demo starting state (README §6)
    assert catch_this_week(engine, now) == {"S1": 0, "S2": 9, "S3": 10, "S4": 9}
    today = now.astimezone(JKT).date()
    rain_today = sum(
        r["value"] for r in ours if r["kind"] == "rain_mm" and r["measured_at"].astimezone(JKT).date() == today
    )
    assert rain_today == 0
    peat = [r for r in ours if r["kind"] == "water_depth_cm"]
    assert peat[-1]["monitoring_point_code"] == "G1"
    assert peat[-1]["value"] == Decimal("29.5")


# ---------- the demo step: S1 needs exactly 13 objects (README §6, 04 §8b) ----------


def test_s1_needs_exactly_13_objects_from_trp_d01(admin, engine):
    reset(admin)
    clock = admin.clock
    seq = 1

    def send(total: int):
        nonlocal seq
        clock.advance(timedelta(seconds=5))
        response = admin.post("/api/v1/ingest", json=payload(seq, [catch(total)]), headers={"X-Device-Key": D01_KEY})
        assert response.status_code == 200
        seq += 1
        return response

    send(0)  # the board's first message after reset is the baseline of the live mapping (K29)
    for total in range(1, 13):
        send(total)
    assert catch_this_week(engine, clock.now)["S1"] == 12
    assert average_per_trap(engine, clock.now) == Decimal("10")  # exactly 10.0: not above the threshold yet
    send(13)
    assert catch_this_week(engine, clock.now) == {"S1": 13, "S2": 9, "S3": 10, "S4": 9}
    assert average_per_trap(engine, clock.now) == Decimal("10.25")


# ---------- repeatability, sessions, access ----------


def _snapshot(engine: Engine) -> dict[str, Any]:
    """Everything a reset writes, without identity ids and insert timestamps."""
    out: dict[str, Any] = {"readings": readings(engine)}
    out["ingest_messages"] = [
        {k: v for k, v in m.items() if k not in ("id", "created_at")}
        for m in rows(engine, IngestMessage, IngestMessage.id)
    ]
    for model in (Alert, Action, CensusSurvey, Notification, Device):
        out[model.__tablename__] = [
            {k: v for k, v in r.items() if k != "created_at"} for r in rows(engine, model, model.id)
        ]
    return out


def test_reset_twice_gives_the_same_result(admin, engine):
    assert reset(admin).status_code == 200
    first = _snapshot(engine)
    # something happens in between: a board message and a changed setting
    admin.post("/api/v1/ingest", json=payload(1, [catch(5)]), headers={"X-Device-Key": D01_KEY})
    with sessionmaker(bind=engine)() as session, session.begin():
        session.execute(update(CooperativeSettings).values(catch_yellow_per_trap_week=15))
    assert reset(admin).status_code == 200
    assert _snapshot(engine) == first
    assert rows(engine, CooperativeSettings, CooperativeSettings.cooperative_id)[0]["catch_yellow_per_trap_week"] == 10


def test_presenter_session_survives_reset(admin):
    assert reset(admin).status_code == 200
    me = admin.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.json()["user"]["role"] == "tarupala_admin"


@pytest.mark.parametrize("role", ["manager", "ics_officer", "field_officer"])
def test_other_roles_get_403(engine, role):
    load_demo(engine, T)
    client = client_at(engine, T)
    sign_in(client, role)
    response = reset(client)
    assert response.status_code == 403
    assert response.json()["code"] == "forbidden"


def test_demo_mode_off_is_403(admin, engine):
    with sessionmaker(bind=engine)() as session, session.begin():
        session.execute(update(CooperativeSettings).values(demo_mode=False))
    response = reset(admin)
    assert response.status_code == 403
    assert response.json()["code"] == "demo_mode_off"


def test_refused_with_app_env_prod(engine):
    load_demo(engine, T)
    client = client_at(engine, T, Settings(app_env="prod"))
    sign_in(client, "tarupala_admin")
    before = len(readings(engine))
    response = reset(client)
    assert response.status_code == 403
    assert response.json()["code"] == "forbidden"
    assert len(readings(engine)) == before


def test_unknown_cooperative_is_404(admin):
    response = admin.post(
        f"/api/v1/cooperatives/{OTHER_COOP_ID}/demo/reset", headers={"Content-Type": "application/json"}
    )
    assert_matches_contract(response, "resetDemo")
    assert response.status_code == 404


def test_without_session_is_401(engine):
    load_demo(engine, T)
    response = reset(client_at(engine, T))
    assert response.status_code == 401


def test_reset_removes_monthly_reports_and_their_pdf(engine, tmp_path):
    load_demo(engine, T)
    pdf = tmp_path / "2026-11.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    with sessionmaker(bind=engine)() as session, session.begin():
        session.add(
            MonthlyReport(
                id=uuid.uuid4(),
                cooperative_id=uuid.UUID(COOP_ID),
                period="2026-11",
                generated_at=T,
                file_path=str(pdf),
                summary={},
            )
        )
    client = client_at(engine, T, Settings(app_env="dev", reports_dir=tmp_path))
    sign_in(client, "tarupala_admin")
    assert reset(client).status_code == 200
    assert not pdf.exists()
    assert rows(engine, MonthlyReport, MonthlyReport.id) == []


def test_first_live_message_after_reset_is_a_baseline(admin, engine):
    """PN-07: old totals in the board's NVS never count as catches."""
    reset(admin)
    admin.clock.advance(timedelta(seconds=5))
    admin.post("/api/v1/ingest", json=payload(900, [catch(4321)]), headers={"X-Device-Key": D01_KEY})
    assert catch_this_week(engine, admin.clock.now)["S1"] == 0
