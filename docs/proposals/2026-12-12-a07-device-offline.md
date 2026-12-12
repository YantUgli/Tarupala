# Usulan A07 — bentuk `evidence`, judul lintas hari, dan catatan skenario 07

Tiket: A07 (`device_offline`, 04 §4.9). Tidak ada perubahan di `docs/`, `contracts/`, `fixtures/`, atau `whatsapp/`; ini hanya usulan untuk dicatat Bryant.

## 1. Bentuk `evidence` (belum ditetapkan 04 §4.9)

```json
{
  "device_uid": "TRP-D01",
  "is_simulated": false,
  "last_seen_at": "2026-12-16T02:12:00Z",
  "threshold_s": 30,
  "affected_points": ["G1", "H1", "S1"],
  "simulated_points": []
}
```

- `last_seen_at` bernilai `null` untuk perangkat yang belum pernah mengirim (`period_key` = `never`).
- `affected_points` = kode titik pantau dengan pemetaan aktif ke perangkat itu saat diperiksa, diurutkan abjad.
- `simulated_points` = `affected_points` bila perangkat simulasi, selain itu `[]`. Dengan begitu `involves_simulated` mengikuti K9 tanpa aturan khusus.
- `block_code` dan `monitoring_point_code` `null`; `device_id` terisi; `level` selalu `info`.
- Selama pemberitahuan terbuka dengan `period_key` yang sama, pemeriksaan 10 detik dan ingest tidak mengubah apa pun: `evidence`, `latest_evidence`, `trigger_count` (tetap 1), dan `last_triggered_at` (= `created_at`) tetap (K51). Di kode: `NOT_RETRIGGERED = {"device_offline"}` di `alert_applier.py`, hasil penerapan `unchanged`.

## 2. Format judul lintas hari (asumsi)

| Keadaan | Judul |
|---|---|
| Terakhir terlihat hari ini (zona koperasi) | `TRP-D01 tidak mengirim data sejak 09.12` |
| Terakhir terlihat hari lain | `TRP-D01 tidak mengirim data sejak 15 Des 09.12` |
| Belum pernah mengirim | `TRP-D01 belum pernah mengirim data` |

Jam `HH.MM` dalam zona koperasi; bulan disingkat tiga huruf (Jan, Feb, Mar, Apr, Mei, Jun, Jul, Agu, Sep, Okt, Nov, Des). Hari dibandingkan di zona koperasi, jadi 00.30 WIB tetap "hari ini" walau di UTC masih hari sebelumnya. Judul dihitung saat pemberitahuan dibuat dan tidak diperbarui; pemberitahuan yang dibuat hari ini dan masih terbuka besok tetap menampilkan jam saja. Bila perlu, tampilan web bisa menambah tanggal dari `evidence.last_seen_at`.

## 3. Catatan penutupan

- Data masuk: ditutup di transaksi ingest yang sama (juga untuk kiriman tanpa bacaan tersimpan), `resolved_by` null, catatan "Perangkat mengirim data lagi."
- Perangkat dinonaktifkan: endpoint nonaktifkan belum ada di P0, jadi penutupan terjadi pada pemeriksaan 10 detik berikutnya, catatan "Perangkat dinonaktifkan."
- Penutupan hanya menutup pemberitahuan yang terbuka; periode (`last_seen_at`) yang sudah ditutup tidak dibuka lagi (DO-07 aman).

## 4. Catatan untuk skenario 07 (gladi tanpa papan)

- Papan TRP-D01 mati: ±30 detik setelah `resetDemo`, muncul "TRP-D01 belum pernah mengirim data" (info, netral, tanpa pesan WhatsApp). Ini perilaku yang benar. Sebut di skenario sebagai bukti bahwa pemantauan memeriksa dirinya sendiri.
- `just gladi-cadangan` tetap lulus 2 putaran. Butir ini tercetak sebagai catatan `[info]`. Pada putaran kedua tidak tercetak karena reset terjadi kurang dari 30 detik setelah reset sebelumnya.
- Cabut/matikan simulator (`docker compose --profile demo stop simulator`): TRP-SIM-02..04 muncul 30–40 detik kemudian, berlabel simulasi (`involves_simulated`). Jalankan lagi, ketiganya tertutup otomatis. TRP-SIM-01 tidak pernah offline (interval satu tahun di fixture).
- Beranda: kartu titik S2..S4 sudah menampilkan "offline" dari definisi 3b (K49) sejak A05; pemberitahuan ini menambah butir `info` di daftar, diurutkan setelah Merah dan Kuning.

## 5. Baris untuk 04 (K51, diubah Bryant)

- **§4.9**, tambahkan: "Selama pemberitahuan terbuka dengan `dedupe_key` dan `period_key` yang sama, pemeriksaan berikutnya tidak mengubah apa pun (tanpa `trigger_count` +1, `last_triggered_at`, atau `latest_evidence`) (K51)."
- **§5b**, di tabel penerap tambahkan baris: "Terbuka, periode sama, jenis `device_offline` → tidak berubah (K51)". Aturan lain tetap "update".
