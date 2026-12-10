---
name: Tarupala
description: Kawal kebun muda sampai panen pertama. Usulan token tampilan D02 (palet A), menunggu persetujuan Bryant.
colors:
  primary: "#084125"
  primary-foreground: "#FFFFFF"
  primary-raised: "#1D5C3D"
  primary-muted-foreground: "#D3E6DA"
  chart-past: "#5F8A72"
  earth: "#7A5A3A"
  background: "#F7F7F7"
  card: "#FFFFFF"
  foreground: "#1B2420"
  muted: "#F2F4F3"
  muted-foreground: "#4A5560"
  placeholder: "#5B6670"
  border: "#D5DBD6"
  input: "#6B757E"
  sim: "#E3E7EA"
  sim-foreground: "#2B333B"
  alert-yellow: "#FFD54A"
  alert-yellow-foreground: "#3B2F00"
  alert-yellow-text: "#5C4A00"
  alert-red: "#B3261E"
  alert-red-foreground: "#FFFFFF"
  peat-near: "#F1E8DD"
  peat-near-foreground: "#5A4127"
  peat-track: "#ECE4D8"
  scrim: "#0B1F15"
typography:
  display:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "64px"
    fontWeight: 800
    lineHeight: 1
    letterSpacing: "-0.02em"
  metric:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "48px"
    fontWeight: 800
    lineHeight: 1.15
  metric-sm:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "36px"
    fontWeight: 800
    lineHeight: 1.1
  message-lg:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "32px"
    fontWeight: 500
    lineHeight: 1.42
  title:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "28px"
    fontWeight: 700
    letterSpacing: "-0.01em"
  title-mobile:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "24px"
    fontWeight: 700
  heading:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "22px"
    fontWeight: 700
  body-lg:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "18px"
    fontWeight: 700
    lineHeight: 1.3
  body:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "16px"
    fontWeight: 500
    lineHeight: 1.45
  label:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "14px"
    fontWeight: 600
  badge:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "13px"
    fontWeight: 800
    letterSpacing: "0.04em"
rounded:
  sm: "6px"
  md: "10px"
  lg: "14px"
  xl: "16px"
spacing:
  "1": "4px"
  "2": "8px"
  "3": "12px"
  "4": "16px"
  "5": "20px"
  "6": "24px"
  "8": "32px"
  "12": "48px"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.primary-foreground}"
    typography: "{typography.body-lg}"
    rounded: "{rounded.md}"
    padding: "0 20px"
    height: "48px"
  button-secondary:
    backgroundColor: "{colors.card}"
    textColor: "{colors.primary}"
    typography: "{typography.body-lg}"
    rounded: "{rounded.md}"
    padding: "0 18px"
    height: "48px"
  badge-yellow:
    backgroundColor: "{colors.alert-yellow}"
    textColor: "{colors.alert-yellow-foreground}"
    typography: "{typography.badge}"
    rounded: "{rounded.sm}"
    padding: "5px 10px 5px 8px"
  badge-red:
    backgroundColor: "{colors.alert-red}"
    textColor: "{colors.alert-red-foreground}"
    typography: "{typography.badge}"
    rounded: "{rounded.sm}"
    padding: "5px 10px 5px 8px"
  badge-sim:
    backgroundColor: "{colors.sim}"
    textColor: "{colors.sim-foreground}"
    typography: "{typography.badge}"
    rounded: "{rounded.sm}"
    padding: "5px 10px"
  badge-neutral:
    backgroundColor: "{colors.card}"
    textColor: "{colors.sim-foreground}"
    typography: "{typography.badge}"
    rounded: "{rounded.sm}"
    padding: "4px 10px 4px 8px"
  alert-row:
    backgroundColor: "{colors.card}"
    textColor: "{colors.foreground}"
    typography: "{typography.body-lg}"
    rounded: "{rounded.md}"
  alert-row-marker:
    width: "52px"
  input:
    backgroundColor: "{colors.card}"
    textColor: "{colors.foreground}"
    rounded: "{rounded.md}"
    height: "52px"
    padding: "0 14px"
  panel:
    backgroundColor: "{colors.card}"
    rounded: "{rounded.lg}"
    padding: "16px 18px"
  header:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.primary-foreground}"
    height: "64px"
---

# Tarupala — sistem tampilan (usulan D02)

Status: **usulan**, belum keputusan. Sumber kebenaran tampilan tetap kode di `apps/web` (K42). Berkas acuan: `design/tarupala-tokens-v2.figcraft` (halaman Token dan Komponen), PNG di `design/exports/v2/`. Bila berkas ini bertentangan dengan `CLAUDE.md`, `docs/04-aturan-peringatan.md` §1 prinsip 6 atau §8a, dokumen proyek yang menang.

## Overview

Tarupala adalah alat kerja (mode Operate) dengan dua tempat pakai yang sangat berbeda: **proyektor kelas 1366×768 dibaca dari 5–8 m** dan **HP murah 360 px di kebun**. Karakter visualnya "pendamping kebun yang tercatat": hijau tua logo sebagai bingkai (header, tombol, angka minggu berjalan), latar terang netral, angka besar, dan tata letak yang tenang. Warna Kuning dan Merah langka dan bermakna: bila terlihat, ada peringatan yang harus ditindaklanjuti.

Setiap peringatan tampil sebagai **satu kartu: tingkat + judul pendek + satu kalimat tindakan**, mis. `KUNING · Kumbang banyak tertangkap → Cek pucuk tanaman dekat S1`. Angka dan batasnya (`10,3 ekor per perangkap, batas 10`) ada di layar rincian (D03).

## Colors

Strategi warna: Restrained. Netral sedikit kehijauan, satu warna merek (`primary`), status peringatan di atasnya, dan cokelat tanah untuk modul Gambut.

| Token (CSS var shadcn) | Hex | Peran | Kontras WCAG |
|---|---|---|---|
| `primary` | `#084125` | Header, tombol utama, batang minggu berjalan, teks tindakan | putih 11,71 · di atas `background` 10,93 |
| `primary-foreground` | `#FFFFFF` | Teks di atas `primary` | 11,71 |
| `primary-raised` | `#1D5C3D` | Chip di atas header (Mode peragaan) | putih 7,92 |
| `primary-muted-foreground` | `#D3E6DA` | Teks sekunder di atas `primary` | 8,98 |
| `chart-past` | `#5F8A72` | Batang minggu lalu (grafis, bukan teks). Pengganti hijau muda logo `#629320` (T6) | di atas putih 3,91 (grafis ≥3) |
| `earth` | `#7A5A3A` | Isi skala gambut, garis chip zona | di atas putih 6,27 |
| `background` | `#F7F7F7` | Latar halaman | `foreground` 14,85 |
| `card` | `#FFFFFF` | Panel, baris, lembar laporan | `foreground` 15,91 |
| `foreground` | `#1B2420` | Teks utama, angka | 15,91 |
| `muted` | `#F2F4F3` | Blok banding angka | `foreground` 14,40 |
| `muted-foreground` | `#4A5560` | Teks sekunder, label, penanda di atas batas | di atas card 7,61 · di atas muted 6,89 |
| `placeholder` | `#5B6670` | Placeholder isian | 5,87 |
| `border` | `#D5DBD6` | Garis panel/pemisah (dekoratif) | 1,41, tidak membawa informasi |
| `input` | `#6B757E` | Garis kolom isian, kotak centang | 4,70 (batas komponen ≥3) |
| `sim` / `sim-foreground` | `#E3E7EA` / `#2B333B` | Lencana SIMULASI, banner "tersimpan di HP", hasil otomatis | 10,30 |
| `alert-yellow` / `-foreground` | `#FFD54A` / `#3B2F00` | Lencana dan penanda baris Kuning | 9,34 · lencana di atas `primary` 8,29 |
| `alert-yellow-text` | `#5C4A00` | Kata "KUNING" di baris putih | 8,63 |
| `alert-red` / `-foreground` | `#B3261E` / `#FFFFFF` | Lencana, penanda baris, kata "MERAH" | 6,54 |
| `peat-near` / `-foreground` | `#F1E8DD` / `#5A4127` | Chip zona "Mendekati batas" (garis `earth` 1,5 px) | 7,80 |
| `peat-track` | `#ECE4D8` | Lintasan skala gambut 0–50 cm | isi `earth` 4,97 |
| `scrim` | `#0B1F15` @72% | Tirai di belakang modal | — |

Aturan:

1. `alert-yellow` dan `alert-red` **hanya** untuk `level: yellow/red` (lencana, penanda tepi kiri baris peringatan, lencana riwayat di grafik). Pemberitahuan `info`, offline, simulasi, penanda `above_threshold`, zona gambut, dan mode peragaan memakai `sim`, `muted-foreground`, `earth`, atau `primary-raised`.
2. `alert-yellow` tidak pernah menjadi warna teks atau garis tipis (1,41 di atas putih). Untuk kata "KUNING" di latar putih pakai `alert-yellow-text`.
3. Hijau muda logo `#629320` dan usulan brief `#8DBF5A` tidak dipakai di UI (terlalu dekat dengan Kuning).

## Typography

Satu keluarga: **Plus Jakarta Sans** (OFL, dirancang di Indonesia), cadangan `system-ui`. Angka memakai `font-variant-numeric: tabular-nums` di tabel dan grafik.

| Token | Ukuran/berat | Dipakai untuk |
|---|---|---|
| `display` | 64/800 | Angka panggung (dasbor B) |
| `metric` | 48/800 | Angka utama (angka pemicu, sentinel dasbor A) |
| `metric-sm` | 36/800 | Angka di daftar titik pantau, kartu sentinel rincian |
| `message-lg` | 32/500, lh 1,42 | Teks pesan di modal "Perbesar pesan" |
| `title` | 28/700 | Pita status, judul rincian peringatan, nilai minggu berjalan di grafik |
| `title-mobile` | 24/700 | Judul layar HP |
| `heading` | 22/700 | Judul panel, isian HP (nilai) |
| `body-lg` | 18/700 | Judul baris peringatan, kode titik, tombol |
| `body` | 16/500–600 | Teks isi. **Batas bawah teks isi di proyektor** |
| `label` | 14/600 | Label, keterangan, sumbu grafik (batas bawah 13) |
| `badge` | 13/800, huruf kapital, +4% | Lencana (batas bawah 12) |

Angka: satu desimal di semua tempat (`10,3`, `1,0 mm`, `6,0 pokok/ha`), koma sebagai pemisah desimal. Satu-satunya pengecualian: blok **"Angka pemicu"** di rincian peringatan menampilkan nilai asli `evidence.avg_per_trap` (`10,25`) dengan label "nilai asli sistem, dua desimal".

## Layout

> **D03 (disetujui 10 Des 2026) menggantikan arah dasbor di bawah:** patokan tampilan adalah **HP 360 px**, satu tugas per layar, rincian dilipat, navigasi tab bawah (ikon + kata). Proyektor 1366×768 memakai isi yang sama, disusun 2 kolom dan diperbesar ±1,4×. Teks tampilan memakai "batas", bukan "ambang". Acuan: `design/mobile-v3.figcraft`, `design/exports/v3/`, `design/NOTES.md` D03. Butir v2 di bawah tetap berlaku untuk token, bukan untuk susunan layar.

- Dasbor dirancang untuk **1366×768 tanpa gulir**. Tepi layar 24 px, jarak antar-panel 16–24 px, isi panel 16–20 px. Skala jarak mengikuti Tailwind (1=4 … 12=48).
- Urutan baca dasbor: header → **pita status (satu pesan utama)** → isi. Dua arah organisasi diusulkan:
  - **A "Tenang–laporan"**: pita status putih di bawah header; kiri satu lembar laporan (grafik mingguan → baris sentinel → hujan dan gambut, dipisah garis, bukan kartu); kanan daftar peringatan dan pesan terakhir.
  - **B "Tegas–panggung"**: header menyatu dengan pita panggung hijau tua (angka 64 px, tindakan "S1 blok B3" 64 px, jumlah peringatan); di bawahnya tiga kolom: Perlu ditindaklanjuti → Tren mingguan → Titik pantau.
- HP 360 px: bilah atas 60 px, isian dua kolom untuk pasangan angka, tombol kirim menempel di bawah (jangkauan ibu jari). Semua target sentuh ≥48 px (kolom 52, tombol 56).

## Elevation & Depth

Datar. Kedalaman dinyatakan dengan garis `border` 1 px **atau** latar `muted`, tidak keduanya, tanpa bayangan. Satu pengecualian: modal "Perbesar pesan" memakai bayangan `0 12px 40px rgba(0,0,0,.25)` di atas `scrim`.

## Shapes

Radius: `sm` 6 (lencana), `md` 10 (kolom isian, tombol, baris peringatan), `lg` 14 (panel), `xl` 16 (modal). Tidak memakai bentuk pil. Ikon status digambar sebagai bentuk, bukan emoji: segitiga = Kuning, segi delapan = Merah, chevron atas = di atas batas.

## Components

- **Kartu peringatan HP** (D03, menggantikan pita status v2) — lencana tingkat + SIMULASI bila perlu, judul pendek 20/700, baris tindakan 16/600 warna `primary-raised` dengan panah. Judul pendek dan tindakan adalah teks tampilan yang dipetakan dari `alert.type` di kode web; `title` dari API tidak diubah.
- **Lencana (`Lencana` di Figma)** — `Status=Kuning|Merah|Simulasi|Netral`, `Size=Kecil|Besar`. Selalu kata + bentuk; tidak pernah warna saja.
- **Baris peringatan** — panel putih bergaris, **penanda 52 px di tepi kiri** berwarna status dengan ikon di tengah, lalu: kata tingkat (KUNING/MERAH) + keterangan (lokasi · waktu dibuka) + lencana SIMULASI bila `involves_simulated`, dan judul `body-lg`. Urutan: Merah dulu, lalu Kuning, lalu terbaru. Tidak ada latar warna penuh.
- **Simulasi** — satu cara saja: lencana `badge-sim` "SIMULASI" di samping data titik S2–S4, di baris peringatan yang melibatkan simulasi, dan di bawah grafik ("S2–S4 ikut dihitung dalam rata-rata"). Tidak ada garis putus-putus atau arsiran.
- **Penanda di atas batas** — `badge-neutral` dengan chevron atas, "DI ATAS BATAS". Netral, karena bukan peringatan.
- **Grafik tangkapan mingguan** (D03b, tab Grafik pengurus/ICS) — batang rata-rata per perangkap, 9 minggu, `chart-past` untuk minggu lalu dan `primary` untuk minggu berjalan, garis batas putus-putus `foreground` berlabel "batas 10". Label nilai hanya di puncak dan minggu ini; sumbu-x tiga tanggal ("19 Okt", "16 Nov", "Minggu ini"). Tanpa Kuning/Merah di grafik. Lencana SIMULASI + kalimat "Minggu-minggu sebelumnya: data simulasi" bila riwayat dari perangkat simulasi. Ketuk batang untuk angkanya; sediakan tampilan tabel.
- **Skala gambut** — lintasan `peat-track` 14 px, isi `earth`, garis batas 40 cm 3 px `foreground` berlabel, chip zona `peat-near`. Lencana Kuning/Merah hanya muncul di judulnya bila ada peringatan `peat_water_low` terbuka.
- **Pesan terakhir** — cuplikan 2–3 baris `body` + meta (penerima · jam · saluran) + `button-secondary` "Perbesar pesan".
- **Modal "Perbesar pesan"** — lebar 1040 di 1366, teks `message-lg` 32 px di gelembung `#EEF3EF`, tombol "Tutup (Esc)". Untuk dibacakan/ditunjukkan saat peragaan.
- **Isian HP** — label `body` 16/600 di atas kotak 52 px, nilai 22/700, garis `input` 1,5 px. Pilihan blok memakai chevron. Hasil otomatis (pokok terserang/ha) di kotak `sim`, netral.
- **Banner tersimpan di HP** — latar `sim`, ikon HP bercentang, judul `body-lg` + kalimat penjelas; tombol bawah berubah menjadi `button-secondary` "Coba kirim sekarang".
- **Header** — `primary` 64 px: logo (sementara: raster berlabel "logo sementara (raster)"), nama koperasi, chip MODE PERAGAAN (`primary-raised`), tanggal dan jam WIB.

Pemetaan Tailwind (usulan untuk Agent 2): token warna menjadi variabel CSS shadcn (`--primary`, `--muted-foreground`, …) ditambah kelas kustom `bg-alert-yellow`, `text-alert-yellow-text`, `bg-alert-red`, `bg-sim`, `text-sim-foreground`, `bg-peat-near`, `bg-chart-past`, `bg-earth`. Radius `rounded-sm/md/lg/xl` = 6/10/14/16. Ukuran huruf sebagai `text-display`, `text-metric`, `text-metric-sm`, `text-title`, `text-heading`, `text-body-lg`, `text-body`, `text-label`, `text-badge`.

## Do's and Don'ts

- **Do** susun dari HP 360 px dulu: satu tugas per layar, rincian dilipat, tab bawah sesuai peran (pengurus, ICS, petugas). Proyektor memakai isi yang sama, 2 kolom, diperbesar ±1,4×.
- **Do** buka setiap layar dengan tindakan yang harus dilakukan; angka selalu disertai batasnya. Tulis "batas", bukan "ambang".
- **Do** tulis tingkat dengan kata dan bentuk (KUNING + segitiga, MERAH + segi delapan) agar terbaca tanpa warna dan saat dicetak hitam-putih.
- **Do** tampilkan data persis dari kontrak; satu desimal; waktu WIB.
- **Don't** memakai Kuning/Merah untuk info, offline, simulasi, zona gambut, grafik, atau penanda di atas batas.
- **Don't** memakai latar Kuning/Merah penuh untuk baris atau kartu.
- **Don't** menulis teks isi di bawah 15 px di HP (keterangan 14, lencana 13), atau di bawah 18 px di proyektor.
- **Don't** menulis klaim manfaat ("hasil naik X%").
- **Don't** memakai logo raster sebagai aset akhir; ganti dengan SVG resmi (butir 13).
