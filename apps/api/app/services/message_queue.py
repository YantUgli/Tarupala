"""Worker side of the message queue (01 §3c, 05 §5, §7.3).

Every 2 s the worker claims queued rows due at `now` (FOR UPDATE SKIP LOCKED) and hands them to the active
sender. Up to 3 attempts, 10 s then 60 s apart [H]; permanent errors fail at once. A message whose alert was
resolved before it went out is cancelled (05 §5). Phone numbers never reach the log.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models import Notification
from app.models.enums import AlertStatus, NotificationStatus
from app.repositories import alerts as repo
from app.senders import OutgoingMessage, PermanentSendError, Sender, TransientSendError
from app.spec import load_templates

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 3
RETRY_DELAYS = (timedelta(seconds=10), timedelta(seconds=60))  # after attempt 1, after attempt 2
CANCELLED = "dibatalkan: peringatan sudah ditutup"
BATCH = 20


@dataclass
class QueueRun:
    sent: list[str] = field(default_factory=list)
    retried: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)


def _fail(n: Notification, error: str, now: datetime) -> None:
    n.status = NotificationStatus.FAILED
    n.error = error[:1000]
    n.status_updated_at = now


def process_queue(session: Session, sender: Sender, now: datetime, *, limit: int = BATCH) -> QueueRun:
    """One pass in one transaction (commits). Rows stay locked until the commit, so a second worker skips them."""
    run = QueueRun()
    language = load_templates().LANGUAGE
    with session.begin():
        for n, recipient, alert in repo.claim_queued(session, now, limit):
            nid = str(n.id)
            if alert is not None and alert.status == AlertStatus.RESOLVED:
                _fail(n, CANCELLED, now)
                run.failed.append(nid)
                logger.info("pesan dibatalkan", extra={"notification_id": nid})
                continue
            n.attempt_count = n.attempt_count + 1
            message = OutgoingMessage(
                notification_id=nid,
                to_e164=recipient.phone_e164,
                template_name=n.template_name,
                language=language,
                variables=dict(n.variables),
                rendered_text=n.rendered_text,
            )
            try:
                result = sender.send(message)
            except TransientSendError as exc:
                if n.attempt_count >= MAX_ATTEMPTS:
                    _fail(n, str(exc) or exc.__class__.__name__, now)
                    run.failed.append(nid)
                    logger.warning("pesan gagal", extra={"notification_id": nid, "attempt": n.attempt_count})
                else:
                    n.error = str(exc)[:1000] or None
                    n.next_attempt_at = now + RETRY_DELAYS[n.attempt_count - 1]
                    n.status_updated_at = now
                    run.retried.append(nid)
                    logger.info("pesan dicoba ulang", extra={"notification_id": nid, "attempt": n.attempt_count})
                continue
            except PermanentSendError as exc:
                _fail(n, str(exc) or exc.__class__.__name__, now)
                run.failed.append(nid)
                logger.warning("pesan gagal", extra={"notification_id": nid, "attempt": n.attempt_count})
                continue
            n.status = NotificationStatus.SENT
            n.channel = result.channel
            n.provider_message_id = result.provider_message_id
            n.error = None
            n.sent_at = now
            n.status_updated_at = now
            run.sent.append(nid)
            logger.info(
                "pesan terkirim",
                extra={"notification_id": nid, "channel": result.channel.value, "template": n.template_name},
            )
    return run
