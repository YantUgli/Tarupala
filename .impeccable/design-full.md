---
name: Tarupala
description: Token palet B (K44), disetujui 10 Des 2026; nilai grafik dan Hujan sementara sampai gladi
colors:
  primary: "#1F4D3A"
  primary-foreground: "#FFFFFF"
  primary-raised: "#2E6A4E"
  primary-muted-foreground: "#D3E6DA"
  primary-subtle: "#E3EDE6"
  accent-sprout: "#8DBF5A" # K44: hanya di atas primary, di logo, dan di motif; tidak di krem/putih, grafik, atau status
  earth: "#7A5A3A"
  background: "#F3EDE2"
  card: "#FFFFFF"
  foreground: "#1B2420"
  muted: "#F7F3EC"
  muted-foreground: "#5C574E"
  placeholder: "#6B655B"
  border: "#DDD3C3"
  input: "#7A7266"
  sim: "#E3E7EA"
  sim-foreground: "#2B333B"
  chart-mid: "#3E7A57"
  module-rain: "#2F6FA8"
  module-peat: "#7A5A3A"
  alert-yellow: "#FFD54A"
  alert-yellow-foreground: "#3B2F00"
  alert-yellow-text: "#5C4A00"
  alert-red: "#B3261E"
  alert-red-foreground: "#FFFFFF"
  peat-near: "#EFE4D4"
  peat-near-foreground: "#5A4127"
  peat-track: "#E8DECF"
  scrim: "#0B1F15"
  stage-background-fallback: "#F7F7F7"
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
    fontWeight: 700
    letterSpacing: "0.04em"
  stage-display:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "80px"
    fontWeight: 800
    lineHeight: 1
  stage-metric:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "60px"
    fontWeight: 800
    lineHeight: 1.15
  stage-metric-sm:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "45px"
    fontWeight: 800
    lineHeight: 1.1
  stage-message-lg:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "40px"
    fontWeight: 500
    lineHeight: 1.42
  stage-title:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "35px"
    fontWeight: 700
  stage-heading:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "30px"
    fontWeight: 700
  stage-alert-title:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "30px"
    fontWeight: 700
    lineHeight: 1.2
  stage-body-lg:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "23px"
    fontWeight: 700
    lineHeight: 1.3
  stage-body:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "20px"
    fontWeight: 500
    lineHeight: 1.45
  stage-label:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "18px"
    fontWeight: 600
  stage-badge:
    fontFamily: "Plus Jakarta Sans, system-ui, sans-serif"
    fontSize: "30px"
    fontWeight: 700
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

# Tarupala — sistem tampilan (palet B, D05)

Status: **token palet B disetujui (K44, 10 Des 2026)**; `chart-mid`, `module-rain`, dan bobot 700/800 sementara sampai gladi teknis 1 di proyektor. Sumber kebenaran tampilan tetap kode di `apps/web` (K42). Berkas acuan: `design/tarupala-tokens-v3.figcraft` (halaman Token palet B), PNG `design/exports/v4/tokens.png`, rasio kontras dari `python3 design/tools/contrast.py`. Komponen dan layar v2/v3 (`tarupala-tokens-v2.figcraft`, `mobile-v3.figcraft`) masih memakai palet A; bentuknya tetap berlaku, warnanya ikut tabel di bawah. Bila berkas ini bertentangan dengan `CLAUDE.md`, `docs/04-aturan-peringatan.md` §1 prinsip 6 atau §8a, dokumen proyek yang menang.

## Overview

Tarupala adalah alat kerja (mode Operate) dengan dua tempat pakai yang sangat berbeda: **proyektor kelas 1366×768 dibaca dari 5–8 m** dan **HP murah 360 px di kebun**. Karakter visualnya "pendamping kebun yang tercatat": hijau daun `#1F4D3A` sebagai bingkai (header, tombol, angka minggu berjalan), latar krem hangat dengan kartu putih, angka besar, dan tata letak yang tenang. Warna Kuning dan Merah langka dan bermakna: bila terlihat, ada peringatan yang harus ditindaklanjuti.

Setiap peringatan tampil sebagai **satu kartu: tingkat + judul pendek + satu kalimat tindakan**, mis. `KUNING · Kumbang banyak tertangkap → Cek pucuk tanaman dekat S1`. Angka dan batasnya (`10,3 ekor per perangkap, batas 10`) ada di layar rincian (D03).

## Colors

Strategi warna: Restrained, palet B brandsheet (K44). Satu warna merek (`primary`), latar krem dengan kartu putih, netral sedikit hangat, cokelat tanah untuk modul Gambut, hijau tengah untuk grafik, dan status peringatan di atasnya. Rasio di tabel adalah keluaran `design/tools/contrast.py` (WCAG 2.x). AA: teks ≥4,5; teks besar (≥24 px, atau ≥18,66 px tebal) dan grafis ≥3.

| Token (CSS var shadcn) | Hex | Peran | Kontras WCAG |
|---|---|---|---|
| `primary` | `#1F4D3A` | Header, navigasi aktif, tombol utama, judul, batang minggu berjalan | putih 9,63 · di krem 8,26 · di putih 9,63 |
| `primary-foreground` | `#FFFFFF` | Teks di atas `primary` | 9,63 |
| `primary-raised` | `#2E6A4E` | Chip MODE PERAGAAN di header, kalimat tindakan + panah | putih di atasnya 6,39 · di putih 6,39 · di krem 5,48 |
| `primary-muted-foreground` | `#D3E6DA` | Teks sekunder di atas `primary` | 7,38 |
| `primary-subtle` | `#E3EDE6` | Pil tab aktif, blok "Yang harus dilakukan", ubin ikon (D03) | `primary` di atasnya 8,03 |
| `accent-sprout` | `#8DBF5A` | **K44: hanya di atas `primary`, di logo, dan di motif** (pucuk logo, titik pola sentinel, lengkung pelindung, teks besar di kepala/sampul) | di primary 4,46 (teks besar/grafis saja) · di krem 1,85 dan putih 2,16: dilarang |
| `earth` / `module-peat` | `#7A5A3A` | Aksen modul Gambut, isi skala gambut, garis chip zona, teks modul Gambut (hanya di kartu putih) | di putih 6,27 · putih di atasnya 6,27 · grafis di krem 5,38 |
| `background` | `#F3EDE2` | Latar halaman (krem tanah) | `foreground` 13,66 · `muted-foreground` 6,15 |
| `card` | `#FFFFFF` | Kartu, panel, baris, lembar rekap; tempat semua lencana status | `foreground` 15,91 · di krem 1,17 (dibantu `border`) |
| `foreground` | `#1B2420` | Teks utama, angka, garis batas grafik | di putih 15,91 · di krem 13,66 |
| `muted` | `#F7F3EC` | Blok banding angka di dalam kartu | `foreground` 14,39 · `muted-foreground` 6,48 |
| `muted-foreground` | `#5C574E` | Teks sekunder, label, pemberitahuan `info`, offline, penanda `above_threshold` | di putih 7,17 · di krem 6,15 |
| `placeholder` | `#6B655B` | Placeholder isian | di putih 5,77 |
| `border` | `#DDD3C3` | Garis panel/pemisah (dekoratif) | di putih 1,48, tidak membawa informasi |
| `input` | `#7A7266` | Garis kolom isian, kotak centang | di putih 4,74 (batas komponen ≥3) |
| `sim` / `sim-foreground` | `#E3E7EA` / `#2B333B` | Lencana SIMULASI, banner "tersimpan di HP", hasil otomatis. Abu dingin, sengaja beda dari krem | 10,30 · `sim-foreground` di putih 12,81 |
| `chart-mid` | `#3E7A57` | Batang minggu-minggu lalu, ubin modul Kumbang. Menggantikan `chart-past` (K44, **sementara** sampai gladi) | di putih 5,09 · putih di atasnya 5,09 · grafis di krem 4,37 (teks di krem dilarang) |
| `module-rain` | `#2F6FA8` | Ubin ikon dan judul bagian Hujan (teks hanya di kartu putih), batang hujan harian (P1). Bukan tautan (K44, **sementara**) | di putih 5,30 · putih di atasnya 5,30 · grafis di krem 4,55 |
| `alert-yellow` / `-foreground` | `#FFD54A` / `#3B2F00` | Lencana dan penanda baris Kuning | 9,34 · tepi di putih 1,41 (arti dibawa kata + segitiga) |
| `alert-yellow-text` | `#5C4A00` | Kata "KUNING" di baris putih | 8,63 |
| `alert-red` / `-foreground` | `#B3261E` / `#FFFFFF` | Lencana, penanda baris, kata "MERAH" | 6,54 · di putih 6,54 · kata MERAH di krem 5,61 |
| `peat-near` / `-foreground` | `#EFE4D4` / `#5A4127` | Chip zona "Mendekati batas" (garis `earth` 1,5 px) | 7,53 |
| `peat-track` | `#E8DECF` | Lintasan skala gambut 0–50 cm | isi `earth` 4,71 |
| `scrim` | `#0B1F15` @72% | Tirai di belakang modal | — |
| `stage-background-fallback` | `#F7F7F7` | Latar cadangan Mode panggung, hanya bila krem tampak kuning di proyektor saat gladi (BK-6) | `foreground` 14,85 · `chart-mid` 4,75 |

Aturan:

1. `alert-yellow` dan `alert-red` **hanya** untuk `level: yellow/red` (lencana, penanda tepi kiri baris peringatan, lencana riwayat di grafik). Pemberitahuan `info`, offline, simulasi, penanda `above_threshold`, zona gambut, dan mode peragaan memakai `sim`, `muted-foreground`, `earth`, atau `primary-raised`.
2. `alert-yellow` tidak pernah menjadi warna teks atau garis tipis (1,41 di atas putih) dan tidak pernah diletakkan langsung di latar krem (1,21). Lencana status (Kuning dan Merah) selalu di kartu putih; tidak di krem dan tidak di kepala hijau (D05, keputusan Bryant: Merah di `primary` hanya 1,47). Untuk kata "KUNING" di latar putih pakai `alert-yellow-text`.
3. Hijau pucuk `#8DBF5A` hanya di atas hijau tua (`primary`), di logo, dan di motif (K44); tidak di krem/putih, grafik, atau penanda status. Di area data, peran "hijau kedua" diisi `chart-mid`. Hijau muda logo raster `#629320` tidak dipakai sama sekali. (Menggantikan larangan D01/D02 "`#629320` dan `#8DBF5A` tidak dipakai di UI"; jarak hue pucuk–Kuning tetap 44°, karena itu keduanya tidak boleh berdampingan.)
4. **Teks berwarna modul hanya di kartu putih** (D05, keputusan Bryant): `chart-mid` (Kumbang), `module-rain` (Hujan), `earth`/`module-peat` (Gambut). Di krem warna modul hanya untuk grafis (batang, ikon). Alasan: `chart-mid` 4,37 dan `module-rain` 4,55 di krem gagal atau tipis untuk teks; di putih 5,09 dan 5,30.
5. SIMULASI (`sim`, 1,24 di putih) dan chip zona gambut (`peat-near`, 1,26) hampir sama terangnya; keduanya dibedakan oleh kata di dalam chip, bukan warna (WCAG 1.4.1). Sudah cukup (D05).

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
| `badge` | 13/700, huruf kapital penuh, +4% | Lencana (batas bawah 12). Dari 800 ke 700: K44 membatasi 800 untuk angka besar ≥36 px |

Bobot (K44, sementara sampai gladi proyektor): judul 700; 800 **hanya** untuk angka besar ≥36 px (`display`, `metric`, `metric-sm`). Kapital penuh hanya untuk lencana (BK-9).

### Skala Mode panggung (K43, P1)

Dinyalakan manual (atribut `data-stage` di `<html>`, D04 §5c). Aturan: ukuran dasar ×1,25, dibulatkan; teks apa pun ≥18 px; judul, judul peringatan, angka, dan lencana ≥30 px. Pengecualian (D07): chip mode PERAGAAN di kepala 23/700 (`stage-body-lg`), karena itu chip mode, bukan lencana status; label "simulasi" di bawah batang grafik panggung berupa teks 18/700 (`stage-label` dengan bobot 700), ditambah satu lencana SIMULASI 30 di kepala zona. S1 di panggung tanpa lencana DI ATAS BATAS: penandanya batang yang melewati garis batas + angka + kalimat "Paling banyak S1: 13 ekor." Token `stage-*` di frontmatter.

| Token dasar | HP/desktop | Panggung | Catatan |
|---|---|---|---|
| `display` | 64/800 | `stage-display` 80/800 | |
| `metric` | 48/800 | `stage-metric` 60/800 | |
| `metric-sm` | 36/800 | `stage-metric-sm` 45/800 | |
| `message-lg` | 32/500 | `stage-message-lg` 40/500 | |
| `title` | 28/700 | `stage-title` 35/700 | |
| `title-mobile` | 24/700 | — | HP saja; panggung memakai `stage-title` |
| `heading` | 22/700 | `stage-heading` 30/700 | 27,5 dinaikkan ke minimum judul 30 |
| `body-lg` | 18/700 | `stage-body-lg` 23/700; judul baris peringatan `stage-alert-title` 30/700 | |
| `body` | 16/500 | `stage-body` 20/500 | |
| `label` | 14/600 | `stage-label` 18/600 | 17,5 dinaikkan ke minimum 18 |
| `badge` | 13/700 | `stage-badge` 30/700 | lencana ≥30; chip PERAGAAN memakai `stage-body-lg` 23/700 (D07) |

Warna, data, urutan, dan istilah tidak berubah di Mode panggung.

Angka: satu desimal di semua tempat (`10,3`, `1,0 mm`, `6,0 pokok/ha`), koma sebagai pemisah desimal. Satu-satunya pengecualian: blok **"Angka pemicu"** di rincian peringatan menampilkan nilai asli `evidence.avg_per_trap` (`10,25`) dengan label "nilai asli sistem, dua desimal".

## Layout

> **D03 (disetujui 10 Des 2026) menggantikan arah dasbor di bawah:** patokan tampilan adalah **HP 360 px**, satu tugas per layar, rincian dilipat, navigasi tab bawah (ikon + kata). **K43 (10 Des 2026):** isi dan fungsi sama di semua ukuran; layar lebar (≥1024 px) menyusun ulang dan menampilkan langsung apa yang di HP dilipat (panel pendukung, daftar–rincian, tabel). Proyektor 1366×768 memakai **Mode panggung** (skala di bagian Typography; D04 §5c). Teks tampilan memakai "batas", bukan "ambang". Acuan: `design/mobile-v3.figcraft`, `design/exports/v3/`, `design/NOTES.md` D03, `design/D04-peta-layar.md` §5. Butir v2 di bawah tetap berlaku untuk token, bukan untuk susunan layar.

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
- **Simulasi** — satu cara saja: lencana `badge-sim` "SIMULASI" di samping data titik S2–S4, di baris peringatan yang melibatkan simulasi, dan di bawah grafik ("S2–S4 ikut dihitung dalam rata-rata"). Tidak ada garis putus-putus atau arsiran. Pengecualian Mode panggung (D07): di bawah batang grafik panggung label "simulasi" berupa teks 18/700, ditambah satu lencana SIMULASI 30 di kepala zona.
- **Penanda di atas batas** — `badge-neutral` dengan chevron atas, "DI ATAS BATAS". Netral, karena bukan peringatan.
- **Grafik tangkapan mingguan** (D03b, tab Grafik pengurus/ICS) — batang rata-rata per perangkap, 9 minggu, `chart-mid` untuk minggu lalu dan `primary` untuk minggu berjalan, garis batas putus-putus `foreground` berlabel "batas 10". Label nilai hanya di puncak dan minggu ini; sumbu-x tiga tanggal ("19 Okt", "16 Nov", "Minggu ini"). Tanpa Kuning/Merah/hijau pucuk di grafik. Kedua hijau (5,09 vs 9,63 di putih, 1,89 di antaranya) dibedakan oleh label "Minggu ini", bukan warna saja. Lencana SIMULASI + kalimat "Minggu-minggu sebelumnya: data simulasi" bila riwayat dari perangkat simulasi. Ketuk batang untuk angkanya; sediakan tampilan tabel.
- **Skala gambut** — lintasan `peat-track` 14 px, isi `earth`, garis batas 40 cm 3 px `foreground` berlabel, chip zona `peat-near`. Lencana Kuning/Merah hanya muncul di judulnya bila ada peringatan `peat_water_low` terbuka.
- **Pesan terakhir** — cuplikan 2–3 baris `body` + meta (penerima · jam · saluran) + `button-secondary` "Perbesar pesan".
- **Modal "Perbesar pesan"** — lebar 1040 di 1366, teks `message-lg` 32 px di gelembung `#EEF3EF`, tombol "Tutup (Esc)". Untuk dibacakan/ditunjukkan saat peragaan.
- **Isian HP** — label `body` 16/600 di atas kotak 52 px, nilai 22/700, garis `input` 1,5 px. Pilihan blok memakai chevron. Hasil otomatis (pokok terserang/ha) di kotak `sim`, netral.
- **Banner tersimpan di HP** — latar `sim`, ikon HP bercentang, judul `body-lg` + kalimat penjelas; tombol bawah berubah menjadi `button-secondary` "Coba kirim sekarang".
- **Header** — `primary` 64 px: logo (sementara: raster berlabel "logo sementara (raster)"), nama koperasi, chip MODE PERAGAAN (`primary-raised`), tanggal dan jam WIB. **Tidak ada lencana status di header** (D05, D07): lencana Kuning, Merah, SIMULASI, DI ATAS BATAS, dan BARU tidak pernah di kepala. Kepala, termasuk kepala Mode panggung, memuat logo, nama koperasi, "Diperbarui", chip PERAGAAN (chip mode; di panggung 23/700), dan boleh memuat kontrol (tombol "Akun" di HP, L-U2). Di Mode panggung kontrol disembunyikan. Jumlah dan lencana peringatan ada di kartu putih di bawahnya.

Pemetaan Tailwind (usulan untuk Agent 2): token warna menjadi variabel CSS shadcn (`--primary`, `--muted-foreground`, …) ditambah kelas kustom `bg-alert-yellow`, `text-alert-yellow-text`, `bg-alert-red`, `bg-sim`, `text-sim-foreground`, `bg-peat-near`, `bg-chart-mid`, `bg-module-rain`, `bg-earth`, `bg-primary-subtle`. Hijau pucuk hanya sebagai `text-accent-sprout`/`fill-accent-sprout` di dalam elemen ber-`bg-primary` (logo, motif, sampul). Mode panggung: `[data-stage] .text-*` memakai ukuran `stage-*`. Radius `rounded-sm/md/lg/xl` = 6/10/14/16. Ukuran huruf sebagai `text-display`, `text-metric`, `text-metric-sm`, `text-title`, `text-heading`, `text-body-lg`, `text-body`, `text-label`, `text-badge`.

## Do's and Don'ts

- **Do** susun dari HP 360 px dulu: satu tugas per layar, rincian dilipat, tab bawah sesuai peran (pengurus, ICS, petugas).
- **Do** di layar lebar (≥1024 px) pakai isi dan fungsi yang sama, disusun ulang: tampilkan langsung apa yang di HP dilipat (K43). Proyektor memakai Mode panggung (`stage-*`: ×1,25, minimum 18 px, judul/angka/lencana ≥30 px kecuali chip mode PERAGAAN 23/700; label simulasi di bawah batang grafik panggung 18/700 + satu lencana SIMULASI 30 di kepala zona; Beranda tanpa gulir).
- **Do** latar halaman krem, kartu putih; lencana status dan teks warna modul selalu di kartu putih. Kepala memuat logo, nama koperasi, "Diperbarui", chip PERAGAAN, dan boleh memuat kontrol (tombol "Akun" di HP); di Mode panggung kontrol disembunyikan (D07).
- **Do** buka setiap layar dengan tindakan yang harus dilakukan; angka selalu disertai batasnya. Tulis "batas", bukan "ambang".
- **Do** tulis tingkat dengan kata dan bentuk (KUNING + segitiga, MERAH + segi delapan) agar terbaca tanpa warna dan saat dicetak hitam-putih.
- **Do** tampilkan data persis dari kontrak; satu desimal; waktu WIB.
- **Don't** memakai Kuning/Merah untuk info, offline, simulasi, zona gambut, grafik, atau penanda di atas batas.
- **Don't** memakai latar Kuning/Merah penuh untuk baris atau kartu.
- **Don't** memakai hijau pucuk `#8DBF5A` di krem/putih, di grafik, atau sebagai status; ia hanya di atas `primary`, di logo, dan di motif (K44).
- **Don't** menaruh lencana status (Kuning, Merah, SIMULASI, DI ATAS BATAS, BARU) di header, atau lencana Kuning/Merah di latar krem.
- **Don't** menulis teks warna modul (`chart-mid`, `module-rain`, `earth`) di krem, atau memakai `module-rain` untuk tautan.
- **Don't** memakai bobot 800 selain untuk angka besar ≥36 px (K44).
- **Don't** menulis teks isi di bawah 15 px di HP (keterangan 14, lencana 13), atau di bawah 18 px di Mode panggung.
- **Don't** menulis klaim manfaat ("hasil naik X%").
- **Don't** memakai logo raster sebagai aset akhir; ganti dengan SVG resmi (butir 13).
