"""Worker process (01 §2): periodic jobs (04 §6) and the WhatsApp queue. Jobs come in later tickets."""

import logging
import signal
import sys
from types import FrameType

from apscheduler.events import EVENT_SCHEDULER_STARTED, SchedulerEvent
from apscheduler.schedulers.blocking import BlockingScheduler

from app.config import get_settings
from app.db import get_sessionmaker
from app.logging_setup import setup_logging
from app.repositories import rule_snapshots
from app.senders import Sender, get_sender
from app.services import evaluation
from app.services.message_queue import process_queue
from app.timeutil import utc_now

logger = logging.getLogger("app.worker")


QUEUE_INTERVAL_S = 2
OFFLINE_CHECK_INTERVAL_S = 10  # 04 §6


def send_queue(sender: Sender) -> None:
    """One pass over the message queue (01 §3c). Errors are logged; the next tick tries again."""
    try:
        with get_sessionmaker()() as session:
            process_queue(session, sender, utc_now())
    except Exception:
        logger.exception("antrean pesan gagal diproses")


def check_offline() -> None:
    """4.9 every 10 s, one transaction per cooperative. Errors are logged; the next tick tries again."""
    now = utc_now()
    try:
        with get_sessionmaker()() as session:
            cooperative_ids = rule_snapshots.cooperative_ids(session)
        for cooperative_id in cooperative_ids:
            with get_sessionmaker()() as session, session.begin():
                evaluation.check_devices_offline(session, cooperative_id, now)
    except Exception:
        logger.exception("pemeriksaan perangkat offline gagal")


def build_scheduler(sender: Sender | None = None) -> BlockingScheduler:
    scheduler = BlockingScheduler(timezone="UTC", job_defaults={"coalesce": True, "misfire_grace_time": 3600})
    sender = sender or get_sender(get_settings().wa_sender)
    scheduler.add_job(
        send_queue,
        "interval",
        seconds=QUEUE_INTERVAL_S,
        args=[sender],
        id="message_queue",
        max_instances=1,
        misfire_grace_time=QUEUE_INTERVAL_S,
    )
    scheduler.add_job(
        check_offline,
        "interval",
        seconds=OFFLINE_CHECK_INTERVAL_S,
        id="device_offline",
        max_instances=1,
        misfire_grace_time=OFFLINE_CHECK_INTERVAL_S,
    )
    # Later tickets add: daily/weekly jobs per cooperative (P1).
    return scheduler


def main() -> None:
    setup_logging()
    logging.getLogger("apscheduler").setLevel(logging.WARNING)  # no "Running job" line every 2 s
    settings = get_settings()
    scheduler = build_scheduler()

    def _ready(_: SchedulerEvent) -> None:
        logger.info("worker siap", extra={"app_env": settings.app_env, "wa_sender": settings.wa_sender})

    def _stop(signum: int, _frame: FrameType | None) -> None:
        if not scheduler.running:  # signal before start, or a second signal (e.g. forwarded by `uv run`)
            sys.exit(0)
        logger.info("worker berhenti", extra={"signal": signal.Signals(signum).name})
        scheduler.shutdown(wait=False)

    scheduler.add_listener(_ready, EVENT_SCHEDULER_STARTED)
    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    scheduler.start()


if __name__ == "__main__":
    main()
