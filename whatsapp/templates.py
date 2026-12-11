"""Sumber tunggal template WhatsApp Tarupala (05-pesan-whatsapp.md).

Dipakai untuk: (1) membuat berkas JSON pengajuan ke Meta, (2) renderer rujukan bagi backend
(rendered_text = teks yang sama dengan yang diterima HP), (3) pemeriksaan aturan Meta.
"""
import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

LANGUAGE = "id"          # Indonesian, daftar bahasa Meta
CATEGORY = "utility"
FOOTER = "Rincian di dasbor Tarupala."

TEMPLATES = {
    "tarupala_alert_catch": {
        "message_type": "alert_yellow_red", "trigger": "catch_yellow (ambang, 04 §4.1)", "priority": "P0",
        "text": "Tarupala – PERINGATAN KUNING. Rata-rata tangkapan kumbang minggu ini {{rata_rata}} ekor per perangkap "
                "(ambang {{ambang}}). Tertinggi di {{titik}} dengan {{jumlah}} ekor. Mohon cek pucuk tanaman di sekitar "
                "titik itu minggu ini dan catat hasilnya di Tarupala. Sumber data: {{sumber}}. " + FOOTER,
        "examples": {"rata_rata": "10,3", "ambang": "10", "titik": "sentinel S1 blok B3", "jumlah": "13", "sumber": "sensor lapangan"},
    },
    "tarupala_alert_catch_trend": {
        "message_type": "alert_yellow_red", "trigger": "catch_yellow (tren, 04 §4.2)", "priority": "P1",
        "text": "Tarupala – PERINGATAN KUNING. Rata-rata tangkapan kumbang terus naik, dari {{awal}} menjadi {{akhir}} "
                "ekor per perangkap pada minggu {{minggu}}. Tertinggi di {{titik}}. Mohon cek pucuk tanaman di sekitar "
                "titik itu minggu ini dan catat hasilnya di Tarupala. Sumber data: {{sumber}}. " + FOOTER,
        "examples": {"awal": "3,0", "akhir": "5,0", "minggu": "14–20 Des 2026", "titik": "sentinel S1 blok B3", "sumber": "sensor lapangan"},
    },
    "tarupala_alert_census": {
        "message_type": "alert_yellow_red", "trigger": "census_red (04 §4.3)", "priority": "P0",
        "text": "Tarupala – PERINGATAN MERAH. Sensus {{tanggal}} di blok {{blok}} mencatat {{temuan}}, melewati ambang "
                "pengendalian. Mohon segera lakukan pengendalian kumbang tanduk di blok tersebut dan catat tindakannya "
                "di Tarupala. " + FOOTER,
        "examples": {"tanggal": "16 Des 2026", "blok": "B3", "temuan": "6,0 pokok terserang per ha (ambang 5)"},
    },
    "tarupala_alert_peat": {
        "message_type": "alert_yellow_red", "trigger": "peat_water_low (04 §4.4), juga saat naik tingkat", "priority": "P0",
        "text": "Tarupala – PERINGATAN {{level}}. Muka air gambut di sumur pantau {{titik}} berada {{kedalaman}} cm di "
                "bawah permukaan, {{keterangan}} 40 cm (PP 57/2016). Mohon periksa sekat kanal dan pintu air di "
                "sekitarnya. Sumber data: {{sumber}}. " + FOOTER,
        "examples": {"level": "KUNING", "titik": "G1 blok B3", "kedalaman": "37", "keterangan": "mendekati batas",
                     "sumber": "sensor lapangan"},
    },
    "tarupala_risk_period": {
        "message_type": "risk_period_notice", "trigger": "high_risk_period (04 §4.5)", "priority": "P1",
        "text": "Tarupala – MASA RAWAN. Blok {{blok}} memasuki bulan ke-{{bulan}} setelah tumbang. Serangan kumbang "
                "tanduk biasanya memuncak sampai {{sampai}}. Mohon pastikan ferotrap dicek setiap minggu dan sensus "
                "bulan ini tidak terlewat. " + FOOTER,
        "examples": {"blok": "B3", "bulan": "14", "sampai": "14 Apr 2027"},
    },
    "tarupala_census_reminder": {
        "message_type": "census_reminder", "trigger": "census_due (04 §4.7), digabung per penerima per hari", "priority": "P1",
        "text": "Tarupala – PENGINGAT SENSUS. Sensus kerusakan bulanan untuk {{daftar_blok}} sudah jatuh tempo (sensus "
                "terakhir {{terakhir}}). Mohon lakukan sensus dan isi formulirnya di aplikasi Tarupala. " + FOOTER,
        "examples": {"daftar_blok": "blok B3, B4 dan B5", "terakhir": "20 Nov 2026"},
    },
    "tarupala_pheromone_reminder": {
        "message_type": "pheromone_reminder", "trigger": "pheromone_due (04 §4.8), digabung per penerima per hari", "priority": "P1",
        "text": "Tarupala – PENGINGAT FEROMON. Feromon di ferotrap {{daftar_blok}} perlu diganti paling lambat "
                "{{tanggal}}, 8 minggu sejak penggantian terakhir. Mohon siapkan feromon pengganti dan catat "
                "penggantiannya di Tarupala. " + FOOTER,
        "examples": {"daftar_blok": "semua blok", "tanggal": "15 Des 2026"},
    },
    "tarupala_weekly_summary": {
        "message_type": "weekly_catch_summary", "trigger": "jadwal Senin 07.00", "priority": "P1",
        "text": "Tarupala – REKAP MINGGUAN {{minggu}}. Rata-rata tangkapan {{rata_rata}} ekor per perangkap (minggu "
                "sebelumnya {{sebelumnya}}, ambang {{ambang}}). Tertinggi: {{tertinggi}}. Peringatan yang belum "
                "ditindaklanjuti: {{terbuka}}. " + FOOTER,
        "examples": {"minggu": "14–20 Des 2026", "rata_rata": "10,3", "sebelumnya": "12,5", "ambang": "10",
                     "tertinggi": "S1 blok B3 (13 ekor)", "terbuka": "3 (1 merah, 2 kuning)"},
    },
    "tarupala_monthly_report": {
        "message_type": "monthly_ipm_report", "trigger": "jadwal tanggal 1, 07.30", "priority": "P1",
        "text": "Tarupala – REKAP BULANAN PHT {{bulan}}. Peringatan: {{peringatan}}. Tindakan tercatat: {{tindakan}}. "
                "Sensus: {{sensus}}. Dokumen rekap untuk ICS ISPO dapat diunduh sebagai PDF dari dasbor Tarupala.",
        "examples": {"bulan": "Desember 2026", "peringatan": "4 (1 sudah ditindaklanjuti, 3 belum)",
                     "tindakan": "2 kegiatan", "sensus": "1 kali"},
    },
}

PARAM_RE = re.compile(r"\{\{([^}]*)\}\}")
MONTHS = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
MONTHS_LONG = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September",
               "Oktober", "November", "Desember"]


# ---------- format nilai (bahasa Indonesia) ----------
def fmt_dec(x, places=1):
    """10.25 -> '10,3' (pembulatan setengah ke atas, koma desimal)."""
    q = Decimal(str(x)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    return str(q).replace(".", ",")


def fmt_num(x):
    """Bilangan bulat tanpa desimal, selain itu satu desimal: 37.0 -> '37', 37.5 -> '37,5'."""
    return str(int(x)) if float(x) == int(x) else fmt_dec(x, 1)


def fmt_date(d: date):
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def fmt_month(year, month):
    return f"{MONTHS_LONG[month - 1]} {year}"


def fmt_range(a: date, b: date):
    if a.year == b.year and a.month == b.month:
        return f"{a.day}–{b.day} {MONTHS[b.month - 1]} {b.year}"
    if a.year == b.year:
        return f"{a.day} {MONTHS[a.month - 1]}–{b.day} {MONTHS[b.month - 1]} {b.year}"
    return f"{fmt_date(a)}–{fmt_date(b)}"


def fmt_list(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " dan " + items[-1]


def fmt_blocks(codes, all_blocks=False):
    return "semua blok" if all_blocks else "blok " + fmt_list(codes)


def fmt_source(simulated_points, all_points):
    if not simulated_points:
        return "sensor lapangan"
    return "simulasi (peragaan)" if set(simulated_points) >= set(all_points) else "sebagian simulasi (peragaan)"


# ---------- render dan pemeriksaan ----------
def check_value(name, value):
    errs = []
    if not isinstance(value, str) or not value.strip():
        errs.append(f"{name}: kosong")
    elif re.search(r"[\n\t]", value) or "     " in value:
        errs.append(f"{name}: berisi baris baru, tab, atau >4 spasi berurutan")
    elif value != value.strip():
        errs.append(f"{name}: ada spasi di awal/akhir")
    return errs


def render(name, variables):
    t = TEMPLATES[name]
    params = PARAM_RE.findall(t["text"])
    missing = set(params) - set(variables)
    extra = set(variables) - set(params)
    if missing or extra:
        raise ValueError(f"{name}: variabel kurang {missing} / lebih {extra}")
    errs = [e for p in params for e in check_value(p, variables[p])]
    if errs:
        raise ValueError(f"{name}: " + "; ".join(errs))
    return PARAM_RE.sub(lambda m: variables[m.group(1)], t["text"])


def check_template(name):
    t = TEMPLATES[name]
    text = t["text"]
    errs = []
    if not re.fullmatch(r"[a-z0-9_]{1,512}", name):
        errs.append("nama template harus huruf kecil, angka, garis bawah")
    params = PARAM_RE.findall(text)
    if len(params) != len(set(params)):
        errs.append("nama variabel harus unik")
    for p in params:
        if not re.fullmatch(r"[a-z_]+", p):
            errs.append(f"nama variabel '{p}' harus huruf kecil dan garis bawah")
    if text.lstrip().startswith("{{") or text.rstrip().endswith("}}"):
        errs.append("teks diawali atau diakhiri variabel")
    if re.search(r"\}\}\s*\{\{", text):
        errs.append("dua variabel berdampingan")
    if re.search(r"[\n\t]", text) or "     " in text:
        errs.append("teks berisi baris baru, tab, atau >4 spasi")
    if set(params) != set(t["examples"]):
        errs.append("contoh nilai tidak lengkap/berlebih")
    rendered = render(name, t["examples"])
    if len(rendered) > 1024:
        errs.append(f"panjang {len(rendered)} > 1024")
    if t["text"] != text.strip():
        errs.append("spasi di awal/akhir teks")
    return errs, rendered


def submission_json(name):
    t = TEMPLATES[name]
    params = PARAM_RE.findall(t["text"])
    return {
        "name": name,
        "language": LANGUAGE,
        "category": CATEGORY,
        "parameter_format": "named",
        "components": [{
            "type": "body",
            "text": t["text"],
            "example": {"body_text_named_params": [{"param_name": p, "example": t["examples"][p]} for p in params]},
        }],
    }
