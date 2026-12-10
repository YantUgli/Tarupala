# W05 — Sensus per langkah (L-C1–L-C5) dan penyesuaian kontrak 1.0.3

**Jalur:** web · **Menulis di:** `apps/web/` · **Prioritas:** P0. Antrean luring di HP (IndexedDB, PWA) adalah P1: **bukan** tiket ini.
**Mulai setelah:** W04 dan kontrak 1.0.3 (K48), keduanya di `main`.
**Baca dulu:** `apps/web/CLAUDE.md`; catatan "tiket web berikutnya (langkah 0, dari K48)" di `docs/tickets/README.md`; `design/D04-peta-layar.md` 4.0, **L-C1–L-C4**, **L-C5**, L-B2; `DESIGN.md` Do/Don't; `docs/01-arsitektur.md` §3b; kontrak `listBlocks`, `submitCensusSurvey` (201/200, 409 `census_id_conflict`, 422), contoh `BlockB3`, `CensusSurveyDemo`; isi W01 `src/lib/census.ts` dan `src/components/census/census-form.tsx`.
**Acuan gambar:** `design/exports/v3/4-sensus-pilih-blok.png`, `5-sensus-hitung-pokok.png`, `6-sensus-periksa-kirim.png`, `7-sensus-tersimpan-di-hp.png` (tata letak saja; warna dari token palet B).

## Tujuan

Langkah 3 peragaan: presenter (akun admin, HP) atau petugas mengisi sensus blok B3 per langkah, dan isiannya terkirim dengan aman. Ditambah penyesuaian web terhadap kontrak 1.0.3.

## Langkah

0. **Kontrak 1.0.3 (K48).** `pnpm gen:api`. Ganti empat tes W04 yang mengharapkan 404 untuk `a…0002`/`a…0003` dengan tes bahwa rincian Merah sensus (`AlertDetailCensusRed`: "6,0 pokok terserang per ha", batas 5, tanpa label simulasi) dan Kuning gambut (`AlertDetailPeatYellow`: "37 cm di bawah permukaan", batas 40, bacaan 36 dan 37) tampil benar, dan desktop membuka Merah lebih dulu lengkap dengan rinciannya. Keadaan "Rincian peringatan ini belum tersedia." tetap ada untuk id lain yang 404. `pnpm check:api` harus kembali hijau.
1. **Alur per langkah** di `/sensus/isi` (menggantikan formulir polos W01, skema Zod dan `buildCensusPayload` W01 tetap dipakai): (1) pilih blok dari `listBlocks` (kode, nama, luas) + tanggal sensus (bawaan hari ini di zona koperasi); (2) pokok diamati dan pokok terserang; (3) luas diamati (ha), pelepah diamati dan pelepah rusak; (4) periksa dan kirim. Satu pertanyaan per langkah, penanda "2 dari 4", penghitung −/+ dengan target sentuh ≥48 px plus papan ketik angka (`inputmode="numeric"`/`"decimal"`), tombol Kembali/Lanjut. Validasi antar-isian (terserang ≤ diamati, pelepah rusak ≤ pelepah diamati) tampil di langkah yang bersangkutan dengan kata-kata biasa.
2. **Langkah periksa.** Ringkasan semua isian + hasil hitung netral "6,0 pokok terserang per ha" (dan persentase pelepah rusak bila pelepah diamati > 0), dihitung dengan rumus 03 di klien hanya untuk pratinjau. **Batas 5 tidak ditampilkan** (petugas tidak boleh membaca `getSettings`, D04). Tanpa warna kuning/merah.
3. **Kirim (L-C5, P0).** `id` UUID dibuat sekali per isian (W01) dan tetap sama saat kirim ulang. Hasil: 201 atau 200 → layar "Terkirim HH.MM" dengan "6,0 pokok terserang per ha" dari respons, tombol "Isi blok lain" (isian baru, UUID baru) dan "Kembali ke beranda". Galat jaringan → layar netral "Belum terkirim. Isian masih ada di layar ini." + "Coba kirim sekarang" dengan `id` yang sama (bukan antrean IndexedDB; itu P1). 409 `census_id_conflict` → pesan netral dan mulai isian baru. 422 → kembali ke langkah yang salah dengan `errors[]` di bawah kolomnya. 401 → `/masuk` seperti W02 (isian di layar boleh hilang di P0; sebutkan di laporan).
4. **Sesudah terkirim:** batalkan cache `overview` agar Merah (dari backend) segera tampil di Beranda tanpa menunggu polling berikutnya. Jangan menambah polling.
5. **Desktop.** Langkah yang sama, kartu ±560 px di tengah (D04). Tidak digabung menjadi satu formulir panjang.
6. **MSW.** `submitCensusSurvey` membalas `CensusSurveyDemo` (201), dan 200 untuk `id` yang sama kedua kalinya; 422 dari validasi server tiruan bila `palms_attacked > palms_observed` dikirim melewati klien (untuk menguji tampilan `errors[]`). Tetap dari contoh kontrak, bukan salin tangan.
7. **Tes:** alur 4 langkah untuk isian `CensusSurveyDemo` (B3, 136/6, 1 ha, pelepah 0/0) sampai "Terkirim" dengan "6,0 pokok terserang per ha"; validasi antar-isian per langkah; batas 5 tidak pernah dirender; kirim ulang memakai `id` yang sama; galat jaringan → "Belum terkirim" lalu berhasil; 409 dan 422; cache overview dibatalkan sesudah kirim; target sentuh ≥48 px pada penghitung; kuning/merah tidak muncul di alur sensus.

## Definition of done

- [ ] `cd apps/web && pnpm lint && pnpm typecheck && pnpm test && pnpm check:api && pnpm check:colors` lolos (`check:api` kembali hijau).
- [ ] `pnpm dev` (MSW): tangkapan layar atau deskripsi keempat langkah + "Terkirim" di 360 px (akun petugas dan admin), dan satu langkah di 1280 px.
- [ ] Bila stack backend tersedia (`just dev` + `just reset-demo`): kirim isian B3 dari web lewat Caddy dan tunjukkan isiannya tersimpan (`listCensusSurveys` atau kueri). Endpoint sensus backend baru ada di A06; bila belum ada, sebutkan dan andalkan MSW.
- [ ] Tidak ada polling selain `getOverview`.
- [ ] `docker compose build web` sukses, `grep` data tiruan di image → 0, lalu `docker image prune -f`.
- [ ] `just check-spec` lolos; `git status --short` hanya `apps/web/` (+ usulan di `docs/proposals/` bila ada).

## Bukan bagian tiket ini

Antrean luring IndexedDB dan PWA (P1), riwayat sensus L-C6 (P1), catat tindakan L-A4 (P1), backend.
