"""A06 backup mode (01 §3f): setMonitoringPointSource (K29, K37) and injectDemoReading through the ingest service."""

import threading
import uuid
from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.config import Settings
from app.models import Notification
from app.models.enums import AlertType
from app.services import sources
from app.timeutil import to_api_datetime
from tests.a06_helpers import (
    D01,
    G1,
    H1,
    ROLES,
    S1,
    S2,
    SIM01,
    SIM02,
    call,
    card,
    client_as,
    inject,
    overview,
    set_demo_mode,
    set_source,
    tick,
)
from tests.alert_helpers import COOP, alerts, demo_board, notifications
from tests.conftest import OTHER_COOP_ID, make_client
from tests.demo_helpers import catch, catch_this_week, readings

# ---------- the backup scenario end to end ----------


def test_switch_s1_to_the_simulator_counts_exactly_one_then_back_to_the_board_without_false_catch(engine):
    board = demo_board(engine)
    admin = client_as(engine, board.clock, "tarupala_admin")
    manager = client_as(engine, board.clock, "manager")
    board.baseline(57)
    board.drop(5)
    assert catch_this_week(engine, board.clock.now)["S1"] == 5

    tick(board)
    point = set_source(admin, S1, SIM01, "ir1")
    assert point["source"]["device_uid"] == "TRP-SIM-01"
    assert point["source"]["is_simulated"] is True
    assert point["source"]["active_from"] == to_api_datetime(board.clock.now)
    baseline = readings(engine)[-1]
    assert (baseline["monitoring_point_code"], baseline["device_uid"], baseline["value"]) == ("S1", "TRP-SIM-01", 0)
    assert catch_this_week(engine, board.clock.now)["S1"] == 5

    tick(board)
    result = inject(admin, S1, "catch", count=1)
    assert result["device_uid"] == "TRP-SIM-01"
    assert result["readings"] == [{"monitoring_point_code": "S1", "kind": "catch", "value": 1}]
    assert result["seq"] == baseline["seq"] + 1
    assert catch_this_week(engine, board.clock.now)["S1"] == 6
    s1 = card(overview(manager), "S1")
    assert (s1["catch"]["week_to_date"], s1["is_simulated"], s1["is_offline"]) == (6, True, False)

    tick(board)
    point = set_source(admin, S1, D01, "ir1")
    assert (point["source"]["device_uid"], point["source"]["is_simulated"]) == ("TRP-D01", False)
    board.post([catch(board.total)])  # the board sends its old NVS total (62): baseline of the new mapping
    assert catch_this_week(engine, board.clock.now)["S1"] == 6
    board.drop(1)
    assert catch_this_week(engine, board.clock.now)["S1"] == 7


def test_real_clock_with_microseconds_finds_the_new_mapping(engine):
    """Regression (stack test): the simulated message of the same request must use the new mapping."""
    board = demo_board(engine)
    admin = client_as(engine, board.clock, "tarupala_admin")
    board.clock.advance(timedelta(microseconds=654321))
    set_source(admin, S1, SIM01, "ir1")
    assert readings(engine)[-1]["device_uid"] == "TRP-SIM-01"  # the baseline was stored
    board.clock.advance(timedelta(microseconds=1))
    assert inject(admin, S1, "catch", count=13)["readings"][0]["value"] == 13
    board.clock.advance(timedelta(microseconds=1))
    set_source(admin, G1, SIM01, "us1")
    board.clock.advance(timedelta(microseconds=1))
    assert inject(admin, G1, "water_depth", depth_cm=36)["readings"][0]["value"] == 36


def test_switch_back_to_the_simulator_uses_its_latest_total_as_baseline(engine):
    board = demo_board(engine)
    admin = client_as(engine, board.clock, "tarupala_admin")
    set_source(admin, S1, SIM01, "ir1")
    tick(board)
    inject(admin, S1, "catch", count=3)
    tick(board)
    set_source(admin, S1, D01, "ir1")
    tick(board)
    set_source(admin, S1, SIM01, "ir1")
    tick(board)
    inject(admin, S1, "catch", count=2)
    assert catch_this_week(engine, board.clock.now)["S1"] == 5


def test_setting_the_current_source_again_changes_nothing(engine):
    board = demo_board(engine)
    admin = client_as(engine, board.clock, "tarupala_admin")
    first = set_source(admin, S1, SIM01, "ir1")
    count = len(readings(engine))
    tick(board)
    again = set_source(admin, S1, SIM01, "ir1")
    assert again == first
    assert len(readings(engine)) == count


def test_rain_tip_five_times_is_one_millimetre(engine):
    board = demo_board(engine)
    admin = client_as(engine, board.clock, "tarupala_admin")
    manager = client_as(engine, board.clock, "manager")
    set_source(admin, H1, SIM01, "btn1")
    before = card(overview(manager), "H1")["rain"]["today_mm"]
    tick(board)
    result = inject(admin, H1, "rain_tip", count=5)
    assert result["readings"] == [{"monitoring_point_code": "H1", "kind": "rain_mm", "value": 1.0}]
    h1 = card(overview(manager), "H1")
    assert round(h1["rain"]["today_mm"] - before, 2) == 1.0
    assert h1["is_simulated"] is True
    assert alerts(engine) == []  # step 4: no alert from rain


def test_simulated_water_depth_36_then_37_is_peat_yellow_with_simulated_source(engine):
    board = demo_board(engine)
    admin = client_as(engine, board.clock, "tarupala_admin")
    set_source(admin, G1, SIM01, "us1")
    assert alerts(engine) == []  # water level is no counter: no baseline message
    tick(board)
    first = inject(admin, G1, "water_depth", depth_cm=36)
    assert first["readings"] == [{"monitoring_point_code": "G1", "kind": "water_depth_cm", "value": 36}]
    assert readings(engine)[-1]["raw_value"] == Decimal(61)  # water_distance_cm = depth + sensor_offset_cm 25
    tick(board)
    inject(admin, G1, "water_depth", depth_cm=37)

    (yellow,) = alerts(engine)
    assert (yellow.type, yellow.level.value) == (AlertType.PEAT_WATER_LOW, "yellow")
    assert yellow.evidence["simulated_points"] == ["G1"]
    texts = {n.rendered_text for n in notifications(engine, yellow.id)}
    assert len(notifications(engine, yellow.id)) == 3
    (text,) = texts
    assert "berada 37 cm di bawah permukaan, mendekati batas 40 cm" in text
    assert "Sumber data: simulasi (peragaan)." in text


def test_two_quick_clicks_never_reuse_a_seq(engine):
    board = demo_board(engine)
    admin = client_as(engine, board.clock, "tarupala_admin")
    set_source(admin, S1, SIM01, "ir1")
    now = board.clock.now + timedelta(seconds=1)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    results, errors = [], []
    start = threading.Barrier(2)

    def click() -> None:
        try:
            with factory() as session:
                start.wait()
                results.append(
                    sources.inject(
                        session,
                        COOP,
                        point_id=uuid.UUID(S1),
                        kind="catch",
                        count=1,
                        depth_cm=None,
                        now=now,
                        settings=Settings(app_env="dev"),
                    )
                )
        except Exception as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=click) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
    assert len({r.seq for r in results}) == 2
    assert catch_this_week(engine, now)["S1"] == 2


# ---------- refusals ----------


def test_inject_on_a_physical_source_is_409_point_not_simulated(engine):
    board = demo_board(engine)
    admin = client_as(engine, board.clock, "tarupala_admin")
    body = inject(admin, S1, "catch", 409, count=1)
    assert body["code"] == "point_not_simulated"
    body = inject(admin, G1, "water_depth", 409, depth_cm=30)
    assert body["code"] == "point_not_simulated"


def test_sensor_used_by_another_point_is_409(engine):
    board = demo_board(engine)
    admin = client_as(engine, board.clock, "tarupala_admin")
    body = set_source(admin, S1, SIM02, "ir1", 409)  # TRP-SIM-02 ir1 feeds S2
    assert body["code"] == "sensor_in_use"
    set_source(admin, S1, SIM01, "ir1")
    body = set_source(admin, S2, SIM01, "ir1", 409)  # now TRP-SIM-01 ir1 feeds S1
    assert body["code"] == "sensor_in_use"


def test_source_change_is_allowed_outside_demo_mode_but_inject_is_not(engine):
    board = demo_board(engine)
    admin = client_as(engine, board.clock, "tarupala_admin")
    set_demo_mode(engine, False)
    set_source(admin, S1, SIM01, "ir1")
    body = inject(admin, S1, "catch", 403, count=1)
    assert body["code"] == "demo_mode_off"


@pytest.mark.parametrize("role", [r for r in ROLES if r != "tarupala_admin"])
def test_only_tarupala_admin_may_change_sources_or_inject(engine, role):
    board = demo_board(engine)
    client = client_as(engine, board.clock, role)
    assert set_source(client, S1, SIM01, "ir1", 403)["code"] == "forbidden"
    assert inject(client, S1, "catch", 403, count=1)["code"] == "forbidden"


def test_unknown_cooperative_point_or_device(engine):
    board = demo_board(engine)
    admin = client_as(engine, board.clock, "tarupala_admin")
    other = f"/api/v1/cooperatives/{OTHER_COOP_ID}"
    response = admin.post(f"{other}/demo/inject", json={"monitoring_point_id": S1, "kind": "catch", "count": 1})
    assert response.status_code == 404
    response = admin.put(f"{other}/monitoring-points/{S1}/source", json={"device_id": SIM01, "sensor_key": "ir1"})
    assert response.status_code == 404
    unknown = str(uuid.uuid4())
    assert inject(admin, unknown, "catch", 404, count=1)["code"] == "not_found"
    assert set_source(admin, unknown, SIM01, "ir1", 404)["code"] == "not_found"
    body = set_source(admin, S1, unknown, "ir1", 422)
    assert [e["field"] for e in body["errors"]] == ["device_id"]
    anonymous = make_client(engine)
    response = anonymous.post(
        "/api/v1/cooperatives/c0000000-0000-4000-8000-000000000001/demo/inject",
        json={"monitoring_point_id": S1, "kind": "catch", "count": 1},
    )
    assert response.status_code == 401


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"kind": "catch", "count": 0}, "count"),
        ({"kind": "catch", "count": 51}, "count"),
        ({"kind": "rain_tip"}, "count"),
        ({"kind": "water_depth"}, "depth_cm"),
        ({"kind": "water_depth", "depth_cm": 301}, "depth_cm"),
        ({"kind": "flood", "count": 1}, "kind"),
    ],
)
def test_invalid_inject_is_422(engine, body, field):
    board = demo_board(engine)
    admin = client_as(engine, board.clock, "tarupala_admin")
    set_source(admin, S1, SIM01, "ir1")
    response = call(admin, "POST", "/demo/inject", 422, json={"monitoring_point_id": S1, **body})
    assert response["code"] == "validation_error"
    assert field in [e["field"] for e in response["errors"]], response["errors"]


def test_inject_kind_must_match_the_point(engine):
    board = demo_board(engine)
    admin = client_as(engine, board.clock, "tarupala_admin")
    set_source(admin, S1, SIM01, "ir1")
    body = inject(admin, S1, "water_depth", 422, depth_cm=30)
    assert [e["field"] for e in body["errors"]] == ["kind"]


def test_invalid_source_body_is_422(engine):
    board = demo_board(engine)
    admin = client_as(engine, board.clock, "tarupala_admin")
    body = set_source(admin, S1, SIM01, "IR-1", 422)
    assert [e["field"] for e in body["errors"]] == ["sensor_key"]


def test_simulated_messages_are_queued_like_real_ones(engine):
    """Same ingest service: the catch Yellow from simulated input queues its messages in the same transaction."""
    board = demo_board(engine)
    admin = client_as(engine, board.clock, "tarupala_admin")
    set_source(admin, S1, SIM01, "ir1")
    tick(board)
    inject(admin, S1, "catch", count=13)
    (yellow,) = alerts(engine)
    assert yellow.type == AlertType.CATCH_YELLOW
    assert yellow.evidence["simulated_points"] == ["S1", "S2", "S3", "S4"]
    with sessionmaker(bind=engine)() as session:
        queued = list(session.scalars(select(Notification).where(Notification.alert_id == yellow.id)))
    assert len(queued) == 3
    assert {"Sumber data: simulasi (peragaan)." in n.rendered_text for n in queued} == {True}
