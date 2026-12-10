"""High-risk window after felling (04 §4.5). Pure: `today` comes from the caller (cooperative timezone)."""

from dataclasses import dataclass
from datetime import date, timedelta

from dateutil.relativedelta import relativedelta

# (months after felling when the window starts, months when it ends (exclusive), label) — K23 reading.
WINDOWS = ((13, 18, "14-18"), (23, 28, "24-28"))


@dataclass(frozen=True)
class HighRiskWindow:
    window: str
    month_no: int
    starts_on: date
    ends_on: date  # last day inside the window


def full_months_between(start: date, end: date) -> int:
    delta = relativedelta(end, start)
    return delta.years * 12 + delta.months


def current_window(felling_date: date, today: date) -> HighRiskWindow | None:
    """Window running on `today`, or None. Calendar month addition clamps to month end (31 Jan + 13 = 28 Feb)."""
    for start_months, end_months, label in WINDOWS:
        starts_on = felling_date + relativedelta(months=start_months)
        end_exclusive = felling_date + relativedelta(months=end_months)
        if starts_on <= today < end_exclusive:
            return HighRiskWindow(
                window=label,
                month_no=full_months_between(felling_date, today) + 1,
                starts_on=starts_on,
                ends_on=end_exclusive - timedelta(days=1),
            )
    return None
