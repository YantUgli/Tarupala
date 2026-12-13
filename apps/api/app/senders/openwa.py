"""OpenWA REST API sender (unofficial WhatsApp Web gateway, optional for demo/testing).

K50 safeguards, checked before any HTTP request is built:
1. only `APP_ENV=demo`; anywhere else every send fails at once (PermanentSendError);
2. only numbers listed in `DEMO_RECIPIENT_PHONES`; an empty list means nothing is sent.
Phone numbers never appear in errors or logs. Endpoint pinned to OpenWA v0.37.0 (docs/06-api-specification.md):
POST /api/sessions/{sessionId}/messages/send-text, header X-API-Key, 201 {messageId, timestamp}.
"""

import re
from collections.abc import Iterable
from typing import Any

import httpx

from app.models.enums import NotificationChannel
from app.senders.base import OutgoingMessage, PermanentSendError, SendResult, TransientSendError

_LONG_DIGITS = re.compile(r"\d{7,}")
_MAX_TEXT_CHARS = 4096  # SendTextMessageDto.text limit in OpenWA v0.37.0


def _digits(phone: str) -> str | None:
    """Normalize a phone to bare digits (E.164 without '+'); None if it is not a number."""
    digits = re.sub(r"[\s\-().]", "", phone).removeprefix("+")
    return digits if digits.isdigit() else None


def _format_chat_id(phone_e164: str) -> str:
    digits = _digits(phone_e164)
    if digits is None:
        raise PermanentSendError("nomor tujuan tidak valid")
    return f"{digits}@c.us"


def _extract_error_detail(response: httpx.Response) -> str:
    return _LONG_DIGITS.sub("***", _raw_error_detail(response))  # the gateway may echo the phone number


def _raw_error_detail(response: httpx.Response) -> str:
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
        app_env: str,
        allowed_phones: Iterable[str],
        client: httpx.Client | None = None,
    ) -> None:
        self._app_env = app_env
        self._allowed = {d for p in allowed_phones if (d := _digits(p))}
        self._base_url = base_url.strip().rstrip("/")
        self._api_key = api_key.strip()
        self._session = session.strip()
        self._timeout_s = timeout_s
        self._client = client

    def send(self, message: OutgoingMessage) -> SendResult:
        # K50 (1): demo mode only. K50 (2): test numbers only. Both before anything else, no HTTP on refusal.
        if self._app_env != "demo":
            raise PermanentSendError("pengirim OpenWA hanya untuk mode peragaan (K50)")
        if _digits(message.to_e164) not in self._allowed:
            raise PermanentSendError("nomor tidak ada di daftar uji")
        if len(message.rendered_text) > _MAX_TEXT_CHARS:
            raise PermanentSendError("teks melebihi batas OpenWA (4096 karakter)")
        if not self._base_url:
            raise PermanentSendError("OPENWA_BASE_URL belum diisi")
        if not self._api_key:
            raise PermanentSendError("OPENWA_API_KEY belum diisi")
        if not self._session:
            raise PermanentSendError("OPENWA_SESSION belum diisi")

        chat_id = _format_chat_id(message.to_e164)
        url = f"{self._base_url}/api/sessions/{self._session}/messages/send-text"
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
