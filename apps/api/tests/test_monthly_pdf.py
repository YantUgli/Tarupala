"""A09: monthly report PDF, its endpoints, the day-1 schedule, the reminder and the demo reset."""

import io
import re
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader
from sqlalchemy import Engine, select
from sqlalchemy.orm import sessionmaker

from app.config import Settings, get_settings
from app.main import create_app
from app.models import MonthlyReport, Notification
from app.routers.deps import get_now
from app.services import report_pdf
from app.spec import load_templates
from app.worker import run_monthly_reports
from tests.a06_helpers import ROLES, call, set_demo_mode
from tests.alert_helpers import demo_board
from tests.conftest import COOP_ID, OTHER_COOP_ID, FakeClock, make_client, sign_in
from tests.test_monthly_report import demo_steps

WIB = ZoneInfo("Asia/Jakarta")
TEMPLATE = Path(report_pdf.TEMPLATE_DIR) / report_pdf.TEMPLATE_NAME
REMINDER = "tarupala_monthly_report"
JSON = {"Content-Type": "application/json"}
CLAIMS = re.compile(r"\b(naik|turun|menaik|menurun|meningkat|penurunan|kenaikan|hasil panen|produktivitas)\b", re.I)


def client_for(engine: Engine, clock: FakeClock, role: str, reports_dir: Path) -> TestClient:
    app = create_app()
    app.dependency_overrides[get_now] = clock
    settings = Settings(app_env="dev", reports_dir=reports_dir)
    app.dependency_overrides[get_settings] = lambda: settings
    client = make_client(engine, app)
    sign_in(client, role)
    return client


def pdf_text(content: bytes) -> str:
    text = " ".join(page.extract_text() for page in PdfReader(io.BytesIO(content)).pages)
    return re.sub(r"\s+", " ", text)


def rows(engine: Engine, model):
    with sessionmaker(bind=engine)() as session:
        return list(session.scalars(select(model)))


def reminders(engine: Engine) -> list[Notification]:
    return [n for n in rows(engine, Notification) if n.template_name == REMINDER]


def test_pdf_carries_the_numbers_of_getmonthlyreportdata(engine, tmp_path):
    board = demo_steps(engine)
    board.clock.now = datetime.fromisoformat("2026-12-16T02:25:00Z")
    client = client_for(engine, board.clock, "manager", tmp_path)
    data = call(client, "GET", "/reports/monthly/2026-12", 200)

    created = call(client, "POST", "/reports/monthly/2026-12/pdf", 201, headers=JSON)
    assert created["download_url"] == f"/api/v1/cooperatives/{COOP_ID}/reports/monthly/2026-12/pdf"
    response = client.get(created["download_url"])
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"] == 'attachment; filename="rekap-tarupala-2026-12.pdf"'
    assert response.content.startswith(b"%PDF")

    text = pdf_text(response.content)
    t = load_templates()
    summary = data["summary"]
    assert (summary["alerts_total"], summary["alerts_resolved"], summary["alerts_unresolved"]) == (4, 1, 3)
    assert data["cooperative"]["name"] in text
    assert "Desember 2026" in text
    assert "belum ditindaklanjuti" in text
    assert "simulasi" in text
    assert "Kuning" in text
    assert "Dibuat 16 Des 2026 pukul 09.25 WIB" in text  # WIB, not UTC
    assert re.search(rf"Total tangkapan kumbang \(ekor\) {summary['catch_total']}\b", text)
    assert f"Total curah hujan {t.fmt_dec(summary['rain_total_mm'], 2)} mm" in text
    for average in data["catch_weekly"]["average"]:
        assert t.fmt_dec(average) in text
    for alert in data["alerts"]:
        assert alert["title"].split(";")[0] in text
    levels = {a["level"] for a in data["alerts"]}
    assert ("Merah" in text) == ("red" in levels)
    # One file at REPORTS_DIR/<cooperative>/<period>.pdf, no temporary leftovers.
    assert sorted(p.name for p in (tmp_path / COOP_ID).iterdir()) == ["2026-12.pdf"]


def test_template_makes_no_outcome_claims():
    source = TEMPLATE.read_text(encoding="utf-8")
    assert not CLAIMS.search(source)


def test_endpoints_roles_404_and_regenerate_overwrites_one_row(engine, tmp_path):
    board = demo_board(engine)
    clock = board.clock
    for role in ROLES:
        client = client_for(engine, clock, role, tmp_path)
        if role == "field_officer":
            assert call(client, "GET", "/reports/monthly", 403)["code"] == "forbidden"
            assert call(client, "GET", "/reports/monthly/2026-12/pdf", 403)["code"] == "forbidden"
            assert call(client, "POST", "/reports/monthly/2026-12/pdf", 403, headers=JSON)["code"] == "forbidden"

    admin = client_for(engine, clock, "tarupala_admin", tmp_path)
    manager = client_for(engine, clock, "manager", tmp_path)
    assert call(manager, "GET", "/reports/monthly/2026-12/pdf", 404)["code"] == "not_found"
    assert call(manager, "GET", "/reports/monthly", 200) == {"items": []}
    # Same 422 as getMonthlyReportData (the contract does not list it for the PDF operations; see the A09 report).
    bad = manager.post(f"/api/v1/cooperatives/{COOP_ID}/reports/monthly/2026-13/pdf", headers=JSON)
    assert (bad.status_code, bad.json()["code"]) == (422, "validation_error")

    first = call(manager, "POST", "/reports/monthly/2026-12/pdf", 201, headers=JSON)
    assert first["generated_by"]["name"] == "Pengurus Contoh"
    clock.advance(timedelta(hours=2))
    second = call(admin, "POST", "/reports/monthly/2026-12/pdf", 201, headers=JSON)
    assert second["id"] == first["id"]
    assert second["generated_by"]["name"] != first["generated_by"]["name"]
    assert second["generated_at"] > first["generated_at"]
    call(manager, "POST", "/reports/monthly/2026-11/pdf", 201, headers=JSON)

    items = call(manager, "GET", "/reports/monthly", 200)["items"]
    assert [i["period"] for i in items] == ["2026-12", "2026-11"]  # newest first
    assert len(rows(engine, MonthlyReport)) == 2

    other = admin.post(f"/api/v1/cooperatives/{OTHER_COOP_ID}/reports/monthly/2026-12/pdf", headers=JSON)
    assert other.status_code == 404


def monthly_rows(engine: Engine) -> list[MonthlyReport]:
    return rows(engine, MonthlyReport)


def run_at(engine: Engine, tmp_path: Path, when: str) -> list[str]:
    settings = Settings(app_env="dev", reports_dir=tmp_path)
    return run_monthly_reports(datetime.fromisoformat(when), sessionmaker(bind=engine), settings)


def test_schedule_uses_the_cooperative_zone(engine, tmp_path):
    demo_board(engine)
    assert run_at(engine, tmp_path, "2026-12-31T23:59:00+07:00") == []
    assert run_at(engine, tmp_path, "2027-01-01T06:59:00+07:00") == []
    assert run_at(engine, tmp_path, "2027-01-15T07:00:00+07:00") == []
    assert monthly_rows(engine) == [] and reminders(engine) == []

    # 00:00 UTC on 1 Jan is 07:00 WIB: due. (A UTC schedule would also fire here, so the cases above matter.)
    handled = run_at(engine, tmp_path, "2027-01-01T00:00:00+00:00")
    assert handled == [f"{COOP_ID}:2026-12"]
    [row] = monthly_rows(engine)
    assert (row.period, row.generated_by, row.file_path) == ("2026-12", None, f"{COOP_ID}/2026-12.pdf")
    assert (tmp_path / row.file_path).read_bytes().startswith(b"%PDF")
    assert row.summary["alerts_total"] == 1  # the fixture history only, at load time T
    # Next ticks of the day: nothing is made again.
    generated_at = row.generated_at
    assert run_at(engine, tmp_path, "2027-01-01T00:15:00+00:00") == [f"{COOP_ID}:2026-12"]
    assert monthly_rows(engine)[0].generated_at == generated_at


def test_reminder_once_per_recipient_and_not_from_the_button(engine, tmp_path):
    board = demo_board(engine)
    assert run_at(engine, tmp_path, "2027-01-01T07:00:00+07:00")
    sent = reminders(engine)
    assert len(sent) == 3  # manager, ICS and Dinas: active, subscribed to monthly_ipm_report, opted in
    summary = monthly_rows(engine)[0].summary
    for n in sent:
        assert n.message_type == "monthly_ipm_report"
        assert n.status.value == "queued" and n.alert_id is None
        assert n.variables == report_pdf.reminder_variables(summary, "2026-12")
        assert n.rendered_text == load_templates().render(REMINDER, n.variables)
        assert n.variables["bulan"] == "Desember 2026"
    assert len({n.recipient_id for n in sent}) == 3

    # A second pass and the "create again" button add no reminder.
    run_at(engine, tmp_path, "2027-01-01T07:15:00+07:00")
    board.clock.now = datetime.fromisoformat("2027-01-01T09:00:00+07:00")
    manager = client_for(engine, board.clock, "manager", tmp_path)
    call(manager, "POST", "/reports/monthly/2026-12/pdf", 201, headers=JSON)
    assert len(reminders(engine)) == 3
    # ...and a later tick does not overwrite the person's PDF.
    run_at(engine, tmp_path, "2027-01-01T09:15:00+07:00")
    assert monthly_rows(engine)[0].generated_by is not None
    assert len(reminders(engine)) == 3


@pytest.mark.parametrize(
    ("summary", "expected"),
    [
        (
            {"alerts_total": 4, "alerts_resolved": 1, "alerts_unresolved": 3, "actions_total": 2, "census_total": 1},
            ("4 (1 sudah ditindaklanjuti, 3 belum)", "2 kegiatan", "1 kali"),
        ),
        (
            {"alerts_total": 0, "alerts_resolved": 0, "alerts_unresolved": 0, "actions_total": 0, "census_total": 0},
            ("tidak ada", "tidak ada", "belum ada"),
        ),
    ],
)
def test_reminder_variables_follow_05(summary, expected):
    v = report_pdf.reminder_variables(summary, "2026-12")
    assert (v["peringatan"], v["tindakan"], v["sensus"]) == expected
    load_templates().render(REMINDER, v)  # passes the template's own value checks


def test_reset_demo_removes_the_pdf(engine, tmp_path):
    board = demo_board(engine)
    set_demo_mode(engine, True)
    admin = client_for(engine, board.clock, "tarupala_admin", tmp_path)
    call(admin, "POST", "/reports/monthly/2026-12/pdf", 201, headers=JSON)
    pdf = tmp_path / COOP_ID / "2026-12.pdf"
    assert pdf.is_file()
    call(admin, "POST", "/demo/reset", 200, headers=JSON)
    assert not pdf.exists()
    assert monthly_rows(engine) == []


def test_period_in_the_future_follows_get_monthly_report_data(engine, tmp_path):
    board = demo_board(engine)
    manager = client_for(engine, board.clock, "manager", tmp_path)
    assert call(manager, "GET", "/reports/monthly/2027-06", 200)["catch_weekly"]["weeks"] == []
    created = call(manager, "POST", "/reports/monthly/2027-06/pdf", 201, headers=JSON)
    assert created["period"] == "2027-06"
