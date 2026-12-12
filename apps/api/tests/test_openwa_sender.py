"""Unit tests for OpenWaSender and get_sender('openwa')."""

import json

import httpx
import pytest

from app.config import get_settings
from app.models.enums import NotificationChannel
from app.senders import OutgoingMessage, PermanentSendError, TransientSendError, get_sender
from app.senders.openwa import OpenWaSender


def _msg(**overrides: object) -> OutgoingMessage:
    data: dict[str, object] = {
        "notification_id": "n-1",
        "to_e164": "+6281200000001",
        "template_name": "tarupala_alert_catch",
        "language": "id",
        "variables": {},
        "rendered_text": "Tarupala - PERINGATAN KUNING.",
    }
    data.update(overrides)
    return OutgoingMessage(**data)  # type: ignore[arg-type]


def test_openwa_sender_success() -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["api_key"] = request.headers.get("X-API-Key")
        captured["body"] = json.loads(request.content.decode())
        return httpx.Response(200, json={"messageId": "wa-msg-123"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    sender = OpenWaSender(base_url="http://openwa:2785/", api_key="secret-key", session="tarupala", client=client)

    result = sender.send(_msg())

    assert result.channel == NotificationChannel.WHATSAPP
    assert result.provider_message_id == "wa-msg-123"
    assert captured["url"] == "http://openwa:2785/api/sessions/tarupala/messages/send"
    assert captured["api_key"] == "secret-key"
    assert captured["body"] == {
        "chatId": "6281200000001@c.us",
        "text": "Tarupala - PERINGATAN KUNING.",
    }


@pytest.mark.parametrize("status_code", [429, 500, 502, 503])
def test_openwa_sender_transient_http_errors(status_code: int) -> None:
    client = httpx.Client(
        transport=httpx.MockTransport(lambda _: httpx.Response(status_code, json={"error": "busy"}))
    )
    sender = OpenWaSender(base_url="http://openwa:2785", api_key="secret", session="tarupala", client=client)

    with pytest.raises(TransientSendError, match=f"HTTP {status_code}"):
        sender.send(_msg())


@pytest.mark.parametrize("status_code", [400, 401, 403, 404])
def test_openwa_sender_permanent_http_errors(status_code: int) -> None:
    client = httpx.Client(
        transport=httpx.MockTransport(lambda _: httpx.Response(status_code, json={"message": "session not found"}))
    )
    sender = OpenWaSender(base_url="http://openwa:2785", api_key="secret", session="tarupala", client=client)

    with pytest.raises(PermanentSendError, match="session not found"):
        sender.send(_msg())


def test_openwa_sender_network_error_is_transient() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    sender = OpenWaSender(base_url="http://openwa:2785", api_key="secret", session="tarupala", client=client)

    with pytest.raises(TransientSendError, match="ConnectError"):
        sender.send(_msg())


def test_openwa_sender_validates_config_and_phone() -> None:
    sender_no_key = OpenWaSender(base_url="http://openwa:2785", api_key="", session="tarupala")
    with pytest.raises(PermanentSendError, match="OPENWA_API_KEY"):
        sender_no_key.send(_msg())

    sender_bad_phone = OpenWaSender(base_url="http://openwa:2785", api_key="secret", session="tarupala")
    with pytest.raises(PermanentSendError, match="nomor tujuan tidak valid"):
        sender_bad_phone.send(_msg(to_e164="bukan-nomor"))


def test_get_sender_openwa_uses_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WA_SENDER", "openwa")
    monkeypatch.setenv("OPENWA_BASE_URL", "http://localhost:2785")
    monkeypatch.setenv("OPENWA_API_KEY", "k123")
    monkeypatch.setenv("OPENWA_SESSION", "demo")
    get_settings.cache_clear()
    try:
        sender = get_sender("openwa")
        assert isinstance(sender, OpenWaSender)
    finally:
        get_settings.cache_clear()
