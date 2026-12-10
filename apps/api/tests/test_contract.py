"""The contract helper itself, plus a guard that every implemented route exists in the contract."""

import re

import httpx
import pytest

from app.main import create_app
from tests.contract import ContractError, assert_matches_contract, find_operation, operations


def fake_response(status: int, body: object, path: str = "/api/v1/health", media: str = "application/json"):
    request = httpx.Request("GET", f"http://test{path}")
    return httpx.Response(status, json=body, request=request, headers={"content-type": media})


def test_contract_has_48_operations():
    assert len(operations()) == 48


def test_health_response_validates_against_contract(client):
    op = assert_matches_contract(client.get("/api/v1/health"))
    assert op.operation_id == "getHealth"


def test_contract_example_passes():
    ok = {"status": "ok", "db": "ok", "server_time": "2026-12-16T02:12:31Z"}
    assert_matches_contract(fake_response(200, ok))


@pytest.mark.parametrize(
    ("status", "body", "media", "message"),
    [
        (200, {"status": "ok", "db": "ok"}, "application/json", "server_time"),
        (
            200,
            {"status": "degraded", "db": "ok", "server_time": "2026-12-16T02:12:31Z"},
            "application/json",
            "ok",
        ),
        (200, {"status": "ok", "db": "ok", "server_time": "kemarin"}, "application/json", "date-time"),
        (
            200,
            {"status": "ok", "db": "ok", "server_time": "2026-12-16T02:12:31Z"},
            "text/plain",
            "content type",
        ),
        (503, {"title": "x", "status": 503}, "application/problem+json", "code"),
        (
            500,
            {"type": "about:blank", "title": "x", "status": 500, "code": "x"},
            "application/problem+json",
            "500",
        ),
    ],
)
def test_helper_rejects_responses_outside_contract(status, body, media, message):
    with pytest.raises(ContractError, match=message):
        assert_matches_contract(fake_response(status, body, media=media))


def test_helper_resolves_shared_responses_and_templated_paths():
    # 422 on ingest is a $ref to components/responses/ValidationError.
    problem = {
        "type": "about:blank",
        "title": "Unprocessable Content",
        "status": 422,
        "code": "validation_error",
        "errors": [{"field": "readings[0].value", "message": "Nilainya terlalu kecil."}],
    }
    request = httpx.Request("POST", "http://test/api/v1/ingest")
    response = httpx.Response(422, json=problem, request=request, headers={"content-type": "application/problem+json"})
    assert assert_matches_contract(response).operation_id == "ingestDevicePayload"

    op = find_operation("GET", "/api/v1/cooperatives/c0000000-0000-4000-8000-000000000001/overview")
    assert op.operation_id == "getOverview"


def test_unknown_path_is_rejected():
    with pytest.raises(ContractError, match="not in the contract"):
        find_operation("GET", "/api/v1/nope")


def test_every_route_is_in_the_contract_with_same_operation_id():
    """Uses the app's own generated OpenAPI, so any new endpoint must also exist in the contract."""
    generated = create_app().openapi()["paths"]
    implemented = [
        (method, path, spec["operationId"])
        for path, item in generated.items()
        for method, spec in item.items()
        if method in ("get", "put", "post", "delete", "patch")
    ]
    assert implemented, "no API routes registered"
    for method, path, operation_id in implemented:
        op = find_operation(method, re.sub(r"\{[^}]+\}", "x", path))
        assert op.operation_id == operation_id, f"{method.upper()} {path}"
