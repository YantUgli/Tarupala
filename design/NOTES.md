# D01 — Catatan desain: token + 3 layar kunci

**Status:** usulan, belum keputusan. Semua warna dan tata letak menunggu persetujuan Bryant.
**Tanggal:** 9 Des 2026 · **Alat:** FigCraft (MCP `figcraft`, backend headless) · **Font:** Plus Jakarta Sans (terpasang, tidak perlu pengganti)

## Berkas

| Berkas | Isi | PNG (skala 2) |
|---|---|---|
| `tarupala-tokens.figcraft` | Halaman `Token`: palet A, palet B, status, simulasi + gambut, uji T6, skala huruf. Warna juga disimpan sebagai *paint style* (`A/…`, `B/…`, `status/…`, `neutral/…`, `peat/…`, `text/primary`) | `exports/tarupala-tokens.png` |
| `dasbor.figcraft` | Layar 1, dasbor ringkasan 1366×768 (`OverviewDemo`). Komponen lencana di samping kanan bingkai: `Status=Kuning/Merah/Simulasi/Fisik/Di atas ambang` | `exports/dasbor.png` |
| `sensus.figcraft` | Layar 2, formulir sensus 360×780 (`CensusSurveyCreate`, nilai `CensusSurveyDemo`) + varian `State=Tersimpan di HP`. Komponen `Field` (properti teks `Label`, `Value`) | `exports/sensus.png`, `exports/sensus-tersimpan-di-hp.png` |
| `peringatan.figcraft` | Layar 3, rincian peringatan + tutup 1366×768 (`AlertDetailCatchYellow`) | `exports/peringatan.png` |

## Perintah FigCraft yang dipakai (untuk tiket berikutnya)

- Cek alat: `agent_folders` (baca/tulis hanya `design/`), `list_commands {brief:true}` (716 perintah).
- Membuat: `create_node` dengan `children` bertingkat (satu panggilan = satu kartu utuh), `batch` dengan `as` + `$ref`/`field` untuk merangkai langkah.
- Menyunting: `node.set` (fill, strokes, `dashes`, `pointCount`, `sizingH/V`, `wrap`), `text.set {ids, characters}`, `node.reorder {id, index}` (bukan `ids`), `edit.duplicate {ids, map:true}` lalu pakai `map/<id lama>` untuk menyunting salinan.
- Komponen: `node.create type:component`, `instance.create {component, parent}`, `component.addProperty {id, name, type:text, layer}`, `instance.setProperties {ids, properties:{Label, Value}}`.
- Lain-lain: `style.create {type:paint, name, from}`, `page.rename`, `file.new`, `text.fonts {query}`, `design.audit {scope:"page"}`, `screenshot`, `export {ids, scale:2, path}`, `save_file`.
- Catatan: `icons.*` tidak diizinkan (pustaka ikon belum terpasang, `allowed:false`). Ikon segitiga/segi delapan digambar dengan `polygon` (3 dan 8 sisi). Satu langkah gagal di `batch` membatalkan seluruh batch.

## Token yang diusulkan

Rasio kontras WCAG 2.x dihitung dari nilai hex (rumus luminans relatif sRGB). AA teks biasa ≥ 4,5:1; teks besar/grafis ≥ 3:1.

### Palet merek A — mengikuti warna terukur logo (dipakai di 3 layar)

| Token | Hex | Peran | Kontras penting |
|---|---|---|---|
| `brand.primary` | `#084125` | Bilah atas, tombol utama, judul | putih di atasnya 11,71 · di atas latar `#F7F7F7` 10,93 |
| `brand.accent` (pengganti) | `#2F7D4F` | Hijau muda: aksen, ikon, grafik merek | putih di atasnya 5,04 · di atas latar A 4,70 |
| ~~hijau muda logo~~ | ~~`#629320`~~ | **Jangan dipakai** (T6, hue 86°) | di atas putih 3,68 |
| `brand.earth` | `#7A5A3A` | Cokelat tanah, modul Gambut | di atas latar A 5,85 · di atas putih 6,27 |
| `bg.canvas` | `#F7F7F7` | Latar halaman | teks utama 14,85 |

### Palet merek B — usulan brief

| Token | Hex | Peran | Kontras penting |
|---|---|---|---|
| `brand.primary` | `#1F4D3A` | Sama seperti A | putih di atasnya 9,63 · di atas krem 8,26 |
| `brand.accent` (pengganti) | `#4E9A6B` | Hanya grafis/ikon (bukan teks) | di atas putih 3,41 · di atas krem 2,93 (gagal untuk teks) |
| ~~hijau muda brief~~ | ~~`#8DBF5A`~~ | **Jangan dipakai** (T6, hue 90°) | di atas putih 2,16 |
| `brand.earth` | `#7A5A3A` | Sama seperti A | di atas krem 5,38 |
| `bg.canvas` | `#F3EDE2` | Latar krem | teks utama 13,66 |

### Netral (berlaku untuk A dan B)

| Token | Hex | Peran | Kontras |
|---|---|---|---|
| `text.primary` | `#1B2420` | Teks utama | di atas putih 15,91 |
| `text.secondary` / `neutral.status` | `#4A5560` | Teks sekunder; pemberitahuan (`info`), offline, penanda `above_threshold` | di atas putih 7,61 · putih di atasnya 7,61 · di atas `#F6F3EC` 6,87 |
| `surface` | `#FFFFFF` | Kartu | — |
| `border` | `#E3DCCF` | Garis kartu (dekoratif) | 1,36 (bukan untuk informasi) |
| `field.border` | `#6B757E` | Garis kolom isian | di atas putih 4,70 (lolos 3:1 untuk batas komponen) |
| `neutral.sim` | `#E6E9EC` isi + garis putus `#4A5560` | Lencana "SIMULASI" dan kartu simulasi bergaris putus-putus | teks `#2B333B` 10,51 |
| `neutral.surface-2` | `#F2F4F5` | Blok bandingkan angka, panel tindakan | — |

### Status peringatan (hanya `level: yellow/red`)

| Token | Hex | Peran | Kontras |
|---|---|---|---|
| `status.yellow` | `#FFD54A` | Isi lencana KUNING | teks `#3B2F00` 9,34 |
| `status.yellow-soft` | `#FFF4CC` | Latar baris peringatan Kuning | teks `#5B4A00` 7,86 · teks utama 14,44 |
| `status.red` | `#B3261E` | Isi lencana MERAH | putih 6,54 |
| `status.red-soft` | `#FDECEA` | Latar baris peringatan Merah | teks `#8C1D18` 7,97 · teks utama 13,91 |

Catatan: `#FFD54A` di atas latar A (`#F7F7F7`) hanya 1,32:1, jadi Kuning **tidak pernah** dipakai sebagai warna teks atau garis tipis; selalu sebagai isi lencana dengan teks gelap.

### Zona gambut (`peat.zone`, bukan peringatan)

| Token | Hex | Label | Kontras |
|---|---|---|---|
| `peat.safe` | `#E8F1EA` | Aman | teks `#1F4D3A` 8,35 |
| `peat.near_limit` | `#F1E8DD` + garis `#7A5A3A` | Mendekati batas | teks `#5A4127` 7,80 |
| `peat.over_limit` | `#4A3320` | Melewati batas | putih 11,76 |

### Tipografi (Plus Jakarta Sans)

| Peran | Proyektor 1366×768 | HP 360 px |
|---|---|---|
| Angka utama | 72–80 / ExtraBold | — |
| Angka kartu | 48–56 / ExtraBold | input 22 / Bold |
| Judul | 28 / Bold | 22–24 / Bold |
| Subjudul | 22 / Bold | label 16 / SemiBold |
| Isi | 18 / Medium (batas bawah untuk 5–8 m) | 15–16 / Regular |
| Keterangan kecil | 14–15 (hanya teks pendukung) | 13–14 |
| Ukuran sentuh | — | kolom 56 px, tombol utama 60 px, minimum 48 px |

## Keputusan desain dan alasannya

1. **Hijau muda digeser dari hue 86–90° ke 143–145°** (`#2F7D4F` untuk A, `#4E9A6B` untuk B). Hijau muda logo dan brief jaraknya hanya ±40° dari Kuning (`#FFD54A`, hue 47°), dan di proyektor yang pudar ketiganya terbaca sebagai satu keluarga. Setelah digeser, jaraknya ±100°. Lihat panel "Uji T6" di halaman Token.
2. **Layar memakai palet A.** A lebih setia pada logo dan kontrasnya lebih tinggi (latar `#F7F7F7` netral membuat lencana Kuning paling menonjol). Palet B tetap ada sebagai pilihan (pertanyaan 1).
3. **Kuning/Merah tidak pernah berdiri sendiri.** Lencana selalu memuat kata (KUNING/MERAH) dan bentuk (segitiga/segi delapan), sehingga tetap terbaca tanpa warna, di cetak hitam-putih, dan oleh penderita buta warna.
4. **Penanda `above_threshold` di kartu S1 netral** (`#4A5560`, "▲ DI ATAS AMBANG"), sesuai 04 §8a dan prinsip 6. Warna Kuning dipakai hanya di kartu ringkasan tangkapan karena memang ada peringatan `catch_yellow` terbuka.
5. **Simulasi dibedakan dua kali:** lencana "SIMULASI" dan kartu bergaris putus-putus dengan latar sedikit abu. S1 diberi lencana "SENSOR FISIK" agar perbedaannya terlihat dari jauh. Peringatan yang `involves_simulated` juga diberi lencana SIMULASI (dasbor dan rincian).
6. **Zona gambut memakai skala cokelat, bukan Kuning/Merah.** Zona adalah status bacaan, bukan peringatan; peringatan `peat_water_low` tetap tampil Kuning/Merah di daftar peringatan. Kartu G1 diberi skala 0–50 cm dengan garis batas 40 cm.
7. **Angka besar = data, teks sekunder = keterangan.** Rata-rata 80 px, angka kartu 48–56 px, isi minimal 18 px agar terbaca dari 5–8 m.
8. **Sensus di HP:** dua kolom untuk pasangan angka (pokok diamati/terserang, pelepah diamati/rusak) agar seluruh formulir dan tombol kirim muat dalam satu layar 780 px tanpa gulir. Tombol kirim menempel di bawah (mudah dijangkau ibu jari). Pokok terserang/ha ditampilkan otomatis dengan gaya netral (tanpa warna status). Varian "Tersimpan di HP, akan dikirim" memakai banner netral dan tombol sekunder "Coba kirim sekarang".
9. **Rincian peringatan:** angka saat dibuat (`evidence`) dan terakhir (`latest_evidence`) bersebelahan, jumlah pemicu di baris meta, pesan yang terkirim apa adanya (`rendered_text`), kolom catatan diberi label "(wajib)" dan kalimat "Tanpa catatan, peringatan tidak bisa ditutup.", serta opsi "Catat juga sebagai tindakan" (contoh nilai dari `ResolveAlertRequest`).
10. **Bilah atas memuat "MODE PERAGAAN"** (`demo_mode: true`) dengan gaya netral.

## Pemeriksaan terhadap aturan D01

- Kuning/Merah hanya muncul pada lencana dan baris peringatan `yellow`/`red`, dan pada swatch status di halaman Token. Penanda di atas ambang, offline, info, simulasi, mode peragaan, dan zona gambut memakai netral/cokelat.
- S2–S4 berlabel "SIMULASI" di dasbor dan rincian peringatan.
- Angka sama dengan kontrak: 10,3 (judul/pesan) dan 10,25 (`evidence.avg_per_trap`), ambang 10, S1 13 · S2 9 · S3 10 · S4 9, H1 1,0 mm hari ini / 3,4 mm minggu ini, G1 37 cm `near_limit`, peringatan 1 Merah + 2 Kuning dengan judul persis, sensus 136 / 6 / 1 ha / 0 / 0. Waktu dikonversi dari UTC ke WIB (02:12Z → 09.12, 02:14Z → 09.14, 02:20Z → 09.20).
- `design.audit` di dasbor: satu temuan berat (lencana SIMULASI terpotong) sudah diperbaiki. Sisanya temuan gaya (jarak tidak kelipatan 4, ketebalan judul 800) yang sengaja dibiarkan untuk eksplorasi; tidak ada temuan kontras.

## Pertanyaan terbuka untuk Bryant

1. **Palet A atau B?** A (hijau tua logo `#084125`, latar `#F7F7F7`) dipakai di semua layar. B (`#1F4D3A`, krem `#F3EDE2`) lebih hangat, tetapi aksennya lemah untuk teks.
2. **Nilai hijau muda pengganti:** setuju `#2F7D4F` (A, lolos AA untuk teks putih) atau `#4E9A6B` (B, hanya grafis)? Bila logo vektor (butir 13) dibuat ulang, apakah dua pelepah tengah ikut memakai nilai baru?
3. **Pembulatan rata-rata:** judul dan pesan menulis 10,3, sedangkan `evidence.avg_per_trap` = 10,25. Desain menampilkan 10,3 di dasbor dan 10,25 di rincian. Perlu satu aturan tampilan (mis. selalu satu desimal)?
4. **Warna zona gambut:** setuju zona memakai skala cokelat netral (bukan Kuning/Merah), karena peringatannya sudah tampil terpisah?
5. **Pratinjau WhatsApp di proyektor:** teks 14 px masih kecil dari 8 m. Perlu mode "perbesar pesan" saat peragaan, atau cukup dibacakan?
6. **Saluran `preview`:** label "pratinjau (tidak lewat WhatsApp)" sudah cukup jelas untuk penonton?
7. **Varian luring sensus (P1):** perlu juga layar "terkirim" dan daftar antrean, atau cukup banner ini?
