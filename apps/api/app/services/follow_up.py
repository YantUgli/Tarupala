"""Alert follow-up (A10, 04 §5a): acknowledgeAlert, resolveAlert, createAction, listActions.

- acknowledge: open -> acknowledged (K4); again = 200 unchanged, the first `acknowledged_by` stays; resolved -> 409.
  Level `info` is acknowledged like the others: the contract's x-roles does not tell them apart.
- resolve: yellow/red by manager, ICS, admin; `info` only by admin (else 403 auto_resolve_only). From open or
  acknowledged; resolved -> 409 alert_already_resolved, the note is never overwritten. An optional action is stored
  in the same transaction (any failure rolls both back). No WhatsApp message is queued by closing (04 §5c).
- createAction: any role. `performed_at` may be at most FUTURE_TOLERANCE ahead of the server clock. A block,
  point or alert of another cooperative is refused with 422 `validation_error` on that field (as in the census
  form); an alert that is already resolved is allowed (staff record a check after the manager closed it).
  Recording an action never closes an alert.
`pheromone_replaced` keeps `block_id` null for a cooperative-wide action; the future 04 §4.8 rule reads it.
"""

import uuid
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.models import Action, Alert, User
from app.models.enums import AlertLevel, AlertStatus, UserRole
from app.problems import ProblemError
from app.repositories import census as census_repo
from app.repositories import follow_up as repo
from app.schemas.follow_up import ActionCreate, ResolveAlertRequest
from app.services import dashboard

FUTURE_TOLERANCE = timedelta(minutes=5)
ALREADY_RESOLVED = "Peringatan ini sudah ditutup."


def _locked(session: Session, cooperative_id: uuid.UUID, alert_id: str) -> Alert:
    try:
        parsed = uuid.UUID(alert_id)
    except ValueError:
        parsed = None
    alert = None if parsed is None else repo.locked_alert(session, cooperative_id, parsed)
    if alert is None:
        raise ProblemError(404, "not_found", "Peringatan tidak ditemukan.")
    return alert


def acknowledge(
    session: Session, cooperative_id: uuid.UUID, alert_id: str, user: User, now: datetime
) -> dict[str, Any]:
    try:
        alert = _locked(session, cooperative_id, alert_id)
        if alert.status == AlertStatus.RESOLVED:
            raise ProblemError(409, "alert_already_resolved", ALREADY_RESOLVED)
        if alert.status == AlertStatus.OPEN:
            alert.status = AlertStatus.ACKNOWLEDGED
            alert.acknowledged_at = now
            alert.acknowledged_by = user.id
        session.commit()
    except Exception:
        session.rollback()
        raise
    return dashboard.get_alert(session, cooperative_id, alert_id, user)


def _validate_action(
    session: Session, cooperative_id: uuid.UUID, body: ActionCreate, now: datetime, prefix: str = ""
) -> None:
    errors = []
    if body.performed_at > now + FUTURE_TOLERANCE:
        errors.append({"field": f"{prefix}performed_at", "message": "Tidak boleh di masa depan."})
    if body.block_id is not None and census_repo.block_of_cooperative(session, cooperative_id, body.block_id) is None:
        errors.append({"field": f"{prefix}block_id", "message": "Blok tidak ditemukan di koperasi ini."})
    if body.monitoring_point_id is not None and not repo.point_of_cooperative(
        session, cooperative_id, body.monitoring_point_id
    ):
        errors.append({"field": f"{prefix}monitoring_point_id", "message": "Titik tidak ditemukan di koperasi ini."})
    if body.alert_id is not None and not repo.alert_of_cooperative(session, cooperative_id, body.alert_id):
        errors.append({"field": f"{prefix}alert_id", "message": "Peringatan tidak ditemukan di koperasi ini."})
    if errors:
        raise ProblemError(422, "validation_error", "Ada isian yang tidak sah.", errors)


def _store_action(session: Session, cooperative_id: uuid.UUID, body: ActionCreate, user: User, now: datetime) -> Action:
    action = Action(
        cooperative_id=cooperative_id,
        alert_id=body.alert_id,
        block_id=body.block_id,
        monitoring_point_id=body.monitoring_point_id,
        action_type=body.action_type,
        performed_at=body.performed_at,
        performed_by=user.id,
        quantity=body.quantity,
        unit=body.unit,
        description=body.description,
        created_at=now,
    )
    repo.add_action(session, action)
    return action


def resolve(
    session: Session, cooperative_id: uuid.UUID, alert_id: str, body: ResolveAlertRequest, user: User, now: datetime
) -> dict[str, Any]:
    try:
        alert = _locked(session, cooperative_id, alert_id)
        if alert.level == AlertLevel.INFO and user.role != UserRole.TARUPALA_ADMIN:
            raise ProblemError(403, "auto_resolve_only", "Pemberitahuan ini ditutup otomatis oleh sistem.")
        if alert.status == AlertStatus.RESOLVED:
            raise ProblemError(409, "alert_already_resolved", ALREADY_RESOLVED)
        if body.action is not None:
            if body.action.alert_id not in (None, alert.id):
                raise ProblemError(
                    422,
                    "validation_error",
                    "Ada isian yang tidak sah.",
                    [{"field": "action.alert_id", "message": "Harus kosong atau peringatan yang ditutup."}],
                )
            action_body = body.action.model_copy(
                update={
                    "alert_id": alert.id,
                    "block_id": body.action.block_id or alert.block_id,
                    "monitoring_point_id": body.action.monitoring_point_id or alert.monitoring_point_id,
                }
            )
            _validate_action(session, cooperative_id, action_body, now, "action.")
            _store_action(session, cooperative_id, action_body, user, now)
        alert.status = AlertStatus.RESOLVED
        alert.resolved_at = now
        alert.resolved_by = user.id
        alert.resolution_note = body.resolution_note
        session.commit()
    except Exception:
        session.rollback()
        raise
    return dashboard.get_alert(session, cooperative_id, alert_id, user)


def create_action(
    session: Session, cooperative_id: uuid.UUID, body: ActionCreate, user: User, now: datetime
) -> dict[str, Any]:
    try:
        _validate_action(session, cooperative_id, body, now)
        action = _store_action(session, cooperative_id, body, user, now)
        result = dashboard.action(repo.action_row(session, action.id))
        session.commit()
    except Exception:
        session.rollback()
        raise
    return result


def list_actions(session: Session, cooperative_id: uuid.UUID, **filters: Any) -> dict[str, Any]:
    rows, next_before = repo.action_page(session, cooperative_id, **filters)
    return {"items": [dashboard.action(r) for r in rows], "next_before": next_before}
