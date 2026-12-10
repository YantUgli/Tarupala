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

> Aturan 'layar lebar = isi sama diperbesar' diganti K43 (10 Des 2026); lihat D04 dan D05.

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

---

# D05 — Token palet B (K44) dan skala Mode panggung

**Status:** palet B disetujui Bryant (K44, 10 Des 2026). `chart-mid`, `module-rain`, dan bobot 700/800 **sementara** sampai gladi teknis 1 di proyektor. Token netral turunan di bawah adalah usulan D05 (dihitung ulang terhadap krem). **Tanggal:** 10 Des 2026 · **Alat:** FigCraft (headless) + `design/tools/contrast.py`.

## Berkas

| Berkas | Isi |
|---|---|
| `design/tarupala-tokens-v3.figcraft` | Halaman `Token palet B`: kepala (contoh sah hijau pucuk di atas primary), Merek, Grafik dan modul, Status, Netral turunan, Tipografi + skala Mode panggung, Contoh pasangan (lencana di putih dan di primary, batang grafik + garis batas) |
| `design/exports/v4/tokens.png` | Ekspor halaman di atas, skala 2 |
| `design/tools/contrast.py` | Skrip rasio kontras WCAG 2.x (luminans relatif sRGB). Daftar token dan pasangan ada di skrip; `--strict` keluar dengan kode 1 bila ada pasangan wajib yang gagal |
| `DESIGN.md`, `.impeccable/design-full.md` | Frontmatter `colors`/`typography` palet B + token `stage-*`; Do/Don't K43/K44 |

## Token final

Kolom kontras dari keluaran skrip di bawah. Teks ≥4,5; teks besar dan grafis ≥3.

| Token | Hex | Peran | Kontras |
|---|---|---|---|
| `primary` | `#1F4D3A` | Header, navigasi aktif, tombol utama, judul, batang minggu ini | putih 9,63 · krem 8,26 |
| `primary-foreground` | `#FFFFFF` | Teks di primary | 9,63 |
| `primary-raised` | `#2E6A4E` | Chip PERAGAAN, kalimat tindakan | putih di atasnya 6,39 · di krem 5,48 |
| `primary-muted-foreground` | `#D3E6DA` | Teks sekunder di header | 7,38 |
| `primary-subtle` | `#E3EDE6` | Pil tab aktif, blok "Yang harus dilakukan" | primary di atasnya 8,03 |
| `accent-sprout` | `#8DBF5A` | Hanya di atas primary, logo, motif (K44) | di primary 4,46 (teks besar/grafis) · krem 1,85 / putih 2,16 dilarang |
| `earth` = `module-peat` | `#7A5A3A` | Modul Gambut (teks hanya di kartu putih), isi skala gambut | putih 6,27 · grafis di krem 5,38 |
| `background` | `#F3EDE2` | Latar halaman | foreground 13,66 |
| `card` | `#FFFFFF` | Kartu; tempat semua lencana | foreground 15,91 |
| `foreground` | `#1B2420` | Teks utama, garis batas grafik | putih 15,91 · krem 13,66 |
| `muted` | `#F7F3EC` | Blok banding angka | foreground 14,39 · muted-fg 6,48 |
| `muted-foreground` | `#5C574E` | Teks sekunder, info, offline, DI ATAS BATAS | putih 7,17 · krem 6,15 |
| `placeholder` | `#6B655B` | Placeholder isian | putih 5,77 |
| `border` | `#DDD3C3` | Garis kartu (dekoratif) | putih 1,48 |
| `input` | `#7A7266` | Garis kolom isian | putih 4,74 |
| `sim` / `sim-foreground` | `#E3E7EA` / `#2B333B` | Lencana SIMULASI, banner tersimpan di HP | 10,30 |
| `chart-mid` | `#3E7A57` | Batang minggu lalu, ubin Kumbang (sementara; teks hanya di kartu putih) | putih 5,09 · grafis di krem 4,37 |
| `module-rain` | `#2F6FA8` | Modul Hujan (sementara; teks hanya di kartu putih) | putih 5,30 · grafis di krem 4,55 |
| `alert-yellow` / `-foreground` | `#FFD54A` / `#3B2F00` | Lencana Kuning (hanya di kartu putih) | 9,34 |
| `alert-yellow-text` | `#5C4A00` | Kata KUNING di putih | 8,63 |
| `alert-red` / `-foreground` | `#B3261E` / `#FFFFFF` | Lencana Merah (hanya di kartu putih), kata MERAH | 6,54 |
| `peat-near` / `-foreground` | `#EFE4D4` / `#5A4127` | Chip zona Mendekati batas | 7,53 |
| `peat-track` | `#E8DECF` | Lintasan skala gambut | isi earth 4,71 |
| `scrim` | `#0B1F15` @72% | Tirai modal | — |
| `stage-background-fallback` | `#F7F7F7` | Cadangan latar Mode panggung (BK-6), hanya bila krem tampak kuning saat gladi | foreground 14,85 |

**Tipografi:** judul 700; 800 hanya angka ≥36 px (`display`, `metric`, `metric-sm`); lencana 13/700 kapital penuh. **Mode panggung** (`stage-*`): ×1,25 dibulatkan, minimum 18, judul/angka/lencana ≥30 → display 80, metric 60, metric-sm 45, message-lg 40, title 35, heading 30, judul baris peringatan 30, body-lg 23, body 20, label 18, badge 30. Tabel lengkap di `.impeccable/design-full.md` bagian Typography.

## Keluaran `python3 design/tools/contrast.py`

| Depan | Latar | Rasio | Peran | Batas | Hasil | Dipakai untuk |
|---|---|---|---|---|---|---|
| `foreground` #1B2420 | `background` #F3EDE2 | 13,66 | text | 4,50 | lolos | Teks utama di latar halaman |
| `muted-foreground` #5C574E | `background` #F3EDE2 | 6,15 | text | 4,50 | lolos | Teks sekunder, keterangan di latar |
| `primary` #1F4D3A | `background` #F3EDE2 | 8,26 | text | 4,50 | lolos | Judul layar, tautan |
| `primary-raised` #2E6A4E | `background` #F3EDE2 | 5,48 | text | 4,50 | lolos | Kalimat tindakan di luar kartu |
| `alert-red` #B3261E | `background` #F3EDE2 | 5,61 | text | 4,50 | lolos | Kata MERAH (bila di luar kartu) |
| `sim-foreground` #2B333B | `background` #F3EDE2 | 10,99 | text | 4,50 | lolos | Teks banner netral |
| `foreground` #1B2420 | `card` #FFFFFF | 15,91 | text | 4,50 | lolos | Teks utama di kartu |
| `muted-foreground` #5C574E | `card` #FFFFFF | 7,17 | text | 4,50 | lolos | Teks sekunder, label, DI ATAS BATAS |
| `placeholder` #6B655B | `card` #FFFFFF | 5,77 | text | 4,50 | lolos | Placeholder isian |
| `primary` #1F4D3A | `card` #FFFFFF | 9,63 | text | 4,50 | lolos | Judul panel, tombol sekunder |
| `primary-raised` #2E6A4E | `card` #FFFFFF | 6,39 | text | 4,50 | lolos | Kalimat tindakan + panah |
| `earth` #7A5A3A | `card` #FFFFFF | 6,27 | text | 4,50 | lolos | Teks modul Gambut (hanya di kartu putih) |
| `module-rain` #2F6FA8 | `card` #FFFFFF | 5,30 | text | 4,50 | lolos | Teks/judul modul Hujan (hanya di kartu putih) |
| `chart-mid` #3E7A57 | `card` #FFFFFF | 5,09 | text | 4,50 | lolos | Teks modul Kumbang, label minggu lalu (hanya di kartu putih) |
| `alert-red` #B3261E | `card` #FFFFFF | 6,54 | text | 4,50 | lolos | Kata MERAH di baris putih |
| `alert-yellow-text` #5C4A00 | `card` #FFFFFF | 8,63 | text | 4,50 | lolos | Kata KUNING di baris putih |
| `sim-foreground` #2B333B | `card` #FFFFFF | 12,81 | text | 4,50 | lolos | Lencana netral di kartu |
| `foreground` #1B2420 | `muted` #F7F3EC | 14,39 | text | 4,50 | lolos | Blok banding angka |
| `muted-foreground` #5C574E | `muted` #F7F3EC | 6,48 | text | 4,50 | lolos | Label di blok banding |
| `primary` #1F4D3A | `primary-subtle` #E3EDE6 | 8,03 | text | 4,50 | lolos | Pil tab aktif, blok 'Yang harus dilakukan' |
| `primary-foreground` #FFFFFF | `primary` #1F4D3A | 9,63 | text | 4,50 | lolos | Kepala, tombol utama |
| `primary-muted-foreground` #D3E6DA | `primary` #1F4D3A | 7,38 | text | 4,50 | lolos | Teks sekunder di kepala |
| `accent-sprout` #8DBF5A | `primary` #1F4D3A | 4,46 | large | 3,00 | lolos | Teks besar/motif di kepala, sampul (K44) |
| `primary-foreground` #FFFFFF | `primary-raised` #2E6A4E | 6,39 | text | 4,50 | lolos | Chip MODE PERAGAAN |
| `alert-yellow-foreground` #3B2F00 | `alert-yellow` #FFD54A | 9,34 | text | 4,50 | lolos | Lencana KUNING |
| `alert-red-foreground` #FFFFFF | `alert-red` #B3261E | 6,54 | text | 4,50 | lolos | Lencana MERAH |
| `sim-foreground` #2B333B | `sim` #E3E7EA | 10,30 | text | 4,50 | lolos | Lencana SIMULASI |
| `peat-near-foreground` #5A4127 | `peat-near` #EFE4D4 | 7,53 | text | 4,50 | lolos | Chip zona 'Mendekati batas' |
| `primary-foreground` #FFFFFF | `chart-mid` #3E7A57 | 5,09 | text | 4,50 | lolos | Ikon/teks di ubin modul Kumbang |
| `primary-foreground` #FFFFFF | `module-rain` #2F6FA8 | 5,30 | text | 4,50 | lolos | Ikon/teks di ubin modul Hujan |
| `primary-foreground` #FFFFFF | `module-peat` #7A5A3A | 6,27 | text | 4,50 | lolos | Ikon/teks di ubin modul Gambut |
| `alert-yellow` #FFD54A | `card` #FFFFFF | 1,41 | info | - | info | Tepi lencana/penanda Kuning di putih (kata+segitiga membawa arti) |
| `alert-red` #B3261E | `card` #FFFFFF | 6,54 | graphic | 3,00 | lolos | Lencana/penanda Merah di putih |
| `primary` #1F4D3A | `card` #FFFFFF | 9,63 | graphic | 3,00 | lolos | Batang minggu berjalan di kartu |
| `primary` #1F4D3A | `background` #F3EDE2 | 8,26 | graphic | 3,00 | lolos | Batang minggu berjalan di latar |
| `chart-mid` #3E7A57 | `card` #FFFFFF | 5,09 | graphic | 3,00 | lolos | Batang minggu lalu di kartu |
| `chart-mid` #3E7A57 | `background` #F3EDE2 | 4,37 | graphic | 3,00 | lolos | Batang minggu lalu di latar |
| `chart-mid` #3E7A57 | `primary` #1F4D3A | 1,89 | info | - | info | Minggu lalu vs minggu ini (dibedakan label 'Minggu ini') |
| `module-rain` #2F6FA8 | `card` #FFFFFF | 5,30 | graphic | 3,00 | lolos | Batang hujan harian (P1) |
| `module-rain` #2F6FA8 | `background` #F3EDE2 | 4,55 | graphic | 3,00 | lolos | Ikon Hujan di latar |
| `foreground` #1B2420 | `card` #FFFFFF | 15,91 | graphic | 3,00 | lolos | Garis batas putus-putus di grafik |
| `earth` #7A5A3A | `peat-track` #E8DECF | 4,71 | graphic | 3,00 | lolos | Isi skala gambut di lintasan |
| `earth` #7A5A3A | `card` #FFFFFF | 6,27 | graphic | 3,00 | lolos | Garis chip zona gambut |
| `input` #7A7266 | `card` #FFFFFF | 4,74 | graphic | 3,00 | lolos | Garis kolom isian, kotak centang |
| `border` #DDD3C3 | `card` #FFFFFF | 1,48 | info | - | info | Garis kartu (dekoratif) |
| `sim` #E3E7EA | `card` #FFFFFF | 1,24 | info | - | info | Chip SIMULASI di putih (dibedakan oleh kata, bukan warna) |
| `peat-near` #EFE4D4 | `card` #FFFFFF | 1,26 | info | - | info | Chip zona gambut di putih (dibedakan oleh kata, bukan warna) |
| `card` #FFFFFF | `background` #F3EDE2 | 1,17 | info | - | info | Kartu putih di latar krem (dibantu border) |
| `accent-sprout` #8DBF5A | `background` #F3EDE2 | 1,85 | forbid | - | dilarang | Hijau pucuk di krem: DILARANG (K44) |
| `accent-sprout` #8DBF5A | `card` #FFFFFF | 2,16 | forbid | - | dilarang | Hijau pucuk di putih: DILARANG (K44) |
| `accent-sprout` #8DBF5A | `alert-yellow` #FFD54A | 1,53 | forbid | - | dilarang | Hijau pucuk vs Kuning: tidak boleh berdampingan |
| `alert-yellow` #FFD54A | `background` #F3EDE2 | 1,21 | forbid | - | dilarang | Lencana Kuning langsung di krem: DILARANG (BK-6) |
| `alert-yellow` #FFD54A | `primary` #1F4D3A | 6,82 | forbid | - | dilarang | Lencana status di kepala: DILARANG (D05 no. 3) |
| `alert-red` #B3261E | `primary` #1F4D3A | 1,47 | forbid | - | dilarang | Lencana status di kepala: DILARANG (D05 no. 3) |
| `module-rain` #2F6FA8 | `background` #F3EDE2 | 4,55 | forbid | - | dilarang | Teks warna modul di krem: DILARANG (D05 no. 1) |
| `chart-mid` #3E7A57 | `background` #F3EDE2 | 4,37 | forbid | - | dilarang | Teks warna modul di krem: DILARANG (D05 no. 1; batang tetap boleh) |
| `earth` #7A5A3A | `background` #F3EDE2 | 5,38 | forbid | - | dilarang | Teks warna modul di krem: DILARANG (D05 no. 1) |
| `foreground` #1B2420 | `stage-background-fallback` #F7F7F7 | 14,85 | text | 4,50 | lolos | Mode panggung, latar cadangan |
| `muted-foreground` #5C574E | `stage-background-fallback` #F7F7F7 | 6,69 | text | 4,50 | lolos | Mode panggung, latar cadangan |
| `chart-mid` #3E7A57 | `stage-background-fallback` #F7F7F7 | 4,75 | graphic | 3,00 | lolos | Mode panggung, latar cadangan |

Jarak hue hijau pucuk #8DBF5A (90°) - Kuning #FFD54A (46°): 44°; kontras 1,53:1.
Pasangan wajib yang gagal: 0

## Perubahan dari palet A

| Palet A (D02) | Palet B (D05) | Alasan |
|---|---|---|
| `primary #084125` | `#1F4D3A` | K44 (brandsheet) |
| `primary-raised #1D5C3D` | `#2E6A4E` | Lebih terang dari primary baru agar chip tetap terlihat (1,51 vs primary); putih 6,39 |
| `chart-past #5F8A72` | `chart-mid #3E7A57` | K44; `#5F8A72` hanya 3,36 di krem |
| (tidak ada) | `accent-sprout #8DBF5A` | K44, dengan batasan tempat (dulu dilarang di UI) |
| (tidak ada) | `module-rain #2F6FA8`, `module-peat` = earth | K44, BK-7 |
| (tidak ada) | `primary-subtle #E3EDE6` | Meresmikan `#E6EFE9`/`#DCEBE1` liar dari D03 jadi satu token |
| `background #F7F7F7` | `#F3EDE2` | K44; `#F7F7F7` jadi `stage-background-fallback` |
| `muted #F2F4F3` | `#F7F3EC` | Netral hangat; abu kehijauan tampak kusam di krem |
| `muted-foreground #4A5560` | `#5C574E` | Netral hangat; 6,15 di krem (sebelumnya 6,53, tetap jauh di atas 4,5) |
| `placeholder #5B6670` | `#6B655B` | Netral hangat; 5,77 di putih |
| `border #D5DBD6` | `#DDD3C3` | Garis hangat; tetap dekoratif |
| `input #6B757E` | `#7A7266` | Netral hangat; 4,74 di putih |
| `peat-near #F1E8DD` | `#EFE4D4` | `#F1E8DD` hampir sama dengan krem (1,02) |
| `peat-track #ECE4D8` | `#E8DECF` | Lintasan tetap terlihat di kartu; isi earth 4,71 |
| `badge` 13/800 | 13/700 | K44: 800 hanya angka ≥36 px |
| (tidak ada) | token `stage-*` | K43 Mode panggung |
| Tetap | `earth`, `card`, `foreground`, `sim`, `sim-foreground`, `alert-*`, `primary-muted-foreground`, `scrim` | Tetap lolos terhadap krem |

## Keputusan desain dan alasannya

1. **Lencana status tidak pernah langsung di krem.** Kuning di krem hanya 1,21 (di putih 1,41); keduanya rendah, tetapi kartu putih memberi bingkai yang konsisten dan menekan risiko BK-6. Arti tetap dibawa kata + bentuk.
2. **Tidak ada lencana status di kepala** (keputusan Bryant, menggantikan usulan garis putih). Merah di `primary` hanya 1,47; kepala, termasuk kepala Mode panggung, hanya memuat logo, nama koperasi, "Diperbarui", dan PERAGAAN. *(Riwayat; diperluas di D07: kepala boleh memuat kontrol seperti tombol "Akun".)*
3. **Teks warna modul hanya di kartu putih** (keputusan Bryant): `chart-mid` 4,37 dan `module-rain` 4,55 di krem; `earth`/`module-peat` ikut aturan yang sama. Di krem warna modul hanya untuk batang dan ikon. Nilai tidak diubah (K44).
4. **Dua hijau di grafik** (`chart-mid` vs `primary`, 1,89 satu sama lain) dibedakan oleh label "Minggu ini", bukan warna saja (WCAG 1.4.1).
5. **`sim` tetap abu dingin** `#E3E7EA` agar SIMULASI tidak tertukar dengan chip gambut yang krem-cokelat.
6. Contoh batang di halaman token adalah ilustrasi bentuk, bukan data kontrak (tanpa angka).
7. `design.audit` FigCraft (preset umum) melaporkan radius 6/14, jarak 5/10/14, dan bobot 700/800 sebagai "di luar skala". Itu token proyek dan keputusan K44, jadi tidak diubah. Tidak ada temuan kontras.

## Perintah FigCraft tambahan (D05)

- Hapus layer: `edit.delete {ids}` (bukan `node.delete`).
- Kartu berulang: buat satu, lalu `edit.duplicate {ids, map:true}` dan rujuk anaknya dengan `{"$ref": "x", "field": "map/<id lama>"}` di batch yang sama. Salinan disisipkan tepat setelah aslinya, jadi gandakan dalam urutan terbalik.
- Garis satu sisi: `node.set {strokeTopWeight:0, strokeLeftWeight:0, strokeRightWeight:0, strokeBottomWeight:1}`.
- `export` gagal bila folder tujuan belum ada; buat dulu (`mkdir -p design/exports/v4`).

## Keputusan Bryant (D05, 10 Des 2026)

1. **Teks warna modul hanya di kartu putih** (aturan umum, bukan hanya Hujan). Berlaku untuk `chart-mid`, `module-rain`, dan `earth`/`module-peat`; grafis (batang, ikon) tetap boleh di krem.
2. **`chart-mid` dibatasi** ke batang grafik, ikon, dan teks di kartu putih; nilai `#3E7A57` tetap.
3. **Lencana status (Kuning dan Merah) tidak pernah di kepala.** Kepala panggung D04 hanya memuat logo, nama koperasi, "Diperbarui", dan PERAGAAN (diperluas di D07: boleh ada kontrol, disembunyikan di Mode panggung). Contoh "Di kepala / pita panggung" di `exports/v4/tokens.png` dan `tarupala-tokens-v3.figcraft` sudah usang dan **dibetulkan di D06**.
4. **Lencana 13/700** dibandingkan dengan 800 di proyektor saat gladi teknis 1, bersama judul 700 vs 800.
5. **Netral hangat disetujui.** Catatan: chip SIMULASI (`sim`, 1,24 di putih) dan chip gambut (`peat-near`, 1,26) hampir sama terangnya; yang membedakan adalah kata di dalamnya, dan itu cukup menurut aturan "jangan bergantung pada warna saja".

## Pertanyaan terbuka (D05)

Tidak ada. Uji proyektor (bobot, krem vs `stage-background-fallback`, `chart-mid`, `module-rain`) tetap dijadwalkan di gladi teknis 1.

---

# D06 — Tiga layar desktop dan Mode panggung

**Status:** pertanyaan terbuka diputuskan Bryant 10 Des 2026 (lihat akhir bagian ini dan D07). **Tanggal:** 10 Des 2026 · **Alat:** FigCraft (headless) · **Token:** palet B (`DESIGN.md`), tanpa warna baru.

## Berkas

| Berkas | Isi |
|---|---|
| `design/desktop-v4.figcraft` | Halaman `Desktop v4`: layar 1, 2, varian 2b, layar 3, varian 3b. Halaman `Komponen` = salinan komponen HP v3 yang **diubah ke palet B di berkas ini saja** (lencana 13/700, garis `border`, chevron `muted-foreground`, tindakan `primary-raised`, tombol `primary`). `mobile-v3.figcraft` tidak diubah, jadi komponennya masih palet A |
| `design/exports/v4/1-beranda-desktop.png` | Beranda desktop 1280×800, pengurus (L-B1) |
| `design/exports/v4/2-peringatan-desktop.png` | Peringatan daftar–rincian 1280×800 (L-A1 + L-A2, `AlertDetailCatchYellow`) |
| `design/exports/v4/2b-peringatan-desktop-formulir-tutup.png` | Varian: formulir tutup (P1, L-A3) terbuka di bawah rincian; bingkai diperpanjang ke 1300 px untuk memperlihatkan panel yang digulir |
| `design/exports/v4/3-panggung-beranda.png` | Beranda Mode panggung 1366×768 |
| `design/exports/v4/3b-panggung-lencana-baru.png` | Varian: kartu dengan lencana netral BARU (0–10 detik) dan tanpa BARU (sesudahnya) |
| `design/exports/v4/tokens.png` + `design/tarupala-tokens-v3.figcraft` | Contoh "Di kepala / pita panggung" diganti menjadi kepala yang benar: lambang, "Tarupala", nama koperasi + "Diperbarui 09.20", chip PERAGAAN. Tidak ada lagi lencana KUNING/MERAH di kepala |
| `design/tools/contrast.py` | +10 pasangan D06 (ikon modul di `muted`, isi bilah di lintasan, garis lencana netral, garis baris terpilih, pola sentinel di `primary`, chip PERAGAAN di `primary`). `--strict` keluar 0 |

Komponen yang dipakai sebagai instance: `Kartu peringatan HP` (3 kartu di layar 1), `Lencana` (Kuning/Merah/Simulasi/Netral di semua layar; di layar 3 di-*override* ke 30 px; BARU = varian Netral dengan teks diganti dan ikon disembunyikan), `Logo/Lockup header`, `Tombol` (Primer/Sekunder). Ikon diambil dari `mobile-v3` (bug, cloud-rain, droplet, clipboard, ikon bilah bawah).

## Keputusan tata letak per layar

### Layar 1 — Beranda desktop (1280×800)

| Bagian | Ukuran | Tailwind `lg:` (usulan untuk Agent 2) |
|---|---|---|
| Kepala | tinggi 64, penuh | `h-16 px-5 lg:px-6` |
| Navigasi samping | 216 | `lg:grid lg:grid-cols-[216px_minmax(0,1fr)]` pada kerangka; item `h-12 rounded-[10px] px-3` |
| Isi | 1064 lebar, padding 24/32 | `lg:px-8 lg:py-6` |
| Kolom kiri / kanan | 600 / 376, celah 24 | `lg:grid lg:grid-cols-[minmax(0,1fr)_376px] lg:gap-6` |
| Ubin modul | 3 × ±189, celah 16 | `grid grid-cols-3 gap-4` |
| Tabel titik pantau | kolom 68 / 68 / sisa, baris 36 | `grid-cols-[68px_68px_1fr]` |

- **Kiri ±2/3:** "3 hal perlu dicek" (kartu sama dengan HP, Merah → Kuning) lalu "Keadaan kebun" sebagai 3 ubin (RR4, RR6). Ubin Kumbang memuat grafik batang 9 minggu (1,5 … 12,5 · 10,3; minggu ini `primary`, minggu lalu `chart-mid`, garis batas 10 putus-putus, label "19 Okt" dan "Minggu ini"). Ubin Gambut memuat skala lurus 0–50 cm dengan tanda "batas 40" dan chip netral MENDEKATI BATAS.
- **Kanan ±1/3:** "Pesan terakhir" (teks utuh `NotificationCatchYellow`, label "pratinjau, tidak lewat WhatsApp", "Terkirim 09.12") di atas, karena itu bukti akibat di peragaan (K28); "Titik pantau" 6 baris di bawah (RR7).
- Kolom kanan dibuat 376 px (bukan tepat 1/3 = 325) supaya pesan muat ±8 baris dan kolom "Keterangan" tabel muat lencana DI ATAS BATAS tanpa memotong. Hasilnya muat 800 px tanpa gulir.
- "Isi sensus" dan sakelar "Mode panggung" dipindah ke bagian bawah navigasi samping; nama + peran di paling bawah (L-U2).
- Baris "Tanpa label SIMULASI: sensor fisik di papan." menjelaskan kenapa S1, H1, G1 tidak berlabel.

### Layar 2 — Peringatan daftar–rincian (1280×800)

| Bagian | Ukuran | Tailwind `lg:` |
|---|---|---|
| Daftar / rincian | 368 / 624 (±37/63), celah 24, padding isi 20/24 | `lg:grid lg:grid-cols-[368px_minmax(0,1fr)] lg:gap-6 lg:px-6 lg:py-5` |
| Rincian dalam | 2 kolom 282, celah 20, padding 20 | `grid grid-cols-2 gap-5 p-5`; panel `overflow-y-auto` |

- **Daftar (RR6, RR5):** tab Terbuka/Selesai (`listAlerts?status=…`), baris berisi lencana + judul pendek + kalimat tindakan + "kolom status" (Terbuka · Dipicu 1× · Dibuka 09.xx). Baris terpilih = garis `primary` 2 px, bukan warna status.
- **Rincian (RR3):** semua lipatan terbuka. Kiri: "Yang harus dilakukan" → "Kenapa muncul?" (10,3 ekor per perangkap, bilah dengan batas 10, "Saat dibuat 10,3 · terakhir 10,3 · angka asli sistem 10,25") → "Tindakan yang dicatat" ("Belum ada tindakan yang dicatat.", `actions: []`) → tombol "Sudah dicek, tutup" (P1). Kanan: "Angka per perangkap" (tabel S1–S4) dan "Pesan yang dikirim" (teks utuh). Susunan ini mengikuti D04 L-A2 desktop.
- Meta di kanan atas: "Dibuka Rabu, 16 Des 09.12 · Terbuka · dipicu 1 kali" (`opened_at`, `status`, `trigger_count`).
- Yang terbuka di gambar adalah peringatan ketiga (kumbang, sesuai tiket). Di kode, D04 tetap berlaku: tanpa pilihan, peringatan pertama (Merah) yang langsung terbuka.
- **Varian 2b:** formulir tutup muncul di dalam panel, di bawah rincian (pilihan cepat, "Catatan (wajib)", teks bantuan, sakelar "Catat juga sebagai tindakan", "Simpan dan tutup" + "Batal"). Tombol "Sudah dicek, tutup" disembunyikan selama formulir terbuka.

### Layar 3 — Beranda Mode panggung (1366×768)

| Bagian | Ukuran | Tailwind (di bawah `[data-stage]`) |
|---|---|---|
| Kepala | tinggi 84 | `h-[84px] px-6` |
| Tiga zona | 460 / 380 / sisa (438), tinggi 534, celah 20 | `grid grid-cols-[460px_380px_minmax(0,1fr)] gap-5 px-6 pt-5` |
| Pita bawah | tinggi 94, Gambut sisa / Hujan sesuai isi | `grid grid-cols-[minmax(0,1fr)_auto] gap-5 h-[94px]` |

- Tanpa navigasi samping. Kepala: lambang + "Tarupala" 30, nama koperasi 23/700, "Diperbarui 09.20" 20, chip PERAGAAN 23/700 di `primary-raised` (D07; semula 30), pola sentinel (cincin + titik `accent-sprout`) di bagian kosong pita kepala. **Tidak ada lencana status di kepala.**
- **Zona 1 Perlu dicek:** kartu panggung (lencana 30, judul 30, tindakan 23). Kartu Kuning gambut (dibuka 09.20 = "Diperbarui 09.20") memakai lencana netral **BARU** (garis `muted-foreground`, putih, tanpa kedip); hilang setelah ±10 detik (varian 3b).
- **Zona 2 Kumbang minggu ini:** lencana SIMULASI 30, "10,3" 80/800 + "/ batas 10" 30, kalimat "ekor per perangkap. Paling banyak S1: 13 ekor." 20, 4 batang S1–S4 (skala 0–14, garis batas 10 putus-putus, angka 30 di bawah batang, label "S1 fisik" / "S2–S4 simulasi" 18).
- **Zona 3 Pesan terakhir:** satu pesan terbaru, teks 20/140%, label pratinjau 18.
- **Pita bawah:** "Air gambut G1 37 cm" + chip MENDEKATI BATAS 30; "Hujan 1,0 mm hari ini · 3,4 mm minggu ini".
- **Periksa (`inspect_document`/`get_node`):** ukuran huruf terkecil 18 px (label sumbu, meta pesan, label pratinjau); judul, angka, dan lencana ≥30 (kecuali satuan dan kalimat isi, 20–23). Isi berakhir di y = 748 (pita bawah 654 + 94), di bawah 768; ketiga zona berakhir ≤ 627 di dalam tinggi zona 638. Tidak ada gulir.

### Aturan Mode panggung untuk Agent 2

1. Nyalakan dengan atribut `data-stage` di `<html>` (sakelar di navigasi samping, disimpan per perangkat). Tidak mengubah data, urutan, istilah, atau warna.
2. Sembunyikan navigasi samping; kerangka menjadi kepala + `main` saja.
3. Pakai token `stage-*`: display 80, metric 60, metric-sm 45, title 35, heading/judul kartu/lencana/angka 30, body-lg 23, body 20, label 18. **Tidak ada teks di bawah 18 px**, termasuk label sumbu dan keterangan.
4. Lencana (Kuning, Merah, SIMULASI, BARU, chip zona) 30 px. Dua pengecualian (diputuskan 10 Des 2026): **chip PERAGAAN** di kepala adalah chip mode, bukan lencana status, jadi 23/700 (`stage-body-lg`); **label "simulasi" di bawah batang** grafik panggung berupa teks 18/700, ditambah satu lencana SIMULASI 30 di kepala zona. S1 tanpa lencana DI ATAS BATAS (tidak muat di bawah batang); penandanya batang yang melewati garis batas + angka + kalimat "Paling banyak S1: 13 ekor."
5. Beranda harus muat 1366×768 tanpa gulir; bila nanti ada >3 peringatan terbuka, tampilkan 3 teratas (Merah dulu) + baris "dan N lainnya" (asumsi, belum digambar).
6. BARU: tampil ±10 detik untuk peringatan yang `opened_at`-nya baru masuk lewat polling `overview`; tanpa animasi kedip (RR11).
7. Tanpa *tooltip*/hover.
8. Kepala: logo, nama koperasi, "Diperbarui", chip PERAGAAN. Kontrol kepala (tombol "Akun" di HP) disembunyikan di Mode panggung. Tidak ada lencana status di kepala.

## Isi dan fungsi desktop yang belum ada di HP v3 (K43)

Semua data di tiga layar berasal dari `getOverview`, `listAlerts`, `getAlert`, `getCatchWeeklySeries` yang juga dipakai HP. Celah yang ditemukan, untuk diperbaiki di sisi HP (bukan di desktop):

| Di desktop | Di HP v3 | Catatan |
|---|---|---|
| "Angka saat dibuat dan terakhir" (10,3 / 10,3 / 10,25) dan "dipicu 1 kali" di rincian | Belum digambar | Sudah ada di D04 L-A2 (b) sebagai lipatan; perlu ditambahkan saat layar HP direvisi |
| "Tindakan yang dicatat" di rincian | Belum digambar | Sama: D04 sudah mewajibkan lipatan ini di HP |
| "Hujan 3,4 mm minggu ini" (ubin Hujan, tabel, pita panggung) | Tidak tampil di Beranda HP; baris Hujan menuju L-G2 yang P1 dan belum digambar | Usul: tambahkan "3,4 mm minggu ini" sebagai keterangan kecil di baris Hujan HP (data sudah ada di `overview`) |
| Tab "Selesai" dan kolom status/jumlah pemicu di daftar peringatan | Daftar peringatan HP belum digambar di v3 | Sesuai D04 L-A1 (prioritas c, boleh langsung hanya di desktop; di HP tetap tercapai lewat rincian) |
| Sakelar "Mode panggung" | Tidak ada | Disengaja: mode khusus layar lebar (D04 5c), bukan data |
| Kolom "data terakhir" per titik (`last_reading_at`) | Hanya muncul saat offline | **Tidak digambar** di tabel desktop maupun HP (diputuskan 10 Des 2026); luring lewat pita offline + baris netral per titik |

## Pemeriksaan

- Angka dari kontrak: 10,3 / batas 10; S1 13 (fisik, DI ATAS BATAS netral), S2 9, S3 10, S4 9 (SIMULASI di semua tempat); H1 1,0 mm hari ini / 3,4 mm minggu ini; G1 37 cm MENDEKATI BATAS (netral); 3 peringatan terbuka (Merah sensus B3 09.14, Kuning G1 09.20, Kuning tangkapan 09.12); pesan = `rendered_text` NotificationCatchYellow apa adanya (memuat kata "ambang" karena itu teks template, bukan teks tampilan).
- Kuning/Merah hanya pada lencana di kartu putih. `above_threshold`, simulasi, zona gambut, BARU, PERAGAAN, status pesan: netral. Tidak ada teks warna modul di krem (ikon modul ada di ubin `muted` di dalam kartu putih).
- `python3 design/tools/contrast.py --strict` → keluar 0.
- `design.audit` (preset recommended), tingkat tinggi: 0 temuan di kelima bingkai (tidak ada masalah kontras, teks terpotong, atau isi terpotong). Temuan sedang/rendah yang sengaja tidak diubah:
  - `spacing.off-grid` (layar 1: 22): padding lencana 5/10 dan celah 6/10/14 berasal dari token komponen `DESIGN.md` dan kartu HP v3; mengubahnya membuat desktop berbeda dari HP.
  - `radius.off-scale` (layar 2: 25, layar 3: 5): radius 6/10/14 = token `sm`/`md`/`lg`.
  - `type.sizes` (7–8 ukuran per layar): skala tipografi proyek (`DESIGN.md`), sama seperti keputusan D05 no. 7.

## Asumsi

- Ikon modul ditaruh di ubin kecil `muted` (#F7F3EC), bukan `primary-subtle`, supaya tiga modul setara dan hijau tidak dibaca sebagai status.
- Logo masih raster placeholder (butir 13 belum ada).
- Skala gambut 0–50 cm dengan tanda batas 40 diambil dari judul peringatan G1 ("mendekati batas 40 cm"); nilai batas sebenarnya dibaca Agent 2 dari pengaturan.
- Panel rincian desktop menggulir sendiri bila isinya lebih panjang (varian 2b).

## Pertanyaan terbuka untuk Bryant (D06) — semua diputuskan 10 Des 2026

1. **Chip PERAGAAN di kepala panggung.** Diputuskan 10 Des 2026: chip PERAGAAN adalah **chip mode**, bukan lencana status. Di Mode panggung 23/700 (`stage-body-lg`), bukan 30; di ukuran biasa tetap `badge`. Diterapkan di `desktop-v4.figcraft` layar 3 dan 3b (D07).
2. **S1 di panggung tanpa lencana DI ATAS BATAS.** Diputuskan 10 Des 2026: cukup. Penandanya batang yang melewati garis batas + angka + kalimat "Paling banyak S1: 13 ekor." Tidak ada lencana kecil, zona 2 tidak dilebarkan.
3. **Label "simulasi" di bawah batang panggung.** Diputuskan 10 Des 2026: setuju, teks 18/700 ditambah satu lencana SIMULASI 30 di kepala zona.
4. **Kolom "data terakhir".** Diputuskan 10 Des 2026: tidak ada kolom "data terakhir" di tabel Titik pantau (desktop maupun HP). Luring ditunjukkan lewat pita offline + baris netral per titik.
5. **Komponen `mobile-v3.figcraft` palet A.** Diputuskan 10 Des 2026: tidak diwarnai ulang. Kode adalah sumber kebenaran (K42); `desktop-v4.figcraft` jadi acuan komponen.

---

# D07 — Keputusan D06 dicatat sebagai aturan

**Status:** selesai, 10 Des 2026. Tidak ada layar baru; tidak ada token baru (frontmatter `DESIGN.md` tidak berubah: chip PERAGAAN memakai `stage-body-lg` yang sudah ada, label simulasi panggung memakai ukuran `stage-label` dengan bobot 700).

## Aturan yang berlaku sekarang

1. **Kepala** memuat logo, nama koperasi, "Diperbarui", chip PERAGAAN, dan boleh memuat kontrol (tombol "Akun" di HP, L-U2). Yang dilarang di kepala adalah **lencana status**: Kuning, Merah, SIMULASI, DI ATAS BATAS, BARU. Di Mode panggung kontrol disembunyikan.
2. **Mode panggung:** lencana ≥30 kecuali chip mode PERAGAAN 23/700 (`stage-body-lg`); label simulasi di bawah batang grafik panggung 18/700, ditambah satu lencana SIMULASI 30 di kepala zona. S1 tanpa lencana DI ATAS BATAS (batang lewat garis batas + angka + "Paling banyak S1: 13 ekor.").
3. Tidak ada kolom "data terakhir" di tabel Titik pantau; luring lewat pita offline + baris netral per titik.
4. `mobile-v3.figcraft` tetap palet A dan tidak diwarnai ulang; kode = sumber kebenaran (K42), `desktop-v4.figcraft` = acuan komponen.

## Berkas yang berubah

| Berkas | Perubahan |
|---|---|
| `DESIGN.md` | Do Mode panggung (pengecualian PERAGAAN 23 dan label 18/700), Do kepala (kontrol boleh, disembunyikan di panggung), Don't baru: lencana status di kepala |
| `.impeccable/design-full.md` | Skala Mode panggung + baris `badge`, Simulasi (pengecualian panggung), Header, Do/Don't |
| `design/tarupala-tokens-v3.figcraft` → `exports/v4/tokens.png` | Kartu `alert-red`: "di primary 1,47 (perlu garis putih)" dihapus, kini "di kartu putih 6,54 (grafis)". Kartu `alert-yellow`: "di atas putih atau primary" → "di kartu putih", "di primary 6,82" dihapus. Catatan kepala dan aturan tipografi menyebut pengecualian D07 |
| `design/desktop-v4.figcraft` → `exports/v4/3-panggung-beranda.png` | Layar 3: chip PERAGAAN 30/700 → 23/700, padding 6/14 (163×41). `3b` tidak memuat kepala, jadi tidak diekspor ulang |

