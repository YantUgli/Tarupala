# W01 — Kerangka web, tipe dari kontrak, dan MSW

**Jalur:** web · **Menulis di:** `apps/web/` · **Prioritas:** P0
**Baca dulu:** `apps/web/CLAUDE.md`; `docs/01-arsitektur.md` Bagian 2 (web) dan 5a; `contracts/openapi.yaml` bagian `info.description` dan `components.examples`; `docs/04` Bagian 8a.

## Tujuan

Aplikasi Next.js yang bisa jalan tanpa backend (MSW) dengan data yang sama persis dengan contoh kontrak, sehingga tiket tampilan berikutnya tinggal membangun layar. Tampilan visual sengaja netral sampai token desain (D01) disetujui.

## Langkah

1. `pnpm create next-app` (App Router, TypeScript, Tailwind, ESLint, `src/`), `output: "standalone"`.
2. shadcn/ui init dengan tema netral; lucide-react; TanStack Query; Recharts; React Hook Form + Zod.
3. Kontrak:
   - skrip `gen:api` → `openapi-typescript ../../contracts/openapi.yaml -o src/lib/api/schema.d.ts`;
   - `src/lib/api/client.ts` memakai `openapi-fetch` dengan `baseUrl: "/api/v1"`;
   - CI lokal `pnpm check:api` gagal bila `schema.d.ts` tidak sama dengan hasil generate terbaru.
4. MSW (browser + node): handler untuk semua operasi P0 yang mengembalikan **contoh dari kontrak** (baca `components.examples` saat build, bukan salin tangan). Aktif bila `NEXT_PUBLIC_API_MOCKING=enabled`.
5. Format bersama di `src/lib/format.ts` + tes: `fmtDec(10.25) → "10,3"`, tanggal `16 Des 2026`, rentang minggu `14–20 Des 2026`, waktu di zona `Asia/Jakarta` (cocokkan aturan dengan `whatsapp/templates.py`).
6. Rute kerangka: `/dasbor` (polling `getOverview` tiap 3 detik, tampilkan JSON ringkas atau kartu polos), `/dasbor/rekap`, `/sensus` (formulir polos sesuai `CensusSurveyCreate` dengan validasi Zod), `/masuk`.
7. `apps/web/Dockerfile` (standalone) agar `compose.yaml` layanan `web` bisa dibangun.
8. Tes: Vitest untuk `format.ts` dan satu tes komponen yang merender data `OverviewDemo` lewat MSW dan memastikan "10,3" dan label "simulasi" untuk S2–S4 muncul.

## Definition of done

- [ ] `pnpm install && pnpm gen:api && pnpm lint && pnpm typecheck && pnpm test` lolos.
- [ ] `pnpm dev` dengan MSW: `/dasbor` menampilkan angka `OverviewDemo` dan berganti setiap 3 detik tanpa galat konsol.
- [ ] `/sensus` menolak `palms_attacked > palms_observed` di sisi klien.
- [ ] Tidak ada warna kuning/merah selain untuk status peringatan; tidak ada palet merek karangan.
- [ ] `docker compose build web` sukses dari akar repo.
