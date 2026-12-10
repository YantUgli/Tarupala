import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, Numeric, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin, pg_enum, uuid_pk
from app.models.enums import ActionType, LandType, MonitoringPointKind


class Block(CreatedAtMixin, Base):
    __tablename__ = "blocks"
    __table_args__ = (UniqueConstraint("cooperative_id", "code"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    cooperative_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cooperatives.id"))
    code: Mapped[str] = mapped_column(Text)
    name: Mapped[str] = mapped_column(Text)
    area_ha: Mapped[Decimal] = mapped_column(Numeric)
    land_type: Mapped[LandType] = mapped_column(pg_enum(LandType, "land_type"))
    felling_date: Mapped[date] = mapped_column(Date)
    planting_date: Mapped[date | None] = mapped_column(Date)
    centroid_lat: Mapped[Decimal | None] = mapped_column(Numeric)
    centroid_lng: Mapped[Decimal | None] = mapped_column(Numeric)


class MonitoringPoint(CreatedAtMixin, Base):
    __tablename__ = "monitoring_points"
    __table_args__ = (UniqueConstraint("cooperative_id", "code"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    cooperative_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cooperatives.id"))
    block_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("blocks.id"))
    kind: Mapped[MonitoringPointKind] = mapped_column(pg_enum(MonitoringPointKind, "monitoring_point_kind"))
    code: Mapped[str] = mapped_column(Text)
    name: Mapped[str] = mapped_column(Text)
    lat: Mapped[Decimal | None] = mapped_column(Numeric)
    lng: Mapped[Decimal | None] = mapped_column(Numeric)
    mm_per_tip: Mapped[Decimal | None] = mapped_column(Numeric)  # rain_gauge only, usually 0.2
    sensor_offset_cm: Mapped[Decimal | None] = mapped_column(Numeric)  # peat_well only
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))


class CensusSurvey(CreatedAtMixin, Base):
    """Raw census numbers (K24); derived values are computed by the server."""

    __tablename__ = "census_surveys"

    id: Mapped[uuid.UUID] = uuid_pk()  # created on the phone for offline entries
    cooperative_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cooperatives.id"))
    block_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("blocks.id"))
    surveyed_at: Mapped[date] = mapped_column(Date)
    surveyor_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    palms_observed: Mapped[int] = mapped_column(Integer)
    palms_attacked: Mapped[int] = mapped_column(Integer)
    area_observed_ha: Mapped[Decimal] = mapped_column(Numeric)
    fronds_observed: Mapped[int] = mapped_column(Integer)
    fronds_damaged: Mapped[int] = mapped_column(Integer)
    damaged_frond_pct: Mapped[Decimal | None] = mapped_column(Numeric)  # null when fronds_observed = 0
    attacked_palms_per_ha: Mapped[Decimal] = mapped_column(Numeric)
    notes: Mapped[str | None] = mapped_column(Text)
    client_created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Action(CreatedAtMixin, Base):
    __tablename__ = "actions"

    id: Mapped[uuid.UUID] = uuid_pk()
    cooperative_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cooperatives.id"))
    alert_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("alerts.id"))
    block_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("blocks.id"))
    monitoring_point_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("monitoring_points.id"))
    action_type: Mapped[ActionType] = mapped_column(pg_enum(ActionType, "action_type"))
    performed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    performed_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    quantity: Mapped[Decimal | None] = mapped_column(Numeric)
    unit: Mapped[str | None] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text)
