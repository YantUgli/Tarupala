"""Preview sender (01 §3c, 05 §7.1): no network; the message is `sent` on channel `preview` (P0)."""

from app.models.enums import NotificationChannel
from app.senders.base import OutgoingMessage, SendResult


class PreviewSender:
    def send(self, message: OutgoingMessage) -> SendResult:
        return SendResult(channel=NotificationChannel.PREVIEW)
