"""Message senders selected by WA_SENDER (01 §3c)."""

from app.senders.base import OutgoingMessage, PermanentSendError, Sender, SendResult, TransientSendError
from app.senders.cloud_api import CloudApiSender
from app.senders.preview import PreviewSender


def get_sender(name: str) -> Sender:
    if name == "preview":
        return PreviewSender()
    if name == "cloud":
        return CloudApiSender()
    raise ValueError(f"unknown WA_SENDER {name!r}")


__all__ = [
    "OutgoingMessage",
    "PermanentSendError",
    "SendResult",
    "Sender",
    "TransientSendError",
    "get_sender",
]
