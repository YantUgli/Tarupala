# Tiket kerja agent

Satu tiket = satu sesi Claude Code. Kerjakan berurutan per jalur; jangan mulai tiket berikutnya sebelum *definition of done* tiket sekarang terpenuhi dan dilaporkan.

| Tiket | Jalur | Isi | Bisa mulai | Status |
|---|---|---|---|---|
| `D01-eksplorasi-desain.md` | design (FigCraft) | Usulan token + 3 layar kunci | — | Selesai (lanjut D02–D03b) |
| `A01-kerangka-api.md` | api | Kerangka FastAPI, Dockerfile (K39), Compose, health, tes kontrak | — | Berjalan (worktree `tarupala-api`) |
| `W01-kerangka-web.md` | web | Kerangka Next.js, tipe dari kontrak, MSW dari contoh kontrak | Sekarang | Siap |
| `D05-token-palet-b.md` | design (FigCraft) | Token palet B (K44) + bersihkan aturan lama | — | Selesai 10 Des |
| `D06-desktop-dan-panggung.md` | design (FigCraft) | 3 layar: Beranda desktop, Peringatan desktop, Beranda Mode panggung | Sekarang (D05 disetujui) | Siap |
| `W02-kerangka-responsif.md` | web | Masuk, navigasi per peran, tata letak HP/desktop, keadaan bersama | Setelah W01 | Siap |
| A02+ / W03+ | api / web | Dipecah dari 01–05 per alur P0 (ingest → aturan → dasbor → sensus → rekap) | Setelah A01/W01 | Belum ditulis (00 butir 17) |

**Catatan untuk penulisan A02+:** tiket backend yang membangun `getOverview` dan `getAlert` wajib memuat aturan K46 (larik pesan kosong untuk `field_officer`) beserta tesnya, dan `login`/`getMe`/`logout` dikerjakan sebagai P0 (K45). Lihat `docs/proposals/2026-12-10-d04-keputusan-tampilan.md`.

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
