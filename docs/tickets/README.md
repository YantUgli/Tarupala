# Tiket kerja agent

Satu tiket = satu sesi Claude Code. Kerjakan berurutan per jalur; jangan mulai tiket berikutnya sebelum *definition of done* tiket sekarang terpenuhi dan dilaporkan.

| Tiket | Jalur | Isi | Bisa mulai | Status |
|---|---|---|---|---|
| `D01-eksplorasi-desain.md` | design (FigCraft) | Usulan token + 3 layar kunci | Sekarang | Siap |
| `A01-kerangka-api.md` | api | Kerangka FastAPI, Dockerfile (K39), Compose, health, tes kontrak | Sekarang | Siap |
| `W01-kerangka-web.md` | web | Kerangka Next.js, tipe dari kontrak, MSW dari contoh kontrak | Sekarang | Siap |
| A02+ / W02+ | api / web | Dipecah dari 01–05 per alur P0 (ingest → aturan → dasbor → sensus → rekap) | Setelah A01/W01 | Belum ditulis (00 butir 17) |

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
