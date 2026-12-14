# A14 — Pengingat sensus (4.7) dan feromon (4.8)

**Jalur:** api · **Menulis di:** `apps/api/` · **Prioritas:** P1 (baris "Mesin aturan" docs/00 §2a; P1 baru dianggap selesai setelah gladi teknis 1 lulus, §2b no. 4).
**Mulai setelah:** A13 di `main` (sudah). Boleh berjalan bersamaan dengan G02. Jangan menyalakan stack di port 80 selama Bryant menjalankan gladi teknis 1; tanyakan dulu.
**Baca dulu:** `apps/api/CLAUDE.md`; `docs/04` §4.7, §4.8, §5b, §5c, kasus §9g (PS-01..04, PF-01..05); `docs/05` §3 (`tarupala_census_reminder`, `tarupala_pheromone_reminder`), §3.2 (pengingat sensus/feromon), §4 (penerima: ICS dan petugas), §5 (jam tenang), §6 (penggabungan); `docs/00` K9, K33, K57; `fixtures/tools/rules_ref.py` (`census_due`, `pheromone_due`: rujukan perhitungan). Kode: `app/services/evaluation.py` (`run_daily`, tempat yang sudah disiapkan), `app/services/messages.py` (`queue_risk_period_messages`: pola penggabungan per penerima), `app/rules/high_risk.py` (pola fungsi murni), `app/services/census.py` (penerimaan sensus, termasuk kiriman ulang dari antrean luring), `app/services/follow_up.py` (`createAction`, `resolveAlert` dengan tindakan), `app/services/alert_applier.py` (`NOT_RETRIGGERED` sudah memuat kedua jenis, K57). Tidak perlu membaca `apps/web`, `design/`, `firmware/`.

## Tujuan

Evaluasi harian 06.00 (dan "Jalankan evaluasi sekarang") mengingatkan ICS dan petugas lewat WhatsApp bila sensus bulanan sebuah blok jatuh tempo atau feromon ferotrap perlu diganti. Pengingat tertutup sendiri begitu sensusnya masuk atau penggantian feromon dicatat.

## Langkah

1. **Fungsi aturan murni** (`app/rules/`), `today` (tanggal lokal koperasi) dan pengaturan diterima dari luar. Hasilnya harus sama dengan `rules_ref.py` untuk semua kasus §9g.
   - **4.7 `census_due`** per blok aktif: jatuh tempo = tanggal `surveyed_at` sensus terakhir blok itu + `census_interval_days`; blok yang belum pernah disensus jatuh tempo hari ini. `dedupe_key = census_due:<block_id>`, `period_key = <tanggal jatuh tempo>`.
   - **4.8 `pheromone_due`** per blok aktif: dasar = tanggal lokal terbaru dari `pheromone_replaced` di blok itu atau tingkat koperasi (`block_id = null`). Pengingat muncul mulai jatuh tempo − `pheromone_lead_days`. `dedupe_key = pheromone_due:<block_id>`, `period_key = <tanggal jatuh tempo>` atau `none` bila belum ada catatan.
   - Level `info`, judul bahasa Indonesia yang singkat (mis. "Sensus blok B3 jatuh tempo 20 Des 2026", "Feromon blok B3 perlu diganti paling lambat 15 Des 2026"). Evidence memuat minimal tanggal dasar dan tanggal jatuh tempo. Docs/04 belum menetapkan isi evidence dan judul: tulis pilihanmu di usulan (langkah 6).
2. **Evaluasi harian:** jalankan 4.7 dan 4.8 di `run_daily` setelah 4.5 (hapus komentar "A13" yang keliru), lewat penerap yang sama. `evaluateNow` dengan `scope` `daily`/`all` ikut menjalankannya tanpa kode tambahan. Hitungan `Counts` mencakup keduanya.
3. **Pesan** (teks hanya dari `whatsapp/templates.py`; penerima sesuai 05 §4, yaitu `subscribed_types` memuat `census_reminder`/`pheromone_reminder`):
   - Pengingat yang **dibuat** dalam satu jalannya evaluasi harian digabung menjadi **satu pesan per penerima per template** (05 §6), `alert_id = null` bila lebih dari satu, daftar blok di `variables`. Satu pengingat sendirian menyimpan `alert_id`-nya (sama dengan pola masa rawan A12).
   - `daftar_blok`: `blok B3`, `blok B3 dan B4`, `blok B3, B4 dan B5`; untuk feromon, `semua blok` bila yang digabung adalah semua blok aktif koperasi. `terakhir` = sensus paling lama di antara blok yang digabung (format tanggal pesan yang sudah ada), atau `belum ada`. `tanggal` = jatuh tempo paling awal.
   - **Feromon tanpa catatan penggantian** (`period_key = none`): pemberitahuan tampil di dasbor, **tanpa** pesan WhatsApp (05 §3.2).
   - Jam tenang tetap berlaku (dibuat 06.00 → langsung terkirim); saat `demo_mode` jam tenang mati.
4. **Tutup otomatis, tanpa pesan:**
   - `census_due` blok itu ditutup saat isian sensus blok itu **diterima server**, termasuk kiriman tertunda dari antrean luring. Kiriman ulang isian yang sama (UUID sama, K49) tidak memanggil aturan lagi. Tempatkan di transaksi yang sama dengan penyimpanan sensus. Perbarui docstring `app/services/census.py` yang menyebut "not implemented yet".
   - `pheromone_due` ditutup saat tindakan `pheromone_replaced` untuk blok itu dicatat, atau untuk semua blok bila tindakan itu tingkat koperasi. Berlaku dari `createAction` maupun `resolveAlert` yang membawa tindakan, dalam transaksi yang sama.
   - Catatan penutupan otomatis singkat, mis. "Sensus blok B3 diterima 16 Des" (04 §5a), `resolved_by = null`.
   - Evaluasi harian berikutnya memakai tanggal dasar baru, jadi pengingat yang sama tidak terbuka lagi sampai jatuh tempo berikutnya.
5. **Data contoh:** setelah `resetDemo`, sensus terakhir B3–B6 = 20 hari lalu dan feromon tingkat koperasi = 30 hari lalu, jadi evaluasi harian **tidak** membuat pengingat apa pun (fixture sudah memeriksa ini). Peragaan 6 langkah tidak berubah. Uji eksplisit.
6. **Usulan** `docs/proposals/<tanggal>-a14-pengingat.md`: isi evidence dan judul yang dipilih; dan catatan bahwa teks `tarupala_pheromone_reminder` menulis "8 minggu" secara tetap, sehingga salah bila `pheromone_interval_weeks` diubah. Jangan mengubah `whatsapp/templates.py`.

## Tes (pytest, respons divalidasi terhadap kontrak)

- PS-01..04 dan PF-01..05 persis seperti tabel §9g. Tanggal "hari ini" dihitung di zona koperasi: satu tes lewat `schedule.run_due` pada 06.00 WIB (= 23.00 UTC hari sebelumnya) memakai tanggal WIB.
- Penggabungan: tiga blok jatuh tempo sensus di hari yang sama → satu pesan per penerima, `daftar_blok = blok B3, B4 dan B5`, `terakhir` = yang paling lama, `alert_id = null`; satu blok → `alert_id` terisi. Feromon semua blok aktif → `semua blok`. Feromon tanpa catatan → pemberitahuan ada, pesan tidak ada.
- Penerima: hanya yang berlangganan `census_reminder`/`pheromone_reminder`, aktif, dan punya `wa_opt_in_at`.
- Tutup otomatis: `submitCensusSurvey` B3 menutup `census_due` B3 saja; kiriman ulang UUID sama tidak mengubah apa pun; `createAction` `pheromone_replaced` tingkat koperasi menutup semua `pheromone_due` terbuka; `resolveAlert` dengan tindakan `pheromone_replaced` blok B3 menutup `pheromone_due` B3. Tanpa pesan.
- K57: evaluasi harian kedua saat pengingat terbuka → tidak berubah, `trigger_count` 1.
- Data contoh setelah reset: `evaluateNow` `scope=all` → tidak ada pengingat baru.

## Definition of done

- [ ] `cd apps/api && uv run pytest -q && uv run ruff check . && uv run ruff format --check .` lolos. Tempel keluarannya. Bila tes kinerja A11 (`test_peat_720_hours…`) gagal hanya saat seluruh suite berjalan, jalankan ulang sendirian dan tempel kedua hasilnya.
- [ ] `just check-spec` lolos.
- [ ] Uji stack (`just demo`, `just reset-demo`; pastikan tidak bentrok dengan gladi Bryant): `evaluateNow` `scope=daily` → `alerts_created = 0` dan `listNotifications` tanpa pengingat (data contoh belum jatuh tempo; jalur pesan dibuktikan lewat tes). Lalu `createAction` `pheromone_replaced` tingkat koperasi → 201 tanpa galat. Tempel permintaan dan respons ringkas. Setelah itu `just down` dan `docker image prune -f`.
- [ ] `.bayen/tech-map.md` diperbarui bila ada pola baru.
- [ ] `git status --short` hanya `apps/api/` + usulan `docs/proposals/`.

## Bukan bagian tiket ini

Ringkasan mingguan `tarupala_weekly_summary`; 4.6 `wet_week` (nonaktif, K20); aturan 4.5 saat blok dibuat atau `felling_date` diubah (endpoint blok belum ada); mengubah `census_interval_days`/`pheromone_*` lewat API (`updateSettings`); tampilan web; WhatsApp Cloud API.
