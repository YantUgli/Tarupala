"""A11: getRainDailySeries, getPeatDepthSeries, listCensusSurveys against a real database and the contract."""

import time
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy.orm import sessionmaker

from app.models.enums import ReadingKind
from tests.a06_helpers import BASE, G1, H1, ROLES, S1, call, census_request, client_as, new_id
from tests.a11_helpers import (
    LIVE_G1_SENSOR,
    LIVE_H1_SENSOR,
    OTHER_BLOCK,
    OTHER_PEAT,
    SIM_G1_SENSOR,
    SIM_H1_SENSOR,
    add_bulk_depths,
    add_readings,
    clear_readings,
    drop_other_cooperative,
    other_cooperative,
)
from tests.alert_helpers import B3, B5, census_row, demo_board
from tests.conftest import T
from tests.contract import assert_matches_contract

RAIN = "/series/rain-daily"
PEAT = "/series/peat-depth"
NOW = T.astimezone(UTC)  # 16 Dec 2026 01:55Z = 08:55 WIB


def jkt(day: int, hour: int, minute: int, second: int = 0) -> datetime:
    """A wall-clock time in WIB on `day` Dec 2026, as UTC."""
    return (datetime(2026, 12, day, hour, minute, second) - timedelta(hours=7)).replace(tzinfo=UTC)


def rain(client, **params) -> dict[str, Any]:
    return call(client, "GET", RAIN, 200, params=params)


def raw_422(client, path: str, **params) -> dict[str, Any]:
    """422 of an operation whose contract has no 422 yet (proposal 2026-12-14-a11): status and problem body only."""
    response = client.get(f"{BASE}{path}", params=params)
    assert response.status_code == 422, response.text
    assert response.headers["content-type"].startswith("application/problem+json")
    return response.json()


def gauge(series: dict[str, Any], code: str = "H1") -> dict[str, Any]:
    return next(g for g in series["gauges"] if g["code"] == code)


@pytest.fixture
def other_coop(engine):
    other_cooperative(engine)
    yield
    drop_other_cooperative(engine)


@pytest.fixture
def admin(engine):
    board = demo_board(engine)
    return client_as(engine, board.clock, "manager")


# ---------- getRainDailySeries ----------


def test_rain_days_end_today_in_wib_and_match_the_demo_history(admin):
    series = rain(admin, days=15)
    assert len(series["days"]) == 15
    assert series["days"][-1] == "2026-12-16"
    assert series["days"] == sorted(series["days"])
    h1 = gauge(series)
    assert [g["code"] for g in series["gauges"]] == ["H1"]
    assert h1["monitoring_point_id"] == H1
    assert len(h1["values_mm"]) == 15
    assert h1["values_mm"][-2] == 2.4  # yesterday, fixture history
    assert h1["values_mm"][-3] == 0.0  # 2 days ago: a reading without tips is 0.0, not null
    assert h1["values_mm"][-1] is None  # today: no reading of H1 yet
    assert h1["is_simulated"] is True  # the history comes from TRP-SIM-01


def test_rain_day_boundary_is_midnight_wib(engine, admin):
    add_readings(engine, H1, LIVE_H1_SENSOR, ReadingKind.RAIN_MM, [(jkt(15, 23, 59), 1.0), (jkt(16, 0, 1), 0.4)])
    series = rain(admin, days=2)
    assert series["days"] == ["2026-12-15", "2026-12-16"]
    assert gauge(series)["values_mm"] == [3.4, 0.4]  # 2.4 from the fixture + 1.0 on the 15th; 0.4 on the 16th
    overview = call(admin, "GET", "/overview", 200)
    today = next(p for p in overview["points"] if p["code"] == "H1")["rain"]["today_mm"]
    assert today == gauge(series)["values_mm"][-1]


def test_rain_null_means_no_reading_and_zero_means_no_tips(engine, admin):
    assert gauge(rain(admin, days=1))["values_mm"] == [None]
    add_readings(engine, H1, LIVE_H1_SENSOR, ReadingKind.RAIN_MM, [(jkt(16, 8, 0), 0.0)])
    assert gauge(rain(admin, days=1))["values_mm"] == [0.0]


def test_rain_is_simulated_for_physical_simulated_and_mixed_ranges(engine, admin):
    assert gauge(rain(admin, days=1))["is_simulated"] is False  # nothing today
    add_readings(engine, H1, LIVE_H1_SENSOR, ReadingKind.RAIN_MM, [(jkt(16, 8, 0), 0.2)])
    assert gauge(rain(admin, days=1))["is_simulated"] is False  # physical H1 only
    assert gauge(rain(admin, days=3))["is_simulated"] is True  # mixed: simulated history + physical today
    add_readings(engine, H1, SIM_H1_SENSOR, ReadingKind.RAIN_MM, [(jkt(16, 8, 30), 1.0)])
    simulated_today = rain(admin, days=1)
    assert gauge(simulated_today)["is_simulated"] is True
    assert gauge(simulated_today)["values_mm"] == [1.2]


@pytest.mark.parametrize("days", [1, 366])
def test_rain_days_bounds(admin, days):
    series = rain(admin, days=days)
    assert len(series["days"]) == days
    assert len(gauge(series)["values_mm"]) == days
    assert series["days"][-1] == "2026-12-16"


def test_rain_default_is_30_days_and_invalid_days_is_422(admin):
    assert len(rain(admin)["days"]) == 30
    for bad in (0, 367, "x"):
        problem = raw_422(admin, RAIN, days=bad)
        assert problem["code"] == "validation_error"


# ---------- getPeatDepthSeries ----------


def peat(client, expected: int = 200, **params) -> dict[str, Any]:
    return call(client, "GET", PEAT, expected, params={"monitoring_point_id": G1, **params})


def test_peat_readings_are_ascending_with_the_rule_lines(engine, admin):
    clear_readings(engine, G1, ReadingKind.WATER_DEPTH_CM)
    add_readings(
        engine,
        G1,
        LIVE_G1_SENSOR,
        ReadingKind.WATER_DEPTH_CM,
        [(NOW - timedelta(minutes=10), 37.0), (NOW - timedelta(minutes=30), 30.5), (NOW - timedelta(minutes=20), 36.0)],
    )
    series = peat(admin)
    assert (series["code"], series["max_depth_cm"], series["warning_line_cm"]) == ("G1", 40, 35)
    assert [r["depth_cm"] for r in series["readings"]] == [30.5, 36.0, 37.0]
    times = [r["measured_at"] for r in series["readings"]]
    assert times == sorted(times)
    assert series["is_simulated"] is False


def test_peat_only_covers_the_last_hours(engine, admin):
    clear_readings(engine, G1, ReadingKind.WATER_DEPTH_CM)
    add_readings(
        engine,
        G1,
        LIVE_G1_SENSOR,
        ReadingKind.WATER_DEPTH_CM,
        [(NOW - timedelta(hours=5), 31.0), (NOW - timedelta(minutes=30), 32.0)],
    )
    assert [r["depth_cm"] for r in peat(admin, hours=1)["readings"]] == [32.0]
    assert [r["depth_cm"] for r in peat(admin, hours=6)["readings"]] == [31.0, 32.0]


def test_peat_up_to_500_readings_are_not_thinned(engine, admin):
    clear_readings(engine, G1, ReadingKind.WATER_DEPTH_CM)
    add_bulk_depths(
        engine, LIVE_G1_SENSOR, NOW - timedelta(hours=1), NOW - timedelta(hours=1) + timedelta(seconds=500 * 7), 7, 30
    )
    assert len(peat(admin, hours=2)["readings"]) == 500


def test_peat_thinning_keeps_the_deepest_reading_of_each_bucket(engine, admin):
    clear_readings(engine, G1, ReadingKind.WATER_DEPTH_CM)
    start = NOW - timedelta(hours=48)
    count = add_bulk_depths(engine, LIVE_G1_SENSOR, start, NOW, 30, 30)  # 5760 readings
    assert count > 500
    peak_at = NOW - timedelta(hours=17, minutes=3, seconds=7)
    add_readings(engine, G1, LIVE_G1_SENSOR, ReadingKind.WATER_DEPTH_CM, [(peak_at, 42.0)])
    series = peat(admin, hours=48)
    readings = series["readings"]
    assert 400 < len(readings) <= 500
    peak = [r for r in readings if r["depth_cm"] == 42.0]
    assert len(peak) == 1
    assert peak[0]["measured_at"] == peak_at.strftime("%Y-%m-%dT%H:%M:%SZ")
    times = [r["measured_at"] for r in readings]
    assert times == sorted(times)
    assert len(set(times)) == len(times)


def test_peat_is_simulated_when_any_reading_of_the_range_is_from_a_simulated_device(engine, admin):
    clear_readings(engine, G1, ReadingKind.WATER_DEPTH_CM)
    add_readings(engine, G1, LIVE_G1_SENSOR, ReadingKind.WATER_DEPTH_CM, [(NOW - timedelta(hours=3), 30.0)])
    assert peat(admin)["is_simulated"] is False
    add_readings(engine, G1, SIM_G1_SENSOR, ReadingKind.WATER_DEPTH_CM, [(NOW - timedelta(hours=60), 29.0)])
    assert peat(admin, hours=48)["is_simulated"] is False  # the simulated reading is outside the range
    assert peat(admin, hours=72)["is_simulated"] is True  # mixed range
    add_readings(engine, G1, SIM_G1_SENSOR, ReadingKind.WATER_DEPTH_CM, [(NOW - timedelta(hours=2), 36.0)])
    assert peat(admin)["is_simulated"] is True


def test_peat_unknown_point_and_other_cooperative_are_404(admin, other_coop):
    for point in (str(OTHER_PEAT), new_id()):
        problem = call(admin, "GET", PEAT, 404, params={"monitoring_point_id": point})
        assert problem["code"] == "not_found"


def test_peat_sentinel_point_is_422_on_monitoring_point_id(admin):
    problem = call(admin, "GET", PEAT, 422, params={"monitoring_point_id": S1})
    assert problem["code"] == "validation_error"
    assert problem["errors"][0]["field"] == "monitoring_point_id"


@pytest.mark.parametrize("params", [{}, {"hours": 0}, {"hours": 721}, {"monitoring_point_id": "x"}])
def test_peat_invalid_query_is_422(admin, params):
    problem = call(
        admin,
        "GET",
        PEAT,
        422,
        params={"monitoring_point_id": G1, **params} if "monitoring_point_id" not in params and params else params,
    )
    assert problem["code"] == "validation_error"


def test_peat_720_hours_of_5_second_readings_answer_under_a_second(engine, admin):
    """720 h at one reading per 5 s is 518,400 rows (the ticket's full size; no need to reduce the interval)."""
    clear_readings(engine, G1, ReadingKind.WATER_DEPTH_CM)
    count = add_bulk_depths(engine, LIVE_G1_SENSOR, NOW - timedelta(hours=720), NOW, 5, 30)
    assert count == 518_400
    add_readings(engine, G1, LIVE_G1_SENSOR, ReadingKind.WATER_DEPTH_CM, [(NOW - timedelta(days=9, minutes=1), 41.0)])
    peat(admin, hours=720)  # warm up the connection and plan
    started = time.perf_counter()
    series = peat(admin, hours=720)
    elapsed = time.perf_counter() - started
    assert len(series["readings"]) <= 500
    assert 41.0 in [r["depth_cm"] for r in series["readings"]]
    assert elapsed < 1.0, f"{elapsed:.2f}s"
    clear_readings(engine, G1, ReadingKind.WATER_DEPTH_CM)


# ---------- listCensusSurveys ----------

SURVEYS = "/census-surveys"


def add_surveys(engine, rows: list[tuple[str, uuid.UUID, datetime, int]]) -> None:
    """(id, block, received_at, fronds_observed) -> survey rows."""
    with sessionmaker(bind=engine)() as session, session.begin():
        session.add_all(
            census_row(survey_id=uuid.UUID(sid), block_id=block, now=at, fronds_observed=fronds)
            for sid, block, at, fronds in rows
        )


def listing(client, expected: int = 200, **params) -> dict[str, Any]:
    return call(client, "GET", SURVEYS, expected, params=params)


def test_surveys_are_newest_received_first_and_page_per_second(engine, admin):
    base = NOW + timedelta(days=1)
    ids = [f"e0000000-0000-4000-8000-0000000a11{n:02d}" for n in range(5)]
    add_surveys(
        engine,
        [
            (ids[0], B3, base + timedelta(seconds=10), 100),
            (ids[1], B5, base + timedelta(seconds=20), 100),
            (ids[2], B3, base + timedelta(seconds=30, milliseconds=100), 100),  # same second as ids[3]
            (ids[3], B5, base + timedelta(seconds=30, milliseconds=900), 100),
            (ids[4], B3, base + timedelta(seconds=40), 0),
        ],
    )
    first = listing(admin, limit=2)
    assert [i["id"] for i in first["items"]] == [ids[4]]  # the second 30 is moved to the next page whole
    assert first["next_before"] is not None
    second = listing(admin, limit=2, before=first["next_before"])
    assert {i["id"] for i in second["items"]} == {ids[2], ids[3]}  # both rows of that second, in order
    assert [i["id"] for i in second["items"]] == sorted([ids[2], ids[3]], reverse=True)
    rest = listing(admin, limit=50, before=second["next_before"])
    assert rest["next_before"] is None
    assert [i["id"] for i in rest["items"]][:2] == [ids[1], ids[0]]
    everything = listing(admin, limit=100)["items"]
    received = [i["received_at"] for i in everything]
    assert received == sorted(received, reverse=True)


def test_surveys_block_filter_and_null_damaged_pct(engine, admin):
    base = NOW + timedelta(days=2)
    add_surveys(
        engine,
        [
            ("e0000000-0000-4000-8000-0000000a1201", B3, base, 0),
            ("e0000000-0000-4000-8000-0000000a1202", B5, base + timedelta(seconds=5), 200),
        ],
    )
    only_b5 = listing(admin, block_id=str(B5))["items"]
    assert only_b5 and {i["block_code"] for i in only_b5} == {only_b5[0]["block_code"]}
    assert all(i["block_id"] == str(B5) for i in only_b5)
    b3 = listing(admin, block_id=str(B3))["items"]
    zero = next(i for i in b3 if i["id"].endswith("a1201"))
    assert zero["damaged_frond_pct"] is None
    assert zero["attacked_palms_per_ha"] == 6.0
    assert zero["surveyor"]["name"]


def test_surveys_block_of_another_cooperative_is_422_on_block_id(admin, other_coop):
    for block in (str(OTHER_BLOCK), new_id()):
        problem = raw_422(admin, SURVEYS, block_id=block)
        assert problem["code"] == "validation_error"
        assert problem["errors"][0]["field"] == "block_id"


def test_survey_listing_equals_the_submit_response_and_the_fixture_history(engine):
    board = demo_board(engine)
    officer = client_as(engine, board.clock, "field_officer")
    board.clock.now = T + timedelta(minutes=19, seconds=2)
    created = call(officer, "POST", SURVEYS, 201, json=census_request())
    page = listing(officer)
    assert page["items"][0] == created  # newest first, same numbers as the submit response
    assert len(page["items"]) > 1  # the fixture history is visible to the field officer too


@pytest.mark.parametrize("role", ROLES)
def test_role_matrix_of_the_three_reads(engine, role):
    board = demo_board(engine)
    client = client_as(engine, board.clock, role)
    peat(client)
    rain(client)
    listing(client)


def test_without_a_session_the_three_reads_are_401(engine):
    from tests.conftest import make_client

    client = make_client(engine)
    for path, params in ((RAIN, {}), (PEAT, {"monitoring_point_id": G1}), (SURVEYS, {})):
        response = client.get(f"/api/v1/cooperatives/c0000000-0000-4000-8000-000000000001{path}", params=params)
        assert response.status_code == 401
        assert_matches_contract(response)
