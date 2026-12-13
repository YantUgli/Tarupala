# A11 — Seri hujan harian, seri air gambut, dan riwayat sensus

**Jalur:** api · **Menulis di:** `apps/api/` · **Prioritas:** P1 (L-G2, L-C6).
**Mulai setelah:** K54 (kontrak 1.0.5: `PeatDepthSeries.is_simulated`) di `main`. Boleh berjalan bersamaan dengan W10 dan gladi teknis 1; P1 baru dianggap selesai setelah gladi P0 lulus (docs/00 §2a).
**Baca dulu:** `apps/api/CLAUDE.md`; kontrak `getRainDailySeries`, `getPeatDepthSeries`, `listCensusSurveys`, skema `RainDailySeries`, `PeatDepthSeries`, `CensusSurveyList`, `CensusSurvey`; `docs/03` tabel `readings`, `devices`, `census_surveys`, pengaturan `peat_max_depth_cm` dan `peat_warning_margin_cm`; `docs/04` §4.4 (zona gambut, hanya untuk garis batas); `docs/00` K9, K34, K49, K54; `design/D04-peta-layar.md` L-G2 dan L-C6 (hanya bagian **Data**). Kode: `app/services/dashboard.py` (pola `getCatchWeeklySeries`, `is_simulated`, `sum_since`), `app/repositories/dashboard.py`, `app/services/census.py`/`app/repositories/census.py`, `app/routers/dashboard.py`, `app/routers/field.py`. Tidak perlu membaca `apps/web`, `firmware/`.

## Tujuan

Halaman Grafik bisa menampilkan **curah hujan harian** dan **muka air gambut dari waktu ke waktu**, dan semua peran bisa melihat **riwayat sensus** (blok mana yang sudah dan belum disensus). Ketiganya hanya bacaan; tidak ada aturan atau pesan baru.

## Langkah

1. **Langkah 0 — kontrak 1.0.5 (K54):** `uv run` tes kontrak harus tetap hijau setelah `PeatDepthSeries` mendapat `is_simulated` (wajib). Bila ada tes lama yang patah karena versi kontrak, perbaiki tesnya saja.
2. **`getRainDailySeries`** (`days` 1–366, bawaan 30):
   - `days[]` = tanggal kalender **di zona koperasi** (Asia/Jakarta), urut naik, berakhir **hari ini**, panjang tepat `days`.
   - `gauges[]` = semua titik `rain_gauge` aktif koperasi, urut `code`.
   - `values_mm[i]` = jumlah `rain_mm` titik itu pada hari ke-i (batas hari di zona koperasi), dibulatkan 2 desimal, **sama dengan cara `overview.rain.today_mm`** (pakai fungsi yang sama, jangan menulis ulang). `null` bila tidak ada satu pun bacaan hujan titik itu pada hari tersebut (perangkat mati/belum ada) — bedakan dari `0.0` (ada bacaan, tidak ada tip).
   - `is_simulated` = `true` bila **ada** bacaan dalam rentang `days` yang berasal dari perangkat `is_simulated` (K9; aturan sama dengan seri tangkapan: rentang yang memuat bacaan simulasi berlabel simulasi).
   - Satu kueri teragregasi per permintaan (GROUP BY titik + hari), bukan satu kueri per hari.
3. **`getPeatDepthSeries`** (`monitoring_point_id` wajib, `hours` 1–720, bawaan 48):
   - Titik bukan milik koperasi → 404 `not_found`. Titik milik koperasi tetapi bukan `peat_well` → 422 `validation_error` pada `monitoring_point_id`.
   - `readings[]` = bacaan `water_depth_cm` titik itu dalam `hours` terakhir (berdasar `measured_at`, dari `now` yang disuntik), urut `measured_at` naik.
   - **Penipisan:** dengan interval 5 detik, 48 jam = ±34.000 bacaan. Bila lebih dari **500**, bagi rentang menjadi 500 ember waktu yang sama dan ambil **bacaan terdalam** tiap ember (kedalaman terbesar = paling dekat ke batas; puncak tidak boleh hilang dari grafik), dengan `measured_at` bacaan itu. Kerjakan di SQL (mis. `width_bucket` atau `date_bin` + `DISTINCT ON`), bukan memuat semua baris ke Python. Tulis angka 500 sebagai konstanta.
   - `max_depth_cm` = `peat_max_depth_cm` (bawaan 40); `warning_line_cm` = `peat_max_depth_cm − peat_warning_margin_cm` (bawaan 35), memakai fungsi yang sama dengan aturan 4.4 bila ada. `code` dari titik.
   - `is_simulated` (K54) = `true` bila ada bacaan dalam rentang yang berasal dari perangkat `is_simulated`, sebelum penipisan.
4. **`listCensusSurveys`** (`block_id` opsional, `limit`, `before`):
   - Urut `received_at` terbaru lalu `id`; paging `before` per detik seperti `listAlerts` (K49). `block_id` bukan milik koperasi → 422 pada `block_id` (pola sama dengan form sensus).
   - Field mengikuti `CensusSurvey`: `block_code`, `damaged_frond_pct` (`null` bila `fronds_observed = 0`), `attacked_palms_per_ha`, `surveyor` (`PersonRef`), `received_at`. Hitungan **sama** dengan yang dipakai aturan 4.3 dan rekap (pakai fungsi yang ada, jangan menghitung ulang dengan rumus lain).
   - Semua peran sesuai `x-roles`, termasuk petugas lapangan (melihat isian semua petugas).
5. **Tes** (pytest, respons divalidasi terhadap kontrak):
   - Hujan: batas hari WIB (bacaan 23.59 WIB dan 00.01 WIB jatuh di hari berbeda); `null` vs `0.0`; `is_simulated` benar untuk H1 fisik, H1 simulasi, dan rentang campuran; `days=1` dan `days=366`; 422 untuk `days=0`.
   - Gambut: urutan naik; penipisan mempertahankan bacaan terdalam (masukkan satu puncak 42 cm di antara ribuan 30 cm, puncak harus ada); ≤500 bacaan tidak ditipiskan; 404 titik koperasi lain; 422 titik sentinel; `is_simulated` campuran.
   - Sensus: urutan dan paging `before`; saringan `block_id`; `damaged_frond_pct` `null`; petugas boleh membaca.
   - Waktu respons: seri gambut 720 jam dengan bacaan tiap 5 detik di DB tes (±518.000 baris boleh dikurangi menjadi interval 30 detik bila tes terlalu lambat; tulis pilihannya) selesai di bawah 1 detik di laptop.
6. **Uji stack** (`just demo`, `just reset-demo`):
   - `getRainDailySeries?days=30`: H1 berisi riwayat fixture; 5× input tiruan pulsa hujan H1 (setelah H1 dipindah ke `TRP-SIM-01`) menaikkan nilai **hari ini** +1,0 mm, dan `is_simulated` menjadi `true`.
   - `getPeatDepthSeries` G1 `hours=48`: input tiruan 36 lalu 37 cm muncul di ujung `readings`; jumlah bacaan ≤500.
   - Kirim satu sensus B3 sebagai petugas; `listCensusSurveys` menampilkannya paling atas dengan angka yang sama dengan rincian Merah sensus.
   - Tempel permintaan dan respons ringkas (tanpa kata sandi).

## Definition of done

- [ ] `cd apps/api && uv run pytest -q && uv run ruff check . && uv run ruff format --check .` lolos. Tempel keluarannya.
- [ ] `just check-spec` lolos.
- [ ] Uji stack langkah 6 ditempel.
- [ ] `docker image prune -f` setelah uji.
- [ ] `git status --short` hanya `apps/api/` (+ usulan di `docs/proposals/` bila ada).

## Bukan bagian tiket ini

Tampilan web (W10); kelola pengguna/penerima/blok/titik/perangkat; `getSystemHealth`; WhatsApp Cloud API; aturan `pheromone_due`; mengubah aturan 4.4 atau zona gambut; polling baru (web memuat ulang dari `overview`, K34).
