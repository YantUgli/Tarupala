# D06 — Tiga layar desktop dan Mode panggung

**Jalur:** design · **Alat:** server MCP `figcraft` · **Menulis hanya di:** `design/`
**Mulai setelah:** D05 selesai dan disetujui (butuh token palet B).
**Baca dulu:** `design/CLAUDE.md`, `docs/proposals/2026-12-10-d04-keputusan-tampilan.md`, `design/D04-peta-layar.md` kartu B1, A1, A2 dan Bagian 5, `design/NOTES.md` D05, contoh `OverviewDemo`, `AlertSummaryCatchYellow`, `AlertDetailCatchYellow` di `contracts/openapi.yaml`.

## Tujuan

Membuktikan aturan K43 ("isi sama, disusun ulang") pada tiga layar yang dilihat di peragaan, sehingga Agent 2 punya acuan untuk tata letak desktop dan Mode panggung. Sesuai K42, **hanya tiga layar ini** yang dimockup; layar lain cukup memakai kartu D04.

## Langkah

1. Buat `design/desktop-v4.figcraft`. Pakai token dari `design/tarupala-tokens-v3.figcraft`; komponen HP v3 (kartu peringatan, lencana, bilah bawah) dipakai ulang sebagai instance bila memungkinkan.
2. **Layar 1 — Beranda desktop (1280×800), peran pengurus.** Sesuai kartu B1 D04: navigasi samping kiri berlabel; kiri ±2/3 "N hal perlu dicek" + "Keadaan kebun" (3 ubin modul, grafik batang kecil 9 minggu di ubin Kumbang, skala lurus 0–50 cm di ubin Gambut); kanan ±1/3 "Pesan terakhir" (label "pratinjau, tidak lewat WhatsApp") + tabel "Titik pantau" 6 baris. Semua dalam satu layar tanpa gulir.
3. **Layar 2 — Peringatan desktop (1280×800).** Pola daftar–rincian: daftar ±40% kiri (kolom status dan jumlah pemicu), rincian `AlertDetailCatchYellow` ±60% kanan dengan semua lipatan terbuka ("Angka per perangkap" sebagai tabel, "Pesan yang dikirim" teks utuh, "Tindakan yang dicatat"). Formulir tutup (P1) di bawah rincian, digambar sebagai varian.
4. **Layar 3 — Beranda Mode panggung (1366×768).** Sesuai kartu B1 D04 bagian Panggung: tanpa navigasi samping, kepala hijau daun (logo, nama koperasi, "Diperbarui 09.20", lencana PERAGAAN, pola sentinel di pita kepala), tiga zona (Perlu dicek · Kumbang minggu ini 10,3 / batas 10 + 4 batang S1–S4 · Pesan terakhir), pita bawah air gambut + hujan. Huruf ≥18 px; judul, angka, lencana ≥30 px. Tanpa gulir. Gambar juga varian lencana netral "BARU".
5. Untuk tiap layar: `screenshot` → periksa terhadap aturan di `design/CLAUDE.md`, K43–K46, dan Bagian 5d D04 → perbaiki → jalankan `design.audit` → `export` PNG skala 2 ke `design/exports/v4/` → `save_file`.
6. Bagian **D06** di `design/NOTES.md`: keputusan tata letak + alasannya (rujuk RR-ID dari D04), ukuran kolom/panel dalam px dan Tailwind (`lg:` grid), aturan Mode panggung untuk Agent 2, pertanyaan terbuka.

## Definition of done

- [ ] `design/desktop-v4.figcraft` berisi tiga layar; PNG `design/exports/v4/1-beranda-desktop.png`, `2-peringatan-desktop.png`, `3-panggung-beranda.png`.
- [ ] Angka persis dari contoh kontrak (10,3 / batas 10; S1 13, S2 9, S3 10, S4 9; G1 37 cm; H1 1,0 mm); S2–S4 berlabel SIMULASI di setiap tempat.
- [ ] Tidak ada data atau fungsi di layar desktop yang tidak bisa dicapai di layar HP v3 (bila ada, tulis di NOTES sebagai catatan untuk layar HP).
- [ ] Layar 3: ukuran huruf terkecil ≥18 px (diperiksa dengan `inspect_document`), muat 1366×768 tanpa gulir.
- [ ] Kuning/Merah hanya pada lencana dan tepi kartu peringatan; `above_threshold`, offline, simulasi, status pesan netral.
- [ ] `git status` hanya menunjukkan perubahan di `design/`.

## Bukan bagian tiket ini

Layar desktop lain (Grafik, Rekap, admin), tablet, kode `apps/web`, logo vektor.
