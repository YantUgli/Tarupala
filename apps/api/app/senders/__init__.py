"""Message senders selected by WA_SENDER (01 §3c)."""

import logging

from app.config import get_settings
from app.senders.base import OutgoingMessage, PermanentSendError, Sender, SendResult, TransientSendError
from app.senders.cloud_api import CloudApiSender
from app.senders.openwa import OpenWaSender
from app.senders.preview import PreviewSender

logger = logging.getLogger("app.senders")


def get_sender(name: str) -> Sender:
    if name == "preview":
        return PreviewSender()
    if name == "cloud":
        return CloudApiSender()
    if name == "openwa":
        settings = get_settings()
        if settings.app_env != "demo":  # K50 (1): refuse to start, the worker exits here
            logger.error("WA_SENDER=openwa ditolak: pengirim OpenWA hanya untuk APP_ENV=demo (K50)")
            raise RuntimeError("WA_SENDER=openwa hanya boleh bersama APP_ENV=demo (K50)")
        return OpenWaSender(
            base_url=settings.openwa_base_url,
            api_key=settings.openwa_api_key,
            session=settings.openwa_session,
            timeout_s=settings.openwa_timeout_s,
            app_env=settings.app_env,
            allowed_phones=settings.demo_recipient_phone_list,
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
