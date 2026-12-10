# A02 — Masuk (K45), penjaga peran, pemuat data induk, dan endpoint data induk

**Jalur:** api · **Menulis di:** `apps/api/` (+ resep `justfile` bila perlu) · **Prioritas:** P0
**Mulai setelah:** A01 (sudah di `main`).
**Baca dulu:** `apps/api/CLAUDE.md`; `docs/01-arsitektur.md` §2a, §7; `docs/03-model-data.md` tabel `cooperatives`, `cooperative_settings`, `users`, `sessions`, `recipients`, `blocks`, `monitoring_points`, `devices`, `device_sensors`; `fixtures/README.md` §1–4; `fixtures/tools/fixtures_resolver.py`; kontrak: `info.description` (kode galat), operasi `login`, `getMe`, `logout`, `getCooperative`, `getSettings`, `listBlocks`, `listMonitoringPoints`, `listDevices` beserta `x-roles` dan contohnya; `docs/proposals/2026-12-10-d04-keputusan-tampilan.md` (K45, K46).

## Tujuan

Dasar yang dipakai semua endpoint berikutnya: sesi masuk (cookie `trp_session`, K30), pemeriksaan peran dari `x-roles` kontrak (K33), dan data induk koperasi contoh yang dimuat dari `fixtures/` dengan hasil sama persis dengan pemuat rujukan. Setelah tiket ini, web (W02) bisa masuk ke backend sungguhan untuk keempat peran.

## Urutan tiket backend berikutnya (untuk konteks, jangan dikerjakan di sini)

A03 ingest (02 §6) + pemutaran riwayat fixture lewat normalisasi ingest + catatan fixture (sensus, tindakan, peringatan, pesan) + `resetDemo` · A04 aturan P0 (04 §4.1, 4.3, 4.4) + lapisan penerap (5b) + antrean pesan dan pengirim pratinjau · A05 `getOverview`, `getCatchWeeklySeries`, `listAlerts`, `getAlert`, `listNotifications` (dengan K46) · A06 `submitCensusSurvey`, `getMonthlyReportData`, `setMonitoringPointSource`, `injectDemoReading`.

## Langkah

1. **Sesi (01 §7, K30).** `login`: nomor `phone_e164` + kata sandi (argon2id) → token acak, hash disimpan di `sessions`, cookie `trp_session` httpOnly, SameSite=Lax, Secure hanya di `APP_ENV=prod`. Berlaku 7 hari sejak terakhir dipakai (perpanjang saat dipakai). Salah nomor atau sandi → 401 `invalid_credentials` dengan pesan yang sama untuk keduanya. `logout` menghapus baris sesi → 204. `getMe` sesuai skema `Me` (`user`, `cooperatives[]` dengan `demo_mode`). Jam dari luar (`now` disuntikkan), bukan jam sistem langsung di logika.
2. **Penjaga peran (K33).** Satu dependensi FastAPI yang mengambil peran yang diizinkan dari `x-roles` operasi di kontrak (dibaca dari `SPEC_DIR`), bukan daftar yang diketik ulang per router. Tanpa sesi → 401 `unauthenticated`; peran tidak diizinkan atau bukan anggota koperasi di path → 403 `forbidden`; koperasi tidak ada → 404 `not_found`. `public` dan `any` ditangani sesuai arti di kontrak. Tes: setiap operasi yang sudah dibuat memakai penjaga ini dan perannya sama dengan `x-roles`.
3. **CSRF (01 §7).** Permintaan pengubah data (POST/PUT/PATCH/DELETE) selain `/ingest` dan `/webhooks` wajib `Content-Type: application/json`; selain itu 415 atau 422 dengan Problem Details. Catat pilihan kodenya di laporan; bila butuh kode galat baru, tulis usulan (jangan menambah kode di luar kontrak diam-diam).
4. **Pemuat data induk dari fixture.** Modul di `services/` yang membaca `SPEC_DIR/fixtures/demo/cooperative.json` dengan `now = T` dari luar dan menulis `cooperatives`, `cooperative_settings`, `users` (sandi di-hash argon2id), `recipients`, `blocks`, `monitoring_points`, `devices` (kunci disimpan SHA-256), dan `device_sensors` (pemetaan riwayat dan langsung, `fixtures/README.md` §3). **Belum** memuat `history`, sensus, tindakan, peringatan, atau pesan (itu A03). Idempoten: dijalankan dua kali menghasilkan isi yang sama. Tes wajib: untuk T yang sama, hasilnya sama dengan `fixtures/tools/fixtures_resolver.py` untuk bagian-bagian tersebut (diimpor dari `SPEC_DIR`, bukan disalin).
5. **Perintah pemuatan.** CLI kecil (mis. `uv run python -m app.seed --at 2026-12-16T08:55:00+07:00`) dan resep `just seed` di akar. Dipakai juga oleh tes. Jangan memasang ulang data saat api menyala (itu `resetDemo` di A03).
6. **Endpoint data induk P0:** `getCooperative`, `getSettings`, `listBlocks`, `listMonitoringPoints`, `listDevices`. Respons sama dengan contoh kontrak untuk data fixture (bandingkan field yang tidak bergantung waktu; field waktu dibandingkan setelah dimuat pada T 16 Des 2026 08.55 WIB). `listDevices` tidak pernah mengirim kunci atau hash.
7. **Tes** (pytest, DB nyata seperti A01): masuk ×4 peran → `getMe` sesuai `fixtures` `users[]`; sandi salah dan nomor tak dikenal → 401 `invalid_credentials` yang sama; sesi kedaluwarsa setelah 7 hari tanpa dipakai dan diperpanjang bila dipakai (jam tiruan); `logout` lalu `getMe` → 401; matriks 403 per peran untuk endpoint A02; cookie tidak `Secure` di dev dan `Secure` di prod; validasi kontrak semua respons lewat helper A01; log tidak memuat sandi, token, atau kunci perangkat (tes yang menangkap log).

## Definition of done

- [ ] `cd apps/api && uv run pytest -q && uv run ruff check . && uv run ruff format --check .` lolos.
- [ ] `just check-spec` lolos.
- [ ] `just dev` + `just seed` → `curl -c` / `-b` lewat Caddy: masuk sebagai pengurus → `GET /api/v1/auth/me` 200 → `GET /api/v1/cooperatives/{id}/blocks` 200 → `logout` 204 → `me` 401 (tempel perintah dan ringkasan keluaran).
- [ ] Web nyata (bukan MSW): `cd apps/web && pnpm dev:api` di belakang Caddy, atau jelaskan cara lain; masuk dengan keempat akun sampai layar awal W02. Bila belum bisa karena rute Caddy/compose, jelaskan dan usulkan langkahnya.
- [ ] `docker compose build api` sukses, lalu `docker image prune -f`.
- [ ] `git status --short` hanya `apps/api/` (+ `justfile`, usulan di `docs/proposals/` bila ada).
- [ ] Laporan memuat asumsi dan usulan spesifikasi (bila ada).

## Bukan bagian tiket ini

Ingest, riwayat, aturan, peringatan, pesan, overview, `resetDemo` (A03–A05); kelola pengguna dan penerima (P1).
