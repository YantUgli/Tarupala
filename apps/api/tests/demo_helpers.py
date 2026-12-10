"""Helpers shared by the ingest and reset tests: full demo load, device payloads and reading queries."""

from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import Engine, select
from sqlalchemy.orm import sessionmaker

from app.config import Settings
from app.models import Device, IngestMessage, MonitoringPoint, Reading
from app.services.demo import load_demo_cooperative
from app.spec import load_demo_fixture

JKT = ZoneInfo("Asia/Jakarta")
D01_KEY = "trp-demo-key-d01"


def load_demo(engine: Engine, now: datetime) -> None:
    with sessionmaker(bind=engine)() as session, session.begin():
        load_demo_cooperative(session, load_demo_fixture(), now, Settings(app_env="dev"))


def payload(
    seq: int,
    readings: list[dict[str, Any]],
    *,
    device_id: str = "TRP-D01",
    sent_at: str | None = None,
    time_ok: bool = False,
) -> dict[str, Any]:
    return {
        "schema": 1,
        "device_id": device_id,
        "seq": seq,
        "sent_at": sent_at,
        "time_ok": time_ok,
        "via": "wifi",
        "gateway_id": None,
        "rssi": -61,
        "battery_mv": None,
        "readings": readings,
    }


def catch(total: int | float, sensor: str = "ir1") -> dict[str, Any]:
    return {"sensor": sensor, "kind": "catch_total", "value": total}


def readings(engine: Engine) -> list[dict[str, Any]]:
    """Every reading with its point code, device and message seq, in insertion order."""
    with sessionmaker(bind=engine)() as session:
        stmt = (
            select(Reading, MonitoringPoint.code, Device.device_uid, IngestMessage.seq)
            .join(MonitoringPoint, MonitoringPoint.id == Reading.monitoring_point_id)
            .join(IngestMessage, IngestMessage.id == Reading.message_id)
            .join(Device, Device.id == IngestMessage.device_id)
            .order_by(Reading.id)
        )
        return [
            {
                "monitoring_point_code": code,
                "device_sensor_id": str(r.device_sensor_id),
                "device_uid": uid,
                "seq": seq,
                "measured_at": r.measured_at,
                "kind": r.kind.value,
                "raw_value": r.raw_value,
                "value": r.value,
                "counter_reset": r.counter_reset,
            }
            for r, code, uid, seq in session.execute(stmt)
        ]


def week_start(now: datetime) -> datetime:
    local = now.astimezone(JKT)
    monday = local.date() - timedelta(days=local.weekday())
    return datetime(monday.year, monday.month, monday.day, tzinfo=JKT)


def catch_this_week(engine: Engine, now: datetime) -> dict[str, Decimal]:
    start = week_start(now)
    totals = {code: Decimal(0) for code in ("S1", "S2", "S3", "S4")}
    for r in readings(engine):
        if r["kind"] == "catch" and start <= r["measured_at"] <= now:
            totals[r["monitoring_point_code"]] += r["value"]
    return totals


def average_per_trap(engine: Engine, now: datetime) -> Decimal:
    totals = catch_this_week(engine, now)
    return sum(totals.values()) / len(totals)
