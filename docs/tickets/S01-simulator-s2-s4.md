# S01 — Simulator perangkat S2–S4 (profil `demo`)

**Jalur:** api (alat) · **Menulis di:** `tools/simulator/`, layanan `simulator` di `compose.yaml`, `.env.example`, resep `test` di `justfile` · **Prioritas:** P0 (tanpa ini `just demo` gagal dan S2–S4 dianggap offline 30 detik setelah reset)
**Mulai setelah:** A03 (ingest) di `main`. Kerjakan di worktree sendiri: `just agent sim` → `../tarupala-sim`, branch `agent/sim`. Boleh paralel dengan A06.
**Baca dulu:** `docs/02-payload-perangkat.md` (seluruhnya, terutama §1, §3–§6); `contracts/device-payload.schema.json`; `fixtures/README.md` §3, §4, §6; `docs/01` §1a, §5a, §5d; `docs/04` §3b (offline); `docs/00` K9, K16, K29, K48. Tidak perlu membaca `apps/web`, `design/`, atau isi aturan.

## Tujuan

Setelah `just demo` dan `just reset-demo`, S2, S3, dan S4 tampil **online, berlabel simulasi, dengan tangkapan minggu ini tetap 9, 10, 9**. Keadaan itu bertahan selama simulator berjalan, sehingga rata-rata peragaan tetap pasti: S1 butuh 13 benda untuk Kuning.

## Langkah

1. **Proses** `python -m simulator` (Python 3.12, **hanya pustaka standar** saat berjalan: `urllib`, `json`, `time`, `logging`). Tiga perangkat dijalankan dalam satu proses: `TRP-SIM-02`, `-03`, `-04`.
   - Tiap perangkat punya satu sensor `ir1` dengan `kind: catch_total`.
   - Nilainya **tetap** (bawaan 0, tanpa tangkapan tambahan; `fixtures/README.md` §4). Kiriman pertama setelah reset menjadi titik awal pemetaan baru (K29), jadi 9/10/9 dari fixture tidak berubah.
2. **Payload** persis 02 §3–§4. Isinya:
   - `schema: 1`;
   - `seq` = detik epoch, dengan `max(epoch, seq_terakhir + 1)` supaya tetap naik walau dua kiriman jatuh di detik yang sama atau proses dimulai ulang;
   - `sent_at` waktu sekarang dengan zona, `time_ok: true`, `via: "wifi"`;
   - `gateway_id`, `rssi`, `battery_mv` diisi `null`.
   - Dikirim dengan `POST` ke `SIM_INGEST_URL` (bawaan `http://caddy/api/v1/ingest`), header `X-Device-Key` dan `Content-Type: application/json`. Jalurnya sama dengan ESP32.
3. **Interval:**
   - Ikuti `next_interval_s` dari respons 200 per perangkat. Batasi ke `SIM_MAX_INTERVAL_S` (bawaan 30). Alasannya, di luar `demo_mode` server membalas 86400; setelah `demo_mode` dinyalakan, simulator harus kembali mengirim cepat.
   - Galat jaringan, 5xx, 401, atau 403 (mis. DB belum di-seed atau sedang reset): catat satu baris log, coba lagi tiap 5 detik, **jangan pernah keluar**.
   - Galat 422 berarti payload salah. Catat galatnya dan tetap coba lagi, karena tes harus mencegah keadaan ini.
   - Mulai tiap perangkat dengan jeda acak kecil supaya kirimannya tidak serentak.
4. **Konfigurasi** lewat env, dengan nilai bawaan di `compose.yaml` dan contoh di `.env.example`:
   - `SIM_DEVICES` = `TRP-SIM-02:trp-demo-key-sim02,TRP-SIM-03:trp-demo-key-sim03,TRP-SIM-04:trp-demo-key-sim04`. Kunci ini adalah kunci contoh fixture, bukan rahasia; kunci produksi tidak pernah ditulis di repo.
   - Simulator **menolak menyala** bila daftar memuat `TRP-D01` atau `TRP-SIM-01`. Data simulasi tidak boleh dikirim atas nama papan fisik (aturan tetap 4, K9), dan `TRP-SIM-01` milik server (input tiruan, A06).
5. **Image dan Compose:**
   - `tools/simulator/Dockerfile` dari `python:3.12-slim`, berjalan sebagai pengguna non-root, tanpa pip install saat berjalan.
   - Layanan `simulator` tetap di profil `demo`. Tambahkan `depends_on` caddy, `restart: unless-stopped`, dan env di atas.
   - `just demo` (`--wait`) harus lolos dengan simulator ikut berjalan.
6. **Log:** satu baris per kiriman, berisi `device_id`, `seq`, status, dan `next_interval_s`. Jangan mencatat kunci perangkat.
7. **Tes:** pytest di `tools/simulator/tests/`. `pyproject.toml` memakai uv; pytest dan jsonschema hanya sebagai dependensi dev. Yang diuji:
   - payload sah terhadap `contracts/device-payload.schema.json`;
   - `seq` selalu naik, termasuk dua kiriman di detik yang sama dan setelah mulai ulang;
   - interval mengikuti `next_interval_s` dan dibatasi `SIM_MAX_INTERVAL_S`;
   - galat 401, 5xx, dan putus jaringan membuat simulator mencoba lagi, bukan keluar (server tiruan `http.server` di thread);
   - penolakan `TRP-D01`/`TRP-SIM-01`.
   - Tambahkan tes simulator ke resep `just test`.

## Definition of done

- [ ] `cd tools/simulator && uv run pytest -q` lolos, dan `just test` ikut menjalankannya.
- [ ] `just check-spec` lolos.
- [ ] Uji lewat stack:
  1. `APP_ENV=demo` di `.env`, lalu `just demo` sukses dan semua layanan sehat.
  2. `just seed` (bila DB kosong), lalu `just reset-demo`.
  3. Tunggu ≥60 detik, lalu `curl` `getOverview` sebagai pengurus: S2–S4 `is_simulated: true`, `is_offline: false`, tangkapan minggu ini 9/10/9, `catch.offline_points` tidak memuat S2–S4.
  4. Hentikan layanan simulator saja (`docker compose stop simulator`). Setelah >30 detik ketiganya `is_offline: true`. Nyalakan lagi, dan ketiganya kembali online.
  5. Lampirkan ringkasan keluaran `curl` dan log simulator, lalu hentikan stack.
- [ ] `docker compose --profile demo build simulator` sukses, ukuran image disebut, lalu `docker image prune -f`.
- [ ] `git status --short` hanya berisi `tools/simulator/`, `compose.yaml`, `.env.example`, `justfile` (ditambah usulan di `docs/proposals/` bila ada).

## Bukan bagian tiket ini

- Meniru penerima LoRa (`via: "lora"`, `gateway_id`) dan pemakaian simulator untuk uji otomatis skenario penuh (P1).
- Tangkapan, hujan, atau gambut yang berubah-ubah.
- Input tiruan dan pindah sumber (A06, di server).
- Firmware.
