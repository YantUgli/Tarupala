"""A10: acknowledge and resolve alerts, record PHT actions, list them, and see all of it in the report and PDF."""

import uuid
from datetime import timedelta

from sqlalchemy import Engine, func, select
from sqlalchemy.orm import sessionmaker

from app.models import Action, Alert, Notification
from app.models.enums import AlertLevel, AlertStatus, AlertType
from app.spec import load_templates
from tests.a06_helpers import call, client_as
from tests.alert_helpers import B3, alerts, demo_board
from tests.conftest import COOP_ID, T
from tests.test_monthly_pdf import JSON, client_for, pdf_text

NOTE = "Tanaman di sekitar S1 dicek, larva dikumpulkan."


def yellow(engine: Engine):
    """Yellow catch alert of this week: baseline 57, then 13 objects in S1 (docs/07 §3 step 5)."""
    board = demo_board(engine)
    board.baseline()
    board.drop(13)
    [alert] = alerts(engine, AlertType.CATCH_YELLOW)
    return board, alert


def info_alert_id(engine: Engine) -> uuid.UUID:
    with sessionmaker(bind=engine)() as session:
        stmt = select(Alert.id).where(Alert.level == AlertLevel.INFO, Alert.status != AlertStatus.RESOLVED)
        return session.scalars(stmt).first()


def count(engine: Engine, model) -> int:
    with sessionmaker(bind=engine)() as session:
        return session.scalar(select(func.count()).select_from(model))


def action_body(**over):
    return {
        "action_type": "inspection",
        "performed_at": "2026-12-16T01:30:00Z",
        "description": "Cek pucuk tanaman di sekitar S1.",
        **over,
    }


def test_transitions_and_conflicts(engine):
    board, alert = yellow(engine)
    manager = client_as(engine, board.clock, "manager")
    ics = client_as(engine, board.clock, "ics_officer")
    path = f"/alerts/{alert.id}"

    first = call(manager, "POST", f"{path}/acknowledge", 200, headers=JSON)
    assert (first["status"], first["acknowledged_by"]["name"]) == ("acknowledged", "Pengurus Contoh")
    board.clock.advance(timedelta(minutes=5))
    again = call(ics, "POST", f"{path}/acknowledge", 200, headers=JSON)
    assert again["acknowledged_at"] == first["acknowledged_at"]
    assert again["acknowledged_by"] == first["acknowledged_by"]

    done = call(ics, "POST", f"{path}/resolve", 200, json={"resolution_note": f"  {NOTE}  "})
    assert (done["status"], done["resolution_note"], done["resolved_by"]["name"]) == (
        "resolved",
        NOTE,
        "Petugas ICS Contoh",
    )
    for method in ("acknowledge", "resolve"):
        body = {"json": {"resolution_note": "lagi"}} if method == "resolve" else {"headers": JSON}
        assert call(manager, "POST", f"{path}/{method}", 409, **body)["code"] == "alert_already_resolved"
    assert call(manager, "GET", path, 200)["resolution_note"] == NOTE  # never overwritten


def test_resolve_straight_from_open_and_unknown_alert(engine):
    board, alert = yellow(engine)
    manager = client_as(engine, board.clock, "manager")
    done = call(manager, "POST", f"/alerts/{alert.id}/resolve", 200, json={"resolution_note": NOTE})
    assert done["acknowledged_at"] is None and done["status"] == "resolved"
    call(manager, "POST", f"/alerts/{uuid.uuid4()}/resolve", 404, json={"resolution_note": NOTE})
    call(manager, "POST", "/alerts/bukan-uuid/acknowledge", 404, headers=JSON)


def test_roles(engine):
    board, alert = yellow(engine)
    officer = client_as(engine, board.clock, "field_officer")
    path = f"/alerts/{alert.id}"
    assert call(officer, "POST", f"{path}/acknowledge", 403, headers=JSON)["code"] == "forbidden"
    assert call(officer, "POST", f"{path}/resolve", 403, json={"resolution_note": NOTE})["code"] == "forbidden"

    info = info_alert_id(engine)
    for role in ("manager", "ics_officer"):
        client = client_as(engine, board.clock, role)
        body = call(client, "POST", f"/alerts/{info}/resolve", 403, json={"resolution_note": NOTE})
        assert body["code"] == "auto_resolve_only"
    admin = client_as(engine, board.clock, "tarupala_admin")
    assert call(admin, "POST", f"/alerts/{info}/resolve", 200, json={"resolution_note": NOTE})["status"] == "resolved"
    call(client_as(engine, board.clock, "ics_officer"), "POST", f"{path}/resolve", 200, json={"resolution_note": NOTE})


def test_note_is_required_and_trimmed(engine):
    board, alert = yellow(engine)
    manager = client_as(engine, board.clock, "manager")
    for note in ("", "   ", "x" * 2001):
        call(manager, "POST", f"/alerts/{alert.id}/resolve", 422, json={"resolution_note": note})
    call(manager, "POST", f"/alerts/{alert.id}/resolve", 422, json={})
    assert alerts(engine)[0].status != AlertStatus.RESOLVED


def test_resolve_with_action_is_one_transaction(engine):
    board, alert = yellow(engine)
    ics = client_as(engine, board.clock, "ics_officer")
    fixture_actions = count(engine, Action)
    bad = action_body(block_id=str(uuid.uuid4()))
    body = call(ics, "POST", f"/alerts/{alert.id}/resolve", 422, json={"resolution_note": NOTE, "action": bad})
    assert body["errors"][0]["field"] == "action.block_id"
    future = action_body(performed_at=(board.clock.now + timedelta(hours=1)).isoformat())
    call(ics, "POST", f"/alerts/{alert.id}/resolve", 422, json={"resolution_note": NOTE, "action": future})
    assert alerts(engine)[0].status == AlertStatus.OPEN and alerts(engine)[0].resolved_at is None
    start = count(engine, Action)
    assert start == fixture_actions  # nothing stored by the refused requests

    done = call(
        ics, "POST", f"/alerts/{alert.id}/resolve", 200, json={"resolution_note": NOTE, "action": action_body()}
    )
    [created] = done["actions"]
    assert created["alert_id"] == str(alert.id)
    assert created["block_id"] == (str(alert.block_id) if alert.block_id else None)
    assert created["performed_by"]["name"] == "Petugas ICS Contoh"
    assert count(engine, Action) == start + 1


def test_closing_sends_no_message_and_no_second_yellow_this_week(engine):
    board, alert = yellow(engine)
    before = count(engine, Notification)
    assert before > 0  # the yellow alert did queue its messages
    call(
        client_as(engine, board.clock, "manager"),
        "POST",
        f"/alerts/{alert.id}/resolve",
        200,
        json={"resolution_note": NOTE},
    )
    assert count(engine, Notification) == before
    board.drop(3)  # more catches, same ISO week
    assert len(alerts(engine, AlertType.CATCH_YELLOW)) == 1
    assert count(engine, Notification) == before


def test_create_action(engine):
    board, alert = yellow(engine)
    manager = client_as(engine, board.clock, "manager")
    officer = client_as(engine, board.clock, "field_officer")
    call(manager, "POST", f"/alerts/{alert.id}/resolve", 200, json={"resolution_note": NOTE})

    made = call(
        officer,
        "POST",
        "/actions",
        201,
        json=action_body(
            action_type="larvae_collection", alert_id=str(alert.id), block_id=str(B3), quantity=37, unit="larva"
        ),
    )
    assert (made["alert_id"], made["block_code"], made["performed_by"]["name"]) == (
        str(alert.id),
        "B3",
        "Petugas Lapangan Contoh",
    )
    assert alerts(engine)[0].status == AlertStatus.RESOLVED  # recording never opens or closes

    # Cooperative-wide pheromone replacement: no block (04 §4.8 reads it later).
    wide = call(officer, "POST", "/actions", 201, json=action_body(action_type="pheromone_replaced", block_id=None))
    assert wide["block_id"] is None and wide["block_code"] is None

    for over, field in (
        ({"block_id": str(uuid.uuid4())}, "block_id"),
        ({"monitoring_point_id": str(uuid.uuid4())}, "monitoring_point_id"),
        ({"alert_id": str(uuid.uuid4())}, "alert_id"),
        ({"performed_at": (board.clock.now + timedelta(minutes=6)).isoformat()}, "performed_at"),
    ):
        body = call(officer, "POST", "/actions", 422, json=action_body(**over))
        assert body["errors"][0]["field"] == field
    call(officer, "POST", "/actions", 422, json=action_body(quantity=-1))
    call(officer, "POST", "/actions", 422, json=action_body(description="  "))
    call(officer, "POST", "/actions", 422, json=action_body(action_type="menanam"))
    # Five minutes ahead is still accepted (clock skew of a phone).
    call(
        officer,
        "POST",
        "/actions",
        201,
        json=action_body(performed_at=(board.clock.now + timedelta(minutes=4)).isoformat()),
    )


def test_list_actions(engine):
    board = demo_board(engine)
    officer = client_as(engine, board.clock, "field_officer")
    fixture_actions = count(engine, Action)
    for i in range(5):
        call(
            officer,
            "POST",
            "/actions",
            201,
            json=action_body(
                action_type="inspection" if i % 2 else "trap_maintenance",
                performed_at=(T - timedelta(hours=i + 1)).isoformat(),
                block_id=str(B3) if i < 3 else None,
            ),
        )
    full = call(officer, "GET", "/actions?limit=100", 200)["items"]
    times = [(a["performed_at"], a["id"]) for a in full]
    assert [t for t, _ in times] == sorted((t for t, _ in times), reverse=True)  # newest first
    assert len(full) == fixture_actions + 5

    only_b3 = call(officer, "GET", f"/actions?block_id={B3}&limit=100", 200)["items"]
    assert {a["block_code"] for a in only_b3} == {"B3"}
    kind = call(officer, "GET", "/actions?action_type=trap_maintenance&limit=100", 200)["items"]
    assert kind and {a["action_type"] for a in kind} == {"trap_maintenance"}

    seen, before = [], None
    while True:
        url = "/actions?limit=2" + (f"&before={before}" if before else "")
        page = call(officer, "GET", url, 200)
        seen += [a["id"] for a in page["items"]]
        before = page["next_before"]
        if before is None:
            break
    assert seen == [a["id"] for a in full]  # no row lost or repeated across pages

    for query in ("limit=0", "limit=101", "action_type=menanam", "block_id=bukan-uuid", "before=kemarin"):
        # The contract lists no 422 for listActions (see the A10 report), so the raw response is checked.
        response = officer.get(f"/api/v1/cooperatives/{COOP_ID}/actions?{query}")
        assert (response.status_code, response.json()["code"]) == (422, "validation_error")


def test_report_and_pdf_show_the_follow_up(engine, tmp_path):
    board, alert = yellow(engine)
    manager = client_for(engine, board.clock, "manager", tmp_path)
    before = call(manager, "GET", "/reports/monthly/2026-12", 200)["summary"]
    ics = client_as(engine, board.clock, "ics_officer")
    call(ics, "POST", f"/alerts/{alert.id}/acknowledge", 200, headers=JSON)
    call(ics, "POST", f"/alerts/{alert.id}/resolve", 200, json={"resolution_note": NOTE, "action": action_body()})
    officer = client_as(engine, board.clock, "field_officer")
    call(officer, "POST", "/actions", 201, json=action_body(action_type="larvae_collection", alert_id=str(alert.id)))

    data = call(manager, "GET", "/reports/monthly/2026-12", 200)
    after = data["summary"]
    assert after["alerts_resolved"] == before["alerts_resolved"] + 1
    assert after["alerts_unresolved"] == before["alerts_unresolved"] - 1
    assert after["actions_total"] == before["actions_total"] + 2
    row = next(a for a in data["alerts"] if a["id"] == str(alert.id))
    assert (row["follow_up"], row["resolution_note"]) == ("resolved", NOTE)
    assert sum(1 for a in data["actions"] if a["alert_id"] == str(alert.id)) == 2

    call(manager, "POST", "/reports/monthly/2026-12/pdf", 201, headers=JSON)
    pdf = (tmp_path / "c0000000-0000-4000-8000-000000000001" / "2026-12.pdf").read_bytes()
    text = pdf_text(pdf)
    assert NOTE.split(",")[0] in text
    assert "Sudah ditindaklanjuti" in text
    assert f"{load_templates().fmt_dec(after['rain_total_mm'])} mm" in text
