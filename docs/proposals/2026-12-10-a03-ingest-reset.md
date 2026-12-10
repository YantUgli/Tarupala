# Usulan dari A03 (ingest, riwayat, reset): titik awal di DoD, penolakan reset, pemetaan berdasar waktu

**Dari:** Agent 1 (api), tiket A03 · **Tanggal:** 10 Des 2026 · **Status:** diterima Bryant 10 Des 2026 (K48)
**Menyentuh:** `docs/tickets/A03-ingest-riwayat-reset.md` (DoD), `docs/02-payload-perangkat.md` §6, `contracts/openapi.yaml` (`resetDemo` 403), `fixtures/README.md` §6

Kode sudah berjalan dengan asumsi teraman di bawah. Tidak ada berkas K40 yang diubah.

## 1. DoD A03: "13× curl, total kumulatif 1…13 → S1 = 13" bertentangan dengan K29

**Apa.** Ubah butir DoD menjadi: *1 kiriman titik awal (total 0, seperti kiriman pertama papan setelah menyala) lalu 13 kiriman dengan total 1…13 → S1 minggu ini 13, rata-rata 10,25. Kiriman berikutnya dengan `seq` yang sama → `duplicate: true`.*

**Kenapa.** Menurut 02 §6 langkah 6 (K29), kiriman pertama dari pemetaan langsung `TRP-D01/ir1` adalah titik awal dengan selisih 0. Jadi 13 kiriman dengan total 1…13 hanya menghasilkan 12 tangkapan (rata-rata 10,0, belum Kuning). Di peragaan nyata hal ini tidak muncul, karena papan sudah mengirim tiap 5 detik sebelum benda pertama dijatuhkan, dan kiriman pertama itu yang menjadi titik awal. Bukti DoD di laporan A03 memakai urutan yang diusulkan di atas.

**Dampak.** Hanya teks tiket. Tidak ada perubahan perilaku. Untuk naskah gladi: pastikan papan sudah tampil online sebelum benda pertama dijatuhkan.

## 2. `resetDemo` di `APP_ENV=prod` dan untuk koperasi selain koperasi contoh

**Apa.** Catat di kontrak (deskripsi `DemoForbidden`) bahwa `resetDemo` membalas **403 `forbidden`** pada dua kasus tambahan:
- `APP_ENV=prod` (fixtures/README.md §5 langkah 1);
- koperasi yang ada dan `demo_mode`-nya menyala, tetapi bukan koperasi contoh (`c0000000-…0001`). Fixture hanya berisi satu koperasi, sehingga reset koperasi lain akan memuat data contoh ke ID yang salah.

**Kenapa.** Kontrak hanya menyebut `forbidden` (bukan admin) dan `demo_mode_off`. Saya memilih `forbidden`, karena kode itu sudah ada dan respons 403 sudah dideklarasikan. Urutan pemeriksaan: peran → koperasi ada (404) → `APP_ENV=prod` → `demo_mode` (`demo_mode_off`) → koperasi contoh.

**Dampak.** Tidak ada perubahan skema. Tampilan cukup menampilkan `detail`.

## 3. 02 §6 langkah 5: pemetaan "aktif" dicari menurut waktu efektif

**Apa.** Tambahkan satu kalimat di 02 §6 langkah 5: *pemetaan dicari yang aktif pada waktu efektif kiriman (`active_from ≤ t < active_to`, atau `active_to` kosong).*

**Kenapa.** Pemetaan riwayat `TRP-SIM-01` sudah ditutup pada T (`active_to = T`) saat riwayat diputar. Kalau "aktif" diartikan `active_to IS NULL` saja, riwayat tidak bisa diproses lewat service ingest yang sama. Akibat sampingnya: kiriman `TRP-D01` dengan `time_ok: true` dan `sent_at` sebelum T (misalnya kiriman lama yang baru tiba setelah reset) disimpan mentah saja dan tidak masuk hitungan. Menurut saya ini memang benar.

**Dampak.** Hanya teks. Mode cadangan (A06) tinggal menutup pemetaan lama dengan `active_to = now` dan membuka pemetaan baru dengan `active_from = now`.

## 4. Catatan (bukan perubahan spesifikasi)

- **`seq` mundur** (02 §6 langkah 6): item penghitung (`catch_total`, `rain_tips_total`) tidak dihitung selisihnya, tetapi payload tetap ada di `ingest_messages`. Item `water_distance_cm` tetap disimpan sebagai bacaan, karena tidak butuh selisih. `last_seq` tidak pernah turun.
- **`water_column_cm`**: belum ada rumus kalibrasi (02 §4), jadi itemnya disimpan mentah saja dan dicatat di log.
- **Pemutaran riwayat**: `received_at` = `sent_at` kiriman riwayat. `last_seen_at` perangkat tidak pernah mundur, jadi `TRP-SIM-01` tetap bernilai T seperti di fixture.
- **`python -m app.seed` / `just seed`** sekarang memuat koperasi contoh **lengkap** (data induk + riwayat + catatan) lewat pemuat yang sama dengan reset. Dengan begitu DB kosong langsung berada di keadaan awal peragaan, tanpa perlu login admin dulu.
- **`just demo`** memakai profil `demo`, yang ikut membangun `simulator`. Folder `tools/simulator/` masih kosong, sehingga `just demo` akan gagal saat build sampai simulator dibuat (di luar A03).
