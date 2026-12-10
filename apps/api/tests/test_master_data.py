"""Master data endpoints and the role guard (A02 steps 2 and 6)."""

import re

import pytest

from app.main import create_app
from app.spec import operation_roles
from tests.conftest import ACCOUNTS, COOP_ID, OTHER_COOP_ID, sign_in
from tests.contract import assert_matches_contract, contract

A02_GETS = {
    "getCooperative": "",
    "getSettings": "/settings",
    "listBlocks": "/blocks",
    "listMonitoringPoints": "/monitoring-points",
    "listDevices": "/devices",
}


def url(operation_id: str, coop: str = COOP_ID) -> str:
    return f"/api/v1/cooperatives/{coop}{A02_GETS[operation_id]}"


def example(path: str) -> object:
    content = contract()["paths"][path]["get"]["responses"]["200"]["content"]["application/json"]
    if "example" in content:
        return content["example"]
    ref = next(iter(content["examples"].values()))["$ref"].split("/")[-1]
    return contract()["components"]["examples"][ref]["value"]


# ---------- guard wiring (behavioural: works whatever FastAPI does internally with included routers) ----------


def implemented_operations() -> list[tuple[str, str, str]]:
    """(method, concrete url, operationId) for every route the app serves, from its own generated OpenAPI."""
    out = []
    for path, item in create_app().openapi()["paths"].items():
        for method, spec in item.items():
            concrete = path.replace("{cooperative_id}", COOP_ID)
            concrete = re.sub(r"\{[^}]+\}", "00000000-0000-4000-8000-000000000000", concrete)
            out.append((method, concrete, spec["operationId"]))
    return out


def test_guard_roles_are_the_contract_x_roles():
    contract_roles = {
        op["operationId"]: frozenset(op["x-roles"])
        for item in contract()["paths"].values()
        for op in item.values()
        if isinstance(op, dict) and "operationId" in op
    }
    assert operation_roles() == contract_roles


def test_every_implemented_operation_is_guarded_by_x_roles(api):
    ops = implemented_operations()
    assert {o for _, _, o in ops} >= set(A02_GETS) | {"login", "logout", "getMe", "getHealth"}
    json_headers = {"content-type": "application/json"}
    for method, path, operation_id in ops:
        roles = operation_roles()[operation_id]
        if roles & {"public", "device"}:
            continue
        api.cookies.clear()
        anonymous = api.request(method, path, headers=json_headers)
        assert anonymous.status_code == 401, f"{operation_id} without session"
        for role in ACCOUNTS:
            sign_in(api, role)
            response = api.request(method, path, headers=json_headers)
            allowed = "any" in roles or role in roles
            assert (response.status_code != 403) == allowed, f"{operation_id} as {role}: {response.status_code}"
            if method != "get":  # e.g. logout ended the session; sign in again next round
                api.cookies.clear()


def test_route_missing_from_contract_fails_closed(engine):
    from fastapi.testclient import TestClient

    app = create_app()

    @app.get("/api/v1/not-in-contract")
    def _hidden() -> dict[str, bool]:
        return {"ok": True}

    response = TestClient(app, raise_server_exceptions=False).get("/api/v1/not-in-contract")
    assert response.status_code == 500
    assert response.json()["code"] == "internal_error"


# ---------- role matrix (expected values derived from x-roles) ----------

MATRIX = [(op, role) for op in A02_GETS for role in ACCOUNTS]


@pytest.mark.parametrize(("operation_id", "role"), MATRIX, ids=[f"{o}-{r}" for o, r in MATRIX])
def test_role_matrix_follows_x_roles(api, operation_id, role):
    sign_in(api, role)
    response = api.get(url(operation_id))
    assert_matches_contract(response, operation_id=operation_id)
    if role in operation_roles()[operation_id]:
        assert response.status_code == 200
    else:
        assert response.status_code == 403
        assert response.json()["code"] == "forbidden"


@pytest.mark.parametrize("operation_id", list(A02_GETS))
def test_without_session_401(api, operation_id):
    response = api.get(url(operation_id))
    assert response.status_code == 401
    assert response.json()["code"] == "unauthenticated"
    assert_matches_contract(response, operation_id=operation_id)


@pytest.mark.parametrize("role", ["manager", "ics_officer", "field_officer"])
def test_member_of_another_cooperative_is_forbidden(api, role):
    sign_in(api, role)
    for coop in (OTHER_COOP_ID, "bukan-uuid"):
        response = api.get(url("getCooperative", coop))
        assert response.status_code == 403
        assert response.json()["code"] == "forbidden"


def test_admin_unknown_cooperative_is_not_found(api):
    sign_in(api, "tarupala_admin")
    response = api.get(url("getCooperative", OTHER_COOP_ID))
    assert response.status_code == 404
    assert response.json()["code"] == "not_found"
    assert_matches_contract(response, operation_id="getCooperative")
    assert api.get(url("listBlocks", "bukan-uuid")).status_code == 404


# ---------- responses equal the contract examples for the fixture loaded at T ----------


def test_get_cooperative_equals_example(api):
    sign_in(api, "manager")
    assert api.get(url("getCooperative")).json() == example("/cooperatives/{cooperative_id}")


def test_get_settings_equals_example(api):
    sign_in(api, "manager")
    assert api.get(url("getSettings")).json() == example("/cooperatives/{cooperative_id}/settings")


def test_list_blocks_includes_example_with_high_risk_window(api):
    sign_in(api, "field_officer")
    items = api.get(url("listBlocks")).json()["items"]
    assert [b["code"] for b in items] == ["B3", "B4", "B5", "B6"]
    assert items[0] == example("/cooperatives/{cooperative_id}/blocks")["items"][0]
    # Only B3 is in a high-risk window at T (fixtures/README.md §6).
    assert [b["code"] for b in items if b["high_risk_window"]] == ["B3"]


def test_list_monitoring_points_includes_example_and_sources(api):
    sign_in(api, "ics_officer")
    items = api.get(url("listMonitoringPoints")).json()["items"]
    assert [p["code"] for p in items] == ["S1", "S2", "S3", "S4", "H1", "G1"]
    assert items[0] == example("/cooperatives/{cooperative_id}/monitoring-points")["items"][0]
    sources = {p["code"]: (p["source"]["device_uid"], p["source"]["is_simulated"]) for p in items}
    assert sources == {
        "S1": ("TRP-D01", False),
        "S2": ("TRP-SIM-02", True),
        "S3": ("TRP-SIM-03", True),
        "S4": ("TRP-SIM-04", True),
        "H1": ("TRP-D01", False),
        "G1": ("TRP-D01", False),
    }
    assert {p["source"]["active_from"] for p in items} == {"2026-12-16T01:55:00Z"}


TIME_DEPENDENT = ("last_seen_at", "last_seq", "is_offline", "effective_interval_s")


def test_list_devices_matches_example_and_never_sends_keys(api):
    sign_in(api, "tarupala_admin")
    response = api.get(url("listDevices"))
    items = response.json()["items"]
    assert [d["device_uid"] for d in items] == ["TRP-D01", "TRP-SIM-01", "TRP-SIM-02", "TRP-SIM-03", "TRP-SIM-04"]

    ex = example("/cooperatives/{cooperative_id}/devices")["items"][0]
    d01 = items[0]
    assert {k: v for k, v in d01.items() if k not in TIME_DEPENDENT} == {
        k: v for k, v in ex.items() if k not in TIME_DEPENDENT
    }
    # At T: demo mode -> 5 s interval; D01 never sent (offline), simulators seen at T (online).
    # D01 never sent, so created_at (= T) stands in for last_seen_at (04 §3b, DO-06): online until T + 30 s.
    assert d01["effective_interval_s"] == 5 and d01["last_seen_at"] is None and d01["is_offline"] is False
    sims = {d["device_uid"]: d for d in items[1:]}
    assert sims["TRP-SIM-01"]["effective_interval_s"] == 31536000
    assert all(d["is_offline"] is False and d["last_seen_at"] == "2026-12-16T01:55:00Z" for d in sims.values())
    assert sims["TRP-SIM-01"]["sensors"] == []  # history mappings ended at T

    text = response.text
    assert "api_key" not in text and "hash" not in text.lower()  # sensor_key is fine
    assert "trp-demo-key" not in text


def test_simulators_go_offline_after_30_seconds(api, clock):
    from datetime import timedelta

    sign_in(api, "tarupala_admin")
    clock.advance(timedelta(seconds=30))
    assert not any(d["is_offline"] for d in api.get(url("listDevices")).json()["items"][1:])
    clock.advance(timedelta(seconds=1))
    offline = {d["device_uid"]: d["is_offline"] for d in api.get(url("listDevices")).json()["items"]}
    assert offline == {"TRP-D01": True, "TRP-SIM-01": False, "TRP-SIM-02": True, "TRP-SIM-03": True, "TRP-SIM-04": True}
