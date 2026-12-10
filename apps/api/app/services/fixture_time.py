"""Relative time markers of fixtures/demo/cooperative.json (fixtures/README.md §2), resolved for load time T.

Own implementation; tests compare it with the reference `fixtures/tools/fixtures_resolver.py` (imported from
SPEC_DIR) so both stay identical for the same T.
"""

import copy
from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from dateutil.relativedelta import relativedelta

MONTHS_ID = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")


class FixtureClock:
    def __init__(self, now: datetime, timezone: str) -> None:
        if now.tzinfo is None:
            raise ValueError("load time T must be timezone-aware")
        self.tz = ZoneInfo(timezone)
        self.now = now.astimezone(self.tz)
        self.today = self.now.date()
        self.monday = self.today - timedelta(days=self.today.weekday())

    def week_code(self, weeks: int) -> str:
        year, week, _ = (self.monday + timedelta(weeks=weeks)).isocalendar()
        return f"{year}-W{week:02d}"

    def date(self, spec: dict[str, int]) -> date:
        if "days_ago" in spec:
            return self.today - timedelta(days=spec["days_ago"])
        value = self.today - relativedelta(months=spec["months_ago"])
        value = value + relativedelta(months=spec.get("add_months", 0))
        return value + timedelta(days=spec.get("add_days", 0))

    def _local(self, day: date, hhmm: str) -> datetime:
        hour, minute = map(int, hhmm.split(":"))
        return datetime.combine(day, time(hour, minute), tzinfo=self.tz)

    def at(self, spec: str | dict[str, Any]) -> datetime:
        """Absolute, timezone-aware moment (cooperative timezone) for an `$at` marker."""
        if spec == "now":
            return self.now
        if spec == "just_before":
            return self.now - timedelta(seconds=60)
        if not isinstance(spec, dict):
            raise ValueError(f"unknown $at marker: {spec!r}")
        if "week" in spec:
            return self._local(self.monday + timedelta(weeks=spec["week"], days=spec["weekday"] - 1), spec["time"])
        if "days_ago" in spec:
            return self._local(self.today - timedelta(days=spec["days_ago"]), spec["time"])
        if "hours_ago" in spec:
            return self.now - timedelta(hours=spec["hours_ago"])
        if "date" in spec:
            return self._local(self.date(spec["date"]), spec["time"])
        raise ValueError(f"unknown $at marker: {spec!r}")

    def resolve(self, node: Any) -> Any:
        """Replace markers with values: `$at` -> aware UTC datetime, `$date` -> date, `$week`/`$date_id` -> str."""
        if isinstance(node, dict):
            keys = set(node)
            if keys == {"$at"}:
                return self.at(node["$at"]).astimezone(UTC)
            if keys == {"$date"}:
                return self.date(node["$date"])
            if keys == {"$week"}:
                return self.week_code(node["$week"])
            if keys == {"$date_id"}:
                day = self.date(node["$date_id"])
                return f"{day.day} {MONTHS_ID[day.month - 1]} {day.year}"
            out = {key: self.resolve(value) for key, value in node.items()}
            for key, value in list(out.items()):
                if isinstance(value, dict) and set(value) == {"$same_as"}:
                    out[key] = copy.deepcopy(out[value["$same_as"]])
            return out
        if isinstance(node, list):
            return [self.resolve(value) for value in node]
        return node
