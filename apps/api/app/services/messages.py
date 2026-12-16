"""WhatsApp messages of alerts (05): variables from the alert evidence, text from whatsapp/templates.py only.

`queue_alert_messages` inserts one `queued` notification per subscribed recipient in the caller's transaction
(01 §3a step 3); the worker sends them (app/services/message_queue.py).
"""

import uuid
from datetime import date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import select as _select
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import Alert, Notification
from app.models import Block as _Block
from app.models.enums import AlertLevel, AlertType, NotificationChannel, NotificationStatus
from app.repositories import alerts as repo
from app.repositories import reports as report_repo
from app.spec import load_templates

ALERT_MESSAGE_TYPE = "alert_yellow_red"
TEMPLATE_BY_TYPE = {
    AlertType.CATCH_YELLOW: "tarupala_alert_catch",
    AlertType.CENSUS_RED: "tarupala_alert_census",
    AlertType.PEAT_WATER_LOW: "tarupala_alert_peat",
}
TREND_TEMPLATE = "tarupala_alert_catch_trend"  # 05 §3: 4.2 says "rising", not "this week is over the threshold"
RISK_TEMPLATE, RISK_MESSAGE_TYPE = "tarupala_risk_period", "risk_period_notice"
CENSUS_REMINDER_TEMPLATE, CENSUS_REMINDER_MESSAGE_TYPE = "tarupala_census_reminder", "census_reminder"
PHEROMONE_REMINDER_TEMPLATE, PHEROMONE_REMINDER_MESSAGE_TYPE = "tarupala_pheromone_reminder", "pheromone_reminder"
LEVEL_WORD = {AlertLevel.YELLOW: "KUNING", AlertLevel.RED: "MERAH"}
PEAT_ZONE_WORDS = {"near_limit": "mendekati batas", "over_limit": "melewati batas"}
QUIET_FROM, QUIET_UNTIL = time(21, 0), time(6, 0)  # 05 §5 [H]


def catch_variables(evidence: dict[str, Any]) -> dict[str, str]:
    t = load_templates()
    top = next(p for p in evidence["points"] if p["code"] == evidence["top_point"])
    counted = [p["code"] for p in evidence["points"] if p["code"] not in evidence["offline_points"]]
    return {
        "rata_rata": t.fmt_dec(evidence["avg_per_trap"]),
        "ambang": t.fmt_num(evidence["thresholds"]["catch_yellow_per_trap_week"]),
        "titik": f"sentinel {top['code']} blok {top['block']}",
        "jumlah": t.fmt_num(top["catch"]),
        "sumber": t.fmt_source(evidence["simulated_points"], counted),
    }


def is_trend(alert_type: AlertType, evidence: dict[str, Any]) -> bool:
    """A new yellow from 4.2 (evidence trigger exactly ["rising"]) uses the trend text."""
    return alert_type == AlertType.CATCH_YELLOW and evidence.get("trigger") == ["rising"]


def trend_variables(evidence: dict[str, Any]) -> dict[str, str]:
    t = load_templates()
    year, week = evidence["weeks"][-1].split("-W")
    monday = date.fromisocalendar(int(year), int(week), 1)
    top = next(p for p in evidence["points"] if p["code"] == evidence["top_point"])
    counted = [p["code"] for p in evidence["points"] if p["code"] not in evidence["offline_points"]]
    return {
        "awal": t.fmt_dec(evidence["avgs"][0]),
        "akhir": t.fmt_dec(evidence["avgs"][-1]),
        "minggu": t.fmt_range(monday, monday + timedelta(days=6)),
        "titik": f"sentinel {top['code']} blok {top['block']}",
        "sumber": t.fmt_source(evidence["simulated_points"], counted),
    }


def census_variables(evidence: dict[str, Any], block_code: str) -> dict[str, str]:
    t = load_templates()
    thresholds = evidence["thresholds"]
    findings = []
    if "damaged_frond_pct" in evidence["triggered_by"]:
        findings.append(
            f"{t.fmt_dec(evidence['damaged_frond_pct'])}% pelepah segar rusak "
            f"(ambang {t.fmt_num(thresholds['census_red_frond_pct'])}%)"
        )
    if "attacked_palms_per_ha" in evidence["triggered_by"]:
        findings.append(
            f"{t.fmt_dec(evidence['attacked_palms_per_ha'])} pokok terserang per ha "
            f"(ambang {t.fmt_num(thresholds['census_red_palms_per_ha'])})"
        )
    surveyed = datetime.fromisoformat(evidence["surveyed_at"]).date()
    return {"tanggal": t.fmt_date(surveyed), "blok": block_code, "temuan": " dan ".join(findings)}


def peat_variables(evidence: dict[str, Any], level: AlertLevel, point_code: str, block_code: str) -> dict[str, str]:
    t = load_templates()
    return {
        "level": LEVEL_WORD[level],
        "titik": f"{point_code} blok {block_code}",
        "kedalaman": t.fmt_num(evidence["readings"][-1]["depth_cm"]),
        "keterangan": PEAT_ZONE_WORDS[evidence["zone"]],
        "sumber": t.fmt_source(evidence.get("simulated_points", []), [point_code]),
    }


def alert_variables(session: Session, alert: Alert, evidence: dict[str, Any]) -> dict[str, str]:
    if is_trend(alert.type, evidence):
        return trend_variables(evidence)
    if alert.type == AlertType.CATCH_YELLOW:
        return catch_variables(evidence)
    if alert.type == AlertType.CENSUS_RED:
        assert alert.block_id is not None
        return census_variables(evidence, repo.block_code(session, alert.block_id))
    if alert.type == AlertType.PEAT_WATER_LOW:
        assert alert.monitoring_point_id is not None
        point, block = repo.point_with_block_code(session, alert.monitoring_point_id)
        return peat_variables(evidence, alert.level, point.code, block)
    raise ValueError(f"no P0 message for alert type {alert.type}")


def first_attempt_at(now: datetime, timezone: str, demo_mode: bool) -> datetime:
    """05 §5 quiet hours: messages made 21:00–06:00 local wait until 06:00; off while demo_mode is on."""
    if demo_mode:
        return now
    tz = ZoneInfo(timezone)
    local = now.astimezone(tz)
    if QUIET_UNTIL <= local.time() < QUIET_FROM:
        return now
    day = local.date() if local.time() < QUIET_UNTIL else local.date() + timedelta(days=1)
    return datetime.combine(day, QUIET_UNTIL, tzinfo=tz)


def queue_alert_messages(
    session: Session,
    alert: Alert,
    evidence: dict[str, Any],
    *,
    now: datetime,
    timezone: str,
    demo_mode: bool,
    settings: Settings,
) -> list[Notification]:
    """One queued row per recipient for a new or escalated alert (04 §5c). Yellow/red are never merged (05 §6)."""
    template = TREND_TEMPLATE if is_trend(alert.type, evidence) else TEMPLATE_BY_TYPE.get(alert.type)
    if template is None:  # high_risk_period goes through queue_risk_period_messages (merged per recipient)
        return []
    recipients = repo.subscribed_recipients(session, alert.cooperative_id, ALERT_MESSAGE_TYPE)
    if not recipients:
        return []
    variables = alert_variables(session, alert, evidence)
    text = load_templates().render(template, variables)
    channel = NotificationChannel.PREVIEW if settings.wa_sender == "preview" else NotificationChannel.WHATSAPP
    attempt_at = first_attempt_at(now, timezone, demo_mode)
    return repo.add_notifications(
        session,
        [
            {
                "cooperative_id": alert.cooperative_id,
                "recipient_id": r.id,
                "alert_id": alert.id,
                "message_type": ALERT_MESSAGE_TYPE,
                "template_name": template,
                "channel": channel,
                "variables": variables,
                "rendered_text": text,
                "status": NotificationStatus.QUEUED,
                "attempt_count": 0,
                "next_attempt_at": attempt_at,
                "created_at": now,
            }
            for r in recipients
        ],
    )


def queue_monthly_report_messages(
    session: Session,
    cooperative_id: uuid.UUID,
    variables: dict[str, str],
    *,
    now: datetime,
    timezone: str,
    demo_mode: bool,
    settings: Settings,
) -> list[Notification]:
    """05 §3.1 `tarupala_monthly_report`: one queued row per subscribed recipient, once per recipient and month.

    Recipients that already have this month's reminder are skipped, so re-running the schedule or making the
    PDF again never sends it twice. Does not commit.
    """
    template = "tarupala_monthly_report"
    message_type = "monthly_ipm_report"
    recipients = [
        r
        for r in repo.subscribed_recipients(session, cooperative_id, message_type)
        if not report_repo.has_reminder(session, r.id, template, variables["bulan"])
    ]
    if not recipients:
        return []
    text = load_templates().render(template, variables)
    channel = NotificationChannel.PREVIEW if settings.wa_sender == "preview" else NotificationChannel.WHATSAPP
    attempt_at = first_attempt_at(now, timezone, demo_mode)
    return repo.add_notifications(
        session,
        [
            {
                "cooperative_id": cooperative_id,
                "recipient_id": r.id,
                "alert_id": None,
                "message_type": message_type,
                "template_name": template,
                "channel": channel,
                "variables": variables,
                "rendered_text": text,
                "status": NotificationStatus.QUEUED,
                "attempt_count": 0,
                "next_attempt_at": attempt_at,
                "created_at": now,
            }
            for r in recipients
        ],
    )


def queue_risk_period_messages(
    session: Session,
    alerts: list[Alert],
    *,
    now: datetime,
    timezone: str,
    demo_mode: bool,
    settings: Settings,
) -> list[Notification]:
    """05 §3.1 `tarupala_risk_period` for the notices one daily run created (05 §6).

    Notices with the same `bulan` and `sampai` become one message per recipient ("B3 dan B4"); different ones stay
    separate. A merged message has `alert_id` null, a single one keeps its alert. Does not commit."""
    if not alerts:
        return []
    t = load_templates()
    groups: dict[tuple[int, str], list[Alert]] = {}
    for alert in sorted(alerts, key=lambda a: repo.block_code(session, a.block_id) if a.block_id else ""):
        key = (alert.evidence["month_no"], alert.evidence["ends_on"])
        groups.setdefault(key, []).append(alert)
    recipients = repo.subscribed_recipients(session, alerts[0].cooperative_id, RISK_MESSAGE_TYPE)
    if not recipients:
        return []
    channel = NotificationChannel.PREVIEW if settings.wa_sender == "preview" else NotificationChannel.WHATSAPP
    attempt_at = first_attempt_at(now, timezone, demo_mode)
    rows = []
    for (month_no, ends_on), members in groups.items():
        codes = [repo.block_code(session, a.block_id) for a in members if a.block_id]
        variables = {
            "blok": t.fmt_list(codes),
            "bulan": str(month_no),
            "sampai": t.fmt_date(date.fromisoformat(ends_on)),
        }
        text = t.render(RISK_TEMPLATE, variables)
        for r in recipients:
            rows.append(
                {
                    "cooperative_id": members[0].cooperative_id,
                    "recipient_id": r.id,
                    "alert_id": members[0].id if len(members) == 1 else None,
                    "message_type": RISK_MESSAGE_TYPE,
                    "template_name": RISK_TEMPLATE,
                    "channel": channel,
                    "variables": variables,
                    "rendered_text": text,
                    "status": NotificationStatus.QUEUED,
                    "attempt_count": 0,
                    "next_attempt_at": attempt_at,
                    "created_at": now,
                }
            )
    return repo.add_notifications(session, rows)


def queue_census_reminder_messages(
    session: Session,
    alerts: list[Alert],
    *,
    now: datetime,
    timezone: str,
    demo_mode: bool,
    settings: Settings,
) -> list[Notification]:
    """05 §3.1 `tarupala_census_reminder` for the census_due notices one daily run created (05 §6).

    All notices created in one run share one message per recipient: `daftar_blok` lists the block codes,
    `terakhir` is the oldest last_surveyed_at among them (or 'belum ada'). A single notice keeps its alert_id;
    merged messages have alert_id null. Does not commit."""
    if not alerts:
        return []
    t = load_templates()
    # All census_due notices created in one run share one message (05 §6: same template, same run)
    oldest_surveyed: date | None = None
    for alert in alerts:
        ev = alert.evidence
        ls = ev.get("last_surveyed_at")
        if ls is None:
            oldest_surveyed = None  # any None means "belum ada"
            break
        d = date.fromisoformat(ls)
        if oldest_surveyed is None or d < oldest_surveyed:
            oldest_surveyed = d

    codes = sorted(repo.block_code(session, a.block_id) for a in alerts if a.block_id)
    variables = {
        "daftar_blok": t.fmt_blocks(codes),
        "terakhir": t.fmt_date(oldest_surveyed) if oldest_surveyed is not None else "belum ada",
    }
    text = t.render(CENSUS_REMINDER_TEMPLATE, variables)
    recipients = repo.subscribed_recipients(session, alerts[0].cooperative_id, CENSUS_REMINDER_MESSAGE_TYPE)
    if not recipients:
        return []
    channel = NotificationChannel.PREVIEW if settings.wa_sender == "preview" else NotificationChannel.WHATSAPP
    attempt_at = first_attempt_at(now, timezone, demo_mode)
    rows = []
    for r in recipients:
        rows.append(
            {
                "cooperative_id": alerts[0].cooperative_id,
                "recipient_id": r.id,
                "alert_id": alerts[0].id if len(alerts) == 1 else None,
                "message_type": CENSUS_REMINDER_MESSAGE_TYPE,
                "template_name": CENSUS_REMINDER_TEMPLATE,
                "channel": channel,
                "variables": variables,
                "rendered_text": text,
                "status": NotificationStatus.QUEUED,
                "attempt_count": 0,
                "next_attempt_at": attempt_at,
                "created_at": now,
            }
        )
    return repo.add_notifications(session, rows)


def queue_pheromone_reminder_messages(
    session: Session,
    alerts: list[Alert],
    *,
    now: datetime,
    timezone: str,
    demo_mode: bool,
    settings: Settings,
) -> list[Notification]:
    """05 §3.1 `tarupala_pheromone_reminder` for the pheromone_due notices one daily run created (05 §6).

    Notices with period_key='none' (no replacement record) only create a dashboard notice, no WhatsApp message
    (05 §3.2). The rest share one message per recipient: `daftar_blok` is all blocks or the block list,
    `tanggal` is the earliest due date. A single notice keeps its alert_id. Does not commit."""
    if not alerts:
        return []
    # Exclude notices with no replacement record (period_key = "none") from the message
    alerts_with_basis = [a for a in alerts if a.period_key != "none"]
    if not alerts_with_basis:
        return []
    t = load_templates()
    earliest_due: date = min(date.fromisoformat(a.evidence["due_date"]) for a in alerts_with_basis)
    all_codes = sorted(repo.block_code(session, a.block_id) for a in alerts_with_basis if a.block_id)

    # Check if these blocks cover all active blocks of the cooperative
    all_active_codes = sorted(
        session.scalars(_select(_Block.code).where(_Block.cooperative_id == alerts_with_basis[0].cooperative_id))
    )
    all_blocks = set(all_codes) == set(all_active_codes)
    daftar_blok = t.fmt_blocks(all_codes, all_blocks=all_blocks)

    variables = {
        "daftar_blok": daftar_blok,
        "tanggal": t.fmt_date(earliest_due),
    }
    text = t.render(PHEROMONE_REMINDER_TEMPLATE, variables)
    coop_id = alerts_with_basis[0].cooperative_id
    recipients = repo.subscribed_recipients(session, coop_id, PHEROMONE_REMINDER_MESSAGE_TYPE)
    if not recipients:
        return []
    channel = NotificationChannel.PREVIEW if settings.wa_sender == "preview" else NotificationChannel.WHATSAPP
    attempt_at = first_attempt_at(now, timezone, demo_mode)
    rows = []
    for r in recipients:
        rows.append(
            {
                "cooperative_id": coop_id,
                "recipient_id": r.id,
                "alert_id": alerts_with_basis[0].id if len(alerts_with_basis) == 1 else None,
                "message_type": PHEROMONE_REMINDER_MESSAGE_TYPE,
                "template_name": PHEROMONE_REMINDER_TEMPLATE,
                "channel": channel,
                "variables": variables,
                "rendered_text": text,
                "status": NotificationStatus.QUEUED,
                "attempt_count": 0,
                "next_attempt_at": attempt_at,
                "created_at": now,
            }
        )
    return repo.add_notifications(session, rows)
