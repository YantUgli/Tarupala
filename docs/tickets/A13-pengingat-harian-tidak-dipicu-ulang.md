# A13 — Pengingat harian tidak dipicu ulang (K57)

**Jalur:** api · **Menulis di:** `apps/api/` · **Prioritas:** P1 (perbaikan kecil hasil kurasi A12).
**Mulai setelah:** A12 di `main` (sudah).
**Baca dulu:** `docs/00` K51 dan K57; `docs/04` §5b (butir "tidak berubah"), §4.5, §4.7, §4.8, kasus MR-03. Kode: `app/services/alert_applier.py` (`NOT_RETRIGGERED`), `tests/test_alert_applier.py`, `tests/test_a12_rules.py`. Tidak perlu membaca `apps/web`, `design/`, `firmware/`.

## Tujuan

Pemberitahuan masa rawan yang terbuka tidak berubah setiap hari, termasuk saat tombol "Jalankan evaluasi sekarang" ditekan berulang kali saat peragaan. Saat kurasi A12, tiga kali evaluasi membuat `trigger_count` pemberitahuan B3 dari data contoh menjadi 3, dan `evaluateNow` melaporkan `alerts_updated = 1` walau tidak ada yang berubah.

## Langkah

1. Tambahkan `high_risk_period`, `census_due`, dan `pheromone_due` ke `NOT_RETRIGGERED` di lapisan penerap. Perbarui komentar dan docstring agar menyebut K51 dan K57. Aturan 4.7 dan 4.8 belum ada; cukup didaftarkan supaya tiket berikutnya langsung benar.
2. Pastikan hitungan `alerts_updated` pada `evaluateNow` tidak menghitung niat yang diabaikan karena aturan ini.
3. Penutupan otomatis tidak berubah. Pemberitahuan `high_risk_period` yang sudah ditutup lalu masuk jendela berikutnya (`period_key` lain) tetap membuka pemberitahuan baru.

## Tes

- MR-03: pemberitahuan 14-18 terbuka, evaluasi harian keesokan harinya → `trigger_count` 1, `last_triggered_at` dan `latest_evidence` sama seperti saat dibuat, tanpa pesan.
- Data contoh setelah reset: `evaluateNow` `scope=all` dua kali → kedua kali `alerts_created = 0` dan `alerts_updated = 0`. Pemberitahuan B3 (`a0000000-…-0000000000f2`) tetap `trigger_count` sesuai fixture.
- Jendela 14-18 ditutup (MR-05), lalu MR-06 (15 Sep 2027) → pemberitahuan 24-28 baru dengan `trigger_count` 1.
- Tes K51 `device_offline` yang sudah ada tetap lolos. Kuning/Merah (4.1–4.4) tetap menaikkan `trigger_count` sesuai 5b.

## Definition of done

- [ ] `cd apps/api && uv run pytest -q && uv run ruff check . && uv run ruff format --check .` lolos. Tempel keluarannya. Bila tes kinerja A11 (`test_peat_720_hours…`) gagal hanya saat seluruh suite berjalan, jalankan ulang sendirian dan tempel kedua hasilnya.
- [ ] `just check-spec` lolos.
- [ ] Uji stack singkat (`just demo`, `just reset-demo`): `POST …/demo/evaluate` `{"scope":"all"}` dua kali → tempel kedua respons (`alerts_updated` 0).
- [ ] `git status --short` hanya `apps/api/`.

## Bukan bagian tiket ini

Aturan 4.7 `census_due` dan 4.8 `pheromone_due` itu sendiri; perubahan tampilan web; perubahan kontrak.
