# Fixtures: Koperasi Contoh

**Status:** TERKUNCI (9 Desember 2026), keputusan K37 · **Pemilik:** Bryant
**Rujukan:** `02-payload-perangkat.md`, `03-model-data.md`, `04-aturan-peringatan.md` (Bagian 8), `01-arsitektur.md` (Bagian 3f), `contracts/openapi.yaml`.

---

## 1. Isi dan kegunaan

`demo/cooperative.json` berisi satu koperasi contoh, **KUD Percontohan Tarupala** (100 ha, Asia/Jakarta, `demo_mode` menyala):

| Bagian | Isi |
|---|---|
| Data induk | Pengaturan bawaan 04 §3d, 4 pengguna (satu per peran), 4 penerima pesan, 4 blok (B3–B6, @25 ha), 6 titik pantau (S1–S4, H1, G1), 5 perangkat |
| Riwayat | Tangkapan 8 minggu terakhir + minggu berjalan, hujan 14 hari, muka air gambut 48 jam |
| Catatan | 4 sensus (20 hari lalu, semua di bawah ambang), 3 tindakan, 2 peringatan, 6 pesan |

Fixture ini dipakai untuk:
1. **Reset peragaan** (`POST …/demo/reset`, 04 §8c) dan pemuatan awal basis data.
2. **Tes backend** sebagai keadaan awal.
3. **Data tiruan Agent 2:** contoh di `openapi.yaml` memakai ID yang sama, dan angkanya sama dengan fixture bila dimuat pada 16 Des 2026 pukul 08.55 WIB lalu langkah peragaan dijalankan.

---

## 2. Waktu relatif

Semua waktu dihitung dari **T**, yaitu saat fixture dimuat, di zona waktu koperasi. Hasilnya disimpan dalam UTC. Penanda yang dipakai:

| Penanda | Arti |
|---|---|
| `{"$at": "now"}` | T |
| `{"$at": "just_before"}` | T − 60 detik |
| `{"$at": {"week": w, "weekday": d, "time": "HH:MM"}}` | Hari ke-d (1 = Senin) pada minggu ISO berjalan + w, jam lokal |
| `{"$at": {"days_ago": n, "time": "HH:MM"}}` | Tanggal T − n hari, jam lokal |
| `{"$at": {"hours_ago": h}}` | T − h jam |
| `{"$at": {"date": <tanggal relatif>, "time": "HH:MM"}}` | Tanggal relatif (baris berikut), jam lokal |
| `{"$date": {"months_ago": m, "add_months": a, "add_days": d}}` | Tanggal T − m bulan, lalu + a bulan, lalu + d hari. Penambahan bulan kalender; tanggal yang tidak ada dibulatkan ke akhir bulan (sama dengan 04 §4.5) |
| `{"$date": {"days_ago": n}}` | Tanggal T − n hari |
| `{"$date_id": <tanggal relatif>}` | Tanggal relatif dalam format pesan, mis. `14 Apr 2027` (05) |
| `{"$week": w}` | Kode minggu ISO berjalan + w, mis. `2026-W50` |
| `{"$same_as": "evidence"}` | Salinan field `evidence` pada objek yang sama |

`tools/fixtures_resolver.py` adalah penerjemah rujukan. Loader di backend wajib menghasilkan data yang sama persis dengan keluarannya untuk T yang sama.

---

## 3. Pemetaan dan riwayat

Setiap titik pantau punya **dua pemetaan** (`device_sensors`):

| Titik | Riwayat: aktif [awal riwayat, T) | Langsung: aktif sejak T |
|---|---|---|
| S1, H1, G1 | `TRP-SIM-01` (`ir1`, `btn1`, `us1`) | `TRP-D01` papan fisik (`ir1`, `btn1`, `us1`) |
| S2, S3, S4 | `TRP-SIM-01` (`ir2`, `ir3`, `ir4`) | `TRP-SIM-02`, `-03`, `-04` dari proses simulator (`ir1`) |

Ada tiga alasan untuk susunan ini:
- **Riwayat berlabel simulasi.** Seluruh riwayat berasal dari perangkat simulasi, jadi tidak ada data karangan yang tampil seolah-olah dari papan fisik.
- **Titik awal bersih (K29).** Kiriman pertama tiap pemetaan langsung menjadi titik awal, sehingga total lama di NVS papan atau di proses simulator tidak pernah terhitung. Karena itu S1 mulai dari 0 setelah reset, sedangkan tangkapan S2–S4 minggu ini (9, 10, 9) tetap ada.
- **Nomor urut tidak bentrok.** Riwayat memakai nomor urut milik `TRP-SIM-01` saja, sehingga tidak pernah bentrok dengan nomor urut papan fisik atau proses simulator.

**Cara menguraikan `history`** menjadi kiriman perangkat (payload 02):
1. Pada `history.start`, setiap penghitung kumulatif riwayat mengirim total 0 sebagai titik awal.
2. **Tangkapan:** satu kiriman per sentinel per minggu pada `message_at` (Rabu 09.00) dengan total kumulatif. Minggu 0 dikirim pada `just_before`.
3. **Hujan:** satu kiriman per hari pukul 15.00. Jumlah pulsa = mm ÷ `mm_per_tip` (harus bilangan bulat).
4. **Gambut:** `water_distance_cm` = kedalaman + `sensor_offset_cm`.
5. Kiriman diurutkan menurut waktu. `seq` per perangkat dimulai dari 1, dan `time_ok` bernilai `true`.
6. Kiriman diproses lewat normalisasi service ingest (02 Bagian 6) dengan **evaluasi aturan dan pengiriman pesan dimatikan**. Peringatan riwayat sudah tersedia di bagian `alerts`.

---

## 4. Perangkat

| Perangkat | Peran | Catatan |
|---|---|---|
| `TRP-D01` | Papan ESP32 fisik | `last_seen_at` kosong, jadi dianggap offline sampai papan mengirim, dan itu memang benar. Kunci contoh `trp-demo-key-d01` dipasang lewat perintah Serial `key` |
| `TRP-SIM-01` | Perangkat tiruan di server: riwayat dan input tiruan (01 §3f) | `report_interval_s` = 1 tahun, sehingga tidak pernah dianggap offline. Perangkat ini memang tidak mengirim secara berkala |
| `TRP-SIM-02..04` | Proses simulator (profil `demo`) untuk S2–S4 | `last_seen_at` = T, jadi simulator harus mengirim dalam 30 detik. Tangkapan dibuat tetap (0 tambahan) supaya hitungan peragaan pasti. `seq` berbasis detik epoch supaya tetap naik walaupun proses dimulai ulang |

---

## 5. Langkah reset (loader)

1. Tolak bila `APP_ENV=prod`. Endpoint juga menolak bila `demo_mode` mati (04 PN-08).
2. Semua langkah berikut berjalan dalam satu transaksi.
3. Hapus data transaksi koperasi contoh: `readings`, `ingest_messages`, `alerts`, `notifications`, `actions`, `census_surveys`, ditambah `device_sensors` dan `monthly_reports` beserta berkas PDF-nya.
4. Perbarui atau sisipkan data induk:
   - pengaturan ditimpa nilai fixture;
   - kata sandi pengguna disetel ulang ke nilai fixture, tetapi sesi login tetap (presenter tidak keluar);
   - kunci perangkat di-hash SHA-256.
5. Atur `last_seq` perangkat: `TRP-SIM-01` diisi nomor urut riwayat terakhir, perangkat lain dikosongkan.
6. Buat pemetaan riwayat dan pemetaan langsung (Bagian 3).
7. Proses riwayat (Bagian 3), lalu masukkan sensus (nilai turunan dihitung server), tindakan, dan peringatan. Pesan riwayat disimpan dengan `template_name` dan `variables` dari fixture; `rendered_text` dibuat loader dengan renderer template 05 (`whatsapp/templates.py`). Pesan riwayat tidak dikirim.
8. Balas `{reset_at: T, fixtures_loaded: true}`.

**Nomor HP penerima asli** untuk uji WhatsApp tidak ditulis di fixture. Isi `DEMO_RECIPIENT_PHONES` di `.env` (nomor E.164 dipisah koma); loader akan memakainya menggantikan nomor penerima secara berurutan. Dengan begitu nomor pribadi tidak masuk Git.

**Mode cadangan:** saat sumber sebuah titik dialihkan ke `TRP-SIM-01`, server langsung menulis satu kiriman titik awal untuk pemetaan baru itu, berisi total kumulatif saat ini. Dengan begitu tekanan pertama "+1 tangkapan" langsung terhitung.

---

## 6. Angka peragaan setelah reset

| Langkah (Paket Bagian 10) | Keadaan awal | Yang terjadi |
|---|---|---|
| 2. Tangkapan → Kuning | Minggu ini S1 0, S2 9, S3 10, S4 9 (rata-rata 7,0) | **13 benda** di S1 → rata-rata 10,25 → Kuning. Dengan 12 benda rata-ratanya tepat 10,0, belum Kuning |
| 3. Sensus → Merah | Sensus terakhir tiap blok 20 hari lalu, semua di bawah ambang | Isi B3: pokok terserang 6, luas diamati 1 ha → 6,0/ha → Merah |
| 4. Hujan | Hujan hari ini 0 mm | Tombol 5× → 1,0 mm |
| 5. Muka air | G1 terakhir 29,5 cm (aman) | Kuning setelah 2 bacaan ≥35 cm, Merah setelah 2 bacaan >40 cm. Dengan `sensor_offset_cm` 25 [H, dikalibrasi saat merakit]: jarak sensor ke air ≥60 cm → Kuning, >65 cm → Merah (lihat temuan T3) |
| 6. Rekap ISPO | Kuning minggu lalu sudah ditindaklanjuti (4 pokok berlubang dicek, 37 larva dikumpulkan) | Rekap bulan ini menampilkan berdampingan peringatan yang sudah dan belum ditindaklanjuti |

Keadaan lain saat reset:
- B3 sedang di masa rawan bulan ke-15, dan pemberitahuannya sudah ada sejak ±1 bulan lalu.
- Tidak ada pengingat sensus atau feromon yang muncul, karena sensus terakhir 20 hari lalu dan feromon diganti 30 hari lalu.
- Riwayat tangkapan berbentuk naik 1,5 → 6,0, turun ke 5,5, melonjak ke 12,5 (Kuning, lalu larva dikumpulkan), dan minggu ini 7,0. Aturan tren tidak memunculkan peringatan lain.

**Batasan yang perlu diingat:**
- Bila reset dilakukan di minggu pertama sebuah bulan, Kuning minggu lalu bisa jatuh ke bulan sebelumnya dan tidak tampil di rekap bulan ini.
- Jangan reset pada menit pertama hari Senin, karena tangkapan minggu ini ditaruh 1 menit sebelum T.

---

## 7. Akun peragaan (khusus data contoh)

| Peran | Nomor HP (login) | Kata sandi |
|---|---|---|
| `tarupala_admin` | +6281200000001 | `admin-peragaan` |
| `manager` (pengurus) | +6281200000002 | `pengurus-peragaan` |
| `ics_officer` | +6281200000003 | `ics-peragaan` |
| `field_officer` | +6281200000004 | `petugas-peragaan` |

Kata sandi dan kunci perangkat ini hanya untuk koperasi contoh. Loader menolak berjalan di `APP_ENV=prod`.

---

## 8. Verifikasi

```
cd fixtures/tools
python verify_fixtures.py ../demo/cooperative.json
```

Dari akar repo cukup `just check-spec` (menjalankan pemeriksaan ini bersama pemeriksa kontrak dan template).

Fixture diuji untuk enam saat reset: 16 Des 2026, 11, 13, dan 17 Jan 2027, pergantian tahun, dan 31 Mar 2027. Yang diperiksa:
- semua waktu riwayat ada sebelum T, dan kiriman pertama tiap pemetaan menjadi titik awal;
- total tangkapan per minggu sama dengan fixture;
- minggu yang lewat ambang hanya minggu Kuning riwayat, dan aturan tren tidak memunculkan peringatan lain;
- S1 tepat butuh 13 benda;
- hujan hari ini 0 dan gambut aman;
- sensus di bawah ambang dan belum jatuh tempo, feromon belum perlu diingatkan;
- hanya B3 yang di masa rawan, dan tanggal di pemberitahuannya cocok dengan 04 §4.5;
- semua perangkat simulasi online saat T.

`rules_ref.py` adalah implementasi rujukan aturan 04 yang dipakai pemeriksaan ini.
