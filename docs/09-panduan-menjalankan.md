# Panduan menjalankan dan menguji Tarupala

Untuk Bryant (dan anggota kelompok yang memegang laptop peragaan). Semua perintah dijalankan di **terminal Ubuntu (WSL)** dari folder repo:

```bash
cd ~/project/tarupala
```

Ringkasnya ada tiga cara melihat aplikasi:

| Cara | Untuk apa | Perintah | Buka |
|---|---|---|---|
| **A. Stack lengkap (demo)** | Uji sungguhan: api, web, DB, simulator S2–S4, papan ESP32 | `just demo` | http://localhost |
| **B. Web saja dengan data tiruan** | Melihat tampilan cepat tanpa Docker; data dari contoh kontrak | `cd apps/web && pnpm dev` | http://localhost:3000 |
| **C. Tes otomatis** | Memastikan tidak ada yang rusak | `just test` dan `just check-spec` | — |

---

## 1. Persiapan sekali saja

1. **Docker Desktop** harus menyala sebelum `just demo`. Buka dari menu Start (ikon paus). Cek dari WSL: `docker info` tidak boleh galat.
2. **Alat lain** sudah dipasang skrip setup. Cek: `just doctor`.
3. **ESP32 di WSL (untuk flash).** WSL tidak melihat port USB tanpa `usbipd-win`. Di **PowerShell sebagai Administrator**:
   ```powershell
   winget install usbipd
   ```
   Lalu cabut-pasang kabel USB papan. (Langkah menyambungkan papan setiap kali ada di Bagian 4.)
4. **Grup `dialout`** agar WSL boleh membuka port serial: `sudo usermod -aG dialout $USER`, lalu tutup dan buka lagi terminal Ubuntu.
5. **Izinkan HP dan ESP32 membuka laptop (wajib).** Dicek 11 Des: Wi-Fi laptop berprofil *Public*, dan Windows punya aturan yang **memblokir** koneksi masuk ke Docker (`com.docker.backend.exe`) di jaringan Public. Akibatnya `http://<IP laptop>` hanya terbuka dari laptop sendiri. Di **PowerShell sebagai Administrator**:
   ```powershell
   Set-NetConnectionProfile -InterfaceAlias "Wi-Fi" -NetworkCategory Private
   New-NetFirewallRule -DisplayName "Tarupala port 80" -Direction Inbound -Protocol TCP -LocalPort 80 -Action Allow -Profile Private
   ```
   Lakukan lagi `Set-NetConnectionProfile` setiap kali tersambung ke Wi-Fi/hotspot **baru** (profil disimpan per jaringan). Uji dari HP: buka `http://<IP laptop>/api/v1/health` → harus tampil `{"status":"ok"...}`.

---

## 2. Menyalakan stack lengkap (cara A)

```bash
just demo        # build + nyalakan caddy, web, api, worker, db, simulator; menunggu semuanya sehat
```

Pertama kali butuh beberapa menit (membangun image). Berikutnya cepat. Di akhir, perintah ini mencetak **IP Wi-Fi laptop**; catat untuk HP dan ESP32.

**DB baru (pertama kali, atau setelah volume dihapus):** isi koperasi contoh sekali:

```bash
just seed
```

**Sebelum setiap sesi uji/peragaan:** kembalikan data ke keadaan awal skenario:

```bash
just reset-demo
```

Setelah reset, titik **S1, H1, G1 diisi papan `TRP-D01`** dan **S2–S4 diisi simulator**. Simulator langsung mengirim setiap ±5–30 detik. Sebelum papan menyala, `TRP-D01` tampil **BELUM KIRIM** di `just status`.

### Akun contoh (kata sandi data contoh, bukan rahasia)

| Peran | Nomor HP | Kata sandi | Layar awal |
|---|---|---|---|
| Admin Tarupala | `+6281200000001` | `admin-peragaan` | Panel peragaan |
| Pengurus | `+6281200000002` | `pengurus-peragaan` | Beranda |
| Petugas ICS | `+6281200000003` | `ics-peragaan` | Rekap |
| Petugas lapangan | `+6281200000004` | `petugas-peragaan` | Beranda petugas (sensus) |

Saat peragaan (K45): laptop proyektor masuk sebagai **pengurus** + Mode panggung; HP presenter masuk sebagai **admin**.

### Membuka dari HP

HP dan laptop di Wi-Fi/hotspot yang sama, lalu buka `http://<IP laptop>` (IP dari `just demo`, mis. `http://192.168.1.2`). Bila tidak terbuka, lihat Bagian 7.

### Perintah harian

| Perintah | Guna |
|---|---|
| `just status` | Daftar perangkat: fisik/simulasi, online / OFFLINE / BELUM KIRIM, jam data terakhir (WIB), `seq`, sensor→titik. `TRP-SIM-01` milik server (riwayat dan input tiruan), wajar tanpa sensor |
| `watch -n 3 just status` | Sama, diperbarui tiap 3 detik (Ctrl+C untuk keluar) |
| `just logs` / `just logs api simulator` | Ikuti log semua layanan / layanan tertentu |
| `just reset-demo` | Kembali ke awal skenario |
| `just down` | Matikan semua layanan (data tetap ada) |
| `just backup` | Cadangan DB ke `infra/backups/` |

Setelah mengubah kode api/web, jalankan `just demo` lagi agar image dibangun ulang. Bersihkan image lama sesekali (disk 256 GB): `docker image prune -f`.

---

## 3. Simulator S2–S4

Simulator (`tools/simulator`) ikut menyala dengan `just demo`. Ia meniru tiga sentinel `TRP-SIM-02..04` dan mengikuti interval yang diminta server.

- Lihat kirimannya: `just logs simulator`.
- **Uji offline:** `docker compose stop simulator`. Sekitar 30 detik kemudian S2–S4 menjadi OFFLINE di `just status` dan di web. Nyalakan lagi: `docker compose --profile demo up -d simulator`.
- Semua data simulator berlabel **SIMULASI** di web (K9). Itu disengaja.

---

## 4. Papan ESP32 (`TRP-D01`)

### 4a. Rakit

Ikuti `docs/08-perangkat-keras-percontohan.md` Bagian 4. Aturan utama: **tidak ada sinyal 5 V yang masuk GPIO**. ECHO JSN-SR04T **wajib** lewat pembagi tegangan (08 §4c). Pin: IR E18 → GPIO27, tombol hujan = tombol **IO0** di papan, JSN TRIG → GPIO26, ECHO → GPIO25 (lewat pembagi). Rincian ada di `firmware/README.md`.

### 4b. Sambungkan USB ke WSL (setiap kali papan dicolok)

Di **PowerShell (Administrator)**:

```powershell
usbipd list                         # cari baris "CP210x" / "Silicon Labs", catat BUSID mis. 2-3
usbipd bind --busid 2-3             # sekali saja per port USB
usbipd attach --wsl --busid 2-3     # setiap kali dicolok
```

Di WSL: `ls /dev/ttyUSB*` harus menampilkan `/dev/ttyUSB0`.

### 4c. Flash dan buka Serial

```bash
cd firmware
pio run -e esp32doit -t upload && pio device monitor -b 115200
```

Keluar dari monitor: `Ctrl+C`.

### 4d. Hubungkan ke server (sekali; tersimpan di papan)

Ketik di monitor Serial (laptop dan papan di Wi-Fi/hotspot yang sama; ESP32 hanya bisa Wi-Fi 2,4 GHz):

```
wifi <nama-wifi> <kata-sandi>
url http://<IP laptop>
status
```

`status` harus menunjukkan Wi-Fi tersambung dan jam sinkron. Setelah itu setiap kiriman mencetak:

```
PAYLOAD {"schema":1,"device_id":"TRP-D01",...}
HTTP 200 next=5
```

`HTTP 200` = server menerima. `HTTP -1` = laptop tidak terjangkau (Bagian 7). `HTTP 401` = kunci salah (kunci bawaan `trp-demo-key-d01` sudah benar setelah `just seed`).

### 4e. Cek di web

- Terminal: `just status` → baris `TRP-D01 fisik online`.
- Web: masuk sebagai admin → **Perangkat** (setelah tiket W06) atau masuk sebagai pengurus → **Beranda**: S1, H1, G1 tanpa label SIMULASI.
- Uji sensor (urutan 08 §6): lewatkan benda di depan E18 → tangkapan S1 naik; tekan IO0 5× → hujan H1 +1,0 mm; ubah jarak di depan JSN-SR04T → kedalaman air G1 berubah. Perubahan muncul pada kiriman berikutnya (±5 detik).

---

## 5. Menguji alur peragaan (cara A, setelah W06)

1. `just reset-demo`.
2. Laptop: masuk sebagai **pengurus** → Beranda. HP: masuk sebagai **admin** → Panel peragaan.
3. Langkah 2 (kumbang): lewatkan benda di depan E18 beberapa kali → angka S1 naik; atau di panel "Pindah ke simulasi" S1 lalu "+1 tangkapan".
4. Langkah 3 (sensus): HP → sensus blok B3, 136 pokok diamati, 6 terserang, 1 ha → Merah muncul di Beranda.
5. Langkah 4 (hujan): tekan IO0 5× → H1 +1,0 mm.
6. Langkah 5 (gambut): air di ember sampai sensor membaca kedalaman 36 lalu 37 cm (atau isi lewat panel setelah G1 dipindah ke simulasi) → Kuning gambut.
7. Langkah 6 (rekap): Rekap → Cetak.
8. **Bila sensor gagal di kelas:** panel peragaan → "Pindah ke simulasi" pada titik itu, lalu lanjut dengan input tiruan.

Urutan resmi dan angka pastinya nanti ada di `07-skenario-peragaan.md`.

---

## 6. Web saja dengan data tiruan (cara B)

```bash
cd apps/web
pnpm install          # sekali, atau setelah package.json berubah
pnpm dev              # http://localhost:3000, data dari contoh kontrak (MSW), tanpa Docker
```

Masuk dengan akun dari tabel Bagian 2. Data tidak berubah dan tidak tersimpan; cocok untuk melihat tampilan di 360 px (DevTools → ikon HP) dan 1280 px. Untuk web yang memakai API sungguhan, pakai cara A.

---

## 7. Masalah umum

| Gejala | Penyebab dan jalan keluar |
|---|---|
| `failed to connect to the docker API ... dockerDesktopLinuxEngine` | Docker Desktop belum menyala. Buka dari menu Start, tunggu ±15 detik |
| `just demo` gagal di port 80 | Ada program lain memakai port 80 (IIS, XAMPP, Skype lama). Matikan program itu |
| `just status` / `just reset-demo` gagal padahal stack menyala | DB masih kosong: jalankan `just seed` |
| HP atau ESP32 tidak bisa membuka `http://<IP laptop>` (`HTTP -1` / `-11` di Serial) | (1) Profil jaringan masih *Public*: ulangi Bagian 1 langkah 5. (2) Wi-Fi sama? Wi-Fi kampus/kafe sering memisahkan klien (*client isolation*): pakai hotspot HP dan sambungkan laptop + ESP32 ke situ, atau hotspot dari laptop. (3) IP berubah setelah ganti Wi-Fi: cek ulang dengan `just demo`, lalu `url http://<IP baru>` di Serial |
| `/dev/ttyUSB0` tidak ada | `usbipd attach --wsl --busid …` belum dijalankan setelah papan dicolok (Bagian 4b) |
| `Permission denied: /dev/ttyUSB0` | Grup `dialout` belum aktif: tutup-buka terminal Ubuntu |
| Upload gagal `Failed to connect to ESP32` | Tahan tombol **BOOT (IO0)** saat tulisan `Connecting....` muncul |
| S1/H1/G1 tidak berubah walau papan `HTTP 200` | Titik itu sedang dipindah ke simulasi. `just reset-demo` atau "Kembali ke papan" di panel |
| Jarak G1 kosong | ECHO belum tersambung atau pembagi salah (lihat catatan `INPUT_PULLDOWN` di `firmware/README.md`) |
| Disk penuh | `docker image prune -f` dan `docker builder prune -f` |

---

## 8. Tes otomatis (cara C)

```bash
just check-spec   # kontrak, fixtures, aturan, template WhatsApp
just test         # api (pytest + ruff), web (lint, typecheck, vitest), simulator, firmware native
```

Keduanya harus lolos sebelum menggabungkan branch agent ke `main`.
