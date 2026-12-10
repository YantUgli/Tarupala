# Usulan: keputusan tampilan dari D04 (responsif, palet B, login, akses pesan)

- **Tanggal:** 10 Des 2026
- **Asal:** `design/D04-peta-layar.md` (Bagian 7–8). Sembilan pertanyaan D04 **disetujui Bryant 10 Des 2026** sesuai rekomendasi orkestrator, ditambah dua koreksi (Mode panggung P1, tanpa polling tambahan).
- **Status:** keputusan sudah diambil; berkas ini berisi teks siap tempel untuk berkas milik Bryant (K40). Agent tidak mengubah berkas sasaran.
- **Diterapkan:** 10 Des 2026 (Fase 2)

## Ringkasan keputusan

| No | Keputusan | Asal di D04 |
|---|---|---|
| 1 | Isi dan fungsi sama di semua ukuran; layar lebar menyusun ulang dan menampilkan langsung apa yang di HP dilipat. Aturan 3 `design/CLAUDE.md` diganti | Q1, U-4 |
| 2 | Palet B brandsheet (Des 2026) menggantikan palet A. Hijau pucuk `#8DBF5A` hanya di atas hijau tua, logo, dan motif | Q2, K-1, K-2 |
| 3 | Peragaan: laptop yang diproyeksikan masuk sebagai **pengurus** + Mode panggung; HP presenter masuk sebagai **admin** (panel peragaan) dan mengisi sensus | Q3 |
| 4 | Login **P0** dalam bentuk sederhana (nomor HP + kata sandi, sesi K30). Kelola pengguna tetap P1 | Q4, U-6 |
| 5 | Pratinjau pesan tampil langsung di desktop dan panggung (panel "Pesan terakhir"), dilipat di HP | Q5, U-5 |
| 6 | Petugas lapangan **tidak** melihat teks pesan WhatsApp di aplikasi | Q6, U-1 |
| 7 | Teks "Terakhir diisi X hari lalu" di Beranda petugas **dihapus di P0**; di P1 diisi dari `listCensusSurveys`. Tidak ada field baru di `Block` (U-2 tidak diambil, U-3 tidak diambil) | Q7, U-2, U-3 |
| 8 | Biru Hujan `#2F6FA8` dan hijau grafik `#3E7A57` disetujui **sementara**, dicek di proyektor saat gladi teknis 1 | Q8, K-7 |
| 9 | Bobot judul 700; 800 hanya untuk angka besar ≥36 px. Dibandingkan di proyektor saat gladi | Q9, K-8 |
| 10 | **Mode panggung = P1.** Boleh masuk P0 hanya bila cukup berupa satu atribut/kelas di `<html>` + skala huruf, tanpa layar khusus | koreksi orkestrator atas matriks D04 Bagian 3 |
| 11 | **Tidak ada polling tambahan.** Hanya `getOverview` yang di-polling tiap 3 detik (K34). Rincian peringatan (A2) dan grafik (G1/G2) dimuat ulang saat data terkait di `overview` berubah, bukan dengan polling sendiri | koreksi atas kartu A2 dan G2 D04 |

---

## Teks siap tempel per berkas

### A. `docs/00-brief-dan-rencana-kerja.md`: log keputusan (setelah K42)

```
| K43 | 10 Des | **Tampilan responsif (D04).** Isi dan fungsi sama di semua ukuran; layar lebar (≥1024 px) menyusun ulang dan menampilkan langsung apa yang di HP dilipat (panel pendukung, daftar–rincian, tabel). Proyektor = **Mode panggung** yang dinyalakan manual (huruf ≥18 px, judul/angka/lencana ≥30 px), **P1** kecuali cukup berupa kelas CSS. Panel "Pesan terakhir" tampil langsung di Beranda desktop dan panggung (melengkapi K28). Hanya `overview` yang di-polling (K34); rincian dan grafik dimuat ulang saat `overview` berubah |
| K44 | 10 Des | **Palet B brandsheet** (Des 2026) menggantikan palet A: hijau daun `#1F4D3A`, hijau pucuk `#8DBF5A` (hanya di atas hijau tua, logo, motif), cokelat tanah `#7A5A3A`, krem `#F3EDE2` (latar), kartu putih. Status tetap `#FFD54A`/`#B3261E`. Sementara: hijau grafik `#3E7A57`, biru Hujan `#2F6FA8`, judul 700 / angka besar 800; diuji di proyektor saat gladi teknis 1 |
| K45 | 10 Des | **Login P0 sederhana** (nomor HP + kata sandi, sesi K30), karena navigasi per peran (D03b) butuh `getMe.role`. Kelola pengguna dan penerima tetap P1. Peragaan: laptop proyektor = akun pengurus + Mode panggung; HP presenter = akun admin (panel peragaan) dan pengisi sensus |
| K46 | 10 Des | **Petugas tidak melihat teks pesan.** Untuk `field_officer`, `Overview.latest_notifications` dan `AlertDetail.notifications` dikembalikan sebagai larik kosong. "Terakhir diisi X hari lalu" di Beranda petugas tidak ada di P0; di P1 dihitung dari `listCensusSurveys` (tanpa field baru di `Block`) |
```

### B. `docs/00-brief-dan-rencana-kerja.md` Bagian 2a, baris "Dasbor pengurus"

Ganti:

```
| Dasbor pengurus | Status per sentinel, peringatan, grafik tangkapan | Login berperan (pengurus, petugas, admin Tarupala), catatan tindak lanjut per peringatan |
```

menjadi:

```
| Dasbor pengurus | Status per sentinel, peringatan, grafik tangkapan; masuk dengan nomor HP + kata sandi dan navigasi per peran (K45) | Kelola pengguna dan penerima pesan, catatan tindak lanjut per peringatan, Mode panggung (K43) |
```

### C. `design/CLAUDE.md` aturan 3

Ganti seluruh butir 3 dengan:

```
3. **Mobile-first: patokan HP 360 px** (D03). **Isi dan fungsi sama di semua ukuran** (K43): layar lebar (≥1024 px) menyusun ulang dan menampilkan langsung apa yang di HP dilipat (panel pendukung, daftar–rincian, tabel), bukan memperbesar layar HP. Proyektor kelas (1366×768, jarak 5–8 m) = **Mode panggung**: huruf ≥18 px, judul, angka, dan lencana ≥30 px, tanpa gulir di Beranda. Di HP satu tugas per layar, rincian dilipat paling banyak dua tingkat; angka besar, kontras tinggi.
```

Juga butir 1 kalimat kedua ("Hijau muda logo (±#629320) … usulkan penyesuaian.") diganti dengan:

```
Hijau pucuk `#8DBF5A` hanya di atas hijau tua, di logo, dan di motif; tidak di grafik, permukaan terang, atau penanda status (K44).
```

### D. `contracts/openapi.yaml` (deskripsi saja, bentuk tidak berubah)

Di `getOverview.description`, tambahkan kalimat terakhir:

```
        Untuk `field_officer`, `latest_notifications` selalu larik kosong (K46).
```

Di `getAlert.description` (atau deskripsi properti `AlertDetail.notifications`), tambahkan:

```
        Untuk `field_officer`, `notifications` selalu larik kosong (K46).
```

Versi kontrak cukup naik patch (v1.0.1) karena hanya deskripsi; `just check-spec` harus tetap lolos.

### E. `docs/04-aturan-peringatan.md` §8a

Tambahkan butir setelah "Daftar peringatan" (bersama usulan `2026-12-10-alert-list-progressive-disclosure.md`):

```
- **Pratinjau pesan:** di desktop dan Mode panggung, Beranda menampilkan panel "Pesan terakhir" (1–3 pesan dari `overview.latest_notifications`) tanpa ketukan; di HP pesan ada di layar Pesan dan di lipatan rincian peringatan (K28, K43). Petugas tidak melihat teks pesan (K46).
```

### F. `docs/design-inputs.md` Bagian 5

Tambahkan kalimat di bawah judul Bagian 5:

```
> **Berlaku sejak 10 Des 2026 (K44):** warna mengikuti brandsheet Desember 2026 (palet B). Kolom "Terukur dari logo" dan "Usulan awal brief" hanya catatan sejarah; jangan dipakai sebagai token.
```

---

## Dampak

- **Agent 1 (`apps/api`):** satu aturan baru di tiket dasbor/peringatan nanti: kosongkan `latest_notifications` dan `notifications` untuk `field_officer`, plus tes per peran. Login, `getMe`, dan `logout` dikerjakan di P0.
- **Agent 2 (`apps/web`):** kerangka responsif dan navigasi per peran (tiket W02). Tidak ada polling selain `overview`.
- **Agent desain:** D05 (token palet B + merapikan D04), D06 (tiga layar desktop/panggung).
- **Fixtures, template WhatsApp:** tidak berubah.
- **Risiko:** krem `#F3EDE2` bisa tampak kekuningan di proyektor dan melemahkan lencana Kuning. Mitigasi: lencana selalu di atas kartu putih; bila gagal di gladi, Mode panggung memakai latar `#F7F7F7`.
