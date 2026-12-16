# Tiket kerja agent

Satu tiket = satu sesi Claude Code. Kerjakan berurutan per jalur; jangan mulai tiket berikutnya sebelum *definition of done* tiket sekarang terpenuhi dan dilaporkan.

| Tiket | Jalur | Isi | Bisa mulai | Status |
|---|---|---|---|---|
| `D01-eksplorasi-desain.md` | design (FigCraft) | Usulan token + 3 layar kunci | — | Selesai (lanjut D02–D03b) |
| `A01-kerangka-api.md` | api | Kerangka FastAPI, Dockerfile (K39), Compose, health, tes kontrak | — | Selesai (di `main`); usulan A01 menunggu Bryant |
| `W01-kerangka-web.md` | web | Kerangka Next.js, tipe dari kontrak, MSW dari contoh kontrak | Selesai 10 Des | Lolos kurasi |
| `D05-token-palet-b.md` | design (FigCraft) | Token palet B (K44) + bersihkan aturan lama | — | Selesai 10 Des |
| `D06-desktop-dan-panggung.md` | design (FigCraft) | 3 layar: Beranda desktop, Peringatan desktop, Beranda Mode panggung | Selesai 10 Des | Diputuskan 10 Des (dicatat lewat D07) |
| `W02-kerangka-responsif.md` | web | Masuk, navigasi per peran, tata letak HP/desktop, keadaan bersama | Selesai 10 Des | Lolos kurasi |
| `D07-rapikan-aturan-d06.md` | design (FigCraft) | Catat keputusan D06 + kepala boleh berisi kontrol; rapikan tokens.png, chip PERAGAAN 23 | Selesai 10 Des | Lolos kurasi |
| `W03-beranda.md` | web | Beranda HP/desktop/panggung, Beranda petugas, grafik 9 minggu, BARU, data tiruan keluar dari image | Selesai 10 Des | Lolos kurasi |
| `A02-masuk-dan-data-induk.md` | api | Masuk + sesi (K30/K45), penjaga peran dari `x-roles`, pemuat data induk fixture, 5 endpoint data induk | Selesai 10 Des | Lolos kurasi, di `main`; usulan A02 diterima (K47) |
| `W04-peringatan.md` | web | Daftar + rincian peringatan (HP/desktop), perbaikan Keluar (`Content-Type`), usulan contoh `AlertDetail` Merah/gambut | Selesai 10 Des | Lolos kurasi; usulan contoh diterima (K48) |
| `A03-ingest-riwayat-reset.md` | api | Ingest 02 §6, titik sambung aturan, pemutaran riwayat fixture, `resetDemo`, `web` wajib di Compose | Selesai 10 Des | Lolos kurasi, di `main`; usulan A03 diterima (K48) |
| `A04-aturan-dan-pesan.md` | api | Aturan P0 4.1/4.3/4.4, lapisan penerap, antrean pesan + worker + pengirim pratinjau | Selesai 11 Des | Lolos kurasi, di `main`; usulan A04 diterima (K49) |
| `W05-sensus-per-langkah.md` | web | Langkah 0 kontrak 1.0.3 (tes K48), sensus 4 langkah + Terkirim/Belum terkirim | Selesai 11 Des | Lolos kurasi |
| `A05-dasbor-peringatan-pesan.md` | api | `getOverview`, seri 9 minggu, `listAlerts`/`getAlert`, `listNotifications`, K46; uji web terhadap API sungguhan | Selesai 11 Des | Lolos kurasi, di `main`; usulan A05 diterima (K49) |
| `A06-sensus-rekap-cadangan.md` | api | Langkah 0 kontrak 1.0.4, `submitCensusSurvey`, `setMonitoringPointSource`, `injectDemoReading`, `getMonthlyReportData` (struktur inti) | Selesai 11 Des | Lolos kurasi, di `main` (uji gabungan dengan S01); usulan A06 menunggu Bryant |
| `S01-simulator-s2-s4.md` | api (alat) | Simulator `TRP-SIM-02..04` di profil `demo`, interval dari server, tanpa tangkapan tambahan | Selesai 11 Des | Lolos kurasi, di `main` (uji gabungan: online 9/10/9, offline >30 dtk saat dihentikan) |
| `F01-firmware-satu-papan.md` | firmware | PlatformIO `TRP-D01`: IR/IO0/JSN, NVS + `seq`, kirim payload 02, perintah Serial, tes native, Wokwi; uji papan tanpa resistor oleh Bryant | Selesai 11 Des | Lolos kurasi (native + build + skema); langkah 8 papan lolos 13 Des (WSL2: Wi-Fi, HTTP 200, IO0 → H1 +1,0 mm, reset mempertahankan NVS); usulan ECHO pull-down diterima (K53) |
| `W06-peragaan-perangkat-rekap.md` | web | Langkah 0 kontrak 1.0.4, panel peragaan (pindah sumber, input tiruan, reset), Perangkat (baca), Rekap + versi cetak | Selesai 11 Des | Lolos kurasi (180 tes, uji stack: 409 `point_not_simulated`, pindah sumber dua arah, +1 tangkapan, G1 36/37 → Kuning, image tanpa MSW) |
| `G01-gladi-cadangan.md` | api (alat) | Skrip gladi 6 langkah lewat mode cadangan (tanpa papan), 2 putaran, daftar periksa manual | Sekarang | Selesai (2026-12-12) |
| `A07-device-offline.md` | api (+ cek web) | Pemberitahuan `device_offline` (04 §4.9, DO-01..07), tutup otomatis, tanpa pesan | Setelah G01 lulus | Selesai 13 Des, di `main` (K51: pemberitahuan tidak dipicu ulang) |
| `A08-openwa-terbatas.md` | api | Pengaman OpenWA K50 (hanya `demo`, hanya nomor uji), image dipatok, tes, tech-map | Sekarang (branch `agent/openwa`) | Selesai 13 Des, di `main` (uji HP: satu pesan Kuning berlabel simulasi; nomor di luar daftar uji `failed`) |
| `W07-grafik-pesan-pengaturan-blok.md` | web | Empat layar P0 yang masih `NotYet`: Grafik kumbang (L-G1, + panggung), Pesan (L-N1), Pengaturan baca (L-S1), Blok & titik baca (L-D3); kepala 360 px | Sekarang | Selesai 13 Des, di `main` (uji `just demo`: grafik 9,3 → 10,3 tanpa muat ulang, panggung (13+9+10+9)÷4, Pesan pratinjau, Blok B3–B6) |
| `A09-pdf-rekap-bulanan.md` | api | PDF rekap bulanan (Jinja2 + WeasyPrint): buat/unduh/daftar, jadwal tanggal 1 zona koperasi, pengingat `tarupala_monthly_report`, paket sistem di Dockerfile | Sekarang (P1, selesai setelah gladi P0) | Selesai 13 Des, di `main` (383 tes; uji stack: 404/403/201, buat ulang satu baris, PDF 2 hlm cocok dengan rekap; image api 390 → 516 MB) |
| `W08-sensus-luring-dan-perbaikan.md` | web | Antrean sensus IndexedDB (jalan di HTTP biasa), kirim ulang otomatis dengan `id` sama, kartu "belum terkirim"; service worker hanya di secure context; dua perbaikan kurasi W07 | Sekarang (P1, selesai setelah gladi P0) | Selesai 13 Des, di `main` (224 tes; uji lewat HTTP non-secure: luring → antrean, bertahan saat muat ulang, terkirim sendiri saat online dan saat api hidup lagi, tanpa isian dobel) |
| `A10-tindak-lanjut-peringatan.md` | api | `acknowledgeAlert`, `resolveAlert` (+ tindakan dalam satu transaksi), `createAction`, `listActions`; peran K33/`auto_resolve_only`; PDF hujan 1 desimal | Sekarang (P1, selesai setelah gladi P0) | Selesai (13 Des, dikurasi) |
| `W09-tutup-peringatan-catat-tindakan-pdf.md` | web | Sedang ditangani + tutup dengan catatan (L-A3), catat hasil cek (L-A4), tindakan di rincian, Buat/Unduh PDF di Rekap | Sekarang dengan MSW; uji stack setelah A10 | Selesai (13 Des, dikurasi; susulan buat ulang PDF selesai) |
| `A11-seri-hujan-gambut-riwayat-sensus.md` | api | `getRainDailySeries`, `getPeatDepthSeries` (penipisan ≤500, terdalam per ember), `listCensusSurveys`; `is_simulated` K54 | Setelah K54 (kontrak 1.0.5) | Selesai (14 Des, dikurasi; usulan 422 diterima, K55) |
| `W10-grafik-hujan-gambut-riwayat-sensus.md` | web | Grafik hujan 30 hari + air gambut 48 jam (L-G2), baris Beranda bisa diketuk, Riwayat sensus (L-C6); muat ulang dari `overview` | Setelah K54; MSW dulu, uji stack setelah A11 | Selesai (14 Des, dikurasi) |
| `A12-jadwal-harian-mingguan-kesehatan.md` | api | `job_runs` + jadwal harian 06.00/mingguan Senin 00.05 (susulan), aturan 4.5 masa rawan dan 4.2 tren, `evaluateNow`, `getSystemHealth` | Sekarang (P1) | Selesai (15 Des, dikurasi; usulan `job_runs` di `docs/proposals/2026-12-14-a12-job-runs.md`) |
| `W11-kesehatan-sistem-evaluasi-sekarang.md` | web | Kesehatan sistem (L-D4) tanpa polling, tombol "Jalankan evaluasi sekarang" di panel peragaan | Sekarang dengan MSW; uji stack setelah A12 | Selesai (15 Des, dikurasi; uji stack di worktree gabungan) |
| `A13-pengingat-harian-tidak-dipicu-ulang.md` | api | K57: `high_risk_period`, `census_due`, `pheromone_due` tidak dipicu ulang (`NOT_RETRIGGERED`), `evaluateNow` berulang → `alerts_updated` 0 | Sekarang (P1, kecil) | Selesai (15 Des, dikurasi) |
| `G02-gladi-teknis-1.md` | api (alat) + Bryant | `just preflight` (papan online, sumber S1/H1/G1 = `TRP-D01`, baseline, jam), `CHECKLIST-TEKNIS.md` + butir susulan kurasi; gladi 07 dengan papan 2 putaran | Sekarang (P0, gerbang ±16–17 Des) | Bagian A selesai (16 Des, dikurasi); Bagian B menunggu gladi Bryant dengan papan |
| `A14-pengingat-sensus-dan-feromon.md` | api | 4.7 `census_due` + 4.8 `pheromone_due`, pesan gabungan per penerima (feromon tanpa catatan: dasbor saja), tutup otomatis saat sensus diterima / `pheromone_replaced` dicatat | Sekarang (P1), bersamaan G02 tanpa bentrok port 80 | Selesai (16 Des, dikurasi; uji stack lolos; `period_key` sensus belum pernah = `none`, usulan di `docs/proposals/2026-12-16-a14-pengingat.md`) |

**Catatan untuk penulisan A02+:** tiket backend yang membangun `getOverview` dan `getAlert` wajib memuat aturan K46 (larik pesan kosong untuk `field_officer`) beserta tesnya, dan `login`/`getMe`/`logout` dikerjakan sebagai P0 (K45). Lihat `docs/proposals/2026-12-10-d04-keputusan-tampilan.md`.

**Langkah 0 setelah kontrak 1.0.4 (K49):**

- **Tiket api berikutnya (A06):** `messages.py` mengisi `sumber` untuk `tarupala_alert_peat` dari `evidence.simulated_points` (`fmt_source(evidence.get("simulated_points", []), [kode titik])`). Lima tes yang patah terhadap 1.0.4 harus hijau lagi: `test_alert_applier.py` (×2), `test_dashboard.py` (×2, termasuk butir info dan 5 pesan `OverviewDemo`), `test_demo_alerts.py` (×1). Tambahkan tes 422 untuk parameter kueri.
- **Tiket web berikutnya (W06):** `pnpm gen:api`. 15 tes gagal karena `OverviewDemo` sekarang memuat butir info `a…00f2` dan 5 pesan (`alerts.test.tsx`, Beranda, mode panggung, daftar petugas). Sesuaikan tes dan handler MSW; Beranda tetap menampilkan butir info dengan gaya netral.

**Catatan dari kurasi A11/W10 (14 Des):**
- Uji stack lolos: 5× pulsa H1 → "Hari ini" 0,0 → 1,0 mm tanpa muat ulang; G1 36/37 cm di ujung grafik dengan SIMULASI; tidak ada permintaan seri selama 8 detik diam (K34); sensus B3 langsung di atas Riwayat sensus; Beranda menaut ke `#hujan`/`#gambut`.
- Gladi cadangan G01 lulus 2/2 putaran (14 Des, sebelum A11/W10) setelah A10/W09.
- Riwayat fixture G1 hanya 7 bacaan dalam 48 jam, jadi grafik gambut tampak jarang sebelum peragaan; papan sungguhan (5 detik) akan mengisinya.

**Catatan dari kurasi A10/W09 (13 Des):**
- Uji stack lolos: Kuning tangkapan → Sedang ditangani → tutup dengan catatan + Pemeriksaan (ICS) → Pengumpulan larva (petugas) → Rekap 2/2 ditutup, PDF menulis "Sudah ditindaklanjuti" dan hujan 45,2 mm.
- Rekap: tombol "Buat ulang PDF" ditambahkan di susulan W09 (diuji di stack: "Dibuat" berganti, PDF memuat penutupan baru).
- Usulan `docs/proposals/2026-12-13-w09-listactions-alert-id.md` ditolak: `getAlert.actions[]` sudah terisi (A10). Web cukup memakai itu dan berhenti menyaring `listActions` di klien.
- 1280 px: setelah tutup kini kembali ke rincian (susulan W09).
- Uji `demo/inject` butuh S1 bersumber `TRP-SIM-01`; setelah uji papan fisik, alihkan dulu (07 §3 butir 5 sudah mengandaikan sumber simulasi).

**Catatan dari kurasi A09/W08 (13 Des):**
- PDF rekap menulis hujan "45,20 mm", halaman web "45,2 mm": samakan ke satu desimal di PDF.
- Tombol "Unduh PDF" dan daftar berkas rekap di web belum ada (tiket web setelah A09).
- W08 tidak memakai service worker; alasan agent tidak tercatat di kurasi. Bila PWA dibutuhkan di VPS (HTTPS), buat tiket tersendiri.
- W08 belum diuji dari HP sungguhan, dan dua perbaikan kurasi W07 baru terbukti lewat tes unit: cek saat gladi teknis 1.

**Catatan untuk W08+ (dari kurasi W07):**
- Grafik: bila semua perangkap offline, tulisan "Minggu ini: tidak ada data" menyesatkan karena tabel tetap berangka; ganti "Belum ada rata-rata: semua perangkap offline" (dari `overview.offline_points`).
- Blok & titik: titik yang dipetakan ke papan yang offline/belum pernah mengirim tertulis "Papan TRP-D01" saja; tambahkan kata offline seperti di Perangkat.
- Tombol "+1 tangkapan" dari HP admin belum dicoba di W07 (uji memakai endpoint yang sama lewat skrip); coba saat gladi.

**Catatan untuk W07+ (dari kurasi W06):**
- Perangkat: penanda keadaan "Belum pernah mengirim" tampil seperti huruf "o" kecil di 1280 px; samakan bentuknya dengan titik Online/Offline atau pakai ikon yang jelas.
- Perangkat: `TRP-SIM-01` tertulis "tiap 365 hari (khusus perangkat ini)". Perangkat milik server ini tidak mengirim sendiri; tulis "Dipakai server (riwayat dan input tiruan)" dan jangan tampilkan intervalnya.
- Setelah titik dikembalikan ke papan, `overview` tetap menandai S1 simulasi selama minggu itu memuat bacaan simulasi (benar menurut K9). Panel sudah menulis sumber "Papan TRP-D01"; jelaskan di skenario 07 agar presenter tidak bingung.

**Catatan untuk W06+ (dari kurasi W05):**
- `public/mockServiceWorker.js` ikut ke image produksi (tanpa data, tidak didaftarkan). Keluarkan dari build produksi (mis. hapus di tahap `runner` Dockerfile bila `NEXT_PUBLIC_API_MOCKING` tidak `enabled`) dan buktikan dengan `ls` di image.
- Setelah A06: uji kirim sensus B3 dari web lewat Caddy, lalu pastikan Merah muncul di Beranda segera (cache overview dibatalkan sesudah kirim, W05).
- Di 360 px, nama koperasi di kepala terpotong ("KUD Percontoha…") karena chip PERAGAAN + tombol Akun. Masih terbaca; cek lagi saat gladi di HP sungguhan.
- MSW `listBlocks` hanya B3 (kontrak hanya punya `BlockB3`); backend sungguhan mengirim B3–B6.

**Catatan dari K48 (butir pertama selesai di W05; butir simulator masih terbuka):**
- Setelah kontrak 1.0.3: `cd apps/web && pnpm gen:api`. Empat tes W04 sengaja mengharapkan 404 untuk `a…0002`/`a…0003` (`alerts.test.tsx` ×3, `handlers.test.ts` ×1) dan akan gagal. Ganti dengan tes yang memastikan rincian Merah sensus ("6,0 pokok terserang per ha", batas 5, tanpa label simulasi) dan Kuning gambut ("37 cm di bawah permukaan", batas 40, dua bacaan 36 dan 37) tampil benar, serta desktop membuka Merah lebih dulu dengan rinciannya. Sampai itu selesai, `pnpm check:api` di `main` merah (sengaja; `just test` tetap hijau).
- Simulator harus mengirim terus dengan interval `next_interval_s`: begitu berhenti lebih dari 30 detik, titiknya keluar dari rata-rata dan kartu Beranda berubah walau peringatan Kuning tetap terbuka (terlihat di kurasi A05).
- Simulator perangkat (`tools/simulator/`) belum ada, padahal profil `demo` membangunnya: `just demo` gagal dan S2–S4 dianggap offline 30 detik setelah reset. Butuh tiket tersendiri setelah A04.

**Catatan untuk W04 dan A03+ (dari kurasi A02/W03):**
- **Bug web (wajib di W04):** `apps/web/src/components/shell/use-sign-out.ts` memanggil `api.POST("/auth/logout")` tanpa `Content-Type`. API sungguhan membalas 422 (aturan CSRF 01 §7, diuji di kurasi), jadi sesi di server tidak terhapus walau web pindah ke `/masuk`. Perbaiki dengan middleware `onRequest` di `client.ts` yang memasang `Content-Type: application/json` pada setiap permintaan non-GET (usulan A02 no. 3), plus tes.
- `apps/api/app/rules/high_risk.py` sudah ada (dipakai `listBlocks`), tetapi belum diuji dengan tabel MR di 04 §9 / `rules_ref.py`: masukkan ke tiket aturan (A04).
- `devices.last_seq` masih kosong setelah pemuat A02; diisi saat A03 memutar riwayat.

**Catatan untuk penulisan W03+ (dari kurasi W02):**
- Rute tambahan dari W02: `/sensus` = Beranda petugas, formulir di `/sensus/isi`; `/dasbor/{pesan,pengaturan,sensus,blok,kesehatan,lainnya}`. Peta peran ada di `apps/web/src/lib/nav.ts`.
- Image produksi ikut membawa `contract-examples.gen.json` (termasuk kata sandi peragaan) sebagai chunk statis karena `import()` di `/masuk` tidak dibuang saat build. Perbaiki: impor data tiruan hanya di cabang yang dibuang bundler bila `NEXT_PUBLIC_API_MOCKING` tidak `enabled`, lalu buktikan dengan `grep` di image.
- Di Mode panggung `text-badge` menjadi 30 untuk semua lencana; label "simulasi" di bawah batang grafik panggung harus 18 (jawaban D06 no. 3), jadi butuh kelas sendiri, bukan `text-badge`.
- Ikon di lencana belum ikut membesar di panggung; lencana BARU ±10 detik.

**Catatan untuk penulisan W03+ (dari kurasi D06):**
- Acuan layar lebar: `design/exports/v4/` + tabel ukuran dan kelas `lg:` di `design/NOTES.md` bagian D06; aturan Mode panggung untuk Agent 2 ada di bagian yang sama.
- Grafik 9 minggu di Beranda desktop memakai `getCatchWeeklySeries` yang tidak di-polling (K34). Batang minggu ini harus ikut berubah saat `overview.catch.avg_per_trap` berubah (ambil dari overview, atau muat ulang seri saat nilainya berubah), supaya tidak tertinggal saat peragaan.
- Formulir tutup (P1): pilihan cepat hanya mengisi `resolution_note`; bila "Catat juga sebagai tindakan" aktif, `action.action_type` dipilih dari `ActionType` (mis. "Ada pokok berlubang" → `inspection`, "Larva dikumpulkan" → `larvae_collection`).
- Celah K43 di HP yang wajib dibangun walau belum digambar: lipatan "Angka saat dibuat/terakhir" + "dipicu N kali" dan "Tindakan yang dicatat" di rincian peringatan (D04 L-A2), serta "3,4 mm minggu ini" di baris Hujan Beranda HP.

## Cara memulai satu tiket

```
just agent design        # atau api / web — membuat worktree ../tarupala-design di branch agent/design
cd ../tarupala-design
claude
```

Lalu ketik di Claude Code:

```
Baca CLAUDE.md dan docs/tickets/D01-eksplorasi-desain.md, lalu kerjakan tiket itu sampai definition of done terpenuhi. Laporkan di akhir sesuai format di CLAUDE.md.
```

Setelah selesai: tinjau hasilnya, lalu gabungkan branch `agent/<nama>` ke `main` (`git merge agent/design`).
