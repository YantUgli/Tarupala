# W07 — Grafik kumbang, Pesan, Pengaturan (baca), Blok & titik (baca)

**Jalur:** web · **Menulis di:** `apps/web/` · **Prioritas:** P0 (L-G1, L-N1, L-S1 baca, L-D3 baca).
**Mulai setelah:** W06 dan A08 di `main` (sudah). Uji papan F01 langkah 8 lolos 13 Des, jadi stack sungguhan siap dipakai untuk uji.
**Baca dulu:** `apps/web/CLAUDE.md`; `design/D04-peta-layar.md` **L-G1**, **L-N1**, **L-S1**, **L-D3** (bagian L-D2/L-D3/L-D4), tabel peran di baris 86–100, RR4/RR7/RR8; `DESIGN.md` Do/Don't; kontrak `getCatchWeeklySeries`, `listNotifications`, `getSettings`, `listBlocks`, `listMonitoringPoints` (contoh `NotificationCatchYellow`, `SettingsDemo`, `BlockB3`, `MonitoringPointS1`, `MonthlyReportDemo.catch_weekly`); `apps/web/src/lib/nav.ts` (peran per tujuan sudah ada).
**Acuan gambar:** `design/exports/v3/10-grafik-kumbang.png` (HP), `15-proyektor-grafik.png` (panggung). L-N1, L-S1, L-D3 tanpa mockup: ikuti spesifikasi D04.

## Tujuan

Keempat tujuan ini sudah ada di navigasi, tetapi layarnya masih `NotYet`. Penonton dan penguji yang mengetuk menu itu sekarang melihat halaman kosong. Setelah tiket ini, **semua layar P0 di D04 terisi dari API sungguhan**, dan tidak ada lagi tautan dari menu ke halaman kosong.

## Langkah

1. **Grafik kumbang (L-G1)** di `/dasbor/grafik`, semua peran (petugas lewat tautan dari Beranda, D03b).
   - Data `getCatchWeeklySeries?weeks=9`. Sekali muat, lalu muat ulang hanya saat `overview.catch.avg_per_trap` berubah (K34, K43). **Jangan** menambah polling.
   - (a) Angka minggu ini + batas, grafik batang rata-rata dengan garis batas putus-putus, label langsung pada puncak dan minggu ini, lencana SIMULASI pada data simulasi. (b) Ketuk batang → angka minggu itu; daftar per perangkap minggu ini. (c) Tombol teks "Lihat sebagai tabel" (aksesibilitas): tabel minggu × sentinel.
   - **HP:** ikuti `10-grafik-kumbang.png`. **Desktop (≥1024):** grafik rata-rata lebar di atas, 4 grafik kecil per sentinel **dengan sumbu sama** (S1 fisik, S2–S4 SIMULASI), lalu tabel minggu × sentinel.
   - **Mode panggung:** ikuti `15-proyektor-grafik.png`, ditambah tabel per sentinel minggu ini di kanan (S1 13, S2 9, S3 10, S4 9 → rata-rata 10,3) supaya alasan K16 terlihat. Ukuran panggung: huruf ≥18 px, judul/angka/lencana ≥30 px, **label "simulasi" di bawah batang 18 px** dengan kelas sendiri, bukan `text-badge` (catatan W03 di README tiket).
   - Warna batang di atas batas **tidak** Kuning/Merah. Penanda `above_threshold` bergaya netral (aturan tetap 3). Kuning hanya untuk lencana peringatan yang sudah ada.
   - Baris Hujan dan Air gambut di Beranda tetap tidak bisa diketuk (L-G2 adalah P1; jangan menautkan ke layar kosong).
2. **Pesan WhatsApp (L-N1)** di `/dasbor/pesan`, pengurus, ICS, admin (petugas tidak, K46; `nav.ts` sudah `OFFICE`).
   - Data `listNotifications` dengan `limit` + `before` ("Muat lebih banyak"), saringan `status`. Muat ulang saat `overview.latest_notifications` berubah; tanpa polling sendiri.
   - (a) Teks pesan (`rendered_text`) utuh, apa adanya (teksnya berasal dari `whatsapp/templates.py`; jangan diubah di web, termasuk kata "ambang" di dalamnya), penerima + peran ("Pengurus Contoh · Pengurus", dari `recipient.name` dan `recipient.role_label`), status dalam kata: "Terkirim 09.12", "Menunggu dikirim", "Gagal dikirim, dicoba 3×". Bila `channel: preview`, tulis "pratinjau, tidak lewat WhatsApp". (b) `error` dalam kalimat biasa, jumlah percobaan, tautan ke peringatannya (`alert_id`). (c) Tabel + saringan status (desktop).
   - **HP:** daftar gelembung sederhana, **bukan tiruan antarmuka WhatsApp** (tanpa hijau WA, tanpa centang biru), supaya tidak dikira tangkapan layar pesan asli. **Desktop:** tabel di kiri, teks utuh di kanan (daftar–rincian). Panggung: tidak ada layar khusus (cukup panel "Pesan terakhir" di Beranda).
   - Status `failed` memakai ikon + kata, gaya **netral** (prinsip 6), bukan Merah.
3. **Pengaturan, baca saja (L-S1)** di `/dasbor/pengaturan`, pengurus dan admin.
   - Data `getSettings`. (a) Tiga batas utama dalam kalimat biasa: "Kuning bila rata-rata tangkapan lebih dari 10 ekor per perangkap per minggu", batas sensus (pokok terserang 5/ha, pelepah 5%), gambut (40 cm, margin 5 cm, 2 bacaan berturut-turut). (b) Parameter lain sebagai baris label–nilai: tren naik (2 minggu, naik ≥50%, rata-rata min. 5), jeda sensus 30 hari, feromon 8 minggu (pengingat 7 hari sebelumnya), offline 2× interval min. 30 detik, mode peragaan (Nyala/Mati sebagai kata), interval kirim efektif.
   - Pakai kata "batas", bukan "ambang" (D03). Tombol "Ubah" dan sakelar `demo_mode` **tidak** dibuat (P1). Bila perlu, satu kalimat netral: "Mengubah batas belum tersedia di versi ini."
   - Angka diformat Indonesia (koma desimal, `fmt` yang sudah ada).
4. **Blok & titik pantau, baca saja (L-D3)** di `/dasbor/blok`, admin.
   - Data `listBlocks` + `listMonitoringPoints`. Per blok: kode, nama, luas (ha), jenis lahan dalam kata (`peat` → "Gambut"), tanggal tanam (`planting_date`), **masa rawan sebagai teks netral** ("Masa rawan bulan ke-15, sampai 15 Apr 2027"; bukan Kuning), lalu titik pantau di blok itu: kode, jenis (Kumbang/Hujan/Gambut), sumber sekarang dalam kata ("Papan TRP-D01" / "Simulasi TRP-SIM-02" + lencana SIMULASI), offline dalam kata bila tidak ada pemetaan aktif.
   - **HP:** daftar kartu per blok. **Desktop:** tabel + panel rincian (RR7). Tombol tambah/ubah tidak dibuat (P1).
   - **MSW:** handler `listBlocks` sekarang hanya B3 (kontrak hanya punya `BlockB3`). Tambahkan B4–B6 sebagai data tiruan **di handler saja** agar daftar tidak menyesatkan saat `NEXT_PUBLIC_API_MOCKING=enabled`; bentuknya harus lolos tipe hasil generate. Jangan ubah `contracts/`.
5. **Rapikan sisa catatan kurasi** (kecil, kerjakan bila tidak mengganggu langkah 1–4):
   - Di 360 px nama koperasi di kepala terpotong ("KUD Percontoha…") karena chip PERAGAAN + tombol Akun. Usahakan nama terbaca utuh (mis. dua baris atau chip dipindah); bila tidak bisa tanpa mengubah desain, tulis usulan di laporan.
6. **Tes:**
   - Grafik: angka `MonthlyReportDemo.catch_weekly` (rata-rata 5,5 · 12,5 · 10,3; S1 6 · 17 · 13), garis batas 10, lencana SIMULASI pada S2–S4, "Lihat sebagai tabel" menampilkan tabel, muat ulang saat `avg_per_trap` berubah dan **tidak** saat tidak berubah, kelas panggung 18 px untuk label simulasi.
   - Pesan: status dalam kata untuk kelima status, label pratinjau, `failed` netral, petugas tidak bisa membuka (diarahkan), "Muat lebih banyak" memakai `before`.
   - Pengaturan: kalimat tiga batas dari `SettingsDemo`, ICS dan petugas tidak bisa membuka.
   - Blok: masa rawan sebagai teks netral, sumber titik dalam kata, hanya admin.
   - Tidak ada Kuning/Merah di keempat layar selain lencana peringatan yang sudah ada (`pnpm check:colors`).

## Definition of done

- [ ] `cd apps/web && pnpm lint && pnpm typecheck && pnpm test && pnpm check:api && pnpm check:colors` lolos. Tempel keluarannya.
- [ ] Tidak ada lagi `NotYet` untuk L-G1, L-N1, L-S1, L-D3 (`grep -rn NotYet apps/web/src/app` hanya menyisakan Kesehatan dan Riwayat sensus, keduanya P1).
- [ ] **Uji stack sungguhan** (`just demo`, `just seed` bila DB kosong, `just reset-demo`, di `http://localhost`):
  - Sebagai pengurus `+6281200000002` / `pengurus-peragaan`: buka Grafik, lalu dari HP admin tekan "+1 tangkapan" S1 sampai Kuning → grafik minggu ini naik tanpa muat ulang manual; Pesan menampilkan pesan Kuning dengan label pratinjau; Pengaturan menampilkan tiga batas.
  - Sebagai admin `+6281200000001` / `admin-peragaan`: Blok & titik menampilkan B3–B6, S1 bersumber "Papan TRP-D01", S2–S4 SIMULASI; pindah S1 ke simulasi di panel peragaan → Blok & titik ikut berubah setelah dibuka ulang.
  - Mode panggung di Grafik terbaca dari jarak (tangkapan layar 1280 px panggung).
  - Sertakan tangkapan layar 360 px dan 1280 px untuk keempat layar.
- [ ] `docker compose build web` sukses; data tiruan dan `mockServiceWorker.js` tetap tidak ada di image; lalu `docker image prune -f`.
- [ ] `just check-spec` lolos; `git status --short` hanya `apps/web/` (+ usulan di `docs/proposals/` bila ada).

## Bukan bagian tiket ini

Grafik hujan dan gambut (L-G2, P1); mengubah pengaturan, blok, titik, perangkat (P1); Penerima dan Pengguna (L-S2/L-S3, P1); Kesehatan sistem (L-D4, P1); Riwayat sensus (L-C6, P1); PWA; backend; `docs/07` (catatan presenter soal label simulasi S1 setelah titik dikembalikan ke papan ditulis Bryant).
