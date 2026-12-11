# F01 — Firmware Skema Satu Papan (`TRP-D01`), sebelum barang lengkap

**Jalur:** firmware · **Menulis di:** `firmware/`, resep `test` di `justfile` · **Prioritas:** P0 (papan fisik adalah sumber S1, H1, G1 di peragaan; jaring pengamannya mode cadangan A06)
**Mulai setelah:** A03 (ingest) di `main`. Kerjakan di worktree sendiri: `just agent fw` → `../tarupala-fw`, branch `agent/fw`. Boleh paralel dengan A06 dan S01.
**Baca dulu:** `firmware/CLAUDE.md`; `docs/08-perangkat-keras-percontohan.md` (seluruhnya; pin, tegangan, larangan pin); `docs/02-payload-perangkat.md` §1–§5 dan §7; `contracts/device-payload.schema.json`; `docs/01-arsitektur.md` Bagian 6 (NVS dan perintah Serial); `docs/00` K9, K14, K25, K29, temuan T2/T3. Tidak perlu membaca `apps/web`, `design/`, isi aturan, atau `whatsapp/`.

## Keadaan barang (11 Des)

Barang yang sudah ada: papan ESP32 (klon DevKitC, CP2102, kemungkinan 38 pin), E18-D80NK, JSN-SR04T, breadboard, dan jumper male–male. Resistor pembagi dan jumper female belum ada, jadi **JSN-SR04T belum boleh disambung ke ESP32**. Tombol hujan memakai tombol **IO0** di papan (08 §3b).

Akibatnya, tiket ini dibuktikan dengan **tes native + Wokwi**. Uji di papan sungguhan hanya sebatas yang aman tanpa resistor (Langkah 8), dan Bryant yang menjalankannya.

## Tujuan

Saat barang lengkap, Bryant cukup merakit sesuai 08 §4, mengisi Wi-Fi/URL lewat Serial, lalu mengikuti urutan uji 08 §6. Yang tersisa hanya kalibrasi angka (kunci IR, jeda/batas waktu Echo, `sensor_offset_cm` di server), tanpa menulis ulang logika.

## Langkah

1. **Proyek PlatformIO** di `firmware/`:
   - `platformio.ini` dengan dua env:
     - `esp32doit`: nama env tetap seperti di `firmware/CLAUDE.md`, tetapi `board = esp32dev` karena papan nyata adalah klon DevKitC, bukan DOIT (08 §3d). Pakai satu board saja, jangan dicampur.
     - `native`: untuk `pio test -e native`.
   - `heltec_v3` belum dibuat. Strukturnya cukup memungkinkan env itu ditambahkan nanti.
   - Dependensi: ArduinoJson 7 dan Preferences (bawaan core). Kunci versi platform dan pustaka di `platformio.ini`. **WiFiManager tidak dipakai** (P1).
   - Jangan memakai `LED_BUILTIN` (08 §3d).
2. **Pisahkan logika inti dari Arduino.**
   - `lib/tarupala_core/` berisi C++ murni tanpa `Arduino.h`, sehingga bisa dikompilasi di env `native`. Isinya:
     - penghitung dengan kunci waktu (IR ±300 ms, tombol ±50 ms); waktu diterima dari luar (`now_ms`);
     - median sampel jarak, termasuk menyaring sampel gagal;
     - aturan `seq` (Langkah 4);
     - penyusun payload 02 (ArduinoJson juga jalan di native);
     - pembatas interval (Langkah 5);
     - pengurai perintah Serial (Langkah 6).
   - `src/` hanya berisi lem Arduino: ISR, Preferences, Wi-Fi, NTP, HTTP, dan Serial.
   - Semua pin ada di satu berkas `include/board_pins.h`, sesuai 08 §3a: IR 27, tombol 0, TRIG 26, ECHO 25. Bila pemetaan ini diubah, tulis usulan; jangan menyentuh `docs/08`.
3. **Sensor:**
   - **IR (`ir1`, `catch_total`):** GPIO27 `INPUT_PULLUP`, aktif LOW. Hitung di **ISR** pada sisi turun, dengan kunci `TRP_IR_LOCK_MS` (bawaan 300). Benda jatuh hanya lewat beberapa milidetik, dan `loop()` bisa tertahan HTTP sampai 5 detik, jadi polling tidak cukup.
   - **Tombol hujan (`btn1`, `rain_tips_total`):** GPIO0 `INPUT_PULLUP`, aktif LOW, ISR dengan kunci `TRP_BTN_LOCK_MS` (bawaan 50). GPIO0 **tidak pernah** dijadikan output. Ingat bahwa menekan IO0 saat reset membuat papan masuk mode upload (08 §3b).
   - **Ultrasonik (`us1`, `water_distance_cm`):**
     - ambil `TRP_US_SAMPLES` sampel (bawaan 5);
     - beri jeda `TRP_US_GAP_MS` (bawaan 60) antarsampel dan batas waktu Echo `TRP_US_TIMEOUT_US` (bawaan 30000);
     - kirim median sampel yang sah, dibulatkan 0,1 cm;
     - bila sampel yang sah kurang dari separuh, **item `us1` tidak dikirim** pada kiriman itu. Jangan mengirim 0 atau angka karangan. Payload tetap sah karena `readings` masih berisi `ir1` dan `btn1`.
     - Firmware **tidak** mengurangi offset atau mengonversi satuan (02 prinsip 4).
   - Semua nilai kalibrasi di atas dibuat sebagai *build flag* `-D...` dengan nilai bawaan di `platformio.ini`, supaya bisa diubah tanpa menyentuh logika.
4. **NVS dan `seq`** (01 §6; nama kunci persis: `seq`, `catch_total`, `rain_total`, `wifi_ssid`, `wifi_pass`, `server_url`, `device_id`, `device_key`):
   - Penghitung ditambah di ISR, lalu disimpan ke NVS di `loop()` bila nilainya berubah. Jangan menulis NVS di dalam ISR. Pembacaan bersama ISR harus aman (critical section).
   - `seq` dinaikkan dan **disimpan sebelum** payload dikirim, sehingga setelah papan mati tidak ada nomor yang terpakai dua kali.
   - Aturan nilai: `seq = max(seq_nvs + 1, epoch_detik)` bila jam sudah sinkron, atau `seq_nvs + 1` bila belum. Alasannya, setelah flash dihapus `seq` kecil akan dianggap ganda atau "seq mundur" oleh server (02 §6), sehingga tangkapan tidak terhitung. Pendekatan ini sama dengan simulator (S01).
   - Nilai awal NVS saat flash pertama:
     - `device_id` = `TRP-D01`, `device_key` = `trp-demo-key-d01`. Ini kunci contoh fixture, bukan rahasia.
     - `server_url`, `wifi_ssid`, dan `wifi_pass` **kosong**. Diisi lewat Serial. Tidak ada kata sandi Wi-Fi atau IP laptop di repo.
   - Selama `server_url` atau Wi-Fi kosong, papan tetap menghitung dan mencetak payload ke Serial, tetapi tidak mengirim.
5. **Kirim** (02 §2–§5, 01 §6):
   - `POST {server_url}/api/v1/ingest` dengan header `X-Device-Key` dan `Content-Type: application/json`. Batas waktu HTTP 5 detik.
   - Isi payload: `schema: 1`, `via: "wifi"`, `gateway_id: null`, `battery_mv: null` (K14), `rssi` dari `WiFi.RSSI()` dan dibatasi ke −150..0.
   - **Waktu:** jam diambil dari NTP (`configTime`, zona `Asia/Jakarta`). Bila jam sudah sinkron, `sent_at` diisi ISO 8601 dengan zona (mis. `2026-12-16T09:12:30+07:00`) dan `time_ok: true`. Bila belum sinkron, `sent_at: null` dan `time_ok: false`. Memakai `server_time` sebagai cadangan jam adalah P1.
   - **Interval:**
     - Kiriman pertama dilakukan `TRP_FIRST_INTERVAL_S` (bawaan 10) setelah menyala.
     - Setelah itu ikuti `next_interval_s` dari respons 200, dibatasi ke `[TRP_MIN_INTERVAL_S, TRP_MAX_INTERVAL_S]` (bawaan 2 dan 60). Alasannya, di luar `demo_mode` server membalas 86400; tanpa batas, papan baru tahu `demo_mode` sudah menyala keesokan harinya. Ini asumsi untuk percontohan, catat di laporan.
     - Bila gagal (jaringan, 4xx, 5xx), coba lagi pada interval yang sedang berlaku, **bukan lebih cepat**. Penghitung kumulatif membuat ini aman.
   - Setiap payload dicetak ke Serial sebagai **satu baris JSON** diawali `PAYLOAD `. Sesudahnya satu baris `HTTP <kode> next=<s>`. Kunci perangkat tidak pernah dicetak.
6. **Perintah Serial** (115200 baud; P0 sesuai 01 §6):
   - `status`: Wi-Fi tersambung atau tidak, IP papan, `server_url`, `device_id`, kode HTTP terakhir, `next_interval_s`, nilai penghitung, `seq`, dan apakah jam sudah sinkron. Kunci ditampilkan sebagai `****`.
   - `wifi <ssid> <password>`: simpan, lalu sambung ulang. SSID yang memakai spasi boleh ditolak; catat sebagai batasan.
   - `url <http://…>`: simpan tanpa garis miring di akhir. Tolak bila tidak diawali `http://` atau `https://`.
   - `id <TRP-…>`: simpan setelah dicek dengan pola `^TRP-[A-Z0-9-]{2,32}$`. Nilai `TRP-SIM-*` ditolak karena papan fisik tidak boleh mengaku perangkat simulasi (K9).
   - `key <kunci>`: simpan.
   - Satu perintah tambahan saja: `send` = kirim sekarang, untuk uji. Jangan membuat perintah untuk mengubah penghitung atau `seq`.
7. **Wokwi** (`firmware/diagram.json` + `firmware/wokwi.toml`):
   - Rangkaian: ESP32 DevKitC; tombol di GPIO27 sebagai E18 (aktif LOW); tombol di GPIO0 sebagai IO0; HC-SR04 di TRIG 26 / ECHO 25 sebagai JSN-SR04T. Di Wokwi tidak perlu pembagi tegangan, tetapi tulis di diagram (bagian `"//"` atau README) bahwa rangkaian nyata wajib memakainya.
   - Wi-Fi `Wokwi-GUEST` dipakai untuk menguji sambungan dan NTP.
   - **Bila `WOKWI_CLI_TOKEN` tersedia di lingkungan:** jalankan `wokwi-cli` dengan skenario otomatis: 3× tekan IR, 5× tekan IO0, atur jarak 43,5 cm. Pastikan baris `PAYLOAD` berisi `catch_total` 3, `rain_tips_total` 5, dan `water_distance_cm` ±43,5.
   - **Bila tidak tersedia:** siapkan berkasnya saja dan tulis cara menjalankannya di `firmware/README.md` (ekstensi Wokwi di VS Code), lalu sebutkan di laporan bahwa uji Wokwi belum dijalankan. **Jangan meminta atau menyimpan token di repo.**
   - Kiriman HTTP dari Wokwi ke stack lokal tidak wajib. Wokwi tidak bisa menjangkau `localhost` tanpa gateway khusus.
8. **Uji papan sungguhan tanpa resistor (dijalankan Bryant, agent menyiapkan perintah di `firmware/README.md`):**
   - Persiapan sekali: `sudo usermod -aG dialout $USER`, lalu logout dan login lagi. Port CP2102 muncul sebagai `/dev/ttyUSB0` (Ubuntu native, tanpa usbipd).
   - Yang disambung **hanya USB**. E18 dan JSN dilepas, dan GPIO27 dibiarkan kosong (pull-up = tidak ada hitungan).
   - `pio run -e esp32doit -t upload && pio device monitor -b 115200`.
   - Isi `wifi`, lalu `url http://<IP laptop>` (dari `hostname -I`). Laptop dan papan harus di jaringan yang sama (K25).
   - Dengan stack `just dev` + `just reset-demo` menyala: tekan IO0 5 kali, lalu pastikan `HTTP 200` di Serial dan H1 bertambah 1,0 mm di `getOverview` (atau rincian titik H1). Item `us1` tidak dikirim karena Echo tidak tersambung.
   - Mulai ulang papan **tanpa** menekan IO0: papan harus boot normal, dan `seq` serta `rain_tips_total` berlanjut dari nilai sebelumnya.
9. **Tes native** (`firmware/test/`, Unity, `pio test -e native`). Yang diuji:
   - kunci IR: dua tepi turun dalam 300 ms = 1 hitungan, lewat 300 ms = 2. Begitu juga tombol dengan 50 ms;
   - median: jumlah sampel ganjil dan genap, sampel gagal dibuang, dan `us1` dilewati bila sampel sah kurang dari separuh;
   - `seq`: selalu naik; lompat ke epoch saat jam sinkron; tidak turun saat jam belum sinkron;
   - payload sah terhadap `contracts/device-payload.schema.json`. Tes native menulis contoh payload (lengkap, tanpa `us1`, jam belum sinkron) ke berkas, lalu skrip pemeriksa memvalidasinya dengan jsonschema (`uv run --with jsonschema`). Skrip ini ada di `firmware/tools/` dan dijalankan oleh resep `just test`;
   - pembatas interval: 86400 → 60, 0 atau 1 → 2, respons gagal → interval lama;
   - pengurai Serial: perintah sah, `id TRP-SIM-02` ditolak, `url` tanpa skema ditolak, garis miring di akhir dibuang.
   - Tambahkan ke resep `just test`: jalankan `pio test -e native` dan pemeriksa skema bila `firmware/platformio.ini` ada. S01 juga mengubah resep ini, jadi bila bentrok saat merge, ambil keduanya.

## Definition of done

- [ ] `cd firmware && pio test -e native` lolos, dan `just test` ikut menjalankannya bersama pemeriksa skema.
- [ ] `cd firmware && pio run -e esp32doit` sukses. Sebutkan ukuran flash dan RAM dari keluarannya.
- [ ] `just check-spec` lolos.
- [ ] Wokwi: dijalankan dengan `wokwi-cli` dan lampirkan baris `PAYLOAD`-nya, **atau** berkas siap dan disebut belum dijalankan (lihat Langkah 7).
- [ ] `firmware/README.md` berisi: rakit (rujuk 08 §4, jangan disalin), flash, perintah Serial, urutan uji 08 §6 dengan perintah persisnya, uji Langkah 8, dan daftar build flag kalibrasi beserta artinya.
- [ ] Tidak ada SSID, kata sandi Wi-Fi, IP pribadi, atau token di berkas yang di-commit. Folder `.pio/` tidak ikut ter-commit: pastikan `firmware/.gitignore` memuat `.pio/`, tanpa mengubah `.gitignore` di akar repo.
- [ ] `git status --short` hanya berisi `firmware/` dan `justfile` (ditambah usulan di `docs/proposals/` bila ada).
- [ ] Laporan menyebut langkah 8 sebagai "siap diuji Bryant" (bukan selesai), kecuali Bryant ikut menjalankannya di sesi ini.

## Bukan bagian tiket ini

- WiFiManager / portal konfigurasi (P1), `server_time` sebagai cadangan jam (P1), dan env `heltec_v3` / LoRa.
- Kalibrasi angka sungguhan (kunci IR, Echo, `sensor_offset_cm`). Ini dikerjakan saat barang lengkap.
- Mengubah `docs/08` (pin, versi JSN, hasil cek). Itu bagian Bryant; tulis usulan bila perlu.
- Server, simulator, dan tampilan.
