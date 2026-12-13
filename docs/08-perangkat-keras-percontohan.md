# Perangkat Keras Percontohan (Skema Satu Papan)

**Diperbarui:** 11 Desember 2026 · **Pemilik:** Bryant
**Status:** DRAF. Isi berasal dari pemeriksaan foto barang yang datang (10 Des). Butir bertanda ❓ belum diverifikasi; isi kolom "Hasil cek" setelah dicek, lalu kunci dokumen ini.
**Untuk siapa:** agent firmware (`firmware/`) dan Bryant saat merakit. Baca dokumen ini sebelum menentukan pin, tegangan, atau target board.
**Rujukan:** `02-payload-perangkat.md` Bagian 7 (catatan firmware), `00-brief-dan-rencana-kerja.md` Bagian 8 (temuan T2, T3).

---

## 1. Aturan utama

1. **ESP32 bekerja di 3,3 V.** Tidak boleh ada sinyal di atas 3,3 V yang masuk ke GPIO mana pun. Setiap sinyal dari modul bertegangan 5 V harus diturunkan dulu (pembagi tegangan, Bagian 4).
2. **Semua GND disatukan.** Ini berlaku untuk GND ESP32, sensor, dan catu daya tambahan bila dipakai.
3. **Jangan memakai pin terlarang** (Bagian 3c).

---

## 2. Barang yang benar-benar ada

| No | Barang | Kondisi nyata | Beda dengan RAB | Hasil cek |
|---|---|---|---|---|
| 1 | Papan ESP32 | ESP32-WROOM-32 (modul klon, tulisan "ESP-32"), USB-C, chip USB **Silabs CP2102**, tombol **EN** dan **IO0**. ❓ Diduga **38 pin** (±19 per sisi), gaya DevKitC | RAB menyebut **DOIT DevKit V1 30 pin dengan CH340**. Chip utama sama; susunan pin dan lebar papan berbeda | Jumlah pin: ___ |
| 2 | Sensor inframerah | **E18-D80NK** (merek LEFIRCKO), kabel 3 inti ujung serabut: **cokelat = +5 V, biru = GND, hitam = sinyal** | Sama | Tegangan kabel hitam saat diam: ___ V; saat ada benda: ___ V |
| 3 | Sensor ultrasonik | **JSN-SR04T**: kepala sensor tahan air + papan modul biru, header jantan 4 pin (5V, Trig, Echo, GND) | Sama | ❓ Versi papan (2.0 / 3.0): ___ |
| 4 | Breadboard | 830 lubang, jalur daya di kedua sisi | Sama | — |
| 5 | Kabel jumper | **Male–male** saja (±65) | Sama, tetapi kurang cocok (Bagian 5) | — |
| 6 | Modul daya breadboard | **HW-227** (setara MB102): masukan mini-USB atau colokan DC, keluaran 5 V / 3,3 V per sisi lewat jumper, regulator AMS1117-3.3 | **Tidak ada di RAB** (❓ bonus/asal-usul belum jelas) | — |

Barang yang **tidak ada** dan penggantinya:

| Kebutuhan | Pengganti | Catatan |
|---|---|---|
| Tombol tekan (penakar hujan) | **Tombol IO0 di papan ESP32** (GPIO0) | Lihat Bagian 3b. Cadangan: kabel jumper dari GPIO33 yang disentuhkan ke GND |
| Resistor pembagi tegangan | **Harus dibeli:** 10 kΩ, ¼ W, berkaki (THT), 10 buah | Wajib sebelum JSN-SR04T disambung ke ESP32 |
| Kabel jumper female | **Harus dibeli:** female–male dan female–female, masing-masing satu ikat | Header JSN-SR04T dan ESP32 sama-sama jantan |

---

## 3. Pin

### 3a. Usulan pemetaan

Pemetaan ini usulan dan boleh diubah agent asal tetap mematuhi 3c. Bila diubah, perbarui tabel ini lewat Bryant.

| Fungsi | `sensor` di payload | GPIO | Mode | Catatan |
|---|---|---|---|---|
| Sinyal E18-D80NK | `ir1` | **27** | `INPUT_PULLUP` | Aktif LOW (NPN): LOW = ada benda. Debounce/kunci ±300 ms (02 §7) |
| Penakar hujan (tombol IO0) | `btn1` | **0** | `INPUT_PULLUP` | Aktif LOW. Debounce ±50 ms. Lihat 3b |
| JSN-SR04T TRIG | `us1` | **26** | `OUTPUT` | Pulsa HIGH 10–20 µs, kalibrasi saat uji |
| JSN-SR04T ECHO | `us1` | **25** | `INPUT_PULLDOWN` | **Wajib lewat pembagi tegangan** (Bagian 4). Pull-down internal agar pin kosong tidak terbaca sebagai jarak (K53); dengan pembagi 4c HIGH turun ke ±2,9 V, masih HIGH. Bila jarak sering hilang saat uji, coba `INPUT` |

### 3b. Catatan GPIO0 sebagai tombol hujan

- GPIO0 adalah pin *strapping*. Bila ditekan saat papan menyala atau di-reset, ESP32 masuk mode upload, bukan menjalankan program. Setelah program berjalan, tombol aman ditekan berkali-kali.
- Papan sudah punya resistor pull-up untuk GPIO0, jadi `INPUT_PULLUP` hanya tambahan.
- Firmware tidak boleh mengonfigurasi GPIO0 sebagai output.
- Untuk presenter: tekan **IO0** (bukan EN), 5 kali = 1 mm hujan (`mm_per_tip` = 0,2).

### 3c. Pin yang tidak boleh dipakai

| GPIO | Alasan |
|---|---|
| 6–11 | Tersambung ke memori flash. Memakainya membuat papan macet |
| 1, 3 | UART0 (Serial monitor dan upload) |
| 12 | *Strapping*: bila HIGH saat boot, tegangan flash salah dan papan gagal boot |
| 2, 5, 15 | *Strapping*; hindari untuk sensor |
| 34–39 | Hanya input dan tanpa pull-up internal. Boleh untuk ECHO, **jangan** untuk E18 atau tombol |

### 3d. Target PlatformIO

- Board di PlatformIO: `esp32doit-devkit-v1` (rencana awal) atau `esp32dev`. Keduanya memakai chip yang sama dan menghasilkan firmware yang sama. Pilih satu, jangan dicampur.
- **Jangan bergantung pada `LED_BUILTIN`.** Papan ini bukan DOIT asli, jadi letak LED bawaan (bila ada) harus dicek dulu.
- Port USB: chip CP2102. Di Windows memakai driver CP210x. Di WSL2, port baru terlihat setelah disambungkan dengan `usbipd-win` (`usbipd attach --wsl ...`), lalu muncul sebagai `/dev/ttyUSB0`. Cara lain: jalankan upload dan monitor dari sisi Windows.

---

## 4. Rangkaian

### 4a. Daya

Kedua sensor mengambil **5 V dari pin VIN/5V ESP32** saat ESP32 tersambung USB (±4,7 V setelah dioda; cukup untuk kedua sensor). Arus total kecil.

HW-227 **tidak dipakai** kecuali ada alasan. Bila dipakai:
- Set jumper sisi sensor ke **5 V**.
- Satukan GND HW-227 dengan GND ESP32.
- **Jangan** menyambung 5 V HW-227 ke VIN ESP32 saat USB ESP32 masih tercolok (dua sumber 5 V beradu).

### 4b. E18-D80NK

```
cokelat ── 5V/VIN ESP32
biru    ── GND
hitam   ── GPIO27   (INPUT_PULLUP, aktif LOW)
```

- **Sebelum kabel hitam disambung ke GPIO:** nyalakan sensor dengan 5 V saja, ukur tegangan kabel hitam terhadap GND saat tidak ada benda. Bila ±0 V atau mengambang, aman. Bila ±5 V, kabel hitam juga perlu pembagi tegangan seperti 4c. Catat hasilnya di Bagian 2.
- Ujung kabel serabut harus dilapisi timah, disolder ke pin header, atau dijepit terminal sekrup. Jangan ditancapkan langsung ke breadboard dalam keadaan serabut: sambungan putus-sambung akan terbaca sebagai hitungan palsu.
- Jangkauan diatur lewat potensiometer di belakang sensor, agar dinding ember seberang tidak ikut terdeteksi.

### 4c. JSN-SR04T dengan pembagi tegangan

```
JSN 5V   ── 5V/VIN ESP32
JSN GND  ── GND
JSN Trig ── GPIO26
JSN Echo ──[10k]──┬── GPIO25
                  [10k]
                  [10k]
                   │
                  GND
```

- Tiga resistor bernilai sama: satu di atas, dua (seri) di bawah, sehingga 5 V menjadi ±3,33 V. Nilai lain (1 kΩ–10 kΩ) boleh asal ketiganya sama. **Jangan** memakai 1 kΩ + 2,2 kΩ (hasilnya ±3,44 V).
- **Uji pembagi dulu:** sambungkan ujung atas ke 5 V (bukan ke Echo), ukur titik tengah. Harus ±3,3 V. Baru setelah itu ganti dengan Echo.
- **Opsi tanpa resistor (hanya bila papan versi 3.0 dan tertulis mendukung 3,0–5,5 V):** beri daya JSN dari 3V3 ESP32, Echo langsung ke GPIO25. Ukur kestabilan jarak dulu; pada tegangan rendah jangkauan bisa berkurang. Papan versi 2.0 hanya 5 V.

### 4d. Penempatan fisik

- ❓ Papan ESP32 38 pin terlalu lebar untuk breadboard 830: bila ditancapkan, satu sisi pin hampir tidak bisa dijangkau. Usulan: **ESP32 tidak ditancapkan**. Breadboard dipakai untuk pembagi tegangan dan pembagian 5 V/GND, lalu disambung ke header ESP32 dengan jumper female–male.
- JSN-SR04T punya zona buta ±20–25 cm. Ember 20 L tingginya ±37 cm. Untuk langkah peragaan "air >40 cm dari sensor", sensor harus dipasang pada penyangga di atas ember sehingga jarak total sensor–dasar ember ±60 cm (T3). Ukur `sensor_offset_cm` setelah penyangga jadi.
- Ambil beberapa sampel per pengukuran dan kirim **median** (02 §7). Beri jeda antarpengukuran (mulai ±60 ms) dan batas waktu baca Echo (mulai ±30 ms); kalibrasi saat uji.

---

## 5. Belanja tambahan

| Barang | Jumlah | Perkiraan biaya | Wajib? |
|---|---|---|---|
| Resistor 10 kΩ ¼ W (THT) | 10 | Ribuan rupiah | **Wajib** |
| Kabel jumper female–male | 1 ikat | Murah | **Wajib** |
| Kabel jumper female–female | 1 ikat | Murah | Disarankan |
| Terminal sekrup 3 pin atau pin header (untuk kabel E18) | 1 | Murah | Disarankan bila tidak ada solder |

Belanja ini di luar total RAB Skema Satu Papan (Rp218.148); batasan di brief Bagian 2c sudah menyebut resistor sebagai tambahan.

---

## 6. Urutan uji

1. Pasang USB ESP32 → upload program kosong / blink → Serial monitor jalan. Catat port dan board yang dipakai.
2. Tombol IO0 → hitung tekanan di Serial (debounce 50 ms). Cek bahwa reset **tanpa** menekan IO0 boot normal.
3. E18: ukur tegangan kabel hitam (4b) → sambung ke GPIO27 → jatuhkan benda 4–5 cm, hitung di Serial; kalibrasi kunci ±300 ms.
4. JSN-SR04T: uji pembagi (4c) → sambung → baca jarak di Serial; cek zona buta dan pantulan di ember.
5. Gabung ketiganya → kirim payload `02` ke server (atau server tiruan) dengan `device_id` `TRP-D01`.
6. Foto rangkaian untuk lampiran RAB (daftar hasil no. 20).

---

## 7. Yang perlu diperbarui setelah dicek

- Isi kolom "Hasil cek" di Bagian 2 (jumlah pin, versi JSN, tegangan E18).
- Bila papan memang 38 pin: catat di log keputusan brief sebagai temuan (papan berbeda dengan RAB, tidak berpengaruh ke biaya).
- Bila pemetaan pin berubah: perbarui Bagian 3a.
- Setelah semua ❓ terjawab: ubah status menjadi TERKUNCI.
