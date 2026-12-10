"""Worker process (01 §2): periodic jobs (04 §6) and the WhatsApp queue. Jobs come in later tickets."""

import logging
import signal
import sys
from types import FrameType

from apscheduler.events import EVENT_SCHEDULER_STARTED, SchedulerEvent
from apscheduler.schedulers.blocking import BlockingScheduler

from app.config import get_settings
from app.logging_setup import setup_logging

logger = logging.getLogger("app.worker")


def build_scheduler() -> BlockingScheduler:
    scheduler = BlockingScheduler(timezone="UTC", job_defaults={"coalesce": True, "misfire_grace_time": 3600})
    # Later tickets add: queue sender (2 s), offline check (10 s), daily/weekly jobs per cooperative.
    return scheduler


def main() -> None:
    setup_logging()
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
