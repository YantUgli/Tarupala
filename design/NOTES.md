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

---

# D02 — Iterasi desain dengan skill Impeccable

**Status:** usulan, belum keputusan. **Tanggal:** 9 Des 2026 · **Alat:** FigCraft (headless) + skill Impeccable (mode Operate) · **Sumber token:** `DESIGN.md` di akar repo · **Konteks produk:** `PRODUCT.md` di akar repo.

## Berkas

| Berkas | Isi | PNG (skala 2, `exports/v2/`) |
|---|---|---|
| `tarupala-tokens-v2.figcraft` | Halaman `Token` (palet, status, skala huruf, jarak, radius; nama token siap Tailwind/shadcn) + `Komponen` | `tarupala-tokens-v2.png` |
| `dasbor-v2-a.figcraft` | Dasbor arah A "Tenang–laporan" + halaman `Komponen` | `dasbor-v2-a.png` |
| `dasbor-v2-b.figcraft` | Dasbor arah B "Tegas–panggung" + halaman `Komponen` | `dasbor-v2-b.png` |
| `sensus-v2.figcraft` | Sensus 360×780 + varian "Tersimpan di HP, akan dikirim" + `Komponen` | `sensus-v2.png`, `sensus-v2-tersimpan-di-hp.png` |
| `peringatan-v2.figcraft` | Rincian peringatan 1366×768 + varian modal "Perbesar pesan" + `Komponen` | `peringatan-v2.png`, `peringatan-v2-modal-perbesar.png` |

Berkas D01 tidak diubah. Halaman `Komponen` berisi semua komponen utama (tidak ada lagi komponen di luar bingkai layar): `Lencana` (`Status=Kuning|Merah|Simulasi|Netral`, `Size=Kecil|Besar`), `Baris peringatan` (`Level=Merah|Kuning`, properti `Keterangan`, `Judul`, `Simulasi`), `Logo/Lockup header`, `Tombol` (`Jenis=Primer|Sekunder`, properti `Label`), `Kolom isian` (`Label`, `Nilai`), `Swatch`. Layar memakai instance-nya.

## Apa yang berubah dari D01 dan kenapa

| Masalah D01 | Perubahan D02 |
|---|---|
| 1. Tidak ada fokus utama | Pita status satu kalimat di atas: lencana KUNING besar + "rata-rata 10,3 ekor/perangkap (ambang 10) · cek S1 blok B3" (28 px). Di B, pita ini menjadi panggung hijau tua dengan angka 64 px |
| 2. Teks 9–11 px | Skala huruf baru: isi ≥16, label ≥13 (dipakai 14), lencana 13, angka utama 48–64. Audit FigCraft: 20 ukuran huruf → dirapikan ke 11 ukuran token |
| 3. Simulasi terlalu ramai | Satu cara: lencana abu "SIMULASI" (tanpa garis putus-putus). Muncul di S2–S4, baris peringatan yang `involves_simulated`, di samping rata-rata utama ("S2–S4 ikut dihitung"), dan di bawah grafik B |
| 4. Blok kuning/merah penuh | `Baris peringatan`: panel putih, penanda 52 px di tepi kiri berwarna status + ikon (segitiga/segi delapan), kata tingkat, keterangan. Merah di atas |
| 5. Ruang tidak seimbang, bilah gambut tipis | A: satu lembar laporan dengan bagian yang dipisah garis (grafik → sentinel → hujan dan gambut). Skala gambut 14 px dengan garis batas 40 cm dan chip zona |
| 6. Belum ada grafik mingguan | Grafik batang Minggu 49–51 (5,5 / 12,5 / 10,3), garis ambang 10 putus-putus berlabel, minggu berjalan hijau tua, Minggu 50 diberi lencana Kuning kecil "selesai 10 Des" |
| 7. Tidak terasa merek | Header hijau tua dengan logo (raster, berlabel "logo sementara (raster)"), bahasa kebun ("Cek dulu minggu ini", "Titik pantau", "Perlu ditindaklanjuti") |
| 8. Komponen tercecer | Semua komponen di halaman `Komponen` |

Keputusan lain:
- **Angka satu desimal** di semua tempat; `10,25` hanya di blok "Angka pemicu" rincian peringatan dengan label "nilai asli sistem, dua desimal".
- **Zona gambut** memakai cokelat/netral. Lencana Kuning muncul di judul G1 karena ada peringatan `peat_water_low` Kuning yang terbuka (sesuai arah tiket).
- **Penanda di atas ambang** S1: lencana netral bergaris dengan chevron (bukan segitiga, agar tidak mirip ikon Kuning).
- **S1 diberi kata "fisik"** pada kodenya, agar perbedaan fisik/simulasi tidak hanya tersirat dari tidak adanya lencana.
- **Pesan WhatsApp**: pratinjau 2–3 baris + tombol "Perbesar pesan"; modal menampilkan teks 32 px. Judulnya "Pesan peringatan", dengan keterangan "pratinjau, tidak lewat WhatsApp", supaya penonton tidak mengira pesan sudah masuk WA.
- **Hijau muda logo** tidak dipakai di UI. Batang minggu lalu memakai `chart-past` `#5F8A72` (grafis 3,91:1).
- **Sensus v2**: target sentuh 52–56 px, pilihan blok dengan chevron, "Hasil (otomatis) 6,0 per ha pokok terserang" netral, kalimat "Tanpa sinyal? Isian disimpan di HP dan dikirim nanti." di atas tombol. Varian tersimpan: banner netral + tombol sekunder "Coba kirim sekarang" + "Disimpan 09.14 · belum terkirim".
- **Rincian v2**: "Yang perlu dilakukan" paling atas, lalu angka pemicu (saat dibuat / terakhir / ambang), tangkapan per sentinel, pesan, dan formulir tutup ("Catatan (wajib)", "Catat juga sebagai tindakan").

## A vs B: kapan cocok

- **A "Tenang–laporan"**: pita status putih di bawah header, kiri satu lembar laporan, kanan daftar peringatan dan pesan. Terasa seperti dokumen resmi; cocok untuk rapat pengurus, ICS, dan nanti rekap ISPO. Kelemahan: dari 8 m, selain pita status, semua bagian berbobot mirip.
- **B "Tegas–panggung"**: header menyatu dengan panggung hijau tua (10,3 dan "S1 blok B3" 64 px, jumlah peringatan), lalu tiga kolom Perlu ditindaklanjuti → Tren → Titik pantau. Paling terbaca dari belakang kelas; cocok untuk peragaan. Kelemahan: tiga titik fokus di panggung, dan ruang kosong di bawah kolom kiri/tengah.
- **Saran:** B untuk peragaan kelas, A sebagai tampilan harian pengurus. Keduanya memakai token dan komponen yang sama, jadi Agent 2 bisa membangun satu dan menyisakan yang lain sebagai tata letak alternatif.

## Critique Impeccable (sebelum → sesudah)

Metode: Assessment A (rubrik beban kognitif + 10 heuristik Nielsen) dijalankan oleh **reviewer subagent terpisah** yang hanya membaca PNG, supaya penilaiannya tidak dipengaruhi pembuat desain. Assessment B (detektor `impeccable detect`) **tidak berlaku** karena layar ini berkas FigCraft, bukan HTML. Sebagai penggantinya dipakai `design.audit` FigCraft. Hasilnya: 20 ukuran huruf dirapikan ke 11, satu bingkai G1 yang memotong isi diperbaiki, dan 2 temuan kontras ternyata hanya pada komponen logo yang dipajang tanpa latar gelap di halaman Komponen (sekarang diberi latar). H3, H7, dan H9 diberi n/a karena render statis tanpa interaksi dan tanpa keadaan galat, jadi skor maksimal /28.

| | D01 | v2-A awal | v2-A akhir | v2-B awal | v2-B akhir |
|---|---|---|---|---|---|
| H1 Status sistem | 3 | 3 | 4 | 4 | 4 |
| H2 Cocok dunia nyata | 3 | 3 | 3 | 3 | 3 |
| H4 Konsistensi | 2 | 3 | 3 | 3 | 3 |
| H5 Pencegahan salah baca | 2 | 3 | 3 | 2 | 3 |
| H6 Mengenali, bukan mengingat | 2 | 3 | 3 | 3 | 3 |
| H8 Estetika dan minimalis | 2 | 3 | 3 | 3 | 3 |
| H10 Bantuan | 2 | 2 | 2 | 2 | 2 |
| **Total** | **16/28 (57%)** | 20/28 | **21/28 (75%)** | 20/28 | **21/28 (75%)** |
| Beban kognitif (butir gagal) | 3 | 1 | 1 | 1–2 | 1 |

Pemeriksaan tambahan (akhir):
- **Terbaca dari 8 m (screenshot 50%)**: pita status, angka, judul peringatan, dan meta peringatan (sudah 16 px) terbaca. Yang masih kecil: tanggal minggu di sumbu, "selesai 10 Des", subjudul pesan, catatan "logo sementara (raster)". Semuanya keterangan ≥13 px, sesuai batas tiket, tetapi tidak terbaca dari belakang.
- **Kuning/Merah**: hanya pada lencana dan penanda baris `yellow`/`red`, serta lencana riwayat Minggu 50. Tidak ada latar penuh. Zona gambut, di atas ambang, simulasi, dan mode peragaan netral.
- **Simulasi**: satu cara (lencana abu). Rata-rata 10,3 kini diberi "SIMULASI · S2–S4 ikut dihitung" (temuan P1 F10/F18).
- **Angka cocok kontrak**: semua cocok. Satu kesalahan ditemukan dan diperbaiki: penanda riwayat Minggu 50 semula "selesai 9 Des"; fixture menutupnya Kamis 10 Des 11.00 (`resolved_at` week −1 weekday 4).

Temuan P0/P1 yang diperbaiki: F10/F18 (rata-rata tanpa label simulasi), F19 ("Pesan terkirim" padahal saluran pratinjau → "Pesan peringatan … pratinjau, bukan lewat WhatsApp"), N1 (cuplikan pesan terpotong di "ambang 1…"). P2 yang diperbaiki: F15 ("Mg" → "Minggu"), F17, F21 sebagian, F26 ("S1 · fisik"), N3, N4, meta baris 14 → 16 px.

Temuan yang **sengaja tidak diubah** karena bertentangan dengan arah tiket: F11 (catatan "logo sementara (raster)" — tiket minta placeholder berlabel), F14/F25 (lencana Kuning di G1 — tiket: Kuning muncul sebagai lencana bila ada peringatan `peat_water_low` terbuka).

Sisa (P2/P3, belum dikerjakan): judul peringatan ketiga di B masih patah di "ekor/ perangkap"; B punya tiga titik fokus di panggung dan ruang kosong di bawah kolom kiri/tengah; A memuat grafik + sentinel + hujan/gambut dalam satu lembar (chunking); konteks "minggu 51" tidak ada di pita status A (ada di grafik).

## Pertanyaan terbuka untuk Bryant (D02)

1. **Arah dasbor:** B untuk peragaan dan A untuk tampilan harian, atau pilih satu saja untuk dibangun Agent 2?
2. **Pita status saat tidak ada peringatan:** teks netral apa yang dipakai (mis. "Tidak ada peringatan terbuka · rata-rata 6,2 ekor/perangkap (ambang 10)")? Belum didesain.
3. **Urutan pita vs daftar:** pita status menyorot Kuning tangkapan (sesuai tiket), padahal ada Merah sensus yang lebih berat. Apakah pita sebaiknya selalu menyorot tingkat tertinggi (Merah) saat ada?
4. **Catatan "logo sementara (raster)"** di header: tetap ditampilkan saat peragaan, atau cukup di berkas desain sampai logo SVG jadi?
5. **Lencana Kuning di G1**: dipertahankan (pengulangan dari daftar peringatan) atau zona gambut dibiarkan netral sepenuhnya?
6. **`10,25` vs `10,3`**: setuju aturan "satu desimal di semua tempat, dua desimal hanya di Angka pemicu"? Bila ya, mungkin perlu dicatat sebagai keputusan K baru di `docs/00`.
7. **Sidecar `.impeccable/design.json`** tidak dibuat karena tiket membatasi penulisan ke `design/`, `PRODUCT.md`, dan `DESIGN.md`. Perlu dibuat nanti?

---

# D03 — Revisi mobile-first (HP 360 px jadi patokan)

**Status:** usulan, belum keputusan. **Tanggal:** 9 Des 2026 · **Alat:** FigCraft (headless) + skill Impeccable (distill/adapt) · **Token:** tetap `DESIGN.md` (palet A), tidak ada warna baru kecuali `#DCEBE1` (pil tab aktif) dan `#E6EFE9` (latar "Yang harus dilakukan" dan ubin ikon).

**Alasan (dari Bryant):** layar v2 memuat terlalu banyak teks dan angka sekaligus, sedangkan pengguna (pengurus koperasi, ICS, petugas lapangan) banyak yang literasi digitalnya terbatas. Karena itu HP 360 px dijadikan patokan. Layar lebar (proyektor 1366×768) **memakai isi yang sama, disusun 2 kolom dan diperbesar 1,4×**, tanpa informasi tambahan (keputusan Bryant, 9 Des).

## Berkas

`design/mobile-v3.figcraft`: halaman `Layar HP` (9 bingkai) dan `Komponen` (komponen v2 + komponen baru). PNG skala 2 di `design/exports/v3/`.

| # | Bingkai | PNG |
|---|---|---|
| 1 | Beranda | `1-beranda.png` |
| 2 | Peringatan — rincian (`AlertDetailCatchYellow`) | `2-peringatan-rincian.png` |
| 3 | Peringatan — tutup | `3-peringatan-tutup.png` |
| 4 | Sensus langkah 1: pilih blok | `4-sensus-pilih-blok.png` |
| 5 | Sensus langkah 2: hitung pokok | `5-sensus-hitung-pokok.png` |
| 6 | Sensus langkah 4: periksa dan kirim | `6-sensus-periksa-kirim.png` |
| 7 | Sensus: tersimpan di HP | `7-sensus-tersimpan-di-hp.png` |
| 8 | Rekap bulanan (`MonthlyReportDemo`) | `8-rekap-bulanan.png` |
| 9 | Proyektor 1366×768: Beranda diperbesar | `9-proyektor-beranda.png` |

Komponen baru: `Bilah bawah` (`Aktif=Beranda|Peringatan|Sensus|Rekap`), `Kartu peringatan HP` (`Level=Merah|Kuning`, properti `Judul`, `Tindakan`, `Simulasi`), `Penghitung` (tombol − / angka / +, properti `Nilai`). Ikon digambar ulang dari path lucide (garis 2 px) karena pustaka ikon FigCraft tidak diizinkan; di kode pakai `lucide-react` (house, bell, clipboard-list, file-text, bug, cloud-rain, droplet, chevron-*, arrow-right, check, plus, minus, smartphone, download, x).

## Prinsip yang dipakai

1. **Satu layar, satu tugas.** Beranda = "apa yang perlu dicek"; rincian = "apa yang harus dilakukan"; sensus = satu pertanyaan per langkah.
2. **Masalah + tindakan, bukan angka mentah.** Tiap kartu peringatan hanya punya lencana, judul pendek (≤4 kata), dan satu kalimat tindakan dengan ikon panah.
3. **Rincian disembunyikan, bukan dihapus.** Angka per perangkap, angka saat dibuat/terakhir, jumlah pemicu, dan teks pesan WhatsApp tetap ada (04 §8a) di baris lipat "Angka per perangkap" dan "Pesan yang dikirim" pada layar rincian.
4. **Ketuk, bukan ketik.** Blok dipilih dengan 4 tombol besar (96 px); jumlah pokok memakai penghitung − / + 72 px (angkanya tetap bisa diketuk untuk mengetik); catatan penutupan punya pilihan cepat.
5. **Navigasi bawah dengan ikon + kata** (4 tab, terjangkau ibu jari). Tidak ada ikon tanpa label.
6. Aturan lama tetap: Kuning/Merah hanya pada lencana peringatan (kata + bentuk), SIMULASI pada data S2–S4 dan rata-rata yang ikut menghitungnya, zona gambut cokelat/netral, angka satu desimal.

## Apa yang dibuang atau dipindah dari v2

| v2 | v3 |
|---|---|
| Pita status besar + panggung angka + 3 kolom | Judul "3 hal perlu dicek" + 3 kartu (Merah di atas) |
| Grafik tangkapan 3 minggu di dasbor | Pindah ke layar Kumbang (ketuk baris "Kumbang"; **belum didesain**) dan rekap PDF |
| Daftar 4 sentinel di dasbor | Pindah ke rincian (baris lipat "Angka per perangkap") dan layar Kumbang |
| Pratinjau pesan WA + tombol "Perbesar pesan" | Baris lipat "Pesan yang dikirim" di rincian peringatan |
| "logo sementara (raster)", nama koperasi, tanggal-jam di header | Dihapus dari header HP; header hanya logo + "PERAGAAN" |
| Formulir sensus 9 kolom sekaligus | 4 langkah: blok → pokok diamati/terserang → luas & pelepah (boleh dilewati) → periksa |
| Angka "10,25" (nilai asli) | Tidak tampil di HP. Rincian menampilkan 10,3 + garis batas. Nilai dua desimal hanya di baris lipat |
| Rekap (belum ada di v2) | 3 angka (4 peringatan, 2 tindakan, 1 sensus), "1 dari 4 sudah ditutup", daftar yang belum ditutup, tombol "Unduh PDF untuk ISPO". Total tangkapan 113 dan hujan 58,6 mm hanya di PDF |

## Perubahan teks tampilan (perlu persetujuan)

Teks ini **hanya di tampilan**; judul dari API (`alert.title`) dan teks WhatsApp (`whatsapp/templates.py`) tidak diubah. Agent 2 butuh peta per `alert.type`:

| `type` | Judul pendek | Tindakan (diambil dari kalimat "Mohon …" di template) |
|---|---|---|
| `census_red` | Banyak pokok terserang | Kendalikan kumbang di blok {blok} |
| `peat_water_low` | Air gambut turun | Periksa sekat kanal dekat {titik} |
| `catch_yellow` | Kumbang banyak tertangkap | Cek pucuk tanaman dekat {top_point} |

Selain itu: "ambang" diganti "batas" di HP ("batas 10"), karena kata "batas" sudah dipakai untuk gambut dan lebih umum.

## Pemeriksaan

- **Angka cocok kontrak:** 3 peringatan terbuka (1 Merah, 2 Kuning; catch_yellow `involves_simulated`), 10,3 / batas 10, S1 13, H1 1,0 mm, G1 37 cm `near_limit`, dibuka 09.12 WIB (02:12Z), sensus B3 136 / 6 / 1 ha / pelepah 0–0 → 6,0 per ha, disimpan 09.14, rekap 4/1/3, 2 tindakan, 1 sensus. Blok B3–B6 dari `fixtures/demo/cooperative.json`.
- **Ukuran:** isi HP ≥15 px (keterangan 14 px, lencana 13 px), target sentuh ≥48 px (tombol utama 56, penghitung 72, tombol blok 96). Di proyektor (1,4×) teks terkecil 18 px dan judul kartu 28 px.
- **`design.audit`:** satu temuan berat (isi rincian terpotong) sudah diperbaiki dengan menampilkan bingkai penuh. Sisanya temuan gaya: radius 14 dan jarak 6/10/14 (memang token v2), ketebalan judul 700–800 (disengaja untuk keterbacaan), 17 ukuran huruf di halaman (termasuk ukuran hasil skala 1,4× di bingkai proyektor). Belum dirapikan.
- Critique Impeccable (subagent terpisah) **belum dijalankan** untuk v3.

## Keputusan Bryant (10 Des 2026)

| No. | Pertanyaan | Keputusan | Tindak lanjut |
|---|---|---|---|
| 1 | Peta judul pendek + tindakan per `alert.type` | **Setuju, sebagai teks tampilan di kode web.** `title` dari API dan template WhatsApp **tidak diubah**; kontrak tidak ditambah `action_text` | Agent 2 membuat peta di `apps/web` berdasarkan tabel di atas; jenis yang belum dipetakan memakai `title` dari API |
| 2 | "batas" menggantikan "ambang" | **Setuju** untuk teks tampilan. Nama di kode/kontrak (`threshold`) tetap | Contoh "ambang" di `DESIGN.md` (v2) dianggap usang |
| 3 | `design/CLAUDE.md` aturan 3 | **Setuju**: patokan HP 360 px, layar lebar = isi sama diperbesar | Sudah diubah di `design/CLAUDE.md`; catatan D03 ditambahkan di `DESIGN.md` |
| 4 | 04 §8a: angka pemicu di daftar | **Setuju dilipat ke rincian** | Usulan ditulis: `docs/proposals/2026-12-10-alert-list-progressive-disclosure.md`. Kontrak sudah sejalan (`AlertSummary` tidak memuat `evidence`) |

## Konflik dengan aturan yang ada (sudah diputuskan, lihat tabel di atas)

1. `design/CLAUDE.md` aturan 3 ("Dasbor terbaca dari proyektor kelas 1366×768") dan `DESIGN.md` belum menyebut mobile-first. Usul: aturan 3 diubah menjadi "Patokan HP 360 px; layar lebar memakai isi yang sama, diperbesar". Belum saya ubah.
2. `docs/04` §8a meminta daftar peringatan menampilkan angka saat dibuat, angka terakhir, dan jumlah pemicu. Di v3 ketiganya ada, tetapi dilipat di layar rincian, tidak tampil di daftar. Bila §8a dibaca sebagai "harus terlihat di daftar", perlu usulan perubahan di `docs/proposals/`.

## Pertanyaan terbuka untuk Bryant (D03)

1. ~~Peta judul + tindakan~~ (diputuskan: kode web)
2. ~~"batas"~~ (diputuskan: setuju)
3. ~~Grafik mingguan~~ (diputuskan 10 Des: tampil di aplikasi untuk peran yang melihat data, bukan hanya PDF → lihat D03b)
4. ~~Urutan Merah dulu~~ (diputuskan: oke)
5. ~~Pilihan cepat penutupan~~ (diputuskan: sudah pas)
6. ~~Tampilan petugas lapangan~~ (diserahkan ke usulan desain → lihat D03b)

---

# D03b — Tampilan per peran (10 Des 2026)

**Status:** usulan, menunggu persetujuan Bryant. **Asal:** Bryant: "setiap role punya tampilannya; ada role yang fokus sensus, ada yang melihat grafik data."

## Peta peran → tampilan (dari `x-roles` kontrak)

| Peran | Tab bawah | Fokus | Dasar di kontrak |
|---|---|---|---|
| `manager` (pengurus) | Beranda · Peringatan · **Grafik** · Rekap (+ tombol garis "Isi sensus" di bawah Beranda) | Membaca keadaan kebun, menutup peringatan | Boleh `resolve`/`acknowledge`, `notifications`, `reports/monthly`, juga `census-surveys` |
| `ics_officer` | **Rekap** (layar awal) · Peringatan · Grafik | Rekap ISPO dan bukti tindak lanjut | Hak akses sama dengan pengurus kecuali `settings`, `users`, `recipients` |
| `field_officer` (petugas lapangan) | Beranda · **Sensus** · Peringatan | Mengisi sensus dan mengecek kebun sesuai peringatan | Boleh `census-surveys` dan `actions`; **tidak** boleh `resolve`, `notifications`, `reports` |
| `tarupala_admin` | (belum didesain) | Pengaturan, perangkat, reset peragaan | Endpoint admin |

Petugas lapangan sebenarnya juga boleh membaca `series/catch-weekly`, tetapi grafik sengaja tidak dijadikan tab agar layar petugas tetap sederhana.

## Layar baru dan yang berubah (`design/mobile-v3.figcraft`, halaman "Layar HP")

| No. | Layar | Peran | PNG (`design/exports/v3/`) |
|---|---|---|---|
| 10 | Grafik: tangkapan kumbang | pengurus, ICS | `10-grafik-kumbang.png` |
| 11 | Beranda petugas: kartu besar "Isi sensus" + 3 peringatan, tanpa "Keadaan kebun" | petugas | `11-petugas-beranda.png` |
| 12 | Rincian peringatan petugas: tombol **"Catat hasil cek"**, teks "Pengurus yang menutup peringatan ini.", lipatan "Pesan yang dikirim" dibuang (petugas tidak punya akses `notifications`) | petugas | `12-petugas-rincian-peringatan.png` |
| 13 | Catat hasil cek: pilihan cepat + catatan yang sama dengan layar 3, tanpa sakelar; tombol "Simpan catatan" | petugas | `13-petugas-catat-hasil-cek.png` |
| 1, 8 | Beranda dan Rekap pengurus: tab "Sensus" diganti "Grafik"; Beranda mendapat tombol garis "Isi sensus" di paling bawah | pengurus | PNG diperbarui |
| 14 | Rekap sebagai layar awal ICS, bilah bawah ICS 3 tab | ICS | `14-ics-rekap.png` |
| 15 | Proyektor 1366×768: Grafik diperbesar (isi sama dengan layar 10, 2 kolom, 1,4×; judul kanan disamakan 33,6) | peragaan | `15-proyektor-grafik.png` |

Komponen: `Bilah bawah` diganti nama menjadi **`Bilah bawah pengurus`** (variant `Aktif=Sensus` → `Aktif=Grafik`, ikon chart-column); set baru **`Bilah bawah petugas`** (3 tab) dan **`Bilah bawah ICS`** (Rekap · Peringatan · Grafik). Label lencana netral di komponen diubah "DI ATAS AMBANG" → "DI ATAS BATAS". Layar sensus 4–7 tidak memakai bilah bawah, jadi tidak berubah.

## Keputusan desain layar Grafik (10)

- **Bentuk:** batang per minggu, satu seri (rata-rata per perangkap), 9 minggu (`2026-W43`…`W51`), tanpa legenda karena hanya satu seri. Angka dari `fixtures/demo/cooperative.json` `history.catch_weekly` + minggu berjalan setelah langkah peragaan 2: 1,5 · 2,0 · 3,0 · 4,0 · 4,0 · 6,0 · 5,5 · 12,5 · 10,3. Tiga minggu terakhir sama dengan `MonthlyReportDemo.catch_weekly`.
- **Warna:** minggu lalu `chart-past #5F8A72`, minggu ini `primary #084125`. Garis **batas 10** putus-putus hitam. **Tidak ada Kuning/Merah** di grafik, termasuk minggu 12,5 yang dulu memicu Kuning (aturan 1).
- **Label langsung hanya dua:** puncak 12,5 dan minggu ini 10,3. Sumbu-x hanya 3 label (19 Okt, 16 Nov, Minggu ini) agar tidak padat di 360 px.
- **Simulasi:** lencana SIMULASI di kepala kartu + kalimat "Minggu-minggu sebelumnya: data simulasi" (riwayat fixture berasal dari `TRP-SIM-01`). Daftar per perangkap memberi label per baris (S2–S4 SIMULASI; S1 dari papan, tanda netral "DI ATAS BATAS").
- **Interaksi (untuk Agent 2):** ketuk batang → keterangan angka minggu itu (target sentuh selebar slot 30 px × tinggi plot). Sediakan juga tampilan tabel untuk pembaca layar.
- Hujan harian dan muka air gambut (`series/rain-daily`, `peat-depth`, P1) belum digambar; bisa jadi kartu kedua dan ketiga di layar yang sama.

## Usulan untuk petugas lapangan (diserahkan Bryant)

Petugas tidak menutup peringatan (K33), tetapi hasil ceknya tetap dicatat: **"Catat hasil cek"** mengirim `POST /actions` dengan `alert_id`, `action_type: inspection`, dan `description` dari catatan. Pengurus melihat catatan itu di rincian peringatan lalu menutupnya. Ini tidak butuh perubahan kontrak.

**Asumsi dan risiko:** `POST /actions` berprioritas **P1**. Bila P1 belum jadi saat peragaan, layar 12 menampilkan teks "Laporkan hasil cek ke pengurus" tanpa tombol.

## Keputusan Bryant (D03b, 10 Des 2026)

1. Pengurus tetap bisa mengisi sensus lewat tombol garis "Isi sensus" di bawah Beranda (usulan disetujui).
2. ICS dibedakan dari pengurus: layar awal Rekap, 3 tab (Rekap · Peringatan · Grafik).
3. Grafik versi proyektor dibuat (layar 15).

## Pertanyaan terbuka (D03b)

1. Layar admin Tarupala (pengaturan, perangkat, reset peragaan) belum didesain. Perlu di putaran berikutnya?
2. Apakah layar Rekap ICS perlu isi tambahan khusus audit (mis. daftar tindakan per peringatan), atau cukup sama dengan Rekap pengurus seperti sekarang?
