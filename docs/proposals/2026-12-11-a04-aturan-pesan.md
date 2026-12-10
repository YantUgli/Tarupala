# Usulan dari A04 (aturan P0, penerap, antrean pesan)

**Tanggal:** 11 Des 2026 · **Dari:** Agent 1 (api) · **Untuk:** Bryant

Implementasi A04 sudah berjalan dengan asumsi di bawah. Tidak ada yang mengubah contoh kontrak yang sudah ada.

## 1. Penanda simulasi di pesan gambut dan sensus (K9)

- **Apa:** `tarupala_alert_peat` dan `tarupala_alert_census` tidak punya variabel `sumber`. Bila G1 sedang memakai `TRP-SIM-01` (mode cadangan, 01 §3f), pesan gambut dikirim tanpa label simulasi.
- **Asumsi sekarang:** `evidence` gambut diberi `simulated_points: ["G1"]` **hanya bila** salah satu bacaan pemicunya berasal dari perangkat simulasi, sehingga dasbor (A05, `involves_simulated`) tetap bisa memberi label. Teks pesan tidak diubah (template hanya dari `whatsapp/templates.py`).
- **Usulan:** tambahkan `Sumber data: {{sumber}}.` ke template gambut (dan sensus bila isian bisa berasal dari input tiruan), atau putuskan bahwa label di dasbor sudah cukup untuk kedua jenis ini. Perlu pengajuan ulang template ke Meta bila teks berubah.
- **Dampak:** 05 §3.1, `whatsapp/templates.py`, 04 §4.4 (evidence).

## 2. `latest_evidence` di contoh `AlertDetailCatchYellow`

- **Apa:** 04 §5b menyatakan `latest_evidence` = `evidence` saat dibuat. Contoh kontrak menghapus `points` dari `latest_evidence`.
- **Asumsi sekarang:** backend menyimpan keduanya identik (termasuk `points`). Tes memeriksa bahwa isi contoh kontrak adalah bagian dari `latest_evidence`.
- **Usulan:** samakan contoh kontrak (tambah `points`), atau tulis di 04 bahwa `latest_evidence` boleh tanpa `points`.

## 3. Hal yang belum disebut 04 dan diputuskan di kode

| Hal | Keputusan di kode | Usulan ditulis di |
|---|---|---|
| Kapan sentinel "simulasi" (evidence `points[].simulated`) | Perangkat pemetaan aktifnya simulasi, **atau** ada tangkapan >0 minggu ini dari perangkat simulasi. Bacaan titik awal 0 dari riwayat tidak membuat S1 simulasi (cocok dengan contoh kontrak) | 04 §3c |
| Sentinel tanpa pemetaan aktif, atau perangkatnya `is_active = false` | Dihitung offline (masuk `offline_points`) | 04 §3c |
| `evidence.zone` gambut bila dua bacaan beda zona (mis. 38, 42) | Zona bacaan terakhir (sama dengan `keterangan` di 05 §3.2) | 04 §4.4 |
| `title` saat naik tingkat | Diganti judul niat baru ("… melewati batas 40 cm"); `evidence` awal tetap | 04 §5b |
| Pemicu ulang Merah sensus oleh kiriman ganda | `on_census_stored` harus dipanggil A06 hanya untuk isian baru (CR-07); bila dipanggil dua kali saat Merah terbuka, `trigger_count` bertambah | 04 §4.3 / tiket A06 |
| `notifications.channel` saat antre | Dari `WA_SENDER` (`preview`/`whatsapp`), lalu ditimpa pengirim saat terkirim | 03 `notifications` |
| Pengirim `cloud` sebelum P1 | Langsung `failed` dengan galat "pengirim WhatsApp Cloud API belum tersedia (P1)" | 05 §7.1 |
