# D01 — Eksplorasi desain: token + 3 layar kunci (FigCraft)

**Jalur:** design · **Alat:** server MCP `figcraft` · **Menulis hanya di:** `design/`
**Baca dulu:** `design/CLAUDE.md`, `docs/design-inputs.md`, `docs/04-aturan-peringatan.md` Bagian 1 dan 8a, contoh `OverviewDemo`, `CensusSurveyDemo`, `AlertDetailCatchYellow` di `contracts/openapi.yaml`.

## Tujuan

Memberi Bryant bahan untuk mengunci brief UI (00 butir 11–12): usulan token warna/tipografi yang aman untuk status Kuning/Merah, plus tiga layar kunci peragaan yang bisa dinilai dari proyektor dan HP.

## Langkah

1. **Cek alat.** Panggil `agent_folders` lalu `list_commands`. Catat di `design/NOTES.md` perintah apa saja yang kamu pakai (berguna untuk tiket berikutnya). Bila server MCP `figcraft` tidak ada atau gagal, berhenti dan laporkan pesan galatnya.
2. **Halaman `Token`** (`design/tarupala-tokens.figcraft`):
   - Palet merek: hijau tua, hijau muda, cokelat tanah, latar — dua alternatif: (A) mengikuti warna terukur logo, (B) usulan brief. Untuk hijau muda, usulkan nilai yang **tidak** tertukar dengan Kuning (T6).
   - Palet status: Kuning, Merah (hanya peringatan), netral untuk info/offline/simulasi, dan zona gambut `safe`/`near_limit`/`over_limit`.
   - Tipografi: Plus Jakarta Sans (bila terpasang; bila tidak, catat font pengganti yang dipakai), skala untuk proyektor dan HP.
   - Tulis rasio kontras WCAG tiap pasangan teks/latar penting di `NOTES.md`.
3. **Layar 1 — Dasbor ringkasan (1366×768, proyektor)** memakai data `OverviewDemo` persis: rata-rata tangkapan 10,3 (ambang 10) → status Kuning; kartu S1 (fisik, 13), S2–S4 (simulasi: 9, 10, 9) dengan label "simulasi"; H1 hujan 1,0 mm hari ini; G1 37 cm zona mendekati batas; daftar 3 peringatan terbuka (1 Merah sensus B3, 2 Kuning); 1 pratinjau pesan WhatsApp.
4. **Layar 2 — Formulir sensus (360×780, HP)** sesuai `CensusSurveyCreate`: blok, tanggal, pokok diamati, pokok terserang, luas diamati (ha), pelepah segar diamati, pelepah segar rusak, catatan; tombol kirim besar; status "tersimpan di HP, akan dikirim" (P1) sebagai varian.
5. **Layar 3 — Rincian peringatan + tutup (1366×768)** memakai `AlertDetailCatchYellow`: angka saat dibuat vs angka terakhir, jumlah pemicu, pesan yang terkirim, kolom catatan wajib, opsi catat tindakan.
6. Untuk tiap layar: `screenshot` → periksa sendiri terhadap aturan di `design/CLAUDE.md` → perbaiki → `export` PNG skala 2 ke `design/exports/` → `save_file`.

## Definition of done

- [ ] `design/tarupala-tokens.figcraft`, `design/dasbor.figcraft`, `design/sensus.figcraft`, `design/peringatan.figcraft` tersimpan.
- [ ] PNG tiap halaman/layar ada di `design/exports/`.
- [ ] `design/NOTES.md` berisi: daftar token (nama, hex, peran), rasio kontras, alasan tiap keputusan penting, dan **pertanyaan terbuka untuk Bryant** (minimal: pilihan palet A/B, nilai hijau muda pengganti).
- [ ] Tidak ada warna kuning/merah di luar status peringatan; semua data S2–S4 berlabel "simulasi"; angka sama persis dengan contoh kontrak.
- [ ] Tidak ada berkas di luar `design/` yang berubah (`git status`).

## Bukan bagian tiket ini

Logo vektor final, layar lain, kode `apps/web`.
