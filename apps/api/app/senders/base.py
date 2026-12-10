"""Sender interface of the message queue (01 §3c, 05 §7). The worker only talks to this."""

from dataclasses import dataclass
from typing import Any, Protocol

from app.models.enums import NotificationChannel


@dataclass(frozen=True)
class OutgoingMessage:
    notification_id: str
    to_e164: str  # never logged
    template_name: str
    language: str
    variables: dict[str, Any]
    rendered_text: str


@dataclass(frozen=True)
class SendResult:
    channel: NotificationChannel
    provider_message_id: str | None = None


class TransientSendError(Exception):
    """HTTP 429, 5xx, timeout, network down: try again later (05 §7.3)."""


class PermanentSendError(Exception):
    """Other 4xx (e.g. Meta 132001): fail at once, the message is kept in `error`."""


class Sender(Protocol):
    def send(self, message: OutgoingMessage) -> SendResult: ...
