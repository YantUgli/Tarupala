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

<!-- impeccable:design-map -->
Name: Tarupala
Colors: primary #1F4D3A, primary-foreground #FFFFFF, primary-raised #2E6A4E, accent-sprout #8DBF5A (K44: hanya di atas primary, logo, motif), earth #7A5A3A, background #F3EDE2, card #FFFFFF, foreground #1B2420, muted-foreground #5C574E, chart-mid #3E7A57, module-rain #2F6FA8, alert-yellow #FFD54A, alert-red #B3261E (+17 more in the frontmatter)
Fonts: Plus Jakarta Sans (display, metric, metric-sm, message-lg, title, title-mobile, heading, body-lg, body, label, badge; Mode panggung: stage-*)
Spacing: 1 4px, 2 8px, 3 12px, 4 16px, 5 20px, 6 24px, 8 32px, 12 48px
Radius: sm 6px, md 10px, lg 14px, xl 16px
Contrast: dihitung dengan `python3 design/tools/contrast.py` (WCAG 2.x); semua pasangan teks/grafis wajib lolos
Don't:
- Don't memakai Kuning/Merah untuk info, offline, simulasi, zona gambut, grafik, atau penanda di atas batas.
- Don't memakai latar Kuning/Merah penuh untuk baris atau kartu. Lencana status (Kuning/Merah) hanya di kartu putih: tidak di latar krem, tidak di kepala hijau (D05).
- Don't menaruh lencana status (Kuning, Merah, SIMULASI, DI ATAS BATAS, BARU) di kepala; chip PERAGAAN adalah chip mode, bukan lencana status (D07).
- Don't menulis teks berwarna modul (chart-mid, module-rain, earth/module-peat) di latar krem; teks warna modul hanya di kartu putih (D05). Batang grafik dan ikon tetap boleh di krem.
- Don't memakai hijau pucuk #8DBF5A di krem/putih, di grafik, atau sebagai status (K44); `#629320` tidak dipakai sama sekali.
- Don't memakai `module-rain` untuk tautan (tautan = primary bergaris bawah).
- Don't menulis teks isi di bawah 15 px di HP (keterangan 14, lencana 13), atau di bawah 18 px di Mode panggung.
- Don't memakai bobot 800 selain untuk angka besar ≥36 px (K44).
- Don't menulis klaim manfaat ("hasil naik X%").
- Don't memakai logo raster sebagai aset akhir; ganti dengan SVG resmi (butir 13).
Do:
- Do susun dari HP 360 px dulu: satu tugas per layar, rincian dilipat, tab bawah sesuai peran (pengurus, ICS, petugas).
- Do di layar lebar (≥1024 px) pakai isi dan fungsi yang sama, disusun ulang: tampilkan langsung apa yang di HP dilipat (K43).
- Do Mode panggung (proyektor, P1): token `stage-*` = dasar ×1,25, minimum 18 px, judul/angka/lencana ≥30 px kecuali chip mode PERAGAAN 23/700 (`stage-body-lg`); label simulasi di bawah batang grafik panggung 18/700 ditambah satu lencana SIMULASI 30 di kepala zona; Beranda tanpa gulir (D07).
- Do latar halaman krem, kartu putih; lencana status dan teks warna modul selalu di kartu putih. Kepala (termasuk Mode panggung) memuat logo, nama koperasi, "Diperbarui", chip PERAGAAN, dan boleh memuat kontrol (tombol "Akun" di HP, L-U2); di Mode panggung kontrol disembunyikan (D07).
- Do buka setiap layar dengan tindakan yang harus dilakukan; angka selalu disertai batasnya.
- Do tulis tingkat dengan kata dan bentuk (KUNING + segitiga, MERAH + segi delapan) agar terbaca tanpa warna dan saat dicetak hitam-putih.
- Do tampilkan data persis dari kontrak; satu desimal; waktu WIB.
Map: apps/web
Map: design/tarupala-tokens-v3.figcraft
Map: design/exports/v4/tokens.png
Map: design/tools/contrast.py
Map: design/D04-peta-layar.md
Map: CLAUDE.md
Map: docs/04-aturan-peringatan.md
Map: design/mobile-v3.figcraft
Map: design/exports/v3/
Map: design/NOTES.md
Full: .impeccable/design-full.md (read a section when you need its detail)
