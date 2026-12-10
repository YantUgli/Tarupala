# A05 — Endpoint baca dasbor: overview, seri mingguan, peringatan, pesan (K46)

**Jalur:** api · **Menulis di:** `apps/api/` · **Prioritas:** P0
**Mulai setelah:** A04 (aturan dan pesan) di `main`.
**Baca dulu:** `apps/api/CLAUDE.md`; `docs/04-aturan-peringatan.md` §3b, §3c, §8a; `docs/03-model-data.md` `alerts`, `notifications`, `readings`; `docs/proposals/2026-12-10-d04-keputusan-tampilan.md` (K46); kontrak: `getOverview`, `getCatchWeeklySeries`, `listAlerts`, `getAlert`, `listNotifications` beserta `x-roles`, parameter, dan contoh `OverviewDemo`, `AlertSummaryCatchYellow`, `AlertDetail*`, `NotificationCatchYellow`; konvensi daftar (`limit` + `before`, `{items, next_before}`) di `info.description`; usulan A04 `docs/proposals/2026-12-11-a04-aturan-pesan.md` §3 (keputusan di kode yang harus konsisten di sini).

## Tujuan

Web (W02–W05) bisa berjalan penuh terhadap API sungguhan: Beranda, grafik 9 minggu, daftar dan rincian peringatan, dan pesan, dengan angka yang sama persis dengan contoh kontrak setelah langkah peragaan.

## Langkah

1. **`getOverview`** (polling 3 detik, K34): kartu tiap titik pantau (tangkapan minggu berjalan + `above_threshold`, hujan hari ini dan minggu ini, gambut + zona, `is_simulated`, `is_offline` per 04 §3b, `last_reading_at`), `catch` (rata-rata 3c, `sentinels_counted`, `offline_points`; definisi simulasi/offline sama dengan A04), `open_alerts` (jumlah per level + paling banyak 10 item, urut level lalu waktu), `latest_notifications` (5 terakhir), `demo_mode`, `server_time`. Untuk `field_officer`: `latest_notifications` **selalu `[]`** (K46). Ringan: satu permintaan tiap 3 detik dari beberapa layar tidak boleh membebani laptop; ukur waktunya di tes atau log. ETag (304) adalah P1: boleh dilewati, sebutkan.
2. **`getCatchWeeklySeries?weeks=`** (bawaan 12, maks. 52): minggu ISO di zona koperasi termasuk minggu berjalan, `average` (null bila tidak ada data) dan nilai per sentinel. Harus menghasilkan 1,5 · 2,0 · 3,0 · 4,0 · 4,0 · 6,0 · 5,5 · 12,5 · 10,25 untuk `weeks=9` setelah reset + 13 kiriman S1.
3. **`listAlerts`** (`status` berulang, `level`, `type`, `limit`, `before`) dan **`getAlert`** (`evidence`, `latest_evidence`, `actions[]`, `notifications[]` dengan `recipient.role_label`). Untuk `field_officer`: `notifications` **selalu `[]`** (K46).
4. **`listNotifications`** (`status`, `alert_id`, `limit`, `before`) sesuai `x-roles`.
5. **Keamanan baca:** nomor HP penerima tidak pernah dikirim ke peran yang tidak memerlukannya (ikuti skema kontrak persis; jangan menambah field). Semua respons divalidasi terhadap kontrak lewat helper A01.
6. **Tes** (pytest, DB nyata):
   - **ujung ke ujung peragaan:** reset 16 Des 2026 08.55 WIB → titik awal + 13 kiriman S1 → `getOverview` sama dengan `OverviewDemo` untuk bagian yang terjadi di langkah ini (catch 10,25, S1 13 `above_threshold`, S2–S4 9/10/9 `is_simulated`, satu Kuning tangkapan terbuka, pesan pratinjau); lalu sensus B3 lewat `on_census_stored` dan dua bacaan G1 36/37 cm → ketiga peringatan terbuka dengan urutan Merah → Kuning → Kuning, dan `getAlert` untuk ketiganya cocok dengan `AlertDetailCatchYellow`, `AlertDetailCensusRed`, `AlertDetailPeatYellow` (abaikan id dan waktu yang bergantung pada saat tes; sebutkan field yang diabaikan);
   - K46 untuk `getOverview` dan `getAlert` dengan keempat peran;
   - seri 9 minggu; halaman `limit`/`before` dan urutan; 403/404 sesuai matriks `x-roles` (K47);
   - offline: perangkat simulasi yang tidak mengirim >30 detik di `demo_mode` → `is_offline` dan masuk `offline_points`.

## Definition of done

- [ ] `cd apps/api && uv run pytest -q && uv run ruff check . && uv run ruff format --check .` lolos.
- [ ] `just check-spec` lolos.
- [ ] `just dev` → `just reset-demo` → titik awal + 13 kiriman S1 lewat Caddy → buka web (bukan MSW, build produksi di compose) sebagai pengurus di `http://localhost/dasbor`: Beranda menampilkan 10,3, Kuning tangkapan, dan pesan pratinjau; lalu sebagai petugas: tanpa teks pesan. Tangkapan layar atau deskripsi + `curl` overview. Hentikan stack setelahnya.
- [ ] `docker compose build api` sukses, lalu `docker image prune -f`.
- [ ] `git status --short` hanya `apps/api/` (+ usulan di `docs/proposals/` bila ada).

## Bukan bagian tiket ini

ETag/304, seri hujan dan gambut (P1), tutup/acknowledge peringatan dan tindakan (P1), sensus HTTP dan input tiruan (A06), simulator.
