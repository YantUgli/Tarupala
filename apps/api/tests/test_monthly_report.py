"""A06 getMonthlyReportData: demo steps 2–5 through the API, then the report equals MonthlyReportDemo.

Fields ignored when comparing with the contract example: `id`, `opened_at` and `last_triggered_at` of the three
alerts made by the demo steps (generated ids, test clock). Everything else, fixture records included, is equal.
"""

from datetime import datetime, timedelta

import pytest
from sqlalchemy.orm import sessionmaker

from app.senders import PreviewSender
from app.services.message_queue import process_queue
from tests.a06_helpers import ROLES, call, census_request, client_as, set_demo_mode
from tests.alert_helpers import contract_example, demo_board
from tests.conftest import OTHER_COOP_ID, T

LIVE_FIELDS = {"id", "opened_at", "last_triggered_at"}
FIXTURE_ALERTS = {"a0000000-0000-4000-8000-0000000000f1"}


def report(client, period: str, expected: int = 200):
    return call(client, "GET", f"/reports/monthly/{period}", expected)


def demo_steps(engine):
    """Reset at T -> TRP-D01 baseline + 13 objects -> census B3 6/1 ha -> button 5x (1 mm) -> G1 36 and 37 cm.

    MonthlyReportDemo counts step 4 too: its rain_total_mm 58.6 = fixture month 57.6 + 1.0 mm from the button.
    """
    board = demo_board(engine)
    board.baseline()
    board.drop(13)
    board.clock.now = T + timedelta(minutes=19, seconds=2)
    call(client_as(engine, board.clock, "field_officer"), "POST", "/census-surveys", 201, json=census_request())
    board.post([{"sensor": "btn1", "kind": "rain_tips_total", "value": 40}])  # baseline of the live mapping
    for tips in range(41, 46):
        board.post([{"sensor": "btn1", "kind": "rain_tips_total", "value": tips}])
    board.depth(36)
    board.depth(37)
    with sessionmaker(bind=engine)() as session:
        process_queue(session, PreviewSender(), board.clock.now)
    return board


def stable(alert):
    if alert["id"] in FIXTURE_ALERTS:
        return alert
    return {k: v for k, v in alert.items() if k not in LIVE_FIELDS}


def test_demo_report_equals_the_contract(engine):
    board = demo_steps(engine)
    example = contract_example("MonthlyReportDemo")
    board.clock.now = datetime.fromisoformat(example["generated_at"])  # 02:25:00Z, after step 5
    data = report(client_as(engine, board.clock, "manager"), "2026-12")

    assert [stable(a) for a in data["alerts"]] == [stable(a) for a in example["alerts"]]
    for key in example:
        if key != "alerts":
            assert data[key] == example[key], key
    # The open info notice of B3 (opened in November, level info) is not a yellow/red alert of the month.
    assert "high_risk_period" not in {a["type"] for a in data["alerts"]}


@pytest.mark.parametrize("role", ["tarupala_admin", "manager", "ics_officer"])
def test_roles_of_x_roles_may_read(engine, role):
    board = demo_board(engine)
    report(client_as(engine, board.clock, role), "2026-12")


def test_field_officer_403_other_cooperative_404_for_admin(engine):
    board = demo_board(engine)
    body = report(client_as(engine, board.clock, "field_officer"), "2026-12", 403)
    assert body["code"] == "forbidden"
    admin = client_as(engine, board.clock, "tarupala_admin")
    response = admin.get(f"/api/v1/cooperatives/{OTHER_COOP_ID}/reports/monthly/2026-12")
    assert response.status_code == 404


@pytest.mark.parametrize("period", ["2026-13", "2026-00", "2026-1", "26-12", "2026-12-01", "Desember"])
def test_invalid_period_is_422(engine, period):
    board = demo_board(engine)
    body = report(client_as(engine, board.clock, "manager"), period, 422)
    assert body["code"] == "validation_error"
    assert [e["field"] for e in body["errors"]] == ["period"]


def test_other_months(engine):
    board = demo_board(engine)
    manager = client_as(engine, board.clock, "manager")

    november = report(manager, "2026-11")
    assert november["catch_weekly"]["weeks"][0] == "2026-W44"  # Mon 26 Oct touches 1 Nov
    assert november["catch_weekly"]["weeks"][-1] == "2026-W49"  # Mon 30 Nov
    assert november["summary"]["census_total"] == 4  # the fixture surveys of 26 Nov
    assert november["summary"]["actions_total"] == 1
    assert november["alerts"] == []  # the info notice is not counted

    future = report(manager, "2027-01")
    assert future["catch_weekly"]["weeks"] == []
    assert future["summary"] == {
        "alerts_total": 0,
        "alerts_resolved": 0,
        "alerts_unresolved": 0,
        "actions_total": 0,
        "census_total": 0,
        "catch_total": 0,
        "rain_total_mm": None,
    }


def test_report_does_not_need_demo_mode(engine):
    board = demo_board(engine)
    set_demo_mode(engine, False)
    for role in ROLES[:3]:
        report(client_as(engine, board.clock, role), "2026-12")
