"""OpenWA REST API sender (unofficial WhatsApp Web gateway, optional for demo/testing)."""

from typing import Any

import httpx

from app.models.enums import NotificationChannel
from app.senders.base import OutgoingMessage, PermanentSendError, SendResult, TransientSendError


def _format_chat_id(phone_e164: str) -> str:
    digits = phone_e164.strip().lstrip("+")
    if not digits or not digits.isdigit():
        raise PermanentSendError("nomor tujuan tidak valid")
    return f"{digits}@c.us"


def _extract_error_detail(response: httpx.Response) -> str:
    try:
        payload: Any = response.json()
    except ValueError:
        return response.text.strip()[:200]
    if isinstance(payload, dict):
        for key in ("message", "error", "detail"):
            val = payload.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()[:200]
    return response.text.strip()[:200]


class OpenWaSender:
    """Sends `rendered_text` via self-hosted OpenWA HTTP API."""

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        session: str,
        timeout_s: float = 10.0,
        client: httpx.Client | None = None,
    ) -> None:
        self._base_url = base_url.strip().rstrip("/")
        self._api_key = api_key.strip()
        self._session = session.strip()
        self._timeout_s = timeout_s
        self._client = client

    def send(self, message: OutgoingMessage) -> SendResult:
        if not self._base_url:
            raise PermanentSendError("OPENWA_BASE_URL belum diisi")
        if not self._api_key:
            raise PermanentSendError("OPENWA_API_KEY belum diisi")
        if not self._session:
            raise PermanentSendError("OPENWA_SESSION belum diisi")

        chat_id = _format_chat_id(message.to_e164)
        url = f"{self._base_url}/api/sessions/{self._session}/messages/send"
        headers = {"X-API-Key": self._api_key, "Content-Type": "application/json"}
        body = {"chatId": chat_id, "text": message.rendered_text}

        try:
            if self._client is not None:
                response = self._client.post(url, headers=headers, json=body, timeout=self._timeout_s)
            else:
                with httpx.Client(timeout=self._timeout_s) as client:
                    response = client.post(url, headers=headers, json=body)
        except (httpx.TimeoutException, httpx.RequestError) as exc:
            raise TransientSendError(f"OpenWA tidak terjangkau ({exc.__class__.__name__})") from exc

        if response.status_code == 429 or response.status_code >= 500:
            detail = _extract_error_detail(response)
            raise TransientSendError(f"OpenWA HTTP {response.status_code}: {detail}".rstrip(": "))
        if response.status_code >= 400:
            detail = _extract_error_detail(response)
            raise PermanentSendError(f"OpenWA HTTP {response.status_code}: {detail}".rstrip(": "))

        provider_message_id: str | None = None
        try:
            data = response.json()
        except ValueError:
            data = None
        if isinstance(data, dict):
            raw_id = data.get("messageId") or data.get("id")
            if raw_id is not None:
                provider_message_id = str(raw_id)

        return SendResult(channel=NotificationChannel.WHATSAPP, provider_message_id=provider_message_id)
