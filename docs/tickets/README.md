# Tiket kerja agent

Satu tiket = satu sesi Claude Code. Kerjakan berurutan per jalur; jangan mulai tiket berikutnya sebelum *definition of done* tiket sekarang terpenuhi dan dilaporkan.

| Tiket | Jalur | Isi | Bisa mulai | Status |
|---|---|---|---|---|
| `D01-eksplorasi-desain.md` | design (FigCraft) | Usulan token + 3 layar kunci | — | Selesai (lanjut D02–D03b) |
| `A01-kerangka-api.md` | api | Kerangka FastAPI, Dockerfile (K39), Compose, health, tes kontrak | — | Berjalan (worktree `tarupala-api`) |
| `W01-kerangka-web.md` | web | Kerangka Next.js, tipe dari kontrak, MSW dari contoh kontrak | Selesai 10 Des | Lolos kurasi |
| `D05-token-palet-b.md` | design (FigCraft) | Token palet B (K44) + bersihkan aturan lama | — | Selesai 10 Des |
| `D06-desktop-dan-panggung.md` | design (FigCraft) | 3 layar: Beranda desktop, Peringatan desktop, Beranda Mode panggung | Selesai 10 Des | Menunggu jawaban Bryant (5 pertanyaan di NOTES D06) |
| `W02-kerangka-responsif.md` | web | Masuk, navigasi per peran, tata letak HP/desktop, keadaan bersama | Selesai 10 Des | Lolos kurasi |
| A02+ / W03+ | api / web | Dipecah dari 01–05 per alur P0 (ingest → aturan → dasbor → sensus → rekap) | Setelah A01/W01 | Belum ditulis (00 butir 17) |

**Catatan untuk penulisan A02+:** tiket backend yang membangun `getOverview` dan `getAlert` wajib memuat aturan K46 (larik pesan kosong untuk `field_officer`) beserta tesnya, dan `login`/`getMe`/`logout` dikerjakan sebagai P0 (K45). Lihat `docs/proposals/2026-12-10-d04-keputusan-tampilan.md`.

**Catatan untuk penulisan W03+ (dari kurasi W02):**
- Rute tambahan dari W02: `/sensus` = Beranda petugas, formulir di `/sensus/isi`; `/dasbor/{pesan,pengaturan,sensus,blok,kesehatan,lainnya}`. Peta peran ada di `apps/web/src/lib/nav.ts`.
- Image produksi ikut membawa `contract-examples.gen.json` (termasuk kata sandi peragaan) sebagai chunk statis karena `import()` di `/masuk` tidak dibuang saat build. Perbaiki: impor data tiruan hanya di cabang yang dibuang bundler bila `NEXT_PUBLIC_API_MOCKING` tidak `enabled`, lalu buktikan dengan `grep` di image.
- Di Mode panggung `text-badge` menjadi 30 untuk semua lencana; label "simulasi" di bawah batang grafik panggung harus 18 (jawaban D06 no. 3), jadi butuh kelas sendiri, bukan `text-badge`.
- Ikon di lencana belum ikut membesar di panggung; lencana BARU ±10 detik.

**Catatan untuk penulisan W03+ (dari kurasi D06):**
- Acuan layar lebar: `design/exports/v4/` + tabel ukuran dan kelas `lg:` di `design/NOTES.md` bagian D06; aturan Mode panggung untuk Agent 2 ada di bagian yang sama.
- Grafik 9 minggu di Beranda desktop memakai `getCatchWeeklySeries` yang tidak di-polling (K34). Batang minggu ini harus ikut berubah saat `overview.catch.avg_per_trap` berubah (ambil dari overview, atau muat ulang seri saat nilainya berubah), supaya tidak tertinggal saat peragaan.
- Formulir tutup (P1): pilihan cepat hanya mengisi `resolution_note`; bila "Catat juga sebagai tindakan" aktif, `action.action_type` dipilih dari `ActionType` (mis. "Ada pokok berlubang" → `inspection`, "Larva dikumpulkan" → `larvae_collection`).
- Celah K43 di HP yang wajib dibangun walau belum digambar: lipatan "Angka saat dibuat/terakhir" + "dipicu N kali" dan "Tindakan yang dicatat" di rincian peringatan (D04 L-A2), serta "3,4 mm minggu ini" di baris Hujan Beranda HP.

## Cara memulai satu tiket

```
just agent design        # atau api / web — membuat worktree ../tarupala-design di branch agent/design
cd ../tarupala-design
claude
```

Lalu ketik di Claude Code:

```
Baca CLAUDE.md dan docs/tickets/D01-eksplorasi-desain.md, lalu kerjakan tiket itu sampai definition of done terpenuhi. Laporkan di akhir sesuai format di CLAUDE.md.
```

Setelah selesai: tinjau hasilnya, lalu gabungkan branch `agent/<nama>` ke `main` (`git merge agent/design`).
