import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, Text, text
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin, pg_enum, uuid_pk
from app.models.enums import UserRole


class Cooperative(CreatedAtMixin, Base):
    __tablename__ = "cooperatives"

    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(Text)
    district: Mapped[str] = mapped_column(Text)
    province: Mapped[str] = mapped_column(Text)
    timezone: Mapped[str] = mapped_column(Text, server_default=text("'Asia/Jakarta'"))
    total_area_ha: Mapped[Decimal] = mapped_column(Numeric)


class CooperativeSettings(CreatedAtMixin, Base):
    """Per-cooperative thresholds; defaults from 03 §3 / 04 §3d."""

    __tablename__ = "cooperative_settings"

    cooperative_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cooperatives.id", ondelete="CASCADE"), primary_key=True
    )
    catch_yellow_per_trap_week: Mapped[int] = mapped_column(Integer, server_default=text("10"))
    catch_rising_weeks: Mapped[int] = mapped_column(Integer, server_default=text("2"))
    catch_rising_min_growth_pct: Mapped[int] = mapped_column(Integer, server_default=text("50"))
    catch_rising_min_avg: Mapped[Decimal] = mapped_column(Numeric, server_default=text("5"))
    census_red_frond_pct: Mapped[Decimal] = mapped_column(Numeric, server_default=text("5"))
    census_red_palms_per_ha: Mapped[Decimal] = mapped_column(Numeric, server_default=text("5"))
    peat_max_depth_cm: Mapped[int] = mapped_column(Integer, server_default=text("40"))
    peat_warning_margin_cm: Mapped[int] = mapped_column(Integer, server_default=text("5"))
    peat_confirm_readings: Mapped[int] = mapped_column(Integer, server_default=text("2"))
    wet_week_min_mm: Mapped[Decimal | None] = mapped_column(Numeric)
    pheromone_interval_weeks: Mapped[int] = mapped_column(Integer, server_default=text("8"))
    pheromone_lead_days: Mapped[int] = mapped_column(Integer, server_default=text("7"))
    census_interval_days: Mapped[int] = mapped_column(Integer, server_default=text("30"))
    device_offline_factor: Mapped[Decimal] = mapped_column(Numeric, server_default=text("2"))
    device_offline_min_s: Mapped[int] = mapped_column(Integer, server_default=text("30"))
    report_interval_s: Mapped[int] = mapped_column(Integer, server_default=text("86400"))
    demo_mode: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))


class User(CreatedAtMixin, Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = uuid_pk()
    cooperative_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("cooperatives.id"))  # null = Tarupala admin
    name: Mapped[str] = mapped_column(Text)
    phone_e164: Mapped[str] = mapped_column(Text, unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    role: Mapped[UserRole] = mapped_column(pg_enum(UserRole, "user_role"))
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))


class UserSession(CreatedAtMixin, Base):
    """Login session (K28, K30): only the SHA-256 of the cookie token is stored."""

    __tablename__ = "sessions"

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    token_hash: Mapped[str] = mapped_column(Text, unique=True)
    last_used_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    user_agent: Mapped[str | None] = mapped_column(Text)


class Recipient(CreatedAtMixin, Base):
    __tablename__ = "recipients"

    id: Mapped[uuid.UUID] = uuid_pk()
    cooperative_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cooperatives.id"))
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    name: Mapped[str] = mapped_column(Text)
    phone_e164: Mapped[str] = mapped_column(Text)
    role_label: Mapped[str] = mapped_column(Text)
    subscribed_types: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default=text("'{}'"))
    wa_opt_in_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
