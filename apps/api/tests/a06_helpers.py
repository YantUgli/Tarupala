"""Helpers of the A06 tests: signed-in clients on a shared fake clock, demo steps through the HTTP API."""

import uuid
from datetime import datetime, timedelta
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import Engine, update
from sqlalchemy.orm import sessionmaker

from app.main import create_app
from app.models import CooperativeSettings
from app.routers.deps import get_now
from tests.alert_helpers import COOP, Board, contract_example
from tests.conftest import COOP_ID, FakeClock, make_client, sign_in
from tests.contract import assert_matches_contract

BASE = f"/api/v1/cooperatives/{COOP_ID}"
S1 = "50000000-0000-4000-8000-000000000001"
S2 = "50000000-0000-4000-8000-000000000002"
H1 = "50000000-0000-4000-8000-000000000011"
G1 = "50000000-0000-4000-8000-000000000021"
D01 = "d0000000-0000-4000-8000-000000000001"
SIM01 = "d0000000-0000-4000-8000-000000000010"
SIM02 = "d0000000-0000-4000-8000-000000000012"
ROLES = ("tarupala_admin", "manager", "ics_officer", "field_officer")


def client_as(engine: Engine, clock: FakeClock, role: str) -> TestClient:
    app = create_app()
    app.dependency_overrides[get_now] = clock
    client = make_client(engine, app)
    sign_in(client, role)
    return client


def call(client: TestClient, method: str, path: str, expected: int, **kwargs: Any) -> Any:
    response = client.request(method, f"{BASE}{path}", **kwargs)
    assert response.status_code == expected, response.text
    assert_matches_contract(response)
    return response.json()


def set_source(admin: TestClient, point: str, device: str, sensor: str, expected: int = 200) -> Any:
    return call(
        admin, "PUT", f"/monitoring-points/{point}/source", expected, json={"device_id": device, "sensor_key": sensor}
    )


def inject(admin: TestClient, point: str, kind: str, expected: int = 200, **value: Any) -> Any:
    return call(admin, "POST", "/demo/inject", expected, json={"monitoring_point_id": point, "kind": kind, **value})


def census_request() -> dict[str, Any]:
    """Request body of the demo census (the contract's request example = CensusSurveyDemo raw numbers)."""
    example = contract_example("CensusSurveyDemo")
    fields = (
        "id",
        "block_id",
        "surveyed_at",
        "palms_observed",
        "palms_attacked",
        "area_observed_ha",
        "fronds_observed",
        "fronds_damaged",
        "notes",
        "client_created_at",
    )
    return {f: example[f] for f in fields}


def set_demo_mode(engine: Engine, on: bool) -> None:
    with sessionmaker(bind=engine)() as session, session.begin():
        session.execute(
            update(CooperativeSettings).where(CooperativeSettings.cooperative_id == COOP).values(demo_mode=on)
        )


def at(clock: FakeClock, when: datetime) -> None:
    assert when >= clock.now, "the fake clock never goes back"
    clock.now = when


def tick(board: Board, seconds: int = 1) -> None:
    board.clock.advance(timedelta(seconds=seconds))


def new_id() -> str:
    return str(uuid.uuid4())


def overview(client: TestClient) -> dict[str, Any]:
    return call(client, "GET", "/overview", 200)


def card(view: dict[str, Any], code: str) -> dict[str, Any]:
    return next(p for p in view["points"] if p["code"] == code)
