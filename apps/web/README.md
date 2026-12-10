# apps/web

Tampilan Tarupala: Next.js 16 (App Router) + TypeScript, Tailwind 4 + shadcn/ui, TanStack Query,
React Hook Form + Zod, openapi-fetch, MSW. Aturan kerja ada di `CLAUDE.md` (folder ini dan akar repo).

```
pnpm install
pnpm gen:api       # schema.d.ts + contract-examples.gen.json dari ../../contracts/openapi.yaml
pnpm dev           # dengan MSW (NEXT_PUBLIC_API_MOCKING=enabled); tanpa MSW: pnpm dev:api
pnpm lint && pnpm typecheck && pnpm test
pnpm check:api     # gagal bila berkas hasil generate tidak sama dengan kontrak
pnpm check:colors  # gagal bila ada warna di src/ yang tidak ada di DESIGN.md
```

Rute: `/dasbor`, `/dasbor/rekap`, `/sensus`, `/masuk`.

- Tipe API dan data tiruan **tidak ditulis tangan**: keduanya hasil `pnpm gen:api` dan ikut di-commit
  (image Docker dibangun dari `apps/web` saja, tanpa `contracts/`).
- Tema: token palet B dari frontmatter `DESIGN.md` di `src/app/globals.css`; palet bawaan Tailwind dimatikan.
- Image: `docker compose build web` dari akar repo (`output: "standalone"`).
