"""submitCensusSurvey (01 §3b): raw numbers in, derived values computed here, rule 4.3 in the same transaction.

Idempotent on the id created by the phone (CR-07, K49):
- new id -> 201, stored, `on_census_stored` runs (alert + queued messages commit with the survey);
- same id, same content -> 200 with the stored survey, rules are NOT run again (trigger_count stays);
- same id, other content -> 409 census_id_conflict.
4.7 census_due resolve: when a new survey is stored, the open census_due notice for that block is closed in the
same transaction (PS-03). No WhatsApp message is sent (04 §5c). `resolved_by = null`.
"""

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.models import CensusSurvey, User
from app.problems import ProblemError
from app.repositories import census as repo
from app.rules import census
from app.rules.intents import AlertIntent
from app.schemas.field import CensusSurveyCreate
from app.services import alert_applier, evaluation

_MONTHS = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")

CONFLICT = "Isian sensus dengan id ini sudah tersimpan dengan isi yang berbeda."
COMPARED = (
    "block_id",
    "surveyed_at",
    "palms_observed",
    "palms_attacked",
    "area_observed_ha",
    "fronds_observed",
    "fronds_damaged",
    "notes",
    "client_created_at",
)


@dataclass(frozen=True)
class Submitted:
    created: bool
    survey: dict[str, Any]


def serialize(row: repo.CensusRow) -> dict[str, Any]:
    s, block_code, surveyor_name = row
    return {
        "id": s.id,
        "block_id": s.block_id,
        "block_code": block_code,
        "surveyed_at": s.surveyed_at,
        "palms_observed": s.palms_observed,
        "palms_attacked": s.palms_attacked,
        "area_observed_ha": s.area_observed_ha,
        "fronds_observed": s.fronds_observed,
        "fronds_damaged": s.fronds_damaged,
        "damaged_frond_pct": None if s.damaged_frond_pct is None else float(s.damaged_frond_pct),
        "attacked_palms_per_ha": float(s.attacked_palms_per_ha),
        "notes": s.notes,
        "client_created_at": s.client_created_at,
        "surveyor": {"id": s.surveyor_user_id, "name": surveyor_name},
        "received_at": s.received_at,
    }


def _validate(session: Session, cooperative_id: uuid.UUID, body: CensusSurveyCreate) -> None:
    errors = []
    if body.palms_attacked > body.palms_observed:
        errors.append({"field": "palms_attacked", "message": "Tidak boleh lebih dari pokok yang diamati."})
    if body.fronds_damaged > body.fronds_observed:
        errors.append({"field": "fronds_damaged", "message": "Tidak boleh lebih dari pelepah yang diamati."})
    if repo.block_of_cooperative(session, cooperative_id, body.block_id) is None:
        errors.append({"field": "block_id", "message": "Blok tidak ditemukan di koperasi ini."})
    if errors:
        raise ProblemError(422, "validation_error", "Ada isian yang tidak sah.", errors)


def _same_content(stored: CensusSurvey, cooperative_id: uuid.UUID, body: CensusSurveyCreate) -> bool:
    if stored.cooperative_id != cooperative_id:
        return False
    return all(getattr(stored, f) == getattr(body, f) for f in COMPARED)


def submit(
    session: Session, cooperative_id: uuid.UUID, user: User, body: CensusSurveyCreate, now: datetime
) -> Submitted:
    """Store a census survey and run rule 4.3 for a new one. Commits."""
    try:
        _validate(session, cooperative_id, body)
        values = {
            **body.model_dump(),
            "cooperative_id": cooperative_id,
            "surveyor_user_id": user.id,
            "damaged_frond_pct": census.damaged_frond_pct(body.fronds_observed, body.fronds_damaged),
            "attacked_palms_per_ha": census.attacked_palms_per_ha(body.palms_attacked, body.area_observed_ha),
            "received_at": now,
        }
        created = repo.insert_if_new(session, values)
        row = repo.survey(session, body.id)
        assert row is not None
        if not created and not _same_content(row[0], cooperative_id, body):
            raise ProblemError(409, "census_id_conflict", CONFLICT)
        if created:
            evaluation.on_census_stored(session, survey_id=body.id, now=now)
            # 4.7 auto-close: resolve any open census_due notice for this block (PS-03). No message.
            surveyed_at_local = row[0].surveyed_at
            resolve_intent = AlertIntent(
                action="resolve",
                type="census_due",
                level=None,
                dedupe_key=f"census_due:{body.block_id}",
                period_key=None,
                cooperative_id=cooperative_id,
                block_id=body.block_id,
                monitoring_point_id=None,
                device_id=None,
                title="",
                evidence={},
                resolution_note=f"Sensus blok {row[1]} diterima {surveyed_at_local.day} "
                f"{_MONTHS[surveyed_at_local.month - 1]} {surveyed_at_local.year}",
            )
            alert_applier.apply_intent(session, resolve_intent, now)
        survey = serialize(row)
        session.commit()
    except Exception:
        session.rollback()
        raise
    return Submitted(created=created, survey=survey)


def list_surveys(
    session: Session, cooperative_id: uuid.UUID, *, block_id: uuid.UUID | None, before: datetime | None, limit: int
) -> dict[str, Any]:
    """listCensusSurveys: newest first. Same fields (and stored derived values) as the submit response."""
    if block_id is not None and repo.block_of_cooperative(session, cooperative_id, block_id) is None:
        raise ProblemError(
            422,
            "validation_error",
            "Ada isian yang tidak sah.",
            [{"field": "block_id", "message": "Blok tidak ditemukan di koperasi ini."}],
        )
    rows, next_before = repo.survey_page(session, cooperative_id, block_id=block_id, before=before, limit=limit)
    return {"items": [serialize(r) for r in rows], "next_before": next_before}
