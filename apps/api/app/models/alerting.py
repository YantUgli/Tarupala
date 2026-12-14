import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import CHAR, DateTime, ForeignKey, Index, Integer, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin, pg_enum, uuid_pk
from app.models.enums import AlertLevel, AlertStatus, AlertType, NotificationChannel, NotificationStatus


class Alert(CreatedAtMixin, Base):
    """All alert types in one table (03 decision 4); dedupe via partial unique indexes (04 §5b)."""

    __tablename__ = "alerts"
    __table_args__ = (
        Index(
            "uq_alerts_open_dedupe_key",
            "cooperative_id",
            "dedupe_key",
            unique=True,
            postgresql_where=text("status <> 'resolved'"),
        ),
        Index(
            "uq_alerts_dedupe_key_period_key",
            "cooperative_id",
            "dedupe_key",
            "period_key",
            unique=True,
            postgresql_where=text("period_key IS NOT NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    cooperative_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cooperatives.id"))
    block_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("blocks.id"))
    monitoring_point_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("monitoring_points.id"))
    device_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("devices.id"))
    type: Mapped[AlertType] = mapped_column(pg_enum(AlertType, "alert_type"))
    level: Mapped[AlertLevel] = mapped_column(pg_enum(AlertLevel, "alert_level"))
    status: Mapped[AlertStatus] = mapped_column(pg_enum(AlertStatus, "alert_status"))
    dedupe_key: Mapped[str] = mapped_column(Text)
    period_key: Mapped[str | None] = mapped_column(Text)
    title: Mapped[str] = mapped_column(Text)
    evidence: Mapped[dict[str, Any]] = mapped_column(JSONB)
    latest_evidence: Mapped[dict[str, Any]] = mapped_column(JSONB)
    trigger_count: Mapped[int] = mapped_column(Integer, server_default=text("1"))
    last_triggered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    escalated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    acknowledged_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolved_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))  # null = automatic
    resolution_note: Mapped[str | None] = mapped_column(Text)


class Notification(CreatedAtMixin, Base):
    """Message queue and delivery record (K26, K28)."""

    __tablename__ = "notifications"
    __table_args__ = (
        Index(
            "ix_notifications_queued_next_attempt_at",
            "next_attempt_at",
            postgresql_where=text("status = 'queued'"),
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    cooperative_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cooperatives.id"))
    recipient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("recipients.id"))
    alert_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("alerts.id"))
    message_type: Mapped[str] = mapped_column(Text)
    template_name: Mapped[str] = mapped_column(Text)
    channel: Mapped[NotificationChannel] = mapped_column(pg_enum(NotificationChannel, "notification_channel"))
    variables: Mapped[dict[str, Any]] = mapped_column(JSONB)
    rendered_text: Mapped[str] = mapped_column(Text)
    status: Mapped[NotificationStatus] = mapped_column(pg_enum(NotificationStatus, "notification_status"))
    attempt_count: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    next_attempt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    provider_message_id: Mapped[str | None] = mapped_column(Text)
    error: Mapped[str | None] = mapped_column(Text)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class MonthlyReport(CreatedAtMixin, Base):
    __tablename__ = "monthly_reports"
    __table_args__ = (UniqueConstraint("cooperative_id", "period"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    cooperative_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cooperatives.id"))
    period: Mapped[str] = mapped_column(CHAR(7))  # YYYY-MM
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    generated_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))  # null = automatic
    file_path: Mapped[str] = mapped_column(Text)
    summary: Mapped[dict[str, Any]] = mapped_column(JSONB)


class JobRun(CreatedAtMixin, Base):
    """Last run of a worker job (A12, docs/proposals/2026-12-14-a12-job-runs.md): one row per job, updated in place.

    `cooperative_id` is null for jobs that cover every cooperative (queue, offline check, monthly report).
    `last_period` is the schedule period already handled (date for daily, ISO week for weekly)."""

    __tablename__ = "job_runs"
    __table_args__ = (
        Index(
            "uq_job_runs_name_cooperative",
            "name",
            "cooperative_id",
            unique=True,
            postgresql_where=text("cooperative_id IS NOT NULL"),
        ),
        Index(
            "uq_job_runs_name_global",
            "name",
            unique=True,
            postgresql_where=text("cooperative_id IS NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(Text)
    cooperative_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("cooperatives.id"))
    last_run_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_status: Mapped[str] = mapped_column(Text)  # ok | error
    last_error: Mapped[str | None] = mapped_column(Text)
    last_period: Mapped[str | None] = mapped_column(Text)
