# Usulan: Panduan Menjalankan — Penyesuaian untuk Ubuntu Native (G02)

**Tanggal:** 2026-12-16  
**Penulis:** Agent G02  
**Tiket:** G02 Bagian A

---

## Apa

`docs/09-panduan-menjalankan.md` ditulis untuk **Windows + WSL (Ubuntu di dalam WSL)**. Mesin peragaan sekarang adalah **Ubuntu 24.04 native** (Lenovo ThinkPad E14 Gen 3, bukan WSL). Beberapa langkah tidak berlaku atau berbeda.

---

## Mengapa

Selama gladi teknis G02, skrip `preflight.py` mencetak petunjuk menyambungkan papan TRP-D01 yang disesuaikan dengan Ubuntu native. Petunjuk ini berbeda dari docs/09, sehingga perlu dicatat agar Bryant tidak mengikuti langkah WSL yang tidak ada.

---

## Perbedaan per Bagian

### Bagian 1 (Persiapan sekali saja)

| Langkah di docs/09 | Status di Ubuntu native |
|---|---|
| Docker Desktop dari menu Start (ikon paus) | **Tidak berlaku.** Docker Engine dijalankan sebagai service: `sudo systemctl start docker` atau sudah otomatis. Cek: `docker info`. |
| Pasang `usbipd` di PowerShell Administrator | **Tidak diperlukan.** Di Ubuntu native, perangkat USB langsung terlihat tanpa perantara usbipd. |
| `Set-NetConnectionProfile` + `New-NetFirewallRule` di PowerShell | **Tidak diperlukan.** Ubuntu menggunakan `ufw`; bila firewall aktif, buka port 80: `sudo ufw allow 80/tcp`. Sebagian besar instalasi Ubuntu desktop tidak mengaktifkan ufw secara default. |

### Bagian 4b (Sambungkan USB ke WSL setiap kali papan dicolok)

Seluruh bagian ini **tidak berlaku** di Ubuntu native. Langkah pengganti:

1. Colokkan kabel USB papan → papan langsung muncul di `/dev/ttyUSB0` (periksa dengan `ls /dev/ttyUSB*`).
2. Pastikan user ada di grup `dialout` agar bisa membuka port serial (cukup sekali):
   ```bash
   sudo usermod -aG dialout $USER
   # Lalu logout + login, atau jalankan: newgrp dialout
   ```
3. Jika `/dev/ttyUSB0` tidak muncul setelah dicolok, cek `dmesg | tail -20` untuk melihat apakah kernel mengenali chip CP210x/CH340.

### Bagian 1 Langkah 5 (Izinkan HP dan ESP32)

Di Ubuntu native, server Docker mendengarkan di semua antarmuka secara bawaan. Tidak ada blokir jaringan *Public* ala Windows. Bila HP tidak bisa membuka `http://<IP laptop>`:

1. Periksa `ufw status`; jika aktif: `sudo ufw allow 80/tcp`.
2. Pastikan HP dan laptop berada di jaringan yang sama dan jaringan tidak memisahkan klien (*client isolation*) — gunakan hotspot HP sendiri.
3. IP laptop: `hostname -I | awk '{print $1}'` (atau lihat output `just demo` yang sudah mencetak IP).

### Bagian 2 — `just demo`

Kolom "IP Wi-Fi laptop" sudah dicetak oleh resep `demo` di `justfile` menggunakan `hostname -I` (bukan PowerShell). Tidak ada perubahan yang diperlukan.

### Bagian 7 — Masalah Umum

| Gejala | Penyebab / Jalan keluar Ubuntu |
|---|---|
| `failed to connect to the docker API` | Docker service tidak menyala: `sudo systemctl start docker` |
| `/dev/ttyUSB0 tidak ada` | Cabut-colok USB; cek `dmesg | tail -20`; pastikan driver CP210x/CH340 termuat |
| `Permission denied: /dev/ttyUSB0` | User belum di grup `dialout`: `sudo usermod -aG dialout $USER && newgrp dialout` |
| HP tidak bisa buka `http://<IP laptop>` | Lihat Bagian 1 Langkah 5 di atas; atau cek `sudo ufw status` |

---

## Dampak

- Tidak ada perubahan kode atau kontrak.
- Disarankan Bryant memperbarui bagian-bagian di atas di `docs/09-panduan-menjalankan.md` agar relevan untuk Ubuntu native.
- `scripts/gladi/preflight.py` sudah mencetak petunjuk Linux (tanpa usbipd, tanpa PowerShell) secara otomatis saat TRP-D01 offline.

---

## Asumsi

- Mesin peragaan sudah memiliki Docker Engine dan grup dialout seperti yang disebutkan di CLAUDE.md global.
- Driver USB-Serial (CP210x/CH340) sudah termasuk di kernel Ubuntu 24.04 dan tidak perlu dipasang terpisah.
