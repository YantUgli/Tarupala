"""A05 dashboard reads against a real database: demo end to end vs the contract examples, K46, weekly series,
paging, role matrix, offline simulators, overview timing.

Fields ignored when comparing with contract examples (they depend on generated ids or on the test clock):
`id`, `alert_id`, `opened_at`, `last_triggered_at`, `created_at`, `sent_at`, `status_updated_at`,
`server_time`, `last_reading_at`, `peat.measured_at`, `evidence.readings[].measured_at`.
"""

import time
import uuid
from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import sessionmaker

from app.main import create_app
from app.routers.deps import get_now
from app.senders import PreviewSender
from app.services import evaluation
from app.services.message_queue import process_queue
from tests.alert_helpers import Board, census_row, contract_example, demo_board
from tests.conftest import COOP_ID, OTHER_COOP_ID, FakeClock, T, make_client, sign_in
from tests.contract import assert_matches_contract

BASE = f"/api/v1/cooperatives/{COOP_ID}"
ROLES = ("tarupala_admin", "manager", "ics_officer", "field_officer")
TIME_FIELDS = {"id", "alert_id", "opened_at", "last_triggered_at", "created_at", "sent_at", "status_updated_at"}


def client_as(engine: Engine, clock: FakeClock, role: str) -> TestClient:
    app = create_app()
    app.dependency_overrides[get_now] = clock
    client = make_client(engine, app)
    sign_in(client, role)
    return client


def get(client: TestClient, path: str, **params: Any) -> Any:
    response = client.get(f"{BASE}{path}", params=params)
    assert response.status_code == 200, response.text
    assert_matches_contract(response)
    return response.json()


def without(item: dict[str, Any], fields: set[str] = TIME_FIELDS) -> dict[str, Any]:
    return {k: v for k, v in item.items() if k not in fields}


def send_queue(engine: Engine, board: Board) -> None:
    with sessionmaker(bind=engine)() as session:
        process_queue(session, PreviewSender(), board.clock.now)


def step2(engine: Engine) -> Board:
    """Reset at T, TRP-D01 baseline + 13 objects in S1 (demo step 2), messages sent by the preview sender."""
    board = demo_board(engine)
    board.baseline()
    board.drop(13)
    send_queue(engine, board)
    return board


def step3_census(engine: Engine, board: Board) -> None:
    survey = contract_example("CensusSurveyDemo")
    board.clock.advance(timedelta(seconds=1))
    with sessionmaker(bind=engine)() as session, session.begin():
        session.add(census_row(survey_id=uuid.UUID(survey["id"]), palms_attacked=6, now=board.clock.now))
        session.flush()
        evaluation.on_census_stored(session, survey_id=uuid.UUID(survey["id"]), now=board.clock.now)


def card(overview: dict[str, Any], code: str) -> dict[str, Any]:
    return next(p for p in overview["points"] if p["code"] == code)


# ---------- end to end of the demo ----------


def test_demo_end_to_end_overview_and_alert_details_equal_the_contract(engine):
    board = step2(engine)
    manager = client_as(engine, board.clock, "manager")
    example = contract_example("OverviewDemo")

    ov = get(manager, "/overview")
    assert ov["cooperative"] == example["cooperative"]
    assert ov["demo_mode"] is True
    assert ov["catch"] == example["catch"]  # 10.25, 4 sentinels, none offline
    for code in ("S1", "S2", "S3", "S4"):
        expected = card(example, code)
        assert without(card(ov, code), {"last_reading_at"}) == without(expected, {"last_reading_at"}), code
    assert card(ov, "S1")["last_reading_at"] is not None
    # The fixture keeps one open info notice (high_risk_period B3) that OverviewDemo leaves out (proposal §1).
    assert ov["open_alerts"]["count_by_level"] == {"red": 0, "yellow": 1, "info": 1}
    catch_item, notice = ov["open_alerts"]["items"]
    assert (notice["type"], notice["level"]) == ("high_risk_period", "info")
    assert without(catch_item) == without(contract_example("AlertSummaryCatchYellow"))
    preview = contract_example("NotificationCatchYellow")
    assert len(ov["latest_notifications"]) == 5
    assert without(ov["latest_notifications"][0]) == without(preview)  # Pengurus first, status sent (preview)
    assert {n["alert_id"] for n in ov["latest_notifications"][:3]} == {catch_item["id"]}

    # Step 3 (census B3 through on_census_stored) and step 5 (G1 36 then 37 cm).
    step3_census(engine, board)
    board.depth(36)
    board.depth(37)
    send_queue(engine, board)
    ov = get(manager, "/overview")
    assert ov["open_alerts"]["count_by_level"] == example["open_alerts"]["count_by_level"]  # 1.0.4: info 1
    items = ov["open_alerts"]["items"]
    assert [i["type"] for i in items] == ["census_red", "peat_water_low", "catch_yellow", "high_risk_period"]
    assert [without(i) for i in items] == [without(i) for i in example["open_alerts"]["items"]]
    assert items[3]["id"] == example["open_alerts"]["items"][3]["id"]  # fixture notice a...00f2 keeps its id
    # 1.0.4: the five latest messages are the 3 peat yellow ones, then census red (Pengurus, ICS).
    latest = ov["latest_notifications"]
    assert [without(n) for n in latest] == [without(n) for n in example["latest_notifications"]]
    assert {n["alert_id"] for n in latest[:3]} == {items[1]["id"]}
    assert {n["alert_id"] for n in latest[3:]} == {items[0]["id"]}
    items = items[:3]  # Red -> Yellow -> Yellow, then the fixture notice
    g1 = card(ov, "G1")
    assert g1["peat"]["depth_cm"] == 37.0 and g1["peat"]["zone"] == "near_limit"
    assert (g1["is_simulated"], g1["is_offline"]) == (False, False)

    detail_fields = TIME_FIELDS | {"evidence", "latest_evidence", "notifications"}
    for item, name in zip(
        items, ("AlertDetailCensusRed", "AlertDetailPeatYellow", "AlertDetailCatchYellow"), strict=True
    ):
        detail = get(manager, f"/alerts/{item['id']}")
        expected = contract_example(name)
        assert without(detail, detail_fields) == without(expected, detail_fields), name
        assert len(detail["notifications"]) == 3
        assert without(detail["notifications"][0]) == without(expected["notifications"][0]), name
        if name == "AlertDetailPeatYellow":
            strip = lambda e: {**e, "readings": [r["depth_cm"] for r in e["readings"]]}  # noqa: E731
            assert strip(detail["evidence"]) == strip(expected["evidence"])
        else:
            assert detail["evidence"] == expected["evidence"]
            # A04 proposal §2: latest_evidence keeps `points`; the example is a subset of it.
            assert expected["latest_evidence"].items() <= detail["latest_evidence"].items()


# ---------- K46 ----------


@pytest.mark.parametrize("role", ROLES)
def test_k46_field_officer_never_gets_message_text(engine, role):
    board = step2(engine)
    client = client_as(engine, board.clock, role)
    ov = get(client, "/overview")
    alert_id = ov["open_alerts"]["items"][0]["id"]  # the catch Yellow
    detail = get(client, f"/alerts/{alert_id}")
    if role == "field_officer":
        assert ov["latest_notifications"] == []
        assert detail["notifications"] == []
    else:
        assert len(ov["latest_notifications"]) == 5
        assert len(detail["notifications"]) == 3
    for body in (ov, detail):
        assert "+62" not in str(body)  # no phone number in any read


def test_responses_never_contain_phone_numbers(engine):
    board = step2(engine)
    admin = client_as(engine, board.clock, "tarupala_admin")
    for path in ("/overview", "/notifications", "/alerts"):
        response = admin.get(f"{BASE}{path}")
        assert response.status_code == 200
        assert "+62" not in response.text
        assert "phone" not in response.text


# ---------- weekly series ----------


def test_catch_weekly_series_nine_weeks_after_step2(engine):
    board = step2(engine)
    series = get(client_as(engine, board.clock, "field_officer"), "/series/catch-weekly", weeks=9)
    assert series["average"] == [1.5, 2.0, 3.0, 4.0, 4.0, 6.0, 5.5, 12.5, 10.25]
    assert series["weeks"][-3:] == ["2026-W49", "2026-W50", "2026-W51"]
    example = contract_example_series()
    assert series["threshold"] == example["threshold"]
    for got, expected in zip(series["sentinels"], example["sentinels"], strict=True):
        assert got["code"] == expected["code"]
        assert got["monitoring_point_id"] == expected["monitoring_point_id"]
        assert got["is_simulated"] == expected["is_simulated"]
        assert got["values"][-3:] == expected["values"]


def contract_example_series() -> dict[str, Any]:
    from tests.contract import contract

    path = contract()["paths"]["/cooperatives/{cooperative_id}/series/catch-weekly"]
    return path["get"]["responses"]["200"]["content"]["application/json"]["example"]


def test_catch_weekly_series_default_and_bounds(engine):
    board = step2(engine)
    client = client_as(engine, board.clock, "manager")
    series = get(client, "/series/catch-weekly")
    assert len(series["weeks"]) == len(series["average"]) == 12
    assert all(len(s["values"]) == 12 for s in series["sentinels"])
    assert series["average"][0] is None  # before the fixture history: no data
    assert get(client, "/series/catch-weekly", weeks=52)["weeks"][-1] == "2026-W51"
    for bad in (0, 53):
        response = client.get(f"{BASE}/series/catch-weekly", params={"weeks": bad})
        assert response.status_code == 422
        assert response.json()["code"] == "validation_error"


BAD_QUERIES = [
    ("/series/catch-weekly", {"weeks": "abc"}, "weeks"),
    ("/series/catch-weekly", {"weeks": 0}, "weeks"),
    ("/alerts", {"status": "closed"}, "status"),
    ("/alerts", {"level": "orange"}, "level"),
    ("/alerts", {"type": "flood"}, "type"),
    ("/alerts", {"limit": 0}, "limit"),
    ("/alerts", {"limit": 101}, "limit"),
    ("/alerts", {"before": "yesterday"}, "before"),
    ("/notifications", {"status": "lost"}, "status"),
    ("/notifications", {"alert_id": "not-a-uuid"}, "alert_id"),
    ("/notifications", {"limit": "many"}, "limit"),
    ("/notifications", {"before": "2026-13-01"}, "before"),
]


@pytest.mark.parametrize(("path", "params", "field"), BAD_QUERIES)
def test_invalid_query_parameters_are_422_validation_error(engine, path, params, field):
    """K49: getCatchWeeklySeries, listAlerts and listNotifications answer 422 for a bad query parameter."""
    demo_board(engine)
    client = client_as(engine, FakeClock(T), "manager")
    response = client.get(f"{BASE}{path}", params=params)
    assert response.status_code == 422, response.text
    body = response.json()
    assert body["code"] == "validation_error"
    assert any(field in e["field"] for e in body["errors"]), body["errors"]
    assert_matches_contract(response)


# ---------- lists: filters, order, paging ----------


def test_list_alerts_filters_order_and_paging(engine):
    board = step2(engine)
    step3_census(engine, board)
    board.depth(36)
    board.depth(37)
    client = client_as(engine, board.clock, "ics_officer")

    everything = get(client, "/alerts")
    assert everything["next_before"] is None
    opened = [i["opened_at"] for i in everything["items"]]
    assert opened == sorted(opened, reverse=True)  # newest first
    assert len(everything["items"]) == 5  # 3 new + 2 fixture history (resolved)

    open_only = get(client, "/alerts", status=["open", "acknowledged"])
    assert [i["type"] for i in open_only["items"]] == [
        "peat_water_low", "census_red", "catch_yellow", "high_risk_period"
    ]  # fmt: skip
    assert [i["type"] for i in get(client, "/alerts", status="resolved")["items"]] == [
        i["type"] for i in everything["items"] if i["status"] == "resolved"
    ]
    assert {i["level"] for i in get(client, "/alerts", level="red")["items"]} == {"red"}
    assert [i["type"] for i in get(client, "/alerts", type=["census_red", "catch_yellow"], status="open")["items"]] == [
        "census_red",
        "catch_yellow",
    ]

    seen, before = [], None
    while True:
        params: dict[str, Any] = {"limit": 2}
        if before:
            params["before"] = before
        page = get(client, "/alerts", **params)
        seen += [i["id"] for i in page["items"]]
        before = page["next_before"]
        if before is None:
            break
    assert seen == [i["id"] for i in everything["items"]]


def test_list_notifications_paging_never_splits_one_second(engine):
    """Three messages of one alert share a second: a page of 2 must not lose the third one."""
    board = step2(engine)
    client = client_as(engine, board.clock, "manager")
    everything = get(client, "/notifications", limit=100)
    assert len(everything["items"]) == 3 + len(contract_fixture_notifications())
    assert everything["next_before"] is None

    seen, before = [], None
    for _ in range(20):
        params: dict[str, Any] = {"limit": 2}
        if before:
            params["before"] = before
        page = get(client, "/notifications", **params)
        seen += [n["id"] for n in page["items"]]
        before = page["next_before"]
        if before is None:
            break
    assert sorted(seen) == sorted(n["id"] for n in everything["items"])
    assert len(seen) == len(set(seen))

    catch_alert = everything["items"][0]["alert_id"]
    by_alert = get(client, "/notifications", alert_id=catch_alert)["items"]
    assert len(by_alert) == 3 and {n["alert_id"] for n in by_alert} == {catch_alert}
    assert [n["recipient"]["role_label"] for n in by_alert] == ["Pengurus", "ICS", "Pendamping"]
    assert get(client, "/notifications", status="queued")["items"] == []
    assert get(client, "/notifications", alert_id=str(uuid.uuid4()))["items"] == []


def contract_fixture_notifications() -> list[dict[str, Any]]:
    from app.spec import load_demo_fixture

    return load_demo_fixture()["notifications"]


# ---------- access matrix (K47) ----------

READS = {
    "getOverview": "/overview",
    "getCatchWeeklySeries": "/series/catch-weekly",
    "listAlerts": "/alerts",
    "listNotifications": "/notifications",
}


@pytest.mark.parametrize("role", ROLES)
def test_role_matrix_follows_x_roles(engine, role):
    from app.spec import operation_roles

    board = step2(engine)
    client = client_as(engine, board.clock, role)
    for op, path in READS.items():
        response = client.get(f"{BASE}{path}")
        assert_matches_contract(response, operation_id=op)
        assert response.status_code == (200 if role in operation_roles()[op] else 403), (op, response.text)
        other = client.get(f"/api/v1/cooperatives/{OTHER_COOP_ID}{path}")
        assert_matches_contract(other)
        assert other.status_code == (404 if role == "tarupala_admin" and role in operation_roles()[op] else 403)


def test_without_session_401_and_unknown_alert_404(engine):
    board = step2(engine)
    anonymous = make_client(engine)
    for path in (*READS.values(), f"/alerts/{uuid.uuid4()}"):
        response = anonymous.get(f"{BASE}{path}")
        assert response.status_code == 401
        assert_matches_contract(response)
    manager = client_as(engine, board.clock, "manager")
    for alert_id in (str(uuid.uuid4()), "not-a-uuid"):
        response = manager.get(f"{BASE}/alerts/{alert_id}")
        assert response.status_code == 404
        assert response.json()["code"] == "not_found"
        assert_matches_contract(response)


# ---------- offline ----------


def test_simulators_silent_over_30_seconds_are_offline_in_demo_mode(engine):
    board = step2(engine)  # simulators last seen at T (reset); the board keeps sending
    board.clock.now = T + timedelta(seconds=31)
    board.drop(1)  # TRP-D01 stays online
    ov = get(client_as(engine, board.clock, "manager"), "/overview")
    for code in ("S2", "S3", "S4"):
        assert card(ov, code)["is_offline"] is True
        assert card(ov, code)["is_simulated"] is True
    assert card(ov, "S1")["is_offline"] is False
    assert ov["catch"]["offline_points"] == ["S2", "S3", "S4"]
    assert ov["catch"]["sentinels_counted"] == 1
    assert ov["catch"]["avg_per_trap"] == 14.0  # only S1 is counted (04 §3c)


# ---------- cost of the 3-second poll ----------


def test_overview_is_cheap_enough_for_polling(engine):
    board = step2(engine)
    client = client_as(engine, board.clock, "manager")
    get(client, "/overview")  # warm up
    started = time.perf_counter()
    for _ in range(10):
        get(client, "/overview")
    per_call_ms = (time.perf_counter() - started) * 100
    print(f"getOverview: {per_call_ms:.1f} ms per call")
    assert per_call_ms < 300
