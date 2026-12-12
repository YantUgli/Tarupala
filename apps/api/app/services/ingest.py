"""The one ingest service (02 §6) used by every source: HTTP devices, the fixture history replay and, later,
the simulated input of TRP-SIM-01 (A06). Nothing else writes `readings`.

    receive()  HTTP path: schema -> device key -> device_id -> ingest() -> commit
    ingest()   steps 2–8 in the caller's transaction (replay runs many of them in one reset transaction)
"""

import logging
import uuid
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from app.models import Device, Reading
from app.models.enums import ReadingKind
from app.problems import ProblemError
from app.repositories import ingest as repo
from app.rules import device_status
from app.rules.normalize import COUNTER_KINDS, normalize
from app.services import device_payload, evaluation
from app.services.security import sha256_hex

logger = logging.getLogger(__name__)

KEY_INVALID = "Kunci perangkat tidak dikenal."
MISMATCH = "device_id tidak cocok dengan kunci perangkat."
INACTIVE = "Perangkat dinonaktifkan."


@dataclass(frozen=True)
class IngestResult:
    duplicate: bool
    next_interval_s: int
    message_id: int | None
    readings: tuple[Reading, ...] = ()
    affected_point_ids: tuple[uuid.UUID, ...] = ()


def authenticate(session: Session, api_key: str | None, device_uid: str) -> Device:
    """02 §5: 401 unknown/missing key, 403 key of another device or inactive device."""
    device = repo.device_by_key_hash(session, sha256_hex(api_key)) if api_key else None
    if device is None:
        raise ProblemError(401, "device_key_invalid", KEY_INVALID)
    if device.device_uid != device_uid:
        raise ProblemError(403, "device_mismatch", MISMATCH)
    if not device.is_active:
        raise ProblemError(403, "device_inactive", INACTIVE)
    return device


def _next_interval_s(session: Session, device: Device) -> int:
    s = repo.settings(session, device.cooperative_id)
    if s is None:
        raise RuntimeError(f"cooperative {device.cooperative_id} has no settings row")
    return device_status.effective_interval_s(device.report_interval_s, s.demo_mode, s.report_interval_s)


def ingest(
    session: Session,
    device_id: uuid.UUID,
    payload: dict[str, Any],
    *,
    received_at: datetime,
    evaluate_rules: bool = True,
) -> IngestResult:
    """02 §6 steps 2–8 for a payload that already passed the schema and belongs to `device_id`.

    `received_at` is the server clock (injected). `evaluate_rules=False` skips the rule hook, and with it every
    alert and message (history replay, fixtures/README.md §3 step 6). Does not commit.
    """
    device = repo.lock_device(session, device_id)
    interval = _next_interval_s(session, device)
    seq = payload["seq"]
    log = {"device_id": device.device_uid, "seq": seq}

    # Step 2–3: duplicate check and raw audit row in one statement (unique (device_id, seq)).
    sent_at = device_payload.parse_sent_at(payload["sent_at"])
    message_id = repo.insert_message(
        session,
        {
            "device_id": device.id,
            "seq": seq,
            "sent_at": sent_at,
            "time_ok": payload["time_ok"],
            "received_at": received_at,
            "via": payload["via"],
            "gateway_id": payload["gateway_id"],
            "rssi": payload["rssi"],
            "battery_mv": payload["battery_mv"],
            "raw_payload": payload,
        },
    )
    if message_id is None:
        logger.info("kiriman ganda", extra=log)
        return IngestResult(duplicate=True, next_interval_s=interval, message_id=None)

    # Step 4: effective time.
    measured_at = sent_at if payload["time_ok"] and sent_at is not None else received_at
    stale = device.last_seq is not None and seq < device.last_seq
    if stale:
        logger.warning(
            "seq mundur: penghitung disimpan mentah tanpa selisih", extra={**log, "last_seq": device.last_seq}
        )

    # Steps 5–7.
    stored: list[Reading] = []
    for item in payload["readings"]:
        found = repo.mapping_at(session, device.id, item["sensor"], measured_at)
        if found is None or found[0].reading_kind != item["kind"]:
            logger.warning("item tanpa pemetaan disimpan mentah", extra={**log, "sensor": item["sensor"]})
            continue
        mapping, point = found
        if stale and item["kind"] in COUNTER_KINDS:
            continue
        raw = Decimal(str(item["value"]))
        previous = repo.previous_raw(session, mapping.id) if item["kind"] in COUNTER_KINDS else None
        result = normalize(
            item["kind"], raw, previous, mm_per_tip=point.mm_per_tip, sensor_offset_cm=point.sensor_offset_cm
        )
        if result is None:
            logger.warning("jenis bacaan belum dinormalkan, disimpan mentah", extra={**log, "kind": item["kind"]})
            continue
        if result.counter_reset:
            logger.warning("penghitung direset", extra={**log, "sensor": item["sensor"]})
        reading = Reading(
            monitoring_point_id=point.id,
            message_id=message_id,
            device_sensor_id=mapping.id,
            measured_at=measured_at,
            kind=ReadingKind(result.kind),
            raw_value=raw,
            value=result.value,
            counter_reset=result.counter_reset,
        )
        repo.add_reading(session, reading)
        session.flush()  # the next item of the same mapping (or message) sees this one
        stored.append(reading)

    if device.last_seen_at is None or received_at > device.last_seen_at:
        device.last_seen_at = received_at
    if device.last_seq is None or seq > device.last_seq:
        device.last_seq = seq
    session.flush()

    points = tuple(dict.fromkeys(r.monitoring_point_id for r in stored))
    # Step 8: rule hook, same transaction (A04 fills it).
    if evaluate_rules and stored:
        evaluation.on_readings_stored(
            session,
            cooperative_id=device.cooperative_id,
            monitoring_point_ids=points,
            readings=stored,
            now=received_at,
        )
    if evaluate_rules:  # 4.9: data from the device closes its offline notice, even without a stored reading
        evaluation.check_devices_offline(session, device.cooperative_id, received_at, only_device=device.id)
    logger.info("kiriman diterima", extra={**log, "readings": len(stored)})
    return IngestResult(
        duplicate=False,
        next_interval_s=interval,
        message_id=message_id,
        readings=tuple(stored),
        affected_point_ids=points,
    )


def receive(session: Session, api_key: str | None, body: Any, now: datetime) -> IngestResult:
    """POST /ingest: validate schema -> authenticate key -> match device_id (02 §6 step 1), ingest, commit."""
    payload = device_payload.validate(body)
    device = authenticate(session, api_key, payload["device_id"])
    try:
        result = ingest(session, device.id, payload, received_at=now)
        session.commit()
    except Exception:
        session.rollback()
        raise
    return result
