"""Initial schema: every table, enum and index from docs/03-model-data.md.

Revision ID: 0001
Revises:
Create Date: 2026-12-10 13:50:23.596615
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Native enum types created implicitly by create_table; dropped explicitly so `downgrade base` leaves nothing.
ENUM_TYPES = (
    "action_type",
    "alert_level",
    "alert_status",
    "alert_type",
    "device_hardware",
    "ingest_via",
    "land_type",
    "monitoring_point_kind",
    "notification_channel",
    "notification_status",
    "reading_kind",
    "user_role",
)


def upgrade() -> None:
    op.create_table(
        "cooperatives",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("district", sa.Text(), nullable=False),
        sa.Column("province", sa.Text(), nullable=False),
        sa.Column("timezone", sa.Text(), server_default=sa.text("'Asia/Jakarta'"), nullable=False),
        sa.Column("total_area_ha", sa.Numeric(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_cooperatives")),
    )
    op.create_table(
        "blocks",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("cooperative_id", sa.UUID(), nullable=False),
        sa.Column("code", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("area_ha", sa.Numeric(), nullable=False),
        sa.Column("land_type", sa.Enum("mineral", "peat", name="land_type"), nullable=False),
        sa.Column("felling_date", sa.Date(), nullable=False),
        sa.Column("planting_date", sa.Date(), nullable=True),
        sa.Column("centroid_lat", sa.Numeric(), nullable=True),
        sa.Column("centroid_lng", sa.Numeric(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["cooperative_id"], ["cooperatives.id"], name=op.f("fk_blocks_cooperative_id_cooperatives")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_blocks")),
        sa.UniqueConstraint("cooperative_id", "code", name=op.f("uq_blocks_cooperative_id_code")),
    )
    op.create_table(
        "cooperative_settings",
        sa.Column("cooperative_id", sa.UUID(), nullable=False),
        sa.Column("catch_yellow_per_trap_week", sa.Integer(), server_default=sa.text("10"), nullable=False),
        sa.Column("catch_rising_weeks", sa.Integer(), server_default=sa.text("2"), nullable=False),
        sa.Column("catch_rising_min_growth_pct", sa.Integer(), server_default=sa.text("50"), nullable=False),
        sa.Column("catch_rising_min_avg", sa.Numeric(), server_default=sa.text("5"), nullable=False),
        sa.Column("census_red_frond_pct", sa.Numeric(), server_default=sa.text("5"), nullable=False),
        sa.Column("census_red_palms_per_ha", sa.Numeric(), server_default=sa.text("5"), nullable=False),
        sa.Column("peat_max_depth_cm", sa.Integer(), server_default=sa.text("40"), nullable=False),
        sa.Column("peat_warning_margin_cm", sa.Integer(), server_default=sa.text("5"), nullable=False),
        sa.Column("peat_confirm_readings", sa.Integer(), server_default=sa.text("2"), nullable=False),
        sa.Column("wet_week_min_mm", sa.Numeric(), nullable=True),
        sa.Column("pheromone_interval_weeks", sa.Integer(), server_default=sa.text("8"), nullable=False),
        sa.Column("pheromone_lead_days", sa.Integer(), server_default=sa.text("7"), nullable=False),
        sa.Column("census_interval_days", sa.Integer(), server_default=sa.text("30"), nullable=False),
        sa.Column("device_offline_factor", sa.Numeric(), server_default=sa.text("2"), nullable=False),
        sa.Column("device_offline_min_s", sa.Integer(), server_default=sa.text("30"), nullable=False),
        sa.Column("report_interval_s", sa.Integer(), server_default=sa.text("86400"), nullable=False),
        sa.Column("demo_mode", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["cooperative_id"],
            ["cooperatives.id"],
            name=op.f("fk_cooperative_settings_cooperative_id_cooperatives"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("cooperative_id", name=op.f("pk_cooperative_settings")),
    )
    op.create_table(
        "devices",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("cooperative_id", sa.UUID(), nullable=False),
        sa.Column("device_uid", sa.Text(), nullable=False),
        sa.Column("api_key_hash", sa.Text(), nullable=False),
        sa.Column(
            "hardware",
            sa.Enum("esp32_devkit", "heltec_v3", "simulator", name="device_hardware"),
            nullable=False,
        ),
        sa.Column("is_simulated", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("report_interval_s", sa.Integer(), nullable=True),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_seq", sa.BigInteger(), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["cooperative_id"], ["cooperatives.id"], name=op.f("fk_devices_cooperative_id_cooperatives")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_devices")),
        sa.UniqueConstraint("device_uid", name=op.f("uq_devices_device_uid")),
    )
    op.create_table(
        "users",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("cooperative_id", sa.UUID(), nullable=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("phone_e164", sa.Text(), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column(
            "role",
            sa.Enum("tarupala_admin", "manager", "ics_officer", "field_officer", name="user_role"),
            nullable=False,
        ),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["cooperative_id"], ["cooperatives.id"], name=op.f("fk_users_cooperative_id_cooperatives")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("phone_e164", name=op.f("uq_users_phone_e164")),
    )
    op.create_table(
        "census_surveys",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("cooperative_id", sa.UUID(), nullable=False),
        sa.Column("block_id", sa.UUID(), nullable=False),
        sa.Column("surveyed_at", sa.Date(), nullable=False),
        sa.Column("surveyor_user_id", sa.UUID(), nullable=False),
        sa.Column("palms_observed", sa.Integer(), nullable=False),
        sa.Column("palms_attacked", sa.Integer(), nullable=False),
        sa.Column("area_observed_ha", sa.Numeric(), nullable=False),
        sa.Column("fronds_observed", sa.Integer(), nullable=False),
        sa.Column("fronds_damaged", sa.Integer(), nullable=False),
        sa.Column("damaged_frond_pct", sa.Numeric(), nullable=True),
        sa.Column("attacked_palms_per_ha", sa.Numeric(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("client_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["block_id"], ["blocks.id"], name=op.f("fk_census_surveys_block_id_blocks")),
        sa.ForeignKeyConstraint(
            ["cooperative_id"],
            ["cooperatives.id"],
            name=op.f("fk_census_surveys_cooperative_id_cooperatives"),
        ),
        sa.ForeignKeyConstraint(
            ["surveyor_user_id"], ["users.id"], name=op.f("fk_census_surveys_surveyor_user_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_census_surveys")),
    )
    op.create_table(
        "ingest_messages",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("device_id", sa.UUID(), nullable=False),
        sa.Column("seq", sa.BigInteger(), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("time_ok", sa.Boolean(), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("via", sa.Enum("wifi", "lora", name="ingest_via"), nullable=False),
        sa.Column("gateway_id", sa.Text(), nullable=True),
        sa.Column("rssi", sa.Integer(), nullable=True),
        sa.Column("battery_mv", sa.Integer(), nullable=True),
        sa.Column("raw_payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["device_id"], ["devices.id"], name=op.f("fk_ingest_messages_device_id_devices")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ingest_messages")),
        sa.UniqueConstraint("device_id", "seq", name=op.f("uq_ingest_messages_device_id_seq")),
    )
    op.create_table(
        "monitoring_points",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("cooperative_id", sa.UUID(), nullable=False),
        sa.Column("block_id", sa.UUID(), nullable=False),
        sa.Column(
            "kind",
            sa.Enum("sentinel", "rain_gauge", "peat_well", name="monitoring_point_kind"),
            nullable=False,
        ),
        sa.Column("code", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("lat", sa.Numeric(), nullable=True),
        sa.Column("lng", sa.Numeric(), nullable=True),
        sa.Column("mm_per_tip", sa.Numeric(), nullable=True),
        sa.Column("sensor_offset_cm", sa.Numeric(), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["block_id"], ["blocks.id"], name=op.f("fk_monitoring_points_block_id_blocks")),
        sa.ForeignKeyConstraint(
            ["cooperative_id"],
            ["cooperatives.id"],
            name=op.f("fk_monitoring_points_cooperative_id_cooperatives"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_monitoring_points")),
        sa.UniqueConstraint("cooperative_id", "code", name=op.f("uq_monitoring_points_cooperative_id_code")),
    )
    op.create_table(
        "monthly_reports",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("cooperative_id", sa.UUID(), nullable=False),
        sa.Column("period", sa.CHAR(length=7), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("generated_by", sa.UUID(), nullable=True),
        sa.Column("file_path", sa.Text(), nullable=False),
        sa.Column("summary", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["cooperative_id"],
            ["cooperatives.id"],
            name=op.f("fk_monthly_reports_cooperative_id_cooperatives"),
        ),
        sa.ForeignKeyConstraint(["generated_by"], ["users.id"], name=op.f("fk_monthly_reports_generated_by_users")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_monthly_reports")),
        sa.UniqueConstraint("cooperative_id", "period", name=op.f("uq_monthly_reports_cooperative_id_period")),
    )
    op.create_table(
        "recipients",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("cooperative_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("phone_e164", sa.Text(), nullable=False),
        sa.Column("role_label", sa.Text(), nullable=False),
        sa.Column("subscribed_types", postgresql.ARRAY(sa.Text()), server_default=sa.text("'{}'"), nullable=False),
        sa.Column("wa_opt_in_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["cooperative_id"], ["cooperatives.id"], name=op.f("fk_recipients_cooperative_id_cooperatives")
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_recipients_user_id_users")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_recipients")),
    )
    op.create_table(
        "sessions",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("token_hash", sa.Text(), nullable=False),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_sessions_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sessions")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_sessions_token_hash")),
    )
    op.create_table(
        "alerts",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("cooperative_id", sa.UUID(), nullable=False),
        sa.Column("block_id", sa.UUID(), nullable=True),
        sa.Column("monitoring_point_id", sa.UUID(), nullable=True),
        sa.Column("device_id", sa.UUID(), nullable=True),
        sa.Column(
            "type",
            sa.Enum(
                "catch_yellow",
                "census_red",
                "peat_water_low",
                "high_risk_period",
                "wet_week",
                "pheromone_due",
                "census_due",
                "device_offline",
                name="alert_type",
            ),
            nullable=False,
        ),
        sa.Column("level", sa.Enum("info", "yellow", "red", name="alert_level"), nullable=False),
        sa.Column("status", sa.Enum("open", "acknowledged", "resolved", name="alert_status"), nullable=False),
        sa.Column("dedupe_key", sa.Text(), nullable=False),
        sa.Column("period_key", sa.Text(), nullable=True),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("evidence", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("latest_evidence", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("trigger_count", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("last_triggered_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("escalated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("opened_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("acknowledged_by", sa.UUID(), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolved_by", sa.UUID(), nullable=True),
        sa.Column("resolution_note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["acknowledged_by"], ["users.id"], name=op.f("fk_alerts_acknowledged_by_users")),
        sa.ForeignKeyConstraint(["block_id"], ["blocks.id"], name=op.f("fk_alerts_block_id_blocks")),
        sa.ForeignKeyConstraint(
            ["cooperative_id"], ["cooperatives.id"], name=op.f("fk_alerts_cooperative_id_cooperatives")
        ),
        sa.ForeignKeyConstraint(["device_id"], ["devices.id"], name=op.f("fk_alerts_device_id_devices")),
        sa.ForeignKeyConstraint(
            ["monitoring_point_id"],
            ["monitoring_points.id"],
            name=op.f("fk_alerts_monitoring_point_id_monitoring_points"),
        ),
        sa.ForeignKeyConstraint(["resolved_by"], ["users.id"], name=op.f("fk_alerts_resolved_by_users")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_alerts")),
    )
    op.create_index(
        "uq_alerts_dedupe_key_period_key",
        "alerts",
        ["cooperative_id", "dedupe_key", "period_key"],
        unique=True,
        postgresql_where=sa.text("period_key IS NOT NULL"),
    )
    op.create_index(
        "uq_alerts_open_dedupe_key",
        "alerts",
        ["cooperative_id", "dedupe_key"],
        unique=True,
        postgresql_where=sa.text("status <> 'resolved'"),
    )
    op.create_table(
        "device_sensors",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("device_id", sa.UUID(), nullable=False),
        sa.Column("sensor_key", sa.Text(), nullable=False),
        sa.Column("monitoring_point_id", sa.UUID(), nullable=False),
        sa.Column("reading_kind", sa.Text(), nullable=False),
        sa.Column("active_from", sa.DateTime(timezone=True), nullable=False),
        sa.Column("active_to", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["device_id"], ["devices.id"], name=op.f("fk_device_sensors_device_id_devices")),
        sa.ForeignKeyConstraint(
            ["monitoring_point_id"],
            ["monitoring_points.id"],
            name=op.f("fk_device_sensors_monitoring_point_id_monitoring_points"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_device_sensors")),
    )
    op.create_index(
        "uq_device_sensors_active",
        "device_sensors",
        ["device_id", "sensor_key"],
        unique=True,
        postgresql_where=sa.text("active_to IS NULL"),
    )
    op.create_table(
        "actions",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("cooperative_id", sa.UUID(), nullable=False),
        sa.Column("alert_id", sa.UUID(), nullable=True),
        sa.Column("block_id", sa.UUID(), nullable=True),
        sa.Column("monitoring_point_id", sa.UUID(), nullable=True),
        sa.Column(
            "action_type",
            sa.Enum(
                "inspection",
                "larvae_collection",
                "breeding_site_destroyed",
                "insecticide_applied",
                "pheromone_replaced",
                "replanting",
                "trap_maintenance",
                "other",
                name="action_type",
            ),
            nullable=False,
        ),
        sa.Column("performed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("performed_by", sa.UUID(), nullable=False),
        sa.Column("quantity", sa.Numeric(), nullable=True),
        sa.Column("unit", sa.Text(), nullable=True),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["alert_id"], ["alerts.id"], name=op.f("fk_actions_alert_id_alerts")),
        sa.ForeignKeyConstraint(["block_id"], ["blocks.id"], name=op.f("fk_actions_block_id_blocks")),
        sa.ForeignKeyConstraint(
            ["cooperative_id"], ["cooperatives.id"], name=op.f("fk_actions_cooperative_id_cooperatives")
        ),
        sa.ForeignKeyConstraint(
            ["monitoring_point_id"],
            ["monitoring_points.id"],
            name=op.f("fk_actions_monitoring_point_id_monitoring_points"),
        ),
        sa.ForeignKeyConstraint(["performed_by"], ["users.id"], name=op.f("fk_actions_performed_by_users")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_actions")),
    )
    op.create_table(
        "notifications",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("cooperative_id", sa.UUID(), nullable=False),
        sa.Column("recipient_id", sa.UUID(), nullable=False),
        sa.Column("alert_id", sa.UUID(), nullable=True),
        sa.Column("message_type", sa.Text(), nullable=False),
        sa.Column("template_name", sa.Text(), nullable=False),
        sa.Column("channel", sa.Enum("preview", "whatsapp", name="notification_channel"), nullable=False),
        sa.Column("variables", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("rendered_text", sa.Text(), nullable=False),
        sa.Column(
            "status",
            sa.Enum("queued", "sent", "delivered", "read", "failed", name="notification_status"),
            nullable=False,
        ),
        sa.Column("attempt_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("provider_message_id", sa.Text(), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status_updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["alert_id"], ["alerts.id"], name=op.f("fk_notifications_alert_id_alerts")),
        sa.ForeignKeyConstraint(
            ["cooperative_id"], ["cooperatives.id"], name=op.f("fk_notifications_cooperative_id_cooperatives")
        ),
        sa.ForeignKeyConstraint(
            ["recipient_id"], ["recipients.id"], name=op.f("fk_notifications_recipient_id_recipients")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_notifications")),
    )
    op.create_table(
        "readings",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("monitoring_point_id", sa.UUID(), nullable=False),
        sa.Column("message_id", sa.BigInteger(), nullable=False),
        sa.Column("device_sensor_id", sa.UUID(), nullable=False),
        sa.Column("measured_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("kind", sa.Enum("catch", "rain_mm", "water_depth_cm", name="reading_kind"), nullable=False),
        sa.Column("raw_value", sa.Numeric(), nullable=False),
        sa.Column("value", sa.Numeric(), nullable=False),
        sa.Column("counter_reset", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["device_sensor_id"],
            ["device_sensors.id"],
            name=op.f("fk_readings_device_sensor_id_device_sensors"),
        ),
        sa.ForeignKeyConstraint(
            ["message_id"], ["ingest_messages.id"], name=op.f("fk_readings_message_id_ingest_messages")
        ),
        sa.ForeignKeyConstraint(
            ["monitoring_point_id"],
            ["monitoring_points.id"],
            name=op.f("fk_readings_monitoring_point_id_monitoring_points"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_readings")),
    )
    op.create_index(
        "ix_readings_device_sensor_measured_at", "readings", ["device_sensor_id", "measured_at"], unique=False
    )
    op.create_index(
        "ix_readings_point_kind_measured_at",
        "readings",
        ["monitoring_point_id", "kind", "measured_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_readings_point_kind_measured_at", table_name="readings")
    op.drop_index("ix_readings_device_sensor_measured_at", table_name="readings")
    op.drop_table("readings")
    op.drop_table("notifications")
    op.drop_table("actions")
    op.drop_index(
        "uq_device_sensors_active", table_name="device_sensors", postgresql_where=sa.text("active_to IS NULL")
    )
    op.drop_table("device_sensors")
    op.drop_index("uq_alerts_open_dedupe_key", table_name="alerts", postgresql_where=sa.text("status <> 'resolved'"))
    op.drop_index(
        "uq_alerts_dedupe_key_period_key",
        table_name="alerts",
        postgresql_where=sa.text("period_key IS NOT NULL"),
    )
    op.drop_table("alerts")
    op.drop_table("sessions")
    op.drop_table("recipients")
    op.drop_table("monthly_reports")
    op.drop_table("monitoring_points")
    op.drop_table("ingest_messages")
    op.drop_table("census_surveys")
    op.drop_table("users")
    op.drop_table("devices")
    op.drop_table("cooperative_settings")
    op.drop_table("blocks")
    op.drop_table("cooperatives")
    for enum_name in ENUM_TYPES:
        sa.Enum(name=enum_name).drop(op.get_bind(), checkfirst=False)
