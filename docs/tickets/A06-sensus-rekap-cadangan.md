# A06 — Langkah 0 kontrak 1.0.4, sensus HTTP, pindah sumber, input tiruan, rekap

**Jalur:** api · **Menulis di:** `apps/api/` · **Prioritas:** P0
**Mulai setelah:** A05 dan kontrak 1.0.4 (K49) di `main`. Boleh paralel dengan S01 (simulator, worktree lain).
**Baca dulu:** `apps/api/CLAUDE.md`; `docs/00` K29, K37, K48, K49; `docs/01` §3b, §3e, §3f; `docs/02` §6; `docs/03` `census_surveys`, `device_sensors`, `monthly_reports`; `docs/04` §4.3, §8b, §8c, tabel CR; `fixtures/README.md` §3–§6; kontrak: `submitCensusSurvey`, `setMonitoringPointSource`, `injectDemoReading`, `getMonthlyReportData` beserta `x-roles`, respons `Conflict`/`DemoForbidden`, skema `CensusSurveyCreate`, `CensusSurvey`, `SourceUpdate`, `DemoInjectRequest`, `DemoInjectResult`, `MonthlyReportData`, contoh `CensusSurveyDemo` dan `MonthlyReportDemo`; usulan `docs/proposals/2026-12-11-a04-aturan-pesan.md` (baris CR-07) dan `2026-12-11-a05-dasbor-baca.md`.

## Tujuan

Semua langkah peragaan 2–6 bisa dijalankan dari web terhadap API sungguhan, termasuk mode cadangan (papan bermasalah → sumber dialihkan ke `TRP-SIM-01` → tombol input tiruan), dan rekap bulan ini bisa dibaca untuk halaman cetak.

## Langkah

0. **Langkah 0: kontrak 1.0.4 (K49).** Lima tes yang patah harus hijau lagi tanpa melonggarkan isinya: `test_alert_applier.py` (×2), `test_dashboard.py` (×2, termasuk butir info `a…00f2` dan 5 pesan `OverviewDemo`), `test_demo_alerts.py` (×1).
   - `messages.py` mengisi `sumber` untuk `tarupala_alert_peat` dari `evidence.simulated_points`, memakai `fmt_source(evidence.get("simulated_points", []), [kode titik])`.
   - Template sensus tetap tanpa `sumber`.
   - Tambahkan tes 422 `validation_error` untuk parameter kueri yang tidak sah di `getCatchWeeklySeries`, `listAlerts`, dan `listNotifications`.
   - Tambahkan tes bahwa `alert_id` yang bukan UUID menghasilkan 404.
   - Jalankan langkah ini lebih dulu dan laporkan terpisah.
1. **`submitCensusSurvey`** (01 §3b):
   - Validasi isian dengan aturan berikut:
     - `palms_attacked ≤ palms_observed`;
     - `fronds_damaged ≤ fronds_observed`;
     - blok harus milik koperasi ini. Bila tidak, balas 422 dengan menyebut field `block_id`. Ini asumsi, catat di laporan.
   - Server menghitung `damaged_frond_pct` (null bila `fronds_observed` = 0) dan `attacked_palms_per_ha`. `surveyor` diambil dari sesi.
   - Isian baru dibalas 201, lalu `on_census_stored` dipanggil **dalam transaksi yang sama**.
   - Bila `id` sudah ada dengan isi yang sama, balas 200 dengan isian tersimpan **tanpa memanggil aturan lagi**, supaya `trigger_count` tidak bertambah (CR-07, K49).
   - Bila `id` sudah ada dengan isi berbeda, balas 409 `census_id_conflict`. Bandingkan semua field `CensusSurveyCreate`.
   - Penutupan pengingat sensus (04 §4.7) adalah P1. Kerjakan hanya bila aturannya sudah ada; bila belum, sebutkan di laporan.
2. **`setMonitoringPointSource`** (K29, K37):
   - Endpoint ini hanya untuk `tarupala_admin` dan boleh dipanggil di luar `demo_mode`.
   - Satu transaksi: tutup pemetaan aktif (`active_to = now`), lalu buat pemetaan baru.
   - Bila `sensor_key` di perangkat tujuan sedang dipakai titik lain, balas 409.
   - Bila perangkat tujuan `is_simulated`, langsung tulis **satu kiriman titik awal** untuk pemetaan baru. Isinya total kumulatif saat ini perangkat itu untuk sensor tersebut, dengan `seq` = `last_seq + 1`, dan diproses lewat service ingest yang sama. Dengan begitu tekanan "+1 tangkapan" pertama langsung terhitung.
   - Mengembalikan sumber ke `TRP-D01` juga harus aman. Kiriman pertama papan setelah itu menjadi titik awal, sehingga sisa total di NVS papan tidak pernah menjadi tangkapan palsu.
   - Balas `MonitoringPoint` dengan sumber barunya.
3. **`injectDemoReading`** (01 §3f):
   - Endpoint ini hanya untuk `tarupala_admin`, dan saat `demo_mode` mati harus membalas 403 `demo_mode_off`.
   - Titik yang sumbernya perangkat fisik dibalas 409 `point_not_simulated`.
   - Server menyusun payload 02 atas nama perangkat simulasi yang sedang menjadi sumber titik itu:
     - `seq` = `last_seq + 1`;
     - `sent_at` = `now`, `time_ok: true`, `via: "wifi"`;
     - penghitung kumulatif dihitung dari bacaan terakhir pemetaan itu ditambah `count`;
     - untuk `water_depth`: `water_distance_cm` = `depth_cm` + `sensor_offset_cm`.
   - Payload diproses lewat **service ingest yang sama** dengan data asli, termasuk evaluasi aturan dan antrean pesan.
   - Balas `DemoInjectResult` berisi nilai yang sudah dinormalisasi (`catch`, `rain_mm`, `water_depth_cm`).
   - Pemanggilan bersamaan (dua klik cepat) tidak boleh menghasilkan `seq` ganda: kunci baris perangkat.
4. **`getMonthlyReportData`** (01 §3e). `06-rekap-ispo.md` **belum ada**. Bangun struktur inti kontrak saja, tanpa field tambahan.
   - `summary` diisi menurut definisi berikut:
     - `alerts_total` = Kuning dan Merah yang dibuka di bulan itu (zona koperasi);
     - `alerts_unresolved` = yang belum `resolved`, termasuk `acknowledged` (K22);
     - `catch_total` dan `rain_total_mm` = jumlah bacaan ternormalisasi di bulan itu.
   - `alerts` berisi `follow_up` dan `resolution_note`.
   - `actions` dan `census_surveys` diambil dari bulan itu.
   - `catch_weekly` = minggu ISO yang menyentuh bulan itu.
   - Bila sebuah definisi di atas tidak cocok dengan angka `MonthlyReportDemo`, **ikuti contoh kontrak** dan tulis definisinya di laporan.
   - Untuk `period` yang tidak sah, balas 422.
   - Peran sesuai `x-roles`: `field_officer` mendapat 403.
5. **Tes** (pytest, DB nyata, `now` dari luar):
   - **Ujung ke ujung peragaan:**
     - reset pada 16 Des 2026 08.55 WIB → titik awal + 13 kiriman S1 → `submitCensusSurvey` dengan isi `CensusSurveyDemo` → dua bacaan G1 36/37 cm;
     - `getMonthlyReportData?period=2026-12` sama dengan `MonthlyReportDemo`. Abaikan id dan waktu yang bergantung pada saat tes, dan sebutkan field yang diabaikan;
     - `submitCensusSurvey` cocok dengan `CensusSurveyDemo`.
   - **Kiriman ulang sensus:** isi sama menghasilkan 200 dan `trigger_count` Merah tetap 1; isi berbeda menghasilkan 409.
   - **Mode cadangan:** setelah 5 tangkapan dari `TRP-D01`, alihkan S1 ke `TRP-SIM-01`, lalu `inject catch count=1` → tangkapan S1 minggu ini bertambah tepat 1 dan kartunya berlabel simulasi. Setelah itu kembalikan ke `TRP-D01`, lalu papan mengirim total lamanya → tidak ada tangkapan palsu.
   - **Input tiruan:** `rain_tip ×5` menghasilkan 1,0 mm. `water_depth` 36 lalu 37 menghasilkan Kuning gambut dengan `sumber` simulasi di pesannya (sesuai langkah 0).
   - **Penolakan:**
     - 409 `point_not_simulated`;
     - 409 saat `sensor_key` sedang dipakai;
     - 403 `demo_mode_off`;
     - 403/404 mengikuti matriks `x-roles` (K47);
     - 422 untuk `count` di luar 1–50, `depth_cm` hilang, dan `period` yang salah.

## Definition of done

- [ ] `cd apps/api && uv run pytest -q && uv run ruff check . && uv run ruff format --check .` lolos, termasuk kelima tes langkah 0.
- [ ] `just check-spec` lolos.
- [ ] Uji lewat stack, semuanya lewat Caddy dengan `curl`:
  1. `just dev`, lalu `just reset-demo`.
  2. Sebagai admin: alihkan S1 ke `TRP-SIM-01`, `inject catch count=13`.
  3. Sebagai petugas: kirim sensus B3 6/1 ha.
  4. Sebagai admin: `inject water_depth` 36 dan 37.
  5. Sebagai pengurus: `getOverview` menampilkan Merah → Kuning → Kuning, dan `getMonthlyReportData` bulan ini terbaca.
  6. Lampirkan ringkasan keluaran `curl`, lalu hentikan stack.
- [ ] `docker compose build api` sukses, lalu `docker image prune -f`.
- [ ] `git status --short` hanya berisi `apps/api/` (ditambah usulan di `docs/proposals/` bila ada).

## Bukan bagian tiket ini

- Field rekap tambahan dari `06-rekap-ispo.md` (belum ditulis) dan PDF (P1).
- `listCensusSurveys` (P1).
- `evaluateNow` (P1).
- Tutup/acknowledge peringatan dan tindakan (P1).
- Simulator S2–S4 (S01).
- Tampilan panel peragaan dan rekap (W06).
