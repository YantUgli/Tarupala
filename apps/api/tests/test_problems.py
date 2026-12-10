"""Global Problem Details handling (RFC 9457) with `code` and, for 422, `errors[]`."""

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

from app.main import create_app
from app.problems import ProblemError, field_path
from app.routers.deps import Access, require_access
from tests.contract import schema_errors

PROBLEM_SCHEMA = "/components/schemas/Problem"


class _Reading(BaseModel):
    value: float = Field(ge=0)


class _Payload(BaseModel):
    device_id: str
    readings: list[_Reading]


def _app_with_test_routes() -> FastAPI:
    app = create_app()
    # The /_test routes are not in the contract, so the role guard (fail closed) would answer 500 for them.
    app.dependency_overrides[require_access] = lambda: Access(user=None, token=None, cooperative_id=None)

    @app.post("/api/v1/_test/validate")
    def _validate(payload: _Payload) -> dict[str, bool]:
        return {"ok": True}

    @app.get("/api/v1/_test/conflict")
    def _conflict() -> None:
        raise ProblemError(409, "alert_already_resolved", "Peringatan ini sudah ditutup.")

    @app.get("/api/v1/_test/boom")
    def _boom() -> None:
        raise RuntimeError("secret internals")

    return app


client = TestClient(_app_with_test_routes(), raise_server_exceptions=False)


def _assert_problem(response, status: int, code: str) -> dict:
    assert response.status_code == status
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert schema_errors(body, PROBLEM_SCHEMA) == []
    assert body["status"] == status
    assert body["code"] == code
    assert body["type"] == "about:blank"
    return body


def test_validation_error_lists_fields():
    response = client.post("/api/v1/_test/validate", json={"readings": [{"value": -1}]})
    body = _assert_problem(response, 422, "validation_error")
    fields = {e["field"]: e["message"] for e in body["errors"]}
    assert fields == {"device_id": "Wajib diisi.", "readings[0].value": "Nilainya terlalu kecil."}


def test_invalid_json_body_is_validation_error():
    response = client.post("/api/v1/_test/validate", content=b"{not json", headers={"content-type": "application/json"})
    body = _assert_problem(response, 422, "validation_error")
    assert body["errors"]


def test_problem_error_raised_by_service():
    body = _assert_problem(client.get("/api/v1/_test/conflict"), 409, "alert_already_resolved")
    assert body["title"] == "Conflict"
    assert body["detail"] == "Peringatan ini sudah ditutup."


def test_unknown_route_is_not_found_problem():
    _assert_problem(client.get("/api/v1/does-not-exist"), 404, "not_found")


def test_wrong_method_is_problem():
    _assert_problem(client.delete("/api/v1/health"), 405, "method_not_allowed")


def test_unexpected_error_hides_internals():
    response = client.get("/api/v1/_test/boom")
    _assert_problem(response, 500, "internal_error")
    assert "secret internals" not in response.text


def test_field_path_format():
    assert field_path(("body", "readings", 0, "value")) == "readings[0].value"
    assert field_path(("query", "limit")) == "limit"
    assert field_path(("body",)) == "body"
