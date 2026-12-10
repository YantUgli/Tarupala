"""Device send interval and offline definition (04 §3b). Pure: `now` comes from the caller."""

from datetime import datetime

DEMO_INTERVAL_S = 5


def effective_interval_s(device_interval_s: int | None, demo_mode: bool, cooperative_interval_s: int) -> int:
    if device_interval_s:
        return device_interval_s
    return DEMO_INTERVAL_S if demo_mode else cooperative_interval_s


def offline_threshold_s(interval_s: int, offline_factor: float, offline_min_s: int) -> float:
    return max(offline_factor * interval_s, offline_min_s)


def is_offline(
    *,
    is_active: bool,
    last_seen_at: datetime | None,
    created_at: datetime,
    interval_s: int,
    offline_factor: float,
    offline_min_s: int,
    now: datetime,
) -> bool:
    """Only active devices are checked; a device that never sent uses `created_at` instead of `last_seen_at`."""
    if not is_active:
        return False
    reference = last_seen_at or created_at
    return (now - reference).total_seconds() > offline_threshold_s(interval_s, offline_factor, offline_min_s)
