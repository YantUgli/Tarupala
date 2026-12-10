"""Master data loader from fixtures/demo/cooperative.json (fixtures/README.md §1–4) for load time T.

Writes cooperatives, cooperative_settings, users, recipients, blocks, monitoring_points, devices and
device_sensors. History, census, actions, alerts and messages come in A03 (resetDemo). Idempotent: running it
twice for the same T leaves the same rows (fixed ids, passwords only re-hashed when they changed).
"""

import logging
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.config import Settings
from app.models import (
    Block,
    Cooperative,
    CooperativeSettings,
    Device,
    DeviceSensor,
    MonitoringPoint,
    Recipient,
    User,
)
from app.repositories import seed as seed_repo
from app.services.fixture_time import FixtureClock
from app.services.security import hash_password, sha256_hex, verify_password

logger = logging.getLogger(__name__)


class SeedRefused(RuntimeError):
    pass


@dataclass(frozen=True)
class MasterData:
    """Rows to write, as column dicts (same shape for the loader and its comparison test)."""

    cooperative: dict[str, Any]
    settings: dict[str, Any]
    users: list[dict[str, Any]]  # with the plain `password` instead of `password_hash`
    recipients: list[dict[str, Any]]
    blocks: list[dict[str, Any]]
    monitoring_points: list[dict[str, Any]]
    devices: list[dict[str, Any]]  # `api_key_hash` already SHA-256
    device_sensors: list[dict[str, Any]]


def _uuid(value: str | None) -> uuid.UUID | None:
    return uuid.UUID(value) if value is not None else None


def build_master_data(data: dict[str, Any], now: datetime, demo_phones: list[str] | None = None) -> MasterData:
    """Pure part of the loader: fixture JSON + T -> rows. `demo_phones` replace recipient numbers in order."""
    coop = data["cooperative"]
    clock = FixtureClock(now, coop["timezone"])
    coop_id = uuid.UUID(coop["id"])
    resolved = clock.resolve({k: v for k, v in data.items() if k != "history"})
    loaded_at = clock.at("now")
    history_start = clock.at(data["history"]["start"]["$at"])

    cooperative = {
        "id": coop_id,
        "name": coop["name"],
        "district": coop["district"],
        "province": coop["province"],
        "timezone": coop["timezone"],
        "total_area_ha": coop["total_area_ha"],
    }
    settings = {"cooperative_id": coop_id, **resolved["settings"]}

    users = [
        {
            "id": uuid.UUID(u["id"]),
            "cooperative_id": _uuid(u["cooperative_id"]),
            "name": u["name"],
            "phone_e164": u["phone_e164"],
            "role": u["role"],
            "password": u["password"],
            "is_active": u["is_active"],
        }
        for u in resolved["users"]
    ]

    phones = list(demo_phones or [])
    recipients = []
    for index, r in enumerate(resolved["recipients"]):
        recipients.append(
            {
                "id": uuid.UUID(r["id"]),
                "cooperative_id": coop_id,
                "user_id": _uuid(r["user_id"]),
                "name": r["name"],
                "phone_e164": phones[index] if index < len(phones) else r["phone_e164"],
                "role_label": r["role_label"],
                "subscribed_types": list(r["subscribed_types"]),
                "wa_opt_in_at": r["wa_opt_in_at"],
                "is_active": r["is_active"],
            }
        )

    block_fields = ("code", "name", "area_ha", "land_type", "felling_date", "planting_date")
    blocks = [
        {
            "id": uuid.UUID(b["id"]),
            "cooperative_id": coop_id,
            **{f: b[f] for f in block_fields},
            "centroid_lat": b["centroid_lat"],
            "centroid_lng": b["centroid_lng"],
        }
        for b in resolved["blocks"]
    ]

    point_fields = ("kind", "code", "name", "lat", "lng", "mm_per_tip", "sensor_offset_cm", "is_active")
    points = [
        {
            "id": uuid.UUID(p["id"]),
            "cooperative_id": coop_id,
            "block_id": uuid.UUID(p["block_id"]),
            **{f: p[f] for f in point_fields},
        }
        for p in resolved["monitoring_points"]
    ]
    point_ids = {p["code"]: p["id"] for p in points}

    devices = [
        {
            "id": uuid.UUID(d["id"]),
            "cooperative_id": coop_id,
            "device_uid": d["device_uid"],
            "api_key_hash": sha256_hex(d["api_key"]),
            "hardware": d["hardware"],
            "is_simulated": d["is_simulated"],
            "report_interval_s": d["report_interval_s"],
            "last_seen_at": d["last_seen_at"],
            # Filled by the history replay through ingest (A03); live devices start empty (README §5 step 5).
            "last_seq": None,
            "is_active": d["is_active"],
            "created_at": loaded_at,
        }
        for d in resolved["devices"]
    ]
    device_ids = {d["device_uid"]: d["id"] for d in devices}

    # Two mappings per point (README §3): history [history start, T) and live [T, -).
    windows = {"history": (history_start, loaded_at), "live": (loaded_at, None)}
    device_sensors = [
        {
            "id": uuid.UUID(m["id"]),
            "device_id": device_ids[m["device_uid"]],
            "sensor_key": m["sensor_key"],
            "monitoring_point_id": point_ids[m["point"]],
            "reading_kind": m["reading_kind"],
            "active_from": windows[group][0],
            "active_to": windows[group][1],
        }
        for group in ("history", "live")
        for m in resolved["device_sensors"][group]
    ]

    return MasterData(cooperative, settings, users, recipients, blocks, points, devices, device_sensors)


def load_master_data(session: Session, data: dict[str, Any], now: datetime, settings: Settings) -> MasterData:
    """Write the master data in the caller's transaction (the caller commits)."""
    if settings.app_env == "prod":
        raise SeedRefused("fixture loader refuses to run with APP_ENV=prod (fixtures/README.md §7)")
    demo_phones = settings.demo_recipient_phone_list if settings.app_env == "demo" else []
    master = build_master_data(data, now, demo_phones)

    existing = seed_repo.password_hashes(session, [u["id"] for u in master.users])
    users = []
    for u in master.users:
        current = existing.get(u["id"])
        keep = current is not None and verify_password(current, u["password"])
        row = {k: v for k, v in u.items() if k != "password"}
        row["password_hash"] = current if keep else hash_password(u["password"])
        users.append(row)

    seed_repo.upsert(session, Cooperative, [master.cooperative])
    seed_repo.upsert(session, CooperativeSettings, [master.settings], key="cooperative_id")
    seed_repo.upsert(session, User, users)
    seed_repo.upsert(session, Recipient, master.recipients)
    seed_repo.upsert(session, Block, master.blocks)
    seed_repo.upsert(session, MonitoringPoint, master.monitoring_points)
    seed_repo.upsert(session, Device, master.devices)
    seed_repo.upsert(session, DeviceSensor, master.device_sensors)
    session.flush()
    logger.info(
        "data induk dimuat",
        extra={"cooperative_id": str(master.cooperative["id"]), "loaded_at": now.isoformat(), "users": len(users)},
    )
    return master
