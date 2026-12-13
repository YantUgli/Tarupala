"""OpenWaSender and its K50 safeguards (demo mode only, listed test numbers only). No network: httpx.MockTransport."""

import json

import httpx
import pytest

from app.config import get_settings
from app.models.enums import NotificationChannel, NotificationStatus
from app.senders import OutgoingMessage, PermanentSendError, TransientSendError, get_sender
from app.senders.openwa import OpenWaSender
from tests.alert_helpers import notifications
from tests.test_message_queue import NOW, queued, run  # noqa: F401  (queued is a pytest fixture)

# Fictitious numbers (fixture style); never a real phone.
ALLOWED = "+62812000000011"
OTHER = "+62812000000099"
KEY = "test-key-not-a-secret"
SIM_TEXT = "Tarupala - PERINGATAN KUNING (simulasi)."


def _msg(**overrides: object) -> OutgoingMessage:
    data: dict[str, object] = {
        "notification_id": "n-1",
        "to_e164": ALLOWED,
        "template_name": "tarupala_alert_catch",
        "language": "id",
        "variables": {},
        "rendered_text": SIM_TEXT,
    }
    data.update(overrides)
    return OutgoingMessage(**data)  # type: ignore[arg-type]


class Gateway:
    """Records every request that reaches the (fake) OpenWA."""

    def __init__(self, respond=None) -> None:
        self.requests: list[httpx.Request] = []
        self._respond = respond or (lambda _: httpx.Response(201, json={"messageId": "wa-msg-123", "timestamp": 1}))

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return self._respond(request)


def _sender(gw: Gateway, *, app_env: str = "demo", allowed=(ALLOWED,), api_key: str = KEY) -> OpenWaSender:
    return OpenWaSender(
        base_url="http://openwa:2785/",
        api_key=api_key,
        session="sess-1",
        app_env=app_env,
        allowed_phones=allowed,
        client=httpx.Client(transport=httpx.MockTransport(gw)),
    )


# --- success -----------------------------------------------------------------------------------------------------


def test_listed_number_gets_the_exact_request_and_the_provider_id() -> None:
    gw = Gateway()
    result = _sender(gw).send(_msg())

    assert result.channel == NotificationChannel.WHATSAPP
    assert result.provider_message_id == "wa-msg-123"
    (req,) = gw.requests
    assert req.method == "POST"
    assert str(req.url) == "http://openwa:2785/api/sessions/sess-1/messages/send-text"
    assert req.headers["X-API-Key"] == KEY
    # text goes out verbatim, so the simulation marker (K9) from rendered_text is still in it
    assert json.loads(req.content) == {"chatId": "62812000000011@c.us", "text": SIM_TEXT}
    assert "simulasi" in json.loads(req.content)["text"]


@pytest.mark.parametrize("listed", ["62812000000011", " +62 812-0000-00011 ", "+62812000000011"])
def test_list_and_recipient_are_normalized_before_comparing(listed: str) -> None:
    gw = Gateway()
    _sender(gw, allowed=[listed]).send(_msg(to_e164="+62812000000011"))
    _sender(gw, allowed=["+62812000000011"]).send(_msg(to_e164=listed))
    assert len(gw.requests) == 2


def test_response_without_an_id_still_counts_as_sent() -> None:
    gw = Gateway(lambda _: httpx.Response(201, json={}))
    assert _sender(gw).send(_msg()).provider_message_id is None


# --- K50 (1): demo mode only -------------------------------------------------------------------------------------


@pytest.mark.parametrize("app_env", ["dev", "prod", "", "DEMO"])
def test_outside_demo_mode_nothing_is_sent(app_env: str) -> None:
    gw = Gateway()
    with pytest.raises(PermanentSendError, match=r"hanya untuk mode peragaan \(K50\)"):
        _sender(gw, app_env=app_env).send(_msg())
    assert gw.requests == []


def test_get_sender_refuses_to_start_outside_demo(monkeypatch: pytest.MonkeyPatch, caplog) -> None:
    monkeypatch.setenv("APP_ENV", "dev")
    monkeypatch.setenv("DEMO_RECIPIENT_PHONES", ALLOWED)
    get_settings.cache_clear()
    try:
        with caplog.at_level("ERROR", logger="app.senders"), pytest.raises(RuntimeError, match="APP_ENV=demo"):
            get_sender("openwa")
    finally:
        get_settings.cache_clear()
    lines = [r for r in caplog.records if r.name == "app.senders"]
    assert len(lines) == 1
    assert "K50" in lines[0].getMessage()
    assert ALLOWED not in caplog.text


def test_get_sender_builds_the_sender_from_settings_in_demo(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "demo")
    monkeypatch.setenv("DEMO_RECIPIENT_PHONES", f"{ALLOWED}, {OTHER}")
    monkeypatch.setenv("OPENWA_API_KEY", KEY)
    get_settings.cache_clear()
    try:
        sender = get_sender("openwa")
    finally:
        get_settings.cache_clear()
    assert isinstance(sender, OpenWaSender)
    assert sender._allowed == {"62812000000011", "62812000000099"}  # noqa: SLF001


# --- K50 (2): listed numbers only --------------------------------------------------------------------------------


def test_unlisted_number_is_refused_without_a_request_and_without_the_number_in_the_error() -> None:
    gw = Gateway()
    with pytest.raises(PermanentSendError, match="nomor tidak ada di daftar uji") as exc:
        _sender(gw).send(_msg(to_e164=OTHER))
    assert gw.requests == []
    assert "62812000000099" not in str(exc.value)


@pytest.mark.parametrize("allowed", [[], [""], ["  "], ["bukan-nomor"]])
def test_empty_or_unusable_list_refuses_everything(allowed: list[str]) -> None:
    gw = Gateway()
    with pytest.raises(PermanentSendError, match="nomor tidak ada di daftar uji"):
        _sender(gw, allowed=allowed).send(_msg())
    assert gw.requests == []


def test_garbage_recipient_is_never_matched_by_garbage_in_the_list() -> None:
    gw = Gateway()
    with pytest.raises(PermanentSendError):
        _sender(gw, allowed=["bukan-nomor"]).send(_msg(to_e164="bukan-nomor"))
    assert gw.requests == []


def test_the_safeguards_come_before_the_config_checks() -> None:
    gw = Gateway()
    with pytest.raises(PermanentSendError, match="K50"):
        _sender(gw, app_env="prod", api_key="").send(_msg())
    with pytest.raises(PermanentSendError, match="daftar uji"):
        _sender(gw, api_key="").send(_msg(to_e164=OTHER))
    with pytest.raises(PermanentSendError, match="OPENWA_API_KEY"):
        _sender(gw, api_key="").send(_msg())
    assert gw.requests == []


def test_text_over_the_openwa_limit_is_refused_without_a_request() -> None:
    gw = Gateway()
    with pytest.raises(PermanentSendError, match="4096"):
        _sender(gw).send(_msg(rendered_text="x" * 4097))
    assert gw.requests == []


# --- failures from the gateway (05 §7.3) -------------------------------------------------------------------------


@pytest.mark.parametrize("status_code", [429, 500, 502, 503])
def test_429_and_5xx_are_transient(status_code: int) -> None:
    gw = Gateway(lambda _: httpx.Response(status_code, json={"error": "busy"}))
    with pytest.raises(TransientSendError, match=f"HTTP {status_code}"):
        _sender(gw).send(_msg())


@pytest.mark.parametrize("status_code", [400, 401, 403, 404, 422])
def test_other_4xx_are_permanent(status_code: int) -> None:
    gw = Gateway(lambda _: httpx.Response(status_code, json={"message": "session not found"}))
    with pytest.raises(PermanentSendError, match="session not found"):
        _sender(gw).send(_msg())


@pytest.mark.parametrize("error", [httpx.ConnectError("refused"), httpx.ReadTimeout("slow")])
def test_network_errors_and_timeouts_are_transient(error: httpx.RequestError) -> None:
    def boom(request: httpx.Request) -> httpx.Response:
        raise error

    with pytest.raises(TransientSendError, match=type(error).__name__):
        _sender(Gateway(boom)).send(_msg())


def test_a_phone_number_echoed_by_the_gateway_is_redacted_from_the_error() -> None:
    gw = Gateway(lambda _: httpx.Response(400, json={"message": "Invalid number 62812000000011@c.us"}))
    with pytest.raises(PermanentSendError) as exc:
        _sender(gw).send(_msg())
    assert "62812000000011" not in str(exc.value)
    assert "Invalid number" in str(exc.value)


def test_config_errors_are_permanent() -> None:
    gw = Gateway()
    with pytest.raises(PermanentSendError, match="OPENWA_API_KEY"):
        _sender(gw, api_key="").send(_msg())
    assert gw.requests == []


# --- through the real queue --------------------------------------------------------------------------------------


def test_queue_marks_messages_failed_at_once_outside_demo(engine, queued, caplog) -> None:  # noqa: F811
    gw = Gateway()
    caplog.set_level("INFO")
    result = run(engine, _sender(gw, app_env="prod"), NOW)
    assert len(result.failed) == 3 and result.retried == [] and result.sent == []
    assert gw.requests == []
    for n in notifications(engine):
        assert (n.status, n.attempt_count) == (NotificationStatus.FAILED, 1)
        assert n.error == "pengirim OpenWA hanya untuk mode peragaan (K50)"
    assert "+62" not in caplog.text


def test_queue_fails_unlisted_numbers_and_never_retries(engine, queued) -> None:  # noqa: F811
    gw = Gateway()
    result = run(engine, _sender(gw, allowed=[]), NOW)
    assert len(result.failed) == 3 and gw.requests == []
    assert {n.error for n in notifications(engine)} == {"nomor tidak ada di daftar uji"}
