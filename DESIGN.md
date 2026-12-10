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

<!-- impeccable:design-map -->
Name: Tarupala
Colors: primary #084125, primary-foreground #FFFFFF, primary-raised #1D5C3D, primary-muted-foreground #D3E6DA, chart-past #5F8A72, earth #7A5A3A, background #F7F7F7, card #FFFFFF, foreground #1B2420, muted #F2F4F3, muted-foreground #4A5560 (+14 more in the frontmatter)
Fonts: Plus Jakarta Sans (display, metric, metric-sm, message-lg, title, title-mobile, heading, body-lg, body, label, badge)
Spacing: 1 4px, 2 8px, 3 12px, 4 16px, 5 20px, 6 24px, 8 32px, 12 48px
Radius: sm 6px, md 10px, lg 14px, xl 16px
Don't:
- Don't memakai Kuning/Merah untuk info, offline, simulasi, zona gambut, grafik, atau penanda di atas batas.
- Don't memakai latar Kuning/Merah penuh untuk baris atau kartu.
- Don't menulis teks isi di bawah 15 px di HP (keterangan 14, lencana 13), atau di bawah 18 px di proyektor.
- Don't menulis klaim manfaat ("hasil naik X%").
- Don't memakai logo raster sebagai aset akhir; ganti dengan SVG resmi (butir 13).
Do:
- Do susun dari HP 360 px dulu: satu tugas per layar, rincian dilipat, tab bawah sesuai peran (pengurus, ICS, petugas).
- Do buka setiap layar dengan tindakan yang harus dilakukan; angka selalu disertai batasnya.
- Do tulis tingkat dengan kata dan bentuk (KUNING + segitiga, MERAH + segi delapan) agar terbaca tanpa warna dan saat dicetak hitam-putih.
- Do tampilkan data persis dari kontrak; satu desimal; waktu WIB.
Map: apps/web
Map: design/tarupala-tokens-v2.figcraft
Map: design/exports/v2/
Map: CLAUDE.md
Map: docs/04-aturan-peringatan.md
Map: design/mobile-v3.figcraft
Map: design/exports/v3/
Map: design/NOTES.md
Full: .impeccable/design-full.md (read a section when you need its detail)
