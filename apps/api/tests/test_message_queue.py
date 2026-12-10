"""Message queue worker (01 §3c, 05 §5, §7.3): preview sender, retries, cancel, SKIP LOCKED, quiet hours."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import Engine, update
from sqlalchemy.orm import sessionmaker

from app.models import Alert, Notification
from app.models.enums import AlertStatus, NotificationChannel, NotificationStatus
from app.senders import OutgoingMessage, PermanentSendError, PreviewSender, SendResult, TransientSendError, get_sender
from app.senders.cloud_api import CloudApiSender
from app.services.message_queue import CANCELLED, process_queue
from app.services.messages import first_attempt_at
from tests.alert_helpers import COOP, notifications
from tests.conftest import T
from tests.demo_helpers import load_demo

NOW = T + timedelta(minutes=1)
RECIPIENTS = [uuid.UUID(f"9a000000-0000-4000-8000-00000000000{i}") for i in (1, 2, 3)]


@pytest.fixture
def queued(engine: Engine) -> list[uuid.UUID]:
    """Demo data at T plus three queued messages due at NOW (one per recipient)."""
    load_demo(engine, T)
    ids = []
    with sessionmaker(bind=engine)() as session, session.begin():
        for r in RECIPIENTS:
            n = Notification(
                cooperative_id=COOP,
                recipient_id=r,
                alert_id=None,
                message_type="alert_yellow_red",
                template_name="tarupala_alert_catch",
                channel=NotificationChannel.PREVIEW,
                variables={"rata_rata": "10,3"},
                rendered_text="teks",
                status=NotificationStatus.QUEUED,
                attempt_count=0,
                next_attempt_at=NOW,
                created_at=NOW,
            )
            session.add(n)
            session.flush()
            ids.append(n.id)
    return ids


def run(engine: Engine, sender, now: datetime):
    with sessionmaker(bind=engine)() as session:
        return process_queue(session, sender, now)


class Flaky:
    def __init__(self, error: Exception) -> None:
        self.error = error
        self.calls: list[OutgoingMessage] = []

    def send(self, message: OutgoingMessage) -> SendResult:
        self.calls.append(message)
        raise self.error


def test_preview_sender_marks_queued_messages_sent(engine, queued):
    assert run(engine, PreviewSender(), NOW - timedelta(seconds=1)).sent == []  # not due yet
    result = run(engine, PreviewSender(), NOW)
    assert sorted(result.sent) == sorted(str(i) for i in queued)
    for n in notifications(engine):
        assert (n.status, n.channel, n.attempt_count, n.sent_at, n.error) == (
            NotificationStatus.SENT, NotificationChannel.PREVIEW, 1, NOW, None)  # fmt: skip
    assert run(engine, PreviewSender(), NOW + timedelta(seconds=2)).sent == []  # nothing sent twice


def test_transient_errors_retry_after_10_then_60_seconds_then_fail(engine, queued):
    sender = Flaky(TransientSendError("HTTP 503"))
    assert len(run(engine, sender, NOW).retried) == 3
    assert {n.next_attempt_at for n in notifications(engine)} == {NOW + timedelta(seconds=10)}
    assert run(engine, sender, NOW + timedelta(seconds=9)).retried == []  # waits for next_attempt_at
    assert len(run(engine, sender, NOW + timedelta(seconds=10)).retried) == 3
    assert {n.next_attempt_at for n in notifications(engine)} == {NOW + timedelta(seconds=70)}
    assert len(run(engine, sender, NOW + timedelta(seconds=70)).failed) == 3
    for n in notifications(engine):
        assert (n.status, n.attempt_count, n.error) == (NotificationStatus.FAILED, 3, "HTTP 503")
    assert len(sender.calls) == 9
    assert run(engine, sender, NOW + timedelta(hours=1)).failed == []


def test_permanent_error_fails_at_once(engine, queued):
    result = run(engine, Flaky(PermanentSendError("(#132001) Template name does not exist")), NOW)
    assert len(result.failed) == 3
    for n in notifications(engine):
        assert (n.status, n.attempt_count) == (NotificationStatus.FAILED, 1)
        assert n.error == "(#132001) Template name does not exist"


def test_message_of_a_resolved_alert_is_cancelled(engine, queued):
    alert_id = uuid.UUID("a0000000-0000-4000-8000-0000000000f1")  # fixture history alert, resolved
    with sessionmaker(bind=engine)() as session, session.begin():
        session.execute(update(Notification).where(Notification.id == queued[0]).values(alert_id=alert_id))
        assert session.get(Alert, alert_id).status == AlertStatus.RESOLVED
    result = run(engine, PreviewSender(), NOW)
    assert result.failed == [str(queued[0])]
    first = next(n for n in notifications(engine) if n.id == queued[0])
    assert (first.status, first.error, first.attempt_count) == (NotificationStatus.FAILED, CANCELLED, 0)


def test_two_workers_at_once_never_send_a_message_twice(engine, queued):
    """Worker A holds its claimed rows locked while it sends; worker B runs in the middle and gets nothing."""
    inner: list = []

    class SlowA:
        def __init__(self) -> None:
            self.sent: list[str] = []

        def send(self, message: OutgoingMessage) -> SendResult:
            if not inner:
                inner.append(run(engine, PreviewSender(), NOW))  # worker B, other session, same moment
            self.sent.append(message.notification_id)
            return SendResult(channel=NotificationChannel.PREVIEW)

    a = SlowA()
    result = run(engine, a, NOW)
    assert sorted(result.sent) == sorted(str(i) for i in queued)
    assert inner[0].sent == [] and inner[0].retried == [] and inner[0].failed == []
    assert sorted(a.sent) == sorted(str(i) for i in queued)


def test_the_recipient_number_reaches_the_sender_but_not_the_log(engine, queued, caplog):
    seen: list[str] = []

    class Spy:
        def send(self, message: OutgoingMessage) -> SendResult:
            seen.append(message.to_e164)
            return SendResult(channel=NotificationChannel.PREVIEW)

    caplog.set_level("INFO")
    run(engine, Spy(), NOW)
    assert all(p.startswith("+62") for p in seen)
    logged = " ".join(f"{r.getMessage()} {r.__dict__}" for r in caplog.records)
    assert not any(p in logged for p in seen)


def test_sender_selection_and_cloud_is_p1():
    assert isinstance(get_sender("preview"), PreviewSender)
    assert isinstance(get_sender("cloud"), CloudApiSender)
    with pytest.raises(PermanentSendError):
        CloudApiSender().send(OutgoingMessage("x", "+620", "t", "id", {}, "teks"))
    with pytest.raises(ValueError):
        get_sender("sms")


JKT_UTC = timedelta(hours=7)


@pytest.mark.parametrize(
    ("local", "demo_mode", "expected_local"),
    [
        (datetime(2026, 12, 16, 9, 0), False, datetime(2026, 12, 16, 9, 0)),
        (datetime(2026, 12, 16, 20, 59), False, datetime(2026, 12, 16, 20, 59)),
        (datetime(2026, 12, 16, 21, 0), False, datetime(2026, 12, 17, 6, 0)),
        (datetime(2026, 12, 17, 2, 30), False, datetime(2026, 12, 17, 6, 0)),
        (datetime(2026, 12, 17, 6, 0), False, datetime(2026, 12, 17, 6, 0)),
        (datetime(2026, 12, 16, 23, 0), True, datetime(2026, 12, 16, 23, 0)),  # demo_mode: no quiet hours
    ],
)
def test_quiet_hours(local, demo_mode, expected_local):
    now = (local - JKT_UTC).replace(tzinfo=UTC)
    got = first_attempt_at(now, "Asia/Jakarta", demo_mode)
    assert got.astimezone(UTC).replace(tzinfo=None) == expected_local - JKT_UTC
