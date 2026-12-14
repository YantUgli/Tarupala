"""Worker process (01 §2): periodic jobs (04 §6) and the WhatsApp queue. Every job writes its result to `job_runs`."""

import logging
import signal
import sys
from datetime import datetime
from types import FrameType

from apscheduler.events import EVENT_SCHEDULER_STARTED, SchedulerEvent
from apscheduler.schedulers.blocking import BlockingScheduler
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings, get_settings
from app.db import get_sessionmaker
from app.logging_setup import setup_logging
from app.repositories import rule_snapshots
from app.senders import Sender, get_sender
from app.services import evaluation, report_pdf, schedule
from app.services import job_runs as jobs
from app.services.message_queue import process_queue
from app.timeutil import utc_now

logger = logging.getLogger("app.worker")


QUEUE_INTERVAL_S = 2
OFFLINE_CHECK_INTERVAL_S = 10  # 04 §6
EVALUATION_TICK_S = 60  # daily 06:00 / weekly Monday 00:05 slots (04 §6); also the catch-up after a stop
MONTHLY_TICK_MINUTES = 15  # day-1 check of the monthly PDF (01 §3 table); idempotent, so also the retry


def send_queue(sender: Sender) -> None:
    """One pass over the message queue (01 §3c). Errors are logged; the next tick tries again."""
    now = utc_now()
    try:
        with get_sessionmaker()() as session:
            process_queue(session, sender, now)
    except Exception as exc:
        logger.exception("antrean pesan gagal diproses")
        jobs.record_safely(get_sessionmaker(), "message_queue", now, error=jobs.short_error(exc))
        return
    jobs.record_safely(get_sessionmaker(), "message_queue", now)


def check_offline() -> None:
    """4.9 every 10 s, one transaction per cooperative. Errors are logged; the next tick tries again."""
    now = utc_now()
    try:
        with get_sessionmaker()() as session:
            cooperative_ids = rule_snapshots.cooperative_ids(session)
        for cooperative_id in cooperative_ids:
            with get_sessionmaker()() as session, session.begin():
                evaluation.check_devices_offline(session, cooperative_id, now)
    except Exception as exc:
        logger.exception("pemeriksaan perangkat offline gagal")
        jobs.record_safely(get_sessionmaker(), "device_offline", now, error=jobs.short_error(exc))
        return
    jobs.record_safely(get_sessionmaker(), "device_offline", now)


def run_scheduled_evaluations(
    now: datetime | None = None,
    factory: sessionmaker[Session] | None = None,
    settings: Settings | None = None,
) -> list[str]:
    """04 §6: daily 06:00 and weekly Monday 00:05 in each cooperative's timezone, once per period (also after the
    worker was down). Takes `now` so tests need not wait (rule 5). Returns what ran."""
    try:
        return schedule.run_due(factory or get_sessionmaker(), now or utc_now(), settings or get_settings())
    except Exception:
        logger.exception("jadwal evaluasi gagal dijalankan")
        return []


def run_monthly_reports(
    now: datetime | None = None,
    factory: sessionmaker[Session] | None = None,
    settings: Settings | None = None,
) -> list[str]:
    """K26: day 1, 07:00 cooperative time. Takes `now` so tests need not wait for the 1st (rule 5).

    One transaction per cooperative; a failed render is logged and the next tick (every MONTHLY_TICK_MINUTES)
    tries again for the rest of that day. Returns "<cooperative_id>:<period>" for what was handled.
    """
    now = now or utc_now()
    factory = factory or get_sessionmaker()
    settings = settings or get_settings()
    handled: list[str] = []
    errors: list[str] = []
    try:
        with factory() as session:
            cooperative_ids = rule_snapshots.cooperative_ids(session)
    except Exception as exc:
        logger.exception("rekap bulanan: daftar koperasi gagal dibaca")
        jobs.record_safely(factory, "monthly_report", now, error=jobs.short_error(exc))
        return handled
    for cooperative_id in cooperative_ids:
        try:
            with factory() as session:
                period = report_pdf.run_monthly(session, cooperative_id, now, settings)
            if period is not None:
                handled.append(f"{cooperative_id}:{period}")
        except Exception as exc:
            logger.exception("rekap bulanan gagal dibuat", extra={"cooperative_id": str(cooperative_id)})
            errors.append(jobs.short_error(exc))
    jobs.record_safely(factory, "monthly_report", now, error=errors[0] if errors else None)
    return handled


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
    scheduler.add_job(
        run_monthly_reports,
        "cron",
        minute=f"*/{MONTHLY_TICK_MINUTES}",
        id="monthly_report",
        max_instances=1,
        misfire_grace_time=MONTHLY_TICK_MINUTES * 60,
    )
    scheduler.add_job(
        run_scheduled_evaluations,
        "interval",
        seconds=EVALUATION_TICK_S,
        id="evaluations",
        max_instances=1,
        misfire_grace_time=EVALUATION_TICK_S,
    )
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
