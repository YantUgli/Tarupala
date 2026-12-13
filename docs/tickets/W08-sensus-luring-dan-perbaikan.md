# W08 — Sensus luring (antrean di HP) dan dua perbaikan kurasi W07

**Jalur:** web · **Menulis di:** `apps/web/` · **Prioritas:** P1 (L-C5 antrean, K7) + perbaikan kecil.
**Mulai setelah:** W07 di `main` (sudah). Boleh berjalan bersamaan dengan gladi teknis 1, tetapi P1 baru dianggap selesai setelah gladi P0 lulus (docs/00 §2a). **Alur sensus P0 yang sekarang tidak boleh rusak**: bila ragu, pertahankan perilaku W05.
**Baca dulu:** `apps/web/CLAUDE.md`; `docs/00` **K7** (sensus luring versi ringan: antrean di HP, tanpa penanganan konflik), K24, K25, K30; `design/D04-peta-layar.md` **L-C1–L-C5** (baris 238–256) dan baris 126 (sesi habis: isian belum terkirim tetap tersimpan); acuan `design/exports/v3/7-sensus-tersimpan-di-hp.png`; kontrak `submitCensusSurvey` (idempoten berdasarkan `id` dari HP; perilaku 200/201/409); "Catatan untuk W08+ (dari kurasi W07)" di `docs/tickets/README.md`. Kode: `src/components/census/census-steps.tsx`, `src/lib/uuid.ts`, Beranda petugas (`/sensus`), `src/components/charts/charts-screen.tsx`, `src/components/blocks/blocks-screen.tsx`.

## Tujuan

Petugas lapangan sering tanpa sinyal di kebun. Isian sensus yang gagal dikirim **tidak boleh hilang**: tersimpan di HP, terlihat sebagai "Tersimpan di HP, belum terkirim", dan terkirim sendiri begitu ada sambungan, tanpa pernah menjadi dua isian di server.

## Batasan penting: peragaan memakai HTTP biasa

Di peragaan HP membuka `http://<IP laptop>` lewat hotspot (K25). Itu **bukan secure context**, jadi service worker dan instalasi PWA **tidak tersedia** di sana (hanya di `localhost` atau HTTPS/VPS). Karena itu:

- **Inti tiket ini adalah antrean IndexedDB**, yang bekerja di HTTP biasa. Antrean harus berfungsi tanpa service worker.
- Service worker (Serwist, docs/00 §4) untuk membuka aplikasi tanpa sinyal adalah **tambahan**: aktif hanya di secure context, dan ketiadaannya tidak boleh menimbulkan galat atau peringatan di layar. Bila Serwist tidak cocok dengan versi Next.js di repo (cek dulu; Next 16 memakai Turbopack secara bawaan), **lewati service worker**, catat alasannya di laporan, dan jangan menambah dependensi besar lain sebagai gantinya.
- Fitur yang hanya ada di secure context (`crypto.randomUUID`, `navigator.storage.persist`, Background Sync) tidak boleh menjadi syarat. `uuidv4` di `src/lib/uuid.ts` sudah aman untuk HTTP.

## Langkah

1. **Antrean IndexedDB** (`src/lib/census-queue.ts` atau setara):
   - Simpan isian **lengkap** beserta `id` survei yang sudah dibuat sekali per isian (W05), `cooperative_id`, dan waktu simpan. Pakai pembungkus kecil (mis. `idb`, ±1 kB) atau IndexedDB langsung; tulis alasannya di laporan.
   - Isian masuk antrean bila kiriman gagal karena **jaringan** (fetch gagal/timeout) atau **5xx**. Galat 4xx selain 401 (mis. 422) **tidak** diantrekan: tampilkan seperti sekarang supaya petugas bisa memperbaikinya.
   - **401 (sesi habis):** isian tetap di antrean (D04 baris 126), petugas diarahkan ke Masuk dengan pesan netral, dan setelah masuk antrean dikirim lagi.
   - **409 / bentrok:** perilaku W05 dipertahankan, lalu isian dikeluarkan dari antrean (K7: tanpa penanganan konflik).
   - 200 atau 201 → keluarkan dari antrean. Kiriman ulang selalu memakai `id` yang sama, sehingga server membalas 200 dan tidak membuat isian kedua.
2. **Kirim ulang otomatis**, tanpa polling baru yang berat:
   - Saat aplikasi dibuka, saat event `online`, saat tab kembali terlihat (`visibilitychange`), dan lewat tombol "Coba kirim sekarang".
   - Satu proses kirim pada satu waktu (kunci sederhana di memori), berurutan dari yang paling lama.
   - Opsional: coba lagi berkala dengan jeda yang makin panjang (mis. 15 s → 5 menit) **hanya selama antrean tidak kosong**. Tulis alasannya bila dipakai (K34 membatasi polling).
3. **Tampilan (L-C5, netral, bukan Kuning):**
   - Layar hasil setelah kirim gagal: "Tersimpan di HP, belum terkirim" (v3 layar 7), tombol "Coba kirim sekarang", "Isi blok lain", "Kembali ke beranda".
   - **Beranda petugas** (`/sensus`): bila antrean tidak kosong, satu kartu netral "2 isian belum terkirim" dengan daftar (blok, tanggal isian, disimpan jam berapa) dan tombol "Coba kirim sekarang". Saat semua sudah terkirim, kartu hilang dan muncul pemberitahuan singkat "Terkirim 09.14".
   - Isian di antrean **tidak** dihitung sebagai sensus yang sudah masuk; Merah sensus hanya muncul setelah server menerima isian (04).
   - Peringatan sebelum keluar akun bila antrean tidak kosong ("Ada 2 isian yang belum terkirim. Bila keluar, isian tetap tersimpan di HP ini."). Antrean **tidak** dihapus saat keluar; antrean milik HP, bukan milik sesi. Tapi kirim hanya bila pengguna yang masuk berasal dari koperasi yang sama dengan isian.
4. **Service worker (tambahan, lihat batasan):** bila dipakai, hanya menyimpan cangkang aplikasi `/sensus` dan aset statis. **Jangan** menyimpan respons `/api` di cache (data harus segar, sesi cookie). Hanya didaftarkan di produksi dan di secure context. Tidak boleh mengganggu MSW saat `NEXT_PUBLIC_API_MOCKING=enabled`.
5. **Perbaikan kurasi W07:**
   - Grafik: bila semua perangkap offline (`overview.offline_points` memuat semua sentinel dan rata-rata `null`), tulis "Belum ada rata-rata: semua perangkap offline", bukan "tidak ada data". Berlaku juga untuk panel panggung.
   - Blok & titik: titik yang dipetakan ke perangkat offline atau belum pernah mengirim diberi kata "offline" / "belum pernah mengirim" (netral), sama seperti layar Perangkat. Pakai definisi offline dari `listDevices` (`is_offline`, `last_seen_at`); jangan menghitung sendiri.
6. **Tes** (Vitest + fake-indexeddb atau tiruan setara):
   - Gagal jaringan → masuk antrean; 5xx → masuk antrean; 422 → tidak; 401 → tetap di antrean dan diarahkan ke Masuk; 409 → keluar dari antrean dengan pesan W05.
   - Kirim ulang memakai `id` yang sama (periksa badan permintaan); dua pemicu bersamaan (`online` + tombol) hanya mengirim sekali.
   - Kartu Beranda petugas muncul dengan jumlah benar dan hilang setelah terkirim.
   - Tanpa `serviceWorker` di `navigator` (HTTP biasa) aplikasi tetap jalan tanpa galat.
   - Perbaikan W07: kalimat "semua perangkap offline"; kata offline di Blok & titik.
   - Tidak ada Kuning/Merah di layar antrean (`pnpm check:colors`).

## Definition of done

- [ ] `cd apps/web && pnpm lint && pnpm typecheck && pnpm test && pnpm check:api && pnpm check:colors` lolos. Tempel keluarannya.
- [ ] **Uji stack sungguhan** (`just demo`, `just seed` bila DB kosong, `just reset-demo`; petugas `+6281200000004`):
  - Buka `/sensus/isi` dari **HP sungguhan lewat `http://<IP Wi-Fi Windows>`** (bukan `localhost`), atau dari Chrome DevTools dengan jaringan *Offline* bila HP tidak tersedia; tulis mana yang dipakai.
  - Isi sensus B3 saat luring → "Tersimpan di HP, belum terkirim"; muat ulang halaman → isian masih ada; nyalakan jaringan → terkirim sendiri, Merah sensus muncul di Beranda pengurus, dan **hanya satu** isian di server. `listCensusSurveys` belum dibuat di api (P1), jadi cek lewat DB: `docker compose exec db psql -U tarupala -d tarupala -c "select id, surveyed_at from census_surveys order by created_at desc limit 3"` (sesuaikan nama pengguna/DB dengan `.env`).
  - Matikan stack api sebentar (`docker compose stop api`) lalu kirim → masuk antrean; nyalakan lagi → terkirim.
  - Tangkapan layar 360 px: layar tersimpan, kartu Beranda petugas, dan Grafik "semua perangkap offline".
- [ ] `docker compose build web` sukses; data tiruan dan `mockServiceWorker.js` tetap tidak ada di image; lalu `docker image prune -f`.
- [ ] `.bayen/tech-map.md` diperbarui (IndexedDB/antrean, service worker bila dipakai).
- [ ] `just check-spec` lolos; `git status --short` hanya `apps/web/` (+ usulan di `docs/proposals/` bila ada).

## Bukan bagian tiket ini

Riwayat sensus (L-C6, P1); penanganan konflik isian (K7); tombol "Unduh PDF" rekap (setelah A09); grafik hujan dan gambut (L-G2); backend; HTTPS untuk peragaan.
