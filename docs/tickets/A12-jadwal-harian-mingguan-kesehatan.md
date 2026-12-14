# A12 — Jadwal harian/mingguan, "Jalankan evaluasi sekarang", dan Kesehatan sistem

**Jalur:** api · **Menulis di:** `apps/api/` (+ migrasi Alembic) · **Prioritas:** P1 (04 §6, 04 §4.2 dan §4.5, 01 §8, L-D4).
**Mulai setelah:** A11 di `main` (sudah). Boleh berjalan bersamaan dengan W11 dan gladi teknis 1; P1 baru dianggap selesai setelah gladi P0 lulus (docs/00 §2a).
**Baca dulu:** `apps/api/CLAUDE.md`; `docs/04` §6 (jadwal evaluasi), §4.2, §4.5, §5b (lapisan penerap, `dedupe_key`/`period_key`), §5c; `docs/05` §3 (`tarupala_alert_catch_trend`, `tarupala_risk_period`), §5 (jam tenang), §6 (penggabungan masa rawan); `docs/01` §3d (worker) dan §8 (kesehatan); `docs/00` K17, K23, K26, K34, K56; kontrak `evaluateNow` (`DemoEvaluateRequest`, `DemoEvaluateResult`, `DemoForbidden`), `getSystemHealth` (`SystemHealth`). Kode: `app/worker.py`, `app/services/evaluation.py`, `app/services/alert_applier.py`, `app/services/messages.py`, `app/rules/high_risk.py` (fungsi murni sudah ada), `app/rules/catch.py`, `app/services/demo.py` (cek `demo_mode`), `app/services/report_pdf.py` (`run_monthly`, pola satu koperasi gagal tidak menghentikan yang lain). Tidak perlu membaca `apps/web`, `design/`, `firmware/`.

## Tujuan

Aturan yang dijadwalkan (harian 06.00, mingguan Senin 00.05 waktu koperasi) benar-benar berjalan. Admin bisa menjalankannya seketika saat peragaan, dan bisa melihat dari HP apakah perangkat, antrean pesan, dan jadwal worker sehat, tanpa membuka terminal.

## Langkah

1. **Catatan jalannya jadwal.** Tabel baru (mis. `job_runs`: `name`, `cooperative_id` boleh null untuk tugas lintas koperasi, `last_run_at`, `last_status` `ok`/`error`, `last_error` teks pendek, `last_period` untuk harian/mingguan). Migrasi Alembic. Semua tugas worker mencatat hasilnya: `message_queue`, `device_offline`, `monthly_report`, `daily_evaluation`, `weekly_evaluation`. Tugas yang berjalan tiap 2–10 detik cukup memperbarui satu baris (UPDATE, bukan INSERT per jalan). Kegagalan mencatat tidak boleh menghentikan tugas itu sendiri. `docs/03` belum memuat tabel ini: tulis usulan di `docs/proposals/` (kolom dan alasannya).
2. **Jadwal harian dan mingguan per koperasi** (04 §6):
   - Harian 06.00 dan mingguan Senin 00.05 **menurut zona koperasi** (bukan zona kontainer). Satu koperasi gagal tidak menghentikan koperasi lain (pola `run_monthly_reports`).
   - **Susulan:** bila worker mati saat jadwal lewat, jalankan sekali begitu menyala (04 §6). Pakai `last_period` di `job_runs` (tanggal untuk harian, minggu ISO untuk mingguan) supaya tidak berjalan dua kali untuk periode yang sama; aman karena `period_key` mencegah peringatan ganda.
   - `now` diterima dari luar (aturan tetap no. 5).
3. **Isi evaluasi harian: aturan 4.5 `high_risk_period`.**
   - Pakai `app/rules/high_risk.py` (`current_window`) untuk semua blok aktif; buka pemberitahuan `info` dengan `dedupe_key = high_risk_period:<block_id>`, `period_key = 14-18`/`24-28`, evidence 04 §4.5.
   - **Tutup otomatis** pada evaluasi harian pertama setelah jendela berakhir, tanpa pesan.
   - Pesan `tarupala_risk_period` (teks hanya dari `whatsapp/templates.py`), **digabung** per penerima bila `bulan` dan `sampai` sama (05 §6).
   - Data contoh sudah memuat pemberitahuan masa rawan B3 dari riwayat fixture: evaluasi harian **tidak** boleh membuat yang kedua (uji eksplisit).
   - Aturan 4.7 dan 4.8 **bukan** bagian tiket ini; siapkan saja tempatnya di evaluasi harian.
4. **Isi evaluasi mingguan: aturan 4.2 `catch_yellow` dari tren.**
   - Persis 04 §4.2: minggu selesai W−n..W, tiga syarat, minggu tanpa data sentinel → tidak dijalankan, `growth_pct` `null` bila a(W−n) = 0.
   - Kunci sama dengan 4.1 (`period_key` = W). Bila Kuning ambang untuk W masih terbuka, hanya tambahkan `"rising"` ke `trigger` di `latest_evidence` (tanpa pesan baru).
   - Pesan `tarupala_alert_catch_trend`. Dibuat 00.05 → jam tenang membuatnya terkirim 06.00 (05 §5); saat `demo_mode` jam tenang mati.
   - Ringkasan mingguan `tarupala_weekly_summary` **bukan** bagian tiket ini.
5. **`evaluateNow`** (`POST …/demo/evaluate`, admin):
   - Hanya saat `demo_mode` menyala; selain itu 403 `demo_mode_off` (sama dengan `resetDemo`).
   - `scope` `daily`/`weekly`/`all` menjalankan **service yang sama** dengan worker, dengan `now` saat itu, **tanpa** memeriksa `last_period` (tombol peragaan boleh diulang; `period_key` tetap mencegah peringatan ganda). Tidak mengubah `last_period` jadwal worker.
   - Balas `alerts_created`, `alerts_updated`, `alerts_resolved` dari hasil penerap.
6. **`getSystemHealth`** (admin):
   - `server_time` = `now`.
   - `devices[]` semua perangkat koperasi termasuk simulasi, urut `device_uid`; `is_offline` dan `last_seen_at` dari **fungsi yang sama** dengan `overview`/`listDevices` (jangan menghitung ulang batas offline).
   - `notifications.queued` = pesan berstatus `queued` sekarang; `notifications.failed` = semua pesan `failed` koperasi itu (reset peragaan sudah membersihkannya). Tulis pilihan ini di laporan.
   - `jobs[]` dari `job_runs`: tugas lintas koperasi + tugas koperasi itu, urut `name`. Tugas yang belum pernah berjalan tetap tampil dengan `last_run_at`/`last_status` `null`.
7. **Tes** (pytest, respons divalidasi terhadap kontrak):
   - 4.5: tumbang 15 Okt 2025 → buka 15 Nov 2026, tutup setelah 14 Apr 2027 tanpa pesan; 31 Jan + 13 bulan = 28 Feb; blok di tengah jendela; tidak ganda dengan riwayat fixture; penggabungan pesan dua blok `bulan`/`sampai` sama, dan terpisah bila beda.
   - 4.2: contoh 04 §4.2 (3,0 → 4,0 → 5,0, `growth_pct` 66,7); angka sama tidak dihitung naik; syarat 50% dan 5 ekor; minggu tanpa data; Kuning ambang terbuka → hanya `"rising"` ditambahkan.
   - Jadwal: 06.00 dan Senin 00.05 WIB (bukan UTC); susulan sekali setelah worker mati; tidak dua kali untuk periode yang sama; satu koperasi gagal tidak menghentikan yang lain; `job_runs` diperbarui, termasuk `error`.
   - `evaluateNow`: 403 `demo_mode_off`; 403 untuk peran selain admin; bisa diulang tanpa peringatan ganda; hitungan benar.
   - `getSystemHealth`: tugas yang belum berjalan tampil `null`; perangkat offline sesuai `overview`.
8. **Uji stack** (`just demo`, `just reset-demo`): `getSystemHealth` menunjukkan `TRP-SIM-01..04` online, `TRP-D01` offline bila papan tidak menyala, kelima tugas dengan `last_run_at` terisi (harian/mingguan setelah susulan); hentikan worker 30 detik lalu nyalakan, `message_queue` kembali `ok`; `evaluateNow` `scope=all` dua kali → kali kedua `alerts_created = 0`. Tempel permintaan dan respons ringkas (tanpa kata sandi).

## Definition of done

- [ ] `cd apps/api && uv run pytest -q && uv run ruff check . && uv run ruff format --check .` lolos. Tempel keluarannya.
- [ ] `just check-spec` lolos.
- [ ] Uji stack langkah 8 ditempel; `docker image prune -f` setelahnya.
- [ ] `.bayen/tech-map.md` diperbarui bila ada pola baru (mis. catatan jalannya jadwal).
- [ ] `git status --short` hanya `apps/api/` + usulan `docs/proposals/` (tabel `job_runs`).

## Bukan bagian tiket ini

Aturan 4.7 `census_due` dan 4.8 `pheromone_due` (tiket berikutnya); ringkasan mingguan `tarupala_weekly_summary`; 4.6 `wet_week` (nonaktif, K20); aturan 4.5 saat blok dibuat atau `felling_date` diubah (endpoint blok belum ada); tampilan web (W11); WhatsApp Cloud API.
