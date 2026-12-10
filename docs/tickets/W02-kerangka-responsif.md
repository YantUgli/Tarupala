# W02 — Kerangka responsif, masuk, dan navigasi per peran

**Jalur:** web · **Menulis di:** `apps/web/` · **Prioritas:** P0 (Mode panggung: lihat langkah 6)
**Mulai setelah:** W01 selesai (sudah: palet B terpasang di `globals.css`, `pnpm check:colors` menjaga warna).
**Baca dulu:** `apps/web/CLAUDE.md`; `docs/proposals/2026-12-10-d04-keputusan-tampilan.md` (K43–K46); `design/D04-peta-layar.md` Bagian 3 (matriks peran × layar, tab per peran), 4.0 (keadaan bersama), 5 (aturan responsif), kartu U1, U2; `DESIGN.md` (frontmatter `stage-*`, Do/Don't kepala); `design/NOTES.md` bagian D06 "Aturan Mode panggung untuk Agent 2" + `design/exports/v4/` sebagai acuan tata letak ≥1024 dan panggung; operasi `login`, `getMe`, `logout`, `getOverview` di kontrak (lewat tipe hasil generate).

## Tujuan

Rangka aplikasi yang sudah benar untuk semua ukuran dan semua peran, sehingga tiket layar berikutnya tinggal mengisi halaman: masuk, peta peran → navigasi, tata letak HP dan desktop, dan keadaan bersama.

## Langkah

1. **Masuk (U1) dan akun (U2).** `/masuk`: nomor HP (`inputmode="tel"`) + kata sandi → `login` → `getMe`, lalu arahkan ke layar awal per peran: pengurus `/dasbor`, ICS `/dasbor/rekap`, petugas `/sensus`, admin `/dasbor/peragaan` bila `demo_mode` (selain itu `/dasbor/perangkat`). Rute mengikuti `docs/00`, `docs/01` (proyektor membuka `/dasbor`, rekap cetak `/dasbor/rekap?bulan=`) dan W01: semua layar pengurus/ICS/admin di bawah `/dasbor/…` (mis. `/dasbor/peringatan`, `/dasbor/peringatan/[id]`, `/dasbor/grafik`), sensus di `/sensus`. Keluar lewat `logout`. 401 dari API mana pun → kembali ke `/masuk` dengan pesan netral.
2. **Peta peran → navigasi** di satu berkas (mis. `src/lib/nav.ts`), diturunkan dari matriks D04 Bagian 3:
   - Pengurus: Beranda · Peringatan · Grafik · Rekap (+ desktop: Pesan · Pengaturan)
   - ICS: Rekap · Peringatan · Grafik (+ desktop: Pesan · Riwayat sensus)
   - Petugas: Beranda · Sensus · Peringatan
   - Admin: Peragaan · Perangkat · Peringatan · Lainnya (desktop: daftar lengkap D04)
   Tes unit: tiap peran hanya mendapat tujuan yang operasinya mengizinkan peran itu di `x-roles`.
3. **Tata letak responsif** (Tailwind, mobile-first): <640 px dan 640–1023 px = tab bawah (ikon + label, target ≥48 px); ≥1024 px (`lg:`) = navigasi samping kiri berlabel, nama + peran pengguna di bawahnya. Tanpa hamburger. Halaman yang belum dibangun berisi judul + "Belum tersedia" (netral), bukan tautan mati ke data palsu.
4. **Keadaan bersama** (D04 Bagian 4.0) sebagai komponen: kerangka memuat tanpa animasi berkedip; "Diperbarui HH.MM" dari `server_time`; pita netral luring "Tidak tersambung. Data terakhir HH.MM." dengan data lama tetap tampil; chip netral PERAGAAN bila `demo_mode` (ukuran `badge`; di Mode panggung 23 px/700, bukan 30, karena chip mode bukan status); keadaan kosong. Kepala hanya memuat logo, nama koperasi, "Diperbarui", dan chip PERAGAAN: tidak pernah lencana Kuning/Merah.
5. **Polling.** Satu hook `useOverview` (TanStack Query, 3 detik, K34), dipakai bersama oleh semua halaman. Jangan menambah polling untuk endpoint lain (K43); halaman lain memuat ulang saat data `overview` yang relevan berubah.
6. **Mode panggung (P1, boleh dikerjakan bila sisa waktu tiket cukup).** Tombol "Mode panggung" di navigasi samping, disimpan di `localStorage`, menyetel `data-stage` di `<html>`. CSS: navigasi samping disembunyikan, tipe memakai token `stage-*` dari `DESIGN.md` (×1,25, minimum 18 px, judul/angka/lencana ≥30 px); ikuti "Aturan Mode panggung untuk Agent 2" di NOTES D06. Isi Beranda panggung (3 zona + pita) adalah W03+; di sini cukup rangka, token, dan sakelarnya. Bila tidak dikerjakan, tulis di laporan.
7. **MSW:** handler `login`/`getMe`/`logout` dengan empat akun contoh (satu per peran). Kontrak hanya punya contoh `MeManager`; tiga akun lain dibentuk dari `MeManager` dengan `name` dan `role` dari `fixtures/demo/cooperative.json` `users[]` (Admin Tarupala, Petugas ICS Contoh, Petugas Lapangan Contoh). Bentuknya tetap divalidasi terhadap skema `Me`. Untuk `field_officer`, handler `getOverview` dan `getAlert` mengembalikan larik pesan kosong (K46).
8. **Tes:** Vitest + Testing Library: alur masuk → layar awal per peran (4 kasus); navigasi per peran; komponen luring; untuk petugas, teks pesan tidak pernah dirender. Satu tes tata letak: di lebar 360 ada tab bawah, di 1280 ada navigasi samping (via `matchMedia` tiruan atau Playwright bila sudah terpasang).

## Definition of done

- [ ] `pnpm lint && pnpm typecheck && pnpm test` lolos.
- [ ] `pnpm dev` dengan MSW: masuk sebagai tiap peran sampai ke layar awal yang benar, dengan navigasi yang benar di 360 px dan 1280 px (sertakan 8 tangkapan layar atau deskripsi singkat di laporan).
- [ ] Tidak ada polling selain `getOverview`.
- [ ] Tidak ada warna kuning/merah selain status peringatan; `pnpm check:colors` lolos (tidak ada warna di luar `DESIGN.md`).
- [ ] Laporan menyebut status Mode panggung (dikerjakan atau ditunda) dan asumsi yang diambil.

## Bukan bagian tiket ini

Isi layar Beranda, Peringatan, Grafik, Rekap, Sensus (tiket W03+), PWA.
