"""Demo cooperative loader and "Reset peragaan" (04 §8c, fixtures/README.md §5).

`load_demo_cooperative` is the whole fixture load for load time T, in the caller's transaction:
delete transaction data -> master data (A02 loader: passwords reset, sessions kept) -> history and live mappings
-> history replay through the ingest service with rules (and so messages) off -> census (derived values computed
here), alerts, actions and history messages (`rendered_text` from whatsapp/templates.py, never sent).
Used by `resetDemo` and by `python -m app.seed`.
"""

import logging
import uuid
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.config import Settings
from app.models import Action, Alert, CensusSurvey, Notification
from app.problems import ProblemError
from app.repositories import demo as repo
from app.rules import census
from app.services import evaluation
from app.services import ingest as ingest_service
from app.services.device_payload import parse_sent_at
from app.services.fixture_history import build_history_messages
from app.services.fixture_time import FixtureClock
from app.services.seed import MasterData, SeedRefused, load_master_data
from app.spec import load_demo_fixture, load_templates
from app.timeutil import to_api_datetime

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class DemoRecords:
    census_surveys: list[dict[str, Any]]
    alerts: list[dict[str, Any]]
    actions: list[dict[str, Any]]
    notifications: list[dict[str, Any]]


def _uuid(value: str | None) -> uuid.UUID | None:
    return uuid.UUID(value) if value is not None else None


def _json(node: Any) -> Any:
    """JSONB values in the resolver's shape: dates as YYYY-MM-DD, date-times as UTC `Z`."""
    if isinstance(node, datetime):
        return to_api_datetime(node)
    if isinstance(node, date):
        return node.isoformat()
    if isinstance(node, dict):
        return {k: _json(v) for k, v in node.items()}
    if isinstance(node, list):
        return [_json(v) for v in node]
    return node


def build_records(data: dict[str, Any], now: datetime) -> DemoRecords:
    """Pure part: fixture census, alerts, actions and notifications as column dicts for load time T."""
    coop_id = uuid.UUID(data["cooperative"]["id"])
    clock = FixtureClock(now, data["cooperative"]["timezone"])
    resolved = clock.resolve({k: data[k] for k in ("census_surveys", "alerts", "actions", "notifications")})

    surveys = []
    for c in resolved["census_surveys"]:
        area = Decimal(str(c["area_observed_ha"]))
        surveys.append(
            {
                **c,
                "id": uuid.UUID(c["id"]),
                "cooperative_id": coop_id,
                "block_id": uuid.UUID(c["block_id"]),
                "surveyor_user_id": uuid.UUID(c["surveyor_user_id"]),
                "area_observed_ha": area,
                "damaged_frond_pct": census.damaged_frond_pct(c["fronds_observed"], c["fronds_damaged"]),
                "attacked_palms_per_ha": census.attacked_palms_per_ha(c["palms_attacked"], area),
            }
        )

    id_fields = ("id", "block_id", "monitoring_point_id", "device_id", "acknowledged_by", "resolved_by", "alert_id")
    alerts = [
        {
            **a,
            **{f: _uuid(a[f]) for f in id_fields if f in a},
            "cooperative_id": coop_id,
            "evidence": _json(a["evidence"]),
            "latest_evidence": _json(a["latest_evidence"]),
        }
        for a in resolved["alerts"]
    ]
    actions = [
        {
            **a,
            **{f: _uuid(a[f]) for f in ("id", "alert_id", "block_id", "monitoring_point_id", "performed_by")},
            "cooperative_id": coop_id,
            # A fixture action is recorded when it was done (MonthlyReportDemo: created_at = performed_at).
            "created_at": a.get("created_at", a["performed_at"]),
        }
        for a in resolved["actions"]
    ]
    templates = load_templates()
    notifications = [
        {
            **n,
            **{f: _uuid(n[f]) for f in ("id", "recipient_id", "alert_id")},
            "cooperative_id": coop_id,
            "variables": _json(n["variables"]),
            "rendered_text": templates.render(n["template_name"], _json(n["variables"])),
            "next_attempt_at": n["created_at"],
        }
        for n in resolved["notifications"]
    ]
    return DemoRecords(surveys, alerts, actions, notifications)


def load_demo_cooperative(session: Session, data: dict[str, Any], now: datetime, settings: Settings) -> list[str]:
    """Full fixture load for T = `now` (README §5 steps 2–7). Does not commit; returns PDF paths to remove."""
    if settings.app_env == "prod":
        raise SeedRefused("fixture loader refuses to run with APP_ENV=prod (fixtures/README.md §7)")
    coop_id = uuid.UUID(data["cooperative"]["id"])

    repo.lock_devices(session, coop_id)
    pdfs = repo.report_files(session, coop_id)
    repo.delete_transaction_data(session, coop_id)  # step 3

    master: MasterData = load_master_data(session, data, now, settings)  # steps 4–6 (last_seq empty)
    devices = {d["device_uid"]: d["id"] for d in master.devices}

    messages = build_history_messages(data, now)  # step 7: history through the one ingest service
    for message in messages:
        sent_at = parse_sent_at(message["sent_at"])
        assert sent_at is not None
        ingest_service.ingest(
            session, devices[message["device_id"]], message, received_at=sent_at, evaluate_rules=False
        )

    records = build_records(data, now)
    repo.insert_rows(session, CensusSurvey, records.census_surveys)
    repo.insert_rows(session, Alert, records.alerts)
    repo.insert_rows(session, Action, records.actions)
    repo.insert_rows(session, Notification, records.notifications)
    session.flush()
    logger.info(
        "data contoh dimuat",
        extra={"cooperative_id": str(coop_id), "loaded_at": now.isoformat(), "history_messages": len(messages)},
    )
    return pdfs


def _remove_files(paths: list[str], reports_dir: Path) -> None:
    root = reports_dir.resolve()
    for raw in paths:
        path = Path(raw) if Path(raw).is_absolute() else root / raw
        try:
            if path.resolve().is_relative_to(root):
                path.unlink(missing_ok=True)
        except OSError:
            logger.warning("berkas rekap tidak bisa dihapus", extra={"path": str(path)})


def reset_demo(session: Session, cooperative_id: uuid.UUID, now: datetime, settings: Settings) -> datetime:
    """resetDemo: only the demo cooperative, only with demo_mode on, never with APP_ENV=prod. Commits."""
    if settings.app_env == "prod":
        raise ProblemError(403, "forbidden", "Reset peragaan tidak tersedia di lingkungan produksi.")
    if not repo.demo_mode(session, cooperative_id):
        raise ProblemError(403, "demo_mode_off", "Fitur peragaan hanya aktif saat demo_mode menyala.")
    data = load_demo_fixture()
    if str(cooperative_id) != data["cooperative"]["id"]:
        raise ProblemError(403, "forbidden", "Reset peragaan hanya untuk koperasi contoh.")
    try:
        pdfs = load_demo_cooperative(session, data, now, settings)
        session.commit()
    except Exception:
        session.rollback()
        raise
    _remove_files(pdfs, settings.reports_dir)
    logger.info("reset peragaan", extra={"cooperative_id": str(cooperative_id), "reset_at": now.isoformat()})
    return now


def evaluate_now(
    session: Session, cooperative_id: uuid.UUID, scope: evaluation.Scope, now: datetime, settings: Settings
) -> evaluation.Counts:
    """evaluateNow: the worker's daily and/or weekly evaluation with `now` as the time, only with demo_mode on.

    Ignores `job_runs.last_period` and does not change it, so the button can be pressed again (the alerts' own
    `period_key` still stops doubles). Commits."""
    if not repo.demo_mode(session, cooperative_id):
        raise ProblemError(403, "demo_mode_off", "Fitur peragaan hanya aktif saat demo_mode menyala.")
    try:
        counts = evaluation.run_scope(session, cooperative_id, scope, now, settings)
        session.commit()
    except Exception:
        session.rollback()
        raise
    logger.info(
        "evaluasi sekarang",
        extra={
            "scope": scope,
            "alerts_created": counts.created,
            "alerts_updated": counts.updated,
            "alerts_resolved": counts.resolved,
        },
    )
    return counts
