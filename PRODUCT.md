# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **Pengurus koperasi (`manager`)**, pembeli layanan. Ingin dana PSR tidak sia-sia, laporan beres, dan persiapan ISPO. Memakai dasbor dan rekap bulanan (PDF).
- **Personel ICS (`ics_officer`)**. Butuh catatan PHT untuk ISPO dan memastikan peringatan ditindaklanjuti. Memakai dasbor, rekap, dan pesan WhatsApp.
- **Petugas lapangan (`field_officer`)**. Perlu tahu blok mana yang diserang dan kapan harus bertindak. Menerima pesan WhatsApp berisi tindakan dan mengisi sensus dari HP.
- **Admin Tarupala (`tarupala_admin`)**. Menjaga perangkat sehat dan peragaan lancar. Memakai dasbor dan panel admin peragaan.

Penonton peragaan kelas (dosen dan mahasiswa) bukan pengguna, tetapi mereka menilai produk dari dasbor yang diproyeksikan.

## Product Purpose

Tarupala adalah layanan pemantauan kumbang tanduk untuk koperasi sawit pasca-peremajaan (tugas Kewirausahaan, Kelompok 2, UNPAM). Sentinel ferotrap berbasis ESP32 menghitung tangkapan, penakar hujan dan sumur pantau gambut melengkapi data, lalu sistem memberi peringatan Kuning (tangkapan) dan Merah (sensus), mengirim pesan tindakan, dan menyusun catatan yang siap dilaporkan.

Berhasil berarti: pemantauan benar-benar berjalan, peringatan sampai ke orang yang harus bertindak, ditutup dengan catatan, dan semuanya tercatat untuk ISPO.

## Positioning

Ferotrap menangkap kumbang. Tarupala memastikan pemantauannya benar-benar berjalan, ditindaklanjuti, dan tercatat. Tagline: *Kawal kebun muda sampai panen pertama.*

## Operating Context

- Kebun umumnya tanpa Wi-Fi dan sinyal seluler tidak stabil; sensus harus bisa disimpan di HP lalu dikirim belakangan.
- HP petugas kemungkinan HP murah (lebar 360 px), dipakai di luar ruangan, satu tangan.
- Listrik dan Wi-Fi diasumsikan ada di kantor koperasi [hipotesis].
- **Peragaan:** dasbor diproyeksikan di kelas dari laptop 1366×768 dan dibaca dari jarak 5–8 m; presenter mengisi sensus dari HP. Urutan ±3 menit: Kuning tangkapan → Merah sensus → hujan → muka air gambut → rekap ISPO. Peragaan dijadwalkan sekitar minggu kedua Januari 2027.
- Satu sentinel (S1) adalah perangkat fisik; S2–S4 adalah simulasi.

## Capabilities and Constraints

- Peringatan (`yellow`, `red`) harus ditutup orang dengan catatan; pemberitahuan (`info`) selesai sendiri.
- Sensus memicu Merah, tangkapan memicu Kuning. Hujan dicatat tanpa memicu peringatan (kecuali `wet_week`, nonaktif).
- Zona gambut (`safe`, `near_limit`, `over_limit`) adalah status bacaan, bukan peringatan.
- Kontrak API terkunci di `contracts/openapi.yaml` (v1.0.1); contoh `OverviewDemo`, `CensusSurveyDemo`, `AlertDetailCatchYellow`, `MonthlyReportDemo` adalah data tampilan resmi.
- Waktu disimpan UTC, ditampilkan di zona koperasi (Asia/Jakarta, WIB).
- Nama di kode dan API berbahasa Inggris; semua teks tampilan berbahasa Indonesia.
- Sumber kebenaran tampilan adalah kode (`apps/web`, Tailwind + shadcn); desain FigCraft adalah eksplorasi dan usulan token.

## Brand Commitments

- Nama ditulis utuh "Tarupala" (taru = pohon, pāla = penjaga), kapital di awal saja, satu warna.
- Satu gagasan: pohon muda yang dijaga sampai panen pertama.
- Kepribadian: tekun menjaga (bukan heroik/militer), membumi dengan bahasa kebun (bukan jargon teknologi), rapi dan tercatat (bukan kaku birokratis), tenang dan memberi tahu lebih awal (bukan menakut-nakuti), teknologi yang bekerja diam-diam.
- Nada: pendamping kebun yang bisa dipercaya, bukan startup teknologi yang mencolok.
- **Kuning dan Merah hanya untuk status peringatan.** Kuning, oranye, atau merah tidak pernah menjadi warna utama merek.
- Logo: lambang huruf T yang tiangnya batang sawit muda (raster di `design/reference/`, hanya acuan bentuk; vektor resmi dibuat terpisah).
- Hindari: buah/biji pala, kumbang di logo induk, sawit dewasa bertandan, daun + Wi-Fi/sirkuit/bola dunia, tangan menadah tanaman, simbol keagamaan.

## Evidence on Hand

- Data contoh di kontrak dan `fixtures/demo/cooperative.json` (KUD Percontohan Tarupala, Kampar, Riau). Semua data peragaan; S2–S4 simulasi dan wajib berlabel "simulasi".
- Teks pesan WhatsApp hanya dari `whatsapp/templates.py`.
- **Tidak ada** bukti manfaat lapangan. Jangan pernah menulis klaim seperti "hasil naik X%" atau "kematian tanaman turun X%".

## Product Principles

1. Janji produk adalah pemantauan yang berjalan, peringatan, dan catatan; tidak lebih.
2. Pesan berupa tindakan ("cek S1 blok B3"), bukan angka mentah.
3. Data simulasi selalu terlihat sebagai simulasi.
4. Warna peringatan langka dan bermakna: bila Kuning atau Merah terlihat, ada sesuatu yang harus ditindaklanjuti.
5. P0 jalan ujung ke ujung sebelum P1.

## Accessibility & Inclusion

- Dasbor terbaca dari 5–8 m di proyektor yang pudar: teks isi ≥16 px, label ≥13 px, angka utama besar, kontras teks ≥4,5:1.
- Status tidak bergantung warna saja (kata + bentuk), juga tajam saat dicetak hitam-putih.
- Sensus: target sentuh ≥44 px, satu tangan, HP murah.
