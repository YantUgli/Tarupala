# W09 — Tutup peringatan, catat hasil cek, dan unduh PDF rekap

**Jalur:** web · **Menulis di:** `apps/web/` · **Prioritas:** P1 (L-A3, L-A4, tombol PDF di L-R1).
**Mulai setelah:** W08 di `main` (sudah). Bisa mulai bersamaan dengan A10 memakai MSW; **uji stack sungguhan menunggu A10 di `main`** (bila A10 belum di-merge saat Anda sampai di DoD, laporkan uji MSW dan tandai uji stack sebagai tertunda).
**Baca dulu:** `apps/web/CLAUDE.md`; `design/D04-peta-layar.md` **L-A2**, **L-A3**, **L-A4**, **L-B2** (Beranda petugas), **L-R1**; acuan `design/exports/v3/3-peringatan-tutup.png`, `13-petugas-catat-hasil-cek.png`, `12-petugas-rincian-peringatan.png`; `DESIGN.md` Do/Don't; `docs/00` K4, K22, K33, K46; kontrak `acknowledgeAlert`, `resolveAlert` (`ResolveAlertRequest`, galat `alert_already_resolved` 409, `auto_resolve_only` 403), `createAction`, `listActions` (`ActionCreate`, `Action`, `ActionList`, `ActionType`), `listMonthlyReportFiles`, `generateMonthlyReportPdf`, `downloadMonthlyReportPdf` (`MonthlyReportFile`); "Catatan dari kurasi A09/W08" di `docs/tickets/README.md`. Kode: `src/components/alerts/alert-detail.tsx`, `alerts-screen.tsx`, Beranda petugas, `src/components/report/report-screen.tsx`, `src/lib/api/queries.ts`, `src/mocks/handlers.ts`.

## Tujuan

Pengurus dan ICS bisa **menandai peringatan sedang ditangani** dan **menutupnya dengan catatan** langsung dari rincian peringatan. Petugas bisa **mencatat hasil cek** di kebun dengan satu tangan. Rekap bisa **diunduh sebagai PDF**. Semua ini membuat janji "peringatan yang ditindaklanjuti dan tercatat" terlihat di aplikasi, bukan hanya di laporan.

## Langkah

1. **Tandai sedang ditangani (L-A2/L-A3)**, pengurus, ICS, admin:
   - Tombol garis sekunder "Sedang ditangani" di rincian peringatan berstatus `open` (`acknowledgeAlert`). Setelah berhasil, status tampil seperti sekarang ("Sedang ditangani sejak 09.14 oleh …", kode yang sudah ada).
   - Petugas lapangan **tidak** melihat tombol ini maupun tombol tutup (K33). Sembunyikan berdasarkan peran dari `getMe`, dan tetap tangani 403 dengan kalimat biasa bila server menolak.
2. **Tutup peringatan (L-A3)**:
   - **HP:** layar penuh seperti v3 `3-peringatan-tutup.png` (rute di bawah rincian, mis. `/dasbor/peringatan/[id]/tutup`; ikuti pola rute yang sudah ada). **Desktop:** formulir di dalam panel rincian, tanpa pindah layar (D04).
   - (a) Pilihan cepat yang mengisi kolom catatan (mis. "Sudah dicek, tidak ada serangan baru", "Sudah dicek, larva dikumpulkan"), kolom catatan **wajib**, tombol "Tutup peringatan". Teks pilihan cepat dalam bahasa Indonesia yang jelas, tanpa klaim hasil (aturan tetap 2).
   - (b) Lipatan "Catat juga sebagai tindakan": jenis tindakan (tombol besar berlabel, sama dengan L-A4), jumlah + satuan opsional, waktu dikerjakan (bawaan sekarang, zona koperasi). Dikirim sebagai `action` di permintaan `resolveAlert` yang sama.
   - Galat dalam kalimat biasa: 409 `alert_already_resolved` → "Peringatan ini sudah ditutup oleh orang lain." lalu muat ulang rincian; 403 `auto_resolve_only` → "Pemberitahuan ini ditutup otomatis oleh sistem."; 422 → pesan di kolom.
   - Tombol tutup untuk pemberitahuan `info` hanya tampil untuk admin.
   - Setelah berhasil: batalkan cache rincian, daftar peringatan, dan `overview`; kembali ke rincian yang kini berstatus selesai.
3. **Catat hasil cek / tindakan (L-A4)**, semua peran, terutama petugas:
   - **HP:** v3 `13-petugas-catat-hasil-cek.png`: (a) jenis tindakan sebagai **tombol besar berlabel** (Pemeriksaan, Pengumpulan larva, Sarang dimusnahkan, Insektisida, Feromon diganti, Tanam ulang, Perawatan perangkap, Lainnya; dari enum `ActionType` kontrak, label Indonesia di satu peta), catatan, Simpan; (b) jumlah + satuan. Tombol ≥56 px, satu kolom, bisa dipakai satu tangan.
   - Dibuka dari rincian peringatan ("Catat hasil cek", `alert_id` + blok terisi otomatis) **dan** tanpa peringatan dari Beranda petugas (mis. feromon diganti; blok boleh "Semua blok" = `block_id: null`).
   - Petugas melihat tombol "Catat hasil cek" di rincian peringatan, termasuk peringatan yang sudah ditutup.
   - Setelah tersimpan: layar "Tersimpan" sederhana dengan "Catat lagi" dan "Kembali". **Tidak** memakai antrean luring W08 (antrean itu khusus sensus; tulis di laporan bila menurut Anda tindakan juga perlu, sebagai usulan).
4. **Daftar tindakan:** di rincian peringatan, bagian "Tindakan yang dicatat" (`listActions` tidak punya saringan `alert_id`, hanya `block_id` dan `action_type`: ambil per blok peringatan dan saring `alert_id` di klien, lalu tulis usulan saringan `alert_id` di `docs/proposals/`). Tanpa layar daftar tindakan baru.
5. **Rekap: unduh PDF (L-R1):**
   - Di `/dasbor/rekap`, untuk pengurus, ICS, admin: bila PDF bulan terpilih sudah ada (`listMonthlyReportFiles`), tombol "Unduh PDF" (tautan biasa ke `download_url`, cookie sesi ikut) + "Dibuat 1 Jan 2027 07.00 (otomatis)" atau "oleh …". Bila belum ada, tombol "Buat PDF" (`generateMonthlyReportPdf`, tampilkan "Membuat PDF…" selama proses), lalu unduh.
   - Tombol "Cetak" yang sudah ada tetap.
   - Petugas tidak melihat tombol PDF (`x-roles`).
6. **MSW:** handler untuk keempat operasi tindak lanjut dan tiga operasi PDF, berperilaku seperti API (transisi status, 409, 403 `auto_resolve_only`, paging tindakan). Unduh PDF di MSW boleh berupa berkas PDF kecil tiruan. Jangan ubah `contracts/`.
7. **Tes:**
   - Tombol per peran: pengurus/ICS melihat "Sedang ditangani" dan "Tutup peringatan"; petugas hanya "Catat hasil cek"; tombol tutup `info` hanya admin.
   - Tutup: catatan wajib; pilihan cepat mengisi catatan; dengan dan tanpa tindakan (badan permintaan benar); 409 dan 403 tampil sebagai kalimat; cache dibatalkan dan status berubah.
   - Catat tindakan: dari peringatan (`alert_id`, blok terisi) dan dari Beranda petugas (`block_id: null` untuk semua blok); label Indonesia untuk semua nilai enum.
   - Rekap: tombol "Unduh PDF" vs "Buat PDF" sesuai daftar berkas; petugas tidak melihatnya.
   - Tidak ada Kuning/Merah baru selain lencana peringatan yang sudah ada (`pnpm check:colors`).

## Definition of done

- [ ] `cd apps/web && pnpm lint && pnpm typecheck && pnpm test && pnpm check:api && pnpm check:colors` lolos. Tempel keluarannya.
- [ ] **Uji stack sungguhan** (setelah A10 di `main`: `just demo`, `just seed` bila DB kosong, `just reset-demo`): picu Kuning tangkapan; sebagai ICS `+6281200000003` / `ics-peragaan` tandai sedang ditangani lalu tutup dengan catatan + tindakan Pemeriksaan; sebagai petugas `+6281200000004` catat Pengumpulan larva dari rincian peringatan yang sama; Rekap bulan ini menampilkan peringatan itu sudah ditindaklanjuti; "Buat PDF" lalu "Unduh PDF" menghasilkan berkas. Tangkapan layar 360 px dan 1280 px untuk layar tutup, catat hasil cek, dan Rekap dengan tombol PDF.
- [ ] `docker compose build web` sukses; data tiruan dan `mockServiceWorker.js` tetap tidak ada di image; lalu `docker image prune -f`.
- [ ] `.bayen/tech-map.md` diperbarui bila ada pola baru.
- [ ] `just check-spec` lolos; `git status --short` hanya `apps/web/` (+ usulan di `docs/proposals/` bila ada).

## Bukan bagian tiket ini

Membuka kembali peringatan; mengubah/menghapus tindakan; layar riwayat tindakan terpisah; pengingat feromon (`pheromone_due`, belum ada di api); antrean luring untuk tindakan; backend (A10).
