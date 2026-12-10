"""SPEC_DIR gives access to fixtures and the WhatsApp renderer without copying them (K39)."""

from datetime import date
from pathlib import Path

from app.config import Settings, default_spec_dir, get_settings
from app.spec import load_demo_fixture, load_templates

# docs/05-pesan-whatsapp.md §11, step 2 and step 3 examples.
CATCH_YELLOW_05_11 = (
    "Tarupala – PERINGATAN KUNING. Rata-rata tangkapan kumbang minggu ini 10,3 ekor per perangkap (ambang 10). "
    "Tertinggi di sentinel S1 blok B3 dengan 13 ekor. Mohon cek pucuk tanaman di sekitar titik itu minggu ini "
    "dan catat hasilnya di Tarupala. Sumber data: sebagian simulasi (peragaan). Rincian di dasbor Tarupala."
)
CENSUS_RED_05_11 = (
    "Tarupala – PERINGATAN MERAH. Sensus 16 Des 2026 di blok B3 mencatat 6,0 pokok terserang per ha (ambang 5), "
    "melewati ambang pengendalian. Mohon segera lakukan pengendalian kumbang tanduk di blok tersebut dan catat "
    "tindakannya di Tarupala. Rincian di dasbor Tarupala."
)


def test_default_spec_dir_is_repo_root_outside_container():
    spec_dir = default_spec_dir()
    assert (spec_dir / "contracts/openapi.yaml").is_file()
    assert (spec_dir / "fixtures").is_dir()
    assert (spec_dir / "whatsapp").is_dir()
    assert get_settings().spec_dir == spec_dir


def test_spec_dir_from_environment(monkeypatch):
    root = default_spec_dir()
    monkeypatch.setenv("SPEC_DIR", str(root))
    assert Settings().spec_dir == Path(root)


def test_reads_demo_fixture():
    data = load_demo_fixture()
    assert data["cooperative"]["id"] == "c0000000-0000-4000-8000-000000000001"
    assert data["cooperative"]["name"] == "KUD Percontohan Tarupala"


def test_renders_catch_yellow_message_like_05_section_11():
    wa = load_templates()
    text = wa.render(
        "tarupala_alert_catch",
        {
            "rata_rata": wa.fmt_dec(10.25),
            "ambang": wa.fmt_num(10),
            "titik": "sentinel S1 blok B3",
            "jumlah": wa.fmt_num(13),
            "sumber": wa.fmt_source(["S2", "S3", "S4"], ["S1", "S2", "S3", "S4"]),
        },
    )
    assert text == CATCH_YELLOW_05_11


def test_renders_census_red_message_like_05_section_11():
    wa = load_templates()
    text = wa.render(
        "tarupala_alert_census",
        {
            "tanggal": wa.fmt_date(date(2026, 12, 16)),
            "blok": "B3",
            "temuan": f"{wa.fmt_dec(6.0)} pokok terserang per ha (ambang {wa.fmt_num(5)})",
        },
    )
    assert text == CENSUS_RED_05_11
