# Spesifikasi Rekap Bulanan ISPO

**Status:** Aktif (12 Desember 2026) · **Pemilik:** Bryant
**Rujukan:** `contracts/openapi.yaml` (`getMonthlyReportData`, `MonthlyReportData`), `apps/api/app/services/reports.py`, `docs/00-brief-dan-rencana-kerja.md` (K9, K22), `docs/proposals/2026-12-11-a06-sensus-sumber-rekap.md` §4.

---

## 1. Tujuan dan Prinsip

Rekap bulanan menyusun catatan Pengendalian Hama Terpadu (PHT) koperasi dalam satu bulan kalender untuk keperluan pelaporan dan audit internal (ICS / ISPO).

1. **Berbasis catatan yang benar-benar terjadi.** Rekap hanya merangkum data pemantauan, peringatan, tindakan, dan sensus yang tercatat di Tarupala. Rekap tidak pernah memuat klaim dampak (mis. penurunan kematian tanaman atau kenaikan hasil).
2. **Kejujuran sumber data (K9).** Data yang berasal dari perangkat simulasi (`is_simulated = true`) wajib tetap ditandai sebagai simulasi pada tampilan maupun cetakan.
3. **Stabil saat dicetak.** Angka rekap tidak boleh berubah-ubah hanya karena ada perangkat yang kebetulan sedang offline saat halaman dibuka atau dicetak.

---

## 2. Ruang Lingkup P0 vs P1

| Tahap | Bentuk | Keterangan |
|---|---|---|
| **P0** | Halaman web `/dasbor/rekap` + tombol **Cetak** (`window.print()`) | Data diambil dari `GET /api/v1/cooperatives/{cooperative_id}/reports/monthly?period=YYYY-MM`. |
| **P1** | PDF berkop otomatis tiap awal bulan (`worker` + WeasyPrint) + pengingat WA (`tarupala_monthly_report`) | Mengunduh berkas PDF siap arsip untuk pengurus dan petugas ICS. |

---

## 3. Definisi Periodisasi dan Zona Waktu

- **Parameter `period`:** Format `YYYY-MM` (mis. `2026-12`).
- **Batas bulan:** Dihitung berdasarkan **bulan kalender di zona waktu koperasi** (`cooperative.timezone`, bawaan `Asia/Jakarta` / WIB).
  - Awal bulan: tanggal 1 pukul `00:00:00` waktu lokal koperasi (dikonversi ke UTC untuk kueri basis data).
  - Akhir bulan: eksklusif sebelum tanggal 1 bulan berikutnya pukul `00:00:00` waktu lokal koperasi.

---

## 4. Struktur dan Rumus Isi Rekap (`MonthlyReportData`)

### 4.1 Ringkasan (`summary`)

| Field | Definisi |
|---|---|
| `alerts_total` | Jumlah peringatan **`yellow` dan `red`** yang `opened_at`-nya jatuh pada bulan tersebut. Pemberitahuan level `info` tidak dihitung. |
| `alerts_resolved` | Bagian dari `alerts_total` yang berstatus `resolved`. |
| `alerts_unresolved` | Sisa dari `alerts_total` yang belum `resolved`, termasuk yang berstatus `acknowledged` (K22: peringatan terbuka di akhir bulan masuk rekap sebagai belum ditindaklanjuti). |
| `actions_total` | Jumlah catatan tindakan PHT (`actions`) dengan `performed_at` pada bulan tersebut. |
| `census_total` | Jumlah isian sensus (`census_surveys`) dengan tanggal isian (`surveyed_at`) pada bulan tersebut. |
| `catch_total` | Total tangkapan kumbang ternormalisasi (`readings.value` untuk `kind = catch`) dengan `measured_at` pada bulan tersebut (bilangan bulat). |
| `rain_total_mm` | Total curah hujan ternormalisasi (`readings.value` untuk `kind = rain_mm`) dengan `measured_at` pada bulan tersebut, dibulatkan 2 angka desimal. Bernilai `null` bila belum ada bacaan hujan sama sekali pada bulan tersebut. |

### 4.2 Daftar Peringatan (`alerts`)

- Memuat semua peringatan level `yellow` dan `red` dengan `opened_at` di bulan tersebut, diurutkan dari **`opened_at` terlama ke terbaru**.
- Pemberitahuan `info` (seperti masa rawan, pengingat sensus, atau perangkat offline) tidak dimasukkan agar dokumen rekap fokus pada kejadian yang memerlukan tindak lanjut.
- Setiap baris menampilkan status tindak lanjut (`follow_up`: `resolved` atau `unresolved`) dan catatan penutupan (`resolution_note`) bila sudah ditutup.

### 4.3 Daftar Tindakan PHT (`actions`)

- Memuat semua catatan tindakan dengan `performed_at` di bulan tersebut, diurutkan dari yang terlama.
- Mencakup jenis tindakan (enum `ActionType` di kontrak: `inspection`, `larvae_collection`, `breeding_site_destroyed`, `insecticide_applied`, `pheromone_replaced`, `replanting`, `trap_maintenance`, `other`), blok terkait, pelaku, dan catatan.

### 4.4 Daftar Sensus Bulanan (`census_surveys`)

- Memuat semua isian sensus dengan `surveyed_at` di bulan tersebut, diurutkan dari yang terlama.
- Menampilkan angka mentah maupun hasil hitung server (`attacked_trees_per_ha` dan `damaged_frond_pct`) beserta penanda apakah melewati ambang pengendalian.

### 4.5 Grafik Tangkapan Mingguan (`catch_weekly`)

- Memuat minggu ISO (Senin–Minggu di zona waktu koperasi) yang tanggalnya menyentuh bulan `period`, **dibatasi sampai minggu berjalan** (untuk bulan mendatang hasilnya larik kosong).
- **Rumus rata-rata di rekap:** Untuk setiap minggu (termasuk minggu berjalan), rata-rata dihitung sebagai:
  $$\text{rata-rata} = \frac{\text{total tangkapan minggu tersebut}}{\text{jumlah sentinel yang memiliki data tangkapan pada minggu tersebut}}$$
  *(Berbeda dengan grafik dasbor live yang memakai sentinel online saat ini; rekap memakai definisi ini agar angka cetakan tetap konsisten dan tidak bergantung pada status koneksi perangkat saat rekap dibuka.)*

---

## 5. Tata Letak Cetak (P0)

Pada mode cetak (`@media print` di `/dasbor/rekap`):
- Navigasi samping, header aplikasi, dan kontrol pemilihan bulan disembunyikan.
- Halaman menampilkan kop ringkas koperasi (nama koperasi, lokasi, periode bulan, dan waktu cetak dalam WIB), tabel ringkasan, tabel peringatan & tindak lanjut, tabel tindakan PHT, tabel sensus, serta catatan bahwa data simulasi ditandai jelas bila ada.
