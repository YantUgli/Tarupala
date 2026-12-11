# Usulan dari A06 (sensus HTTP, pindah sumber, input tiruan, rekap)

**Tanggal:** 11 Des 2026 · **Dari:** Agent 1 (api) · **Untuk:** Bryant

A06 sudah berjalan dengan asumsi di bawah. Bentuk respons tidak berubah dan tidak ada field baru.

## 1. Kode galat 409 untuk sensor yang sedang dipakai

- **Apa:** `setMonitoringPointSource` wajib membalas 409 bila `sensor_key` di perangkat tujuan sedang dipakai titik lain. Daftar `code` di `info.description` tidak punya kode yang cocok (`point_not_simulated`, `census_id_conflict`, dan `alert_already_resolved` punya arti lain).
- **Asumsi sekarang:** `code: sensor_in_use`.
- **Usulan:** tambahkan `sensor_in_use` ke daftar kode galat dan ke deskripsi respons `Conflict` (naik patch).

## 2. `MonthlyReportDemo` sudah menghitung langkah 4 (tombol hujan)

- **Apa:** `summary.rain_total_mm` 58,6 = 57,6 mm hujan fixture bulan Desember + 1,0 mm dari langkah 4 (tombol 5×). Urutan uji ujung ke ujung di tiket A06 (reset → 13 benda → sensus → G1 36/37) tidak memuat langkah 4, sehingga hasilnya 57,6.
- **Asumsi sekarang:** tes A06 menjalankan langkah 4 juga (titik awal `btn1` lalu 5 tekanan), dan hasilnya sama persis dengan contoh.
- **Usulan:** sebutkan langkah 4 di deskripsi contoh `MonthlyReportDemo` (atau di tiket berikutnya yang mengujinya).

## 3. `created_at` tindakan di fixture

- **Apa:** `fixtures/demo/cooperative.json` tidak memberi `created_at` pada `actions`, sehingga DB mengisinya dengan jam saat reset. `MonthlyReportDemo` mengharapkan `created_at` = `performed_at`.
- **Asumsi sekarang:** loader (`apps/api/app/services/demo.py`) mengisi `created_at = performed_at` bila fixture tidak memberinya.
- **Usulan:** tulis aturan ini di `fixtures/README.md` §5, atau tambahkan `created_at` eksplisit di fixture.

## 4. Definisi rekap yang diambil di kode (06 belum ada)

| Hal | Keputusan |
|---|---|
| Bulan | Bulan kalender di zona koperasi |
| `alerts` / `alerts_total` | Kuning dan Merah dengan `opened_at` di bulan itu, urut `opened_at` naik; info tidak masuk |
| `alerts_resolved` / `alerts_unresolved` | `status = resolved` / sisanya, termasuk `acknowledged` (K22) |
| `actions` | `performed_at` di bulan itu, urut naik |
| `census_surveys` | `surveyed_at` (tanggal isian) di bulan itu, urut naik |
| `catch_total`, `rain_total_mm` | Jumlah `readings.value` ternormalisasi dengan `measured_at` di bulan itu; `rain_total_mm` = `null` bila tidak ada bacaan hujan sama sekali |
| `catch_weekly.weeks` | Minggu ISO yang menyentuh bulan itu, **sampai minggu berjalan** (bulan depan = larik kosong) |
| `catch_weekly.average` | Semua minggu, termasuk minggu berjalan, = total ÷ sentinel yang punya bacaan tangkapan minggu itu (04 §3c). Rekap cetak tidak boleh bergantung pada perangkat mana yang kebetulan online saat dicetak. Seri dasbor (`getCatchWeeklySeries`) tetap memakai rata-rata sentinel online untuk minggu berjalan |

Semua definisi ini cocok dengan angka `MonthlyReportDemo`. **Usulan:** jadikan bahan untuk `06-rekap-ispo.md`.

## 5. Keputusan lain

| Hal | Keputusan | Usulan ditulis di |
|---|---|---|
| `block_id` milik koperasi lain atau tidak ada (sensus) | 422 `validation_error`, field `block_id` | deskripsi `submitCensusSurvey` |
| `id` sensus sudah dipakai koperasi lain | 409 `census_id_conflict` (isi dianggap berbeda) | — |
| `client_created_at` tanpa zona waktu | 422 (format `date-time` mewajibkan offset) | — |
| Penutupan pengingat sensus 04 §4.7 | Belum dikerjakan: aturan `census_due` (P1) belum ada | tiket P1 |
| `device_id` sumber bukan milik koperasi atau nonaktif | 422 field `device_id` | deskripsi `setMonitoringPointSource` |
| Sumber yang sama dikirim lagi | 200 tanpa perubahan; pemetaan dan titik awal tetap | deskripsi `setMonitoringPointSource` |
| Titik awal saat pindah ke perangkat simulasi | Hanya untuk penghitung kumulatif (`catch_total`, `rain_tips_total`). Sumur gambut tidak dikirimi titik awal, karena satu bacaan jarak adalah bacaan sungguhan yang ikut dievaluasi 4.4 | 01 §3f |
| Total kumulatif "saat ini" perangkat simulasi | `raw_value` bacaan terbaru perangkat itu untuk `sensor_key` tersebut, dari pemetaan mana pun; 0 bila belum ada | 01 §3f |
| `reading_kind` pemetaan baru | Sama dengan pemetaan aktif sebelumnya (bawaan menurut jenis titik) | — |
| Input tiruan: `kind` tidak cocok dengan jenis titik | 422 field `kind` | deskripsi `injectDemoReading` |
| Input tiruan: titik tanpa pemetaan aktif | 409 `point_not_simulated` | deskripsi `injectDemoReading` |
| Input tiruan di `APP_ENV=prod` | 403 `forbidden` (sama dengan `resetDemo`) | — |
| `sent_at` kiriman simulasi | UTC berpresisi mikrodetik, `time_ok: true`. Bila dibulatkan ke detik, waktu efektif jatuh sebelum `active_from` pemetaan yang dibuat di permintaan yang sama, sehingga bacaannya tidak terpetakan (ditemukan saat uji stack) | 02 §6 langkah 5 (catatan) |
| Pemetaan simulasi tanpa titik awal (mis. dibuat fixture) | Input tiruan pertama menulis titik awal lebih dulu, sehingga tekanan pertama tetap terhitung | 01 §3f |
