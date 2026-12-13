"""Dashboard reads (A05, A11): getOverview, the series (catch weekly, rain daily, peat depth), listAlerts, getAlert,
listNotifications.

Simulated/offline come from the same functions as the rules (rule_snapshots.catch_snapshot / point_source,
rules.catch.running_week_average), so the dashboard never disagrees with an alert's evidence.
K46: a field_officer never receives message text (latest_notifications / notifications are always []).
"""

import logging
import time
import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.models import Alert, Cooperative, User
from app.models.enums import (
    AlertLevel,
    AlertStatus,
    AlertType,
    MonitoringPointKind,
    NotificationStatus,
    ReadingKind,
    UserRole,
)
from app.problems import ProblemError
from app.repositories import dashboard as repo
from app.repositories import rule_snapshots as snapshots
from app.rules.catch import running_week_average
from app.rules.intents import iso_week, week_bounds
from app.rules.peat import zone as peat_zone

logger = logging.getLogger(__name__)

OPEN_ALERTS_MAX = 10
LATEST_NOTIFICATIONS_MAX = 5
SLOW_OVERVIEW_MS = 250
PEAT_SERIES_MAX_POINTS = 500  # A11: a longer series is thinned to this many time buckets


def sees_messages(user: User) -> bool:
    """K46: field officers never see WhatsApp message text in the app."""
    return user.role != UserRole.FIELD_OFFICER


def _avg(value: Decimal | None) -> float | None:
    return None if value is None else round(float(value), 2)


def cooperative(session: Session, cooperative_id: uuid.UUID) -> Cooperative:
    coop = session.get(Cooperative, cooperative_id)
    if coop is None:
        raise ProblemError(404, "not_found", "Koperasi tidak ditemukan.")
    return coop


# ---------- serializers (dicts in contract shape) ----------


def alert_summary(alert: Alert, block_code: str | None, point_code: str | None) -> dict[str, Any]:
    return {
        "id": alert.id,
        "type": alert.type,
        "level": alert.level,
        "status": alert.status,
        "title": alert.title,
        "block_code": block_code,
        "monitoring_point_code": point_code,
        "opened_at": alert.opened_at,
        "last_triggered_at": alert.last_triggered_at,
        "trigger_count": alert.trigger_count,
        "involves_simulated": bool((alert.evidence or {}).get("simulated_points")),
    }


def notification(row: repo.NotificationRow) -> dict[str, Any]:
    n, recipient_id, name, role_label = row
    return {
        "id": n.id,
        "recipient": {"id": recipient_id, "name": name, "role_label": role_label},
        "alert_id": n.alert_id,
        "message_type": n.message_type,
        "template_name": n.template_name,
        "channel": n.channel,
        "status": n.status,
        "rendered_text": n.rendered_text,
        "attempt_count": n.attempt_count,
        "error": n.error,
        "sent_at": n.sent_at,
        "status_updated_at": n.status_updated_at,
        "created_at": n.created_at,
    }


# ---------- getOverview ----------


def overview(session: Session, cooperative_id: uuid.UUID, user: User, now: datetime) -> dict[str, Any]:
    started = time.perf_counter()
    coop = cooperative(session, cooperative_id)
    settings = snapshots.cooperative_settings(session, cooperative_id)
    threshold = settings.catch_yellow_per_trap_week
    tz = ZoneInfo(coop.timezone)

    snap = snapshots.catch_snapshot(session, cooperative_id, now)
    by_code = {s.code: s for s in snap.sentinels}
    avg = running_week_average(snap.sentinels)
    counted = [s for s in snap.sentinels if s.online]

    points = repo.active_points(session, cooperative_id)
    ids = [p.id for p, _ in points]
    last_at = repo.last_reading_at(session, ids)
    week_start, week_end = week_bounds(now, coop.timezone)
    local_day = now.astimezone(tz).date()
    day_start = datetime(local_day.year, local_day.month, local_day.day, tzinfo=tz).astimezone(UTC)
    day_end = day_start + timedelta(days=1)
    rain_ids = [p.id for p, _ in points if p.kind == MonitoringPointKind.RAIN_GAUGE]
    rain_today = repo.sum_since(session, rain_ids, ReadingKind.RAIN_MM, day_start, day_end) if rain_ids else {}
    rain_week = repo.sum_since(session, rain_ids, ReadingKind.RAIN_MM, week_start, week_end) if rain_ids else {}
    rule_settings = snapshots.rule_settings(settings)

    cards = []
    for point, block_code in points:
        card: dict[str, Any] = {
            "id": point.id,
            "code": point.code,
            "name": point.name,
            "kind": point.kind,
            "block_code": block_code,
            "last_reading_at": last_at.get(point.id),
            "catch": None,
            "rain": None,
            "peat": None,
        }
        sentinel = by_code.get(point.code) if point.kind == MonitoringPointKind.SENTINEL else None
        if sentinel is not None:
            card["is_simulated"] = sentinel.simulated
            card["is_offline"] = not sentinel.online
            card["catch"] = {"week_to_date": int(sentinel.catch), "above_threshold": sentinel.catch > threshold}
        else:
            device, online = snapshots.point_source(session, point.id, settings, now)
            card["is_simulated"] = device is not None and device.is_simulated
            card["is_offline"] = not online
            if point.kind == MonitoringPointKind.RAIN_GAUGE:
                card["rain"] = {
                    "today_mm": round(float(rain_today.get(point.id, 0)), 2),
                    "week_to_date_mm": round(float(rain_week.get(point.id, 0)), 2),
                }
            elif point.kind == MonitoringPointKind.PEAT_WELL:
                latest = repo.latest_reading(session, point.id, ReadingKind.WATER_DEPTH_CM)
                if latest is not None:
                    depth = Decimal(latest.value)
                    card["peat"] = {
                        "depth_cm": float(depth),
                        "zone": peat_zone(depth, rule_settings),
                        "measured_at": latest.measured_at,
                    }
        cards.append(card)

    unresolved = repo.unresolved_alerts(session, cooperative_id)
    counts = {level.value: 0 for level in AlertLevel}
    for alert, _, _ in unresolved:
        counts[alert.level.value] += 1

    latest = (
        [notification(r) for r in repo.latest_notifications(session, cooperative_id, LATEST_NOTIFICATIONS_MAX)]
        if sees_messages(user)
        else []
    )
    result = {
        "cooperative": {"id": coop.id, "name": coop.name, "timezone": coop.timezone, "demo_mode": settings.demo_mode},
        "server_time": now,
        "demo_mode": settings.demo_mode,
        "catch": {
            "week": iso_week(now, coop.timezone),
            "avg_per_trap": _avg(avg),
            "threshold": threshold,
            "above_threshold": avg is not None and avg > threshold,
            "sentinels_counted": len(counted),
            "offline_points": [s.code for s in snap.sentinels if not s.online],
        },
        "points": cards,
        "open_alerts": {
            "count_by_level": counts,
            "items": [alert_summary(a, b, p) for a, b, p in unresolved[:OPEN_ALERTS_MAX]],
        },
        "latest_notifications": latest,
    }
    elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
    log = logger.warning if elapsed_ms > SLOW_OVERVIEW_MS else logger.debug
    log("overview dihitung", extra={"duration_ms": elapsed_ms, "points": len(cards)})
    return result


# ---------- getCatchWeeklySeries ----------


def catch_weekly_series(session: Session, cooperative_id: uuid.UUID, weeks: int, now: datetime) -> dict[str, Any]:
    """`weeks` ISO weeks in the cooperative timezone, oldest first, ending with the running week."""
    coop = cooperative(session, cooperative_id)
    current_start_utc, _ = week_bounds(now, coop.timezone)
    current_monday = current_start_utc.astimezone(ZoneInfo(coop.timezone)).date()
    mondays = [current_monday - timedelta(weeks=weeks - 1 - i) for i in range(weeks)]
    return catch_series(session, coop, mondays, now)


def catch_series(
    session: Session, coop: Cooperative, mondays: list[date], now: datetime, *, live_running_week: bool = True
) -> dict[str, Any]:
    """CatchWeeklySeries for the ISO weeks starting on `mondays` (local dates, oldest first, none after the
    running week). Also used by the monthly report (weeks touching the month).

    Finished weeks: total / sentinels with at least one catch row that week (04 §3c); null without any.
    Running week: the same average as the overview and rule 4.1 (online sentinels), or, with
    `live_running_week=False` (printed report), like a finished week so the record never depends on which
    devices happen to be online when it is printed.
    """
    settings = snapshots.cooperative_settings(session, coop.id)
    tz = ZoneInfo(coop.timezone)
    snap = snapshots.catch_snapshot(session, coop.id, now)

    current_start_utc, current_end_utc = week_bounds(now, coop.timezone)
    current_monday = current_start_utc.astimezone(tz).date()
    totals = {}
    if mondays:
        first = datetime(mondays[0].year, mondays[0].month, mondays[0].day, tzinfo=tz).astimezone(UTC)
        totals = repo.weekly_catch(session, coop.id, coop.timezone, first, current_end_utc)

    sentinel_points = [
        (p, code) for p, code in repo.active_points(session, coop.id) if p.kind == MonitoringPointKind.SENTINEL
    ]
    simulated = {s.code: s.simulated for s in snap.sentinels}
    series = []
    for point, _ in sentinel_points:
        values: list[int | None] = []
        for monday in mondays:
            found = totals.get((point.id, datetime(monday.year, monday.month, monday.day)))
            values.append(None if found is None else int(found[0]))
        series.append(
            {
                "monitoring_point_id": point.id,
                "code": point.code,
                "is_simulated": simulated.get(point.code, False),
                "values": values,
            }
        )

    average: list[float | None] = []
    for i, monday in enumerate(mondays):
        if monday == current_monday and live_running_week:
            average.append(_avg(running_week_average(snap.sentinels)))
            continue
        with_data = [s["values"][i] for s in series if s["values"][i] is not None]
        average.append(round(sum(with_data) / len(with_data), 2) if with_data else None)

    return {
        "threshold": settings.catch_yellow_per_trap_week,
        "weeks": [iso_week(datetime(m.year, m.month, m.day, 12, tzinfo=tz), coop.timezone) for m in mondays],
        "average": average,
        "sentinels": series,
    }


# ---------- getRainDailySeries ----------


def rain_daily_series(session: Session, cooperative_id: uuid.UUID, days: int, now: datetime) -> dict[str, Any]:
    """`days` calendar days in the cooperative timezone, oldest first, ending today; one row per active rain gauge.

    A value is the day's sum of `rain_mm` (like `overview.rain.today_mm`, see `repo.sum_since`), `None` when the
    gauge has no reading that day. `is_simulated`: some reading of the gauge in the range came from a simulated
    device (K9).
    """
    coop = cooperative(session, cooperative_id)
    tz = ZoneInfo(coop.timezone)
    today = now.astimezone(tz).date()
    day_list = [today - timedelta(days=days - 1 - i) for i in range(days)]
    start = datetime(day_list[0].year, day_list[0].month, day_list[0].day, tzinfo=tz).astimezone(UTC)
    end = datetime(today.year, today.month, today.day, tzinfo=tz).astimezone(UTC) + timedelta(days=1)

    gauges = [p for p, _ in repo.active_points(session, cooperative_id) if p.kind == MonitoringPointKind.RAIN_GAUGE]
    gauges.sort(key=lambda p: p.code)
    sums = (
        repo.sum_by_day(session, [p.id for p in gauges], ReadingKind.RAIN_MM, start, end, coop.timezone)
        if gauges
        else {}
    )
    series = []
    for point in gauges:
        found = [sums.get((point.id, d)) for d in day_list]
        series.append(
            {
                "monitoring_point_id": point.id,
                "code": point.code,
                "is_simulated": any(f is not None and f[1] for f in found),
                "values_mm": [None if f is None else round(float(f[0]), 2) for f in found],
            }
        )
    return {"days": day_list, "gauges": series}


# ---------- getPeatDepthSeries ----------


def peat_depth_series(
    session: Session, cooperative_id: uuid.UUID, point_id: uuid.UUID, hours: int, now: datetime
) -> dict[str, Any]:
    """Depth readings of one peat well in the last `hours` hours, oldest first (thinned to the deepest reading of
    each of `PEAT_SERIES_MAX_POINTS` equal time buckets when longer), with the lines of rule 4.4."""
    point = repo.point_of_cooperative(session, cooperative_id, point_id)
    if point is None:
        raise ProblemError(404, "not_found", "Titik pantau tidak ditemukan.")
    if point.kind != MonitoringPointKind.PEAT_WELL:
        raise ProblemError(
            422,
            "validation_error",
            "Ada isian yang tidak sah.",
            [{"field": "monitoring_point_id", "message": "Bukan sumur pantau gambut."}],
        )
    settings = snapshots.rule_settings(snapshots.cooperative_settings(session, cooperative_id))
    rows, simulated = repo.peat_depth_readings(
        session, point.id, now - timedelta(hours=hours), now, PEAT_SERIES_MAX_POINTS
    )
    return {
        "monitoring_point_id": point.id,
        "code": point.code,
        "is_simulated": simulated,
        "warning_line_cm": settings.peat_warning_line_cm,
        "max_depth_cm": settings.peat_max_depth_cm,
        "readings": [{"measured_at": at, "depth_cm": float(depth)} for at, depth in rows],
    }


# ---------- alerts ----------


def list_alerts(
    session: Session,
    cooperative_id: uuid.UUID,
    *,
    statuses: list[AlertStatus],
    levels: list[AlertLevel],
    types: list[AlertType],
    before: datetime | None,
    limit: int,
) -> dict[str, Any]:
    rows, next_before = repo.alert_page(
        session, cooperative_id, statuses=statuses, levels=levels, types=types, before=before, limit=limit
    )
    return {"items": [alert_summary(a, b, p) for a, b, p in rows], "next_before": next_before}


def action(row: tuple[Any, str | None, str]) -> dict[str, Any]:
    a, block_code, performer = row
    return {
        "id": a.id,
        "alert_id": a.alert_id,
        "block_id": a.block_id,
        "block_code": block_code,
        "monitoring_point_id": a.monitoring_point_id,
        "action_type": a.action_type,
        "performed_at": a.performed_at,
        "performed_by": {"id": a.performed_by, "name": performer},
        "quantity": a.quantity,
        "unit": a.unit,
        "description": a.description,
        "created_at": a.created_at,
    }


def get_alert(session: Session, cooperative_id: uuid.UUID, alert_id: str, user: User) -> dict[str, Any]:
    try:
        parsed = uuid.UUID(alert_id)
    except ValueError:
        parsed = None
    row = None if parsed is None else repo.alert_with_codes(session, cooperative_id, parsed)
    if row is None:
        raise ProblemError(404, "not_found", "Peringatan tidak ditemukan.")
    alert, block_code, point_code = row
    names = repo.people(session, [u for u in (alert.acknowledged_by, alert.resolved_by) if u is not None])

    def person(user_id: uuid.UUID | None) -> dict[str, Any] | None:
        return None if user_id is None else {"id": user_id, "name": names.get(user_id, "")}

    actions = [action(row) for row in repo.alert_actions(session, alert.id)]
    messages = [notification(r) for r in repo.alert_notifications(session, alert.id)] if sees_messages(user) else []
    return {
        **alert_summary(alert, block_code, point_code),
        "block_id": alert.block_id,
        "monitoring_point_id": alert.monitoring_point_id,
        "device_id": alert.device_id,
        "dedupe_key": alert.dedupe_key,
        "period_key": alert.period_key,
        "evidence": alert.evidence,
        "latest_evidence": alert.latest_evidence,
        "escalated_at": alert.escalated_at,
        "acknowledged_at": alert.acknowledged_at,
        "acknowledged_by": person(alert.acknowledged_by),
        "resolved_at": alert.resolved_at,
        "resolved_by": person(alert.resolved_by),
        "resolution_note": alert.resolution_note,
        "actions": actions,
        "notifications": messages,
    }


# ---------- listNotifications ----------


def list_notifications(
    session: Session,
    cooperative_id: uuid.UUID,
    *,
    statuses: list[NotificationStatus],
    alert_id: uuid.UUID | None,
    before: datetime | None,
    limit: int,
) -> dict[str, Any]:
    rows, next_before = repo.notification_page(
        session, cooperative_id, statuses=statuses, alert_id=alert_id, before=before, limit=limit
    )
    return {"items": [notification(r) for r in rows], "next_before": next_before}
