"""Time helpers. Times are stored in UTC; rules receive `now` from callers (CLAUDE.md rule 5)."""

from datetime import UTC, datetime


def utc_now() -> datetime:
    return datetime.now(UTC)


def to_api_datetime(value: datetime) -> str:
    """API date-time format: UTC, second precision, `Z` suffix (contract info.description)."""
    if value.tzinfo is None:
        raise ValueError("naive datetime")
    return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
