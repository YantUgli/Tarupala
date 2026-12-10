"""Helpers of the A04 tests: demo client posting as TRP-D01, alert/notification queries, census rows."""

import uuid
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import Engine, select
from sqlalchemy.orm import sessionmaker

from app.main import create_app
from app.models import Alert, CensusSurvey, Notification
from app.models.enums import AlertType
from app.routers.deps import get_now
from app.rules import census
from app.spec import load_contract
from tests.conftest import FakeClock, T, make_client
from tests.demo_helpers import D01_KEY, catch, load_demo, payload

COOP = uuid.UUID("c0000000-0000-4000-8000-000000000001")
B3 = uuid.UUID("b0000000-0000-4000-8000-000000000003")
B5 = uuid.UUID("b0000000-0000-4000-8000-000000000005")
FIELD_OFFICER = uuid.UUID("f0000000-0000-4000-8000-000000000004")
G1_OFFSET = 25  # sensor_offset_cm of G1 in the fixture


class Board:
    """The physical board TRP-D01 posting through POST /ingest with a fake clock (one second per message)."""

    def __init__(self, engine: Engine, start: datetime) -> None:
        self.clock = FakeClock(start)
        app = create_app()
        app.dependency_overrides[get_now] = self.clock
        self.client: TestClient = make_client(engine, app)
        self.seq = 0
        self.total = 0

    def post(self, readings: list[dict[str, Any]]) -> None:
        self.seq += 1
        self.clock.advance(timedelta(seconds=1))
        response = self.client.post(
            "/api/v1/ingest", json=payload(self.seq, readings), headers={"X-Device-Key": D01_KEY}
        )
        assert response.status_code == 200, response.text

    def baseline(self, total: int = 57) -> None:
        """First message of the live mapping: the counter baseline (K29), S1 stays at 0."""
        self.total = total
        self.post([catch(total)])

    def drop(self, objects: int = 1) -> None:
        for _ in range(objects):
            self.total += 1
            self.post([catch(self.total)])

    def depth(self, depth_cm: float) -> None:
        self.post([{"sensor": "us1", "kind": "water_distance_cm", "value": depth_cm + G1_OFFSET}])


def demo_board(engine: Engine) -> Board:
    """Reset at T (16 Dec 2026 08:55 WIB); the board starts 5 s later, within the 30 s the simulators allow."""
    load_demo(engine, T)
    return Board(engine, T + timedelta(seconds=5))


def alerts(engine: Engine, type_: AlertType | None = None, *, new_only: bool = True) -> list[Alert]:
    """Alerts ordered by creation; `new_only` hides the two fixture history alerts."""
    with sessionmaker(bind=engine)() as session:
        stmt = select(Alert).order_by(Alert.opened_at, Alert.created_at)
        if type_ is not None:
            stmt = stmt.where(Alert.type == type_)
        rows = list(session.scalars(stmt))
    return [a for a in rows if not (new_only and str(a.id).startswith("a0000000-"))]


def notifications(engine: Engine, alert_id: uuid.UUID | None = None, *, new_only: bool = True) -> list[Notification]:
    with sessionmaker(bind=engine)() as session:
        stmt = select(Notification).order_by(Notification.created_at, Notification.recipient_id)
        if alert_id is not None:
            stmt = stmt.where(Notification.alert_id == alert_id)
        rows = list(session.scalars(stmt))
    return [n for n in rows if not (new_only and str(n.id).startswith("90000000-"))]


def census_row(
    *, survey_id: uuid.UUID, block_id: uuid.UUID = B3, palms_attacked: int = 6, area_ha: str = "1",
    fronds_observed: int = 0, fronds_damaged: int = 0, surveyed_at: date = date(2026, 12, 16), now: datetime = T,
) -> CensusSurvey:  # fmt: skip
    area = Decimal(area_ha)
    return CensusSurvey(
        id=survey_id,
        cooperative_id=COOP,
        block_id=block_id,
        surveyed_at=surveyed_at,
        surveyor_user_id=FIELD_OFFICER,
        palms_observed=136,
        palms_attacked=palms_attacked,
        area_observed_ha=area,
        fronds_observed=fronds_observed,
        fronds_damaged=fronds_damaged,
        damaged_frond_pct=census.damaged_frond_pct(fronds_observed, fronds_damaged),
        attacked_palms_per_ha=census.attacked_palms_per_ha(palms_attacked, area),
        notes=None,
        client_created_at=now,
        received_at=now,
    )


def contract_example(name: str) -> dict[str, Any]:
    return load_contract()["components"]["examples"][name]["value"]


STABLE_ALERT_FIELDS = (
    "type", "level", "status", "title", "trigger_count", "dedupe_key", "period_key",
    "escalated_at", "acknowledged_at", "acknowledged_by", "resolved_at", "resolved_by", "resolution_note",
)  # fmt: skip


def stable_alert(alert: Alert) -> dict[str, Any]:
    """The alert fields that do not depend on generated ids or the clock, in API shape."""
    return {
        "type": alert.type.value,
        "level": alert.level.value,
        "status": alert.status.value,
        "title": alert.title,
        "trigger_count": alert.trigger_count,
        "dedupe_key": alert.dedupe_key,
        "period_key": alert.period_key,
        "escalated_at": alert.escalated_at,
        "acknowledged_at": alert.acknowledged_at,
        "acknowledged_by": alert.acknowledged_by,
        "resolved_at": alert.resolved_at,
        "resolved_by": alert.resolved_by,
        "resolution_note": alert.resolution_note,
        "block_id": None if alert.block_id is None else str(alert.block_id),
        "monitoring_point_id": None if alert.monitoring_point_id is None else str(alert.monitoring_point_id),
        "device_id": None if alert.device_id is None else str(alert.device_id),
    }


def stable_example(example: dict[str, Any]) -> dict[str, Any]:
    keys = (*STABLE_ALERT_FIELDS, "block_id", "monitoring_point_id", "device_id")
    return {k: example[k] for k in keys}
