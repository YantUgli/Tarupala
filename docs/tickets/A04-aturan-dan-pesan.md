# A04 — Aturan P0, lapisan penerap, antrean pesan, dan pengirim pratinjau

**Jalur:** api · **Menulis di:** `apps/api/` (+ migrasi) · **Prioritas:** P0
**Mulai setelah:** A03 dan kontrak 1.0.3 (K48), keduanya di `main`.
**Baca dulu:** `apps/api/CLAUDE.md`; `docs/04-aturan-peringatan.md` §1–3, **§4.1, §4.3, §4.4**, §4.5 (hanya untuk tes MR), **§5, §6, §7**, §9 kelompok KL, CR, GB, MR, PN; `docs/05-pesan-whatsapp.md` §3–6, §7.1, §7.3, §11; `docs/01-arsitektur.md` §3a, §3c, §3d; `docs/03-model-data.md` `alerts`, `notifications` (indeks antrean K47), `recipients`; `fixtures/tools/rules_ref.py`; `whatsapp/templates.py`; kontrak: contoh `OverviewDemo`, `AlertDetail*`, `NotificationCatchYellow` (atau contoh pesan yang setara).

## Tujuan

Langkah 2 dan 5 peragaan berjalan di backend: begitu S1 mencapai 13, Kuning tangkapan muncul dengan pesan pratinjau; dua bacaan G1 di zona mendekati batas memunculkan Kuning gambut, lalu naik ke Merah bila melewati batas. Merah sensus siap dipanggil dari endpoint sensus (A06). Pesan diantre dan dikirim worker lewat pengirim pratinjau.

## Langkah

1. **Fungsi aturan murni** di `app/rules/` (04 §7, tanpa DB, tanpa jam sistem): `evaluate_catch_level` (4.1), `evaluate_census_red` (4.3), `evaluate_peat` (4.4, termasuk naik tingkat dan siaga ulang). Bentuk `evidence` dan `title` persis 04 dan contoh kontrak.
2. **Pengambil snapshot** di `repositories/` (rata-rata 3c dengan sentinel offline dan `low_coverage`; dua bacaan gambut terakhir; status peringatan terakhir untuk siaga ulang).
3. **Lapisan penerap** (04 §5b) di `services/`: buat, perbarui, naik tingkat, abaikan (`period_key` sudah dipakai), dan `resolve`; ulang dari langkah 1 bila indeks unik menolak. Kebijakan pesan 04 §5c.
4. **Isi titik sambung** `on_readings_stored` (A03): jalankan 4.1 bila ada tangkapan, 4.4 untuk titik gambut terdampak, dalam transaksi ingest yang sama. Pemutaran riwayat tetap memanggilnya dalam keadaan mati. Sediakan juga `on_census_stored(...)` yang menjalankan 4.3, untuk dipanggil `submitCensusSurvey` di A06 (tes memanggilnya langsung).
5. **Antrean pesan** (01 §3c, 05): untuk peringatan baru atau naik tingkat, satu baris `notifications` `queued` per penerima yang `subscribed_types`-nya cocok (05 §4), dalam transaksi yang sama. `rendered_text` dari `whatsapp/templates.py` (impor lewat `SPEC_DIR`, jangan salin teks), penanda simulasi bila `simulated_points` tidak kosong (K9). Penggabungan pesan sesuai 05 §6 bila berlaku untuk P0; bila tidak, sebutkan di laporan. Migrasi indeks parsial `notifications (next_attempt_at) WHERE status = 'queued'` (K47).
6. **Worker** (`app/worker.py`): tiap 2 detik ambil `queued` dengan `next_attempt_at ≤ now` lewat `FOR UPDATE SKIP LOCKED`, kirim lewat pengirim aktif (`WA_SENDER`). **Pengirim `preview`** (P0): status langsung `sent`, channel `preview`. Coba ulang 3× (jeda 10 dan 60 detik) lalu `failed` dengan `error`, sesuai 05 §7.3; uji dengan pengirim tiruan yang gagal. Pengirim `cloud` adalah P1: jangan dikerjakan, cukup pastikan antarmukanya cocok.
7. **Tes** (pytest):
   - `pytest.mark.parametrize` untuk tabel 04 §9 **KL, CR, GB**, dan **MR** (`rules/high_risk.py` dari A02, yang belum diuji): hasil sama dengan `fixtures/tools/rules_ref.py`;
   - kelompok **PN** yang menyangkut penerap (buat, pemicu ulang tanpa pesan, naik tingkat dengan pesan, `period_key` sudah dipakai, `resolve` tanpa pesan, balapan indeks unik). PN yang menyangkut endpoint tutup (P1) dilewati dan disebutkan;
   - **ujung ke ujung peragaan:** reset pada 16 Des 2026 08.55 WIB → titik awal + 13 kiriman S1 → tepat satu Kuning tangkapan dengan `title`, `evidence` (`avg_per_trap` 10.25, `top_point` S1, `simulated_points` [S2, S3, S4]) dan `rendered_text` sama dengan contoh kontrak; kiriman ke-14 dengan rata-rata lebih tinggi hanya memperbarui `latest_evidence`/`trigger_count`, tanpa pesan baru;
   - gambut: dua bacaan 36 dan 37 cm → Kuning sama dengan `AlertDetailPeatYellow` (bagian yang tidak bergantung pada id/waktu); dua bacaan >40 → naik ke Merah dengan pesan baru;
   - `on_census_stored` dengan isian `CensusSurveyDemo` → Merah sama dengan `AlertDetailCensusRed`;
   - worker: `queued` → `sent` lewat pratinjau; gagal 3× → `failed`; dua worker bersamaan tidak mengirim dua kali.

## Definition of done

- [ ] `cd apps/api && uv run pytest -q && uv run ruff check . && uv run ruff format --check .` lolos.
- [ ] `just check-spec` lolos.
- [ ] `just dev` → `just reset-demo` → titik awal + 13 kiriman S1 lewat Caddy → kueri menunjukkan satu Kuning tangkapan terbuka dan pesan `sent` channel `preview` dengan teks sama dengan contoh kontrak; log worker menunjukkan pengiriman. Hentikan stack setelahnya.
- [ ] `docker compose build api` sukses, lalu `docker image prune -f`.
- [ ] `git status --short` hanya `apps/api/` (+ usulan di `docs/proposals/` bila ada).

## Bukan bagian tiket ini

Aturan P1 (4.2, 4.5 sebagai peringatan, 4.6–4.9), jadwal harian/mingguan, pengirim Cloud API, webhook (P1); endpoint baca overview/peringatan/pesan (A05); endpoint sensus dan input tiruan (A06); simulator.
