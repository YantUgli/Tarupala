# W10 — Grafik hujan dan air gambut, riwayat sensus

**Jalur:** web · **Menulis di:** `apps/web/` · **Prioritas:** P1 (L-G2, L-C6).
**Mulai setelah:** K54 (kontrak 1.0.5) di `main`. Bisa mulai bersamaan dengan A11 memakai MSW; **uji stack sungguhan menunggu A11 di `main`** (bila A11 belum di-merge saat Anda sampai di DoD, laporkan uji MSW dan tandai uji stack sebagai tertunda).
**Baca dulu:** `apps/web/CLAUDE.md`; `design/D04-peta-layar.md` **L-G1**, **L-G2**, **L-C6**, **L-B1** (baris Hujan dan Air gambut); `DESIGN.md` Do/Don't (warna modul Hujan dan Gambut, aturan Kuning/Merah); `docs/04` §8a; `docs/00` K9, K34, K43, K54; kontrak `getRainDailySeries`, `getPeatDepthSeries`, `listCensusSurveys` (skema `RainDailySeries`, `PeatDepthSeries`, `CensusSurveyList`, `CensusSurvey`). Kode: `src/components/charts/` (pola L-G1 dan muat ulang dari `overview`), `src/lib/api/queries.ts` (`useCatchWeeklySeries` + pemicu dari `avg_per_trap`), `src/app/dasbor/sensus/page.tsx` (masih `NotYet`), komponen Beranda `peat-scale.tsx`.

## Tujuan

Pengurus dan ICS bisa melihat **hujan harian 30 hari** dan **muka air gambut 48 jam terakhir** di halaman Grafik, dan semua peran bisa melihat **riwayat sensus** per blok. Grafik ikut bergerak saat langkah 4 dan 5 peragaan tanpa polling baru.

## Langkah

1. **Langkah 0:** `pnpm gen:api` untuk kontrak 1.0.5 (`PeatDepthSeries.is_simulated`); `pnpm check:api` hijau; tambah handler MSW untuk ketiga operasi dari contoh kontrak.
2. **Grafik — bagian Hujan** (L-G2, di bawah Kumbang; desktop: panel kedua):
   - Judul dengan ubin modul Hujan. Angka utama: **hari ini** dan **7 hari terakhir** (mm, satu desimal, koma desimal).
   - Grafik batang `values_mm` 30 hari, satu seri per penakar (sekarang hanya H1). `null` digambar sebagai celah dan disebut "tidak ada data" di tabel, **bukan 0**.
   - Lencana **SIMULASI** bila `is_simulated` (K9), gaya netral.
   - "Lihat sebagai tabel" (tanggal × mm), sama seperti L-G1.
3. **Grafik — bagian Air gambut** (L-G2, panel ketiga):
   - Satu grafik per titik `peat_well` dari `listMonitoringPoints`/`overview` (sekarang hanya G1), `hours=48`.
   - Garis kedalaman, **sumbu kedalaman ke bawah** (0 di atas). Garis putus-putus berlabel `warning_line_cm` dan `max_depth_cm` dari respons (35 dan 40), bukan angka tetap di kode.
   - **Tanpa warna Kuning/Merah di grafik** (zona adalah status bacaan; peringatan tampil terpisah, D01/D04). Angka terkini + zona memakai komponen yang sama dengan Beranda (`peat-scale`).
   - Lencana **SIMULASI** bila `is_simulated`. Sumbu waktu dalam WIB.
4. **Muat ulang tanpa polling (K34):** seri hujan dimuat ulang saat `overview` H1 (`today_mm`) berubah; seri gambut saat `overview` G1 (`depth_cm`) berubah. Ikuti pola pemicu `avg_per_trap` yang sudah ada; jangan menambah `refetchInterval`.
5. **Beranda:** baris Hujan dan Air gambut di L-B1 (HP dan desktop) sekarang **bisa diketuk** menuju bagian yang sesuai di Grafik (`/dasbor/grafik#hujan`, `#gambut`). Petugas mengikuti aturan tautan Grafik yang sudah ada untuk perannya.
6. **Riwayat sensus** (L-C6, `/dasbor/sensus`, menggantikan `NotYet`):
   - HP: kartu per isian (blok, tanggal sensus WIB, pokok diamati/terserang, terserang per ha, % pelepah rusak atau "–" bila `null`, nama petugas). Desktop: tabel dengan kolom yang sama.
   - Saringan blok (pilihan dari `listBlocks`, bawaan "Semua blok"); "Muat lebih banyak" memakai `before = next_before`.
   - **Ringkasan di atas:** daftar blok dengan tanggal sensus terakhir, dan blok yang **belum pernah disensus bulan ini** disebut dengan gaya netral (bukan Kuning).
   - Isian yang masih di antrean HP (W08) **tidak** dicampur ke daftar; kartu antrean W08 tetap di tempatnya.
   - Setelah sensus terkirim (W05/W08), batalkan cache daftar ini.
7. **Panggung:** tidak berubah di tiket ini (panel Gambut yang dibesarkan di langkah 5 adalah [A], tiket terpisah bila dipilih).
8. **Tes** (Vitest + MSW): `null` hujan tidak tampil sebagai 0; garis 35/40 dari respons; tidak ada kelas warna Kuning/Merah di grafik gambut; lencana SIMULASI; muat ulang terpicu perubahan `overview` dan **tidak** oleh waktu; tautan Beranda; paging dan saringan riwayat sensus; `damaged_frond_pct: null` → "–".

## Definition of done

- [ ] `cd apps/web && pnpm lint && pnpm typecheck && pnpm test && pnpm check:api && pnpm check:colors` lolos. Tempel keluarannya.
- [ ] **Uji stack sungguhan** (setelah A11 di `main`: `just demo`, `just reset-demo`): pindahkan H1 dan G1 ke `TRP-SIM-01` di panel peragaan; 5× pulsa hujan → batang hari ini di Grafik naik +1,0 mm **tanpa muat ulang halaman**; G1 36 lalu 37 cm → titik baru di ujung grafik gambut tanpa muat ulang, lencana SIMULASI tampil; kirim sensus B3 sebagai petugas `+6281200000004` → muncul paling atas di Riwayat sensus. Tangkapan layar 360 px dan 1280 px untuk Grafik (hujan + gambut) dan Riwayat sensus.
- [ ] `docker compose build web` sukses; data tiruan dan `mockServiceWorker.js` tetap tidak ada di image; lalu `docker image prune -f`.
- [ ] `.bayen/tech-map.md` diperbarui bila ada pola atau pustaka baru (pakai pustaka grafik yang sudah dipakai L-G1; jangan menambah pustaka grafik baru).
- [ ] `just check-spec` lolos; `git status --short` hanya `apps/web/` (+ usulan di `docs/proposals/` bila ada).

## Bukan bagian tiket ini

Backend (A11); Mode panggung; kelola blok/titik/perangkat; mengedit atau menghapus isian sensus; konflik isian (K7); grafik per jam untuk hujan; peringatan baru; Kesehatan sistem (L-D4).
