# W06 — Panel peragaan, Perangkat, dan Rekap (kontrak 1.0.4)

**Jalur:** web · **Menulis di:** `apps/web/` · **Prioritas:** P0.
**Mulai setelah:** A06 dan S01 di `main` (sudah).
**Baca dulu:** `apps/web/CLAUDE.md`; catatan "Langkah 0 setelah kontrak 1.0.4 (K49)" dan "Catatan untuk W06+" di `docs/tickets/README.md`; `design/D04-peta-layar.md` **L-D1**, **L-D2**, **L-R1**, **L-R2**, 5a–5d; `DESIGN.md` Do/Don't; kontrak `resetDemo`, `setMonitoringPointSource`, `injectDemoReading`, `listMonitoringPoints`, `listDevices`, `getMonthlyReportData` (contoh `MonthlyReportDemo`, `DeviceD01`, `MonitoringPointS1`); `docs/proposals/2026-12-11-a06-sensus-sumber-rekap.md` (kode galat `sensor_in_use`, definisi rekap).
**Acuan gambar:** `design/exports/v3/8-rekap-bulanan.png`, `14-ics-rekap.png` (tata letak HP saja). L-D1 dan L-D2 tanpa mockup: ikuti spesifikasi D04.

## Tujuan

Malam ini Bryant harus bisa **menguji alur peragaan sendiri** di stack sungguhan: papan `TRP-D01` dan simulator S2–S4 mengirim data, admin memindah sumber dan memberi input tiruan dari HP, perangkat terlihat online/offline, dan rekap bulan ini bisa dibuka dan dicetak.

## Langkah

0. **Kontrak 1.0.4 (K49).** `pnpm gen:api`. Perbaiki 15 tes yang patah karena `OverviewDemo` sekarang memuat butir info `a…00f2` dan 5 pesan (`alerts.test.tsx`, Beranda, Mode panggung, daftar petugas). Sesuaikan tes dan handler MSW; Beranda tetap menampilkan butir info dengan gaya netral. `pnpm check:api` harus hijau.
1. **Panel peragaan (L-D1)** di `/dasbor/peragaan`, admin saja.
   - Satu kartu per titik **S1, H1, G1** (dari `listMonitoringPoints`): sumber sekarang dalam kata ("Papan TRP-D01" / "Simulasi TRP-SIM-01", lencana netral SIMULASI), nilai terakhir dari `getOverview` (polling 3 detik yang sudah ada, jangan menambah polling).
   - Tombol "Pindah ke simulasi" / "Kembali ke papan" (`setMonitoringPointSource`; `device_id` dan `sensor_key` diambil dari `listDevices`, **jangan** di-hardcode UUID). Galat 409 `sensor_in_use` dan 422 tampil sebagai kalimat biasa.
   - Input tiruan (`injectDemoReading`), hanya aktif bila sumber titik itu perangkat simulasi: S1 "+1 tangkapan" dan "+5", H1 "+1 pulsa hujan", G1 isian kedalaman air (cm) + "Kirim". 409 `point_not_simulated` → "Titik ini sedang memakai papan. Pindahkan ke simulasi dulu."
   - Log 10 hasil terakhir di bawah kartu (`DemoInjectResult`: jam, titik, nilai).
   - **Reset peragaan** paling bawah, jauh dari tombol lain, konfirmasi dua langkah; sesudahnya batalkan semua cache query.
   - Semua tombol nonaktif dengan penjelasan bila `demo_mode: false`. Tombol ≥56 px di HP; desktop tiga kartu berdampingan. Tanpa Kuning/Merah.
2. **Perangkat (L-D2, baca saja)** di `/dasbor/perangkat`: `listDevices`, satu kartu (HP) / baris tabel (desktop) per perangkat: kode, fisik atau SIMULASI, **online/offline dalam kata** (netral), "Data terakhir HH.MM.SS" (WIB), `last_seq`, interval efektif, dan sensor → titik (ir1→S1 …). Muat ulang setiap 5 detik **hanya selama layar ini terbuka** (satu-satunya pengecualian polling; tulis alasannya di laporan: inilah layar uji papan). Tombol ubah/kunci baru (P1) tidak dibuat.
3. **Rekap (L-R1)** di `/dasbor/rekap`: pilih bulan (bawaan bulan ini di zona koperasi, ← →). (a) 3 angka (peringatan, tindakan, sensus), "1 dari 4 peringatan sudah ditutup", daftar "Belum ditutup"; (b) lipatan "Angka lain bulan ini" (tangkapan, hujan) dan daftar peringatan dengan catatan penutupan, tindakan, sensus; desktop: semua tampil langsung sebagai tabel (RR7). Label SIMULASI pada data simulasi. Tombol "Cetak".
4. **Rekap versi cetak (L-R2):** `@media print` di halaman yang sama (bukan rute baru): navigasi, kepala aplikasi, dan tombol disembunyikan; kop berisi nama koperasi, periode, waktu dibuat; A4 tegak; aman hitam-putih (lencana tetap berkata). Peringatan terbuka tertulis "belum ditindaklanjuti" (K22). Logo SVG resmi belum ada: pakai teks "Tarupala", jangan raster.
5. **MSW keluar dari image produksi** (catatan kurasi W05): `public/mockServiceWorker.js` tidak ikut ke image bila `NEXT_PUBLIC_API_MOCKING` tidak `enabled`. Bukti `ls` di image.
6. **Tes:** panel (pindah sumber dua arah, input tiruan per jenis, 409 `point_not_simulated` dan `sensor_in_use`, reset dengan konfirmasi, nonaktif saat `demo_mode: false`, non-admin tidak bisa membuka); perangkat (online/offline dalam kata, polling berhenti saat keluar layar); rekap (angka `MonthlyReportDemo`: 4/1/3, 2 tindakan, 1 sensus, 113 ekor, 58,6 mm; ganti bulan; kelas cetak ada). Kuning/merah tidak muncul di panel dan perangkat.

## Definition of done

- [ ] `cd apps/web && pnpm lint && pnpm typecheck && pnpm test && pnpm check:api && pnpm check:colors` lolos.
- [ ] **Uji stack sungguhan** (`just demo`, `just seed` bila DB kosong, lalu `just reset-demo`, akun admin `+6281200000001` / `admin-peragaan` di `http://localhost`): S2–S4 online di Perangkat; pindah S1 ke simulasi → "+1 tangkapan" menaikkan angka S1 di Beranda dalam ≤3 detik; kembalikan ke papan; G1 isi 36 lalu 37 → peringatan Kuning gambut muncul; Rekap bulan ini terbuka dan pratinjau cetak (Ctrl+P) rapi. Sertakan tangkapan layar 360 px dan 1280 px.
- [ ] `docker compose build web` sukses, `grep` data tiruan dan `ls mockServiceWorker.js` di image → tidak ada, lalu `docker image prune -f`.
- [ ] `just check-spec` lolos; `git status --short` hanya `apps/web/` (+ usulan di `docs/proposals/` bila ada).

## Bukan bagian tiket ini

Mode panggung untuk Rekap, PDF (P1), `evaluateNow` (P1), ubah perangkat/kunci baru (P1), Pesan, Blok, Kesehatan, backend.
