# A09 — PDF rekap bulanan (WeasyPrint) dan pengingat rekap

**Jalur:** api · **Menulis di:** `apps/api/` (+ paket sistem WeasyPrint di `apps/api/Dockerfile`, + migrasi bila perlu) · **Prioritas:** P1 (06 §2, 01 §3e).
**Mulai setelah:** W07 di `main` (sudah). Boleh berjalan bersamaan dengan gladi teknis 1, tetapi P1 baru dianggap selesai setelah gladi P0 lulus (docs/00 §2a).
**Baca dulu:** `apps/api/CLAUDE.md`; `docs/06-rekap-ispo.md` seluruhnya (isi rekap §4, tata letak §5); `docs/01-arsitektur.md` §3e, tabel jadwal (baris "Bulanan tanggal 1, 07.00"), §5 (`REPORTS_DIR`); `docs/05-pesan-whatsapp.md` `tarupala_monthly_report` (§3.1, tabel template baris `monthly_ipm_report`); `docs/03` tabel `monthly_reports`; `docs/04` §8c (reset menghapus `monthly_reports` dan berkasnya, K37); `docs/00` K9, K22, K26, K37; kontrak `listMonthlyReportFiles`, `downloadMonthlyReportPdf`, `generateMonthlyReportPdf`, skema `MonthlyReportFile`, `MonthlyReportData`; usulan `docs/proposals/2026-12-11-a06-sensus-sumber-rekap.md` (definisi rekap, masih menunggu Bryant). Kode: `app/services/reports.py` (data rekap yang sudah ada, A06), `app/routers/reports.py`, `app/worker.py`, `app/services/demo.py` (`_remove_files`), `app/services/message_queue.py`. Tidak perlu membaca `apps/web`, `design/`, `firmware/`.

## Tujuan

Pengurus dan petugas ICS bisa **mengunduh rekap bulanan sebagai PDF berkop** yang isinya sama persis dengan halaman `/dasbor/rekap` (P0). PDF bulan sebelumnya dibuat otomatis tiap tanggal 1, bisa dibuat ulang dengan satu permintaan, dan penerima mendapat pengingat `tarupala_monthly_report`.

## Langkah

1. **Satu sumber data.** PDF dibangun dari `service.monthly_report(...)` yang sama dengan `getMonthlyReportData`. Jangan menghitung ulang angka di template. Bila ada angka yang tidak cocok dengan halaman web, perbaiki di layanan (satu tempat), bukan di PDF.
2. **Render PDF** (Jinja2 + WeasyPrint, docs/00 §4):
   - Template HTML di `apps/api/app/templates/report/` (atau setara), CSS cetak A4 tegak, aman hitam-putih.
   - Isi mengikuti 06 §5: kop (nama koperasi, lokasi, periode bulan dalam kata "Desember 2026", waktu dibuat dalam WIB), tabel ringkasan, peringatan & tindak lanjut, tindakan PHT, sensus, tabel tangkapan mingguan (06 §4.5; grafik batang sederhana boleh, tabel wajib).
   - Peringatan yang belum ditutup tertulis **"belum ditindaklanjuti"** (K22). Data dari perangkat simulasi berlabel **"simulasi"** di baris itu, dan bila ada data simulasi, satu catatan di bawah kop (K9, aturan tetap 4).
   - Kuning dan merah hanya untuk level peringatan, dan karena dokumen harus terbaca hitam-putih, level juga **ditulis sebagai kata** ("Kuning", "Merah").
   - Angka format Indonesia (koma desimal). Pakai fungsi format yang sudah ada di `whatsapp/templates.py` atau padanannya di api; jangan membuat format ketiga.
   - Huruf: Plus Jakarta Sans (DESIGN.md) **bila** berkasnya bisa disalin ke image dari paket/berkas lokal dengan lisensi OFL; bila tidak, DejaVu Sans dari paket Debian. Jangan mengunduh huruf saat runtime. Logo: teks "Tarupala" (belum ada SVG resmi).
   - **Tanpa klaim hasil** ("hasil naik X%", dsb.; aturan tetap 2).
3. **Penyimpanan.** Berkas di `REPORTS_DIR/<cooperative_id>/<YYYY-MM>.pdf`, ditulis atomik (berkas sementara lalu `rename`). Satu baris `monthly_reports` per `(cooperative_id, period)`: buat ulang = timpa berkas dan perbarui `generated_at`, `generated_by`, `summary`. Reset peragaan sudah menghapus baris dan berkas (`_remove_files`); pastikan jalurnya tetap di dalam `REPORTS_DIR`.
4. **Endpoint** sesuai kontrak (peran `tarupala_admin`, `manager`, `ics_officer`):
   - `generateMonthlyReportPdf` → render sekarang (fungsi sinkron; FastAPI menjalankannya di threadpool, 01 §3e "thread terpisah"), balas **201** `MonthlyReportFile` dengan `download_url` relatif. `generated_by` = pengguna yang meminta.
   - `downloadMonthlyReportPdf` → `application/pdf`, `Content-Disposition: attachment; filename="rekap-tarupala-<YYYY-MM>.pdf"`. Belum dibuat → **404** `not_found`.
   - `listMonthlyReportFiles` → urut periode terbaru dulu.
   - Periode tidak sah (`2026-13`, bulan di masa depan) mengikuti perilaku `getMonthlyReportData` yang sudah ada; jangan membuat kode galat baru tanpa usulan.
5. **Jadwal worker** (K26): tanggal 1 pukul 07.00 **zona koperasi**, buat PDF bulan sebelumnya untuk setiap koperasi aktif (`generated_by = null`). Fungsi jadwal menerima `now` dari luar (aturan tetap 5) agar bisa dites tanpa menunggu tanggal 1. Gagal render → catat log galat, jangan menjatuhkan worker; coba lagi pada jalan berikutnya bila Anda menambah mekanisme ulang (opsional, tulis di laporan).
6. **Pengingat `tarupala_monthly_report`** (05, P1): setelah PDF otomatis jadi (pukul 07.30 menurut 05, atau tepat setelah PDF bila lebih sederhana; tulis pilihan di laporan), masukkan pesan ke antrean untuk penerima yang berlangganan `monthly_ipm_report`. Variabel dari ringkasan rekap persis seperti contoh 05 (`4 (1 sudah ditindaklanjuti, 3 belum)`, `2 kegiatan`, `1 kali`). Teks hanya dari `whatsapp/templates.py`. Satu pengingat per periode per penerima (dedupe); buat ulang lewat tombol **tidak** mengirim pengingat lagi.
7. **Dockerfile.** Tambahkan paket sistem minimum untuk WeasyPrint di `python:3.12-slim` (mis. `libpango-1.0-0`, `libpangoft2-1.0-0`, huruf) dengan `--no-install-recommends` dan bersihkan cache apt. Catat ukuran image sebelum dan sesudah di laporan (mesin Bryant hemat disk). Tambahkan `weasyprint` ke `pyproject.toml` (sudah tercantum di docs/00 §4, jadi bukan dependensi baru tanpa alasan).
8. **Tes** (pytest):
   - PDF untuk periode `MonthlyReportDemo` berhasil dibuat; teks hasil ekstraksi (mis. `pypdf` sebagai dev-dependency, atau `weasyprint` `write_pdf` + pemeriksaan HTML sebelum render) memuat: nama koperasi, "Desember 2026", 4/1/3, "belum ditindaklanjuti", "simulasi", angka tangkapan dan hujan yang sama dengan `getMonthlyReportData`.
   - Tidak ada kata klaim hasil di HTML template.
   - 201/404/peran: petugas lapangan 403; unduh sebelum dibuat 404; buat ulang menimpa satu baris (tidak dua).
   - Jadwal: `now` = 1 Jan 2027 07.00 WIB → PDF periode `2026-12`; `now` = 31 Des 23.59 WIB → tidak ada apa-apa. Zona koperasi dipakai, bukan UTC.
   - Pengingat: satu pesan per penerima berlangganan, variabel sesuai 05, tidak dikirim lagi saat buat ulang.
   - Reset peragaan menghapus berkas PDF.

## Definition of done

- [ ] `cd apps/api && uv run pytest -q && uv run ruff check . && uv run ruff format --check .` lolos. Tempel keluarannya.
- [ ] `just check-spec` lolos.
- [ ] **Uji stack:** `just demo`, `just seed` bila DB kosong, `just reset-demo`; masuk sebagai pengurus lalu `POST …/reports/monthly/2026-12/pdf` → 201, `GET …/pdf` → berkas PDF. Buka berkasnya, lampirkan tangkapan halaman pertama di laporan, dan cocokkan angkanya dengan `/dasbor/rekap` bulan yang sama.
- [ ] Ukuran image api sebelum/sesudah dicatat; `docker image prune -f`.
- [ ] `.bayen/tech-map.md` diperbarui (WeasyPrint, Jinja2 untuk PDF).
- [ ] `git status --short` hanya `apps/api/` (+ usulan di `docs/proposals/` bila ada).

## Bukan bagian tiket ini

Tombol "Unduh PDF" dan daftar berkas di web (tiket web tersendiri setelah A09); WhatsApp Cloud API (pengingat tetap lewat `WA_SENDER` yang berlaku, termasuk `preview`); mengubah definisi rekap 06 atau usulan A06 (bila perlu, tulis usulan); logo SVG resmi.
