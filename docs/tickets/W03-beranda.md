# W03 — Beranda (HP, desktop, Mode panggung) dan Beranda petugas

**Jalur:** web · **Menulis di:** `apps/web/` · **Prioritas:** P0 (HP + desktop + Beranda petugas); Mode panggung P1 tetapi wajib dicoba di tiket ini karena langkah 2–5 peragaan terjadi di layar itu (K43)
**Mulai setelah:** W02 selesai (sudah). Tidak menunggu backend: semua data dari MSW (contoh kontrak).
**Baca dulu:** `apps/web/CLAUDE.md`; `design/D04-peta-layar.md` 4.0, **L-B1**, **L-B2**, 5; `design/NOTES.md` bagian D06 "Layar 1", "Layar 3", "Aturan Mode panggung untuk Agent 2", "Isi dan fungsi desktop yang belum ada di HP v3"; `DESIGN.md` (Do/Don't); `docs/04` 8a; catatan W03+ di `docs/tickets/README.md`.
**Acuan gambar:** HP `design/exports/v3/1-beranda.png` dan `11-petugas-beranda.png` (tata letak saja: warnanya masih palet A, warna diambil dari token palet B di kode); desktop `design/exports/v4/1-beranda-desktop.png`; panggung `design/exports/v4/3-panggung-beranda.png` dan `3b-panggung-lencana-baru.png`.

## Tujuan

Layar yang dilihat penonton selama peragaan: Beranda pengurus/admin (L-B1) di HP, desktop, dan Mode panggung, serta Beranda petugas (L-B2). Semua dari satu polling `getOverview` (K34); angka sama persis dengan `OverviewDemo`.

## Keputusan yang sudah diambil (jangan ditanyakan ulang)

Jawaban Bryant atas pertanyaan D06 (10 Des 2026):
1. Chip PERAGAAN di panggung 23/700 (chip mode, bukan status). Sudah dipasang di W02.
2. S1 di panggung **tanpa** lencana DI ATAS BATAS: ditandai batang yang melewati garis batas 10, angka 13, dan kalimat "Paling banyak S1: 13 ekor."
3. Label "simulasi" di bawah batang panggung = teks 18/700 (bukan lencana), ditambah **satu** lencana SIMULASI 30 di kepala zona Kumbang. Karena `[data-stage]` menjadikan `text-badge` 30, label 18 ini butuh kelas sendiri (mis. `text-label` + `font-bold`), bukan `text-badge`.
4. Tidak ada kolom "data terakhir" di tabel Titik pantau; keadaan luring cukup lewat pita offline W02 dan baris netral per titik (`is_offline`).
5. `mobile-v3` tidak diwarnai ulang: kode adalah sumber kebenaran (K42).
6. Tombol "Akun" di kepala HP (W02) boleh tetap ada: kontrol, bukan status.

## Langkah

1. **Beranda HP (L-B1, <1024).** Satu kolom: "N hal perlu dicek" + kartu peringatan (Merah dulu, lalu Kuning; lencana kata + bentuk, judul pendek, satu kalimat tindakan, lencana SIMULASI bila `involves_simulated`) → "Keadaan kebun" 3 baris (Kumbang 10,3 ekor · batas 10 · SIMULASI; Hujan 1,0 mm hari ini **· 3,4 mm minggu ini** (celah K43); Air gambut 37 cm + chip netral MENDEKATI BATAS) → tombol garis "Isi sensus". Bila semua `count_by_level` 0: "Tidak ada yang perlu dicek" dan keadaan kebun tetap tampil. Kartu peringatan menaut ke `/dasbor/peringatan/[id]` (halamannya W04; untuk sekarang boleh "Belum tersedia").
2. **Beranda desktop (≥1024).** Ikuti tabel ukuran D06 Layar 1: kiri ±2/3 (kartu peringatan + 3 ubin modul: Kumbang dengan grafik batang 9 minggu, Hujan, Gambut dengan skala lurus 0–50 cm dan tanda batas 40), kanan 376 px ("Pesan terakhir" teks utuh + label "pratinjau, tidak lewat WhatsApp" bila `channel: preview`, status `failed` ditulis dengan kata; lalu tabel "Titik pantau" 6 baris) + baris "Tanpa label SIMULASI: sensor fisik di papan." Muat 1280×800 tanpa gulir.
3. **Grafik 9 minggu** (Recharts): `getCatchWeeklySeries?weeks=9`, **tidak di-polling**. Batang minggu ini harus mengikuti `overview.catch.avg_per_trap`: ambil nilai minggu berjalan dari overview, atau muat ulang seri saat nilainya berubah. Minggu ini `primary`, minggu lalu `chart-mid`, garis batas 10 putus-putus, label "19 Okt" dan "Minggu ini". Kontrak tidak punya contoh untuk operasi ini: `gen-mocks.ts` membentuk `CatchWeeklySeries` dari `fixtures/demo/cooperative.json` `history.catch_weekly` (bukan salin tangan) dan memvalidasinya terhadap skema kontrak. Minggu di fixture relatif: `week: 0` = minggu `OverviewDemo` (`2026-W51`), `-8` = `2026-W43` (19 Okt). Nilai minggu 0 di fixture adalah keadaan *sebelum* langkah peragaan (S1 = 0); untuk keadaan `OverviewDemo` ambil nilai minggu ini dari `OverviewDemo.points[].catch.week_to_date` (13, 9, 10, 9) dan `monitoring_point_id`/`is_simulated` dari `OverviewDemo.points`. Hasil `average` harus 1,5 · 2,0 · 3,0 · 4,0 · 4,0 · 6,0 · 5,5 · 12,5 · 10,25 (tes). Bila bentuk seri tidak bisa dipenuhi, tulis usulan di `docs/proposals/`.
4. **Mode panggung Beranda (`[data-stage]`, 1366×768).** Ikuti D06 Layar 3 dan "Aturan Mode panggung untuk Agent 2": kepala 84 px tanpa lencana status; tiga zona 460/380/sisa (Perlu dicek · Kumbang minggu ini dengan "10,3" 80/800, "/ batas 10", 4 batang S1–S4 skala 0–14 · Pesan terakhir satu pesan 20/140%); pita bawah Gambut + Hujan. Lebih dari 3 peringatan → 3 teratas (Merah dulu) + "dan N lainnya". Tidak ada teks <18 px; ikon di lencana ikut membesar. Muat 1366×768 tanpa gulir.
5. **Lencana BARU.** Peringatan yang `id`-nya baru muncul di `open_alerts.items` lewat polling (bukan saat muat pertama) diberi lencana netral BARU selama ±10 detik, tanpa animasi kedip (RR11). Berlaku di HP, desktop, dan panggung. Tes dengan pewaktu tiruan.
6. **Beranda petugas (L-B2, `/sensus`).** Kartu besar "Isi sensus" (ke `/sensus/isi`, **tanpa** "Terakhir diisi") + daftar peringatan terbuka (judul pendek + tindakan). Tanpa bagian pesan (K46). Desktop: satu kolom maks. ±720 px.
7. **Data tiruan tidak ikut ke produksi** (temuan kurasi W02). Impor `contract-examples.gen.json` dan `demoAccounts` hanya di cabang yang dibuang bundler bila `NEXT_PUBLIC_API_MOCKING !== "enabled"` (mis. modul terpisah yang diimpor lewat cabang konstanta build). Bukti: setelah `docker compose build web`, `docker run --rm --entrypoint sh tarupala-web -c 'grep -rl pengurus-peragaan /app/.next | wc -l'` → `0`.
8. **Tes** (Vitest + Testing Library, MSW): angka `OverviewDemo` (10,3; 13/9/10/9; 1,0 dan 3,4 mm; 37 cm) dan urutan Merah → Kuning; S2–S4 dan peringatan tangkapan berlabel simulasi, S1/H1/G1 tidak; tidak ada lencana Kuning/Merah di kepala; Beranda kosong; batang minggu ini berubah saat overview berubah tanpa permintaan seri tambahan per polling; BARU muncul untuk peringatan baru dan hilang ±10 detik; petugas: tanpa teks pesan; di panggung tidak ada elemen teks dengan ukuran token <18 px.

## Definition of done

- [ ] `cd apps/web && pnpm lint && pnpm typecheck && pnpm test && pnpm check:api && pnpm check:colors` lolos.
- [ ] `pnpm dev` (MSW): tangkapan layar atau deskripsi untuk pengurus 360 px, pengurus 1280×800, panggung 1366×768, petugas 360 px; sebutkan apakah 1280×800 dan 1366×768 muat tanpa gulir.
- [ ] Tidak ada polling selain `getOverview` (cara memeriksanya disebutkan).
- [ ] Kuning/merah hanya untuk level peringatan; kepala tanpa lencana status.
- [ ] `docker compose build web` sukses, `grep` data tiruan di image → 0, lalu `docker image prune -f`.
- [ ] `just check-spec` lolos; `git status --short` hanya `apps/web/` (+ usulan di `docs/proposals/` bila ada).

## Bukan bagian tiket ini

Rincian dan daftar peringatan (W04), Grafik L-G1 penuh, Sensus per langkah, Rekap, PWA, backend.
