# Daftar Periksa Gladi Manual (Mode Cadangan)

Rujukan utama: [docs/07-skenario-peragaan.md](../../docs/07-skenario-peragaan.md) (§1, §2, §3, §4, §5, §6).
Target: **2 putaran berturut-turut** tanpa gagal, masing-masing **±3 menit**.

## Pembagian Perangkat (07 §2)

- **Laptop Proyektor:** Pengurus (`+6281200000002` / `pengurus-peragaan`) → buka `/dasbor` dan aktifkan **Mode panggung**.
- **HP Presenter 1:** Admin Tarupala (`+6281200000001` / `admin-peragaan`) → buka `/dasbor/peragaan` (Panel Peragaan).
- **HP Presenter 2 (atau tab lain di HP):** Petugas Lapangan (`+6281200000004` / `petugas-peragaan`) → buka `/sensus/isi`.

## Persiapan Sebelum Mulai (07 §3 & §6)

- [ ] Jalankan `just demo` dan pastikan `just status` menampilkan `TRP-SIM-02..04` **online**.
- [ ] Jalankan `just reset-demo` (wajib sebelum tiap putaran agar riwayat & label bersih, 07 §5).
- [ ] Di `/dasbor/peragaan` (HP Admin), tekan **"Pindah ke simulasi"** pada **S1**, **H1**, dan **G1** (memetakan ke `TRP-SIM-01`).
- [ ] Di laptop proyektor, nyalakan **Mode panggung** di `/dasbor`.

---

## Putaran 1 & Putaran 2 (07 §4 & §6)

| Langkah | Peran & Layar | Tombol / Tindakan (Mode Cadangan) | Angka & Status yang Harus Terlihat | Waktu (P1 / P2) | Catatan |
|---|---|---|---|---|---|
| **1. Baseline** | Pengurus `/dasbor` (Mode panggung) | Tunjukkan Beranda apa adanya | S1 = `0` (**simulasi**); S2/S3/S4 = `9`/`10`/`9` (**simulasi**); belum ada Kuning tangkapan | `___ / ___` | |
| **2. Kumbang** | Admin `/dasbor/peragaan` → Proyektor `/dasbor` | Pada **S1**, tekan **`+1 tangkapan`** sebanyak **13×** | S1 = `13`; rata-rata = `10,3` (`10,25`); **1 Kuning tangkapan** (top: S1) + pesan di **Pesan terakhir** memuat sumber **simulasi** | `___ / ___` | |
| **3. Sensus** | Petugas `/sensus/isi` → Proyektor `/dasbor` | Pilih **Blok B3**, isi pokok diamati `136`, terserang `6`, luas `1` ha, pelepah `1360`, rusak `0` → **Kirim sensus** | `6,0 pokok terserang per ha`; **Merah sensus** B3 tampil di Beranda (**tanpa** label simulasi) + pesan di **Pesan terakhir** | `___ / ___` | |
| **4. Hujan** | Admin `/dasbor/peragaan` → Proyektor `/dasbor` | Pada **H1**, tekan **`+0,2 mm`** sebanyak **5×** | H1 naik **`+1,0 mm`**; **tidak ada** peringatan baru | `___ / ___` | |
| **5. Gambut** | Admin `/dasbor/peragaan` → Proyektor `/dasbor` | Pada **G1**, kirim kedalaman **`36`** lalu **`37`** *(opsional naik Merah: kirim **`42`** lalu **`42`**)* | **Kuning gambut** G1 (**simulasi**); *(bila 42/42: naik menjadi **Merah** + pesan baru)* | `___ / ___` | |
| **6. Rekap ISPO** | Pengurus `/dasbor/rekap` | Pilih bulan berjalan → klik **Cetak** | Memuat Kuning tangkapan, Merah sensus, Kuning/Merah gambut (`belum ditindaklanjuti`), sensus B3, dan hujan bulan ini (termasuk `+1,0 mm`) | `___ / ___` | |

**Total waktu:** Putaran 1 = `______` · Putaran 2 = `______`
