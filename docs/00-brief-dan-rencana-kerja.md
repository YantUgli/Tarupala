# Brief dan Rencana Kerja Implementasi Tarupala

**Diperbarui:** 10 Desember 2026 (K43–K46) · **Pemilik:** Bryant
**Kedudukan dokumen:** melanjutkan "Paket Konteks Tarupala - Implementasi". Dokumen ini menjawab butir "Isi dulu" di Bagian 0 serta butir terbuka no. 1–2 di Bagian 12 paket tersebut, dan mencatat semua keputusan tahap implementasi. Spesifikasi teknis ada di dokumen terpisah dalam folder `docs/` repo (di Project: `implementasi/`).

---

## 1. Jawaban butir "Isi dulu" (Paket Konteks, Bagian 0)

| Butir | Jawaban |
|---|---|
| Yang disetujui dosen | **RAB + percontohan Skema Satu Papan.** Tidak ada catatan dari dosen |
| Tenggat | Peragaan sekitar **sebulan lagi** (perkiraan minggu kedua Januari 2027; tanggal pasti menyusul). **Tidak ada makalah implementasi** |
| Yang mengerjakan | **Bryant sendiri, dibantu AI agent** (Claude Code). Anggota lain tidak menulis kode |
| Tujuan akhir | **Peragaan di kelas**, tetapi dengan standar **MVP perangkat lunak** (bukan sekadar demo) |
| Barang percontohan | **Sudah dipesan semua** dengan uang patungan kelompok; sedang dalam pengiriman |

---

## 2. Project brief (dikunci)

**Tujuan.** Memperagakan alur kerja Tarupala Kumbang, Hujan, dan Gambut di kelas memakai barang fisik Skema Satu Papan: sensor menghitung → server menerapkan aturan → peringatan muncul dan terkirim → catatan PHT untuk ISPO tersusun.

**Target mutu.** Perangkat lunak setara MVP yang bisa dipakai satu koperasi percontohan. Perangkat keras tetap Skema Satu Papan.

**Prinsip.** Percontohan menguji **alur kerja**, bukan **ketahanan lapangan** (jangkauan LoRa, daya surya, cuaca baru diuji di uji lapangan pertama).

**Pengaman urutan kerja.** Semua butir P0 harus berjalan ujung ke ujung dan lulus gladi sebelum butir P1 mana pun dianggap selesai. Bila waktu habis di tengah P1, peragaan tetap aman.

### 2a. Lingkup

| Bagian | P0: skenario 6 langkah berjalan | P1: standar MVP |
|---|---|---|
| Firmware ESP32 | Hitung IR (dengan debounce), pulsa hujan dari tombol, jarak ultrasonik, kirim JSON lewat Wi-Fi | Konfigurasi Wi-Fi tanpa ubah kode (WiFiManager), struktur kode siap dipindah ke Heltec V3. *(Antrean data saat Wi-Fi putus dicoret: tidak diperlukan karena payload memakai penghitung kumulatif)* |
| Penerimaan data | Endpoint dengan format yang sama dengan payload penerima LoRa | Validasi skema, anti-dobel `(device_id, seq)`, kunci API per perangkat |
| Mesin aturan | Kuning, Merah, akumulasi hujan, ambang muka air 0,4 m | Kalender masa rawan dari tanggal tumbang per blok, pengingat feromon dan sensus, ambang bisa diatur per koperasi |
| Data | Satu koperasi + data contoh berlabel | Model data lengkap (lihat `03-model-data.md`) |
| Dasbor pengurus | Status per sentinel, peringatan, grafik tangkapan; masuk dengan nomor HP + kata sandi dan navigasi per peran (K45) | Kelola pengguna dan penerima pesan, catatan tindak lanjut per peringatan, Mode panggung (K43) |
| Aplikasi sensus | Formulir web yang bisa dibuka di HP | PWA dengan antrean isian luring versi ringan (simpan di HP, kirim otomatis saat ada sinyal; tanpa penanganan konflik) |
| WhatsApp | Pratinjau pesan di layar | Pengirim yang bisa diganti: pratinjau ↔ WhatsApp Cloud API (nomor uji). Webhook status baca: opsional |
| Rekap ISPO | Halaman rekap yang bisa dicetak | PDF berkop otomatis tiap bulan |
| Deploy | Docker Compose di laptop + hotspot sendiri | Siap dipindah ke VPS tanpa perubahan |
| Cadangan peragaan | Input tiruan di dasbor | Simulator perangkat (meniru sentinel dan penerima LoRa) yang juga dipakai untuk uji otomatis |
| Pembaruan dasbor | Polling 3 detik | SSE (opsional) |

**Di luar lingkup:** firmware Heltec/LoRa sungguhan, daya surya, box, RTC, sertifikasi radio, VPS berbayar, makalah, serta butir terbuka no. 3–9 di Bagian 12 paket.

### 2b. Kriteria sukses
1. Skenario peragaan 6 langkah (Paket Konteks Bagian 10) selesai dalam ±3 menit, **dua kali berturut-turut tanpa gagal** saat gladi.
2. Bila sensor gagal saat di kelas, peragaan tetap selesai lewat mode cadangan.
3. Anggota mana pun yang ditunjuk acak bisa menjelaskan alur dan angka pokok.
4. Semua P0 lulus gladi sebelum P1 dianggap selesai.

### 2c. Batasan
Biaya barang Rp218.148 (+ resistor pembagi tegangan, milik sendiri atau ±Rp1.000); satu pengembang dibantu AI agent; perangkat lunak dihitung modal keringat; server di laptop.

---

## 3. Log keputusan

| No | Tanggal | Keputusan |
|---|---|---|
| K1 | 9 Des | Target: MVP perangkat lunak + Skema Satu Papan; prinsip "uji alur kerja, bukan ketahanan lapangan" |
| K2 | 9 Des | Stack: FastAPI + PostgreSQL + Next.js (rincian di Bagian 4) |
| K3 | 9 Des | Payload perangkat memakai **penghitung kumulatif + nomor urut**; waktu dari NTP; server mengatur interval kirim |
| K4 | 9 Des | Peringatan adalah objek berstatus: `open → acknowledged → resolved`, tanpa duplikat selama masih terbuka |
| K5 | 9 Des | Kerja paralel: Agent backend + Agent tampilan + Bryant (firmware), dengan **kontrak dulu** |
| K6 | 9 Des | WhatsApp tetap masuk (inti produk: pesan tindakan untuk petugas). P0 = pratinjau, P1 = Cloud API nomor uji |
| K7 | 9 Des | Sensus luring diturunkan ke versi ringan (antrean di HP, tanpa penanganan konflik) |
| K8 | 9 Des | Server peragaan: **Dell Latitude 5320** (i5 gen 11, 16 GB). Docker Compose penuh aman |
| K9 | 9 Des | Dasbor menampilkan **4 sentinel**: S1 dari perangkat fisik, S2–S4 dari simulator **berlabel "simulasi"** |
| K10 | 9 Des | Logo vektor (SVG + favicon) dikerjakan Claude pada tahap brief design |
| K11 | 9 Des | Jam kerja Bryant tidak menjadi batasan perencanaan |
| K12 | 9 Des | Tidak ada makalah implementasi |
| K13 | 9 Des | **Semua nama di data, kode, dan API memakai bahasa Inggris** sampai akhir pengerjaan; tampilan dan dokumen berbahasa Indonesia |
| K14 | 9 Des | `battery_mv` dan `rssi` disediakan di payload walau kosong di percontohan |
| K15 | 9 Des | Payload perangkat terkunci (lihat `02-payload-perangkat.md`) |
| K16 | 9 Des | Kuning ambang dihitung dari **rata-rata semua sentinel aktif** (O4). Sentinel tunggal di atas ambang hanya diberi penanda di dasbor. Untuk peragaan, S2–S4 simulasi berisi 9, 10, 9 ekor, sehingga S1 butuh 13 benda |
| K17 | 9 Des | Aturan tren Kuning diberi syarat tambahan [H]: naik ≥50% dalam dua minggu dan rata-rata minggu terakhir ≥5. **Mengubah nilai bawaan Paket 7b yang dikunci**; alasannya di `04-aturan-peringatan.md` Lampiran A |
| K18 | 9 Des | Gambut dua tingkat: Kuning ≥35 cm, Merah >40 cm, 2 bacaan berturut-turut, naik tingkat di objek yang sama. Merah juga dipakai Gambut; untuk Kumbang, Merah tetap hanya dari sensus |
| K19 | 9 Des | `device_offline` masuk (O5): level info, P1, offline bila tidak ada data lebih dari max(2 × interval kirim, 30 detik) |
| K20 | 9 Des | Minggu basah disiapkan di kode tetapi nonaktif sampai Norman & Basri (2004) dibaca |
| K21 | 9 Des | Pengingat dan pemberitahuan masuk tabel `alerts` dengan level info dan tertutup otomatis (O3) |
| K22 | 9 Des | Kuning/Merah hanya ditutup manual dengan catatan. Selama masih terbuka, pemicu ulang tidak mengirim pesan baru. Peringatan yang masih terbuka di akhir bulan masuk rekap ISPO sebagai "belum ditindaklanjuti" |
| K23 | 9 Des | Masa rawan dibaca sebagai urutan bulan: tumbang +13 s.d. +18 bulan dan +23 s.d. +28 bulan |
| K24 | 9 Des | Isian sensus berupa **angka mentah** (pokok diamati/terserang, luas diamati, pelepah segar diamati/rusak); server menghitung % pelepah rusak dan pokok terserang/ha (O2). Protokol sampling tetap [H]. `03-model-data.md` dan `04-aturan-peringatan.md` terkunci |
| K25 | 9 Des | Jaringan peragaan: laptop, ESP32, dan HP presenter tersambung ke **hotspot HP 2,4 GHz**. Alamat server ESP32 disimpan di NVS dan diubah lewat Serial (P0) atau portal WiFiManager (P1). Hotspot laptop ditolak karena Windows butuh sambungan jaringan lain untuk menyalakannya |
| K26 | 9 Des | Jadwal berkala, pengiriman antrean WhatsApp, dan PDF bulanan dijalankan kontainer **`worker`** (image sama dengan api) |
| K27 | 9 Des | **Caddy** sebagai pintu tunggal port 80: `/api/*` ke api, selain itu ke web. Di VPS, Caddy mengurus HTTPS otomatis |
| K28 | 9 Des | Antrean pesan = tabel `notifications` (coba ulang 3×); pratinjau pesan selalu tampil di dasbor; input tiruan diproses lewat service ingest yang sama sebagai perangkat simulasi; sesi login disimpan di PostgreSQL |
| K29 | 9 Des | Titik awal penghitung kumulatif dihitung **per pemetaan perangkat** (`device_sensors`), bukan per titik pantau (O7). Mencegah tangkapan palsu saat papan diganti atau sumber dialihkan ke mode cadangan. `02-payload-perangkat.md` Bagian 6 dan `03-model-data.md` diperbarui; format payload tidak berubah |
| K30 | 9 Des | Sesi login berlaku 7 hari sejak terakhir dipakai (O8). `01-arsitektur.md` terkunci |
| K31 | 9 Des | **Kontrak ditulis lebih dulu:** `contracts/openapi.yaml` (OpenAPI 3.1) menjadi patokan. FastAPI menyesuaikan dan tes kontrak mengecek respons; Agent 2 membuat tipe (openapi-typescript) dan data tiruan (MSW) dari kontrak |
| K32 | 9 Des | Data koperasi berada di bawah `/cooperatives/{cooperative_id}/…`; pengecualian: ingest, auth, health, webhooks |
| K33 | 9 Des | Hak akses per peran mengikuti matriks yang disetujui, dicatat di `x-roles` tiap endpoint. Ambang dan interval hanya diubah `tarupala_admin`; petugas lapangan tidak menutup peringatan |
| K34 | 9 Des | Dasbor polling satu endpoint ringkasan `GET …/overview` tiap 3 detik |
| K35 | 9 Des | Konvensi API: `snake_case`, waktu UTC berakhiran Z, galat Problem Details (RFC 9457) dengan `code`, daftar memakai `limit` + `before`, tiap endpoint diberi `x-priority` P0/P1 |
| K36 | 9 Des | `contracts/openapi.yaml` terkunci (versi 1.0.0). Nilai contohnya diselaraskan dengan `fixtures/` (tanggal contoh 16 Des 2026); bentuk kontrak tidak berubah |
| K37 | 9 Des | `fixtures/` terkunci: waktu relatif terhadap saat reset, riwayat tercatat dari `TRP-SIM-01` (berlabel simulasi), pemetaan riwayat dan langsung dipisah di T. Tambahan: reset juga menghapus `device_sensors` dan `monthly_reports` (04 §8c); pindah sumber ke perangkat simulasi langsung menulis titik awal (01 §3f); variabel `.env` `DEMO_RECIPIENT_PHONES` (01 §5d) |
| K38 | 9 Des | Pesan WhatsApp: teks 8 template utility berbahasa Indonesia (`id`, parameter bernama) disetujui dan siap diajukan; label simulasi lewat variabel `sumber`; jam tenang 21.00–06.00 (mati saat `demo_mode`); `device_offline` hanya di dasbor; pengingat digabung per penerima per hari; cadangan `WA_SEND_MODE=text` (05) |
| K39 | 9 Des | **Image api dibangun dari akar repo** (`apps/api/Dockerfile`), menyalin `fixtures/`, `whatsapp/`, `contracts/` ke `/app/spec` (`SPEC_DIR`). Alasan: api butuh fixture (reset) dan renderer template saat berjalan; menyalinnya ke `apps/api` membuat dua salinan. Mengubah `01` §5a–5b dan §9 |
| K40 | 9 Des | Aturan "hanya diubah lewat Bryant" diperluas dari `docs/` dan `contracts/` ke **`fixtures/` dan `whatsapp/`**. `just check-spec` gagal bila teks template (`whatsapp/templates/*.json`) berubah |
| K41 | 9 Des | `contracts/device-payload.schema.json` dibuat sebagai berkas, isinya sama persis dengan 02 Bagian 9; `check_contract.py` memeriksa kesamaannya |
| K42 | 9 Des | **O1 diputuskan: FigCraft** sebagai alat desain, dipakai agent lewat MCP (`figcraft-cli mcp`, mode jendela dengan cadangan headless, dibatasi ke folder `design/`). Sumber kebenaran tampilan tetap kode; FigCraft hanya untuk usulan token dan 2–3 layar kunci, tidak di jalur kritis. Repo + alat disiapkan lewat skrip setup WSL |
| K43 | 10 Des | **Tampilan responsif (D04).** Isi dan fungsi sama di semua ukuran; layar lebar (≥1024 px) menyusun ulang dan menampilkan langsung apa yang di HP dilipat (panel pendukung, daftar–rincian, tabel). Proyektor = **Mode panggung** yang dinyalakan manual (huruf ≥18 px, judul/angka/lencana ≥30 px), **P1** kecuali cukup berupa kelas CSS. Panel "Pesan terakhir" tampil langsung di Beranda desktop dan panggung (melengkapi K28). Hanya `overview` yang di-polling (K34); rincian dan grafik dimuat ulang saat `overview` berubah |
| K44 | 10 Des | **Palet B brandsheet** (Des 2026) menggantikan palet A: hijau daun `#1F4D3A`, hijau pucuk `#8DBF5A` (hanya di atas hijau tua, logo, motif), cokelat tanah `#7A5A3A`, krem `#F3EDE2` (latar), kartu putih. Status tetap `#FFD54A`/`#B3261E`. Sementara: hijau grafik `#3E7A57`, biru Hujan `#2F6FA8`, judul 700 / angka besar 800; diuji di proyektor saat gladi teknis 1 |
| K45 | 10 Des | **Login P0 sederhana** (nomor HP + kata sandi, sesi K30), karena navigasi per peran (D03b) butuh `getMe.role`. Kelola pengguna dan penerima tetap P1. Peragaan: laptop proyektor = akun pengurus + Mode panggung; HP presenter = akun admin (panel peragaan) dan pengisi sensus |
| K46 | 10 Des | **Petugas tidak melihat teks pesan.** Untuk `field_officer`, `Overview.latest_notifications` dan `AlertDetail.notifications` dikembalikan sebagai larik kosong. "Terakhir diisi X hari lalu" di Beranda petugas tidak ada di P0; di P1 dihitung dari `listCensusSurveys` (tanpa field baru di `Block`) |
| K47 | 10 Des | **Usulan A01 dan A02 diterima.** Kontrak 1.0.2: kode galat `internal_error` (500) dan `method_not_allowed` (405); 404 `not_found` di semua operasi `/cooperatives/{cooperative_id}` (admin, koperasi tidak ada; peran lain 403); pelanggaran aturan CSRF `Content-Type` = 422 `validation_error`, juga untuk permintaan tanpa body (web wajib mengirim header itu). `DB_HOST_PORT` (dev, db hanya di 127.0.0.1); indeks antrean `notifications`. `web` kembali wajib bagi caddy di Compose |
| K48 | 10 Des | **Usulan A03 dan W04 diterima.** Kontrak 1.0.3: contoh `AlertDetailCensusRed` dan `AlertDetailPeatYellow` (rincian ketiga peringatan `OverviewDemo`); `resetDemo` juga 403 `forbidden` di `APP_ENV=prod` dan untuk koperasi selain koperasi contoh. 02 §6 langkah 5: pemetaan dicari yang aktif pada waktu efektif kiriman. Naskah gladi: papan harus sudah online (kiriman titik awal, K29) sebelum benda pertama dijatuhkan |
| K49 | 11 Des | **Usulan A04 dan A05 diterima.** Template `tarupala_alert_peat` mendapat `Sumber data: {{sumber}}.` (template belum diajukan ke Meta); template sensus tetap tanpa `sumber`. Kontrak 1.0.4: `latest_evidence` contoh Kuning tangkapan memuat `points`; `OverviewDemo` memuat pemberitahuan masa rawan B3 (`info: 1`) dan 5 pesan terakhir; 422 untuk parameter kueri `getCatchWeeklySeries`, `listAlerts`, `listNotifications`; aturan paging per detik; `alert_id` bukan UUID = 404. 04: definisi sentinel simulasi, titik tanpa pemetaan aktif = offline, zona gambut dari bacaan terakhir, judul berganti saat naik tingkat, sensus hanya dievaluasi untuk isian baru. 05 §7.1: `cloud` sebelum P1 langsung `failed`; `channel` diisi dari `WA_SENDER` |
| K50 | 12 Des | **OpenWA diterima terbatas** (untuk uji dan peragaan). `WA_SENDER=openwa` adalah pengirim opsional, bukan pengganti Cloud API (K6 tetap: P1 = Cloud API). Syarat: (1) hanya berjalan bila `APP_ENV=demo`, selain itu pesan langsung `failed`; (2) hanya mengirim ke nomor di `DEMO_RECIPIENT_PHONES`, nomor lain langsung `failed` ("nomor tidak ada di daftar uji"); (3) memakai nomor WhatsApp cadangan, bukan nomor pribadi; (4) image dipatok ke versi tertentu (tag + digest), bukan `latest`; (5) di peragaan disebut "jalur uji", dan kartu Pesan terakhir tetap menjadi cadangan (K28) |
| K51 | 12 Des | **`device_offline` tidak dipicu ulang.** Pengecualian 04 §5b untuk 4.9: bila pemberitahuan `device_offline` dengan `dedupe_key` dan `period_key` yang sama masih terbuka, pemeriksaan 10 detik dan ingest **tidak mengubah apa pun** (tanpa `trigger_count` +1, tanpa `last_triggered_at`, tanpa `latest_evidence`). Alasan: "Dipicu 180 kali" untuk perangkat yang belum mengirim menyesatkan, dan `last_triggered_at` yang berubah tiap 10 detik membuat daftar Peringatan di web dimuat ulang terus (melanggar maksud K34). Aturan lain tetap mengikuti 5b |
| K52 | 13 Des | **Usulan A08 diterima.** Pengirim `WA_SENDER=openwa` (K50) memakai OpenWA v0.37.0 (`rmyndharis/openwa:0.37@sha256:c9a82f3c…`, MIT): `POST /api/sessions/{sessionId}/messages/send-text` (bukan `/messages/send`), header `X-API-Key`, `chatId = <digit>@c.us`, teks `rendered_text` apa adanya, maks. 4096 karakter, balasan 201 `messageId`. `OPENWA_SESSION` berisi **sessionId** dari OpenWA, bukan nama sesi. Worker menolak menyala bila `WA_SENDER=openwa` tanpa `APP_ENV=demo`. 05 §7.1, 07 §3 butir 5, dan 01 §3c/§5d diperbarui |
| K53 | 13 Des | **Usulan F01 ECHO pull-down diterima.** GPIO25 (ECHO JSN-SR04T) memakai `INPUT_PULLDOWN` (08 §3a), sesuai firmware F01. Alasan: pin ECHO yang belum tersambung tidak boleh menghasilkan `us1` karangan. Dengan pembagi 08 §4c tegangan HIGH ±2,9 V, masih di atas ambang HIGH ESP32. Bila bacaan jarak sering hilang saat uji 08 §6 langkah 4, kembalikan ke `INPUT` di `firmware/src/main.cpp` |
| K54 | 14 Des | **Penanda simulasi untuk seri gambut.** Kontrak 1.0.5: `PeatDepthSeries` mendapat `is_simulated` (wajib), `true` bila ada bacaan dalam rentang `hours` dari perangkat `is_simulated`, sama dengan aturan seri hujan dan tangkapan. Alasan: di peragaan G1 hampir selalu simulasi, dan K9 melarang grafik simulasi tampil seperti data sensor. Tambahan field saja; respons lain tidak berubah. Dipakai A11 dan W10 |
| K55 | 14 Des | **Usulan A11 diterima.** Kontrak 1.0.6: `getRainDailySeries`, `listCensusSurveys`, dan `listActions` mencantumkan respons `422 validation_error`, sesuai konvensi parameter kueri tidak sah (K35) dan perilaku server. Tambahan respons saja; respons 200 tidak berubah |
| K56 | 14 Des | **Contoh `getSystemHealth`.** Kontrak 1.0.7 menambah satu contoh respons (TRP-D01 offline, TRP-SIM-01..04 online, antrean `queued` 0 / `failed` 1, lima tugas: `daily_evaluation`, `device_offline`, `message_queue`, `monthly_report` gagal, `weekly_evaluation` belum pernah berjalan) supaya W11 bisa diuji dengan MSW sebelum A12. Skema tidak berubah |
| K57 | 15 Des | **Pengingat harian tidak dipicu ulang.** K51 diperluas ke `high_risk_period` (4.5), `census_due` (4.7), dan `pheromone_due` (4.8): selama pemberitahuan dengan `dedupe_key` dan `period_key` yang sama masih terbuka, evaluasi harian dan `evaluateNow` **tidak mengubah apa pun** (tanpa `trigger_count` +1, tanpa `last_triggered_at`, tanpa `latest_evidence`). Alasan: ditemukan saat kurasi A12, pemberitahuan masa rawan B3 akan tercatat "dipicu" sekitar 150 kali selama satu jendela, dan menekan "Jalankan evaluasi sekarang" saat peragaan menaikkan angkanya serta melaporkan "1 diperbarui" padahal tidak ada yang berubah. Judul tetap "bulan ke-N" saat dibuat; tanggal jendela ada di evidence. Aturan lain tetap mengikuti 5b. Dikerjakan A13 |

---

## 4. Stack teknologi

| Lapisan | Pilihan | Catatan |
|---|---|---|
| Firmware | PlatformIO + Arduino-ESP32, ArduinoJson, Preferences (NVS), WiFiManager | Dua target: `esp32doit` sekarang, `heltec_v3` nanti. Logika inti diuji dengan `pio test -e native` |
| Simulasi firmware | Wokwi | Firmware bisa dimulai sebelum barang datang; IR ditiru input digital, JSN-SR04T ditiru HC-SR04 |
| Backend | Python 3.12, uv, FastAPI, Pydantic v2, SQLAlchemy 2 (sinkron) + Alembic, PostgreSQL 16 | |
| Tugas berkala | APScheduler 3.x di kontainer `worker` (K26) | Jadwal `04-aturan-peringatan.md` Bagian 6, antrean WhatsApp, PDF bulanan |
| Pintu masuk | Caddy 2 (K27) | Satu port 80 untuk perangkat dan browser; HTTPS otomatis di VPS |
| Integrasi | httpx → WhatsApp Cloud API; Jinja2 + WeasyPrint → PDF | WeasyPrint sulit di Windows → backend selalu jalan di Docker |
| Autentikasi | Cookie sesi (disimpan di PostgreSQL) + peran untuk pengguna; kunci API per perangkat (disimpan sebagai SHA-256) | Kata sandi: argon2id |
| Tes backend | pytest, ruff | Termasuk tes kontrak: respons dicek terhadap `openapi.yaml` |
| Frontend | Next.js (App Router) + TypeScript, Tailwind, shadcn/ui, lucide | Satu aplikasi: `/dasbor` dan `/sensus` |
| Data di frontend | TanStack Query, Recharts, React Hook Form + Zod | |
| Kontrak di frontend | openapi-typescript + openapi-fetch | Tipe dibuat otomatis dari kontrak |
| Mock | MSW | Agent tampilan bekerja tanpa backend |
| PWA | Serwist + IndexedDB | P1 |
| Simulator | Skrip Python | 4 sentinel + penerima LoRa tiruan |
| Desain | FigCraft (alpha) + MCP (`figcraft-cli`) di WSL (K42) | Hanya `design/`; token akhir tetap di kode |
| Infrastruktur | Monorepo, Docker Compose (caddy, web, api, worker, db; simulator di profil `demo`), justfile, GitHub | CI GitHub Actions: P1 |

---

## 5. Arsitektur ringkas

```
            hotspot HP 2,4 GHz
[ESP32 + 3 sensor] --HTTP/JSON--+
[Simulator S2–S4]  -------------+--> [Caddy :80] --/api/*--> [api: ingest + mesin aturan] --> [PostgreSQL]
[HP: /sensus, /dasbor] ---------+          |                                                    ^
                                           +--lainnya--> [web: Next.js]                         |
                                [worker: jadwal, antrean WA (pratinjau | Cloud API), PDF] ------+
```

Rincian lengkap di `01-arsitektur.md`. Nanti penerima LoRa cukup menjadi satu pengirim tambahan ke endpoint yang sama, dengan payload yang sama.

---

## 6. Rencana kerja paralel dan jadwal

### 6a. Jalur

| Jalur | Pelaksana | Mulai | Pengganti selama jalur lain belum siap |
|---|---|---|---|
| A. Backend | Agent 1 (Claude Code) | Setelah kontrak terkunci | Simulator perangkat |
| B. Tampilan | Agent 2 (Claude Code) | Setelah kontrak + brief design | Mock API (MSW) dari OpenAPI + data contoh |
| B'. Desain | Agent desain (Claude Code + FigCraft MCP) | Setelah setup WSL (tiket D01) | Tema netral shadcn di web |
| C. Firmware dan rangkaian | Bryant | Hari ini (Wokwi), lalu saat barang datang | Server tiruan kecil penerima JSON |

**Aturan repo:** folder terpisah (`apps/api`, `apps/web`, `firmware`, `tools/simulator`, `design`); tiap agent di branch/worktree sendiri (`just agent <nama>`); `docs/`, `contracts/`, `fixtures/`, dan `whatsapp/` hanya diubah lewat Bryant (K40). Agent yang butuh perubahan kontrak menulis usulan di `docs/proposals/`, bukan langsung mengubah.

### 6b. Jadwal

| Tanggal | Kegiatan | Gerbang |
|---|---|---|
| 9–10 Des | Perancangan sistem → kontrak terkunci → setup repo WSL → Agent 1 (A01), Agent 2 (W01), agent desain (D01) mulai | Spesifikasi siap diserahkan |
| 10–11 Des | Brief design (token, daftar layar, status warna) dari hasil D01 | |
| Minggu ini | Bryant: akun Meta developer, nomor uji, nomor penerima, pengajuan template; firmware di Wokwi | |
| Saat barang tiba | Uji tiap sensor (JSN-SR04T paling awal), firmware kirim JSON | |
| ±16–17 Des | Integrasi: ESP32 sungguhan menggantikan simulator | **P0 ujung ke ujung; gladi teknis 1** |
| 17 Des–3 Jan | P1 paralel (Agent 1: WhatsApp, PDF, login, Docker; Agent 2: PWA sensus, poles tampilan) | Libur Natal 24–28 Des sebagai cadangan |
| 3 Jan | | **Pembekuan fitur** |
| 4 Jan–hari H | Perbaikan bug saja; dokumen anggota, slide; gladi bersama ×2 | 2× lulus berturut-turut |

---

## 7. Daftar hasil yang harus dibuat

| No | Kelompok | Hasil | Pembuat | Status |
|---|---|---|---|---|
| 1 | A. Spesifikasi | `00-brief.md` (isi Bagian 2 dokumen ini) | Claude | Terkunci |
| 2 | A | `01-arsitektur.md`: komponen, alur, topologi jaringan peragaan vs produksi | Claude | **Terkunci** (diperbarui K39) |
| 3 | A | `02-payload-perangkat.md` + `device-payload.schema.json` | Claude | **Terkunci** (diperjelas K29; berkas skema K41) |
| 4 | A | `03-model-data.md` (ERD + tabel) | Claude | **Terkunci** |
| 5 | A | `04-aturan-peringatan.md` + tabel kasus uji | Claude | **Terkunci** |
| 6 | A | `openapi.yaml` (48 operasi) + `check_contract.py` | Claude | **Terkunci** |
| 7 | A | `fixtures/` koperasi contoh berwaktu relatif + resolver dan pemeriksa rujukan | Claude | **Terkunci** |
| 8 | A | `05-pesan-whatsapp.md` (template, variabel, pemicu) + `whatsapp/` (sumber template, renderer, JSON pengajuan) | Claude | **Draf**; teks 8 template disetujui, template tren dan 2 tambahan menunggu |
| 9 | A | `06-rekap-ispo.md` | Claude | Belum |
| 10 | A | `07-skenario-peragaan.md` (uji penerimaan + cadangan) | Claude | Belum |
| 11 | B. Desain | Brief UI: daftar layar per peran, alur, aturan status warna | Claude | Bahan awal di `docs/design-inputs.md`; brief menunggu hasil D01 |
| 12 | B | Design token (tema Tailwind) | Claude / agent desain | Usulan lewat tiket D01 |
| 13 | B | Logo vektor SVG + favicon + versi ikon | Claude | Belum |
| 14 | B | Mockup 2–3 layar kunci | Agent desain (FigCraft) | **Tiket D01 siap** (K42) |
| 15 | C. Perlengkapan agent | `CLAUDE.md` akar repo | Claude | **Draf** (9 Des) |
| 16 | C | `CLAUDE.md` per folder (`apps/api`, `apps/web`, `firmware`, `design`) | Claude | **Draf** (9 Des) |
| 17 | C | Tiket kerja per agent (berurutan, dengan *definition of done* dan tes) | Claude | A01, W01, D01 siap; A02+/W02+ belum |
| 18 | D. Kode | api, web, firmware, simulator, seed, docker-compose, tes | Agent + Bryant | Kerangka repo + `compose.yaml` kerangka |
| 19 | E. Perangkat & akun | Proyek Wokwi + diagram rangkaian | Bryant | Belum |
| 20 | E | Foto rangkaian untuk lampiran RAB | Bryant | Setelah dirakit |
| 21 | E | Akun Meta developer, nomor uji, 5 nomor penerima, pengajuan template | Bryant | **Minggu ini** |
| 22 | F. Kelompok | Dokumen penjelasan untuk anggota (berdiri sendiri) | Claude | Minggu ke-4 |
| 23 | F | Slide peragaan | Kelompok | Minggu ke-4 |
| 24 | F | Skrip peragaan + pembagian peran saat tampil | Claude + Bryant | Minggu ke-4 |
| 25 | C | Skrip setup WSL (`setup-tarupala.sh`, `scripts/setup-wsl.sh`): alat, FigCraft + MCP, repo, `just check-spec` | Claude | **Selesai** (9 Des) |

---

## 8. Temuan dari pemeriksaan RAB (9 Des 2026)

Angka pokok RAB sudah dihitung ulang dengan kode dan cocok (selisih ±1 rupiah karena pembulatan, sesuai catatan RAB): alat Rp6.373.635, HPP awal Rp9.473.739, belanja tahun 1 Rp11.099.757, marjin Rp4.216.068, titik impas 7/24/39, balik modal 15,4 bulan.

| No | Temuan | Dampak | Tindakan |
|---|---|---|---|
| T1 | Tautan Lampiran 1 no. 1 ("Heltec WiFi LoRa 32 V3 Rp515.000") mengarah ke **LilyGO TTGO LoRa32 V2.1 versi 433/915 MHz** (chip SX1276, bukan SX1262; bukan ESP32-S3) | Harga Rp515.000 di 5 baris RAB dan Skema LoRa belum pasti milik papan yang benar; varian 433 MHz di luar pita 920–923 MHz | Tidak diralat di RAB. Siapkan jawaban bila ditanya; cek tautan di browser sebelum pengadaan alat lapangan |
| T2 | Daftar Skema Satu Papan tidak memuat resistor pembagi tegangan | ECHO JSN-SR04T bertegangan 5 V, pin ESP32 hanya tahan 3,3 V | Siapkan 2–3 resistor (mis. 1 kΩ + 2 kΩ) |
| T3 | JSN-SR04T punya zona buta ±20–25 cm dan pantulan di wadah sempit | Langkah "air >40 cm dari sensor" butuh jarak total ±60 cm, padahal ember 20 L tingginya ±37 cm | Rancang penyangga sensor; uji paling awal setelah barang datang |
| T4 | Tautan Lampiran 1 no. 20 (pipa galvanis) bertuliskan "hanya untuk area Jogja" | Tidak berpengaruh ke percontohan | Dicatat saja |
| T5 | RAB mengutip tarif WhatsApp dari ChatMaxima (sumber kedua) | Paket menandainya "Meta ✓" | Bila dirujuk lagi, kutip kartu tarif Meta langsung |
| T6 | Warna logo terukur (#084125 / #629320) berbeda dari usulan brief (#1F4D3A / #8DBF5A); #629320 cukup kekuningan | Bisa tertukar dengan status Kuning di dasbor | Dibahas di brief design (masuk tiket D01) |

---

## 9. WhatsApp Cloud API: hasil cek (✓ dokumen Meta, dibaca 9 Des 2026)

- Saat mulai memakai Cloud API, Meta otomatis membuat nomor bisnis uji yang bisa mengirim pesan gratis ke **paling banyak 5 nomor penerima** yang didaftarkan.
- Akun dan nomor uji **tidak memerlukan metode pembayaran** untuk mengirim template message.
- Template buatan sendiri harus **ditinjau Meta dulu**; lama tinjauan tidak pasti → ajukan di minggu pertama.
- Token sementara kedaluwarsa dalam 24 jam → butuh token *system user* permanen (tahap P1).
- **Cadangan bila template belum disetujui:** penerima membalas pesan dulu sebelum peragaan, sehingga jendela layanan 24 jam terbuka dan sistem boleh mengirim teks bebas.
- Konsekuensi untuk peragaan: pesan Kuning/Merah bisa benar-benar masuk ke HP Bryant, presenter, atau dosen dengan biaya Rp0. Butuh internet di lokasi peragaan.

Sumber: Meta for Developers, "WhatsApp Cloud API – Get Started" dan "About the WhatsApp Business Platform".

---

## 10. Hal yang masih terbuka

| No | Butir | Keterangan |
|---|---|---|
| O6 | Tanggal pasti peragaan | Menggeser jadwal Bagian 6b bila perlu |

O1 diputuskan 9 Des 2026 malam (K42: FigCraft lewat MCP, tidak di jalur kritis). O2–O5, O7, dan O8 diputuskan 9 Des 2026 (K24, K21, K16, K19, K29, K30).

---

## 11. Urutan kerja berikutnya

1. Jalankan `setup-tarupala.sh` di WSL → `just doctor` dan `just check-spec` lolos.
2. Mulai tiga sesi paralel: `just design` (D01), `just agent api` (A01), `just agent web` (W01).
3. Putuskan template tren dan dua tambahan di `05-pesan-whatsapp.md` Bagian 12 → kunci 05. Bryant mengajukan template ke Meta minggu ini (05 Bagian 9).
4. `06-rekap-ispo.md`, lalu `07-skenario-peragaan.md`.
5. Dari hasil D01: brief UI + token final + logo vektor (kelompok B).
6. Tiket A02+ dan W02+ per alur P0 (ingest → aturan → dasbor → sensus → rekap).

Setiap bagian ditunjukkan dulu kepada Bryant untuk disetujui sebelum lanjut ke bagian berikutnya.
