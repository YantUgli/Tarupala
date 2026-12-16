"""Snapshot builders of the rule engine (04 §7): read the database, hand pure values to `app/rules/`."""

import uuid
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.models import (
    Action,
    Alert,
    Block,
    CensusSurvey,
    Cooperative,
    CooperativeSettings,
    Device,
    DeviceSensor,
    MonitoringPoint,
    Reading,
)
from app.models.enums import ActionType, AlertStatus, MonitoringPointKind, ReadingKind
from app.rules import device_status
from app.rules.catch import CatchHistory, CatchSnapshot, SentinelWeek, WeekAverage
from app.rules.census_red import CensusSnapshot
from app.rules.device_offline import DeviceSnapshot
from app.rules.high_risk import HighRiskBlock
from app.rules.intents import RuleSettings, iso_week, week_bounds
from app.rules.peat import PeatReading, PeatSnapshot
from app.rules.reminders import CensusDueBlock, PheromoneDueBlock


def rule_settings(row: CooperativeSettings) -> RuleSettings:
    return RuleSettings(
        catch_yellow_per_trap_week=Decimal(row.catch_yellow_per_trap_week),
        census_red_frond_pct=Decimal(row.census_red_frond_pct),
        census_red_palms_per_ha=Decimal(row.census_red_palms_per_ha),
        peat_max_depth_cm=Decimal(row.peat_max_depth_cm),
        peat_warning_margin_cm=Decimal(row.peat_warning_margin_cm),
        peat_confirm_readings=row.peat_confirm_readings,
        catch_rising_weeks=row.catch_rising_weeks,
        catch_rising_min_growth_pct=Decimal(row.catch_rising_min_growth_pct),
        catch_rising_min_avg=Decimal(row.catch_rising_min_avg),
        census_interval_days=row.census_interval_days,
        pheromone_interval_weeks=row.pheromone_interval_weeks,
        pheromone_lead_days=row.pheromone_lead_days,
    )


def cooperative_settings(session: Session, cooperative_id: uuid.UUID) -> CooperativeSettings:
    row = session.get(CooperativeSettings, cooperative_id)
    if row is None:
        raise RuntimeError(f"cooperative {cooperative_id} has no settings row")
    return row


def cooperative_timezone(session: Session, cooperative_id: uuid.UUID) -> str:
    tz = session.scalar(select(Cooperative.timezone).where(Cooperative.id == cooperative_id))
    if tz is None:
        raise RuntimeError(f"cooperative {cooperative_id} not found")
    return tz


def _active_mapping(at: datetime):
    return and_(DeviceSensor.active_from <= at, or_(DeviceSensor.active_to.is_(None), DeviceSensor.active_to > at))


def current_device(session: Session, point_id: uuid.UUID, at: datetime) -> Device | None:
    """Device of the mapping that feeds the point at `at` (latest `active_from` when several overlap)."""
    stmt = (
        select(Device)
        .join(DeviceSensor, DeviceSensor.device_id == Device.id)
        .where(DeviceSensor.monitoring_point_id == point_id, _active_mapping(at))
        .order_by(DeviceSensor.active_from.desc())
        .limit(1)
    )
    return session.scalar(stmt)


def point_source(
    session: Session, point_id: uuid.UUID, settings: CooperativeSettings, now: datetime
) -> tuple[Device | None, bool]:
    """Current device of a point and whether it is online (04 §3b). No current device, or an inactive one,
    counts as offline (A04 proposal §3); the dashboard (A05) uses the same function as the rules."""
    device = current_device(session, point_id, now)
    if device is None or not device.is_active:
        return device, False
    offline = device_status.is_offline(
        is_active=device.is_active,
        last_seen_at=device.last_seen_at,
        created_at=device.created_at,
        interval_s=device_status.effective_interval_s(
            device.report_interval_s, settings.demo_mode, settings.report_interval_s
        ),
        offline_factor=float(settings.device_offline_factor),
        offline_min_s=settings.device_offline_min_s,
        now=now,
    )
    return device, not offline


def catch_snapshot(session: Session, cooperative_id: uuid.UUID, now: datetime) -> CatchSnapshot:
    """Running-week catch per active sentinel (04 §3c) with the online/simulated state of its device.

    A sentinel is `simulated` when its current device is simulated or when a simulated device delivered some of
    this week's catch (K9). A sentinel without a current device is counted as offline.
    """
    settings = cooperative_settings(session, cooperative_id)
    timezone = cooperative_timezone(session, cooperative_id)
    start, end = week_bounds(now, timezone)
    in_week = and_(
        Reading.monitoring_point_id == MonitoringPoint.id,
        Reading.kind == ReadingKind.CATCH,
        Reading.measured_at >= start,
        Reading.measured_at < end,
    )
    total = select(func.coalesce(func.sum(Reading.value), 0)).where(in_week).correlate(MonitoringPoint)
    simulated_catch = (
        select(Reading.id)
        .join(DeviceSensor, DeviceSensor.id == Reading.device_sensor_id)
        .join(Device, Device.id == DeviceSensor.device_id)
        .where(in_week, Reading.value > 0, Device.is_simulated.is_(True))
        .correlate(MonitoringPoint)
        .exists()
    )
    stmt = (
        select(MonitoringPoint, Block.code, total.scalar_subquery(), simulated_catch)
        .join(Block, Block.id == MonitoringPoint.block_id)
        .where(
            MonitoringPoint.cooperative_id == cooperative_id,
            MonitoringPoint.kind == MonitoringPointKind.SENTINEL,
            MonitoringPoint.is_active.is_(True),
        )
        .order_by(MonitoringPoint.code)
    )
    sentinels = []
    for point, block_code, catch, had_simulated in session.execute(stmt).all():
        device, online = point_source(session, point.id, settings, now)
        sentinels.append(
            SentinelWeek(
                code=point.code,
                block_code=block_code,
                catch=Decimal(catch),
                online=online,
                simulated=bool(had_simulated) or (device is not None and device.is_simulated),
            )
        )
    return CatchSnapshot(cooperative_id=cooperative_id, timezone=timezone, sentinels=tuple(sentinels))


def _finished_week_rows(
    session: Session, cooperative_id: uuid.UUID, start: datetime, end: datetime
) -> list[tuple[MonitoringPoint, str, Decimal, int, bool]]:
    """Active sentinels with their catch of [start, end): total, number of catch readings (a 0 counts, 04 §3c) and
    whether a simulated device delivered some of it."""
    in_week = and_(
        Reading.monitoring_point_id == MonitoringPoint.id,
        Reading.kind == ReadingKind.CATCH,
        Reading.measured_at >= start,
        Reading.measured_at < end,
    )
    total = select(func.coalesce(func.sum(Reading.value), 0)).where(in_week).correlate(MonitoringPoint)
    count = select(func.count(Reading.id)).where(in_week).correlate(MonitoringPoint)
    simulated_catch = (
        select(Reading.id)
        .join(DeviceSensor, DeviceSensor.id == Reading.device_sensor_id)
        .join(Device, Device.id == DeviceSensor.device_id)
        .where(in_week, Reading.value > 0, Device.is_simulated.is_(True))
        .correlate(MonitoringPoint)
        .exists()
    )
    stmt = (
        select(MonitoringPoint, Block.code, total.scalar_subquery(), count.scalar_subquery(), simulated_catch)
        .join(Block, Block.id == MonitoringPoint.block_id)
        .where(
            MonitoringPoint.cooperative_id == cooperative_id,
            MonitoringPoint.kind == MonitoringPointKind.SENTINEL,
            MonitoringPoint.is_active.is_(True),
        )
        .order_by(MonitoringPoint.code)
    )
    return [(p, code, Decimal(t), int(c), bool(s)) for p, code, t, c, s in session.execute(stmt).all()]


def catch_history(session: Session, cooperative_id: uuid.UUID, now: datetime, weeks: int) -> CatchHistory:
    """Finished weeks W-`weeks`..W for 4.2, W being the week before the one `now` is in (04 §3a). The average of a
    week divides by the sentinels that have a catch reading in it (04 §3c); a sentinel without one is `online`
    False, which the rule reports as offline."""
    timezone = cooperative_timezone(session, cooperative_id)
    averages: list[WeekAverage] = []
    sentinels: tuple[SentinelWeek, ...] = ()
    for back in range(weeks, -1, -1):  # oldest first, ends with W
        reference = now - timedelta(days=7 * (back + 1))
        start, end = week_bounds(reference, timezone)
        rows = _finished_week_rows(session, cooperative_id, start, end)
        counted = [r for r in rows if r[3] > 0]
        avg = sum((r[2] for r in counted), Decimal(0)) / len(counted) if counted else None
        averages.append(WeekAverage(week=iso_week(reference, timezone), avg=avg))
        if back == 0:
            sentinels = tuple(
                SentinelWeek(
                    code=point.code,
                    block_code=block_code,
                    catch=catch,
                    online=n_readings > 0,
                    simulated=had_simulated
                    or ((device := current_device(session, point.id, now)) is not None and device.is_simulated),
                )
                for point, block_code, catch, n_readings, had_simulated in rows
            )
    return CatchHistory(cooperative_id=cooperative_id, weeks=tuple(averages), sentinels=sentinels)


def high_risk_blocks(session: Session, cooperative_id: uuid.UUID) -> tuple[HighRiskBlock, ...]:
    """Every block with the window of its open 4.5 notice (None when it has none)."""
    open_period = (
        select(Alert.period_key)
        .where(
            Alert.cooperative_id == cooperative_id,
            Alert.block_id == Block.id,
            Alert.dedupe_key == func.concat("high_risk_period:", Block.id),
            Alert.status != AlertStatus.RESOLVED,
        )
        .correlate(Block)
        .scalar_subquery()
    )
    stmt = (
        select(Block.id, Block.code, Block.felling_date, open_period)
        .where(Block.cooperative_id == cooperative_id)
        .order_by(Block.code)
    )
    return tuple(
        HighRiskBlock(
            cooperative_id=cooperative_id, block_id=block_id, code=code, felling_date=felling, open_period_key=period
        )
        for block_id, code, felling, period in session.execute(stmt).all()
    )


def peat_point(session: Session, point_id: uuid.UUID) -> MonitoringPoint | None:
    """The point when it is an active peat well, otherwise None (4.4 runs only for those)."""
    point = session.get(MonitoringPoint, point_id)
    if point is None or point.kind != MonitoringPointKind.PEAT_WELL or not point.is_active:
        return None
    return point


def peat_snapshot(session: Session, point: MonitoringPoint, settings: RuleSettings) -> PeatSnapshot:
    stmt = (
        select(Reading, Device.is_simulated)
        .join(DeviceSensor, DeviceSensor.id == Reading.device_sensor_id)
        .join(Device, Device.id == DeviceSensor.device_id)
        .where(Reading.monitoring_point_id == point.id, Reading.kind == ReadingKind.WATER_DEPTH_CM)
        .order_by(Reading.measured_at.desc(), Reading.id.desc())
        .limit(settings.peat_confirm_readings)
    )
    rows = list(reversed(session.execute(stmt).all()))
    dedupe_key = f"peat_water_low:{point.id}"
    same_key = (Alert.cooperative_id == point.cooperative_id, Alert.dedupe_key == dedupe_key)
    has_open = session.scalar(select(Alert.id).where(*same_key, Alert.status != AlertStatus.RESOLVED)) is not None
    last_triggered = session.scalar(select(func.max(Alert.last_triggered_at)).where(*same_key))
    min_since = None
    if last_triggered is not None and not has_open:
        min_since = session.scalar(
            select(func.min(Reading.value)).where(
                Reading.monitoring_point_id == point.id,
                Reading.kind == ReadingKind.WATER_DEPTH_CM,
                Reading.measured_at > last_triggered,
            )
        )
    return PeatSnapshot(
        cooperative_id=point.cooperative_id,
        block_id=point.block_id,
        monitoring_point_id=point.id,
        point_code=point.code,
        readings=tuple(PeatReading(measured_at=r.measured_at, depth_cm=Decimal(r.value)) for r, _ in rows),
        has_open_alert=has_open,
        had_alert=last_triggered is not None,
        min_depth_since_last_alert=None if min_since is None else Decimal(min_since),
        simulated=any(sim for _, sim in rows),
    )


def census_snapshot(session: Session, survey_id: uuid.UUID) -> CensusSnapshot:
    row = session.execute(
        select(CensusSurvey, Block.code)
        .join(Block, Block.id == CensusSurvey.block_id)
        .where(CensusSurvey.id == survey_id)
    ).first()
    if row is None:
        raise LookupError(f"census survey {survey_id} not found")
    survey, block_code = row
    return CensusSnapshot(
        survey_id=survey.id,
        cooperative_id=survey.cooperative_id,
        block_id=survey.block_id,
        block_code=block_code,
        surveyed_at=survey.surveyed_at,
        damaged_frond_pct=None if survey.damaged_frond_pct is None else Decimal(survey.damaged_frond_pct),
        attacked_palms_per_ha=None if survey.attacked_palms_per_ha is None else Decimal(survey.attacked_palms_per_ha),
    )


def cooperative_ids(session: Session) -> list[uuid.UUID]:
    return list(session.scalars(select(Cooperative.id).order_by(Cooperative.id)))


def device_snapshots(
    session: Session, cooperative_id: uuid.UUID, now: datetime, only: uuid.UUID | None = None
) -> list[DeviceSnapshot]:
    """Devices of a cooperative for 4.9, active or not (an inactive one yields the resolve intent, DO-05).

    `affected_points` = codes of the points with a mapping active at `now`."""
    coop = cooperative_settings(session, cooperative_id)
    timezone = cooperative_timezone(session, cooperative_id)
    stmt = select(Device).where(Device.cooperative_id == cooperative_id).order_by(Device.device_uid)
    if only is not None:
        stmt = stmt.where(Device.id == only)
    snapshots = []
    for device in session.scalars(stmt):
        codes = session.scalars(
            select(MonitoringPoint.code)
            .join(DeviceSensor, DeviceSensor.monitoring_point_id == MonitoringPoint.id)
            .where(DeviceSensor.device_id == device.id, _active_mapping(now))
            .distinct()
            .order_by(MonitoringPoint.code)
        )
        snapshots.append(
            DeviceSnapshot(
                cooperative_id=cooperative_id,
                device_id=device.id,
                device_uid=device.device_uid,
                is_simulated=device.is_simulated,
                is_active=device.is_active,
                last_seen_at=device.last_seen_at,
                created_at=device.created_at,
                interval_s=device_status.effective_interval_s(
                    device.report_interval_s, coop.demo_mode, coop.report_interval_s
                ),
                offline_factor=float(coop.device_offline_factor),
                offline_min_s=coop.device_offline_min_s,
                timezone=timezone,
                affected_points=tuple(codes),
            )
        )
    return snapshots


def census_due_blocks(session: Session, cooperative_id: uuid.UUID) -> tuple[CensusDueBlock, ...]:
    """Every active block with the date of its latest census survey and the period_key of its open census_due (4.7)."""
    latest_survey = (
        select(func.max(CensusSurvey.surveyed_at))
        .where(CensusSurvey.cooperative_id == cooperative_id, CensusSurvey.block_id == Block.id)
        .correlate(Block)
        .scalar_subquery()
    )
    open_period = (
        select(Alert.period_key)
        .where(
            Alert.cooperative_id == cooperative_id,
            Alert.block_id == Block.id,
            Alert.dedupe_key == func.concat("census_due:", Block.id),
            Alert.status != AlertStatus.RESOLVED,
        )
        .correlate(Block)
        .scalar_subquery()
    )
    stmt = (
        select(Block.id, Block.code, latest_survey, open_period)
        .where(Block.cooperative_id == cooperative_id)
        .order_by(Block.code)
    )
    return tuple(
        CensusDueBlock(
            cooperative_id=cooperative_id,
            block_id=block_id,
            code=code,
            last_surveyed_at=last_survey,
            open_period_key=open_period_key,
        )
        for block_id, code, last_survey, open_period_key in session.execute(stmt).all()
    )


def pheromone_due_blocks(session: Session, cooperative_id: uuid.UUID) -> tuple[PheromoneDueBlock, ...]:
    """Every active block with the most recent pheromone_replaced dates (block-level and coop-level) and open notice."""
    # Most recent cooperative-level replacement (block_id IS NULL)
    coop_replaced = session.scalar(
        select(func.max(Action.performed_at)).where(
            Action.cooperative_id == cooperative_id,
            Action.action_type == ActionType.PHEROMONE_REPLACED,
            Action.block_id.is_(None),
        )
    )
    coop_date = coop_replaced.date() if coop_replaced is not None else None

    last_block_replaced_sub = (
        select(func.max(Action.performed_at))
        .where(
            Action.cooperative_id == cooperative_id,
            Action.action_type == ActionType.PHEROMONE_REPLACED,
            Action.block_id == Block.id,
        )
        .correlate(Block)
        .scalar_subquery()
    )
    open_period = (
        select(Alert.period_key)
        .where(
            Alert.cooperative_id == cooperative_id,
            Alert.block_id == Block.id,
            Alert.dedupe_key == func.concat("pheromone_due:", Block.id),
            Alert.status != AlertStatus.RESOLVED,
        )
        .correlate(Block)
        .scalar_subquery()
    )
    stmt = (
        select(Block.id, Block.code, last_block_replaced_sub, open_period)
        .where(Block.cooperative_id == cooperative_id)
        .order_by(Block.code)
    )
    return tuple(
        PheromoneDueBlock(
            cooperative_id=cooperative_id,
            block_id=block_id,
            code=code,
            last_block_replaced=last_blk.date() if last_blk is not None else None,
            last_coop_replaced=coop_date,
            open_period_key=open_pkey,
        )
        for block_id, code, last_blk, open_pkey in session.execute(stmt).all()
    )
