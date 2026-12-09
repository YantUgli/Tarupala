"""Periksa semua template terhadap aturan Meta, lalu tulis berkas JSON pengajuan ke templates/."""
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import templates as T  # noqa: E402

out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "templates"
out_dir.mkdir(parents=True, exist_ok=True)
fails = 0

# 1. format nilai
cases = [
    (T.fmt_dec(10.25), "10,3"), (T.fmt_dec(7.0), "7,0"), (T.fmt_dec(12.5), "12,5"), (T.fmt_dec(5.55), "5,6"),
    (T.fmt_num(37.0), "37"), (T.fmt_num(37.5), "37,5"), (T.fmt_date(date(2026, 12, 16)), "16 Des 2026"),
    (T.fmt_range(date(2026, 12, 14), date(2026, 12, 20)), "14–20 Des 2026"),
    (T.fmt_range(date(2026, 11, 30), date(2026, 12, 6)), "30 Nov–6 Des 2026"),
    (T.fmt_range(date(2026, 12, 28), date(2027, 1, 3)), "28 Des 2026–3 Jan 2027"),
    (T.fmt_blocks(["B3"]), "blok B3"), (T.fmt_blocks(["B3", "B4", "B5"]), "blok B3, B4 dan B5"),
    (T.fmt_blocks([], all_blocks=True), "semua blok"),
    (T.fmt_source([], ["S1", "S2"]), "sensor lapangan"),
    (T.fmt_source(["S2"], ["S1", "S2"]), "sebagian simulasi (peragaan)"),
    (T.fmt_source(["S1", "S2"], ["S1", "S2"]), "simulasi (peragaan)"),
]
for got, exp in cases:
    if got != exp:
        fails += 1
        print(f"GAGAL format: {got!r} != {exp!r}")

# 2. aturan Meta + berkas pengajuan
for name in T.TEMPLATES:
    errs, rendered = T.check_template(name)
    if errs:
        fails += 1
        print(f"GAGAL {name}: {errs}")
    (out_dir / f"{name}.json").write_text(json.dumps(T.submission_json(name), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"OK  {name:30} {len(T.PARAM_RE.findall(T.TEMPLATES[name]['text']))} variabel, {len(rendered)} karakter")

# 3. penolakan nilai yang tidak sah
for bad in ({"tanggal": "16 Des\n2026", "blok": "B3", "temuan": "x"}, {"tanggal": "", "blok": "B3", "temuan": "x"},
            {"tanggal": "16 Des 2026", "blok": "B3"}):
    try:
        T.render("tarupala_alert_census", bad)
        fails += 1
        print("GAGAL: nilai tidak sah lolos", bad)
    except ValueError:
        pass

print("\nSemua pemeriksaan lolos." if not fails else f"\n{fails} masalah")
sys.exit(1 if fails else 0)
