# Spesifikasi Aturan Peringatan

**Status:** TERKUNCI (9 Desember 2026). Keputusan yang dipakai: K16–K24, K26, dan K37 di `00-brief-dan-rencana-kerja.md`. · **Pemilik:** Bryant
**Dipakai oleh:** mesin aturan di backend (Agent 1), tampilan status dan peringatan (Agent 2), serta `05-pesan-whatsapp.md`, `06-rekap-ispo.md`, `07-skenario-peragaan.md`.
**Rujukan:** Paket Konteks Bagian 7b (nilai bawaan), `02-payload-perangkat.md` (normalisasi data), `03-model-data.md` (tabel `alerts` dan `cooperative_settings`).

Konvensi: nama jenis, field, dan parameter berbahasa Inggris (K13). Status angka: **✓** teks asli sudah dibaca, **⚠** baru dari sumber kedua, **[H]** asumsi yang diuji di uji lapangan.

---

## 1. Prinsip

1. **Sensus memicu Merah, tangkapan memicu Kuning.** Hitungan sentinel hanya tanda awal. Tindakan pengendalian diputuskan dari kerusakan (Paket 7b, D5).
2. **Dua golongan.** *Peringatan* (`yellow`, `red`) harus ditindaklanjuti dan ditutup oleh orang. *Pemberitahuan* (`info`) selesai sendiri begitu syaratnya terpenuhi.
3. **Satu kejadian, satu objek, satu pesan.** Selama peringatan masih terbuka, pemicu ulang hanya memperbarui angkanya. Pesan hanya dikirim saat peringatan dibuat atau naik tingkat.
4. **Bisa ditelusuri.** Setiap peringatan menyimpan angka pemicu dan ambang yang berlaku saat itu.
5. **Tidak mengarang ambang.** Aturan yang ambangnya belum bersumber disiapkan di kode, tetapi nonaktif.
6. **Kuning dan merah hanya untuk peringatan.** Pemberitahuan dan status operasional tidak memakai kedua warna itu, di dasbor maupun di pesan.

---

## 2. Ringkasan jenis

| `type` | Level | Lingkup | Pemicu ringkas | Ditutup | `message_type` | Tahap | Status |
|---|---|---|---|---|---|---|---|
| `catch_yellow` | yellow | koperasi | Rata-rata tangkapan sentinel minggu berjalan >10/perangkap, ATAU tren naik dengan syarat | Manual | `alert_yellow_red` | Ambang P0, tren P1 | ⚠/[H] |
| `census_red` | red | blok | Sensus: ≥5% pelepah segar rusak ATAU ≥5 pokok terserang/ha | Manual | `alert_yellow_red` | P0 | ✓ |
| `peat_water_low` | yellow → red | titik pantau gambut | 2 bacaan berturut-turut ≥35 cm (yellow) atau >40 cm (red) di bawah permukaan gambut | Manual | `alert_yellow_red` | P0 | ✓ (40 cm), [H] (35 cm, 2 bacaan) |
| `high_risk_period` | info | blok | Masuk bulan ke-14–18 atau ke-24–28 setelah tumbang | Otomatis saat keluar jendela | `risk_period_notice` | P1 | ✓ |
| `wet_week` | info | koperasi | Hujan minggu berjalan ≥ `wet_week_min_mm` saat ada blok di masa rawan | Otomatis akhir minggu | `risk_period_notice` | P1, **nonaktif** | ⚠ |
| `census_due` | info | blok | 30 hari sejak sensus terakhir | Otomatis saat sensus blok masuk | `census_reminder` | P1 | ✓ |
| `pheromone_due` | info | blok | 7 hari sebelum genap 8 minggu sejak feromon terakhir diganti | Otomatis saat penggantian dicatat | `pheromone_reminder` | P1 | ✓ (8 minggu), [H] (7 hari) |
| `device_offline` | info | perangkat | Tidak ada data lebih dari max(2 × interval kirim, 30 detik) | Otomatis saat data masuk lagi | ditentukan di 05 (sementara dasbor saja) | P1 | [H] |

**Hujan:** akumulasi mm (harian dan mingguan) dihitung untuk dasbor dan rekap, tetapi tidak memicu peringatan selain `wet_week`. Peringatan kering belum dibuat karena ambangnya belum ditetapkan (Paket Bagian 12 no. 8).

---

## 3. Definisi bersama

### 3a. Waktu dan minggu

- **Minggu** = minggu ISO (Senin 00.00 sampai Minggu 23.59) di zona waktu koperasi (`cooperatives.timezone`). Kodenya `YYYY-Www`; misalnya `2026-W51` = 14–20 Des 2026.
- **Minggu berjalan** = jumlah sejak Senin 00.00 minggu ini sampai saat evaluasi. Untuk tangkapan, jumlah ini hanya bisa naik. Jadi begitu melewati ambang, minggu itu pasti melewati ambang, dan peringatan tidak perlu menunggu minggu selesai.
- **Minggu selesai** dipakai aturan tren dan dihitung Senin 00.05 untuk minggu sebelumnya.
- **Waktu data** = `readings.measured_at` (waktu efektif, 02 langkah 4). Karena perangkat mengirim penghitung kumulatif, tangkapan selama perangkat offline tercatat pada waktu kiriman berikutnya. Di sekitar pergantian minggu, sebagian tangkapan bisa masuk ke minggu berikutnya. Batasan ini diterima.

### 3b. Perangkat offline

Perangkat dianggap offline bila `now − last_seen_at > max(device_offline_factor × interval, device_offline_min_s)`.

- `interval` = `devices.report_interval_s` bila diisi; selain itu 5 detik bila `demo_mode = true`; selain itu `cooperative_settings.report_interval_s`.
- Dengan nilai bawaan: **48 jam** di mode lapangan, **30 detik** di mode peragaan.
- Perangkat yang belum pernah mengirim memakai `devices.created_at` sebagai pengganti `last_seen_at`.
- Hanya perangkat `is_active = true` yang diperiksa.
- Titik pantau tanpa pemetaan aktif, atau yang perangkatnya `is_active = false`, dihitung **offline** (K49). Penakar hujan dan sumur gambut ditandai simulasi bila perangkat pemetaan aktifnya simulasi.

Definisi ini dipakai oleh `device_offline` (4.9) dan oleh penyebut rata-rata tangkapan (3c). Nilainya dihitung langsung dari `last_seen_at`, bukan dari tabel `alerts`.

### 3c. Rata-rata tangkapan per perangkap

- **Minggu berjalan:** total tangkapan dibagi jumlah titik pantau `kind = sentinel` yang aktif dan perangkatnya tidak offline saat evaluasi. Sentinel yang online tetapi belum menangkap apa pun minggu ini dihitung 0.
- **Minggu selesai:** dibagi jumlah sentinel aktif yang punya minimal satu baris `readings` (`kind = catch`, nilai 0 pun dihitung) di minggu itu.
- Bila penyebutnya 0, aturan tidak dijalankan. Bila penyebutnya 1, aturan tetap dijalankan dengan `evidence.low_coverage = true`.
- Sentinel yang offline dicatat di `evidence.offline_points`, supaya pembaca tahu rata-rata itu berasal dari berapa sentinel.
- **Sentinel simulasi** (`points[].simulated`, `simulated_points`): perangkat pemetaan aktifnya simulasi, **atau** ada tangkapan lebih dari 0 minggu ini dari perangkat simulasi. Bacaan titik awal 0 dari riwayat tidak membuat sentinel menjadi simulasi (K49).
- Definisi rata-rata, online, dan simulasi di bagian ini dipakai bersama oleh aturan 4.1, ringkasan dasbor (`getOverview`), dan grafik mingguan (`getCatchWeeklySeries`), sehingga angka di Beranda selalu sama dengan angka di peringatan (K49).

### 3d. Parameter (`cooperative_settings`)

| Parameter | Bawaan | Status | Dipakai di |
|---|---|---|---|
| `catch_yellow_per_trap_week` | 10 | ⚠/[H] | 4.1 |
| `catch_rising_weeks` | 2 | [H] | 4.2 (jumlah kenaikan berturut-turut) |
| `catch_rising_min_growth_pct` | 50 | [H], baru | 4.2 |
| `catch_rising_min_avg` | 5 | [H], baru | 4.2 |
| `census_red_frond_pct` | 5 | ✓ | 4.3 |
| `census_red_palms_per_ha` | 5 | ✓ | 4.3 |
| `peat_max_depth_cm` | 40 | ✓ PP 57/2016 | 4.4 |
| `peat_warning_margin_cm` | 5 | [H] | 4.4 |
| `peat_confirm_readings` | 2 | [H], baru | 4.4 |
| `wet_week_min_mm` | `null` (nonaktif) | ⚠, baru | 4.6 |
| `census_interval_days` | 30 | ✓ | 4.7 |
| `pheromone_interval_weeks` | 8 | ✓ | 4.8 |
| `pheromone_lead_days` | 7 | [H], baru | 4.8 |
| `device_offline_factor` | 2 | [H], baru | 3b |
| `device_offline_min_s` | 30 | [H], baru | 3b |
| `report_interval_s`, `demo_mode` | 86400, `false` | — | 3b |

Jendela masa rawan (bulan ke-14–18 dan ke-24–28) adalah **konstanta di kode**, bukan pengaturan, karena berasal dari sumber ilmiah (Noor Hisham dkk. 2013 ✓).

Mengubah pengaturan tidak mengevaluasi ulang data lama. Nilai baru berlaku sejak evaluasi berikutnya, dan peringatan lama tetap membawa ambang lamanya di `evidence.thresholds`.

---

## 4. Aturan per jenis

Setiap aturan menghasilkan niat dengan `dedupe_key` (siapa yang sama) dan `period_key` (periode mana). Keduanya dipakai lapisan penerap di Bagian 5b.

### 4.1 `catch_yellow` dari ambang (P0)

- **Dievaluasi:** setiap kali data tangkapan masuk (02 langkah 8).
- **Pemicu:** rata-rata minggu berjalan (3c) **lebih dari** `catch_yellow_per_trap_week`. Tepat 10,0 belum memicu.
- **Kunci:** `dedupe_key = catch_yellow:<cooperative_id>`, `period_key = <minggu ISO>`. Paling banyak satu Kuning per minggu.
- **Lingkup:** koperasi (`block_id` dan `monitoring_point_id` kosong). Judul, pesan, dan dasbor menyebut sentinel tertinggi (`top_point`) sebagai tempat cek pertama, misalnya "Rata-rata 10,3 ekor/perangkap; tertinggi S1 blok B3 (13). Cek tanaman di sekitar S1 minggu ini."
- **evidence:**

```json
{
  "trigger": ["level"],
  "week": "2026-W51",
  "avg_per_trap": 10.25,
  "thresholds": {"catch_yellow_per_trap_week": 10},
  "points": [
    {"code": "S1", "block": "B3", "catch": 13, "simulated": false},
    {"code": "S2", "block": "B4", "catch": 9, "simulated": true}
  ],
  "top_point": "S1",
  "simulated_points": ["S2", "S3", "S4"],
  "offline_points": [],
  "low_coverage": false
}
```

- **Sentinel tunggal di atas ambang** (rata-rata belum lewat) bukan peringatan. Status sentinel di API memberi `above_threshold: true`, dan dasbor memberi penanda netral (bukan kuning) di kartu sentinel itu.

### 4.2 `catch_yellow` dari tren (P1)

- **Dievaluasi:** Senin 00.05 waktu koperasi, atas minggu-minggu yang sudah selesai, memakai rata-rata minggu selesai (3c). Dengan n = `catch_rising_weeks` (bawaan 2) dan W = minggu yang baru selesai, minggu yang dipakai adalah W−n sampai W.
- **Pemicu** (semua harus benar):
  1. rata-rata naik n kali berturut-turut: a(W−2) < a(W−1) < a(W). Naik berarti lebih besar; angka sama tidak dihitung naik;
  2. a(W) ≥ a(W−n) × (1 + `catch_rising_min_growth_pct` / 100), yaitu naik minimal 50% dari awal;
  3. a(W) ≥ `catch_rising_min_avg` (5 ekor).
- Bila salah satu minggu tidak punya data sentinel, aturan tidak dijalankan.
- **Kunci:** sama dengan 4.1, dengan `period_key` = W. Tren dan ambang berbagi batas "paling banyak satu Kuning per minggu". Bila Kuning ambang untuk W masih terbuka, tren hanya menambahkan `"rising"` ke `trigger` di `latest_evidence`.
- **evidence tambahan:** `"trigger": ["rising"]`, `"weeks": ["2026-W49","2026-W50","2026-W51"]`, `"avgs": [3.0, 4.0, 5.0]`, `"growth_pct": 66.7`. Nilai `growth_pct` = `null` bila a(W−n) = 0.
- **Alasan syarat 2 dan 3:** tanpa keduanya, aturan menyala ±7 kali setahun di kebun yang populasinya datar (Lampiran A). Syarat ini mengubah nilai bawaan Paket 7b yang dikunci dan sudah disetujui Bryant (K17).

### 4.3 `census_red` (P0)

- **Dievaluasi:** saat isian sensus diterima server, termasuk kiriman tertunda dari antrean luring. Evaluasi hanya dijalankan untuk isian **baru**; kiriman ulang isian yang sama (UUID sama, CR-07) tidak memanggil aturan lagi, sehingga `trigger_count` Merah yang terbuka tidak bertambah (K49).
- **Masukan:** nilai turunan `damaged_frond_pct` dan `attacked_palms_per_ha` di `census_surveys`, yang dihitung server dari angka mentah isian (K24; rumus di 03). `damaged_frond_pct` bernilai `null` bila tidak ada pelepah yang diamati.
- **Pemicu:** `damaged_frond_pct ≥ census_red_frond_pct` ATAU `attacked_palms_per_ha ≥ census_red_palms_per_ha`. Nilai `null` (mis. pelepah tidak diamati) dilewati, dan syarat lainnya tetap diperiksa.
- **Kunci:** `dedupe_key = census_red:<block_id>`, `period_key = <census_survey_id>`. Paling banyak satu Merah per isian sensus. Isian yang terkirim dua kali dari antrean HP (UUID sama) tidak membuat Merah kedua.
- **evidence:**

```json
{
  "survey_id": "…",
  "surveyed_at": "2026-12-16",
  "damaged_frond_pct": null,
  "attacked_palms_per_ha": 6.0,
  "triggered_by": ["attacked_palms_per_ha"],
  "thresholds": {"census_red_frond_pct": 5, "census_red_palms_per_ha": 5}
}
```

- Bila Merah blok itu masih terbuka dan sensus baru masih di atas ambang, hanya `latest_evidence` yang diperbarui.

### 4.4 `peat_water_low` (P0)

- **Dievaluasi:** setiap kali data muka air (`readings.kind = water_depth_cm`) masuk untuk titik itu. Hanya titik `kind = peat_well` yang aktif.
- **Garis peringatan** = `peat_max_depth_cm − peat_warning_margin_cm` = 35 cm. Zona tiap bacaan:

| Zona | Kedalaman muka air di bawah permukaan gambut |
|---|---|
| `safe` (aman) | < 35 cm, termasuk nilai negatif (tergenang; banjir di luar lingkup) |
| `near_limit` (mendekati) | 35–40 cm |
| `over_limit` (melewati batas) | > 40 cm |

- **Pemicu:** `peat_confirm_readings` (2) bacaan terakhir semuanya di zona `near_limit` atau `over_limit`. Level = **red** bila semuanya `over_limit`; selain itu **yellow**.
- **Kunci:** `dedupe_key = peat_water_low:<monitoring_point_id>`, `period_key = null`.
- **Naik tingkat:** bila yellow masih terbuka dan pemicu red terpenuhi, peringatan yang sama naik ke red, `escalated_at` diisi, dan pesan baru dikirim. Level tidak pernah turun selama terbuka.
- **Siaga ulang** (dihitung di fungsi aturan): bila tidak ada peringatan terbuka untuk titik ini, peringatan baru hanya dibuat bila (a) titik ini belum pernah punya peringatan, atau (b) ada bacaan `safe` sesudah `last_triggered_at` peringatan sebelumnya. Jadi bila pengurus menutup peringatan saat air masih di bawah batas, peringatan baru tidak muncul sampai air sempat kembali aman.
- Kedalaman dan zona terkini **selalu tampil** di kartu titik pantau, terlepas dari ada tidaknya peringatan.
- Bila bacaan pemicu berada di zona berbeda (mis. 38 dan 42), `evidence.zone` = zona **bacaan terakhir** (sama dengan `keterangan` di 05 §3.2) (K49).
- Bila salah satu bacaan pemicu berasal dari perangkat simulasi (mode cadangan), `evidence` diberi `simulated_points: [<kode titik>]`; bila tidak, field ini tidak ada. Pesan memakai `sumber` dari sini (05 §3.2, K49).
- **evidence:**

```json
{
  "readings": [
    {"measured_at": "2026-12-16T09:20:05+07:00", "depth_cm": 36.0},
    {"measured_at": "2026-12-16T09:20:10+07:00", "depth_cm": 37.0}
  ],
  "zone": "near_limit",
  "thresholds": {"peat_max_depth_cm": 40, "peat_warning_margin_cm": 5, "peat_confirm_readings": 2}
}
```

### 4.5 `high_risk_period` (P1)

- **Dievaluasi:** harian 06.00 waktu koperasi untuk semua blok, serta langsung saat blok dibuat atau `felling_date` diubah.
- **Jendela**, dihitung dengan penambahan bulan kalender. Bila tanggalnya tidak ada di bulan tujuan, dipakai akhir bulan; misalnya 31 Jan 2025 + 13 bulan = 28 Feb 2026.
  - jendela `14-18`: `felling_date + 13 bulan` ≤ hari ini < `felling_date + 18 bulan`
  - jendela `24-28`: `felling_date + 23 bulan` ≤ hari ini < `felling_date + 28 bulan`
- "Bulan ke-14–18" dibaca sebagai urutan bulan (K23): bulan ke-14 dimulai saat 13 bulan penuh berlalu. Pembacaan ini sebulan lebih lebar dan lebih aman daripada "setelah 14 bulan berlalu".
- **Bulan ke-N** (untuk judul dan pesan) = jumlah bulan penuh sejak tumbang + 1.
- **Contoh:** tumbang 15 Okt 2025 → jendela pertama 15 Nov 2026 s.d. 14 Apr 2027; jendela kedua 15 Sep 2027 s.d. 14 Feb 2028.
- **Kunci:** `dedupe_key = high_risk_period:<block_id>`, `period_key = 14-18` atau `24-28`. Tiap jendela memicu satu pemberitahuan per blok seumur hidup blok itu.
- **Tidak dipicu ulang (K57):** selama pemberitahuan terbuka dengan kunci yang sama, evaluasi harian berikutnya tidak mengubah apa pun (`trigger_count` tetap 1).
- Blok yang didaftarkan saat sudah di tengah jendela langsung mendapat pemberitahuan dengan bulan ke-N yang sesuai.
- **Ditutup** otomatis pada evaluasi harian pertama setelah jendela berakhir, tanpa pesan.
- Ambang lain tidak berubah selama masa rawan.
- **evidence:** `{"window": "14-18", "month_no": 14, "felling_date": "2025-10-15", "starts_on": "2026-11-15", "ends_on": "2027-04-14"}`.

### 4.6 `wet_week` (P1, nonaktif)

- Hanya berjalan bila `wet_week_min_mm` tidak `null`. Bawaannya `null` sampai naskah Norman & Basri (2004) dibaca dan ambangnya diambil dari sana (K20).
- **Dievaluasi:** saat data hujan masuk.
- **Pemicu:** hujan minggu berjalan ≥ `wet_week_min_mm` DAN minimal satu blok koperasi sedang di jendela masa rawan. Hujan minggu berjalan = rata-rata total mm minggu berjalan dari semua penakar aktif koperasi.
- **Kunci:** `dedupe_key = wet_week:<cooperative_id>`, `period_key = <minggu ISO>`.
- **Isi:** perketat pengecekan ferotrap di blok yang sedang rawan. Ambang Kuning tidak berubah.
- **evidence:** total mm, ambang, dan daftar blok yang sedang di masa rawan.
- **Ditutup** otomatis Senin 00.05 (minggunya selesai).

### 4.7 `census_due` (P1)

- **Dievaluasi:** harian 06.00, per blok.
- **Jatuh tempo** = `surveyed_at` sensus terakhir blok itu + `census_interval_days`. Blok yang belum pernah disensus dianggap jatuh tempo hari ini.
- **Pemicu:** hari ini ≥ jatuh tempo.
- **Kunci:** `dedupe_key = census_due:<block_id>`, `period_key = <tanggal jatuh tempo>`.
- **Tidak dipicu ulang (K57):** selama pemberitahuan terbuka dengan kunci yang sama, evaluasi harian berikutnya tidak mengubah apa pun (`trigger_count` tetap 1).
- **Ditutup** otomatis saat sensus blok itu diterima server, tanpa pesan.
- **Contoh:** sensus terakhir 20 Nov 2026 → pengingat 20 Des 2026.

### 4.8 `pheromone_due` (P1)

- **Dievaluasi:** harian 06.00, per blok.
- **Dasar** = tanggal terbaru dari tindakan `pheromone_replaced` di blok itu atau `pheromone_replaced` tingkat koperasi (`block_id = null`, artinya semua blok).
- **Jatuh tempo** = dasar + `pheromone_interval_weeks`. Pengingat muncul mulai jatuh tempo − `pheromone_lead_days`, memberi waktu untuk memesan Feromonas dari PPKS.
- Blok tanpa catatan penggantian langsung mendapat pengingat. Karena itu, saat koperasi didaftarkan, tanggal pemasangan feromon terakhir dicatat sebagai tindakan.
- **Kunci:** `dedupe_key = pheromone_due:<block_id>`, `period_key = <tanggal jatuh tempo>` (atau `none` bila belum ada catatan).
- **Tidak dipicu ulang (K57):** selama pemberitahuan terbuka dengan kunci yang sama, evaluasi harian berikutnya tidak mengubah apa pun (`trigger_count` tetap 1).
- **Ditutup** otomatis saat `pheromone_replaced` untuk blok itu atau tingkat koperasi dicatat setelah pengingat dibuat.
- **Contoh:** diganti 20 Okt 2026 → jatuh tempo 15 Des 2026 → pengingat 8 Des 2026.
- Beberapa blok yang jatuh tempo di hari yang sama digabung dalam satu pesan; aturannya di 05.

### 4.9 `device_offline` (P1)

- **Dievaluasi:** tiap 10 detik (pemeriksaan ringan atas `devices.last_seen_at`), dengan definisi offline di 3b.
- **Lingkup:** perangkat (papan), bukan titik pantau. Di percontohan satu papan membawa S1, H1, dan G1 sekaligus, jadi evidence mencantumkan semua titik pantau yang terdampak.
- **Kunci:** `dedupe_key = device_offline:<device_id>`, `period_key = <last_seen_at>`, sehingga satu pemberitahuan dibuat per kejadian putus.
- **Tidak dipicu ulang (K51):** selama pemberitahuan terbuka dengan `dedupe_key` dan `period_key` yang sama, pemeriksaan berikutnya tidak mengubah apa pun (tanpa `trigger_count` +1, `last_triggered_at`, atau `latest_evidence`). `trigger_count` tetap 1 dan `last_triggered_at` sama dengan saat dibuat.
- **Ditutup** otomatis saat perangkat mengirim data lagi, atau saat perangkat dinonaktifkan (`is_active = false`).
- **Judul:** "TRP-D01 tidak mengirim data sejak 09.12" atau, untuk perangkat yang belum pernah mengirim, "TRP-D01 belum pernah mengirim data".
- **Pesan:** sementara tampil di dasbor saja. Penerima WhatsApp-nya diputuskan di 05.
- **Alasan:** kalimat pembeda Tarupala adalah memastikan pemantauan benar-benar berjalan, dan sentinel yang mati adalah kegagalan pemantauan paling dasar (K19).

---

## 5. Siklus hidup dan penyaringan ganda

### 5a. Status dan siapa yang menutup

Alur status: `open → acknowledged → resolved` (K4). `acknowledged` berarti sudah dilihat dan sedang ditangani; langkah ini boleh dilewati.

| Golongan | Yang menutup | Syarat |
|---|---|---|
| Peringatan (`yellow`, `red`) | Pengguna berperan `manager`, `ics_officer`, atau `tarupala_admin` (sesuai `x-roles` `resolveAlert`); `field_officer` tidak (K33) | `resolution_note` wajib. Dasbor menawarkan pencatatan tindakan (`actions`) yang terhubung ke peringatan, tetapi tidak mewajibkannya |
| Pemberitahuan (`info`) | Sistem (`resolved_by = null`) dengan catatan otomatis, mis. "Sensus blok B3 diterima 16 Des" | Syarat penutupan ada di tiap aturan. `tarupala_admin` boleh menutup manual dengan catatan (mis. perangkat dibongkar) |

Peringatan yang **masih terbuka di akhir bulan** masuk rekap ISPO sebagai "belum ditindaklanjuti" (rincian di 06). Tujuannya agar janji Tarupala, yaitu pemantauan yang ditindaklanjuti dan tercatat, terlihat jujur di laporan.

### 5b. Lapisan penerap

Fungsi aturan menghasilkan *niat* (Bagian 7). Lapisan penerap memproses tiap niat `raise` dalam satu transaksi:

1. Cari peringatan **terbuka** (status ≠ `resolved`) dengan `dedupe_key` yang sama.
   - Ada, dan level niat **lebih tinggi** → naikkan `level`, ganti `title` dengan judul niat baru, isi `escalated_at`, perbarui `latest_evidence` dan `last_triggered_at`, tambah `trigger_count`, **kirim pesan**. `evidence` awal tetap (K49).
   - Ada, dan level sama atau lebih rendah → perbarui `latest_evidence` dan `last_triggered_at`, tambah `trigger_count`. **Tanpa pesan.**
   - Ada, jenisnya `device_offline`, `high_risk_period`, `census_due`, atau `pheromone_due`, dan `period_key` sama → **tidak berubah** (K51, K57).
2. Tidak ada yang terbuka, tetapi sudah ada peringatan (status apa pun) dengan `dedupe_key` dan `period_key` yang sama → **abaikan**.
3. Selain itu → buat peringatan baru (`evidence` = `latest_evidence` = angka saat ini, termasuk `points`, `trigger_count` = 1), **kirim pesan**.

Niat `resolve` menutup peringatan terbuka dengan `dedupe_key` yang sama: `resolved_at` diisi, `resolved_by = null`, `resolution_note` dari niat, tanpa pesan.

Dua indeks unik menjaga aturan ini bila dua evaluasi berjalan bersamaan:
- `(cooperative_id, dedupe_key)` untuk baris dengan status ≠ `resolved`;
- `(cooperative_id, dedupe_key, period_key)` untuk baris dengan `period_key` terisi.

Bila penyisipan gagal karena indeks unik, penerap mengulang dari langkah 1.

### 5c. Kebijakan pesan

| Kejadian | Pesan dikirim? |
|---|---|
| Peringatan atau pemberitahuan dibuat | Ya (kecuali `device_offline`, sementara) |
| Naik tingkat yellow → red | Ya |
| Pemicu ulang pada peringatan yang masih terbuka | Tidak |
| Ditutup, otomatis maupun manual | Tidak |

- Penerima dipilih dari `recipients.subscribed_types` sesuai `message_type` di Bagian 2. Template, variabel, dan penggabungan pesan ada di 05.
- Peringatan yang angkanya memuat data perangkat simulasi (`evidence.simulated_points` tidak kosong) diberi penanda simulasi di dasbor dan di pesan (K9).
- Pengiriman WhatsApp masuk antrean, sehingga tidak menahan respons `POST /api/v1/ingest`.

---

## 6. Jadwal evaluasi

| Pemicu | Aturan yang dijalankan |
|---|---|
| Data perangkat diterima (02 langkah 8) | 4.1 bila ada tangkapan · 4.4 untuk titik gambut terdampak · 4.6 bila ada hujan dan aktif · penutupan 4.9 |
| Isian sensus diterima | 4.3 · penutupan 4.7 |
| Tindakan dicatat | penutupan 4.8 |
| Blok dibuat atau `felling_date` diubah | 4.5 untuk blok itu |
| Tiap 10 detik | 4.9 |
| Harian 06.00 waktu koperasi | 4.5 (masuk dan keluar jendela) · 4.7 · 4.8 |
| Mingguan Senin 00.05 waktu koperasi | 4.2 · penutupan 4.6 |
| Admin menekan "Jalankan evaluasi sekarang" (hanya saat `demo_mode`) | Evaluasi harian dan mingguan dengan `now` saat itu |

- Tugas berkala dijalankan kontainer `worker` dengan APScheduler (K26, `01-arsitektur.md` Bagian 3d). Tombol admin "Jalankan evaluasi sekarang" dijalankan langsung oleh api memakai service yang sama.
- Bila server mati saat jadwal lewat, tugas harian dan mingguan dijalankan sekali begitu server menyala. Ini aman karena `period_key` membuat semua aturan bisa dijalankan ulang tanpa menggandakan peringatan.

---

## 7. Bentuk kode

Aturan ditulis sebagai **fungsi murni**: tanpa akses basis data dan tanpa membaca jam sistem.

```python
def evaluate_catch_level(snap: CatchSnapshot, settings: Settings, now: datetime) -> list[AlertIntent]: ...
def evaluate_catch_rising(snap: CatchHistory, settings: Settings, now: datetime) -> list[AlertIntent]: ...
def evaluate_peat(snap: PeatSnapshot, settings: Settings, now: datetime) -> list[AlertIntent]: ...
# satu fungsi per aturan di Bagian 4

@dataclass(frozen=True)
class AlertIntent:
    action: Literal["raise", "resolve"]
    type: AlertType
    level: Literal["info", "yellow", "red"] | None   # None untuk resolve
    dedupe_key: str
    period_key: str | None
    cooperative_id: UUID
    block_id: UUID | None
    monitoring_point_id: UUID | None
    device_id: UUID | None
    title: str                       # bahasa Indonesia, untuk dasbor
    evidence: dict
    resolution_note: str | None = None
```

- **Pengambil data** (repository) menyusun snapshot dari basis data, termasuk status peringatan terakhir yang dibutuhkan aturan siaga ulang 4.4. **Fungsi aturan** hanya menghitung. **Lapisan penerap** (5b) menyimpan dan mengantrekan pesan.
- `now` selalu dioper dari luar. Tes memakai waktu tetap, sedangkan mode peragaan memakai jam server.
- Tabel kasus uji di Bagian 9 ditulis ulang sebagai `pytest.mark.parametrize`. Kolom kondisi menjadi snapshot, dan kolom hasil menjadi `assert`. Kelompok PN menguji lapisan penerap dengan basis data tes.

---

## 8. Tampilan dan peragaan

### 8a. Untuk tampilan (Agent 2 dan brief design)

- **Kartu sentinel:** tangkapan minggu berjalan, penanda netral bila `above_threshold`, label "simulasi" bila perangkatnya simulasi, serta status offline.
- **Kartu titik gambut:** kedalaman terkini dan zonanya, selalu tampil.
- **Daftar peringatan:** Kuning dan Merah memakai warna status, sedangkan pemberitahuan memakai gaya netral. Setiap kartu di daftar menampilkan tingkat, judul pendek, satu kalimat tindakan (tempat yang dicek: blok, titik, atau `top_point`), dan label "simulasi" bila `involves_simulated`.
- **Rincian peringatan:** menampilkan tindakan di paling atas, lalu satu angka utama dengan batasnya. Angka saat dibuat (`evidence`), angka terakhir (`latest_evidence`), jumlah pemicu (`trigger_count`), dan teks pesan WhatsApp tetap ada di layar ini, boleh dalam baris yang bisa dibuka. Tombol tutup dengan catatan (pilihan cepat + kolom teks bebas) ada di layar rincian, hanya untuk peran yang boleh menutup (K33).
- **Pratinjau pesan:** di desktop dan Mode panggung, Beranda menampilkan panel "Pesan terakhir" (1–3 pesan dari `overview.latest_notifications`) tanpa ketukan; di HP pesan ada di layar Pesan dan di lipatan rincian peringatan (K28, K43). Petugas tidak melihat teks pesan (K46).
- **Kuning tingkat koperasi** menyebut `top_point` sebagai tempat cek pertama.

### 8b. Peta ke skenario peragaan (Paket Bagian 10)

| Langkah | Aturan | Kasus uji | Syarat data dan catatan |
|---|---|---|---|
| 2. Jatuhkan benda → Kuning | 4.1 | KL-01 | S2–S4 (simulasi) sudah berisi 9, 10, dan 9 ekor minggu ini. S1 butuh **13 benda** (rata-rata 10,25). Ini sekaligus menjelaskan bahwa yang dibaca sistem adalah kebun, bukan satu ember |
| 3. Isi sensus 6 pokok/ha → Merah | 4.3 | CR-04 | Pokok terserang 6, luas diamati 1 ha |
| 4. Tombol 5× → 1 mm hujan | — | — | Tanpa peringatan; `mm_per_tip` 0,2 |
| 5. Air turun → peringatan muka air | 4.4 | GB-02, GB-04 | Kuning setelah 2 bacaan ≥35 cm, lalu Merah setelah 2 bacaan >40 cm. Dengan interval 5 detik, masing-masing butuh ±10 detik |
| 6. Rekap ISPO | — | — | Lihat 06 |
| (opsional) Cabut daya papan ESP32 | 4.9 | DO-02 | Pemberitahuan muncul 30–40 detik setelah dicabut |

### 8c. Reset peragaan (P0)

Kuning dibatasi satu per minggu dan Merah satu per isian sensus. Akibatnya, gladi kedua di minggu yang sama tidak akan memunculkan peringatan lagi. Karena itu dibutuhkan aksi admin **"Reset peragaan"**, hanya aktif saat `demo_mode = true`, yang:

1. menghapus data transaksi koperasi peragaan (`readings`, `ingest_messages`, `alerts`, `notifications`, `actions`, `census_surveys`), ditambah `device_sensors` dan `monthly_reports` beserta berkas PDF-nya (K37);
2. memuat ulang data contoh dari `fixtures/` (lihat `fixtures/README.md`), termasuk pemetaan perangkat dan tangkapan S2–S4 minggu berjalan yang waktunya dibuat relatif terhadap waktu reset.

Kiriman pertama tiap titik pantau setelah reset menjadi titik awal penghitung (02 langkah 6), sehingga total lama di NVS papan tidak ikut terhitung. Rinciannya di 07.

---

## 9. Tabel kasus uji

**Kondisi umum:** pengaturan bawaan (3d), zona waktu Asia/Jakarta, satu koperasi contoh dengan sentinel S1 (blok B3, fisik), S2–S4 (simulasi, blok B4–B6), titik gambut G1, dan papan TRP-D01 yang membawa S1, H1, G1. Minggu `2026-W51` = 14–20 Des 2026. Semua tanggal dan angka di tabel ini sudah dihitung ulang dengan implementasi rujukan kecil.

### 9a. Kuning dari ambang (KL)

| ID | Kondisi | Kejadian | Hasil yang diharapkan |
|---|---|---|---|
| KL-01 | S1–S4 online; minggu berjalan S1 12, S2 9, S3 10, S4 9; belum ada Kuning | Data S1 masuk, S1 menjadi 13 | Kuning baru: `avg_per_trap` 10,25, `top_point` S1, `simulated_points` [S2, S3, S4]; pesan dikirim |
| KL-02 | S1 12, S2 9, S3 10, S4 9 | Data masuk | Rata-rata tepat 10,0 → tidak ada peringatan |
| KL-03 | S1 11, S2–S4 0, semua online | Data masuk | Rata-rata 2,75 → tidak ada peringatan; S1 `above_threshold = true` |
| KL-04 | S1 11; perangkat S2–S4 offline | Data masuk | Rata-rata 11,0 dari 1 sentinel → Kuning, `low_coverage = true`, `offline_points` [S2, S3, S4] |
| KL-05 | Kuning 2026-W51 terbuka | Data baru, rata-rata 12 | `latest_evidence` diperbarui, `trigger_count` 2, tanpa pesan |
| KL-06 | Kuning 2026-W51 ditutup Rabu 16 Des | Kamis 17 Des, rata-rata masih >10 | Tidak ada peringatan baru (periode W51 sudah dipakai) |
| KL-07 | Kuning 2026-W51 masih terbuka | Senin 21 Des (W52), rata-rata >10 | Peringatan W51 diperbarui; tidak ada peringatan baru; tanpa pesan |
| KL-08 | Kuning 2026-W51 sudah ditutup | W52, rata-rata >10 | Kuning baru dengan `period_key` 2026-W52; pesan dikirim |

### 9b. Kuning dari tren (KT)

Dievaluasi Senin 21 Des 2026 pukul 00.05 atas rata-rata minggu selesai W49 → W50 → W51.

| ID | Kondisi | Hasil yang diharapkan |
|---|---|---|
| KT-01 | 3,0 → 4,0 → 5,0 | Kuning, `trigger` [rising], `growth_pct` 66,7 |
| KT-02 | 4,0 → 5,0 → 5,5 | Naik 37,5% (<50%) → tidak ada |
| KT-03 | 2,0 → 3,0 → 4,0 | Rata-rata akhir 4,0 (<5) → tidak ada |
| KT-04 | 3,0 → 6,0 → 5,0 | Tidak naik dua kali → tidak ada |
| KT-05 | 3,0 → 3,0 → 6,0 | Angka sama bukan naik → tidak ada |
| KT-06 | 4,0 → 5,0 → 6,0 | Naik tepat 50% → Kuning (batas ≥) |
| KT-07 | 0 → 2,0 → 5,0 | Kuning, `growth_pct` null |
| KT-08 | W49 tanpa data sentinel | Aturan tidak dijalankan |
| KT-09 | Syarat KT-01 terpenuhi; Kuning ambang W51 masih terbuka | Diperbarui, `trigger` [level, rising], tanpa pesan |
| KT-10 | Syarat KT-01 terpenuhi; Kuning ambang W51 sudah ditutup | Tidak ada (periode W51 sudah dipakai) |

### 9c. Merah dari sensus (CR)

| ID | Kondisi | Hasil yang diharapkan |
|---|---|---|
| CR-01 | Pelepah rusak 6,0%; pokok terserang 2,0/ha | Merah, `triggered_by` [damaged_frond_pct] |
| CR-02 | 4,9%; 5,0/ha | Merah, `triggered_by` [attacked_palms_per_ha] (batas ≥) |
| CR-03 | 4,9%; 4,9/ha | Tidak ada |
| CR-04 | Pelepah tidak diamati (`null`); pokok terserang 6, luas diamati 1 ha → 6,0/ha | Merah, `triggered_by` [attacked_palms_per_ha] (langkah 3 peragaan) |
| CR-05 | Merah B3 terbuka; sensus baru B3 7,0% | Diperbarui, tanpa pesan |
| CR-06 | Merah B3 sudah ditutup; sensus baru B3 7,0% | Merah baru (`period_key` = id sensus baru); pesan dikirim |
| CR-07 | Isian sensus yang sama terkirim ulang dari antrean HP (UUID sama) | API tidak membuat isian kedua; tidak ada Merah kedua |
| CR-08 | Merah B3 terbuka; sensus B5 6,0% | Merah baru untuk B5 (lingkup per blok) |

### 9d. Gambut (GB)

Garis peringatan 35 cm, batas 40 cm, 2 bacaan. Angka = dua bacaan terakhir (cm di bawah permukaan).

| ID | Kondisi | Hasil yang diharapkan |
|---|---|---|
| GB-01 | 30, 36 | Tidak ada (baru satu bacaan di atas garis) |
| GB-02 | 36, 37; belum ada peringatan | Kuning baru; pesan dikirim |
| GB-03 | 38, 42 | Kuning (satu bacaan masih `near_limit`) |
| GB-04 | Kuning terbuka; 41, 42 | Naik ke Merah, `escalated_at` terisi; pesan dikirim |
| GB-05 | Belum ada peringatan; 41, 43 | Merah langsung; pesan dikirim |
| GB-06 | Merah terbuka; 45, 46 | Diperbarui, tanpa pesan |
| GB-07 | Merah terbuka; 36, 37 | Diperbarui, level tetap Merah, tanpa pesan |
| GB-08 | Merah ditutup; sesudahnya 44, 45, tanpa bacaan aman | Tidak ada (belum siaga ulang) |
| GB-09 | Merah ditutup; sesudahnya 30, lalu 36, 37 | Kuning baru |
| GB-10 | 35, 35 | Kuning (garis 35 termasuk) |
| GB-11 | 40, 40 | Kuning (Merah butuh >40) |
| GB-12 | −5, −3 (tergenang) | Tidak ada |

### 9e. Masa rawan (MR)

Tanggal tumbang 15 Okt 2025, kecuali disebut lain.

| ID | Tanggal evaluasi / kondisi | Hasil yang diharapkan |
|---|---|---|
| MR-01 | 14 Nov 2026 | Tidak ada |
| MR-02 | 15 Nov 2026 | Pemberitahuan jendela 14-18, bulan ke-14; pesan dikirim |
| MR-03 | 16 Nov 2026; pemberitahuan MR-02 masih terbuka | Tidak ada yang baru; pemberitahuan tidak berubah, `trigger_count` tetap 1 (K57) |
| MR-04 | 14 Apr 2027 | Masih di jendela (bulan ke-18) |
| MR-05 | 15 Apr 2027 | Pemberitahuan ditutup otomatis, tanpa pesan |
| MR-06 | 15 Sep 2027 | Pemberitahuan jendela 24-28, bulan ke-24 |
| MR-07 | Blok didaftarkan 10 Jan 2027 | Pemberitahuan langsung saat blok dibuat, bulan ke-15 |
| MR-08 | Tumbang 31 Jan 2025; evaluasi 27 Feb 2026 / 28 Feb 2026 | Belum masuk / masuk jendela 14-18, bulan ke-14 (31 Jan + 13 bulan = 28 Feb 2026) |

### 9f. Minggu basah (MB)

| ID | Kondisi | Hasil yang diharapkan |
|---|---|---|
| MB-01 | `wet_week_min_mm = null`; hujan minggu berjalan 200 mm; ada blok di masa rawan | Tidak ada (aturan nonaktif) |
| MB-02 | `wet_week_min_mm = X`; hujan ≥ X; ada blok di masa rawan | Pemberitahuan minggu basah, daftar blok rawan di evidence |
| MB-03 | `wet_week_min_mm = X`; hujan ≥ X; tidak ada blok di masa rawan | Tidak ada |
| MB-04 | Pemberitahuan MB-02 terbuka | Senin 00.05 berikutnya → ditutup otomatis |

X adalah nilai uji sembarang; nilai sebenarnya menunggu sumber (4.6).

### 9g. Pengingat sensus (PS) dan feromon (PF)

| ID | Kondisi | Hasil yang diharapkan |
|---|---|---|
| PS-01 | Sensus terakhir B3 20 Nov 2026 | Evaluasi 19 Des: tidak ada. Evaluasi 20 Des: pengingat; pesan dikirim |
| PS-02 | Blok belum pernah disensus | Pengingat pada evaluasi harian pertama |
| PS-03 | Pengingat B3 terbuka | Sensus B3 diterima → ditutup otomatis, tanpa pesan |
| PS-04 | Pengingat B3 terbuka, belum ada sensus | Evaluasi harian berikutnya: tidak ada yang baru |
| PF-01 | Feromon B3 diganti 20 Okt 2026 | Jatuh tempo 15 Des. Evaluasi 7 Des: tidak ada. Evaluasi 8 Des: pengingat |
| PF-02 | Hanya ada penggantian tingkat koperasi 20 Okt 2026 | Sama dengan PF-01, untuk semua blok |
| PF-03 | Belum ada catatan penggantian | Pengingat pada evaluasi harian pertama |
| PF-04 | Pengingat B3 terbuka | `pheromone_replaced` B3 dicatat → ditutup otomatis |
| PF-05 | B3 diganti 1 Nov 2026; tingkat koperasi 20 Okt 2026 | Dasar 1 Nov → jatuh tempo 27 Des. Evaluasi 8 Des: tidak ada. Evaluasi 20 Des: pengingat |

### 9h. Perangkat offline (DO)

| ID | Kondisi | Hasil yang diharapkan |
|---|---|---|
| DO-01 | Mode peragaan; data terakhir 25 detik lalu | Tidak ada |
| DO-02 | Mode peragaan; data terakhir 31 detik lalu | Pemberitahuan offline TRP-D01; titik terdampak S1, H1, G1 |
| DO-03 | Mode lapangan; data terakhir 47 jam lalu / 49 jam lalu | Tidak ada / pemberitahuan |
| DO-04 | Pemberitahuan offline terbuka | Data masuk lagi → ditutup otomatis |
| DO-05 | Pemberitahuan offline terbuka | Perangkat dinonaktifkan → ditutup otomatis; tidak diperiksa lagi |
| DO-06 | Perangkat baru, belum pernah mengirim, dibuat 40 detik lalu (mode peragaan) | Pemberitahuan "belum pernah mengirim data" |
| DO-07 | Perangkat putus, tersambung lagi, lalu putus lagi | Dua pemberitahuan terpisah (`period_key` = `last_seen_at` yang berbeda) |

### 9i. Penerapan dan penutupan (PN)

| ID | Kondisi | Kejadian | Hasil yang diharapkan |
|---|---|---|---|
| PN-01 | Kuning terbuka | Pengurus menutup tanpa catatan | Ditolak (422) |
| PN-02 | Kuning terbuka | Pengurus menutup dengan catatan dan tindakan `inspection` yang terhubung | `resolved`, `resolved_by` terisi, tindakan tersimpan dengan `alert_id` |
| PN-03 | `census_due` terbuka | Pengurus mencoba menutup / `tarupala_admin` menutup dengan catatan | Ditolak (403) / berhasil |
| PN-04 | Kuning dibuat saat ambang 10 | Ambang koperasi diubah ke 15 | `evidence.thresholds` peringatan lama tetap 10 |
| PN-05 | — | Dua evaluasi bersamaan menghasilkan niat yang sama | Hanya satu peringatan tersimpan |
| PN-06 | Kuning dari rata-rata yang memuat S2–S4 simulasi | Peringatan ditampilkan dan dikirim | Dasbor dan pesan memberi penanda simulasi |
| PN-07 | `demo_mode = true` | Admin menekan "Reset peragaan" | Data transaksi koperasi peragaan kosong, data contoh dimuat ulang, kiriman berikutnya dari S1 menjadi titik awal |
| PN-08 | `demo_mode = false` | Admin memanggil reset atau "jalankan evaluasi sekarang" | Ditolak (403) |

---

## 10. Asumsi [H] yang diuji di lapangan

| Asumsi | Mengapa perlu diuji | Cara menguji |
|---|---|---|
| Ambang 10 ekor/perangkap/minggu (Chung 1997 ⚠) | Di data Handoko dkk. (2017) ✓, rata-rata per perangkap 47,2–81,8 ekor/minggu. Kebun seperti itu akan Kuning setiap minggu; Kuning menjadi latar dan pembedanya hanya Merah dari sensus | Bandingkan tangkapan sentinel dengan hasil sensus selama beberapa bulan; buka naskah Chung (1997) |
| 12 kejadian Kuning/Merah per tahun (Paket 7c) | Bergantung pada tekanan hama dan seberapa cepat pengurus menutup peringatan. Aturan di 5b membatasi jumlah pesan, bukan jumlah kejadian | Hitung kejadian dan pesan per bulan |
| Syarat tren: naik ≥50%, rata-rata akhir ≥5 | Diturunkan dari simulasi (Lampiran A), bukan data lapangan | Bandingkan kapan tren menyala dengan kapan sensus menjadi Merah |
| Garis peringatan gambut 35 cm dan 2 bacaan | Laju turunnya muka air di sumur pantau belum diketahui | Catat laju turun per jam |
| Pengingat feromon 7 hari sebelum jatuh tempo | Lama pengiriman Feromonas dari PPKS belum diketahui | Tanyakan ke koperasi atau PPKS |
| Offline setelah 48 jam (2× interval harian) | Seberapa sering kiriman LoRa gagal di bawah tajuk belum diketahui | Catat kiriman gagal per minggu |

---

## 11. Dampak ke dokumen lain

| Dokumen | Perubahan |
|---|---|
| `03-model-data.md` | Diperbarui 9 Des: kolom baru di `alerts` (`period_key`, `device_id`, `latest_evidence`, `last_triggered_at`, `trigger_count`, `escalated_at`), parameter baru di `cooperative_settings`, `device_offline` masuk enum, O2, O3, dan O5 diputuskan |
| `openapi.yaml` (belum dibuat) | Status sentinel memuat `above_threshold`, `is_simulated`, `is_offline`; status titik gambut memuat `zone`; endpoint tutup peringatan mewajibkan `resolution_note`; endpoint admin "jalankan evaluasi sekarang" dan "reset peragaan" (hanya `demo_mode`) |
| `05-pesan-whatsapp.md` | Template per `message_type`, penanda simulasi, penggabungan pengingat beberapa blok, penerima `device_offline` |
| `06-rekap-ispo.md` | Daftar peringatan bulan itu beserta tindak lanjutnya; peringatan yang masih terbuka ditulis "belum ditindaklanjuti" |
| `07-skenario-peragaan.md` | Data contoh S2–S4 (9, 10, 9) relatif terhadap waktu reset, langkah reset, penyangga sensor JSN-SR04T (temuan T3) |

---

## Lampiran A. Simulasi ambang Kuning

**Model.** Tangkapan mingguan satu perangkap mengikuti sebaran binomial negatif dengan ragam m + 0,247²·m², sesuai rumus CV di Paket 7e (data Handoko dkk. 2017). Empat sentinel dengan rata-rata sebenarnya yang sama, 20.000 tahun × 52 minggu, benih acak 2026. Batasan: di lapangan, sentinel di perbatasan kebun tua bisa punya rata-rata lebih tinggi daripada yang lain.

**A. Peluang Kuning per minggu di kebun tanpa tren (dasar K16)**

| Rata-rata sebenarnya | Kuning bila sentinel mana pun >10 | Kuning bila rata-rata 4 sentinel >10 |
|---|---|---|
| 5 ekor | 11% minggu | 0% |
| 7 ekor | 44% minggu | 3% |
| 10 ekor | 88% minggu | 46% |

**B. Kuning-tren palsu per tahun di kebun tanpa tren (dasar K17)**

Tiga angka acak punya peluang ±1 banding 6 untuk kebetulan tersusun naik, sehingga aturan asli tetap menyala walau populasi tidak berubah.

| Rata-rata sebenarnya | Aturan asli (naik 2×) | Dengan syarat naik ≥50% dan akhir ≥5 |
|---|---|---|
| 3 ekor | 6,6 kali | 0,7 kali |
| 5 ekor | 7,0 kali | 3,9 kali |
| 8 ekor | 7,3 kali | 3,2 kali |

**C. Kepekaan saat populasi benar-benar naik.** Rata-rata naik 1,5× per minggu dari 1 ekor dan melewati 10 pada minggu ke-6. Ambang >10 menyala pada median minggu ke-6. Tren dengan syarat menyala pada median minggu ke-5, dan lebih dulu daripada ambang di 82% simulasi.

**Kode:**

```python
import numpy as np
rng = np.random.default_rng(2026)
PHI = 0.247 ** 2; K = 1 / PHI; R = 20_000

def nb(m):  # tangkapan mingguan per perangkap
    m = np.asarray(m, float)
    return rng.negative_binomial(K, K / (K + m))

def rising(a, growth=None, floor=None):  # a: rata-rata mingguan [tahun, minggu]
    f = (a[:, 2:] > a[:, 1:-1]) & (a[:, 1:-1] > a[:, :-2])
    if growth is not None: f &= a[:, 2:] >= a[:, :-2] * (1 + growth)
    if floor is not None: f &= a[:, 2:] >= floor
    return f

for m in (5, 7, 10):                                   # tabel A
    x = nb(np.full((R, 52, 4), m))
    print(m, (x > 10).any(2).mean(), (x.mean(2) > 10).mean())
for m in (3, 5, 8):                                    # tabel B
    a = nb(np.full((R, 52, 4), m)).mean(2)
    print(m, rising(a).sum(1).mean(), rising(a, .5, 5).sum(1).mean())
path = 1.5 ** np.arange(12)                            # bagian C
a = nb(np.broadcast_to(path[None, :, None], (R, 12, 4))).mean(2)
lvl = a > 10; first_lvl = np.where(lvl.any(1), lvl.argmax(1), 99)
f = rising(a, .5, 5); first_tr = np.where(f.any(1), f.argmax(1) + 2, 99)
print(np.median(first_lvl), np.median(first_tr), (first_tr < first_lvl).mean())
```
