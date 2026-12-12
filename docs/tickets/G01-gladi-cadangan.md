# G01 — Gladi mode cadangan (tanpa papan fisik)

**Jalur:** api (alat) · **Menulis di:** `scripts/gladi/`, resep `gladi-cadangan` di `justfile` · **Prioritas:** P0 (kriteria gladi no. 2, 00 §2b)
**Mulai setelah:** W06, A06, S01 di `main`. Papan `TRP-D01` **sengaja tidak dinyalakan** (barang fisik ditahan). Jangan menunggu papan.
**Baca dulu:** `docs/07-skenario-peragaan.md` (seluruhnya, terutama §4 dan §6); `docs/01-arsitektur.md` §3f, §5d (input tiruan, pindah sumber); `docs/04` §3b, §3c, §4.1, §4.3, §4.4; `docs/00` K9, K28, K29, K37, K45, K48; kontrak: `setMonitoringPointSource`, `injectDemoReading`, `submitCensusSurvey`, `getOverview`, `getMonthlyReportData`, `resetDemo`; `justfile` (resep `reset-demo`, `status`). Tidak perlu membaca `design/`, `firmware/`, atau isi rinci `apps/web`.

## Tujuan

Membuktikan bahwa 6 langkah peragaan bisa selesai **hanya lewat mode cadangan**: S1, H1, dan G1 dipindah ke `TRP-SIM-01` lalu diisi input tiruan. Hasilnya tercatat **dua kali berturut-turut tanpa gagal**, dan semua angka di layar sama dengan yang dijanjikan skenario 07. Selain itu tiket ini menghasilkan daftar periksa untuk gladi manual oleh kelompok di browser.

## Langkah

1. **Skrip gladi** `scripts/gladi/gladi_cadangan.py` (Python 3.12, hanya pustaka standar: `urllib`, `http.cookiejar`, `json`, `time`). Skrip hanya memanggil API lewat Caddy (`http://localhost/api/v1`, bisa diganti lewat `--base-url`), persis seperti tombol di web. Tidak boleh ada akses langsung ke DB.
2. **Urutan dalam skrip** (setiap langkah mencetak `OK`/`GAGAL`, nilai yang dilihat, dan lama langkah):
   - **Persiapan:** masuk sebagai admin (`+6281200000001`), panggil `resetDemo`, tunggu sampai S2–S4 online (`listDevices`, maks. 30 detik), lalu pindahkan **S1, H1, G1** ke `TRP-SIM-01` (`setMonitoringPointSource`).
   - **Langkah 1 (baseline):** `getOverview` sebagai pengurus (`+6281200000002`). S1 = 0 dan berlabel simulasi, S2/S3/S4 = 9/10/9, tidak ada `catch_yellow` terbuka minggu ini.
   - **Langkah 2 (kumbang):** 13× `injectDemoReading` "+1 tangkapan" untuk S1. Hasil yang diharapkan: tepat satu Kuning tangkapan, `avg_per_trap` 10.25, `top_point` S1, `involves_simulated = true`, dan satu pesan di `latest_notifications` dengan teks yang memuat `sumber` simulasi (K9).
   - **Langkah 3 (sensus):** masuk sebagai petugas (`+6281200000004`, kata sandi dari fixture), lalu kirim isian B3 sesuai 07 §4 Langkah 3. Hasil yang diharapkan: Merah sensus `6,0 pokok terserang per ha`, tanpa label simulasi.
   - **Langkah 4 (hujan):** 5× input tiruan pulsa hujan untuk H1. H1 naik +1,0 mm dan tidak ada peringatan baru.
   - **Langkah 5 (gambut):** input tiruan G1 36 lalu 37 cm memunculkan Kuning gambut berlabel simulasi. Opsional (`--naik-merah`): 42 dan 42 menaikkannya ke Merah dengan pesan baru.
   - **Langkah 6 (rekap):** `getMonthlyReportData` bulan berjalan memuat Kuning tangkapan, Merah sensus, Kuning/Merah gambut, isian sensus B3, dan hujan termasuk +1,0 mm.
   - **Ringkasan:** total waktu dan jumlah langkah gagal. Kode keluar bukan 0 bila ada langkah gagal.
3. **Butir yang boleh muncul tanpa membuat gladi gagal:** pemberitahuan `info` (mis. masa rawan B3, atau `device_offline` TRP-D01 bila A07 sudah masuk). Butir `info` dicetak sebagai catatan, bukan galat.
4. **Resep** `just gladi-cadangan *args` menjalankan skrip dua kali berturut-turut (`--ulang 2`, dengan `resetDemo` di awal tiap putaran). Hasilnya lulus hanya bila kedua putaran lulus.
5. **Daftar periksa manual** `scripts/gladi/CHECKLIST.md` untuk gladi di browser oleh kelompok (laptop proyektor = pengurus + Mode panggung, HP = admin di `/dasbor/peragaan` + petugas di `/sensus/isi`). Isinya: tombol yang ditekan per langkah, angka yang harus terlihat, kolom waktu, dan kolom catatan. Jangan menyalin seluruh 07, cukup rujuk bagiannya.
6. **Ketidaksesuaian dengan skenario 07** (angka, nama tombol, urutan yang ternyata berbeda di aplikasi) **jangan diperbaiki di `docs/`**. Tulis di `docs/proposals/<tanggal>-g01-skenario-07.md` (apa, kenapa, dampak). Bug di aplikasi juga tidak diperbaiki di tiket ini: catat langkah ulangnya di laporan untuk tiket berikutnya.

## Definition of done

- [ ] `just demo` (tanpa papan) → `just gladi-cadangan` → **dua putaran lulus**. Tempel keluaran lengkap kedua putaran di laporan, termasuk waktu per langkah.
- [ ] Total waktu API per putaran dicatat. Waktu gladi manual tetap diukur oleh kelompok, karena skrip tidak mewakili kecepatan presenter.
- [ ] `scripts/gladi/CHECKLIST.md` ada dan mengikuti urutan 07 §4 dan §6.
- [ ] `just check-spec` lolos. `uv run ruff check scripts/gladi` dan `uv run ruff format --check scripts/gladi` lolos (jalankan dari `apps/api` bila ruff hanya terpasang di sana).
- [ ] Stack dihentikan setelah uji (`just down`).
- [ ] `git status --short` hanya `scripts/gladi/`, `justfile`, dan usulan di `docs/proposals/` bila ada.

## Bukan bagian tiket ini

Papan fisik dan kalibrasi JSN (F01 langkah 8, ditahan); pengirim WhatsApp sungguhan (`WA_SENDER` tetap `preview`); aturan `device_offline` (A07); perubahan pada `apps/api` atau `apps/web`; mengubah `docs/07`.
