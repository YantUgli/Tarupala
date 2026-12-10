import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    Numeric,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin, pg_enum, uuid_pk
from app.models.enums import DeviceHardware, IngestVia, ReadingKind


class Device(CreatedAtMixin, Base):
    __tablename__ = "devices"

    id: Mapped[uuid.UUID] = uuid_pk()
    cooperative_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cooperatives.id"))
    device_uid: Mapped[str] = mapped_column(Text, unique=True)
    api_key_hash: Mapped[str] = mapped_column(Text)
    hardware: Mapped[DeviceHardware] = mapped_column(pg_enum(DeviceHardware, "device_hardware"))
    is_simulated: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))  # K9 label source
    report_interval_s: Mapped[int | None] = mapped_column(Integer)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_seq: Mapped[int | None] = mapped_column(BigInteger)
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))


class DeviceSensor(CreatedAtMixin, Base):
    """Mapping device sensor -> monitoring point; counter baselines are per mapping (K29)."""

    __tablename__ = "device_sensors"
    __table_args__ = (
        Index(
            "uq_device_sensors_active",
            "device_id",
            "sensor_key",
            unique=True,
            postgresql_where=text("active_to IS NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    device_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("devices.id"))
    sensor_key: Mapped[str] = mapped_column(Text)
    monitoring_point_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("monitoring_points.id"))
    reading_kind: Mapped[str] = mapped_column(Text)  # payload kind: catch_total, rain_tips_total, ...
    active_from: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    active_to: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class IngestMessage(CreatedAtMixin, Base):
    __tablename__ = "ingest_messages"
    __table_args__ = (UniqueConstraint("device_id", "seq"),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    device_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("devices.id"))
    seq: Mapped[int] = mapped_column(BigInteger)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    time_ok: Mapped[bool] = mapped_column(Boolean)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    via: Mapped[IngestVia] = mapped_column(pg_enum(IngestVia, "ingest_via"))
    gateway_id: Mapped[str | None] = mapped_column(Text)
    rssi: Mapped[int | None] = mapped_column(Integer)
    battery_mv: Mapped[int | None] = mapped_column(Integer)
    raw_payload: Mapped[dict[str, Any]] = mapped_column(JSONB)


class Reading(CreatedAtMixin, Base):
    __tablename__ = "readings"
    __table_args__ = (
        Index("ix_readings_point_kind_measured_at", "monitoring_point_id", "kind", "measured_at"),
        Index("ix_readings_device_sensor_measured_at", "device_sensor_id", "measured_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    monitoring_point_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("monitoring_points.id"))
    message_id: Mapped[int] = mapped_column(ForeignKey("ingest_messages.id"))
    device_sensor_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("device_sensors.id"))
    measured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    kind: Mapped[ReadingKind] = mapped_column(pg_enum(ReadingKind, "reading_kind"))
    raw_value: Mapped[Decimal] = mapped_column(Numeric)
    value: Mapped[Decimal] = mapped_column(Numeric)
    counter_reset: Mapped[bool] = mapped_column(Boolean)
