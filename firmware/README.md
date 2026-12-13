# Firmware Tarupala: Skema Satu Papan (`TRP-D01`)

Satu papan ESP32 membawa tiga sensor dan mengirim payload `docs/02-payload-perangkat.md` ke `POST {server_url}/api/v1/ingest`:

| `sensor` | `kind` | Sumber | GPIO |
|---|---|---|---|
| `ir1` | `catch_total` | E18-D80NK (inframerah, aktif LOW) | 27 |
| `btn1` | `rain_tips_total` | Tombol **IO0** di papan (5 tekan = 1 mm) | 0 |
| `us1` | `water_distance_cm` | JSN-SR04T (TRIG / ECHO) | 26 / 25 |

Pin hanya didefinisikan di `include/board_pins.h` (sesuai 08 §3a).

## Struktur

```
platformio.ini          env esp32doit (board esp32dev) + native; build flag kalibrasi
include/board_pins.h    satu-satunya tempat pin
lib/tarupala_core/      C++ murni tanpa Arduino.h: kunci hitungan, median jarak, seq,
                        penyusun payload, pembatas interval, pengurai perintah Serial
src/main.cpp            lem Arduino: ISR, NVS (Preferences), Wi-Fi, NTP, HTTP, Serial
test/test_core/         tes Unity untuk lib/tarupala_core (pio test -e native)
tools/check_payload_samples.py   validasi contoh payload terhadap contracts/device-payload.schema.json
diagram.json, wokwi.toml, wokwi/f01.test.yaml   simulasi Wokwi
```

## Rakit

Ikuti `docs/08-perangkat-keras-percontohan.md` Bagian 4 (daya, E18, JSN-SR04T dengan pembagi tegangan, penempatan). Aturan utamanya: **tidak ada sinyal 5 V yang masuk GPIO**. ECHO JSN-SR04T hanya boleh disambung lewat pembagi tegangan 08 §4c, dan kabel hitam E18 diukur dulu (08 §4b).

Catatan firmware untuk perakitan:

- GPIO25 (ECHO) dipasang `INPUT_PULLDOWN`, supaya ECHO yang belum tersambung tidak terbaca sebagai jarak. Dengan pembagi 08 §4c (atas 10 kΩ, bawah 20 kΩ) tegangan HIGH turun dari ±3,3 V menjadi ±2,9 V, masih terbaca HIGH. Kalau bacaan jarak sering hilang setelah dirakit, ini yang pertama dicek.
- GPIO0 tidak pernah dijadikan output. Menekan IO0 **saat reset/menyala** membuat papan masuk mode upload (08 §3b).
- `LED_BUILTIN` tidak dipakai.

## Flash

Sekali saja di Ubuntu: `sudo usermod -aG dialout $USER`, lalu logout dan login lagi. Port CP2102 muncul sebagai `/dev/ttyUSB0`.

```
cd firmware
pio run -e esp32doit                                           # build saja
pio run -e esp32doit -t upload && pio device monitor -b 115200 # flash + Serial
```

Saat flash pertama, NVS diisi `device_id = TRP-D01` dan `device_key = trp-demo-key-d01` (kunci contoh fixture, bukan rahasia). `wifi_ssid`, `wifi_pass`, dan `server_url` sengaja kosong; isi lewat Serial. Selama kosong, papan tetap menghitung dan mencetak payload, tetapi tidak mengirim.

Flash ulang **tidak** menghapus NVS (penghitung, `seq`, Wi-Fi tetap). Untuk mulai dari nol: `pio run -e esp32doit -t erase` lalu upload lagi. Setelah itu server akan melihat penghitung turun (= reset, 02 §6) dan `seq` melompat ke detik epoch begitu jam sinkron.

## Perintah Serial (115200 baud)

| Perintah | Hasil |
|---|---|
| `status` | Wi-Fi, IP papan, `server_url`, `device_id`, kunci (`****`), kode HTTP terakhir, `next_interval_s`, penghitung, `seq`, jam sinkron atau belum |
| `wifi <ssid> <password>` | Simpan dan sambung ulang. Password kosong = jaringan terbuka (mis. `wifi Wokwi-GUEST`) |
| `url http://<IP laptop>` | Simpan tanpa garis miring di akhir. Harus diawali `http://` atau `https://` |
| `id <TRP-…>` | Pola `^TRP-[A-Z0-9-]{2,32}$`. `TRP-SIM-*` ditolak (khusus simulator, K9) |
| `key <kunci>` | Simpan kunci perangkat (tidak pernah dicetak) |
| `send` | Kirim sekarang (untuk uji) |

Tidak ada perintah untuk mengubah penghitung atau `seq`.

Keluaran setiap kiriman, dua baris:

```
PAYLOAD {"schema":1,"device_id":"TRP-D01","seq":1797387150,...}
HTTP 200 next=5
```

`HTTP -` berarti belum dikirim (Wi-Fi belum tersambung atau `url` kosong); angka negatif adalah galat jaringan dari HTTPClient (mis. `-1` connection refused, `-11` read timeout).

## Perilaku

- **Hitungan:** IR dan tombol dihitung di ISR (sisi berubah, `CHANGE`). Satu hitungan terjadi pada sisi ke LOW bila jalur sudah tenang selama kunci waktu (`TRP_IR_LOCK_MS` / `TRP_BTN_LOCK_MS`) sejak sisi terakhir. Pantulan saat benda lewat atau saat tombol dilepas tidak ikut terhitung.
- **NVS:** penghitung ditulis di `loop()` bila berubah (tidak pernah di ISR). Sebelum mengirim, penghitung dan `seq` disimpan dulu.
- **`seq`:** `max(seq_nvs + 1, epoch_detik)` bila jam sinkron, `seq_nvs + 1` bila belum. `seq` hanya dipakai (dan disimpan) saat benar-benar dikirim.
- **Jam:** NTP (`pool.ntp.org`, `time.google.com`) dengan zona `WIB-7` (Asia/Jakarta). Sinkron → `sent_at` `2026-12-16T09:12:30+07:00`, `time_ok: true`; belum → `sent_at: null`, `time_ok: false`.
- **Interval:** kiriman pertama `TRP_FIRST_INTERVAL_S` setelah menyala, lalu `next_interval_s` dari respons 200, dibatasi `[TRP_MIN_INTERVAL_S, TRP_MAX_INTERVAL_S]`. Gagal (jaringan, 4xx, 5xx) → coba lagi pada interval yang sedang berlaku, tidak lebih cepat.
- **Jarak:** `TRP_US_SAMPLES` sampel, median sampel sah dibulatkan 0,1 cm. Bila sampel sah kurang dari separuh, item `us1` tidak dikirim. Firmware tidak mengurangi offset (itu `sensor_offset_cm` di server).

## Build flag kalibrasi

Ada di `[calibration]` pada `platformio.ini`. Ubah nilainya, build, dan flash ulang; logika tidak perlu disentuh.

| Flag | Bawaan | Arti |
|---|---|---|
| `TRP_IR_LOCK_MS` | 300 | Kunci hitungan IR: sisi dalam jendela ini sejak sisi terakhir tidak dihitung. Kalibrasi dengan benda jatuh 4–5 cm (08 §6 langkah 3) |
| `TRP_BTN_LOCK_MS` | 50 | Kunci hitungan tombol IO0 (debounce) |
| `TRP_US_SAMPLES` | 5 | Jumlah sampel jarak per kiriman (1–32) |
| `TRP_US_GAP_MS` | 60 | Jeda antarsampel ultrasonik, mencegah gema sampel sebelumnya |
| `TRP_US_TIMEOUT_US` | 30000 | Batas waktu menunggu pulsa ECHO (µs). Habis = sampel gagal |
| `TRP_US_TRIG_US` | 20 | Lebar pulsa TRIG (µs). 08 §3a: 10–20 µs, kalibrasi saat uji |
| `TRP_FIRST_INTERVAL_S` | 10 | Jeda kiriman pertama setelah menyala |
| `TRP_MIN_INTERVAL_S` | 2 | Batas bawah `next_interval_s` |
| `TRP_MAX_INTERVAL_S` | 60 | Batas atas `next_interval_s`. Di luar `demo_mode` server membalas 86400; tanpa batas ini papan baru tahu `demo_mode` menyala keesokan harinya |

Identitas awal (`TRP_DEFAULT_DEVICE_ID`, `TRP_DEFAULT_DEVICE_KEY`) ada di env `esp32doit` dan hanya dipakai saat NVS masih kosong.

## Tes

```
cd firmware
pio test -e native     # 28 tes logika inti; menulis contoh payload ke .pio/test-out/
```

Dari akar repo, `just test` menjalankan tes native lalu memvalidasi contoh payload (lengkap, tanpa `us1`, jam belum sinkron) terhadap `contracts/device-payload.schema.json`.

## Wokwi

Rangkaian di `diagram.json`: ESP32 DevKitC, tombol merah di GPIO27 (meniru E18, aktif LOW), tombol biru di GPIO0 (meniru IO0), HC-SR04 di TRIG 26 / ECHO 25 (meniru JSN-SR04T). Di Wokwi ECHO langsung ke GPIO25; **rangkaian nyata wajib memakai pembagi tegangan** (08 §4c).

**VS Code** (ekstensi Wokwi, butuh lisensi/akun Wokwi gratis):

1. `cd firmware && pio run -e esp32doit`
2. Buka folder `firmware/` di VS Code, `F1` → **Wokwi: Start Simulator** (membaca `wokwi.toml`).
3. Di terminal Serial Wokwi ketik `wifi Wokwi-GUEST` (jaringan terbuka) untuk uji sambungan dan NTP. Setelah `WIFI tersambung`, `status` harus menunjukkan jam sinkron.
4. Klik tombol merah 3×, biru 5×, klik HC-SR04 dan atur jarak 43,5 cm, lalu ketik `send`. Baris `PAYLOAD` harus berisi `catch_total` 3, `rain_tips_total` 5, `water_distance_cm` ±43,5.

Kiriman HTTP dari Wokwi ke stack lokal tidak diuji: Wokwi tidak bisa menjangkau `localhost` tanpa gateway khusus.

**Otomatis** (`wokwi-cli`, butuh `WOKWI_CLI_TOKEN` di lingkungan; jangan simpan token di repo):

```
cd firmware
pio run -e esp32doit
wokwi-cli --scenario wokwi/f01.test.yaml --timeout 60000 .
```

## Urutan uji 08 §6 dengan firmware ini

Siapkan sekali: `sudo usermod -aG dialout $USER` (logout/login). Semua perintah dari `firmware/`.

1. **USB + Serial.** `pio run -e esp32doit -t upload && pio device monitor -b 115200`. Harus muncul `Tarupala firmware 0.1.0, device_id TRP-D01, ...`. Catat port (`/dev/ttyUSB0`) dan board (`esp32dev`).
2. **Tombol IO0.** Tekan IO0 5×, lalu ketik `status` → `rain_total 5`. Tekan EN (reset) **tanpa** menekan IO0: papan boot normal dan `rain_total` tetap 5.
3. **E18.** Ukur dulu tegangan kabel hitam (08 §4b). Sambung ke GPIO27, jatuhkan benda 4–5 cm beberapa kali, `status` → `catch_total` naik satu per benda. Bila satu benda terhitung dua, naikkan `TRP_IR_LOCK_MS`; bila dua benda beruntun terhitung satu, turunkan.
4. **JSN-SR04T.** Uji pembagi tegangan (08 §4c), sambung, lalu `send` → `us1` muncul di baris `PAYLOAD` dengan jarak yang masuk akal. Cek zona buta (<±25 cm) dan pantulan di ember. Bila `us1` sering hilang, coba `TRP_US_TRIG_US`, `TRP_US_TIMEOUT_US`, atau `TRP_US_GAP_MS`.
5. **Gabung + kirim.** Di laptop (akar repo): `just dev` (atau `just demo`) lalu `just reset-demo`. IP laptop: `hostname -I | awk '{print $1}'`. Di Serial ESP32:
   ```
   wifi <ssid hotspot> <password>
   url http://<IP laptop>
   status
   ```
   Tunggu `HTTP 200 next=<s>`. Papan harus sudah online (kiriman titik awal, K29/K48) sebelum benda pertama dijatuhkan.
6. **Foto rangkaian** untuk lampiran RAB.

## Uji papan sungguhan tanpa resistor (tiket F01 Langkah 8)

Aman dilakukan sebelum resistor dan jumper female datang. **Hanya USB** yang disambung: E18 dan JSN dilepas, GPIO27 kosong (pull-up = tidak ada hitungan).

1. Persiapan sekali: `sudo usermod -aG dialout $USER`, logout dan login lagi. `ls /dev/ttyUSB*` → `/dev/ttyUSB0`.
2. Laptop (akar repo): `just dev` di satu terminal; setelah sehat, `just reset-demo` di terminal lain. Laptop dan papan harus di jaringan yang sama (K25). IP laptop: `hostname -I | awk '{print $1}'`.
3. Flash dan buka Serial:
   ```
   cd firmware
   pio run -e esp32doit -t upload && pio device monitor -b 115200
   ```
4. Di Serial:
   ```
   wifi <ssid> <password>
   url http://<IP laptop>
   status
   ```
   Harus: `wifi tersambung`, `jam sinkron (...)`, lalu dalam ≤60 s muncul `HTTP 200 next=...`.
5. Tekan IO0 5× (jangan saat reset). Tunggu kiriman berikutnya (atau ketik `send`): baris `PAYLOAD` berisi `"rain_tips_total","value":5` (bila mulai dari NVS kosong) dan **tidak ada** `us1` (ECHO tidak tersambung). Lalu `HTTP 200`.
6. Di dasbor (`getOverview` / rincian titik H1), curah hujan H1 bertambah **1,0 mm**.
7. Tekan EN **tanpa** menekan IO0. Papan harus boot normal; baris awal menunjukkan `seq` dan `rain_total` yang sama dengan sebelum reset, dan kiriman berikutnya memakai `seq` yang lebih besar.

Bila `HTTP 401/403`: cek `key`/`id` dengan `status` dan pastikan `TRP-D01` ada di data contoh (`just reset-demo`). Bila `HTTP -1`: IP atau firewall laptop salah, atau papan dan laptop tidak satu jaringan.

## Di WSL2 (laptop Windows)

Diuji 13 Des 2026 (Ubuntu 24.04 di WSL2, mode jaringan NAT, Docker Desktop). Bedanya dengan Ubuntu biasa:

1. **USB ke WSL lewat usbipd-win.** Sekali di PowerShell Administrator: `winget install usbipd`, lalu `usbipd list` (cari `CP2102 USB to UART Bridge Controller`, `10c4:ea60`) dan `usbipd bind --busid <BUSID>`. Setiap kali papan dicolok ulang atau setelah `wsl --shutdown`: `usbipd attach --wsl --busid <BUSID>`. Setelah `usermod -aG dialout`, jalankan `wsl --shutdown` (logout biasa tidak cukup), lalu attach lagi.
2. **IP untuk `url` adalah IP Windows di Wi-Fi, bukan `hostname -I`.** Dalam mode NAT, `hostname -I` memberi IP internal WSL yang tidak terjangkau papan. Pakai `ipconfig` di PowerShell, bagian *Wireless LAN adapter Wi-Fi*. Docker Desktop membuka port 80 di Windows. Bila papan mendapat `HTTP -1`, buka port 80 di firewall Windows: `New-NetFirewallRule -DisplayName "Tarupala 80" -Direction Inbound -Protocol TCP -LocalPort 80 -Action Allow`.
3. **Mengetik di Serial monitor.** Ketikan tidak tampil dan tertimpa baris `PAYLOAD`, tetapi tetap masuk (firmware menyimpan sampai Enter). Lebih nyaman: tempel satu baris utuh, atau buka monitor dengan `pio device monitor -b 115200 --echo --filter send_on_enter`.
4. **SSID peka huruf besar/kecil** dan hanya 2,4 GHz. Bila `status` menunjukkan `tidak tersambung`, cek ejaan SSID dulu, lalu band jaringan.

## Batasan dan asumsi

- SSID yang mengandung spasi tidak bisa diisi lewat `wifi` (kata pertama = SSID, sisanya = password). Ganti nama hotspot bila perlu.
- `https://` diterima, tetapi sertifikat **tidak** diverifikasi (`setInsecure`). Cukup untuk percontohan HTTP di hotspot tertutup; produksi butuh verifikasi sertifikat.
- Batas atas interval 60 s adalah asumsi percontohan (lihat tabel flag).
- `server_time` sebagai cadangan jam, WiFiManager, dan env `heltec_v3` belum dibuat (P1 / nanti).
