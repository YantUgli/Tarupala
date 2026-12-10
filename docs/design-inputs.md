# Bahan Desain Tarupala

**Fungsi:** bahan masukan untuk agent desain (FigCraft) dan Agent 2 sebelum brief UI resmi (00 butir 11–13) disetujui. Disalin dari Paket Konteks Bagian 4, 6, dan 11 serta temuan T6 di 00. Bila brief UI sudah terbit, brief itulah yang berlaku.
**Status:** bahan, bukan keputusan. Semua usulan warna dan tata letak menunggu persetujuan Bryant.

---

## 1. Identitas

| Unsur | Isi |
|---|---|
| Nama | **Tarupala** = *taru* (pohon) + *pāla* (penjaga) = penjaga pohon. Tulis utuh, kapital di awal saja; jangan dipisah "Taru·pala" atau diberi warna berbeda per suku kata |
| Tagline | *Kawal kebun muda sampai panen pertama.* |
| Kalimat pembeda | Ferotrap menangkap kumbang. Tarupala memastikan pemantauannya benar-benar berjalan, ditindaklanjuti, dan tercatat. |
| Struktur produk | **Tarupala Kumbang** (inti), **Tarupala Hujan** (pendukung), **Tarupala Gambut** (tambahan) |

## 2. Pengguna dan kondisinya

| Peran | Yang dipedulikan | Bentuk produk |
|---|---|---|
| Pengurus koperasi (`manager`) — pembeli | Dana PSR tidak sia-sia, laporan beres, persiapan ISPO | Dasbor + rekap bulanan siap lapor (PDF) |
| Personel ICS (`ics_officer`) | Catatan PHT untuk ISPO, peringatan ditindaklanjuti | Dasbor, rekap, pesan WhatsApp |
| Petugas lapangan (`field_officer`) | Blok mana yang diserang, kapan harus bertindak | Pesan WhatsApp berisi tindakan; aplikasi sensus di HP |
| Admin Tarupala (`tarupala_admin`) | Perangkat sehat, peragaan lancar | Dasbor + panel admin peragaan |

**Kondisi yang memengaruhi desain:** kebun umumnya tanpa Wi-Fi dan sinyal seluler tidak stabil; HP petugas kemungkinan HP murah; listrik dan Wi-Fi diasumsikan ada di kantor koperasi [H]. Pesan berupa **tindakan**, bukan angka mentah.

**Konteks peragaan:** dasbor diproyeksikan di kelas (laptop 1366×768); presenter mengisi sensus dari HP; urutan peragaan 6 langkah ±3 menit (Kuning tangkapan → Merah sensus → hujan → muka air gambut → rekap ISPO).

## 3. Kepribadian merek (brief logo 6 Des 2026)

- **Satu gagasan:** pohon muda yang dijaga sampai panen pertama.
- Tekun menjaga (bukan heroik/militer); membumi, bahasa kebun (bukan jargon teknologi); rapi dan tercatat (bukan kaku birokratis); tenang dan memberi tahu lebih awal (bukan menakut-nakuti); teknologi yang bekerja diam-diam (bukan pamer sirkuit).
- **Nada:** pendamping kebun yang bisa dipercaya, bukan startup teknologi yang mencolok.
- **Hindari:** buah/biji pala; kumbang di logo induk (boleh di ikon modul Kumbang); sawit dewasa bertandan; daun + Wi-Fi/sirkuit/bola dunia; tangan menadah tanaman; simbol keagamaan; **kuning, oranye, atau merah sebagai warna utama** (dicadangkan untuk status peringatan).

## 4. Logo yang ada (raster, `design/reference/`)

- **Lambang:** huruf T yang tiangnya menjadi batang sawit muda, pelepah tumbuh dari pucuk (dua hijau tua di kiri-kanan, dua hijau muda di tengah), satu lengkung pelindung di atas, dua sapuan daun di kanan bawah.
- **Lockup bertumpuk:** lambang di atas tulisan "Tarupala".
- **Warna terukur (perkiraan dari JPEG):** hijau tua ±`#084125`, hijau muda ±`#629320`, latar ±`#F7F7F7`.
- **Catatan:** keduanya raster hasil generator → perlu digambar ulang sebagai SVG; huruf "Tarupala" di lockup tidak rata (ganti dengan font sungguhan); detail lengkung dan pelepah kemungkinan hilang di 16–32 px (perlu versi ikon sederhana).

## 5. Warna dan huruf

> **Berlaku sejak 10 Des 2026 (K44):** warna mengikuti brandsheet Desember 2026 (palet B). Kolom "Terukur dari logo" dan "Usulan awal brief" hanya catatan sejarah; jangan dipakai sebagai token.

| Peran | Usulan awal brief | Terukur dari logo | Catatan |
|---|---|---|---|
| Utama (hijau tua daun sawit) | `#1F4D3A` | ±`#084125` | Perlu diselaraskan |
| Aksen (hijau muda pucuk) | `#8DBF5A` | ±`#629320` | `#629320` cukup kekuningan → bisa tertukar dengan status Kuning (T6) |
| Pendukung (cokelat tanah) | `#7A5A3A` | — | Juga aksen modul Gambut |
| Latar (krem) | `#F3EDE2` | ±`#F7F7F7` | |
| Aksen modul (opsional) | Kumbang hijau utama, Hujan biru, Gambut cokelat tanah | | |
| **Status peringatan** | Kuning dan Merah — **hanya** untuk `level: yellow/red` | | Info/offline/simulasi = netral |

**Huruf:** sans-serif humanis yang terbuka, mudah dibaca di HP murah dan fotokopi; usulan **Plus Jakarta Sans** (dirancang di Indonesia, lisensi OFL). Skrip setup memasangnya di WSL bila unduhan berhasil.

**Harus lolos uji:** terbaca di 16–32 px; rapi di mode terang dan gelap; tajam saat dicetak hitam-putih; bisa satu warna; bekerja di latar terang, gelap, dan foto kebun.

## 6. Layar yang dibutuhkan (dari kontrak dan 04 §8a)

| Layar | Peran | Data contoh (`contracts/openapi.yaml`) | Prioritas |
|---|---|---|---|
| Dasbor ringkasan | semua | `OverviewDemo` | P0 |
| Rincian peringatan + tutup dengan catatan | pengurus, ICS | `AlertDetailCatchYellow` | P0 tampil, P1 tutup |
| Grafik tangkapan mingguan | semua | `getCatchWeeklySeries` contoh | P0 |
| Formulir sensus (HP) | petugas | `CensusSurveyDemo` | P0 |
| Rekap ISPO bulanan (cetak) | pengurus, ICS | `MonthlyReportDemo` | P0 |
| Panel admin peragaan (reset, pindah sumber, input tiruan) | admin | 01 §3f | P0 |
| Pratinjau pesan WhatsApp | pengurus, ICS | `NotificationCatchYellow` | P0 |
| Login | semua | `MeManager` | P1 |

**Elemen per kartu titik pantau (04 §8a):** sentinel = tangkapan minggu berjalan, penanda netral bila `above_threshold`, label simulasi, status offline; gambut = kedalaman terkini + zona (`safe` / `near_limit` / `over_limit`), selalu tampil; hujan = mm hari ini dan minggu ini.
