"""WhatsApp Cloud API sender (05 §7.2). P1: not implemented yet, the interface is fixed here.

The implementation posts the template (or `rendered_text` in text mode) with httpx, returns
SendResult(channel=WHATSAPP, provider_message_id=messages[0].id), raises TransientSendError for 429/5xx/timeouts
and PermanentSendError for other 4xx.
"""

from app.senders.base import OutgoingMessage, PermanentSendError, SendResult


class CloudApiSender:
    def send(self, message: OutgoingMessage) -> SendResult:
        raise PermanentSendError("pengirim WhatsApp Cloud API belum tersedia (P1); pakai WA_SENDER=preview")
