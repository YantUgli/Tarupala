# D05 — Token palet B dan merapikan D04

**Jalur:** design · **Alat:** server MCP `figcraft` · **Menulis di:** `design/`, `DESIGN.md`, `.impeccable/design-full.md`
**Baca dulu:** `design/CLAUDE.md`, `docs/proposals/2026-12-10-d04-keputusan-tampilan.md` (keputusan K43–K46), `design/D04-peta-layar.md` Bagian 6 dan 7, `DESIGN.md`, `docs/design-inputs.md` Bagian 5.

> Status: **Bagian 1 selesai** (Fase 1, 10 Des 2026; D04 sudah memuat baris "Dirapikan (Fase 1)"). K43–K46 sudah diterapkan ke `docs/00`, `docs/04`, `design/CLAUDE.md`, dan kontrak v1.0.1 (Fase 2). Tiket ini tinggal Bagian 2 dan 3.

## Tujuan

Memberi Agent 2 satu set token final berbasis palet B, dan membuat D04 bisa dipakai sebagai spesifikasi tanpa ambigu.

## Langkah

### Bagian 1 — Merapikan D04 (teks saja)

> Bagian ini boleh dikerjakan terpisah sebagai **Fase 1**. Bila D04 sudah memuat baris "Dirapikan (Fase 1)" di kepala dokumen, lewati ke Bagian 2.

1. **Ganti ID yang bentrok.**
   - ID layar diberi awalan **`L-`** di semua tempat (judul kartu, matriks, tabel, rujukan antar-kartu): L-U1, L-B1, L-A1…L-A4, L-C1…L-C6, L-G1, L-G2, L-R1…L-R3, L-N1, L-S1…L-S3, L-D1…L-D4. Alasan: G1 juga titik gambut, S1–S4 juga sentinel, D1–D4 mirip ronde desain D01–D06, R1–R3 juga aturan riset.
   - Aturan riset R1–R19 → **RR1–RR19**.
   - Konflik brandsheet K-1…K-11 → **BK-1…BK-11** (agar tidak tertukar dengan log keputusan K1–K46).
   - Kode titik pantau dan sentinel (S1–S4, H1, G1), perangkat (TRP-D01), ronde desain (D01–D06), dan usulan (U-1…U-8) **tidak** berubah.
2. **Sesuaikan dengan keputusan:**
   - Status dokumen: "Keputusan Bryant 10 Des 2026: lihat `docs/proposals/2026-12-10-d04-keputusan-tampilan.md`".
   - Matriks Bagian 3: Mode panggung **P1** (P0 hanya bila cukup kelas CSS).
   - Kartu A2 dan G2: hapus polling 3 detik sendiri; ganti dengan "dimuat ulang saat `overview` berubah (K34, K43)".
   - Kartu B2: hapus opsi field `last_surveyed_on`; P0 tanpa teks "Terakhir diisi", P1 dari `listCensusSurveys` (K46).
   - Bagian 8: tandai semua pertanyaan "Diputuskan" dengan nomor K-nya.
3. Tambahkan satu kolom/penanda di tiap kartu layar: **"Mockup: ya (D06)"** untuk B1 desktop, A1+A2 desktop, B1 panggung; **"Spesifikasi saja"** untuk layar lain.

### Bagian 2 — Token palet B

4. Buat `design/tarupala-tokens-v3.figcraft` dengan halaman Token:
   - Palet merek B: `primary #1F4D3A`, `accent-sprout #8DBF5A` (diberi catatan "hanya di atas primary"), `earth #7A5A3A`, `background #F3EDE2`, `card #FFFFFF`.
   - Grafik dan modul: `chart-mid #3E7A57` (menggantikan `chart-past`), `module-rain #2F6FA8`, `module-peat #7A5A3A`.
   - Status tetap: `alert-yellow #FFD54A`, `alert-red #B3261E`, dan token netral (`sim`, `muted`, `border`, dll.) yang dihitung ulang terhadap latar krem.
   - Tipografi: judul 700, angka besar ≥36 px 800, lencana kapital penuh.
   - Skala Mode panggung: dasar ×1,25, minimum 18 px, judul/angka/lencana ≥30 px.
5. Hitung rasio kontras WCAG untuk setiap pasangan teks/latar dan grafis/latar yang dipakai (minimal: semua teks di atas krem, putih, dan hijau daun; lencana Kuning/Merah di atas putih; batang grafik di atas putih dan krem; hijau pucuk vs Kuning).
6. Perbarui `DESIGN.md` (frontmatter `colors`/`typography` + bagian Do/Don't) dan `.impeccable/design-full.md` bersamaan. Ubah `description` menjadi "Token palet B (K44), disetujui 10 Des 2026; nilai grafik dan Hujan sementara sampai gladi".
7. `screenshot` halaman token, periksa sendiri, `export` PNG skala 2 ke `design/exports/v4/tokens.png`, `save_file`.
8. Tulis bagian **D05** di `design/NOTES.md`: tabel token (nama, hex, peran, kontras), daftar perubahan dari palet A, dan pertanyaan terbuka.

### Bagian 3 — Membersihkan aturan lama (teks saja)

9. `.impeccable/design-full.md` masih memuat aturan yang dibatalkan K43/K44. Ganti, jangan hapus konteksnya:
   - Larangan "Hijau muda logo `#629320` dan usulan brief `#8DBF5A` tidak dipakai di UI" → aturan K44 (hijau pucuk hanya di atas hijau tua, logo, motif; `#629320` tidak dipakai).
   - Catatan D03 "Proyektor … isi yang sama, disusun 2 kolom dan diperbesar ±1,4×" → K43 (isi sama, disusun ulang; Mode panggung).
   - Butir **Do** "Proyektor memakai isi yang sama, 2 kolom, diperbesar ±1,4×" → K43.
   Cari dengan `grep -n 'diperbesar\|629320\|8DBF5A' .impeccable/design-full.md DESIGN.md`.
10. `design/NOTES.md`: catatan D03 yang menyebut "isi sama, diperbesar" adalah sejarah, **jangan ditulis ulang**. Cukup tambahkan satu baris di awal bagian D03: "> Aturan 'layar lebar = isi sama diperbesar' diganti K43 (10 Des 2026); lihat D04 dan D05."

## Definition of done

- [ ] Semua ID layar berawalan `L-`; aturan riset `RR1–RR19`; konflik brandsheet `BK-1…BK-11`. `grep -nE '(^|[^-RL])R[0-9]+\b|(^|[^B])K-[0-9]+' design/D04-peta-layar.md` kosong. Tiap `G1`/`S1`–`S4` tanpa `L-` yang tersisa memang berarti titik pantau, bukan layar (diperiksa manual).
- [ ] D04 Bagian 3, kartu A2/B2/G2, dan Bagian 8 sesuai K43–K46.
- [ ] `design/tarupala-tokens-v3.figcraft` dan `design/exports/v4/tokens.png` ada.
- [ ] `DESIGN.md` memakai palet B; tidak ada lagi `#084125` atau `#5F8A72` sebagai token aktif.
- [ ] Semua teks ≥4,5:1 (teks besar ≥3:1), grafis ≥3:1; hijau pucuk tidak dipakai di atas krem/putih.
- [ ] Tidak ada Kuning/Merah di luar status peringatan.
- [ ] `grep -n 'diperbesar' .impeccable/design-full.md DESIGN.md` → kosong; setiap `8DBF5A` yang tersisa menyebut batasan K44.
- [ ] `design/NOTES.md` bagian D03 diberi catatan K43; isi lamanya tidak diubah.
- [ ] `git status` hanya menunjukkan perubahan di `design/`, `DESIGN.md`, `.impeccable/`.

## Bukan bagian tiket ini

Layar baru (itu D06), logo vektor, kode `apps/web`, perubahan `docs/` atau `contracts/`.
