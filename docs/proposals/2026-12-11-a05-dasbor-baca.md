# Usulan dari A05 (endpoint baca dasbor, peringatan, pesan)

**Tanggal:** 11 Des 2026 · **Dari:** Agent 1 (api) · **Untuk:** Bryant

Implementasi A05 sudah berjalan dengan asumsi di bawah. Bentuk respons tidak berubah dan tidak ada field baru.

## 1. `OverviewDemo` tidak memuat pemberitahuan masa rawan yang masih terbuka di fixture

- **Apa:** `fixtures/demo/cooperative.json` berisi `a0000000-…-0000000000f2` (`high_risk_period`, `info`, **`status: open`**, blok B3). `OverviewDemo.open_alerts` menulis `count_by_level.info = 0` dan tidak memuat butir info. Data yang sebenarnya setelah reset adalah `info: 1`.
- **Asumsi sekarang:** API melaporkan isi DB apa adanya: `count_by_level = {red: 1, yellow: 2, info: 1}`, dan butir info ada di urutan terakhir (Merah → Kuning → Kuning → info). Tes A05 membandingkan tiga butir pertama dengan contoh, lalu memeriksa butir info secara terpisah.
- **Usulan (pilih satu):** (a) tambahkan butir info dan `info: 1` ke `OverviewDemo` (disarankan, karena jujur terhadap fixture dan memperlihatkan gaya netral di Beranda); (b) beri status `resolved` pada pemberitahuan itu di fixture; (c) tetapkan bahwa `open_alerts` hanya berisi `yellow`/`red`, lalu hapus `info` dari `count_by_level` (ini perubahan bentuk, jadi tidak disarankan).
- **Dampak:** contoh kontrak (MSW web ikut berubah), `fixtures/` (opsi b), tes A05.

## 2. `OverviewDemo.latest_notifications` hanya berisi 1 pesan

- **Apa:** setelah langkah 2 ada 3 pesan baru (Pengurus, ICS, Pendamping) dan pesan riwayat fixture, sehingga API mengembalikan 5 butir. Butir pertama sama dengan `NotificationCatchYellow`.
- **Usulan:** isi contoh dengan 5 butir (3 pesan peringatan tangkapan + 2 riwayat), atau tulis di deskripsi bahwa contoh dipotong. Tampilan desktop memakai 1–3 butir (04 §8a), jadi tidak ada yang rusak.

## 3. 422 untuk parameter kueri belum dideklarasikan

- **Apa:** `getCatchWeeklySeries` (`weeks` di luar 1–52), `listAlerts`/`listNotifications` (`limit` di luar 1–100, enum salah, `before`/`alert_id` tidak sah) hanya mendeklarasikan 200/401/403/404.
- **Asumsi sekarang:** API membalas 422 `validation_error` (konvensi umum kontrak), bukan memotong nilai diam-diam.
- **Usulan:** tambahkan `'422': {$ref: '#/components/responses/ValidationError'}` ke keempat operasi baca itu (cukup naik patch).

## 4. Aturan paging `before` saat beberapa butir punya waktu yang sama

- **Apa:** API mengirim waktu dengan presisi detik, dan pesan satu peringatan dibuat pada detik yang sama untuk semua penerima. Bila halaman dipotong di tengah detik itu, `before` akan melewatkan sisanya.
- **Keputusan di kode:** halaman selalu berakhir di detik yang utuh. Detik terakhir yang terpotong dipindah ke halaman berikutnya. Bila satu halaman penuh berisi satu detik saja, halaman diperluas sampai detik itu habis, jadi **bisa lebih dari `limit`**. `before` dibandingkan per detik.
- **Usulan:** tulis kalimat ini di konvensi `info.description`: "Satu halaman tidak pernah memotong butir yang waktunya sama sampai detik; karena itu halaman boleh sedikit lebih panjang dari `limit`."

## 5. Keputusan lain yang diambil di kode

| Hal | Keputusan | Usulan ditulis di |
|---|---|---|
| "Terbuka" di `open_alerts` | `status ≠ resolved` (open + acknowledged), sama dengan tab "Terbuka" di web | deskripsi `getOverview` |
| Urutan `open_alerts.items` | level (red, yellow, info), lalu `opened_at` terbaru lebih dulu | deskripsi `getOverview` |
| Urutan pesan dengan waktu sama | `recipient_id` naik (Pengurus lebih dulu di fixture) | — |
| `involves_simulated` | `evidence.simulated_points` tidak kosong (sesuai deskripsi skema; bukan `latest_evidence`) | — |
| `is_simulated` / `is_offline` sentinel | Persis definisi A04 (usulan A04 §3): nilai dari snapshot yang sama dengan aturan 4.1 | 04 §3c |
| `is_simulated` / `is_offline` penakar hujan dan sumur gambut | Perangkat pemetaan aktif simulasi; offline menurut 04 §3b; tanpa pemetaan aktif atau perangkat nonaktif = offline | 04 §3b |
| `points` di overview | Hanya titik pantau `is_active = true`, urut jenis lalu kode | deskripsi `getOverview` |
| Hujan `today_mm` | Hari kalender di zona koperasi (00.00–24.00 lokal) | 04 §3a |
| Rata-rata minggu selesai di seri | Total dibagi sentinel aktif yang punya minimal satu baris tangkapan minggu itu (04 §3c); `null` bila tidak ada | — |
| Rata-rata minggu berjalan di seri | Sama dengan `overview.catch.avg_per_trap` (sentinel online) | — |
| `alert_id` yang bukan UUID di `getAlert` | 404 `not_found` (bukan 422) | deskripsi `getAlert` |
| ETag/304 di `getOverview` | Belum (P1). Ukuran saat ini ±31 ms per panggilan di tes (DB lokal, data peragaan) | — |
