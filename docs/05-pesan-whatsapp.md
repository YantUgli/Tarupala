# Spesifikasi Pesan WhatsApp

**Status:** DRAF untuk ditinjau (9 Desember 2026). Teks delapan template sudah disetujui Bryant pada 9 Des dan boleh langsung diajukan ke Meta. Template kesembilan, `tarupala_alert_catch_trend` (P1), adalah usulan baru dan menunggu persetujuan (Bagian 3). · **Pemilik:** Bryant
**Dipakai oleh:** Agent 1 (renderer, worker pengirim), Bryant (pengajuan template), `06-rekap-ispo.md`, `07-skenario-peragaan.md`.
**Rujukan:** Paket Konteks 6 dan 7c, `00` Bagian 9, `01` Bagian 3c, `03` (`recipients`, `notifications`), `04` Bagian 5c.

Konvensi: nama template dan variabel berbahasa Inggris atau Indonesia sesuai teks pesan (variabel mengikuti kata dalam pesan agar mudah ditinjau). Status: **✓** teks asli dibaca, **⚠** sumber kedua, **[H]** asumsi.

---

## 1. Prinsip

1. **Pesan berisi tindakan**, bukan angka mentah (Paket 6): apa yang terjadi, di mana, dan apa yang harus dikerjakan.
2. **Semua template berkategori utility**, berbahasa Indonesia (`id`), dengan parameter bernama.
3. **Tidak ada promosi dan merek.** Pengingat feromon tidak menyebut Feromonas atau PPKS.
4. **Satu sumber.** `whatsapp/templates.py` berisi teks template, contoh nilai, format angka dan tanggal, renderer, dan pemeriksaan aturan Meta. Berkas pengajuan di `whatsapp/templates/*.json` dibuat dari sumber itu oleh `build_templates.py`.
5. **`rendered_text` = teks persis yang diterima HP.** Pratinjau selalu tampil di dasbor (K28), dengan pengirim apa pun.
6. **Data simulasi selalu diberi label** lewat variabel `sumber` (K9).

---

## 2. Aturan Meta yang dipakai

| Aturan | Status | Dampak pada template |
|---|---|---|
| Teks tidak boleh diawali atau diakhiri parameter | ✓ Template review, Meta | Semua template diakhiri kalimat tetap |
| Utility harus non-promosi, dan khusus untuk layanan atau akun penerima atau penting baginya. Peringatan akun yang mendesak termasuk utility | ✓ Template categorization, Meta | Pesan Tarupala adalah peringatan atas layanan yang dilanggan koperasi |
| Pesan akun tidak boleh mempromosikan atau merekomendasikan produk; campuran informasi dan promosi digolongkan marketing | ✓ Template categorization, Meta | Tanpa merek dan tanpa ajakan membeli |
| Golongan bisa ditinjau ulang dalam 60 hari bila Meta mengubahnya | ✓ Template categorization, Meta | Jalur banding bila diubah ke marketing |
| `parameter_format: "named"`; nama parameter huruf kecil dan garis bawah, unik dalam satu teks | ✓ Template overview, Meta | Lihat Bagian 3 |
| Kode bahasa Indonesia: `id` | ✓ Supported languages, Meta | — |
| Nilai parameter tidak boleh kosong dan tidak boleh berisi baris baru, tab, atau lebih dari 4 spasi berurutan | ⚠ pesan galat API yang dikutip forum dan dokumentasi penyedia | Renderer menolak nilai seperti itu sebelum mengirim |
| Dua parameter tidak boleh berdampingan; isi maksimal 1.024 karakter | ⚠ dokumentasi penyedia | Diperiksa `build_templates.py` |

Semua dokumen Meta di atas dibaca 9 Des 2026.

---

## 3. Daftar template

| Template | `message_type` | Pemicu | Penerima (bawaan) | Waktu kirim | Tahap |
|---|---|---|---|---|---|
| `tarupala_alert_catch` | `alert_yellow_red` | Kuning dari ambang (04 §4.1) | Pengurus, ICS, pendamping | Saat dibuat | P0 |
| `tarupala_alert_catch_trend` **(usulan baru)** | `alert_yellow_red` | Kuning dari tren (04 §4.2) | Pengurus, ICS, pendamping | Senin 06.00 | P1 |
| `tarupala_alert_census` | `alert_yellow_red` | Merah dari sensus (04 §4.3) | Pengurus, ICS, pendamping | Saat dibuat | P0 |
| `tarupala_alert_peat` | `alert_yellow_red` | Gambut, termasuk saat naik tingkat (04 §4.4) | Pengurus, ICS, pendamping | Saat dibuat | P0 |
| `tarupala_risk_period` | `risk_period_notice` | Masuk masa rawan (04 §4.5) | Pengurus, ICS, pendamping | Harian 06.00 | P1 |
| `tarupala_census_reminder` | `census_reminder` | Pengingat sensus (04 §4.7) | ICS, petugas | Harian 06.00 | P1 |
| `tarupala_pheromone_reminder` | `pheromone_reminder` | Pengingat feromon (04 §4.8) | ICS, petugas | Harian 06.00 | P1 |
| `tarupala_weekly_summary` | `weekly_catch_summary` | Jadwal | Pengurus, ICS, pendamping | Senin 07.00 | P1 |
| `tarupala_monthly_report` | `monthly_ipm_report` | Jadwal, setelah PDF jadi | Pengurus, ICS, pendamping | Tanggal 1, 07.30 | P1 |

**Alasan template kesembilan.** Kuning dari tren dikirim Senin pagi tentang minggu yang baru selesai, dan rata-ratanya bisa masih di bawah ambang (mis. naik dari 3,0 ke 5,0). Template `tarupala_alert_catch` berbunyi "minggu ini … (ambang 10)", sehingga akan menyesatkan bila dipakai untuk tren.

**Tidak ada template** untuk `wet_week` (aturannya nonaktif, K20) dan `device_offline` (cukup tampil di dasbor pada MVP).

### 3.1 Teks dan variabel

Nilai variabel disusun dari `evidence` peringatan (04 Bagian 4) dan pengaturan koperasi, dengan fungsi format di `templates.py`:
- Angka desimal memakai koma dan satu angka di belakang koma, dibulatkan setengah ke atas (`10,25` → `10,3`). Hitungan tanpa desimal.
- Tanggal ditulis `16 Des 2026`, rentang minggu `14–20 Des 2026`, bulan `Desember 2026`.
- Daftar blok ditulis `blok B3, B4 dan B5`, atau `semua blok`.

#### `tarupala_alert_catch` (P0)

> Tarupala – PERINGATAN KUNING. Rata-rata tangkapan kumbang minggu ini {{rata_rata}} ekor per perangkap (ambang {{ambang}}). Tertinggi di {{titik}} dengan {{jumlah}} ekor. Mohon cek pucuk tanaman di sekitar titik itu minggu ini dan catat hasilnya di Tarupala. Sumber data: {{sumber}}. Rincian di dasbor Tarupala.

| Variabel | Diisi dari | Contoh |
|---|---|---|
| `rata_rata` | `evidence.avg_per_trap`, 1 desimal | 10,3 |
| `ambang` | `evidence.thresholds.catch_yellow_per_trap_week` | 10 |
| `titik` | `sentinel {top_point} blok {blok}` dari `evidence.points` | sentinel S1 blok B3 |
| `jumlah` | tangkapan `top_point` minggu ini | 13 |
| `sumber` | `evidence.simulated_points` (3.2) | sensor lapangan |

#### `tarupala_alert_catch_trend` (P1) **(usulan baru, menunggu persetujuan)**

> Tarupala – PERINGATAN KUNING. Rata-rata tangkapan kumbang terus naik, dari {{awal}} menjadi {{akhir}} ekor per perangkap pada minggu {{minggu}}. Tertinggi di {{titik}}. Mohon cek pucuk tanaman di sekitar titik itu minggu ini dan catat hasilnya di Tarupala. Sumber data: {{sumber}}. Rincian di dasbor Tarupala.

| Variabel | Diisi dari | Contoh |
|---|---|---|
| `awal` | `evidence.avgs[0]`, 1 desimal | 3,0 |
| `akhir` | `evidence.avgs[-1]`, 1 desimal | 5,0 |
| `minggu` | rentang tanggal minggu `evidence.weeks[-1]` | 14–20 Des 2026 |
| `titik` | `sentinel {top_point} blok {blok}` minggu W (3.2) | sentinel S1 blok B3 |
| `sumber` | `evidence.simulated_points` (3.2) | sensor lapangan |

#### `tarupala_alert_census` (P0)

> Tarupala – PERINGATAN MERAH. Sensus {{tanggal}} di blok {{blok}} mencatat {{temuan}}, melewati ambang pengendalian. Mohon segera lakukan pengendalian kumbang tanduk di blok tersebut dan catat tindakannya di Tarupala. Rincian di dasbor Tarupala.

| Variabel | Diisi dari | Contoh |
|---|---|---|
| `tanggal` | `evidence.surveyed_at` | 16 Des 2026 |
| `blok` | kode blok | B3 |
| `temuan` | `evidence.triggered_by` + nilai dan ambang (3.2) | 6,0 pokok terserang per ha (ambang 5) |

#### `tarupala_alert_peat` (P0)

> Tarupala – PERINGATAN {{level}}. Muka air gambut di sumur pantau {{titik}} berada {{kedalaman}} cm di bawah permukaan, {{keterangan}} 40 cm (PP 57/2016). Mohon periksa sekat kanal dan pintu air di sekitarnya. Sumber data: {{sumber}}. Rincian di dasbor Tarupala.

| Variabel | Diisi dari | Contoh |
|---|---|---|
| `level` | `KUNING` / `MERAH` | KUNING |
| `titik` | `{kode} blok {blok}` | G1 blok B3 |
| `kedalaman` | bacaan terakhir di `evidence.readings` | 37 |
| `keterangan` | zona bacaan terakhir (3.2) | mendekati batas |
| `sumber` | `evidence.simulated_points` (3.2, K49) | sensor lapangan |

#### `tarupala_risk_period` (P1)

> Tarupala – MASA RAWAN. Blok {{blok}} memasuki bulan ke-{{bulan}} setelah tumbang. Serangan kumbang tanduk biasanya memuncak sampai {{sampai}}. Mohon pastikan ferotrap dicek setiap minggu dan sensus bulan ini tidak terlewat. Rincian di dasbor Tarupala.

| Variabel | Diisi dari | Contoh |
|---|---|---|
| `blok` | kode blok (bisa digabung) | B3 |
| `bulan` | `evidence.month_no` | 14 |
| `sampai` | `evidence.ends_on` | 14 Apr 2027 |

#### `tarupala_census_reminder` (P1)

> Tarupala – PENGINGAT SENSUS. Sensus kerusakan bulanan untuk {{daftar_blok}} sudah jatuh tempo (sensus terakhir {{terakhir}}). Mohon lakukan sensus dan isi formulirnya di aplikasi Tarupala. Rincian di dasbor Tarupala.

| Variabel | Diisi dari | Contoh |
|---|---|---|
| `daftar_blok` | blok yang jatuh tempo hari itu | blok B3, B4 dan B5 |
| `terakhir` | sensus paling lama di antara blok itu, atau `belum ada` | 20 Nov 2026 |

#### `tarupala_pheromone_reminder` (P1)

> Tarupala – PENGINGAT FEROMON. Feromon di ferotrap {{daftar_blok}} perlu diganti paling lambat {{tanggal}}, 8 minggu sejak penggantian terakhir. Mohon siapkan feromon pengganti dan catat penggantiannya di Tarupala. Rincian di dasbor Tarupala.

| Variabel | Diisi dari | Contoh |
|---|---|---|
| `daftar_blok` | blok yang jatuh tempo, atau `semua blok` | semua blok |
| `tanggal` | jatuh tempo paling awal | 15 Des 2026 |

#### `tarupala_weekly_summary` (P1)

> Tarupala – REKAP MINGGUAN {{minggu}}. Rata-rata tangkapan {{rata_rata}} ekor per perangkap (minggu sebelumnya {{sebelumnya}}, ambang {{ambang}}). Tertinggi: {{tertinggi}}. Peringatan yang belum ditindaklanjuti: {{terbuka}}. Rincian di dasbor Tarupala.

| Variabel | Diisi dari | Contoh |
|---|---|---|
| `minggu` | rentang tanggal minggu yang baru selesai | 14–20 Des 2026 |
| `rata_rata` | rata-rata minggu itu (04 §3c) | 10,3 |
| `sebelumnya` | rata-rata minggu sebelumnya | 12,5 |
| `ambang` | pengaturan koperasi | 10 |
| `tertinggi` | `{kode} blok {blok} ({n} ekor)` | S1 blok B3 (13 ekor) |
| `terbuka` | peringatan kuning/merah yang belum ditutup (3.2) | 3 (1 merah, 2 kuning) |

#### `tarupala_monthly_report` (P1)

> Tarupala – REKAP BULANAN PHT {{bulan}}. Peringatan: {{peringatan}}. Tindakan tercatat: {{tindakan}}. Sensus: {{sensus}}. Dokumen rekap untuk ICS ISPO dapat diunduh sebagai PDF dari dasbor Tarupala.

| Variabel | Diisi dari | Contoh |
|---|---|---|
| `bulan` | bulan rekap | Desember 2026 |
| `peringatan` | ringkasan rekap 06 | 4 (1 sudah ditindaklanjuti, 3 belum) |
| `tindakan` | jumlah tindakan bulan itu | 2 kegiatan |
| `sensus` | jumlah isian sensus bulan itu | 1 kali |

### 3.2 Aturan pengisian khusus

- **Sumber data** (`sumber`): `sensor lapangan` bila tidak ada titik simulasi; `sebagian simulasi (peragaan)` bila sebagian; `simulasi (peragaan)` bila semua. Dasarnya `evidence.simulated_points`. Untuk gambut (K49), `simulated_points` hanya ada bila salah satu bacaan pemicunya berasal dari perangkat simulasi (mode cadangan, 01 §3f); bila tidak ada, `sumber` = `sensor lapangan`. Template sensus tidak memakai `sumber` karena isian sensus selalu dari manusia.
- **Tren** membutuhkan `points`, `top_point`, dan `simulated_points` untuk minggu W di `evidence`. Ini tambahan kecil untuk 04 §4.2 (Bagian 11).
- **Merah sensus:** `temuan` memuat syarat yang terpenuhi. Bila keduanya terpenuhi, digabung dengan "dan", mis. `6,0% pelepah segar rusak (ambang 5%) dan 6,0 pokok terserang per ha (ambang 5)`.
- **Gambut:** `keterangan` diambil dari zona bacaan terakhir: `mendekati batas` (35–40 cm) atau `melewati batas` (>40 cm). `level` = `KUNING` atau `MERAH` sesuai level peringatan saat pesan dibuat. Angka 40 cm dan PP 57/2016 ditulis tetap karena merupakan batas hukum.
- **Pengingat sensus:** `terakhir` = tanggal sensus paling lama di antara blok yang digabung, atau `belum ada`.
- **Pengingat feromon:** `tanggal` = jatuh tempo paling awal di antara blok yang digabung. Blok yang belum punya catatan penggantian hanya tampil di dasbor tanpa WhatsApp, karena kalimat "8 minggu sejak penggantian terakhir" tidak benar untuk blok itu.
- **Rekap mingguan:** `terbuka` = jumlah peringatan kuning dan merah yang belum ditutup, mis. `3 (1 merah, 2 kuning)` atau `tidak ada`. Saat `demo_mode`, titik simulasi di `tertinggi` diberi akhiran `, simulasi`. Minggu tanpa data sentinel tidak dikirim.
- **Rekap bulanan:** `peringatan` mis. `4 (1 sudah ditindaklanjuti, 3 belum)` atau `tidak ada`; `tindakan` mis. `2 kegiatan` atau `tidak ada`; `sensus` mis. `1 kali` atau `belum ada`.

---

## 4. Penerima

Satu baris `notifications` dibuat per penerima yang memenuhi semua syarat berikut:
- `recipients.is_active = true`;
- `message_type` template ada di `subscribed_types`;
- `wa_opt_in_at` terisi. Persetujuan penerima disyaratkan WhatsApp (03). Penerima tanpa persetujuan dilewati dan ditandai di dasbor.

Penerima bawaan koperasi contoh mengikuti Paket 7c: pengurus, ICS, dan pendamping untuk peringatan, rekap, dan masa rawan; ICS dan petugas untuk pengingat.

---

## 5. Waktu kirim

| Aturan | Isi |
|---|---|
| Peringatan dan pemberitahuan | Pesan dibuat saat peringatan dibuat atau naik tingkat (04 §5c) |
| **Jam tenang** | Pesan yang dibuat antara 21.00 dan 06.00 waktu koperasi mendapat `next_attempt_at` = 06.00 berikutnya [H]. Saat `demo_mode` menyala, jam tenang dimatikan |
| Rekap | Mingguan Senin 07.00 untuk minggu yang baru selesai; bulanan tanggal 1 pukul 07.30, setelah PDF dibuat pukul 07.00 |
| Batal kirim | Bila peringatan sudah ditutup sebelum pesannya terkirim (mis. tertahan jam tenang), pesan diberi status `failed` dengan galat `dibatalkan: peringatan sudah ditutup` |

---

## 6. Penggabungan

- **Pengingat sensus, pengingat feromon, dan masa rawan** yang dibuat dalam satu jalannya jadwal harian digabung menjadi satu pesan per penerima per template.
- Masa rawan hanya digabung bila `bulan` dan `sampai` sama; selain itu dikirim terpisah.
- Pesan gabungan menyimpan `alert_id = null`. Daftar blok tercatat di `variables`.
- Peringatan Kuning dan Merah tidak pernah digabung.

---

## 7. Pengirim

### 7.1 Pilihan pengirim

| `.env` | Perilaku |
|---|---|
| `WA_SENDER=preview` | Tidak ada jaringan. Status langsung `sent`, `channel = preview` |
| `WA_SENDER=cloud`, `WA_SEND_MODE=template` (bawaan) | Kirim template lewat Cloud API |
| `WA_SENDER=cloud`, `WA_SEND_MODE=text` | Cadangan bila template belum disetujui: kirim `rendered_text` sebagai pesan teks biasa. Hanya berhasil bila penerima sudah membalas dalam 24 jam terakhir (00 Bagian 9) |
| `WA_SENDER=openwa` | Hanya uji/peragaan (K50, K52). Kirim `rendered_text` apa adanya (teks biasa, tanpa template) lewat OpenWA v0.37.0: `POST /api/sessions/{sessionId}/messages/send-text`, header `X-API-Key`, `chatId = <digit>@c.us`, maks. 4096 karakter. Wajib `APP_ENV=demo`: worker menolak menyala di luar itu, dan setiap kirim di luar `demo` langsung `failed` ("pengirim OpenWA hanya untuk mode peragaan (K50)"). Penerima hanya nomor di `DEMO_RECIPIENT_PHONES`; nomor lain atau daftar kosong langsung `failed` ("nomor tidak ada di daftar uji") tanpa permintaan HTTP. 429, 5xx, dan timeout dicoba ulang sesuai §7.3; 4xx lain langsung `failed`. `channel = whatsapp`, `provider_message_id` dari `messageId` |

Selama pengirim Cloud API belum dibuat (P1), `WA_SENDER=cloud` membuat pesan langsung `failed` dengan galat "pengirim WhatsApp Cloud API belum tersedia (P1)" (K49). `notifications.channel` diisi dari `WA_SENDER` saat pesan masuk antrean, lalu ditimpa pengirim saat terkirim.

### 7.2 Permintaan ke Cloud API

```
POST https://graph.facebook.com/{WA_GRAPH_VERSION}/{WA_PHONE_NUMBER_ID}/messages
Authorization: Bearer {WA_ACCESS_TOKEN}
```

```json
{
  "messaging_product": "whatsapp",
  "recipient_type": "individual",
  "to": "+6281200000002",
  "type": "template",
  "template": {
    "name": "tarupala_alert_catch",
    "language": { "code": "id" },
    "components": [{
      "type": "body",
      "parameters": [
        { "type": "text", "parameter_name": "rata_rata", "text": "10,3" },
        { "type": "text", "parameter_name": "ambang", "text": "10" },
        { "type": "text", "parameter_name": "titik", "text": "sentinel S1 blok B3" },
        { "type": "text", "parameter_name": "jumlah", "text": "13" },
        { "type": "text", "parameter_name": "sumber", "text": "sebagian simulasi (peragaan)" }
      ]
    }]
  }
}
```

Mode teks memakai `"type": "text", "text": {"body": "<rendered_text>"}`. Respons berhasil memuat `messages[0].id`, yang disimpan sebagai `provider_message_id`, dan status menjadi `sent`.

### 7.3 Galat dan coba ulang

| Keadaan | Tindakan |
|---|---|
| HTTP 429, 5xx, batas waktu, jaringan putus | Coba ulang +10 detik, lalu +60 detik; setelah 3 percobaan `failed` (01 Bagian 3c) |
| HTTP 4xx lain | Langsung `failed`; pesan galat dari Meta disimpan di `error` dan tampil di dasbor |

Kode galat yang kemungkinan muncul ⚠ (dari ingatan dan sumber kedua; cocokkan dengan halaman kode galat Meta saat implementasi):
- **131030:** nomor penerima belum didaftarkan di nomor uji.
- **131047:** di luar jendela 24 jam, pada mode teks.
- **132001:** template belum ada atau belum disetujui.
- **132018:** parameter tidak sah.

### 7.4 Webhook status (P1, opsional)

Status `sent`, `delivered`, `read`, dan `failed` dari webhook (`/api/v1/webhooks/whatsapp`) memperbarui `notifications.status` dan `status_updated_at` berdasarkan `provider_message_id`. Tanda tangan permintaan diperiksa dengan `WA_APP_SECRET` ⚠ (cocokkan dengan dokumen webhook Meta saat implementasi).

---

## 8. Anggaran pesan per koperasi per tahun

| Jenis | Paket 7c | Perkiraan dengan aturan 04–05 |
|---|---|---|
| Rekap mingguan | 52 × 3 = 156 | Sama |
| Rekap bulanan | 12 × 3 = 36 | Sama |
| Pengingat sensus | 12 × 2 = 24 | Sama bila semua blok disensus serentak. Bila tanggalnya berbeda, bisa sampai 4× lipat [H] |
| Pengingat feromon | 7 × 2 = 14 | Sama bila feromon diganti serentak |
| Masa rawan dan minggu basah | 6 × 3 = 18 | ±4 blok masuk jendela per tahun → ±12; minggu basah nonaktif |
| Peringatan Kuning/Merah | 12 × 3 = 36 | [H]; di kebun bertekanan tinggi Kuning bisa menyala tiap minggu (04 Bagian 10). Aturan anti-banjir 04 §5b membatasi pesan per kejadian |
| `device_offline` | — | 0 (hanya dasbor) |
| **Jumlah + cadangan 20%** | **341** | Tetap dipakai sebagai dasar sampai ada data uji lapangan |

Tarif utility Rp356,65 per pesan untuk Indonesia (Paket 7c, Meta, dicek 16 Nov 2026 ✓). Cek ulang sebelum dikutip lagi.

---

## 9. Pengajuan template (tugas Bryant, minggu ini)

1. Pastikan akun Meta developer, WhatsApp Business Account, dan nomor uji sudah aktif, dan **5 nomor penerima** sudah didaftarkan di nomor uji (00 Bagian 9).
2. Ajukan sembilan template, atau delapan bila template tren belum disetujui. Ada dua cara:
   - **WhatsApp Manager** → Template pesan → Buat template. Pilih kategori **Utility** dan bahasa **Indonesian**. Salin nama dan isi dari Bagian 3.1, lalu isi contoh nilai variabel sesuai tabelnya.
   - **API** dengan berkas di `whatsapp/templates/`:
     ```
     curl -X POST "https://graph.facebook.com/{versi}/{WABA_ID}/message_templates" \
       -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
       -d @tarupala_alert_catch.json
     ```
     `{versi}` adalah versi Graph API terbaru yang tertera di dasbor Meta.
3. Pantau status tiap template. Bila Meta menggolongkannya sebagai marketing, hapus kata yang terdengar promosi lalu ajukan ulang, atau minta peninjauan dalam 60 hari.
4. Catat template yang sudah disetujui di 00. Bila sampai gladi teknis belum disetujui, pakai `WA_SEND_MODE=text` dan minta penerima membalas pesan dulu sebelum peragaan.

---

## 10. Pemeriksaan

```
cd whatsapp
python build_templates.py
```

Skrip ini memeriksa:
- format angka, tanggal, dan rentang minggu;
- aturan Meta pada kesembilan template: tidak diawali atau diakhiri variabel, nama, variabel unik, tidak berdampingan, panjang ≤1.024 karakter;
- contoh nilai lengkap;
- renderer menolak nilai kosong atau berisi baris baru.

Berkas `templates/*.json` dibuat ulang setiap kali skrip dijalankan. Pesan riwayat di fixture juga dirender dengan renderer ini oleh `fixtures/tools/verify_fixtures.py`.

---

## 11. Contoh pesan peragaan

**Langkah 2, Kuning tangkapan (S1 13, S2–S4 simulasi)** (`tarupala_alert_catch`)

> Tarupala – PERINGATAN KUNING. Rata-rata tangkapan kumbang minggu ini 10,3 ekor per perangkap (ambang 10). Tertinggi di sentinel S1 blok B3 dengan 13 ekor. Mohon cek pucuk tanaman di sekitar titik itu minggu ini dan catat hasilnya di Tarupala. Sumber data: sebagian simulasi (peragaan). Rincian di dasbor Tarupala.

**Langkah 3, Merah sensus** (`tarupala_alert_census`)

> Tarupala – PERINGATAN MERAH. Sensus 16 Des 2026 di blok B3 mencatat 6,0 pokok terserang per ha (ambang 5), melewati ambang pengendalian. Mohon segera lakukan pengendalian kumbang tanduk di blok tersebut dan catat tindakannya di Tarupala. Rincian di dasbor Tarupala.

**Langkah 5, Gambut Kuning (37 cm)** (`tarupala_alert_peat`)

> Tarupala – PERINGATAN KUNING. Muka air gambut di sumur pantau G1 blok B3 berada 37 cm di bawah permukaan, mendekati batas 40 cm (PP 57/2016). Mohon periksa sekat kanal dan pintu air di sekitarnya. Sumber data: sensor lapangan. Rincian di dasbor Tarupala.

**Langkah 5, Gambut naik ke Merah (42 cm)** (`tarupala_alert_peat`)

> Tarupala – PERINGATAN MERAH. Muka air gambut di sumur pantau G1 blok B3 berada 42 cm di bawah permukaan, melewati batas 40 cm (PP 57/2016). Mohon periksa sekat kanal dan pintu air di sekitarnya. Sumber data: sensor lapangan. Rincian di dasbor Tarupala.

**Pesan riwayat di fixture (Kuning minggu lalu)** (`tarupala_alert_catch`)

> Tarupala – PERINGATAN KUNING. Rata-rata tangkapan kumbang minggu ini 12,5 ekor per perangkap (ambang 10). Tertinggi di sentinel S1 blok B3 dengan 17 ekor. Mohon cek pucuk tanaman di sekitar titik itu minggu ini dan catat hasilnya di Tarupala. Sumber data: simulasi (peragaan). Rincian di dasbor Tarupala.

**Contoh Kuning tren (P1)** (`tarupala_alert_catch_trend`)

> Tarupala – PERINGATAN KUNING. Rata-rata tangkapan kumbang terus naik, dari 3,0 menjadi 5,0 ekor per perangkap pada minggu 14–20 Des 2026. Tertinggi di sentinel S1 blok B3. Mohon cek pucuk tanaman di sekitar titik itu minggu ini dan catat hasilnya di Tarupala. Sumber data: sensor lapangan. Rincian di dasbor Tarupala.

---

## 12. Dampak ke dokumen lain

| Dokumen | Perubahan | Status |
|---|---|---|
| `01-arsitektur.md` §5d | Variabel `.env` baru: `WA_GRAPH_VERSION`, `WA_SEND_MODE` (`template`/`text`), `WA_APP_SECRET` (webhook, opsional) | Menunggu persetujuan |
| `04-aturan-peringatan.md` §4.2 | `evidence` tren juga memuat `points`, `top_point`, dan `simulated_points` minggu W | Menunggu persetujuan |
| `fixtures/` | Nama template `tarupala_alert_catch`; pesan riwayat menyimpan `variables` dan dirender loader | Sudah diperbarui |
| `contracts/openapi.yaml` | Nama template dan teks pesan di contoh (nilai contoh saja) | Sudah diperbarui |
| `06-rekap-ispo.md` | Isi variabel rekap bulanan mengikuti angka di rekap | Belum dibuat |
| `07-skenario-peragaan.md` | Penerima uji (`DEMO_RECIPIENT_PHONES`), pilihan `WA_SEND_MODE` saat gladi | Belum dibuat |
