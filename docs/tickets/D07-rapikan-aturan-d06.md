# D07 — Catat keputusan D06 di aturan desain dan rapikan halaman token

**Jalur:** design (FigCraft) · **Menulis di:** `DESIGN.md`, `.impeccable/design-full.md`, `design/` · **Prioritas:** P0 (kecil, ±1 sesi pendek)
**Mulai setelah:** D06 (selesai). Boleh paralel dengan W03/A02.
**Baca dulu:** `design/CLAUDE.md`; `design/NOTES.md` bagian D05 dan D06 (termasuk "Pertanyaan terbuka untuk Bryant (D06)"); `DESIGN.md` frontmatter dan Do/Don't.

## Tujuan

Jawaban Bryant atas lima pertanyaan D06 (10 Des 2026) dan satu keputusan dari kurasi W02 tercatat sebagai aturan, supaya agent web tidak menebak. Tidak ada layar baru.

## Keputusan yang dicatat

1. Chip PERAGAAN adalah **chip mode**, bukan lencana status: di Mode panggung 23/700 (`stage-body-lg`), bukan 30. Di ukuran biasa tetap `badge`.
2. S1 di panggung tanpa lencana DI ATAS BATAS; penandanya batang yang melewati garis batas + angka + kalimat "Paling banyak S1: 13 ekor."
3. Label "simulasi" di bawah batang panggung = teks 18/700, ditambah satu lencana SIMULASI 30 di kepala zona.
4. Tidak ada kolom "data terakhir" di tabel Titik pantau; luring lewat pita offline + baris netral per titik.
5. `mobile-v3.figcraft` tidak diwarnai ulang ke palet B; kode adalah sumber kebenaran (K42), `desktop-v4.figcraft` jadi acuan komponen.
6. **Kepala** boleh memuat kontrol (tombol "Akun" di HP, L-U2) selain logo, nama koperasi, "Diperbarui", dan chip PERAGAAN. Yang dilarang di kepala adalah **lencana status** (Kuning, Merah, SIMULASI, DI ATAS BATAS, BARU). Di Mode panggung kontrol disembunyikan.

## Langkah

1. `DESIGN.md` Do/Don't: perbarui kalimat kepala (butir 6) dan aturan Mode panggung (butir 1 dan 3: "lencana ≥30 kecuali chip mode PERAGAAN 23; label simulasi di bawah batang grafik panggung 18/700"). Frontmatter tidak berubah kecuali ada token yang memang kurang (sebutkan di laporan).
2. `.impeccable/design-full.md`: sesuaikan bagian yang sama supaya tidak bertentangan dengan `DESIGN.md`.
3. `design/NOTES.md`: di bagian D06, tandai kelima pertanyaan "Diputuskan 10 Des 2026" beserta jawabannya; perbarui "Aturan Mode panggung untuk Agent 2" butir 4 (pengecualian chip PERAGAAN dan label 18).
4. `design/tarupala-tokens-v3.figcraft` → `design/exports/v4/tokens.png`: hapus sisa aturan lama pada kartu `alert-red` ("di primary 1,47 (perlu garis putih)"); lencana status tidak pernah di atas `primary`, jadi kartu itu cukup menyebut pasangan yang dipakai (di kartu putih). Ekspor ulang `design/exports/v4/tokens.png`.
5. `design/desktop-v4.figcraft` layar 3: chip PERAGAAN menjadi 23/700; ekspor ulang `design/exports/v4/3-panggung-beranda.png` (dan `3b` bila kepala ikut terlihat).

## Definition of done

- [ ] `python3 design/tools/contrast.py --strict` → 0 pasangan wajib gagal.
- [ ] `just check-spec` lolos.
- [ ] `grep -n "garis putih" design/NOTES.md DESIGN.md` hanya muncul di catatan riwayat (bukan aturan yang berlaku); tunjukkan keluarannya.
- [ ] PNG yang diekspor ulang diperiksa visual; sebutkan berkasnya.
- [ ] `git status --short` hanya `DESIGN.md`, `.impeccable/`, `design/`.
