"""A06 submitCensusSurvey: demo survey vs the contract, idempotent resend (CR-07, K49), conflicts, validation."""

from datetime import timedelta

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from app.models import CensusSurvey
from tests.a06_helpers import BASE, ROLES, call, census_request, client_as, new_id
from tests.alert_helpers import alerts, contract_example, demo_board, notifications, stable_alert, stable_example
from tests.conftest import OTHER_COOP_ID, T, make_client
from tests.contract import assert_matches_contract

PATH = "/census-surveys"


def surveys_with_id(engine, survey_id: str) -> int:
    with sessionmaker(bind=engine)() as session:
        return session.scalar(select(func.count()).select_from(CensusSurvey).where(CensusSurvey.id == survey_id))


def post(client, body, expected):
    return call(client, "POST", PATH, expected, json=body)


def test_demo_survey_equals_the_contract_and_raises_red(engine):
    board = demo_board(engine)
    board.clock.now = T + timedelta(minutes=19, seconds=2)  # received_at 02:14:02Z of CensusSurveyDemo
    officer = client_as(engine, board.clock, "field_officer")

    created = post(officer, census_request(), 201)
    assert created == contract_example("CensusSurveyDemo")

    (red,) = alerts(engine)
    example = contract_example("AlertDetailCensusRed")
    assert stable_alert(red) == stable_example(example)
    assert red.evidence == example["evidence"]
    assert len(notifications(engine, red.id)) == 3  # queued in the same transaction as the survey


def test_resend_same_content_is_200_without_running_the_rule_again(engine):
    board = demo_board(engine)
    officer = client_as(engine, board.clock, "field_officer")
    first = post(officer, census_request(), 201)

    board.clock.advance(timedelta(minutes=5))  # resent later from the phone queue (CR-07)
    again = post(officer, census_request(), 200)
    assert again == first  # the stored survey, received_at of the first submission

    (red,) = alerts(engine)
    assert (red.level.value, red.trigger_count) == ("red", 1)
    assert len(notifications(engine, red.id)) == 3
    assert surveys_with_id(engine, first["id"]) == 1


def test_resend_with_other_content_is_409_census_id_conflict(engine):
    board = demo_board(engine)
    officer = client_as(engine, board.clock, "field_officer")
    post(officer, census_request(), 201)
    for change in (
        {"palms_attacked": 7},
        {"notes": None},
        {"area_observed_ha": 2},
        {"surveyed_at": "2026-12-15"},
        {"client_created_at": "2026-12-16T02:14:01Z"},
        {"block_id": "b0000000-0000-4000-8000-000000000005"},
    ):
        body = post(officer, {**census_request(), **change}, 409)
        assert body["code"] == "census_id_conflict", change
    (red,) = alerts(engine)
    assert red.trigger_count == 1


def test_same_instant_in_another_offset_is_the_same_content(engine):
    board = demo_board(engine)
    officer = client_as(engine, board.clock, "field_officer")
    post(officer, census_request(), 201)
    post(officer, {**census_request(), "client_created_at": "2026-12-16T09:14:00+07:00", "area_observed_ha": 1.0}, 200)


def test_derived_values_and_surveyor_from_the_session(engine):
    board = demo_board(engine)
    manager = client_as(engine, board.clock, "manager")
    body = {
        **census_request(),
        "id": new_id(),
        "palms_observed": 120,
        "palms_attacked": 3,
        "area_observed_ha": 1.5,
        "fronds_observed": 400,
        "fronds_damaged": 18,
        "notes": None,
    }
    stored = post(manager, body, 201)
    assert stored["damaged_frond_pct"] == 4.5
    assert stored["attacked_palms_per_ha"] == 2.0
    assert stored["surveyor"]["name"] == "Pengurus Contoh"
    assert alerts(engine) == []  # 4.5 % and 2.0/ha are under both thresholds (CR-03 style)


@pytest.mark.parametrize(
    ("change", "field"),
    [
        ({"palms_attacked": 137}, "palms_attacked"),
        ({"fronds_observed": 10, "fronds_damaged": 11}, "fronds_damaged"),
        ({"block_id": "b0000000-0000-4000-8000-0000000000ff"}, "block_id"),
        ({"area_observed_ha": 0}, "area_observed_ha"),
        ({"palms_observed": -1}, "palms_observed"),
        ({"client_created_at": "2026-12-16T02:14:00"}, "client_created_at"),
        ({"surveyed_at": "16-12-2026"}, "surveyed_at"),
        ({"notes": "x" * 2001}, "notes"),
    ],
)
def test_invalid_survey_is_422_naming_the_field(engine, change, field):
    board = demo_board(engine)
    officer = client_as(engine, board.clock, "field_officer")
    body = post(officer, {**census_request(), "id": new_id(), **change}, 422)
    assert body["code"] == "validation_error"
    assert field in [e["field"] for e in body["errors"]], body["errors"]
    assert alerts(engine) == []


@pytest.mark.parametrize("role", ROLES)
def test_every_role_may_submit(engine, role):
    board = demo_board(engine)
    post(client_as(engine, board.clock, role), {**census_request(), "id": new_id()}, 201)


def test_without_session_401_and_other_cooperative_403(engine):
    board = demo_board(engine)
    response = make_client(engine).post(f"{BASE}{PATH}", json=census_request())
    assert response.status_code == 401
    assert_matches_contract(response)
    officer = client_as(engine, board.clock, "field_officer")
    response = officer.post(f"/api/v1/cooperatives/{OTHER_COOP_ID}{PATH}", json=census_request())
    assert response.status_code == 403
    assert_matches_contract(response)
