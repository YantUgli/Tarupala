# Spesifikasi Model Data

**Status:** TERKUNCI (9 Desember 2026) · **Pemilik:** Bryant
**Pembaruan 9 Des setelah keputusan arsitektur (K26–K30):** tabel `sessions`, kolom antrean di `notifications`, dan kolom `readings.device_sensor_id`. Lihat `01-arsitektur.md`.
**Basis data:** PostgreSQL 16, migrasi dengan Alembic. Semua nama tabel, kolom, dan nilai enum berbahasa Inggris (K13).

---

## 1. ERD ringkas

```mermaid
erDiagram
  COOPERATIVES ||--|| COOPERATIVE_SETTINGS : has
  COOPERATIVES ||--o{ USERS : has
  USERS ||--o{ SESSIONS : "logs in"
  COOPERATIVES ||--o{ RECIPIENTS : notifies
  COOPERATIVES ||--o{ BLOCKS : owns
  BLOCKS ||--o{ MONITORING_POINTS : contains
  COOPERATIVES ||--o{ DEVICES : operates
  DEVICES ||--o{ DEVICE_SENSORS : exposes
  MONITORING_POINTS ||--o{ DEVICE_SENSORS : "mapped by"
  DEVICES ||--o{ INGEST_MESSAGES : sends
  INGEST_MESSAGES ||--o{ READINGS : yields
  MONITORING_POINTS ||--o{ READINGS : records
  BLOCKS ||--o{ CENSUS_SURVEYS : "surveyed in"
  USERS ||--o{ CENSUS_SURVEYS : submits
  COOPERATIVES ||--o{ ALERTS : raises
  ALERTS ||--o{ ACTIONS : "followed by"
  BLOCKS ||--o{ ACTIONS : "done in"
  ALERTS ||--o{ NOTIFICATIONS : triggers
  RECIPIENTS ||--o{ NOTIFICATIONS : receives
  COOPERATIVES ||--o{ MONTHLY_REPORTS : produces
```

---

## 2. Keputusan desain

1. **Data mentah dipisah dari data olahan.** `ingest_messages` menyimpan payload asli; `readings` menyimpan nilai ternormalisasi per titik pantau. Bila rumus konversi salah, semua data bisa dihitung ulang. Sekaligus menjadi jejak audit ISPO.
2. **Perangkat dipisah dari titik pantau**, dihubungkan oleh `device_sensors`. "Sentinel S1 di blok B3" adalah titik pantau; papan ESP32 hanya alat yang sedang mengisinya. Mengganti atau memindah papan tidak memutus riwayat.
3. **`blocks.felling_date` wajib.** Kalender masa rawan (bulan ke-14–18 dan 24–28 setelah tumbang) dihitung per blok dari kolom ini. `land_type` menentukan relevansi modul Gambut.
4. **Satu tabel `alerts` untuk semua jenis.** Kuning/Merah punya siklus `open → acknowledged → resolved` dan hanya ditutup manual dengan catatan. Pengingat dan pemberitahuan memakai `level: info` dan selesai otomatis (K21). `evidence` menyimpan angka pemicu saat peringatan dibuat agar rekap ISPO bisa menunjukkan dasar setiap peringatan; `latest_evidence` menyimpan angka pemicu terakhir. Aturan lengkap di `04-aturan-peringatan.md`.
5. **`actions` = catatan tindak lanjut.** Inilah yang membuat rekap PHT berisi apa yang *dilakukan*, bukan hanya daftar alarm. Pengingat feromon dihitung dari `action_type = pheromone_replaced` terakhir.
6. **`recipients` dipisah dari `users`.** Pendamping dinas atau perusahaan mitra bisa menerima WhatsApp tanpa akun login.
7. **`notifications` mencatat status pesan** (`queued → sent → delivered → read`) dari webhook WhatsApp, sebagai bukti "pesan dibaca". Webhook butuh URL publik (tunnel) → opsional di P1.
8. **Zona waktu per koperasi** (WIB/WITA). Semua waktu disimpan UTC (`timestamptz`); minggu dan bulan dihitung menurut zona koperasi. Minggu = minggu ISO (Senin–Minggu).
9. **ID:** UUID untuk tabel utama (isian sensus luring bisa membuat ID sendiri di HP tanpa bentrok); `bigint identity` untuk `ingest_messages` dan `readings`.

---

## 3. Rincian tabel

Kolom `created_at timestamptz default now()` ada di semua tabel kecuali disebut lain.

### cooperatives
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | uuid PK | |
| name | text | |
| district, province | text | |
| timezone | text, default `Asia/Jakarta` | |
| total_area_ha | numeric | |

### cooperative_settings (1:1 dengan koperasi; nilai bawaan dari Paket Konteks 7b dan `04-aturan-peringatan.md` Bagian 3d)
| Kolom | Tipe | Bawaan | Status |
|---|---|---|---|
| cooperative_id | uuid PK/FK | | |
| catch_yellow_per_trap_week | integer | 10 | ⚠/[H] |
| catch_rising_weeks | integer | 2 | [H] |
| catch_rising_min_growth_pct | integer | 50 | [H] (syarat tren, K17) |
| catch_rising_min_avg | numeric | 5 | [H] (syarat tren, K17) |
| census_red_frond_pct | numeric | 5 | ✓ |
| census_red_palms_per_ha | numeric | 5 | ✓ |
| peat_max_depth_cm | integer | 40 | ✓ (PP 57/2016) |
| peat_warning_margin_cm | integer | 5 | [H] (peringatan dikirim sebelum batas terlewati) |
| peat_confirm_readings | integer | 2 | [H] (jumlah bacaan berturut-turut, K18) |
| wet_week_min_mm | numeric, null | null | ⚠ nonaktif sampai Norman & Basri (2004) dibaca (K20) |
| pheromone_interval_weeks | integer | 8 | ✓ |
| pheromone_lead_days | integer | 7 | [H] (pengingat muncul sebelum jatuh tempo) |
| census_interval_days | integer | 30 | ✓ |
| device_offline_factor | numeric | 2 | [H] (offline bila tidak ada data > faktor × interval kirim) |
| device_offline_min_s | integer | 30 | [H] (batas bawah, terutama untuk mode peragaan) |
| report_interval_s | integer | 86400 (lapangan) | interval kirim perangkat |
| demo_mode | boolean | false | bila `true`, interval kirim = 5 detik; reset peragaan dan "jalankan evaluasi sekarang" aktif |

### users
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | uuid PK | |
| cooperative_id | uuid FK, null | `null` = admin Tarupala |
| name | text | |
| phone_e164 | text unik | dipakai untuk login |
| password_hash | text | |
| role | enum `tarupala_admin`, `manager`, `ics_officer`, `field_officer` | manager = pengurus |
| is_active | boolean | |

### sessions (K28)
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | uuid PK | |
| user_id | uuid FK | |
| token_hash | text unik | SHA-256 dari token acak di cookie `trp_session`; token aslinya tidak disimpan |
| last_used_at | timestamptz | diperbarui saat dipakai |
| expires_at | timestamptz | `last_used_at` + 7 hari (K30) |
| user_agent | text, null | untuk daftar sesi aktif |

Keluar (logout) atau pengguna dinonaktifkan → baris sesi dihapus.

### recipients
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | uuid PK | |
| cooperative_id | uuid FK | |
| user_id | uuid FK, null | bila penerima juga pengguna |
| name | text | |
| phone_e164 | text | |
| role_label | text | mis. pengurus, ICS, pendamping, petugas |
| subscribed_types | text[] | dari daftar jenis pesan di bawah |
| wa_opt_in_at | timestamptz, null | WhatsApp mensyaratkan persetujuan penerima |
| is_active | boolean | |

Jenis pesan (`subscribed_types`, sesuai tabel 341 pesan di Paket Konteks 7c): `weekly_catch_summary`, `monthly_ipm_report`, `census_reminder`, `pheromone_reminder`, `risk_period_notice`, `alert_yellow_red`. Jenis pesan untuk `device_offline` ditentukan di `05-pesan-whatsapp.md`.

### blocks
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | uuid PK | |
| cooperative_id | uuid FK | |
| code | text | unik per koperasi, mis. `B3` |
| name | text | |
| area_ha | numeric | |
| land_type | enum `mineral`, `peat` | |
| felling_date | date NOT NULL | tanggal kebun tua ditumbang |
| planting_date | date, null | |
| centroid_lat, centroid_lng | numeric, null | |

### monitoring_points
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | uuid PK | |
| cooperative_id | uuid FK | |
| block_id | uuid FK | |
| kind | enum `sentinel`, `rain_gauge`, `peat_well` | |
| code | text | unik per koperasi, mis. `S1`, `H1`, `G1` |
| name | text | |
| lat, lng | numeric, null | |
| mm_per_tip | numeric, null | khusus `rain_gauge`, bawaan 0,2 |
| sensor_offset_cm | numeric, null | khusus `peat_well` ultrasonik: tinggi sensor di atas permukaan gambut |
| is_active | boolean | |

### devices
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | uuid PK | |
| cooperative_id | uuid FK | |
| device_uid | text unik | mis. `TRP-D01`, `TRP-SIM-02` |
| api_key_hash | text | |
| hardware | enum `esp32_devkit`, `heltec_v3`, `simulator` | |
| is_simulated | boolean | sumber label "simulasi" di dasbor (K9) |
| report_interval_s | integer, null | menimpa pengaturan koperasi bila diisi |
| last_seen_at | timestamptz, null | |
| last_seq | bigint, null | |
| is_active | boolean | |

### device_sensors
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | uuid PK | |
| device_id | uuid FK | |
| sensor_key | text | sama dengan `readings[].sensor` di payload |
| monitoring_point_id | uuid FK | |
| reading_kind | text | `catch_total`, `rain_tips_total`, `water_distance_cm`, `water_column_cm` |
| active_from | timestamptz | |
| active_to | timestamptz, null | `null` = masih aktif |

Unik: `(device_id, sensor_key)` untuk baris dengan `active_to IS NULL`.

### ingest_messages
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | bigint identity PK | |
| device_id | uuid FK | |
| seq | bigint | unik bersama `device_id` |
| sent_at | timestamptz, null | |
| time_ok | boolean | |
| received_at | timestamptz | |
| via | enum `wifi`, `lora` | |
| gateway_id | text, null | |
| rssi | integer, null | |
| battery_mv | integer, null | |
| raw_payload | jsonb | payload utuh |

### readings
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | bigint identity PK | |
| monitoring_point_id | uuid FK | |
| message_id | bigint FK | |
| device_sensor_id | uuid FK | pemetaan yang dipakai; titik awal penghitung kumulatif dihitung per pemetaan (K29, 02 Bagian 6) |
| measured_at | timestamptz | waktu efektif |
| kind | enum `catch`, `rain_mm`, `water_depth_cm` | besaran ternormalisasi |
| raw_value | numeric | nilai mentah dari payload |
| value | numeric | tangkapan (selisih), mm hujan, atau kedalaman muka air |
| counter_reset | boolean | |

Indeks: `(monitoring_point_id, kind, measured_at)` dan `(device_sensor_id, measured_at)`.

### census_surveys (isian angka mentah, K24)
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | uuid PK | dibuat di HP (isian luring) |
| cooperative_id | uuid FK | |
| block_id | uuid FK | |
| surveyed_at | date | |
| surveyor_user_id | uuid FK | |
| palms_observed | integer | |
| palms_attacked | integer | |
| area_observed_ha | numeric | bawaan = luas blok |
| fronds_observed | integer | pelepah segar diamati |
| fronds_damaged | integer | pelepah segar rusak |
| damaged_frond_pct | numeric | dihitung server |
| attacked_palms_per_ha | numeric | dihitung server |
| notes | text, null | |
| client_created_at | timestamptz | |
| received_at | timestamptz | |

Rumus di server: `damaged_frond_pct = fronds_damaged / fronds_observed × 100` (`null` bila `fronds_observed = 0`); `attacked_palms_per_ha = palms_attacked / area_observed_ha`. Validasi API: `area_observed_ha > 0`, `palms_attacked ≤ palms_observed`, `fronds_damaged ≤ fronds_observed`. Protokol sampling masih [H] dan divalidasi lewat wawancara koperasi.

### alerts
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | uuid PK | |
| cooperative_id | uuid FK | |
| block_id | uuid FK, null | |
| monitoring_point_id | uuid FK, null | |
| device_id | uuid FK, null | diisi untuk `device_offline` |
| type | enum `catch_yellow`, `census_red`, `peat_water_low`, `high_risk_period`, `wet_week`, `pheromone_due`, `census_due`, `device_offline` | |
| level | enum `info`, `yellow`, `red` | kuning dan merah hanya untuk peringatan; `peat_water_low` bisa naik dari yellow ke red |
| status | enum `open`, `acknowledged`, `resolved` | |
| dedupe_key | text | lingkup peringatan, mis. `catch_yellow:<cooperative_id>`; unik untuk baris yang belum `resolved` |
| period_key | text, null | periode, mis. `2026-W51` atau id sensus; unik bersama `dedupe_key` bila terisi |
| title | text | |
| evidence | jsonb | angka pemicu saat dibuat, termasuk ambang yang berlaku, mis. `{"week":"2026-W51","avg_per_trap":10.25,"thresholds":{"catch_yellow_per_trap_week":10}}` |
| latest_evidence | jsonb | angka pemicu terakhir; sama dengan `evidence` saat dibuat |
| trigger_count | integer, default 1 | |
| last_triggered_at | timestamptz | |
| escalated_at | timestamptz, null | waktu naik tingkat yellow → red |
| opened_at | timestamptz | |
| acknowledged_at, acknowledged_by | timestamptz / uuid, null | |
| resolved_at, resolved_by | timestamptz / uuid, null | `resolved_by` null = otomatis |
| resolution_note | text, null | wajib saat ditutup manual |

Indeks unik: `(cooperative_id, dedupe_key)` untuk baris dengan `status <> 'resolved'`; `(cooperative_id, dedupe_key, period_key)` untuk baris dengan `period_key IS NOT NULL`.

### actions
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | uuid PK | |
| cooperative_id | uuid FK | |
| alert_id | uuid FK, null | |
| block_id | uuid FK, null | |
| monitoring_point_id | uuid FK, null | |
| action_type | enum `inspection`, `larvae_collection`, `breeding_site_destroyed`, `insecticide_applied`, `pheromone_replaced`, `replanting`, `trap_maintenance`, `other` | |
| performed_at | timestamptz | |
| performed_by | uuid FK | |
| quantity | numeric, null | mis. jumlah larva, bibit disisip |
| unit | text, null | |
| description | text | |

### notifications
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | uuid PK | |
| cooperative_id | uuid FK | |
| recipient_id | uuid FK | |
| alert_id | uuid FK, null | |
| message_type | text | salah satu jenis pesan di atas |
| template_name | text | |
| channel | enum `preview`, `whatsapp` | diisi dari `WA_SENDER` saat masuk antrean, ditimpa pengirim saat terkirim (K49) |
| variables | jsonb | |
| rendered_text | text | |
| status | enum `queued`, `sent`, `delivered`, `read`, `failed` | `queued` = antrean yang dikirim worker (K26, K28) |
| attempt_count | integer, default 0 | paling banyak 3 percobaan, lalu `failed` |
| next_attempt_at | timestamptz | saat dibuat = waktu dibuat; setelah gagal = +10 detik, lalu +60 detik [H] |
| provider_message_id | text, null | |
| error | text, null | |
| sent_at, status_updated_at | timestamptz, null | |

Indeks: parsial `(next_attempt_at) WHERE status = 'queued'` untuk pengambilan antrean worker (`FOR UPDATE SKIP LOCKED`, 01 §3c; K47).

### monthly_reports
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | uuid PK | |
| cooperative_id | uuid FK | |
| period | char(7) `YYYY-MM` | unik bersama `cooperative_id` |
| generated_at | timestamptz | |
| generated_by | uuid FK, null | `null` = otomatis |
| file_path | text | PDF di volume Docker |
| summary | jsonb | angka ringkasan untuk tampilan |

---

## 4. Riwayat keputusan

| No | Butir | Keputusan |
|---|---|---|
| O2 | Bentuk isian sensus | **Angka mentah** (pokok diamati, pokok terserang, luas diamati, pelepah segar diamati, pelepah segar rusak); server menghitung % pelepah rusak dan pokok terserang/ha. Alasan: angka mentah bisa diperiksa auditor (K24) |
| O3 | Pengingat di tabel `alerts` | Ya, dengan `level: info` dan tertutup otomatis (K21) |
| O5 | Jenis `device_offline` | Masuk, level info, P1 (K19) |
| O7 | Titik awal penghitung kumulatif | Per pemetaan (`device_sensors`), bukan per titik pantau; kolom `readings.device_sensor_id` (K29) |
| O8 | Masa berlaku sesi login | 7 hari sejak terakhir dipakai (K30) |

Rincian aturan untuk O3 dan O5 ada di `04-aturan-peringatan.md`.
