# Tarupala

Pemantauan kumbang tanduk untuk koperasi sawit pasca-peremajaan — repo implementasi percontohan (MVP perangkat lunak + Skema Satu Papan). Tugas Kewirausahaan Kelompok 2, Universitas Pamulang. Koordinator: Bryant.

| Mulai dari | Untuk |
|---|---|
| `docs/00-brief-dan-rencana-kerja.md` | Lingkup, jadwal, log keputusan |
| `CLAUDE.md` | Aturan untuk agent AI dan peta dokumen |
| `docs/tickets/README.md` | Tiket kerja dan cara memulainya |
| `docs/09-panduan-menjalankan.md` | **Menjalankan stack, papan ESP32, simulator, dan menguji halaman sendiri** |

## Setup di WSL

```bash
bash setup-tarupala.sh          # dari berkas installer; atau di repo ini: bash scripts/setup-wsl.sh
just doctor                     # cek alat
just check-spec                 # pemeriksa spesifikasi
```

## Struktur

```
apps/api     FastAPI + worker (Agent 1)          contracts/  openapi.yaml, skema payload, pemeriksa
apps/web     Next.js /dasbor, /sensus (Agent 2)  fixtures/   koperasi contoh + implementasi rujukan
firmware     PlatformIO ESP32 (Bryant)           whatsapp/   sumber template + renderer
design       FigCraft (agent desain)             docs/       spesifikasi 00–05, bahan desain, tiket
tools/simulator, infra/, compose*.yaml, justfile
```

`docs/`, `contracts/`, `fixtures/`, `whatsapp/` hanya diubah lewat Bryant (K40).
