"""4.9 `device_offline` (P1): a device that stopped sending. Pure: no database, `now` comes from the caller.

The offline definition itself lives in `device_status` (04 §3b); this module only turns it into an intent.
"""

import uuid
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from app.rules import device_status
from app.rules.intents import AlertIntent, json_number, utc_z

MONTHS = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")
NEVER_PERIOD = "never"  # period_key of a device that never sent


@dataclass(frozen=True)
class DeviceSnapshot:
    cooperative_id: uuid.UUID
    device_id: uuid.UUID
    device_uid: str
    is_simulated: bool
    is_active: bool
    last_seen_at: datetime | None
    created_at: datetime
    interval_s: int
    offline_factor: float
    offline_min_s: int
    timezone: str
    affected_points: tuple[str, ...]  # codes of the points with an active mapping to this device


def dedupe_key(device_id: uuid.UUID) -> str:
    return f"device_offline:{device_id}"


def title(device_uid: str, last_seen_at: datetime | None, now: datetime, timezone: str) -> str:
    """ "TRP-D01 tidak mengirim data sejak 09.12"; another day adds the date ("sejak 15 Des 09.12")."""
    if last_seen_at is None:
        return f"{device_uid} belum pernah mengirim data"
    tz = ZoneInfo(timezone)
    seen = last_seen_at.astimezone(tz)
    clock = f"{seen:%H.%M}"
    if seen.date() != now.astimezone(tz).date():
        clock = f"{seen.day} {MONTHS[seen.month - 1]} {clock}"
    return f"{device_uid} tidak mengirim data sejak {clock}"


def evaluate_device_offline(snap: DeviceSnapshot, now: datetime) -> AlertIntent:
    """Raise while the device is offline (3b); otherwise resolve whatever is open (data again, or deactivated)."""
    key = dedupe_key(snap.device_id)
    offline = device_status.is_offline(
        is_active=snap.is_active,
        last_seen_at=snap.last_seen_at,
        created_at=snap.created_at,
        interval_s=snap.interval_s,
        offline_factor=snap.offline_factor,
        offline_min_s=snap.offline_min_s,
        now=now,
    )
    if not offline:
        return AlertIntent(
            action="resolve",
            type="device_offline",
            level=None,
            dedupe_key=key,
            period_key=None,
            cooperative_id=snap.cooperative_id,
            block_id=None,
            monitoring_point_id=None,
            device_id=snap.device_id,
            title="",
            evidence={},
            resolution_note=("Perangkat mengirim data lagi." if snap.is_active else "Perangkat dinonaktifkan."),
        )
    return AlertIntent(
        action="raise",
        type="device_offline",
        level="info",
        dedupe_key=key,
        period_key=NEVER_PERIOD if snap.last_seen_at is None else utc_z(snap.last_seen_at),
        cooperative_id=snap.cooperative_id,
        block_id=None,
        monitoring_point_id=None,
        device_id=snap.device_id,
        title=title(snap.device_uid, snap.last_seen_at, now, snap.timezone),
        evidence={
            "device_uid": snap.device_uid,
            "is_simulated": snap.is_simulated,
            "last_seen_at": None if snap.last_seen_at is None else utc_z(snap.last_seen_at),
            "threshold_s": json_number(
                device_status.offline_threshold_s(snap.interval_s, snap.offline_factor, snap.offline_min_s)
            ),
            "affected_points": list(snap.affected_points),
            "simulated_points": list(snap.affected_points) if snap.is_simulated else [],
        },
    )
