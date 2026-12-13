# Skenario Peragaan dan Uji Penerimaan Tarupala

**Status:** Aktif (12 Desember 2026) · **Pemilik:** Bryant
**Rujukan:** `docs/00-brief-dan-rencana-kerja.md` (Bagian 2b, K9, K25, K28, K45, K48), `docs/09-panduan-menjalankan.md`, `docs/08-perangkat-keras-percontohan.md` §6.

---

## 1. Tujuan dan Kriteria Sukses

Memperagakan alur kerja ujung ke ujung **Tarupala (Kumbang, Hujan, Gambut)** dari perangkat fisik *Skema Satu Papan* hingga dasbor dan rekap ISPO.

**Kriteria lulus gladi (00 §2b):**
1. Skenario 6 langkah selesai dalam **±3 menit**, lulus **2 kali berturut-turut tanpa gagal**.
2. Bila sensor fisik gagal di kelas, peragaan tetap selesai melalui **mode cadangan** (Panel Peragaan).
3. Setiap anggota kelompok yang ditunjuk dapat menjelaskan alur dan angka pokok di layar.

---

## 2. Pembagian Perangkat dan Akun (K45)

| Peran / Alat | Pengguna / Akun | Layar yang Dibuka |
|---|---|---|
| **Laptop Proyektor** | Pengurus (`+6281200000002` / `pengurus-peragaan`) | `/dasbor` (**Mode panggung** dinyalakan) |
| **HP Presenter** | Admin Tarupala (`+6281200000001` / `admin-peragaan`) | `/dasbor/peragaan` (Panel Peragaan) + `/sensus/isi` (atau login petugas `+6281200000004` di HP kedua) |
| **Papan Fisik (`TRP-D01`)** | — | Tersambung ke hotspot HP 2,4 GHz yang sama dengan laptop (K25) |
| **Simulator (`TRP-SIM-02..04`)** | — | Berjalan otomatis di Docker profil `demo` (mengisi S2 = 9, S3 = 10, S4 = 9 ekor, berlabel `simulasi`) |

---

## 3. Persiapan Pra-Peragaan (Sebelum Presenter Maju)

1. Nyalakan stack:
   ```bash
   just demo
   ```
   *(Jika DB baru/kosong, jalankan `just seed` sekali.)*
2. Kembalikan data ke awal skenario:
   ```bash
   just reset-demo
   ```
3. Pastikan papan `TRP-D01` menyala, terhubung ke Wi-Fi yang sama, dan sudah mengirim titik awal (**K48** — papan harus sudah `online` di `just status` sebelum benda pertama dijatuhkan ke sensor IR).
4. Verifikasi dengan `just status`:
   - `TRP-D01` → `fisik online` (`ir1→S1 btn1→H1 us1→G1`)
   - `TRP-SIM-02..04` → `simulasi online` (`ir1→S2..S4`)
5. *(Opsional, jalur uji K50/K52)* Siapkan kirim WhatsApp sungguhan:
   1. Di `.env`: `APP_ENV=demo`, `WA_SENDER=openwa`, `DEMO_RECIPIENT_PHONES=<nomor HP uji>` (format `+62…`, beberapa nomor dipisah koma). `OPENWA_API_KEY` dan `OPENWA_SESSION` dibiarkan kosong dulu.
   2. `docker compose --profile demo --profile openwa up -d --build` (`--build` agar image `tarupala-api` memakai kode terbaru). Bila DB baru, jalankan `just seed` **setelah** langkah 1, karena nomor penerima contoh diganti `DEMO_RECIPIENT_PHONES` saat seed/reset.
   3. Ambil kunci API: `docker compose exec openwa cat /app/data/.api-key`, isi `OPENWA_API_KEY` di `.env`.
   4. Buka `http://127.0.0.1:2785`, buat sesi, mulai sesi, scan QR dengan **nomor WA cadangan** (bukan nomor pribadi). Isi `OPENWA_SESSION` dengan `sessionId` sesi itu, lalu `docker compose --profile demo --profile openwa up -d worker` (bukan `restart`: `restart` tidak membaca ulang `.env`).
   5. Cek sebelum tampil: `just reset-demo`, lalu 13× +1 tangkapan S1; satu pesan Kuning tiba di HP uji dengan penanda simulasi.

   Di peragaan sebut ini "jalur uji" dan tetap tunjukkan kartu **Pesan terakhir** sebagai cadangan (K28). Bila gagal, pakai `WA_SENDER=preview`.

---

## 4. Urutan Peragaan 6 Langkah (±3 Menit)

### Langkah 1 — Keadaan Awal (Baseline)
- **Tindakan:** Tunjukkan **Beranda** (Mode panggung) di proyektor.
- **Yang terlihat:**
  - 4 sentinel tampil: **S1** (fisik, `0` ekor) dan **S2–S4** (`9`, `10`, `9` ekor, semuanya berlabel **simulasi**).
  - Rata-rata tangkapan masih di bawah ambang (`10` ekor/perangkap/minggu). Tidak ada peringatan tangkapan baru.

### Langkah 2 — Kumbang (Pemicu Peringatan Kuning)
- **Tindakan:** Lewatkan benda (tangan/kertas) di depan sensor IR **E18** sebanyak **13 kali** (beri jeda singkat agar debounce terbaca).
- **Yang terlihat (±5 detik pada polling berikutnya):**
  - Tangkapan **S1** naik menjadi `13`.
  - Rata-rata baru: `(13 + 9 + 10 + 9) / 4 = 10,25 → 10,3` ekor/perangkap (melewati ambang `10`).
  - **Peringatan Kuning** (`tarupala_alert_catch`) muncul di Beranda dengan suara/lencana `BARU`, dan pesan tindakan (`cek pucuk tanaman di sekitar sentinel S1 blok B3`, sumber: `sebagian simulasi (peragaan)`) tampil di kartu **Pesan terakhir** (serta terkirim ke WA bila pengirim aktif).

### Langkah 3 — Sensus Lapangan (Pemicu Peringatan Merah)
- **Tindakan:** Dari HP, buka formulir sensus (`/sensus/isi`), pilih **Blok B3**, lalu isi angka:
  - Pokok diamati: `136`
  - Pokok terserang: `6`
  - Luas diamati: `1` ha
  - Pelepah segar diamati: `1360`, rusak: `0`
  - Kirim sensus.
- **Yang terlihat:**
  - Server menghitung `6,0 pokok terserang per ha` (melewati ambang pengendalian `5`).
  - **Peringatan Merah** (`tarupala_alert_census`) langsung muncul di Beranda (tanpa label simulasi karena berasal dari isian sensus) dan pesan tindakan segera tampil di **Pesan terakhir**.

### Langkah 4 — Penakar Hujan (Pencatatan tanpa Peringatan)
- **Tindakan:** Tekan tombol **`IO0`** di papan `TRP-D01` sebanyak **5 kali**.
- **Yang terlihat:**
  - Curah hujan **H1** bertambah **`+1,0 mm`** (`0,2 mm` per tekanan).
  - Angka hujan di Beranda bertambah, dan tidak ada peringatan yang dipicu (sesuai aturan bahwa hujan dicatat sebagai konteks).

### Langkah 5 — Sumur Pantau Gambut (Kuning → Naik Tingkat ke Merah)
- **Tindakan:** Arahkan sensor ultrasonik **JSN-SR04T** ke permukaan air/pantul pada jarak:
  1. **36 cm** (tunggu 1 siklus kirim ±5 detik), lalu
  2. **37 cm** (tunggu 1 siklus kirim ±5 detik).
- **Yang terlihat:**
  - Dua bacaan berturut-turut berada pada zona `≥ 35 cm` (mendekati batas 40 cm PP 57/2016) → **Peringatan Kuning Gambut** (`tarupala_alert_peat`) muncul untuk sumur `G1 blok B3`.
  - *(Opsional bila waktu cukup)* Naikkan jarak ke **> 40 cm** dua kali berturut-turut (mis. `42 cm`) → peringatan yang sama **naik tingkat menjadi Merah** (`level = red`) dan mengirim pesan baru.

### Langkah 6 — Rekap ISPO
- **Tindakan:** Buka menu **Rekap** (`/dasbor/rekap`) untuk bulan berjalan, lalu klik tombol **Cetak** untuk memperlihatkan pratinjau cetak.
- **Yang terlihat:**
  - Ringkasan mencatat semua kejadian tadi: peringatan Kuning & Merah yang masih terbuka (`belum ditindaklanjuti`), isian sensus B3, total tangkapan, serta akumulasi hujan bulan tersebut (`58,6 mm`, termasuk `+1,0 mm` dari Langkah 4).

---

## 5. Catatan Penting untuk Presenter

1. **Label "simulasi" pada S1 setelah pindah sumber (Catatan W06/K9):**
   - Jika S1 sempat dialihkan ke simulasi (`TRP-SIM-01`) lalu dikembalikan lagi ke **Papan `TRP-D01`**, Panel Peragaan akan menulis sumber `"Papan TRP-D01"`, **tetapi Beranda (`overview`) tetap menandai S1 berlabel "simulasi" selama minggu kalender tersebut masih memuat bacaan simulasi**.
   - Ini disengaja sesuai prinsip kejujuran data **K9**. Jika ingin S1 tampil murni fisik tanpa label simulasi, jalankan `just reset-demo` sebelum peragaan dimulai.
2. **Jangan mulai sebelum papan `online` (K48):**
   - Pastikan `TRP-D01` sudah mengirim minimal 1 paket (titik awal `seq`) setelah `just reset-demo` sebelum benda dijatuhkan ke sensor IR atau tombol `IO0` ditekan.

---

## 6. Prosedur Mode Cadangan (Jika Sensor / Kabel / Papan Bermasalah)

Gunakan langkah ini bila saat di kelas salah satu sensor fisik tidak terbaca (mis. kabel longgar, jarak JSN terhalang, atau papan gagal tersambung ke Wi-Fi):

1. Buka `/dasbor/peragaan` di HP presenter (akun **Admin Tarupala**).
2. Pada titik yang bermasalah (**S1**, **H1**, atau **G1**), tekan **"Pindah ke simulasi"** (memetakan titik ke `TRP-SIM-01`).
3. Gunakan kontrol **Input tiruan** pada titik tersebut:
   - **S1 (Tangkapan):** tekan `+1 tangkapan` (atau kirim nilai yang diperlukan sampai rata-rata melewati 10).
   - **H1 (Hujan):** tekan `+0,2 mm` sebanyak 5× untuk menambah `+1,0 mm`.
   - **G1 (Gambut):** masukkan kedalaman `36` lalu kirim, kemudian masukkan `37` lalu kirim (untuk memicu Kuning Gambut 2 bacaan berturut-turut).
4. Semua input tiruan diproses oleh endpoint ingest yang sama dan otomatis berlabel **simulasi** di dasbor serta rekap.
5. **Jika koneksi internet/WhatsApp terputus:** alur tetap berjalan di jaringan lokal (hotspot HP ↔ laptop ↔ ESP32), dan isi pesan persis tetap dapat ditunjukkan melalui kartu **Pesan terakhir** di Beranda (K28).
