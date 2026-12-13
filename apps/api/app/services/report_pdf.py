"""Monthly report as PDF (A09, 06 §5, 01 §3e): Jinja2 + WeasyPrint over the same data as getMonthlyReportData.

Numbers come from `reports.monthly_report` only; this module formats them (whatsapp/templates.py functions, comma
decimals) and never recomputes. Files live at `REPORTS_DIR/<cooperative_id>/<YYYY-MM>.pdf`, written to a temporary
file and renamed, one `monthly_reports` row per (cooperative, period). Rendering is synchronous: the API route
runs in FastAPI's threadpool, the worker calls it directly.
"""

import logging
import os
import uuid
from datetime import UTC, date, datetime, time
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from jinja2 import Environment, FileSystemLoader, select_autoescape
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import MonthlyReport
from app.problems import ProblemError
from app.repositories import demo as demo_repo
from app.repositories import reports as repo
from app.schemas.reports import MonthlyReportData
from app.services import dashboard, messages, reports
from app.spec import load_templates

logger = logging.getLogger(__name__)

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates" / "report"
TEMPLATE_NAME = "monthly.html.j2"
AUTO_HOUR = time(7, 0)  # 01 §3 schedule: day 1, 07:00 cooperative time

LEVEL_WORDS = {"yellow": "Kuning", "red": "Merah"}
ACTION_LABELS = {
    "inspection": "Pemeriksaan",
    "larvae_collection": "Pengumpulan larva",
    "breeding_site_destroyed": "Pembongkaran tempat berbiak",
    "insecticide_applied": "Aplikasi insektisida",
    "pheromone_replaced": "Penggantian feromon",
    "replanting": "Penanaman ulang",
    "trap_maintenance": "Perawatan perangkap",
    "other": "Lainnya",
}
DASH = "–"


def _env() -> Environment:
    return Environment(loader=FileSystemLoader(TEMPLATE_DIR), autoescape=select_autoescape(["html", "j2"]))


def month_label(period: str) -> str:
    year, month = (int(p) for p in period.split("-"))
    return load_templates().fmt_month(year, month)


def _clock(value: datetime, tz: ZoneInfo) -> str:
    return f"{value.astimezone(tz):%H.%M}"


def _when(value: datetime, tz: ZoneInfo) -> str:
    t = load_templates()
    local = value.astimezone(tz)
    return f"{t.fmt_date(local.date())} {_clock(value, tz)}"


def build_context(report: MonthlyReportData) -> dict[str, Any]:
    """Pre-formatted values for the template: it only lays them out."""
    t = load_templates()
    tz = ZoneInfo(report.cooperative.timezone)
    s = report.summary
    coop = report.cooperative

    alerts = [
        {
            "opened": _when(a.opened_at, tz),
            "level": LEVEL_WORDS.get(a.level.value, a.level.value),
            "title": a.title,
            "place": " / ".join(p for p in (a.block_code, a.monitoring_point_code) if p) or DASH,
            "resolved": a.follow_up == "resolved",
            "note": a.resolution_note,
            "simulated": a.involves_simulated,
        }
        for a in report.alerts
    ]
    actions = [
        {
            "when": _when(a.performed_at, tz),
            "type": ACTION_LABELS.get(a.action_type.value, a.action_type.value),
            "block": a.block_code or DASH,
            "quantity": DASH if a.quantity is None else f"{t.fmt_num(a.quantity)} {a.unit or ''}".strip(),
            "by": a.performed_by.name,
            "description": a.description,
        }
        for a in report.actions
    ]
    surveys = [
        {
            "date": t.fmt_date(c.surveyed_at),
            "block": c.block_code,
            "observed": c.palms_observed,
            "attacked": c.palms_attacked,
            "area": t.fmt_num(c.area_observed_ha),
            "per_ha": t.fmt_dec(c.attacked_palms_per_ha),
            "frond": DASH if c.damaged_frond_pct is None else f"{t.fmt_dec(c.damaged_frond_pct)}%",
            "by": c.surveyor.name,
        }
        for c in report.census_surveys
    ]

    series = report.catch_weekly
    top = max([v for v in series.average if v is not None] + [float(series.threshold)], default=1.0) or 1.0
    weeks = []
    for i, label in enumerate(series.weeks):
        year, week = label.split("-W")
        monday = date.fromisocalendar(int(year), int(week), 1)
        sunday = date.fromisocalendar(int(year), int(week), 7)
        avg = series.average[i]
        weeks.append(
            {
                "label": t.fmt_range(monday, sunday),
                "average": DASH if avg is None else t.fmt_dec(avg),
                "cells": [DASH if sen.values[i] is None else sen.values[i] for sen in series.sentinels],
                "bar": None if avg is None else round(avg / top * 100),
            }
        )

    rain = DASH if s.rain_total_mm is None else f"{t.fmt_dec(s.rain_total_mm, 2)} mm"
    has_simulated = any(a["simulated"] for a in alerts) or any(sen.is_simulated for sen in series.sentinels)
    generated = report.generated_at.astimezone(tz)
    return {
        "month_label": month_label(report.period),
        "coop": {
            "name": coop.name,
            "location": f"{coop.district}, {coop.province}",
            "area": t.fmt_num(coop.total_area_ha),
        },
        "generated_label": f"{t.fmt_date(generated.date())} pukul {generated:%H.%M} {generated:%Z}",
        "has_simulated": has_simulated,
        "summary_rows": [
            ("Peringatan kuning dan merah", s.alerts_total),
            ("Sudah ditindaklanjuti", s.alerts_resolved),
            ("Belum ditindaklanjuti", s.alerts_unresolved),
            ("Tindakan PHT tercatat", s.actions_total),
            ("Isian sensus", s.census_total),
            ("Total tangkapan kumbang (ekor)", s.catch_total),
            ("Total curah hujan", rain),
        ],
        "alerts": alerts,
        "actions": actions,
        "surveys": surveys,
        "weeks": weeks,
        "sentinels": [{"code": sen.code, "simulated": sen.is_simulated} for sen in series.sentinels],
        "threshold": series.threshold,
    }


def render_html(report: MonthlyReportData) -> str:
    return _env().get_template(TEMPLATE_NAME).render(**build_context(report))


def render_pdf(report: MonthlyReportData) -> bytes:
    from weasyprint import HTML  # imported late: loads pango, which the API start-up does not need

    return HTML(string=render_html(report), base_url=str(TEMPLATE_DIR)).write_pdf()


# ---------- files ----------


def relative_path(cooperative_id: uuid.UUID, period: str) -> str:
    return f"{cooperative_id}/{period}.pdf"


def _inside(reports_dir: Path, relative: str) -> Path:
    root = reports_dir.resolve()
    path = (root / relative).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"path {relative} is outside REPORTS_DIR")
    return path


def write_atomic(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        tmp.write_bytes(content)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def download_url(cooperative_id: uuid.UUID, period: str) -> str:
    return f"/api/v1/cooperatives/{cooperative_id}/reports/monthly/{period}/pdf"


def serialize(row: MonthlyReport, user: Any) -> dict[str, Any]:
    return {
        "id": row.id,
        "period": row.period,
        "generated_at": row.generated_at,
        "generated_by": None if user is None else {"id": user.id, "name": user.name},
        "download_url": download_url(row.cooperative_id, row.period),
    }


def list_files(session: Session, cooperative_id: uuid.UUID) -> list[dict[str, Any]]:
    return [serialize(row, user) for row, user in repo.report_rows(session, cooperative_id)]


def generate(
    session: Session,
    cooperative_id: uuid.UUID,
    period: str,
    now: datetime,
    settings: Settings,
    *,
    generated_by: uuid.UUID | None,
) -> dict[str, Any]:
    """Render now and store; one row per (cooperative, period): again = overwrite file and row. Commits."""
    data = reports.monthly_report(session, cooperative_id, period, now)
    report = MonthlyReportData.model_validate(data)
    pdf = render_pdf(report)
    relative = relative_path(cooperative_id, period)
    write_atomic(_inside(settings.reports_dir, relative), pdf)

    summary = report.summary.model_dump(mode="json")
    row = repo.report_row(session, cooperative_id, period)
    if row is None:
        row = MonthlyReport(cooperative_id=cooperative_id, period=period)
        session.add(row)
    row.generated_at = now
    row.generated_by = generated_by
    row.file_path = relative
    row.summary = summary
    session.commit()
    logger.info("rekap PDF dibuat", extra={"cooperative_id": str(cooperative_id), "period": period})
    return serialize(row, repo.user_row(session, generated_by))


def file_path(session: Session, cooperative_id: uuid.UUID, period: str, settings: Settings) -> Path:
    row = repo.report_row(session, cooperative_id, period)
    path = None if row is None else _inside(settings.reports_dir, row.file_path)
    if path is None or not path.is_file():
        raise ProblemError(404, "not_found", "PDF rekap bulan ini belum dibuat.")
    return path


# ---------- monthly schedule and reminder ----------


def reminder_variables(summary: dict[str, Any], period: str) -> dict[str, str]:
    """05 §3.2: `4 (1 sudah ditindaklanjuti, 3 belum)` / `2 kegiatan` / `1 kali`, or the empty words."""
    total = summary["alerts_total"]
    alerts = (
        f"{total} ({summary['alerts_resolved']} sudah ditindaklanjuti, {summary['alerts_unresolved']} belum)"
        if total
        else "tidak ada"
    )
    return {
        "bulan": month_label(period),
        "peringatan": alerts,
        "tindakan": f"{summary['actions_total']} kegiatan" if summary["actions_total"] else "tidak ada",
        "sensus": f"{summary['census_total']} kali" if summary["census_total"] else "belum ada",
    }


def previous_period(local_day: date) -> str:
    year, month = (local_day.year - 1, 12) if local_day.month == 1 else (local_day.year, local_day.month - 1)
    return f"{year:04d}-{month:02d}"


def run_monthly(session: Session, cooperative_id: uuid.UUID, now: datetime, settings: Settings) -> str | None:
    """Day 1 from 07:00 cooperative time: PDF of the previous month, then one reminder per recipient.

    Safe to call on every tick: the PDF is made once (a row generated since 07:00 counts, so a manual
    re-creation is never overwritten by the schedule) and reminders are deduplicated per recipient and month.
    Returns the period handled, or None when it is not time yet.
    """
    coop = dashboard.cooperative(session, cooperative_id)
    tz = ZoneInfo(coop.timezone)
    local = now.astimezone(tz)
    if local.day != 1 or local.time() < AUTO_HOUR:
        return None
    period = previous_period(local.date())
    window_start = datetime.combine(local.date(), AUTO_HOUR, tzinfo=tz).astimezone(UTC)
    row = repo.report_row(session, cooperative_id, period)
    if row is None or row.generated_at < window_start:
        generate(session, cooperative_id, period, now, settings, generated_by=None)
        row = repo.report_row(session, cooperative_id, period)
    assert row is not None
    messages.queue_monthly_report_messages(
        session,
        cooperative_id,
        reminder_variables(row.summary, period),
        now=now,
        timezone=coop.timezone,
        demo_mode=demo_repo.demo_mode(session, cooperative_id),
        settings=settings,
    )
    session.commit()
    return period
