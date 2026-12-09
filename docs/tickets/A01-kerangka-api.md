# A01 — Kerangka backend, Docker, dan tes kontrak

**Jalur:** api · **Menulis di:** `apps/api/`, `compose*.yaml`, `infra/`, `.dockerignore` · **Prioritas:** P0
**Baca dulu:** `apps/api/CLAUDE.md`; `docs/01-arsitektur.md` Bagian 2a, 5, 7, 8; `contracts/openapi.yaml` (operasi `getHealth`); `docs/03-model-data.md` (untuk rancangan migrasi).

## Tujuan

Fondasi yang membuat tiket backend berikutnya tinggal mengisi logika: paket Python, image Docker dari akar repo (K39), Compose yang bisa `up`, koneksi PostgreSQL, endpoint kesehatan, dan tes kontrak otomatis.

## Langkah

1. `apps/api/pyproject.toml` dengan uv (Python 3.12): fastapi, uvicorn[standard], pydantic-settings, sqlalchemy>=2, psycopg[binary], alembic, apscheduler<4, httpx, argon2-cffi, python-dateutil, jinja2; dev: pytest, ruff, openapi-core (atau jsonschema + pyyaml) untuk tes kontrak.
2. Struktur `app/` sesuai 01 §2a (`routers/ services/ rules/ repositories/ senders/ models/ schemas/ main.py worker.py config.py`). Modul kosong boleh, tetapi impor harus jalan.
3. `app/config.py`: `DATABASE_URL`, `APP_ENV`, `WA_SENDER`, `REPORTS_DIR`, `SPEC_DIR` (bawaan: `/app/spec` bila ada, selain itu akar repo yang dicari dari lokasi berkas).
4. `GET /api/v1/health` persis sesuai kontrak: 200 `{status, db, server_time}`; 503 Problem Details `db_unavailable` bila DB tak terjangkau.
5. Problem Details (RFC 9457) sebagai penanganan galat global, termasuk 422 validasi dengan `errors[]`.
6. Alembic terpasang; migrasi pertama membuat **seluruh** tabel dan indeks di 03 (termasuk indeks unik parsial `alerts` dan `device_sensors`). Enum sesuai 03.
7. `apps/api/Dockerfile` (dibangun dari akar repo, K39) + `.dockerignore` di akar. `compose.yaml` sesuai 01 §5b; `compose.dev.yaml` (db di 5432, kode dipasang sebagai volume, reload). Healthcheck api dan db.
8. `app/worker.py`: proses APScheduler yang menyala dan mencatat "worker siap" (jadwal diisi tiket berikutnya).
9. Tes:
   - `tests/test_health.py` (DB tes nyata via Compose atau testcontainers).
   - `tests/test_contract.py`: validasi respons `/health` terhadap skema kontrak; siapkan helper yang dipakai ulang untuk semua endpoint berikutnya.
   - `tests/test_spec_access.py`: `SPEC_DIR` bisa membaca `fixtures/demo/cooperative.json` dan mengimpor `whatsapp/templates.py`, lalu me-render satu pesan contoh dan hasilnya sama dengan contoh 05 §11.
10. `justfile` di akar sudah punya resep `dev`, `test`, `demo`; sesuaikan bila perlu tanpa menghapus resep yang ada.

## Definition of done

- [ ] `just check-spec` lolos (tidak boleh rusak).
- [ ] `cd apps/api && uv run pytest -q && uv run ruff check .` lolos.
- [ ] `just dev` → `curl localhost/api/v1/health` membalas 200 lewat Caddy.
- [ ] `docker compose build api` sukses dari akar repo dan image berisi `/app/spec/fixtures/demo/cooperative.json`.
- [ ] `uv run alembic upgrade head` membuat semua tabel 03; `alembic downgrade base` bersih.
- [ ] Laporan memuat daftar asumsi dan usulan spesifikasi (bila ada) di `docs/proposals/`.
