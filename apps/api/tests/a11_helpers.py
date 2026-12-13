"""Helpers of the A11 tests: readings inserted straight into the database, a second cooperative."""

import time
import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Engine, delete, text
from sqlalchemy.orm import sessionmaker

from app.models import Block, Cooperative, IngestMessage, MonitoringPoint, Reading
from app.models.enums import IngestVia, LandType, MonitoringPointKind, ReadingKind
from tests.a06_helpers import G1, H1
from tests.conftest import T

# device_sensors of the demo fixture (fixtures/demo/cooperative.json)
SIM_H1_SENSOR = "5d000000-0000-4000-8000-000000000111"  # TRP-SIM-01 (simulated) -> H1
LIVE_H1_SENSOR = "5d000000-0000-4000-8000-000000000211"  # TRP-D01 (physical) -> H1
SIM_G1_SENSOR = "5d000000-0000-4000-8000-000000000121"
LIVE_G1_SENSOR = "5d000000-0000-4000-8000-000000000221"
SIM01 = uuid.UUID("d0000000-0000-4000-8000-000000000010")
D01 = uuid.UUID("d0000000-0000-4000-8000-000000000001")
SENSOR_DEVICE = {
    SIM_H1_SENSOR: SIM01,
    SIM_G1_SENSOR: SIM01,
    LIVE_H1_SENSOR: D01,
    LIVE_G1_SENSOR: D01,
}
OTHER_COOP = uuid.UUID("c0000000-0000-4000-8000-0000000000a1")
OTHER_BLOCK = uuid.UUID("b0000000-0000-4000-8000-0000000000a1")
OTHER_PEAT = uuid.UUID("50000000-0000-4000-8000-0000000000a1")

_seq = time.time_ns() // 1000  # unique per run: the ingest_messages (device, seq) pair must not repeat


def _message(session, device_id: uuid.UUID, at: datetime) -> int:
    global _seq
    _seq += 1
    message = IngestMessage(
        device_id=device_id,
        seq=_seq,
        sent_at=None,
        time_ok=False,
        received_at=at,
        via=IngestVia.WIFI,
        raw_payload={},
    )
    session.add(message)
    session.flush()
    return message.id


def clear_readings(engine: Engine, point_id: str, kind: ReadingKind) -> None:
    with sessionmaker(bind=engine)() as session, session.begin():
        session.execute(delete(Reading).where(Reading.monitoring_point_id == point_id, Reading.kind == kind))


def add_readings(
    engine: Engine, point_id: str, sensor_id: str, kind: ReadingKind, rows: list[tuple[datetime, float]]
) -> None:
    """Insert (measured_at, value) rows for a point through the given device sensor."""
    with sessionmaker(bind=engine)() as session, session.begin():
        message_id = _message(session, SENSOR_DEVICE[sensor_id], T)
        session.add_all(
            Reading(
                monitoring_point_id=uuid.UUID(point_id),
                message_id=message_id,
                device_sensor_id=uuid.UUID(sensor_id),
                measured_at=at,
                kind=kind,
                raw_value=Decimal(str(value)),
                value=Decimal(str(value)),
                counter_reset=False,
            )
            for at, value in rows
        )


def add_bulk_depths(engine: Engine, sensor_id: str, start: datetime, end: datetime, step_s: int, depth: float) -> int:
    """`depth` every `step_s` seconds in [start, end) for G1, in one INSERT ... SELECT. Returns the row count."""
    with sessionmaker(bind=engine)() as session, session.begin():
        message_id = _message(session, SENSOR_DEVICE[sensor_id], T)
        result = session.execute(
            text(
                "INSERT INTO readings (monitoring_point_id, message_id, device_sensor_id, measured_at, kind, "
                "raw_value, value, counter_reset, created_at) "
                "SELECT :point, :message, :sensor, g, 'water_depth_cm', :depth, :depth, false, now() "
                "FROM generate_series(CAST(:start AS timestamptz), "
                "CAST(:end AS timestamptz) - interval '1 microsecond', "
                "make_interval(secs => :step)) AS g"
            ),
            {
                "point": G1,
                "message": message_id,
                "sensor": sensor_id,
                "depth": depth,
                "start": start,
                "end": end,
                "step": step_s,
            },
        )
        return result.rowcount


def other_cooperative(engine: Engine) -> None:
    """A second cooperative with one block and one peat well (idempotent). Remove it with `drop_other_cooperative`."""
    with sessionmaker(bind=engine)() as session, session.begin():
        session.merge(
            Cooperative(id=OTHER_COOP, name="KUD Lain", district="X", province="Y", total_area_ha=Decimal(10))
        )
        session.flush()
        session.merge(
            Block(
                id=OTHER_BLOCK,
                cooperative_id=OTHER_COOP,
                code="Z1",
                name="Blok Z1",
                area_ha=Decimal(5),
                land_type=next(iter(LandType)),
                felling_date=date(2020, 1, 1),
            )
        )
        session.flush()
        session.merge(
            MonitoringPoint(
                id=OTHER_PEAT,
                cooperative_id=OTHER_COOP,
                block_id=OTHER_BLOCK,
                kind=MonitoringPointKind.PEAT_WELL,
                code="G9",
                name="Sumur lain",
                sensor_offset_cm=Decimal(25),
            )
        )


def drop_other_cooperative(engine: Engine) -> None:
    """The admin lists every cooperative (login/me), so the extra one must not outlive its test."""
    with sessionmaker(bind=engine)() as session, session.begin():
        session.execute(delete(MonitoringPoint).where(MonitoringPoint.cooperative_id == OTHER_COOP))
        session.execute(delete(Block).where(Block.cooperative_id == OTHER_COOP))
        session.execute(delete(Cooperative).where(Cooperative.id == OTHER_COOP))


__all__ = ["G1", "H1"]
