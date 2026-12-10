# D04 — Peta layar, aturan responsif, dan arah visual

**Status:** Keputusan Bryant 10 Des 2026: lihat `docs/proposals/2026-12-10-d04-keputusan-tampilan.md` (K43–K46). Bila ada yang bertentangan, berkas itu yang berlaku.
**Dirapikan (Fase 1):** 10 Des 2026 — ID layar berawalan L-, aturan riset RR, konflik brandsheet BK.
**Tanggal:** 10 Des 2026 · **Penulis:** agent desain/UX
**Sumber yang dibaca:** `CLAUDE.md`, `design/CLAUDE.md`, `docs/Brandsheet Tarupala.pptx` (15 halaman, dilihat sebagai gambar), `docs/00` (Bagian 2, K1–K42), `docs/01` Bagian 1–3, `docs/04` Bagian 1, 2, 5, 8, `docs/05` (prinsip, penerima, contoh), `docs/design-inputs.md`, `PRODUCT.md`, `DESIGN.md`, `design/NOTES.md` (D01–D03b), `docs/proposals/2026-12-10-alert-list-progressive-disclosure.md`, `contracts/openapi.yaml` (48 operasi, `x-roles`, `x-priority`, semua `components.examples`), `fixtures/demo/cooperative.json` (blok dan peran), PNG `design/exports/v3/`.

Singkatan: **HP** = patokan 360 px · **Desktop** = ≥1280 px · **Panggung** = proyektor kelas 1366×768, dibaca dari jarak 5–8 m · **[A]** = asumsi (tidak tertulis di dokumen) · **L-…** = ID layar (Bagian 3–4) · **RR1…RR19** = aturan riset di Bagian 2 · **BK-1…BK-11** = konflik brandsheet di Bagian 6b. Kode tanpa awalan (S1–S4, H1, G1) adalah titik pantau, bukan layar.

---

## 1. Ringkasan keputusan

1. **Pendapat Bryant benar sebagian.** HP *boleh* lebih ringkas dalam urutan dan kepadatan (yang tampil langsung), tetapi *tidak boleh* kehilangan data atau fungsi. Prinsipnya: **isi dan fungsi sama di semua ukuran, prioritas tampilnya berbeda** (RR1–RR3). Semua yang tampil langsung di desktop bisa dicapai di HP paling banyak satu ketukan (dua tingkat lipatan). **Diputuskan (K43).**
2. **Aturan 3 di `design/CLAUDE.md` ("layar lebar = isi sama diperbesar") diganti (K43)** menjadi "isi sama, disusun ulang untuk ukuran layar". Desktop dan panggung memakai ruangnya untuk menampilkan langsung apa yang di HP dilipat (RR4–RR6). Ini juga penyebab layar v3 versi proyektor (`9-proyektor-beranda.png`) terasa kosong: separuh layar tidak terpakai, dan grafik, sentinel, serta pesan WhatsApp tersembunyi padahal ruangnya ada.
3. **Proyektor bukan breakpoint, tetapi mode tampilan ("Mode panggung").** Laptop dan proyektor sama-sama 1366 px; yang berbeda hanya jarak baca. Ukuran layar tidak bisa membedakan keduanya, jadi mode ini dinyalakan dengan sengaja (Bagian 5c). **Mode panggung = P1 (K43)**; boleh masuk P0 hanya bila cukup berupa satu kelas/atribut di `<html>` + skala huruf, tanpa layar khusus.
4. **Tiga ukuran tata letak:** HP <640 px, tablet 640–1023 px, desktop ≥1024 px (diperiksa penuh di 1280 dan 1366). Tab bawah hanya di HP dan tablet; desktop memakai navigasi samping berlabel (RR9). Mode panggung bukan ukuran keempat, melainkan mode di atas ukuran desktop (P1, K43).
5. **25 layar atau kelompok layar** diturunkan dari 48 operasi kontrak: 17 dibutuhkan P0 (sebagian fiturnya P1), 8 hanya P1 (Bagian 3–4). Layar awal: pengurus **Beranda**, ICS **Rekap**, petugas **Beranda petugas**, admin **Panel peragaan** saat `demo_mode` (selain itu **Perangkat**). Mode panggung tidak dihitung sebagai layar. Layar masuk (L-U1) P0 dalam bentuk sederhana (K45).
6. **Pratinjau pesan WhatsApp tampil langsung di desktop dan panggung, dilipat di HP.** K28 menulis "pratinjau pesan selalu tampil di dasbor", sedangkan D03 melipatnya ke rincian peringatan. Ini mendamaikan keduanya. **Diputuskan (K43).** Petugas lapangan tidak melihat teks pesan (K46).
7. **Palet B dari brandsheet (Desember 2026) menggantikan palet A (K44)** di `DESIGN.md`, dengan satu syarat: hijau pucuk `#8DBF5A` hanya dipakai di atas hijau tua, di logo, dan di motif. Hijau pucuk tidak dipakai di permukaan terang, grafik, atau penanda status (T6).
8. **Warna status tetap `#FFD54A` (Kuning) dan `#B3261E` (Merah)**, bukan warna contoh di brandsheet (±`#E6B93C` / ±`#C8483C`). Kuning brandsheet hanya 1,17:1 terhadap hijau pucuk, sehingga keduanya mudah tertukar; `#FFD54A` 1,53:1.
9. **Aksen modul hanya di ubin ikon dan judul bagian, tidak pernah sebagai status.** Kumbang hijau tua, Hujan biru (`#2F6FA8`, sementara sampai gladi proyektor, K44; brandsheet tidak memberi nilai), Gambut cokelat `#7A5A3A`.
10. **Motif merek (pola sentinel, lengkung pelindung) hanya di permukaan tanpa data:** layar masuk, keadaan kosong, sampul rekap cetak/PDF, dan pita kepala mode panggung. Motif tidak dipakai di belakang angka.

---

## 2. Aturan hasil riset

### 2a. Menguji pendapat Bryant

> "Wajar bila informasi di HP lebih ringkas daripada di desktop, karena UI/UX adalah nilai jual."

| Bagian pendapat | Penilaian | Dasar |
|---|---|---|
| Layar pertama di HP harus lebih fokus | **Didukung.** NN/g: layar pertama di HP difokuskan pada informasi minimum untuk poin utama; bahan latar dipindah ke layar kedua bagi yang memintanya | [NN/g: Defer Secondary Content][nn-defer], [NN/g: If in Doubt, Leave It Out][nn-leave] |
| Informasi di HP boleh *dihapus* | **Tidak didukung.** NN/g kemudian meluruskan: konten mobile *dilapis*, tidak dipotong atau disembunyikan sembarangan ("prioritize the gist and defer the details"). GOV.UK: situs responsif memberi isi dan fungsi yang sama di perangkat apa pun | [NN/g: Defer Secondary Content][nn-defer], [GOV.UK: Working with mobile technology][gov-mobile] |
| Desktop cukup menampilkan isi HP yang diperbesar | **Tidak didukung.** Layar besar adalah saluran informasi berkapasitas lebih besar; tidak memakainya membuat pengguna bekerja lebih banyak (menggulir, mengetuk). Gambar HP yang diperbesar membuang ruang yang bisa dipakai untuk menampilkan lebih banyak hal | [NN/g: Scaling User Interfaces][nn-scaling], [NN/g: Small Pictures on Big Screens][nn-smallpics], [NN/g: Mobile First Is Not Mobile Only][nn-mfnmo] |
| UI/UX sebagai nilai jual | Masuk akal, tetapi nilainya datang dari *kejelasan*, bukan dari menyembunyikan. Brandsheet sendiri menulis: "utamakan kejelasan informasi dan rasa percaya, bukan efek visual yang berlebihan" | Brandsheet hlm. 4 |

**Kesimpulan:** yang wajar adalah **prioritas berbeda dengan isi yang sama** (*content prioritization*), bukan isi yang berbeda (*content parity* tetap dijaga). Yang boleh berbeda adalah *apa yang tampil tanpa ketukan*. Yang tidak boleh berbeda adalah *apa yang bisa dicapai*.

### 2b. Aturan yang dipakai di dokumen ini

| No | Aturan | Rujukan | Penerapan di Tarupala |
|---|---|---|---|
| RR1 | **Isi dan fungsi sama di semua ukuran.** Tidak ada data atau tindakan yang hanya ada di satu ukuran. Perbedaannya hanya pada susunan dan apa yang tampil langsung | [GOV.UK: Working with mobile technology][gov-mobile], [NN/g: Defer Secondary Content][nn-defer] | Kolom (c) "hanya desktop" di kartu layar berarti *tampil langsung* hanya di desktop; di HP tetap bisa dicapai lewat (b) |
| RR2 | **Layar pertama HP = poin utama saja.** Bahan sekunder ditunda ke lipatan atau layar berikutnya | [NN/g: If in Doubt, Leave It Out][nn-leave], [NN/g: Defer Secondary Content][nn-defer] | Beranda HP: "N hal perlu dicek" + keadaan kebun 3 baris (sesuai v3) |
| RR3 | **Pengungkapan bertahap paling banyak dua tingkat.** Pilihan yang sering dipakai ada di tampilan awal; jalan ke pilihan sekunder harus jelas. Isi penting tidak boleh hanya ada di dalam lipatan. Judul lipatan deskriptif, ikon caret, judul dan ikon sama-sama bisa diketuk. Isi lipatan muncul <0,1 detik setelah diketuk | [NN/g: Progressive Disclosure][nn-pd], [NN/g: Accordions on Desktop][nn-acc], [NN/g: Accordion Icons][nn-accicon], [NN/g: Timing for Hidden Content][nn-timing] | Rincian peringatan: angka utama + batas di atas, lipatan "Angka per perangkap" dan "Pesan yang dikirim" di bawah. Tanpa lipatan di dalam lipatan |
| RR4 | **Layar lebar dipakai untuk menampilkan lebih banyak, bukan memperbesar.** Pola HP yang dipindah begitu saja ke desktop (ikon kecil, menu tersembunyi) merugikan pengguna desktop | [NN/g: Scaling User Interfaces][nn-scaling], [NN/g: Mobile First Is Not Mobile Only][nn-mfnmo], [NN/g: Small Pictures on Big Screens][nn-smallpics] | Beranda desktop: daftar peringatan + keadaan kebun + grafik kecil + pesan terakhir dalam satu layar tanpa gulir |
| RR5 | **Tugas penting dan berat cenderung dikerjakan di layar besar.** Orang menyelesaikan tugas mudah di HP dan menyimpan tugas berisiko tinggi untuk komputer | [NN/g: Large Devices Preferred for Important Tasks][nn-large] | Rekap ISPO, penutupan peringatan dengan catatan, dan alat admin dirancang nyaman di desktop, tetapi tetap bisa di HP (RR1) |
| RR6 | **Pakai pola tata letak baku per kelas lebar.** Daftar–rincian (dua panel berdampingan), panel pendukung (±70/30), dan *feed* (kisi kartu yang menjadi satu kolom di layar sempit). Kelas lebar: ringkas <600, sedang 600–839, lebar ≥840 dp | [Android/Material: Canonical layouts][md-canonical], [Android/Material: Window size classes][md-wsc] | Peringatan = daftar–rincian; Beranda desktop = panel pendukung (pesan + titik pantau di kanan); kartu titik pantau = *feed* |
| RR7 | **Tabel di desktop, daftar/kartu di HP.** Tabel perbandingan lebar tidak cocok di layar sempit; gulir menyamping boleh untuk tabel besar asalkan jelas ada isi di luar layar. Tabel data dikecualikan dari aturan reflow WCAG | [Baymard: product tables vs lists][baymard-tables], [NN/g: Mobile Tables][nn-mtables], [W3C: Understanding 1.4.10 Reflow][w3-reflow] | Sentinel S1–S4: tabel 4 baris di desktop; daftar baris di HP. Rekap: tabel tindakan di desktop dan cetak; kartu di HP |
| RR8 | **Grafik memakai posisi dan panjang (batang, garis).** Hindari pai, *gauge*, dan *radar*. Warna untuk kategori, bukan besaran. Buang ikon dekoratif agar angka menonjol | [NN/g: Dashboards and preattentive attributes][nn-preatt] | Grafik batang mingguan + garis batas; tanpa *gauge* untuk muka air (pakai skala garis lurus seperti D01) |
| RR9 | **Navigasi terlihat, bukan tersembunyi.** Navigasi tersembunyi dipakai jauh lebih jarang (57% vs 86% pada kombinasi). Tab bar cocok untuk 4–5 tujuan. Di desktop jangan memakai pola HP (hamburger, ikon tanpa label) | [NN/g: Hamburger Menus Hurt UX][nn-hamburger], [NN/g: Mobile Navigation Patterns][nn-navpat], [NN/g: Mobile First Is Not Mobile Only][nn-mfnmo] | HP: tab bawah 3–4 tujuan per peran (D03b tetap). Desktop: navigasi samping kiri berlabel. Tidak ada hamburger |
| RR10 | **Ikon selalu disertai label teks yang terlihat**, bukan hanya *tooltip* | [NN/g: Icon Usability][nn-icons] | Semua tab, tombol, dan ubin modul memakai ikon + kata |
| RR11 | **Untuk literasi rendah:** poin utama di atas, satu kolom, kalimat pendek dan kata sehari-hari, menu linear, tanpa teks yang bergerak atau berubah. Pembaca literasi rendah membaca kata per kata dan melewati teks padat | [NN/g: Writing for Lower-Literacy Users][nn-literacy], [NN/g: Legibility, Readability, Comprehension][nn-readability] | Kartu peringatan: lencana + judul ≤4 kata + satu kalimat tindakan (D03). Istilah "batas", bukan "ambang" (D03) |
| RR12 | **Satu hal per halaman di formulir.** Memudahkan pemulihan galat, pemakaian di HP, dan menyimpan jawaban di tengah jalan; lebih mudah bagi pengguna yang kurang percaya diri | [GOV.UK: Structuring forms][gov-forms], [GOV.UK: One thing per page][gov-onething] | Sensus per langkah (D03) dipertahankan. Di desktop langkahnya tetap sama, hanya lebih lebar |
| RR13 | **Target sentuh ≥48 px dengan jarak ≥8 px.** WCAG 2.2 AA minimal 24×24 CSS px (2.5.8); AAA 44 (2.5.5); Apple 44 pt; Material 48 dp (±9 mm) | [W3C: Understanding 2.5.8][w3-target], [Apple HIG: Buttons][apple-buttons], [Google: Touch target size][google-touch] | Batas bawah Tarupala 48 px; tombol utama 56 px; penghitung sensus 72 px (D03). Lebih ketat dari AA karena pemakaian di lapangan |
| RR14 | **Kontras:** teks ≥4,5:1, teks besar ≥3:1 (1.4.3); batas komponen dan grafik penting ≥3:1 (1.4.11); warna tidak boleh menjadi satu-satunya penanda (1.4.1) | [W3C: 1.4.3][w3-contrast], [W3C: 1.4.11][w3-nontext], [W3C: 1.4.1][w3-color] | Kuning/Merah selalu kata + bentuk (D01). Titik warna tanpa kata (seperti contoh brandsheet hlm. 12) tidak dipakai |
| RR15 | **Reflow di 320 px tanpa gulir dua arah**, kecuali tabel data, peta, dan grafik | [W3C: Understanding 1.4.10 Reflow][w3-reflow] | Semua layar, termasuk alat admin, harus jalan di HP 360 px |
| RR16 | **Satu tangan:** sekitar separuh pemakaian HP memakai satu tangan, dan ibu jari menangani sebagian besar ketukan. Aksi utama di bagian bawah dan target besar. Cara memegang berubah menurut tugas, jadi jangan dogmatis | [Hoober, UXmatters 2013][hoober], [Smashing: The Thumb Zone][smashing-thumb], [Osmani: Touch-friendly design][osmani] | Tombol utama menempel di bawah (sensus, tutup peringatan). Tab bawah di HP |
| RR17 | **HP murah dan sinyal lemah:** bangun dengan *progressive enhancement*; uji di perangkat lemah. Aplikasi satu halaman sulit pulih saat jaringan terputus | [GOV.UK: Progressive enhancement][gov-pe] | Isian sensus disimpan di HP sebelum dikirim (P1, K7). Setiap layar data menampilkan "Diperbarui HH.MM" dan keadaan luring yang jelas |
| RR18 | **Sinar matahari:** di luar ruangan, perbedaan warna yang halus (pastel, abu muda di atas putih) hilang; hanya perbedaan kontras besar yang bertahan. Bukti ini lebih lemah (riset akademik, bukan pedoman platform) | [Waterloo, GI 2026 (PDF)][waterloo-sun], [engrXiv: UI untuk luar ruangan][engrxiv-sun] | Layar petugas tidak mengandalkan latar tipis untuk makna. Teks sekunder minimal `#4A5560`. Diuji di bawah matahari saat gladi |
| RR19 | **Proyektor:** aturan praktis tinggi huruf minimal 1/50 tinggi layar (mutlak) dan ±1/25 untuk nyaman; 20 pt sebagai batas bawah teks proyeksi. Ini aturan praktis AV, bukan standar | [ProAV: Projection rules][proav], [UF/IFAS WC104][ufifas] | Panggung 768 px: teks apa pun ≥18 px (±1/43); yang harus terbaca dari baris belakang (lencana, judul peringatan, angka) ≥30 px (±1/25) |

Catatan mutu sumber: artikel NN/g tentang konten mobile (2011, diperbarui 2016) dan *progressive disclosure* (2006) sudah lama, tetapi masih dirujuk NN/g sendiri. Angka genggaman HP berasal dari Hoober (2013) lewat sumber kedua. Panduan Baymard untuk tabel di HP hanya terbaca ringkasannya (sebagian berbayar).

---

## 3. Matriks peran × layar

Dasar hak akses: `x-roles` di kontrak (K33). **●** = layar awal · **T** = ada di tab/navigasi utama · **✓** = bisa dibuka dari layar lain · **—** = tidak ada (403 dari API atau sengaja tidak ditampilkan).

| ID | Layar | P | Pengurus (`manager`) | ICS (`ics_officer`) | Petugas (`field_officer`) | Admin (`tarupala_admin`) |
|---|---|---|---|---|---|---|
| L-U1 | Masuk | P0 (sederhana, K45) | ✓ | ✓ | ✓ | ✓ |
| L-U2 | Akun dan keluar | P0 | ✓ | ✓ | ✓ | ✓ |
| L-B1 | Beranda | P0 | **●** T | ✓ | — | ✓ (dan di panggung) |
| L-B2 | Beranda petugas | P0 | — | — | **●** T | — |
| L-A1 | Daftar peringatan | P0 | T | T | T | T |
| L-A2 | Rincian peringatan | P0 | ✓ | ✓ | ✓ (tanpa pesan, K46) | ✓ |
| L-A3 | Tutup / tandai ditangani | P1 | ✓ | ✓ | — (K33) | ✓ (juga pemberitahuan) |
| L-A4 | Catat hasil cek / tindakan | P1 | ✓ | ✓ | ✓ | ✓ |
| L-C1–L-C4 | Sensus per langkah | P0 | ✓ (tombol "Isi sensus", D03b) | ✓ | T | ✓ |
| L-C5 | Sensus: tersimpan / terkirim | P0 hasil, P1 antrean | ✓ | ✓ | ✓ | ✓ |
| L-C6 | Riwayat sensus | P1 | ✓ | ✓ | ✓ | ✓ |
| L-G1 | Grafik kumbang | P0 | T | T | ✓ (dari Beranda, bukan tab; D03b) | T |
| L-G2 | Grafik hujan dan air gambut | P1 | ✓ (di dalam Grafik) | ✓ | ✓ | ✓ |
| L-R1 | Rekap bulanan | P0 | T | **●** T | — | T |
| L-R2 | Rekap versi cetak | P0 | ✓ | ✓ | — | ✓ |
| L-R3 | Berkas PDF rekap | P1 | ✓ | ✓ | — | ✓ |
| L-N1 | Pesan WhatsApp | P0 | ✓ | ✓ | — (K46) | ✓ |
| L-S1 | Batas peringatan (pengaturan) | P0 baca, P1 ubah | ✓ baca | — | — | ✓ ubah |
| L-S2 | Penerima pesan | P1 | ✓ | — | — | ✓ |
| L-S3 | Pengguna | P1 | ✓ (hanya buat ICS/petugas) | — | — | ✓ |
| L-D1 | Panel peragaan | P0 | — | — | — | **●** saat `demo_mode` |
| L-D2 | Perangkat | P0 baca, P1 ubah | — | — | — | T (● di luar peragaan) |
| L-D3 | Blok dan titik pantau | P0 baca, P1 ubah | — | — | — | T |
| L-D4 | Kesehatan sistem | P1 | — | — | — | T |
| — | Mode panggung | P1 (P0 hanya bila cukup kelas CSS di `<html>`, K43) | (berlaku untuk L-B1, L-A2, L-G1, L-R1 di akun pengurus yang dipakai di laptop proyektor, K45) |||||

**Tab per peran di HP** (D03b dipertahankan; admin baru):

| Peran | Tab bawah HP | Navigasi samping desktop (urutan sama + tambahan) |
|---|---|---|
| Pengurus | Beranda · Peringatan · Grafik · Rekap | + Pesan · Pengaturan (Batas, Penerima, Pengguna) |
| ICS | Rekap · Peringatan · Grafik | + Pesan · Riwayat sensus |
| Petugas | Beranda · Sensus · Peringatan | (sama; desktop jarang dipakai petugas [A]) |
| Admin | Peragaan · Perangkat · Peringatan · Lainnya | Peragaan · Beranda · Peringatan · Grafik · Rekap · Pesan · Perangkat · Blok & titik · Kesehatan · Pengaturan |

"Lainnya" untuk admin adalah halaman daftar berlabel, bukan menu tersembunyi, karena admin punya >5 tujuan (RR9). Admin satu-satunya peran yang dirancang dengan >4 tab.

---

## 4. Kartu per layar

Setiap kartu memuat: status mockup (D06 atau spesifikasi saja), untuk siapa, konteks, data, prioritas informasi (a = terlihat langsung, b = satu ketukan, c = langsung hanya di desktop), lalu keputusan HP, desktop, dan panggung. Contoh nilai diambil persis dari `components.examples`. Waktu ditampilkan WIB (02:12:31Z → 09.12). Angka satu desimal di semua tempat; dua desimal hanya di blok "angka asli sistem" (D02).

### 4.0 Keadaan bersama (berlaku untuk semua layar data)

| Keadaan | Data | Tampilan |
|---|---|---|
| Memuat pertama | — | Kerangka abu tanpa animasi berkedip (RR11) |
| Diperbarui | `server_time` (overview) atau waktu respons terakhir | Baris kecil "Diperbarui 09.20" di kepala layar. Hanya `getOverview` yang di-polling tiap 3 detik (K34); layar lain dimuat ulang saat data terkait di `overview` berubah (K43). Angka yang berubah tidak dianimasikan |
| Luring / server tak terjangkau | galat jaringan | Pita netral "Tidak tersambung. Data terakhir 09.20." Data lama tetap tampil (RR17). Bukan Kuning/Merah |
| Sesi habis | 401 `unauthenticated` | Kembali ke L-U1 dengan pesan netral; isian sensus yang belum terkirim tetap tersimpan |
| Tidak boleh | 403 `forbidden` | Layar tidak ditampilkan di navigasi peran itu (matriks Bagian 3), jadi 403 seharusnya tidak terlihat |
| Galat isian | 422 `errors[]` | Pesan di bawah kolom yang salah, dengan kata-kata biasa |
| Mode peragaan | `demo_mode: true` | Lencana netral "PERAGAAN" di kepala (D03) |
| Kosong | daftar kosong | Kalimat netral + motif pola sentinel kecil, mis. "Tidak ada peringatan terbuka." |

---

### L-U1 — Masuk (P0 sederhana, K45)

- **Mockup:** spesifikasi saja
- **Untuk siapa:** semua peran; masuk dengan nomor HP dan kata sandi. **Login P0 dalam bentuk sederhana** (nomor HP + kata sandi, sesi K30), karena navigasi per peran butuh `getMe.role`. Kelola pengguna (L-S3) tetap P1 (K45).
- **Konteks:** sekali per 7 hari per perangkat (sesi K30); petugas mungkin masuk di kebun dengan sinyal lemah [A].
- **Data:** `login` (`phone_e164`, `password`) → cookie; lalu `getMe` → `user.role`, `cooperatives[]` (contoh `MeManager`: "Pengurus Contoh", `manager`, "KUD Percontohan Tarupala", `demo_mode: true`). Sekali muat.
- **Prioritas:** (a) kolom nomor HP, kata sandi, tombol Masuk; (b) —; (c) —.
- **HP:** satu kolom, `inputmode="tel"`, tombol 56 px. Logo lockup bertumpuk + pola sentinel di latar hijau tua bagian atas (permukaan tanpa data, Bagian 6).
- **Desktop:** sama, kartu selebar ±400 px di tengah; motif boleh memenuhi sisi kiri.
- **Panggung:** tidak ditampilkan saat peragaan; masuk dilakukan sebelum kelas mulai. **Peragaan (K45):** laptop proyektor masuk sebagai **pengurus** + Mode panggung; HP presenter masuk sebagai **admin** (panel peragaan L-D1) dan mengisi sensus.
- **Catatan:** setelah masuk, arahkan ke layar awal per peran (matriks Bagian 3). Bila `cooperatives` >1 (hanya mungkin untuk admin [A]), tampilkan pilihan koperasi.

### L-U2 — Akun dan keluar (P0)

- **Mockup:** spesifikasi saja
- **Untuk siapa:** semua peran; melihat siapa yang masuk dan keluar.
- **Data:** `getMe` (`user.name`, `role`), `logout`.
- **HP:** di tab "Lainnya" (admin) atau ikon akun berlabel di kepala. **Desktop:** nama + peran di bagian bawah navigasi samping.

---

### L-B1 — Beranda (pengurus, admin, panggung)

- **Mockup:** ya (D06) — desktop dan panggung; HP sudah ada di v3
- **Untuk siapa:** pengurus (layar awal) dan admin; tugasnya **"apa yang harus dicek sekarang, dan bagaimana keadaan kebun?"**
- **Konteks:** pengurus membukanya dari HP setelah pesan WhatsApp masuk, atau dari PC kantor koperasi (Wi-Fi kantor [H] di `PRODUCT.md`); harian sampai mingguan [A]. Di peragaan: laptop ke proyektor dengan akun pengurus + Mode panggung (K45), diperbarui terus selama ±3 menit.
- **Data:** `getOverview`, **polling 3 detik** (K34). Field:
  - `open_alerts.count_by_level` (`red: 1, yellow: 2, info: 0`) dan `open_alerts.items[]` (`level`, `type`, `title`, `block_code`, `monitoring_point_code`, `involves_simulated`). Contoh: Merah "Sensus blok B3: 6,0 pokok terserang/ha (ambang 5)", Kuning G1 37 cm, Kuning tangkapan 10,3 (`involves_simulated: true`).
  - `catch` (`week: 2026-W51`, `avg_per_trap: 10.25` → tampil 10,3, `threshold: 10`, `sentinels_counted: 4`, `offline_points: []`).
  - `points[]` (S1 13 `above_threshold: true` fisik; S2 9, S3 10, S4 9 `is_simulated: true`; H1 `today_mm 1.0`, `week_to_date_mm 3.4`; G1 `depth_cm 37.0`, `zone: near_limit`; `is_offline` dan `last_reading_at` per titik).
  - `latest_notifications[]` (maks. 5; contoh `rendered_text` Kuning tangkapan, `channel: preview`, `status: sent`). Untuk `field_officer` selalu larik kosong (K46), tetapi petugas tidak memakai layar ini.
  - `demo_mode`, `server_time`.
  - Grafik kecil di desktop: `getCatchWeeklySeries?weeks=9` (P0), sekali muat + muat ulang saat `catch.avg_per_trap` berubah [A].
- **Prioritas informasi:**
  - (a) Judul "N hal perlu dicek", kartu peringatan Merah dulu (lencana kata+bentuk, judul pendek, satu kalimat tindakan, lencana SIMULASI bila perlu); keadaan kebun 3 baris: Kumbang 10,3 ekor (batas 10, SIMULASI), Hujan 1,0 mm hari ini, Air gambut 37 cm (mendekati batas).
  - (b) Rincian peringatan (L-A2); angka per sentinel (L-G1); pesan WhatsApp (L-N1 atau lipatan di L-A2); hujan minggu ini 3,4 mm.
  - (c) Grafik 9 minggu kecil, tabel 6 titik pantau (kode, blok, nilai, fisik/simulasi, data terakhir), panel "Pesan terakhir".
- **HP (360):** sama dengan v3 `1-beranda.png`: satu kolom, kartu peringatan → "Keadaan kebun" → tombol garis "Isi sensus" → tab bawah. Bila ada titik offline, baris kecil netral "S2 tidak mengirim data sejak 09.12" di bawah keadaan kebun (P1 `device_offline`). Bila `count_by_level` semuanya 0: "Tidak ada yang perlu dicek" + keadaan kebun tetap tampil.
- **Desktop (≥1280):** navigasi samping kiri. Isi dua kolom dengan pola panel pendukung (RR6), lebar ±2/3 + 1/3:
  - Kiri: "N hal perlu dicek" (kartu sama dengan HP) lalu "Keadaan kebun" sebagai 3 ubin modul berdampingan (Kumbang, Hujan, Gambut) dengan grafik batang kecil di ubin Kumbang dan skala lurus 0–50 cm di ubin Gambut (D01).
  - Kanan: "Pesan terakhir" (1–3 pratinjau, label "pratinjau, tidak lewat WhatsApp" bila `channel: preview`, status `failed` ditampilkan dengan kata) dan "Titik pantau" (tabel 6 baris).
  - **Alasan perbedaan:** RR4 (ruang dipakai untuk menampilkan lebih banyak), RR6 (panel pendukung), RR7 (tabel di desktop), dan K28 (pratinjau selalu tampil di dasbor).
- **Panggung (1366×768, Mode panggung, P1 — K43):** tanpa navigasi samping; kepala hijau tua berisi logo, nama koperasi, "Diperbarui 09.20", lencana PERAGAAN. Tiga zona tanpa gulir: (1) kiri "Perlu dicek", kartu besar dengan judul ≥30 px; (2) tengah "Kumbang minggu ini": 10,3 / batas 10 besar + 4 batang per sentinel berlabel SIMULASI; (3) kanan "Pesan terakhir": satu pesan terbaru dengan teks ≥20 px (cukup untuk baris depan; dibacakan presenter). Air gambut dan hujan menjadi pita bawah. Peringatan yang baru muncul diberi lencana netral "BARU" selama ±10 detik, tanpa animasi kedip (RR11). **Alasan:** langkah 2–5 peragaan terjadi di layar ini; penonton harus melihat sebab (angka) dan akibat (peringatan + pesan) sekaligus, tanpa presenter mengetuk ke rincian.

### L-B2 — Beranda petugas

- **Mockup:** spesifikasi saja
- **Untuk siapa:** petugas lapangan (layar awal); **"apa yang harus saya kerjakan hari ini?"**
- **Konteks:** HP murah 360 px di kebun, satu tangan, sinyal lemah, mungkin di bawah matahari (`PRODUCT.md`). Dibuka saat pesan WhatsApp masuk atau saat jadwal sensus [A].
- **Data:** `getOverview` (polling 3 detik saat layar terlihat; berhenti saat tab tersembunyi [A], tidak mengubah K34): `open_alerts.items[]`, `points[]` hanya untuk keadaan offline. **Petugas tidak melihat teks pesan (K46):** untuk `field_officer`, `latest_notifications` selalu larik kosong, jadi layar ini tidak punya bagian pesan.
- **Prioritas:** (a) kartu besar "Isi sensus", daftar peringatan terbuka (judul pendek + tindakan); (b) rincian peringatan (L-A2) dan "Catat hasil cek" (L-A4); (c) —.
- **HP:** sama dengan v3 `11-petugas-beranda.png`, **dengan satu koreksi:** teks "Terakhir diisi 20 hari lalu" tidak punya sumber data di P0. **P0: tanpa teks "Terakhir diisi"**; kartu cukup berbunyi "Isi sensus". **P1:** dihitung dari `listCensusSurveys` (K46). Tidak ada field baru di `Block`.
- **Desktop:** satu kolom selebar maks. ±720 px. Tidak ada isi tambahan, karena petugas tidak punya data lain yang relevan untuk tugasnya. Ini contoh di mana "isi sama" memang tepat.
- **Panggung:** tidak dipakai.

---

### L-A1 — Daftar peringatan

- **Mockup:** ya (D06) — desktop, bersama L-A2 (daftar–rincian); HP sudah ada di v3
- **Untuk siapa:** semua peran; **melihat semua peringatan dan pemberitahuan, terbuka maupun selesai.**
- **Konteks:** pengurus/ICS di HP atau PC; ICS memeriksa yang belum ditutup menjelang rekap [A].
- **Data:** `listAlerts?status=open&status=acknowledged` (tab "Terbuka") dan `?status=resolved` (tab "Selesai"), `limit` + `before` untuk halaman berikutnya. Field `AlertSummary`: `level`, `type`, `status`, `title`, `block_code`, `monitoring_point_code`, `opened_at`, `last_triggered_at`, `trigger_count`, `involves_simulated` (contoh `AlertSummaryCatchYellow`). Sekali muat + muat ulang saat `overview.open_alerts` berubah [A]. Daftar tidak memuat `evidence` (usulan D03 yang sudah disetujui arahnya).
- **Prioritas:** (a) lencana tingkat, judul pendek, kalimat tindakan, SIMULASI, waktu dibuka; (b) rincian (L-A2); (c) kolom "status" (terbuka/ditangani), "dipicu N kali", "terakhir dipicu" di daftar desktop.
- **HP:** kartu D03, urut Merah → Kuning → pemberitahuan (netral, tanpa warna status). Pemberitahuan `info` dikelompokkan di bawah dengan judul "Pemberitahuan" agar Kuning/Merah tetap langka (`PRODUCT.md` prinsip 4). Saring tingkat dengan tombol segmen berlabel.
- **Desktop:** pola **daftar–rincian** (RR6): daftar ±40% kiri, rincian L-A2 ±60% kanan; peringatan pertama langsung terbuka. Daftar menampilkan kolom tambahan dari `AlertSummary` yang sudah ada (status, jumlah pemicu). **Alasan:** pengurus/ICS di desktop membandingkan dan menutup beberapa peringatan berurutan (RR5); bolak-balik daftar ↔ rincian adalah biaya yang tidak perlu di layar lebar (RR4).
- **Panggung:** tidak dipakai sebagai layar tersendiri (daftar sudah ada di L-B1).

### L-A2 — Rincian peringatan

- **Mockup:** ya (D06) — desktop, di panel kanan L-A1; HP sudah ada di v3
- **Untuk siapa:** semua peran; **"apa yang harus dilakukan, kenapa muncul, dan apa yang sudah dikerjakan?"**
- **Konteks:** pengurus membuka dari pesan WhatsApp ("Rincian di dasbor Tarupala"); petugas membuka sebelum turun ke blok.
- **Data:** `getAlert` (contoh `AlertDetailCatchYellow`). Dipakai: `level`, `type`, `title`, `involves_simulated`, `opened_at` (09.12), `trigger_count` (1), `period_key` (2026-W51), `evidence` (`avg_per_trap 10.25`, `thresholds.catch_yellow_per_trap_week 10`, `points[]` S1 13 fisik, S2 9, S3 10, S4 9 simulasi, `top_point S1`, `offline_points`, `low_coverage`), `latest_evidence`, `escalated_at`, `acknowledged_*`, `resolved_*`, `resolution_note`, `actions[]`, `notifications[]` (`rendered_text`, `channel`, `status`, `recipient.role_label`; **larik kosong untuk `field_officer`, K46**). Sekali muat; **dimuat ulang saat data terkait di `overview` berubah (K34, K43)**, mis. `open_alerts.items[]` peringatan ini berubah tingkat atau `last_triggered_at`. Tidak ada polling sendiri; naik tingkat Kuning→Merah gambut di langkah 5 tetap terlihat lewat `overview`.
- **Prioritas:**
  - (a) Lencana tingkat + SIMULASI, judul pendek, kotak "Yang harus dilakukan" (dari peta `type` D03), satu angka utama dengan batas (10,3 / batas 10), waktu dibuka, status (terbuka/ditangani/selesai). Untuk petugas: "Pengurus yang menutup peringatan ini." + tombol "Catat hasil cek" (D03b).
  - (b) Lipatan "Angka per perangkap" (`evidence.points`), "Angka saat dibuat dan terakhir" (`evidence` vs `latest_evidence`, `trigger_count`, nilai asli 10,25), "Pesan yang dikirim" (`notifications[]`; tidak tampil untuk petugas karena lariknya kosong, K46), "Tindakan yang dicatat" (`actions[]`).
  - (c) Di desktop dan panggung semua lipatan (b) terbuka secara bawaan.
- **HP:** v3 `2-peringatan-rincian.png` + lipatan baru "Tindakan yang dicatat" (data `actions[]` sudah ada di kontrak, belum digambar di v3). Tombol utama menempel di bawah: "Sudah dicek, tutup" (pengurus/ICS, P1) atau "Catat hasil cek" (petugas, P1). Saat P1 belum jadi: tanpa tombol, teks "Laporkan hasil cek ke pengurus" (D03b).
- **Desktop:** dua kolom di panel kanan L-A1: kiri "Yang harus dilakukan" + angka + tindakan; kanan "Angka per perangkap" (tabel) + "Pesan yang dikirim" (teks utuh). Formulir tutup (L-A3) tampil di bawah, tidak di layar terpisah. **Alasan:** RR3 (isi yang dibutuhkan semua pengguna di layar lebar tidak perlu dilipat), RR5, RR7.
- **Panggung:** angka utama ≥64 px, tabel per perangkap, teks pesan ≥20 px; tombol "Perbesar pesan" (D02) tetap ada untuk dibacakan.

### L-A3 — Tutup peringatan / tandai sedang ditangani (P1)

- **Mockup:** spesifikasi saja
- **Untuk siapa:** pengurus, ICS, admin; **menutup peringatan dengan catatan yang masuk rekap ISPO.**
- **Konteks:** di kantor setelah laporan petugas, atau di kebun [A].
- **Data:** `resolveAlert` (`resolution_note` wajib, `action` opsional: `action_type`, `performed_at`, `quantity`, `unit`, `description`); `acknowledgeAlert` (tanpa isi). Galat `alert_already_resolved`, `auto_resolve_only` (pemberitahuan: hanya admin).
- **Prioritas:** (a) pilihan cepat + kolom catatan (wajib), tombol "Tutup peringatan"; (b) "Catat juga sebagai tindakan" (jenis, jumlah, satuan); (c) —.
- **HP:** layar penuh seperti v3 `3-peringatan-tutup.png`. Tombol "Sedang ditangani" (acknowledge) sebagai tombol garis sekunder di L-A2.
- **Desktop:** formulir di dalam panel rincian (L-A2), tanpa pindah layar.
- **Panggung:** tidak dipakai dalam skenario 6 langkah.

### L-A4 — Catat hasil cek / tindakan (P1)

- **Mockup:** spesifikasi saja
- **Untuk siapa:** semua peran, terutama petugas; **mencatat apa yang sudah dikerjakan di kebun.**
- **Konteks:** di kebun, HP, satu tangan.
- **Data:** `createAction` (`action_type` mis. `inspection`, `larvae_collection`, `pheromone_replaced`; `alert_id` bila dari peringatan; `block_id`; `quantity`; `unit`; `description`; `performed_at`). Contoh nilai dari `MonthlyReportDemo.actions`: "Cek pucuk tanaman di sekitar sentinel S1.", 4 pokok berlubang; 37 larva.
- **Prioritas:** (a) jenis tindakan sebagai tombol besar berlabel, catatan, Simpan; (b) jumlah + satuan; (c) —.
- **HP:** v3 `13-petugas-catat-hasil-cek.png`. Juga bisa dibuka tanpa peringatan (mis. feromon diganti, menutup pengingat `pheromone_due`) dari Beranda petugas. **Desktop:** sama, satu kolom. **Panggung:** —.

---

### L-C1–L-C4 — Sensus per langkah (P0)

- **Mockup:** spesifikasi saja
- **Untuk siapa:** petugas (tab), pengurus/ICS/admin (tombol); **mencatat hasil hitung kerusakan satu blok.** Isian inilah yang memicu Merah (04 prinsip 1).
- **Konteks:** kebun, HP murah, sinyal lemah atau tidak ada, satu tangan, mungkin di bawah matahari; per blok tiap ±30 hari (`census_interval_days: 30`). Di peragaan: presenter mengisi dari HP (langkah 3).
- **Data:** `listBlocks` (sekali muat, disimpan di HP; contoh `BlockB3`: "B3", "Blok 3 (berbatasan kebun tua)", 25 ha, `peat`; fixture B3–B6) → `submitCensusSurvey` (`id` UUID dari HP, `block_id`, `surveyed_at`, `palms_observed` 136, `palms_attacked` 6, `area_observed_ha` 1, `fronds_observed` 0, `fronds_damaged` 0, `notes`, `client_created_at`). Respons `CensusSurvey` (`attacked_palms_per_ha` 6.0, `damaged_frond_pct` null, `received_at`). Galat `census_id_conflict` (409), `validation_error` (422).
- **Prioritas:** (a) satu pertanyaan per langkah dengan penghitung −/+ dan langkah "2 dari 4"; (b) catatan bebas; (c) —.
- **HP:** v3 layar 4–6 dipertahankan (RR12, RR13, RR16). Hasil otomatis "6,0 pokok terserang per ha" tampil netral di langkah periksa. **Batas 5 tidak ditampilkan ke petugas**, karena `getSettings` tidak boleh dibaca `field_officer`; bila perlu, lihat usulan U-3.
- **Desktop:** langkah yang sama, kartu selebar ±560 px di tengah. Tidak digabung menjadi satu formulir panjang, agar petugas dan pengurus mengenali alur yang sama di perangkat mana pun (konsistensi, RR1). Papan ketik angka diizinkan langsung di kolom angka.
- **Panggung:** tidak diproyeksikan; presenter mengisi di HP, hasilnya (Merah) terlihat di L-B1.

### L-C5 — Sensus tersimpan di HP / terkirim

- **Mockup:** spesifikasi saja
- **Untuk siapa:** pengisi sensus; **memastikan isian tidak hilang.**
- **Data:** P0: respons `submitCensusSurvey` (`received_at`, `attacked_palms_per_ha`). P1: antrean lokal (IndexedDB, K7) dengan isian yang belum terkirim; kiriman ulang aman karena `id` idempoten.
- **Prioritas:** (a) status dengan kata ("Terkirim 09.14" atau "Tersimpan di HP, belum terkirim"), tombol "Coba kirim sekarang"; (b) daftar isian yang menunggu (P1); (c) —.
- **HP:** v3 `7-sensus-tersimpan-di-hp.png` (netral, bukan Kuning). Tambah layar "Terkirim" sederhana dengan tombol "Isi blok lain" dan "Kembali ke beranda". **Desktop:** sama.

### L-C6 — Riwayat sensus (P1)

- **Mockup:** spesifikasi saja
- **Untuk siapa:** semua; **melihat blok mana yang sudah dan belum disensus.**
- **Data:** `listCensusSurveys` (`block_id` opsional, `limit`, `before`); field `block_code`, `surveyed_at`, `palms_observed`, `palms_attacked`, `attacked_palms_per_ha`, `damaged_frond_pct`, `surveyor.name`, `received_at`.
- **HP:** daftar kartu per isian. **Desktop:** tabel (RR7). **Panggung:** —.

---

### L-G1 — Grafik kumbang (P0)

- **Mockup:** spesifikasi saja
- **Untuk siapa:** pengurus, ICS, admin (tab); petugas lewat tautan (D03b). **"Apakah tangkapan naik, dan sentinel mana yang paling banyak?"**
- **Konteks:** rapat pengurus, persiapan rekap; peragaan (layar 15 v3).
- **Data:** `getCatchWeeklySeries?weeks=9` (default 12). Field: `threshold` 10, `weeks[]`, `average[]`, `sentinels[]` (`code`, `is_simulated`, `values[]`). Contoh tiga minggu terakhir dari `MonthlyReportDemo.catch_weekly`: rata-rata 5,5 · 12,5 · 10,3; S1 6 · 17 · 13; S2–S4 simulasi. Sekali muat + muat ulang saat `overview.catch.avg_per_trap` berubah [A].
- **Prioritas:** (a) angka minggu ini + batas, grafik batang rata-rata dengan garis batas, label langsung puncak dan minggu ini, lencana SIMULASI; (b) angka per minggu (ketuk batang), daftar per perangkap minggu ini; (c) grafik per sentinel (4 garis kecil berdampingan) dan tabel minggu × sentinel.
- **HP:** v3 `10-grafik-kumbang.png` (RR8). Tambahan: tombol teks "Lihat sebagai tabel" (aksesibilitas, D03b).
- **Desktop:** grafik rata-rata lebar di atas; di bawahnya **4 grafik kecil per sentinel dengan sumbu sama** (S1 fisik, S2–S4 berlabel SIMULASI) dan tabel minggu × sentinel. **Alasan:** data per sentinel per minggu sudah ada di respons (`sentinels[].values`); di HP 4 grafik tidak terbaca di 360 px, di desktop muat (RR4, RR7).
- **Panggung:** v3 `15-proyektor-grafik.png`, ditambah tabel per sentinel minggu ini di kanan agar alasan K16 ("yang dibaca sistem adalah kebun, bukan satu ember") terlihat: S1 13, S2 9, S3 10, S4 9 → rata-rata 10,3.

### L-G2 — Grafik hujan dan air gambut (P1)

- **Mockup:** spesifikasi saja
- **Untuk siapa:** pengurus, ICS, admin; **melihat curah hujan harian dan muka air gambut dari waktu ke waktu.**
- **Data:** `getRainDailySeries?days=30` (`days[]`, `gauges[]`: H1 `values_mm` 0,0 · 2,4 · 1,0; `is_simulated`). `getPeatDepthSeries?monitoring_point_id=…&hours=48` (G1, `warning_line_cm` 35, `max_depth_cm` 40, `readings[]` 36,0 → 37,0). Sekali muat; **dimuat ulang saat data terkait di `overview` berubah (K34, K43)**, mis. nilai `points[]` G1 (`depth_cm`) atau H1 berubah. Tidak ada polling sendiri; langkah 5 peragaan tetap terlihat lewat `overview`.
- **Prioritas:** (a) angka terkini + grafik; (b) nilai per hari/jam; (c) dua grafik berdampingan.
- **HP:** bagian kedua dan ketiga di halaman Grafik (di bawah Kumbang), judul dengan ubin modul Hujan (biru) dan Gambut (cokelat). Grafik gambut: garis, sumbu kedalaman ke bawah, garis 35 dan 40 cm putus-putus berlabel; **tanpa Kuning/Merah di grafik** (D01: zona adalah status bacaan, peringatannya tampil terpisah).
- **Desktop:** Kumbang, Hujan, Gambut sebagai tiga panel dalam satu halaman. **Panggung:** panel Gambut dibesarkan saat langkah 5 [A].
- **P0 tanpa L-G2:** baris Hujan dan Air gambut di L-B1 menampilkan nilai dari `getOverview` saja dan tidak bisa diketuk (jangan membuat tautan ke layar kosong).

---

### L-R1 — Rekap bulanan (P0)

- **Mockup:** spesifikasi saja
- **Untuk siapa:** ICS (layar awal), pengurus, admin; **"apakah pemantauan bulan ini berjalan, ditindaklanjuti, dan tercatat?"**
- **Konteks:** ICS di kantor menjelang laporan ISPO; bulanan; laptop/PC lebih mungkin [A] (RR5). Langkah 6 peragaan.
- **Data:** `getMonthlyReportData?period=2026-12` (contoh `MonthlyReportDemo`): `summary` (`alerts_total` 4, `alerts_resolved` 1, `alerts_unresolved` 3, `actions_total` 2, `census_total` 1, `catch_total` 113, `rain_total_mm` 58,6), `alerts[]` dengan `follow_up` + `resolution_note`, `actions[]`, `census_surveys[]`, `catch_weekly`, `cooperative` (nama, Kampar, Riau, 100 ha), `generated_at`. Sekali muat.
- **Prioritas:**
  - (a) Bulan, 3 angka (4 peringatan, 2 tindakan, 1 sensus), "1 dari 4 peringatan sudah ditutup", daftar "Belum ditutup", tombol unduh/cetak.
  - (b) Rincian tiap peringatan dengan catatan penutupan; daftar tindakan; daftar sensus; total tangkapan 113 dan hujan 58,6 mm.
  - (c) Tabel peringatan, tindakan, dan sensus lengkap dalam satu halaman; grafik mingguan.
- **HP:** v3 `8-rekap-bulanan.png` / `14-ics-rekap.png`, **ditambah** bagian (b) di lipatan. Koreksi terhadap D03: "Total tangkapan 113 dan hujan 58,6 mm hanya di PDF" menyalahi RR1. Keduanya cukup ditaruh di satu lipatan "Angka lain bulan ini".
- **Desktop:** halaman bergaya dokumen (arah A "Tenang–laporan" D02): ringkasan di atas, lalu tabel Peringatan (tingkat, judul, dibuka, status tindak lanjut, catatan), Tindakan (tanggal, jenis, blok, jumlah, oleh), Sensus, dan grafik mingguan. **Alasan:** RR5 dan RR7. Ini juga menjawab pertanyaan terbuka D03b no. 2 (isi audit untuk ICS) tanpa membuat layar khusus ICS: isinya sama untuk semua peran yang boleh, hanya lebih lengkap di layar lebar.
- **Panggung:** ringkasan + "Belum ditutup" + tombol "Lihat versi cetak" (L-R2) besar. Peragaan langkah 6 cukup sampai di sini lalu membuka L-R2/L-R3.

### L-R2 — Rekap versi cetak (P0)

- **Mockup:** spesifikasi saja
- **Untuk siapa:** ICS, pengurus; **mencetak rekap dari browser** (01 §3e P0).
- **Data:** sama dengan L-R1.
- **Tampilan:** satu ukuran, A4 tegak, hitam-putih aman (lencana kata+bentuk, RR14). Kop: logo lockup horizontal (brandsheet hlm. 7: "header dashboard, kop makalah, dan laporan"), nama koperasi, periode, waktu dibuat. Lengkung pelindung sebagai pemisah bagian (hlm. 10). Peringatan yang terbuka di akhir bulan tertulis "belum ditindaklanjuti" (K22). Label "simulasi" pada data simulasi. Isi rinci mengikuti `06-rekap-ispo.md` (belum ada).

### L-R3 — Berkas PDF rekap (P1)

- **Mockup:** spesifikasi saja
- **Untuk siapa:** ICS, pengurus, admin; **mengunduh atau membuat ulang PDF berkop.**
- **Data:** `listMonthlyReportFiles` (`period`, `generated_at`, `generated_by`, `download_url`), `downloadMonthlyReportPdf`, `generateMonthlyReportPdf`.
- **HP:** daftar bulan dengan tombol "Unduh" (≥48 px). **Desktop:** tabel. Tombol "Buat ulang" sebagai tombol sekunder dengan konfirmasi.

---

### L-N1 — Pesan WhatsApp (P0)

- **Mockup:** spesifikasi saja
- **Untuk siapa:** pengurus, ICS, admin; **memastikan pesan sampai ke penerima yang benar, dan melihat isinya.** Petugas lapangan tidak melihat teks pesan di aplikasi (K46).
- **Konteks:** peragaan (penonton melihat pesan yang "terkirim"); setelah gangguan internet (pesan `failed`).
- **Data:** `listNotifications` (`status`, `alert_id`, `limit`, `before`). Field `Notification`: `recipient.name`, `recipient.role_label` ("Pengurus"), `message_type`, `template_name`, `channel` (`preview`/`whatsapp`), `status` (`queued`/`sent`/`delivered`/`read`/`failed`), `rendered_text`, `attempt_count`, `error`, `sent_at`. Contoh `NotificationCatchYellow`. Dimuat ulang saat `overview.latest_notifications` berubah (K34, K43); tidak ada polling sendiri.
- **Prioritas:** (a) teks pesan, penerima + peran, status dengan kata ("Terkirim 09.12", "Gagal dikirim, dicoba 3×"), label "pratinjau, tidak lewat WhatsApp" bila `channel: preview`; (b) galat (`error`), jumlah percobaan, tautan ke peringatannya; (c) tabel dengan saringan status.
- **HP:** daftar pesan berbentuk gelembung sederhana (bukan tiruan antarmuka WhatsApp, agar tidak dikira pesan asli). Status `failed` memakai ikon + kata, gaya netral (bukan Merah, karena ini status operasional, prinsip 6).
- **Desktop:** tabel di kiri, teks pesan utuh di kanan (daftar–rincian). **Panggung:** cukup panel "Pesan terakhir" di L-B1.

---

### L-S1 — Batas peringatan (pengaturan)

- **Mockup:** spesifikasi saja
- **Untuk siapa:** pengurus (baca), admin (ubah, P1); **melihat dan mengubah batas yang dipakai aturan.**
- **Data:** `getSettings` (contoh `SettingsDemo`: tangkapan 10/perangkap/minggu, pokok terserang 5/ha, pelepah 5%, gambut 40 cm dengan margin 5 cm dan 2 bacaan, sensus 30 hari, feromon 8 minggu, offline 2× interval min. 30 detik, `demo_mode` true, interval efektif 5 detik). `updateSettings` (admin, P1).
- **Prioritas:** (a) tiga batas utama (tangkapan, sensus, gambut) dengan kalimat biasa ("Kuning bila rata-rata tangkapan lebih dari 10 ekor per perangkap per minggu"); (b) parameter lain; (c) —.
- **HP/desktop:** daftar baris label–nilai; admin mendapat tombol "Ubah" per kelompok. `demo_mode` sebagai sakelar dengan konfirmasi. Teks memakai "batas" (D03).

### L-S2 — Penerima pesan (P1) · L-S3 — Pengguna (P1)

- **Mockup:** spesifikasi saja
- **Untuk siapa:** pengurus dan admin; **mengatur siapa menerima pesan apa, dan siapa boleh masuk.**
- **Data L-S2:** `listRecipients`/`createRecipient`/`updateRecipient` (`name`, `phone_e164`, `role_label`, `subscribed_types[]`, `wa_opt_in_at`, `is_active`). Penerima tanpa persetujuan (`wa_opt_in_at` kosong) ditandai netral "Belum setuju menerima pesan" (05 §4).
- **Data L-S3:** `listUsers`/`createUser`/`updateUser` (`name`, `phone_e164`, `role`, `is_active`, `password`). Pengurus hanya boleh membuat ICS dan petugas.
- **HP:** daftar + formulir satu kolom. **Desktop:** tabel + panel ubah di kanan. Nomor HP tidak ditampilkan utuh di daftar (mis. "+62 812 …0002") [A]. **Panggung:** —.

---

### L-D1 — Panel peragaan (P0; admin)

- **Mockup:** spesifikasi saja
- **Untuk siapa:** admin Tarupala; **menjalankan dan memulihkan peragaan** (reset, pindah sumber ke simulasi, input tiruan).
- **Konteks:** laptop peragaan atau HP presenter, di depan kelas, dalam tekanan waktu ±3 menit; harus bisa dipakai tanpa melihat lama [A].
- **Data:** `resetDemo` (→ `reset_at`, `fixtures_loaded`), `setMonitoringPointSource` (`device_id`, `sensor_key`; galat 409 bila sensor dipakai titik lain), `injectDemoReading` (`monitoring_point_id`, `kind`: `catch`/`rain_tip` dengan `count` 1–50, `water_depth` dengan `depth_cm`; galat `point_not_simulated`, `demo_mode_off`), `evaluateNow` (P1, `scope`), `listMonitoringPoints` (`source.device_uid`, `source.is_simulated`), `listDevices` (`is_offline`, `last_seen_at`). Status titik dari `getOverview` (polling 3 detik).
- **Prioritas:** (a) per titik S1/H1/G1: sumber sekarang ("papan TRP-D01" atau "simulasi TRP-SIM-01"), tombol "Pindah ke simulasi"/"Kembali ke papan", tombol input tiruan ("+1 tangkapan", "+1 pulsa hujan", geser "kedalaman air"); tombol "Reset peragaan" terpisah dengan konfirmasi; (b) evaluasi sekarang (P1), perangkat offline; (c) —.
- **HP:** satu kolom, satu kartu per titik, tombol ≥56 px; "Reset peragaan" di paling bawah, jauh dari tombol lain, dengan konfirmasi dua langkah (tindakan merusak). **Desktop:** tiga kartu titik berdampingan + log hasil injeksi (`DemoInjectResult`). **Panggung:** **tidak pernah diproyeksikan**; panel ini membuka "dapur" peragaan [A].
- **Catatan:** semua tombol tidak aktif (dengan penjelasan) bila `demo_mode: false`. Warna netral; tidak ada Kuning/Merah.

### L-D2 — Perangkat · L-D3 — Blok dan titik pantau · L-D4 — Kesehatan sistem (admin)

- **Mockup:** spesifikasi saja
- **L-D2 data:** `listDevices` (P0; contoh `DeviceD01`: TRP-D01, `esp32_devkit`, fisik, interval efektif 5 detik, terakhir 09.12, `last_seq` 1532, sensor ir1→S1, btn1→H1, us1→G1), `createDevice` (kunci API **hanya tampil sekali**: layar khusus dengan tombol salin dan peringatan netral), `updateDevice`, `rotateDeviceKey` (P1).
- **L-D3 data:** `listBlocks`, `listMonitoringPoints` (P0 baca), `createBlock`/`updateBlock`/`createMonitoringPoint`/`updateMonitoringPoint` (P1). Contoh `BlockB3` dengan `high_risk_window` (bulan ke-15, 16 Nov 2026–15 Apr 2027) dan `MonitoringPointS1`.
- **L-D4 data:** `getSystemHealth` (P1): perangkat (`is_offline`, `last_seen_at`), antrean pesan (`queued`, `failed`), jadwal (`name`, `last_run_at`, `last_status`).
- **Tampilan:** HP daftar kartu; desktop tabel + panel rincian (RR7). Status offline/galat netral dengan kata. Masa rawan (`high_risk_window`) ditampilkan sebagai teks netral ("Masa rawan bulan ke-15, sampai 15 Apr 2027"), bukan Kuning.

---

## 5. Aturan responsif umum

### 5a. Ukuran

| Nama | Lebar | Tailwind | Patokan uji | Navigasi |
|---|---|---|---|---|
| HP | <640 px | bawaan | 360×780 (HP murah) | Tab bawah, 3–4 tujuan per peran |
| Tablet | 640–1023 px | `sm` | 768×1024 | Tab bawah; isi maks. 2 kolom kartu |
| Desktop | ≥1024 px | `lg` | 1280×800 dan 1366×768 | Navigasi samping kiri berlabel |
| Mode panggung (P1, K43) | 1366×768, dinyalakan manual | kelas `data-stage` pada `<html>` [A] | 1366×768 dari jarak 5–8 m | Tanpa navigasi; kepala ringkas |

Batas 640/1024 mengikuti Tailwind yang sudah dipakai `apps/web`, dekat dengan kelas Material (600/840) (RR6). Batas ditaruh di tempat tata letak mulai tidak muat, bukan di ukuran perangkat tertentu ([GDS: Designing for different devices][gds-devices]).

### 5b. Yang berubah antar-ukuran

| Unsur | HP | Desktop | Alasan |
|---|---|---|---|
| Kolom | 1 | 2 (±2/3 + 1/3) atau daftar–rincian (±40/60) | RR4, RR6 |
| Daftar data (sentinel, tindakan, sensus, pesan, perangkat) | Baris/kartu | Tabel | RR7 |
| Rincian peringatan | Layar sendiri | Panel di samping daftar | RR6 |
| Lipatan "Angka per perangkap", "Pesan yang dikirim", "Tindakan" | Tertutup | Terbuka bawaan | RR3, RR4 |
| Grafik | Satu seri, label langsung hanya 2, sumbu-x 3 label | Seri utama + grafik kecil per sentinel + tabel | RR8, RR4 |
| Pesan terakhir | Di L-N1 dan lipatan L-A2 | Panel tetap di Beranda | K28, RR4 |
| Aksi utama | Tombol lebar menempel di bawah | Tombol di akhir formulir/panel, lebar sesuai isi | RR16 |
| Formulir tutup peringatan | Layar penuh | Di dalam panel rincian | RR5 |
| Ukuran huruf | Isi 15–16, label 14, lencana 13 (D03) | Isi 16, label 14 | — |

### 5c. Mode panggung

- **Prioritas:** P1 (K43). Boleh masuk P0 hanya bila cukup berupa satu kelas/atribut di `<html>` + skala huruf, tanpa layar khusus.
- **Kenapa mode, bukan breakpoint:** 1366×768 adalah ukuran laptop biasa *dan* ukuran proyektor. Yang berbeda adalah jarak baca, jadi lebar layar tidak bisa membedakannya.
- **Cara menyala [A]:** tombol "Mode panggung" di navigasi samping (semua peran yang melihat L-B1), tersimpan di perangkat itu. Tidak perlu perubahan kontrak.
- **Yang berubah:** navigasi samping disembunyikan; ukuran dasar huruf ×1,25; teks apa pun ≥18 px; lencana, judul peringatan, dan angka ≥30 px (RR19); isi L-B1 harus muat dalam 768 px tanpa gulir; tidak ada *tooltip* atau info yang hanya muncul saat kursor diarahkan.
- **Yang tidak berubah:** data, urutan, istilah, warna.

### 5d. Yang TIDAK boleh berubah antar-ukuran

1. Data dan fungsi yang bisa dicapai (RR1), kecuali yang memang dibatasi peran (`x-roles`).
2. Arti warna: Kuning/Merah hanya untuk `level: yellow|red`; info, offline, simulasi, zona gambut, `above_threshold`, mode peragaan, dan galat pengiriman selalu netral.
3. Label "SIMULASI" pada setiap angka, kartu, baris, grafik, dan peringatan yang memuat data `is_simulated` / `involves_simulated` / `simulated_points`.
4. Urutan tingkat: Merah → Kuning → pemberitahuan.
5. Teks: judul pendek + kalimat tindakan per `type` (D03), istilah "batas", angka satu desimal dengan koma, waktu WIB.
6. Bentuk + kata pada lencana (segitiga KUNING, segi delapan MERAH).
7. Target sentuh ≥48 px di semua ukuran (laptop sentuh dan tablet ikut aturan HP).
8. Navigasi per peran (D03b): susunannya boleh berubah (tab ↔ samping), isinya tidak.

---

## 6. Arah visual dari brandsheet

### 6a. Penerapan

| Unsur brandsheet | Penerapan di produk |
|---|---|
| **Hijau daun `#1F4D3A`** (identitas utama) | Kepala aplikasi, navigasi aktif, tombol utama, judul. Putih di atasnya 9,63:1; di atas krem 8,26:1 |
| **Hijau pucuk `#8DBF5A`** (aksen pertumbuhan) | **Hanya di atas hijau tua** (4,46:1, cukup untuk teks besar dan grafis ≥3:1, tidak untuk teks kecil): pucuk logo, titik pola sentinel, garis lengkung pelindung, teks besar di kepala/sampul. **Tidak** di atas krem/putih (1,85 dan 2,16:1), **tidak** di grafik, **tidak** sebagai titik/lencana status |
| **Cokelat tanah `#7A5A3A`** (pendukung) | Aksen modul Gambut, skala zona gambut (D01), teks keterangan sekunder bila perlu (5,38:1 di atas krem) |
| **Krem tanah `#F3EDE2`** (latar hangat) | Latar halaman. Kartu tetap putih (`#FFFFFF`), seperti contoh brandsheet hlm. 12, agar data duduk di permukaan paling kontras |
| Hijau tengah untuk grafik (baru, bukan dari brandsheet) | `#3E7A57`: batang minggu-minggu lalu dan isi ubin modul Kumbang. 4,37:1 di atas krem (≥3:1 grafis), putih di atasnya 5,09:1. Menggantikan `chart-past #5F8A72` (3,36:1). **Disetujui sementara (K44)** sampai dicek di proyektor saat gladi teknis 1 |
| **Aksen modul Hujan (biru)** | Usulan `#2F6FA8`: ubin ikon Hujan dan judul bagian Hujan. Putih di atasnya 5,30:1, di atas krem 4,55:1. Brandsheet tidak memberi nilai hex. **Disetujui sementara (K44)** sampai gladi proyektor |
| **Aksen modul Gambut (cokelat)** | `#7A5A3A`, sama dengan cokelat tanah |
| **Plus Jakarta Sans** | Tetap. Brandsheet: SemiBold/Bold untuk judul, Regular/Medium untuk isi. Judul 700, angka besar ≥36 px 800 (BK-8, K44; sementara sampai gladi proyektor) |
| **Karakter "tenang, membumi, rapi"; "bukan menakut-nakuti soal hama"** | Kalimat tindakan yang tenang ("Cek pucuk tanaman dekat S1"), bukan seruan. Tanpa ikon tengkorak/bahaya. Merah tetap jelas tetapi hanya di lencana dan penanda tepi kartu, tidak di latar penuh (D02). Tidak ada animasi berkedip |
| **"Teknologi yang bekerja diam-diam"** | Tidak menampilkan sinyal, RSSI, atau ikon Wi-Fi di layar pengguna biasa. Info perangkat hanya di layar admin (L-D2, L-D4) |
| **Pola sentinel** (titik + cincin) | Layar masuk, keadaan kosong, sampul rekap cetak/PDF, pita kepala mode panggung. Tidak di belakang angka atau kartu data (RR8: elemen dekoratif mengurangi kemenonjolan data) |
| **Lengkung pelindung** | Pemisah bagian di rekap cetak dan PDF; bingkai atas layar masuk. Tidak di dasbor |
| **Logo** | Lockup horizontal di kepala desktop dan kop rekap (hlm. 7); lambang saja di kepala HP, favicon, dan ikon PWA. Tunggu SVG resmi (butir 13); jangan memakai raster |
| **Larangan hlm. 13** | Tidak ada pala, kumbang di logo induk, sawit dewasa bertandan, Wi-Fi/sirkuit/bola dunia; Kuning/oranye/merah bukan warna merek. Ikon kumbang (lucide `bug`) **boleh** di ubin modul Kumbang (hlm. 11) |

### 6b. Konflik antara brandsheet dan `DESIGN.md` / `NOTES.md`

| No | Konflik | Usulan penyelesaian |
|---|---|---|
| BK-1 | **Palet.** `DESIGN.md` (D02, belum disetujui) memakai palet A dari warna terukur logo raster (`#084125`, latar `#F7F7F7`). Brandsheet (Des 2026, lebih baru dan resmi) memakai palet B (`#1F4D3A`, `#8DBF5A`, `#7A5A3A`, `#F3EDE2`). Pertanyaan D01 no. 1 belum dijawab | **Diputuskan (K44): pakai palet B.** Kontras teks tetap lolos (teks utama 13,66:1 di atas krem). Warna terukur dari JPEG hasil generator tidak lebih sah daripada brandsheet. Logo SVG dibuat dengan warna palet B |
| BK-2 | **Hijau pucuk vs Kuning (T6).** D01 menggeser hijau muda ke hue 145° dan melarang `#8DBF5A` di UI. Brandsheet memakainya sebagai aksen | **Diputuskan (K44): pertahankan logo dan motif dengan `#8DBF5A`, tetapi batasi tempatnya** (Bagian 6a): hanya di atas hijau tua dan di permukaan tanpa data. Di area data, fungsi "hijau kedua" diisi `#3E7A57`. Jarak hue `#8DBF5A`–`#FFD54A` hanya 44°; batasan tempat ini mencegah keduanya muncul berdampingan |
| BK-3 | **Warna status brandsheet** (±`#E6B93C` / ±`#C8483C`, diambil dari gambar, tidak ditulis sebagai hex) berbeda dari `DESIGN.md` (`#FFD54A` / `#B3261E`) | **Diputuskan (K44): pertahankan `#FFD54A` / `#B3261E`.** Kuning brandsheet lebih gelap dan hanya 1,17:1 terhadap hijau pucuk (`#FFD54A`: 1,53:1); Merah brandsheet memberi putih 4,72:1 (`#B3261E`: 6,54:1). Brandsheet hanya mengatur bahwa status "bukan warna utama logo", tidak menetapkan nilainya |
| BK-4 | **Contoh dasbor brandsheet hlm. 12** memakai titik warna tanpa kata (hijau "Sentinel aktif", kuning "3 titik perlu tindak lanjut") | **Anggap hlm. 12 sebagai suasana merek, bukan spesifikasi UI.** Titik warna tanpa kata melanggar WCAG 1.4.1 (RR14), dan titik hijau untuk status operasional bertentangan dengan prinsip 6 (status lain netral). Yang diambil: kepala hijau tua, kartu krem di atas putih, angka besar, baris "Catatan pemantauan • 10 Desember" |
| BK-5 | **Angka di hlm. 12** ("24 / 26 sentinel aktif", "18 catatan bulan ini") tidak sesuai data contoh | Jangan disalin ke desain. Bila ubin "sentinel aktif" dipakai, nilainya dihitung dari `overview.points` (`is_offline`): "4 dari 4 mengirim data" |
| BK-6 | **Latar** krem (`#F3EDE2`) vs abu `#F7F7F7`. Di proyektor yang pudar, krem bisa bergeser ke kekuningan dan melemahkan lencana Kuning (`#FFD54A` di atas krem 1,21:1 vs 1,32:1) | Pakai krem untuk latar halaman, putih untuk kartu (lencana selalu di atas putih). **Uji di proyektor kelas saat gladi teknis 1**; bila krem tampak kuning, mode panggung memakai latar `#F7F7F7` [A] |
| BK-7 | **Aksen Hujan biru** disebut brandsheet tanpa nilai; `DESIGN.md` tidak punya biru | **Diputuskan (K44): `#2F6FA8`, sementara sampai gladi proyektor** (Bagian 6a). Biru tidak dipakai untuk tautan (tautan memakai hijau tua bergaris bawah) agar tidak bercampur arti |
| BK-8 | **Bobot huruf.** Brandsheet: judul SemiBold/Bold. `DESIGN.md`: display, angka, dan lencana ExtraBold 800 | **Diputuskan (K44), sementara sampai gladi proyektor:** judul 700 (sesuai brandsheet). 800 hanya untuk angka besar ≥36 px, karena brandsheet tidak mengatur angka; dibandingkan 700 vs 800 di proyektor saat gladi |
| BK-9 | **Huruf kapital.** Brandsheet: "gunakan kapital seperlunya". Lencana `DESIGN.md` memakai kapital penuh (KUNING, MERAH, SIMULASI, PERAGAAN) | Pertahankan kapital penuh hanya untuk lencana (1 kata, fungsi status); judul dan isi memakai kapital kalimat |
| BK-10 | **Bayangan.** Brandsheet melarang bayangan/gradasi pada *logo*; contoh slide memakai kartu berbayang lembut | Tidak ada konflik untuk UI. Kartu memakai garis tipis tanpa bayangan (lebih tajam di proyektor dan cetak) [A] |
| BK-11 | **Audiens.** Brandsheet menyebut "pekebun dan pemberi dana"; kontrak tidak punya peran itu | Di luar lingkup P0/P1. Dicatat saja; rekap PDF bisa menjadi titik sentuh pemberi dana nanti |

---

## 7. Usulan perubahan kontrak atau dokumen

Status tiap usulan mengikuti `docs/proposals/2026-12-10-d04-keputusan-tampilan.md` (keputusan Bryant 10 Des 2026).

| No | Berkas sasaran | Apa | Kenapa | Dampak | Status |
|---|---|---|---|---|---|
| U-1 | `contracts/openapi.yaml` (deskripsi saja) | Jelaskan apakah `Overview.latest_notifications` dan `AlertDetail.notifications` dikosongkan untuk `field_officer`. Sekarang keduanya wajib ada dan bisa dibaca petugas, padahal `listNotifications` menolak petugas | Hak akses tidak konsisten; desain D03b menganggap petugas tidak melihat pesan | Tidak mengubah bentuk. Agent 1 mengosongkan larik untuk petugas, atau Bryant memutuskan petugas boleh melihat | Diputuskan (K46): petugas tidak melihat teks pesan; kedua larik kosong untuk `field_officer` |
| U-2 | `contracts/openapi.yaml` (field opsional) | Tambah `last_surveyed_on: date \| null` di `Block` | Beranda petugas v3 menulis "Terakhir diisi 20 hari lalu", tetapi di P0 tidak ada sumbernya; di P1 harus memanggil `listCensusSurveys` per blok | Menambah field opsional diizinkan kontrak "dengan sepengetahuan Bryant". Tanpa ini: teks dihapus di P0 | Tidak diambil (K46): P0 tanpa teks, P1 dari `listCensusSurveys` |
| U-3 | `contracts/openapi.yaml` (field opsional) atau tidak sama sekali | Tambah `threshold` di respons `CensusSurvey` (batas pokok terserang/ha yang berlaku) | Petugas tidak boleh membaca `getSettings`, jadi hasil sensus tidak bisa dibandingkan dengan batas | Saran saya: **tidak perlu**. Petugas cukup melihat angka; batasnya tampil di peringatan Merah | Tidak diambil |
| U-4 | `design/CLAUDE.md` aturan 3 | Ganti menjadi: "Patokan HP 360 px. Isi dan fungsi sama di semua ukuran; layar lebar menyusun ulang dan menampilkan langsung apa yang di HP dilipat. Proyektor = mode panggung (huruf ≥18 px, angka dan judul ≥30 px)." | Bagian 2a dan RR1–RR4 | Dikerjakan Bryant (berkas CLAUDE.md tidak diubah agent) | Diputuskan (K43) |
| U-5 | `docs/04` §8a atau log K | Catat: pratinjau pesan tampil langsung di desktop dan panggung (panel "Pesan terakhir"), dilipat di HP | Mendamaikan K28 dengan D03 | Usulan progressive disclosure 10 Des tetap berlaku; ini menambah satu kalimat | Diputuskan (K43) |
| U-6 | `docs/00` Bagian 2a atau log K | Tegaskan prioritas login: kontrak menandai `login`/`getMe`/`logout` **P0**, sedangkan brief menulis "Login berperan" di kolom P1 | Navigasi per peran (D03b) butuh `getMe.role`, jadi layar masuk sederhana harus ada di P0 | Bila login tetap P1, P0 perlu akun bawaan per peran (mis. pilih peran di layar masuk saat `demo_mode`) | Diputuskan (K45): login P0 sederhana |
| U-7 | `DESIGN.md` | Setelah Bryant memutuskan BK-1 s.d. BK-8: ganti palet A → B, tambah `chart-mid #3E7A57`, `module-rain #2F6FA8`, aturan hijau pucuk, bobot judul 700 | Menyelaraskan sistem token dengan brandsheet | Tugas agent desain ronde berikutnya | Dikerjakan di D05 Bagian 2 |
| U-8 | `docs/design-inputs.md` Bagian 5 | Tandai brandsheet Desember 2026 sebagai sumber warna yang berlaku; kolom "Terukur dari logo" dianggap usang | Mencegah agent lain memakai `#084125`/`#629320` | Kecil | Diputuskan (K44) |

---

## 8. Pertanyaan untuk Bryant (semua diputuskan 10 Des 2026)

1. **Aturan 3 diganti?** Setuju "isi dan fungsi sama, layar lebar menyusun ulang dan menampilkan lebih banyak secara langsung" (U-4)? Ini menentukan semua layar desktop dan panggung, dan menjawab kenapa v3 proyektor terasa kosong. **Diputuskan (K43): ya. Isi dan fungsi sama; layar lebar (≥1024 px) menyusun ulang dan menampilkan langsung apa yang di HP dilipat. Mode panggung P1.**
2. **Palet B brandsheet menggantikan palet A** (BK-1), dengan hijau pucuk hanya di atas hijau tua, logo, dan motif (BK-2)? **Diputuskan (K44): ya, palet B; hijau pucuk hanya di atas hijau tua, logo, dan motif.**
3. **Peragaan: akun dan perangkat.** Laptop yang diproyeksikan masuk sebagai siapa (admin atau pengurus)? Panel peragaan (L-D1) dibuka di HP presenter atau di jendela kedua laptop yang tidak diproyeksikan? Saran: laptop = pengurus + mode panggung; HP presenter = admin (panel peragaan) dan sensus. **Diputuskan (K45): laptop proyektor = pengurus + Mode panggung; HP presenter = admin (panel peragaan L-D1) dan sensus.**
4. **Login P0 atau P1** (U-6)? Bila P1, bagaimana P0 menentukan peran? **Diputuskan (K45): login P0 sederhana (nomor HP + kata sandi); kelola pengguna dan penerima tetap P1.**
5. **Pratinjau pesan** tampil langsung di desktop/panggung (U-5)? **Diputuskan (K43): ya, panel "Pesan terakhir" tampil langsung di desktop dan panggung, dilipat di HP.**
6. **Petugas dan pesan WhatsApp** (U-1): petugas boleh melihat teks pesan di aplikasi atau tidak? **Diputuskan (K46): petugas tidak melihat teks pesan; `latest_notifications` dan `notifications` kosong untuk `field_officer`.**
7. **"Terakhir diisi X hari lalu"** di Beranda petugas: tambah field opsional (U-2), pakai data P1, atau hapus? **Diputuskan (K46): dihapus di P0; di P1 dihitung dari `listCensusSurveys`. Tanpa field baru (U-2 tidak diambil).**
8. **Nilai biru Hujan** `#2F6FA8` dan hijau grafik `#3E7A57` disetujui (BK-7)? **Diputuskan (K44): disetujui sementara; dicek di proyektor saat gladi teknis 1.**
9. **Bobot huruf** 700 untuk judul, 800 hanya angka besar (BK-8)? **Diputuskan (K44): judul 700, 800 hanya angka besar ≥36 px; dibandingkan di proyektor saat gladi.**

---

## Rujukan

[nn-defer]: https://www.nngroup.com/articles/defer-secondary-content-for-mobile/
[nn-leave]: https://www.nngroup.com/articles/condense-mobile-content/
[nn-scaling]: https://www.nngroup.com/articles/scaling-user-interfaces/
[nn-smallpics]: https://www.nngroup.com/articles/small-pictures-big-screens/
[nn-mfnmo]: https://www.nngroup.com/articles/mobile-first-not-mobile-only/
[nn-large]: https://www.nngroup.com/articles/large-devices-important-tasks/
[nn-pd]: https://www.nngroup.com/articles/progressive-disclosure/
[nn-acc]: https://www.nngroup.com/articles/accordions-on-desktop/
[nn-accicon]: https://www.nngroup.com/articles/accordion-icons/
[nn-timing]: https://www.nngroup.com/articles/timing-exposing-content/
[nn-mtables]: https://www.nngroup.com/articles/mobile-tables/
[nn-preatt]: https://www.nngroup.com/articles/dashboards-preattentive/
[nn-hamburger]: https://www.nngroup.com/articles/hamburger-menus/
[nn-navpat]: https://www.nngroup.com/articles/mobile-navigation-patterns/
[nn-icons]: https://www.nngroup.com/articles/icon-usability/
[nn-literacy]: https://www.nngroup.com/articles/writing-for-lower-literacy-users/
[nn-readability]: https://www.nngroup.com/articles/legibility-readability-comprehension/
[gov-mobile]: https://www.gov.uk/service-manual/technology/working-with-mobile-technology
[gov-forms]: https://www.gov.uk/service-manual/design/form-structure
[gov-onething]: https://designnotes.blog.gov.uk/2015/07/03/one-thing-per-page/
[gov-pe]: https://www.gov.uk/service-manual/technology/using-progressive-enhancement
[gds-devices]: https://gds.blog.gov.uk/2012/11/02/designing-for-different-devices/
[md-canonical]: https://developer.android.com/develop/adaptive-apps/guides/canonical-layouts
[md-wsc]: https://developer.android.com/develop/adaptive-apps/guides/use-window-size-classes
[baymard-tables]: https://baymard.com/blog/use-product-tables-for-desktop-product-listings
[w3-reflow]: https://www.w3.org/WAI/WCAG21/Understanding/reflow.html
[w3-target]: https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html
[w3-contrast]: https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html
[w3-nontext]: https://www.w3.org/WAI/WCAG21/Understanding/non-text-contrast.html
[w3-color]: https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html
[apple-buttons]: https://developer.apple.com/design/human-interface-guidelines/buttons
[google-touch]: https://support.google.com/accessibility/android/answer/7101858
[hoober]: https://www.uxmatters.com/mt/archives/2013/02/how-do-users-really-hold-mobile-devices.php
[smashing-thumb]: https://smashingmagazine.com/2016/09/the-thumb-zone-designing-for-mobile-users
[osmani]: https://addyosmani.com/blog/touch-friendly-design/
[waterloo-sun]: https://cs.uwaterloo.ca/~dvogel/gi2026/papers/1075b.pdf
[engrxiv-sun]: https://engrxiv.org/preprint/download/1815/3696
[proav]: https://www.proav.de/video/projectionrules.html
[ufifas]: https://edis.ifas.ufl.edu/publication/WC104

- Nielsen Norman Group: [Defer Secondary Content][nn-defer] · [If in Doubt, Leave It Out][nn-leave] · [Scaling User Interfaces][nn-scaling] · [Small Pictures on Big Screens][nn-smallpics] · [Mobile First Is NOT Mobile Only][nn-mfnmo] · [Large Devices Preferred for Important Tasks][nn-large] · [Progressive Disclosure][nn-pd] · [Accordions on Desktop][nn-acc] · [Accordion Icons][nn-accicon] · [Timing Guidelines for Exposing Hidden Content][nn-timing] · [Mobile Tables][nn-mtables] · [Dashboards: preattentive attributes][nn-preatt] · [Hamburger Menus and Hidden Navigation][nn-hamburger] · [Basic Patterns for Mobile Navigation][nn-navpat] · [Icon Usability][nn-icons] · [Writing for Lower-Literacy Users][nn-literacy] · [Legibility, Readability, Comprehension][nn-readability]
- GOV.UK: [Working with mobile technology][gov-mobile] · [Structuring forms][gov-forms] · [One thing per page][gov-onething] · [Progressive enhancement][gov-pe] · [Designing for different devices][gds-devices]
- W3C WCAG 2.2: [1.4.10 Reflow][w3-reflow] · [2.5.8 Target Size][w3-target] · [1.4.3 Contrast][w3-contrast] · [1.4.11 Non-text Contrast][w3-nontext] · [1.4.1 Use of Color][w3-color]
- Material/Android: [Canonical layouts][md-canonical] · [Window size classes][md-wsc] · [Google: Touch target size][google-touch]
- Apple: [HIG Buttons][apple-buttons]
- Lainnya: [Baymard: product tables][baymard-tables] · [Hoober, UXmatters][hoober] · [Smashing: Thumb Zone][smashing-thumb] · [Osmani: Touch-friendly design][osmani] · [Waterloo GI 2026][waterloo-sun] · [engrXiv][engrxiv-sun] · [ProAV projection rules][proav] · [UF/IFAS WC104][ufifas]
