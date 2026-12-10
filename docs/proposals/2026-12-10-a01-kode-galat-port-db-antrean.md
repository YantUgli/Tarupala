# Usulan dari A01 (kerangka api): kode galat, port db dev, indeks antrean

**Dari:** Agent 1 (api), tiket A01 · **Tanggal:** 10 Des 2026 · **Status:** diterima Bryant 10 Des 2026 (K47)
**Menyentuh:** `contracts/openapi.yaml` (`info.description`), `docs/01-arsitektur.md` §5b dan §5d, `docs/03-model-data.md` (`notifications`)

Kode sudah berjalan dengan asumsi teraman di bawah; tidak ada berkas K40 yang diubah.

## 1. Dua kode galat tambahan: `internal_error` dan `method_not_allowed`

**Apa.** Tambahkan ke daftar `code` di `info.description` kontrak:
- `internal_error`: 500, galat tak terduga di server (detail internal tidak pernah dikirim ke klien);
- `method_not_allowed`: 405, metode HTTP tidak ada untuk path itu (mis. `DELETE /health`).

**Kenapa.** Penanganan galat global (A01 langkah 5) harus selalu membalas Problem Details dengan `code`. Daftar kode di kontrak tidak punya kode untuk 500 dan 405, padahal keduanya pasti bisa terjadi.

**Dampak.** Hanya menambah nilai pada field `code` yang bertipe `string` bebas. Skema `Problem` tidak berubah, jadi tes kontrak tetap lolos. Agent 2 cukup menampilkan pesan umum untuk keduanya. **Dipakai sekarang** di `apps/api/app/problems.py`.

## 2. `DB_HOST_PORT` untuk `compose.dev.yaml`

**Apa.** Catat di 01 §5d: `DB_HOST_PORT` (hanya dev, bawaan `5432`) = port host untuk db di `compose.dev.yaml`.

**Kenapa.** Di laptop pengembangan, port 5432 sudah dipakai PostgreSQL bawaan Ubuntu, jadi `just dev` gagal kalau port db dikunci ke 5432. Port db juga sekarang diikat ke `127.0.0.1` saja, sesuai 01 §7 (db tidak dibuka ke jaringan).

**Dampak.** Tidak ada untuk `demo` dan `prod` (db tidak dibuka ke host). Sudah dicantumkan sebagai komentar di `.env.example`. `.env` lokal di worktree ini memakai `DB_HOST_PORT=5434`.

## 3. Ketergantungan caddy → web tidak wajib selama W01 belum selesai

**Apa.** Di `compose.yaml`, caddy menunggu `api` sehat, dan `web` ditandai `required: false`. `just dev` menjalankan `db api worker caddy` saja bila `apps/web/Dockerfile` belum ada, lalu kembali ke perilaku penuh setelah W01 menambahkannya.

**Kenapa.** DoD A01 (`just dev` → `/api/v1/health` 200 lewat Caddy) tidak bergantung pada tiket jalur web.

**Dampak.** 01 §5b bisa memuat `depends_on` caddy versi ini. Untuk `just demo` tidak ada perbedaan setelah W01.

## 4. (Untuk tiket antrean pesan) indeks antrean `notifications`

**Apa.** Tambahkan ke 03: indeks parsial `notifications (next_attempt_at) WHERE status = 'queued'`.

**Kenapa.** worker mengambil antrean setiap 2 detik dengan `SELECT … WHERE status='queued' AND next_attempt_at <= now FOR UPDATE SKIP LOCKED` (01 §3c). Tanpa indeks, kueri ini memindai seluruh `notifications`, yang terus bertambah.

**Dampak.** Satu migrasi kecil di tiket pengirim antrean. **Belum dibuat di A01**, karena migrasi pertama sengaja persis sama dengan 03.
