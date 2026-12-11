"""getMonthlyReportData (01 §3e): the core structure of the contract only; 06-rekap-ispo.md is not written yet.

Definitions (month = calendar month in the cooperative timezone, A06):
- `alerts`: yellow and red alerts opened in the month, oldest first; `alerts_total` counts them.
- `alerts_resolved`: those with status resolved; `alerts_unresolved`: the rest, acknowledged included (K22).
- `actions`: actions performed in the month; `census_surveys`: surveys whose `surveyed_at` is in the month.
- `catch_total`, `rain_total_mm`: sums of normalised readings measured in the month (rain null without any).
- `catch_weekly`: ISO weeks touching the month, up to the running week (a future month has none). Every
  week's average, the running one included, is total / sentinels with catch rows that week (not "online now").
"""

import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.models.enums import AlertStatus, ReadingKind
from app.repositories import census as census_repo
from app.repositories import reports as repo
from app.rules.intents import week_bounds
from app.services import census, dashboard


def _month(period: str) -> tuple[date, date]:
    """First day of the month and first day of the next month."""
    year, month = (int(p) for p in period.split("-"))
    first = date(year, month, 1)
    return first, date(year + month // 12, month % 12 + 1, 1)


def _utc(day: date, tz: ZoneInfo) -> datetime:
    return datetime(day.year, day.month, day.day, tzinfo=tz).astimezone(UTC)


def monthly_report(session: Session, cooperative_id: uuid.UUID, period: str, now: datetime) -> dict[str, Any]:
    coop = dashboard.cooperative(session, cooperative_id)
    tz = ZoneInfo(coop.timezone)
    first, next_first = _month(period)
    start, end = _utc(first, tz), _utc(next_first, tz)

    alerts = []
    for alert, block_code, point_code in repo.alerts_opened(session, cooperative_id, start, end):
        resolved = alert.status == AlertStatus.RESOLVED
        alerts.append(
            {
                **dashboard.alert_summary(alert, block_code, point_code),
                "follow_up": "resolved" if resolved else "unresolved",
                "resolution_note": alert.resolution_note,
            }
        )
    actions = [dashboard.action(row) for row in repo.actions_performed(session, cooperative_id, start, end)]
    surveys = [
        census.serialize(row)
        for row in census_repo.surveys_between(session, cooperative_id, first, next_first - timedelta(days=1))
    ]
    catch_total = repo.reading_total(session, cooperative_id, ReadingKind.CATCH, start, end)
    rain_total = repo.reading_total(session, cooperative_id, ReadingKind.RAIN_MM, start, end)

    running_monday = week_bounds(now, coop.timezone)[0].astimezone(tz).date()
    monday = first - timedelta(days=first.weekday())
    mondays = []
    while monday < next_first and monday <= running_monday:
        mondays.append(monday)
        monday += timedelta(weeks=1)

    resolved_count = sum(1 for a in alerts if a["follow_up"] == "resolved")
    return {
        "period": period,
        "cooperative": coop,
        "generated_at": now,
        "summary": {
            "alerts_total": len(alerts),
            "alerts_resolved": resolved_count,
            "alerts_unresolved": len(alerts) - resolved_count,
            "actions_total": len(actions),
            "census_total": len(surveys),
            "catch_total": int(catch_total or 0),
            "rain_total_mm": None if rain_total is None else round(float(rain_total), 2),
        },
        "alerts": alerts,
        "actions": actions,
        "census_surveys": surveys,
        "catch_weekly": dashboard.catch_series(session, coop, mondays, now, live_running_week=False),
    }
