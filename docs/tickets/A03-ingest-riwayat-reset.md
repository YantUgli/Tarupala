# A03 — Ingest perangkat, pemutaran riwayat fixture, dan Reset peragaan

**Jalur:** api · **Menulis di:** `apps/api/`, `compose*.yaml`, `justfile` · **Prioritas:** P0
**Mulai setelah:** A02 (sudah di `main`) dan kontrak 1.0.2 (K47).
**Baca dulu:** `apps/api/CLAUDE.md`; `docs/02-payload-perangkat.md` §2–6 + `device-payload.schema.json`; `docs/01-arsitektur.md` §3a, §3f, §7; `docs/03-model-data.md` tabel `devices`, `device_sensors`, `ingest_messages`, `readings`, `census_surveys` (nilai turunan), `actions`, `alerts`, `notifications`; `docs/04-aturan-peringatan.md` §3b, §8c; `fixtures/README.md` (seluruhnya, terutama §3, §5, §6); `fixtures/tools/fixtures_resolver.py` dan `verify_fixtures.py`; kontrak: `ingestDevicePayload`, `resetDemo`, kode galat di `info.description`; usulan A02 §4 (catatan `last_seq`, `created_at`).

## Tujuan

Data perangkat bisa masuk dan tersimpan benar, dan satu tombol "Reset peragaan" mengembalikan koperasi contoh ke keadaan awal peragaan dengan angka yang sama persis dengan fixture. Setelah tiket ini, A04 tinggal menambahkan aturan di titik sambung yang sudah ada.

## Langkah

1. **Ingest (02 §6 langkah 1–7, 9).** `POST /ingest` dengan `X-Device-Key` (SHA-256 dicocokkan dengan `devices.api_key_hash`). Urutan dan galat persis 02 §5–6: 401 `device_key_invalid`, 403 `device_mismatch`/`device_inactive`, 422 skema, 200 `duplicate: true` untuk `(device_id, seq)` ganda. Waktu efektif dari `sent_at` bila `time_ok`, selain itu waktu terima (jam disuntikkan). Normalisasi kumulatif per **pemetaan** (K29): kiriman pertama = titik awal (selisih 0), total turun = `counter_reset`, `seq` mundur bukan ganda = simpan mentah tanpa selisih. Item tanpa pemetaan disimpan mentah + log. Perbarui `last_seen_at`, `last_seq`. `next_interval_s` sesuai 04 §3b (`rules/device_status.py` dari A02).
2. **Titik sambung aturan (langkah 8).** Setelah `readings` tersimpan, panggil satu fungsi `on_readings_stored(...)` dalam transaksi yang sama, dengan daftar titik pantau terdampak. Di A03 fungsinya kosong (tidak melakukan apa-apa) dan bisa dimatikan lewat parameter (dipakai saat memutar riwayat). A04 mengisinya.
3. **Satu service ingest untuk semua sumber.** Kiriman HTTP, pemutaran riwayat, dan nanti input tiruan (A06) memakai fungsi yang sama; tidak ada jalur kedua yang menulis `readings`.
4. **Reset peragaan (`resetDemo`, 04 §8c, `fixtures/README.md` §5).** Hanya `tarupala_admin`, hanya bila `demo_mode` (403 `demo_mode_off` sesuai kontrak), ditolak di `APP_ENV=prod`. Satu transaksi: hapus data transaksi + `device_sensors` + `monthly_reports` (dan berkas PDF-nya), perbarui data induk lewat pemuat A02 (sandi disetel ulang, **sesi tetap**), buat pemetaan riwayat + langsung, putar riwayat lewat service ingest dengan aturan dan pesan **mati**, lalu masukkan sensus (nilai turunan dihitung server sesuai 03), tindakan, peringatan, dan pesan riwayat (`rendered_text` dari `whatsapp/templates.py` lewat `SPEC_DIR`, tidak dikirim). `DEMO_RECIPIENT_PHONES` menggantikan nomor penerima secara berurutan. `last_seq` `TRP-SIM-01` = nomor urut riwayat terakhir. Balas `{reset_at, fixtures_loaded: true}`.
5. **`just seed` dan `just reset-demo`.** `seed` (A02) tetap untuk DB kosong; `reset-demo` memanggil endpoint. Bila `seed` sebaiknya ikut memutar riwayat, jelaskan pilihanmu di laporan.
6. **Compose (K47, usulan A01 no. 3).** `web` kembali wajib: caddy menunggu `web` dan `api`; hapus `required: false`. `just dev` dan `just demo` menyalakan semua layanan.
7. **Tes** (pytest, DB nyata):
   - ingest: kunci salah/tidak ada, perangkat lain, nonaktif, skema salah, ganda, titik awal per pemetaan, `counter_reset`, `seq` mundur, item tanpa pemetaan, `time_ok: false`; respons divalidasi terhadap kontrak;
   - **reset untuk enam saat reset di `fixtures/README.md` §8**: isi `readings` (per titik, per minggu/hari), `alerts`, `actions`, `census_surveys`, `notifications` sama dengan keluaran `fixtures_resolver.py` untuk T yang sama; keadaan `fixtures/README.md` §6 terpenuhi (S1 0, S2 9, S3 10, S4 9 minggu ini; hujan hari ini 0; G1 29,5 cm);
   - **S1 tepat butuh 13 kiriman +1** (sesudah kiriman titik awal) dari `TRP-D01` setelah reset pada 16 Des 2026 08.55 WIB untuk rata-rata 10,25 (dihitung dari `readings`; peringatannya A04);
   - reset dua kali berturut-turut → hasil sama; sesi presenter tetap berlaku setelah reset; 403 untuk peran lain dan bila `demo_mode` mati; tidak jalan di `APP_ENV=prod`.

## Definition of done

- [ ] `cd apps/api && uv run pytest -q && uv run ruff check . && uv run ruff format --check .` lolos.
- [ ] `just check-spec` lolos.
- [ ] `just dev` → `just reset-demo` → 1 kiriman titik awal (total 0, K29) lalu 13× `curl POST /api/v1/ingest` dengan kunci `trp-demo-key-d01` (seq naik, total kumulatif 1…13) lewat Caddy → kueri SQL menunjukkan S1 minggu ini 13 dan rata-rata 10,25 (tempel perintah + keluaran ringkas). Kiriman ke-14 dengan `seq` sama → `duplicate: true`.
- [ ] `docker compose build api` sukses, lalu `docker image prune -f`.
- [ ] `git status --short` hanya `apps/api/`, `compose*.yaml`, `justfile` (+ usulan di `docs/proposals/` bila ada).

## Bukan bagian tiket ini

Aturan dan peringatan baru, antrean dan pengirim pesan (A04); overview dan peringatan (A05); input tiruan, pindah sumber, sensus HTTP, rekap (A06); simulator perangkat.
