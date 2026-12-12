"""Message senders selected by WA_SENDER (01 §3c)."""

from app.config import get_settings
from app.senders.base import OutgoingMessage, PermanentSendError, Sender, SendResult, TransientSendError
from app.senders.cloud_api import CloudApiSender
from app.senders.openwa import OpenWaSender
from app.senders.preview import PreviewSender


def get_sender(name: str) -> Sender:
    if name == "preview":
        return PreviewSender()
    if name == "cloud":
        return CloudApiSender()
    if name == "openwa":
        settings = get_settings()
        return OpenWaSender(
            base_url=settings.openwa_base_url,
            api_key=settings.openwa_api_key,
            session=settings.openwa_session,
            timeout_s=settings.openwa_timeout_s,
        )
    raise ValueError(f"unknown WA_SENDER {name!r}")


__all__ = [
    "OutgoingMessage",
    "PermanentSendError",
    "SendResult",
    "Sender",
    "TransientSendError",
    "get_sender",
]
