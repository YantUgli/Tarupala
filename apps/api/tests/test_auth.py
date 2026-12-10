"""Login sessions (K30, K45), cookie flags, CSRF Content-Type rule and secret-free logs (A02 steps 1, 3, 7)."""

import logging
from datetime import timedelta

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from app.config import get_settings
from app.models import UserSession
from app.services.security import sha256_hex
from app.spec import load_demo_fixture
from tests.conftest import ACCOUNTS, COOP_ID, sign_in
from tests.contract import assert_matches_contract

FIXTURE_USERS = {u["role"]: u for u in load_demo_fixture()["users"]}
INVALID = {"code": "invalid_credentials", "detail": "Nomor HP atau kata sandi salah."}


@pytest.mark.parametrize("role", list(ACCOUNTS))
def test_login_then_me_matches_fixture_user(api, role):
    login = sign_in(api, role)
    assert_matches_contract(login, operation_id="login")

    me = api.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert_matches_contract(me, operation_id="getMe")
    body = me.json()
    expected = {k: v for k, v in FIXTURE_USERS[role].items() if k != "password"}
    assert body["user"] == expected
    assert body == login.json()
    assert body["cooperatives"] == [
        {"id": COOP_ID, "name": "KUD Percontohan Tarupala", "timezone": "Asia/Jakarta", "demo_mode": True}
    ]


def test_me_equals_contract_example_for_manager(api):
    from tests.contract import contract

    sign_in(api, "manager")
    example = contract()["paths"]["/auth/me"]["get"]["responses"]["200"]["content"]["application/json"]["example"]
    assert api.get("/api/v1/auth/me").json() == example


@pytest.mark.parametrize(
    "body",
    [
        {"phone_e164": "+6281200000002", "password": "salah-sandi"},
        {"phone_e164": "+6289999999999", "password": "pengurus-peragaan"},
    ],
    ids=["wrong-password", "unknown-number"],
)
def test_wrong_password_and_unknown_number_give_same_401(api, body):
    response = api.post("/api/v1/auth/login", json=body)
    assert response.status_code == 401
    assert_matches_contract(response, operation_id="login")
    assert {k: response.json()[k] for k in INVALID} == INVALID
    assert "set-cookie" not in response.headers


def test_login_validation_error(api):
    response = api.post("/api/v1/auth/login", json={"phone_e164": "0812", "password": ""})
    assert response.status_code == 422
    assert_matches_contract(response, operation_id="login")
    assert {e["field"] for e in response.json()["errors"]} == {"phone_e164", "password"}


def test_me_without_session_is_unauthenticated(api):
    response = api.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert response.json()["code"] == "unauthenticated"
    assert_matches_contract(response, operation_id="getMe")


def test_logout_deletes_session_then_me_401(api, engine):
    sign_in(api, "manager")
    token = api.cookies.get("trp_session")
    response = api.post("/api/v1/auth/logout", headers={"content-type": "application/json"})
    assert response.status_code == 204
    assert_matches_contract(response, operation_id="logout")
    assert 'trp_session=""' in response.headers["set-cookie"] or "Max-Age=0" in response.headers["set-cookie"]
    with sessionmaker(bind=engine)() as session:
        assert session.scalar(select(func.count()).where(UserSession.token_hash == sha256_hex(token))) == 0

    api.cookies.set("trp_session", token)  # even if a client kept the old cookie
    me = api.get("/api/v1/auth/me")
    assert me.status_code == 401
    assert me.json()["code"] == "unauthenticated"


def test_session_expires_after_7_days_unused(api, clock):
    sign_in(api, "ics_officer")
    clock.advance(timedelta(days=7) - timedelta(seconds=1))
    assert api.get("/api/v1/auth/me").status_code == 200  # used: extended to now + 7 days
    clock.advance(timedelta(days=7) - timedelta(seconds=1))
    assert api.get("/api/v1/auth/me").status_code == 200
    clock.advance(timedelta(days=7))
    response = api.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert response.json()["code"] == "unauthenticated"


def test_session_unused_for_exactly_7_days_is_expired(api, clock):
    sign_in(api, "field_officer")
    clock.advance(timedelta(days=7))
    assert api.get("/api/v1/auth/me").status_code == 401


def test_extension_refreshes_cookie(api, clock, engine):
    sign_in(api, "manager")
    token = api.cookies.get("trp_session")
    assert "set-cookie" not in api.get("/api/v1/auth/me").headers  # within a minute: no write
    clock.advance(timedelta(hours=1))
    response = api.get("/api/v1/auth/me")
    assert "trp_session=" in response.headers["set-cookie"]
    with sessionmaker(bind=engine)() as session:
        row = session.scalar(select(UserSession).where(UserSession.token_hash == sha256_hex(token)))
        assert row.last_used_at == clock.now
        assert row.expires_at == clock.now + timedelta(days=7)


def _cookie_flags(set_cookie: str) -> set[str]:
    return {part.strip().split("=")[0].lower() for part in set_cookie.split(";")}


def test_cookie_not_secure_in_dev(api):
    header = sign_in(api, "manager").headers["set-cookie"]
    flags = _cookie_flags(header)
    assert {"httponly", "path", "max-age"} <= flags
    assert "samesite=lax" in header.lower()
    assert "secure" not in flags


def test_cookie_secure_in_prod(api, monkeypatch):
    monkeypatch.setenv("APP_ENV", "prod")
    get_settings.cache_clear()
    try:
        login = sign_in(api, "manager")
        assert "secure" in _cookie_flags(login.headers["set-cookie"])
        # The test client talks plain http, so it does not send a Secure cookie back by itself.
        token = login.headers["set-cookie"].split(";")[0].split("=", 1)[1]
        logout = api.post(
            "/api/v1/auth/logout", headers={"content-type": "application/json", "cookie": f"trp_session={token}"}
        )
        assert logout.status_code == 204
        assert "secure" in _cookie_flags(logout.headers["set-cookie"])
    finally:
        monkeypatch.delenv("APP_ENV")
        get_settings.cache_clear()


@pytest.mark.parametrize("content_type", [None, "text/plain", "application/x-www-form-urlencoded"])
def test_mutating_request_without_json_content_type_is_rejected(api, content_type):
    headers = {"content-type": content_type} if content_type else {}
    body = b'{"phone_e164":"+6281200000002","password":"pengurus-peragaan"}'
    response = api.post("/api/v1/auth/login", content=body, headers=headers)
    assert response.status_code == 422
    assert_matches_contract(response, operation_id="login")
    assert response.json()["errors"] == [{"field": "Content-Type", "message": "Harus application/json."}]
    assert "set-cookie" not in response.headers


def test_logout_without_json_content_type_keeps_session(api):
    sign_in(api, "manager")
    assert api.post("/api/v1/auth/logout").status_code == 422
    assert api.get("/api/v1/auth/me").status_code == 200


def test_json_with_charset_is_accepted(api):
    phone, password = ACCOUNTS["manager"]
    body = f'{{"phone_e164":"{phone}","password":"{password}"}}'.encode()
    response = api.post("/api/v1/auth/login", content=body, headers={"content-type": "application/json; charset=utf-8"})
    assert response.status_code == 200


def test_logs_never_contain_password_token_or_device_key(api, caplog):
    caplog.set_level(logging.DEBUG)
    for role in ACCOUNTS:
        sign_in(api, role)
        api.get("/api/v1/auth/me")
        api.get(f"/api/v1/cooperatives/{COOP_ID}/devices")
    api.post("/api/v1/auth/login", json={"phone_e164": "+6281200000002", "password": "tebakan-salah-xyz"})
    token = api.cookies.get("trp_session")
    api.post("/api/v1/auth/logout", headers={"content-type": "application/json"})

    text = "\n".join(f"{r.getMessage()} {vars(r)}" for r in caplog.records)
    assert "masuk" in text  # the login events were logged at all
    secrets = [password for _, password in ACCOUNTS.values()] + ["tebakan-salah-xyz", token]
    secrets += [d["api_key"] for d in load_demo_fixture()["devices"]]
    for secret in secrets:
        assert secret not in text
