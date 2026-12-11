# Usulan: mode GPIO25 (ECHO) menjadi `INPUT_PULLDOWN` di 08 §3a

**Dari:** tiket F01 (firmware) · **Tanggal:** 11 Desember 2026 · **Menyentuh:** `docs/08-perangkat-keras-percontohan.md` Bagian 3a

## Apa

Ubah kolom "Mode" baris JSN-SR04T ECHO di 08 §3a dari `INPUT` menjadi `INPUT_PULLDOWN`. Pin tetap GPIO25; pemetaan lain tidak berubah.

## Kenapa

Pada uji tanpa resistor (F01 Langkah 8) ECHO tidak tersambung. Pin `INPUT` yang mengambang bisa membaca derau sebagai pulsa, sehingga papan mengirim `us1` dengan jarak karangan. Dengan pull-down internal, pin kosong terbaca LOW, semua sampel habis waktu, dan `us1` tidak dikirim seperti yang diharapkan tiket.

## Dampak

- Dengan pembagi 08 §4c (atas 10 kΩ, bawah 2 × 10 kΩ) pull-down internal (±45 kΩ) sejajar dengan 20 kΩ bagian bawah. Tegangan HIGH di GPIO25 turun dari ±3,33 V menjadi ±2,9 V, masih di atas ambang HIGH ESP32 (±2,5 V). Tidak ada risiko tegangan berlebih.
- Bila saat uji 08 §6 langkah 4 bacaan jarak sering hilang, ini yang pertama dicek; firmware cukup diubah ke `INPUT` di `firmware/src/main.cpp`.
- Firmware F01 sudah memakai `INPUT_PULLDOWN` (asumsi sampai usulan ini diputuskan).
