# Daftar Periksa Gladi Teknis (Papan TRP-D01 Sungguhan)

Rujukan utama: [docs/07-skenario-peragaan.md](../../docs/07-skenario-peragaan.md) §1–§6; [docs/09-panduan-menjalankan.md](../../docs/09-panduan-menjalankan.md) §2, §4, §5, §7.
Target: **2 putaran berturut-turut** tanpa gagal, masing-masing **±3 menit** (07 §1).

## Pembagian Perangkat (07 §2)

- **Laptop Proyektor:** Pengurus (`+6281200000002` / `pengurus-peragaan`) → buka `/dasbor`, aktifkan **Mode panggung**.
- **HP Presenter:** Admin (`+6281200000001` / `admin-peragaan`) → buka `/dasbor/peragaan` (Panel Peragaan).
- **HP Petugas (atau tab lain):** Petugas Lapangan (`+6281200000004` / `petugas-peragaan`) → buka `/sensus/isi`.
- **Papan TRP-D01:** Tersambung ke hotspot 2,4 GHz yang sama dengan laptop (K25); lihat 09 §4.

## Persiapan Sebelum Mulai (07 §3)

- [ ] Jalankan `just demo` → semua layanan menyala.
- [ ] Jalankan `just preflight` → semua butir `OK` (terutama TRP-D01 online).
- [ ] Jika ada butir GAGAL, tangani sesuai petunjuk yang tercetak.
- [ ] Jalankan `just reset-demo` (wajib sebelum tiap putaran; 07 §5 — sumber kembali ke TRP-D01).
- [ ] `just status` → `TRP-D01 fisik online`, `TRP-SIM-02..04 simulasi online`.
- [ ] Di laptop proyektor, aktifkan **Mode panggung** di `/dasbor`.

---

## Putaran 1 & Putaran 2

| Langkah | Peran & Layar | Tindakan dengan Papan Fisik | Angka & Status yang Harus Terlihat | Waktu (P1 / P2) | Catatan |
|---|---|---|---|---|---|
| **1. Baseline** | Pengurus `/dasbor` (Mode panggung) | Tunjukkan Beranda apa adanya | S1 = `0` (**fisik**, tanpa label simulasi bila `just reset-demo` dijalankan); S2/S3/S4 = `9`/`10`/`9` (**simulasi**); tidak ada Kuning tangkapan | `___ / ___` | Pastikan papan sudah kirim ≥1 paket (K48) |
| **2. Kumbang** | Papan TRP-D01 → Proyektor `/dasbor` | Lewatkan benda di depan sensor **E18 (IR)** sebanyak **13 kali** (beri jeda ±1 dtk) | Tangkapan S1 naik menjadi `13`; rata-rata = `10,3` ekor/perangkap; **1 Kuning tangkapan** (top: S1) + **Pesan terakhir** menyebut papan | `___ / ___` | Polanya 07 §4 Langkah 2; bila E18 tidak baca → mode cadangan 07 §6 |
| **3. Sensus** | HP Petugas `/sensus/isi` → Proyektor `/dasbor` | Pilih **Blok B3**, isi: pokok diamati `136`, terserang `6`, luas `1` ha, pelepah `1360`, rusak `0` → **Kirim sensus** | `6,0 pokok terserang per ha`; **Merah sensus** B3 muncul (**tanpa** label simulasi) + Pesan terakhir | `___ / ___` | 07 §4 Langkah 3 |
| **4. Hujan** | Papan TRP-D01 → Proyektor `/dasbor` | Tekan tombol **IO0** di papan sebanyak **5 kali** | H1 naik **`+1,0 mm`** (`0,2 mm` per tekanan); **tidak ada** peringatan baru | `___ / ___` | 07 §4 Langkah 4; bila IO0 tidak terbaca → mode cadangan |
| **5. Gambut** | Papan TRP-D01 → Proyektor `/dasbor` | Arahkan **JSN-SR04T** ke jarak **36 cm** (tunggu 1 siklus ±5 dtk), lalu **37 cm** | **Kuning gambut** G1 muncul (data fisik, tanpa label simulasi); *(opsional: 42 cm 2× → Merah + pesan baru)* | `___ / ___` | 07 §4 Langkah 5; bila JSN tidak baca → mode cadangan |
| **6. Rekap ISPO** | Pengurus `/dasbor/rekap` | Buka bulan berjalan → klik **Cetak** | Memuat Kuning tangkapan, Merah sensus, Kuning gambut, sensus B3, hujan `+1,0 mm` | `___ / ___` | 07 §4 Langkah 6 |

**Total waktu:** Putaran 1 = `______` · Putaran 2 = `______`

---

## Butir Susulan Kurasi (G02 Bagian A §2)

Isi setelah putaran gladi selesai atau di sela putaran.

| # | Butir | Cara Cek | Lulus P1 | Lulus P2 | Catatan |
|---|---|---|---|---|---|
| K44 | Palet di proyektor: Kuning `#FFD54A` dan Merah terbaca jelas dari belakang kelas; Mode panggung terbaca | Proyeksikan Beranda berisi ≥1 Kuning dan ≥1 Merah; minta rekan duduk di barisan belakang dan konfirmasi keterbacaan | `[ ]` | `[ ]` | |
| W05/W06 | Kepala 360 px di HP sungguhan: nama koperasi, chip PERAGAAN, tombol Akun | Buka `http://<IP laptop>` di HP, perkecil tampilan ke 360 px DevTools atau pakai HP nyata | `[ ]` | `[ ]` | |
| W08 | Sensus luring dari HP: matikan data+Wi-Fi HP, isi sensus blok lain, kartu "belum terkirim" muncul; nyalakan lagi → terkirim sekali, tanpa Merah ganda | Matikan Wi-Fi HP → isi sensus → cek kartu offline → nyalakan Wi-Fi → pantau sync | `[ ]` | `[ ]` | |
| W07 | Tombol "+1 tangkapan" dari HP admin di panel peragaan: pindah S1 ke simulasi, tekan +1, cek S1 naik; lalu kembalikan S1 ke papan | Panel Peragaan → Pindah ke simulasi S1 → +1 tangkapan → S1 naik → Kembali ke papan | `[ ]` | `[ ]` | |
| W11 | Kesehatan sistem dari HP: TRP-D01 online; cabut daya → setelah ±30 dtk + "Muat ulang" → Offline; colok → Online; pemberitahuan `device_offline` tidak memicu Kuning/Merah | HP admin → `/dasbor/kesehatan`; cabut papan; refresh; colok; periksa level peringatan | `[ ]` | `[ ]` | |
| eval | "Jalankan evaluasi sekarang" dari Panel Peragaan → "0 baru" (data contoh di awal putaran) | Panel Peragaan → Jalankan evaluasi; output harus `0 baru` pada baseline | `[ ]` | `[ ]` | |
| cadangan | Mode cadangan di tengah putaran: cabut papan saat Langkah 4 → lanjut dengan 07 §6 tanpa mengulang dari awal (1× saja, di luar 2 putaran lulus) | Cabut daya papan saat Langkah 4 → Panel Peragaan → +0,2 mm H1 × 5 → lanjut ke Langkah 5 lewat cadangan | `[ ]` | — | Cukup 1 kali |
| WA (opsional) | 1 pesan Kuning tiba di HP uji dengan penanda simulasi (07 §3 butir 5) | Siapkan OpenWA terlebih dahulu (07 §3 jalur opsional); kirim reset + 13 tangkapan simulasi; cek HP uji | `[ ]` | `[ ]` | Hanya bila OpenWA siap |

---

## Ketidaksesuaian dengan 07 yang Ditemukan

*(Isi selama atau setelah gladi. Ketidaksesuaian dicatat di `docs/proposals/<tanggal>-g02-skenario-07.md`.)*

| # | Langkah | Ketidaksesuaian | Dampak |
|---|---|---|---|
| | | | |
