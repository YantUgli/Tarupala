# A07 — Pemberitahuan perangkat offline (`device_offline`, 04 §4.9)

**Jalur:** api (+ satu pemeriksaan kecil di web) · **Menulis di:** `apps/api/` (+ migrasi bila perlu); `apps/web/` **hanya** untuk label jenis `device_offline` bila belum ada · **Prioritas:** P1 (K19)
**Mulai setelah:** G01 lulus (aturan tetap 6: P0 dulu). Kerjakan di worktree sendiri: `just agent api` → `../tarupala-api`, branch `agent/api`.
**Baca dulu:** `apps/api/CLAUDE.md`; `docs/04-aturan-peringatan.md` **§3b**, §5 (siklus hidup, penerap, kebijakan pesan 5c), §6, **§4.9**, **§9h (DO-01..07)**, §9i (PN); `docs/05-pesan-whatsapp.md` baris `device_offline` (tanpa template, tanpa pesan); `docs/01-arsitektur.md` §3d (jadwal worker "tiap 10 detik"); `docs/03-model-data.md` `alerts.device_id`; `docs/00` K9, K19, K49; `fixtures/tools/rules_ref.py` (`offline_threshold_s`, kasus DO); kontrak: `AlertSummary`, `Alert`, `AlertType`, `Overview.open_alerts`. Kode yang sudah ada: `app/rules/device_status.py`, `app/services/alert_applier.py`, `app/worker.py`, `app/services/ingest.py` (titik sambung `on_readings_stored`).

## Tujuan

Bila sebuah perangkat aktif berhenti mengirim lebih lama dari batas 3b, Beranda dan daftar Peringatan menampilkan **pemberitahuan netral** "TRP-D01 tidak mengirim data sejak 09.12". Pemberitahuan ditutup otomatis begitu data masuk lagi. Tidak ada pesan WhatsApp. Ini kalimat pembeda Tarupala: pemantauan yang benar-benar berjalan.

## Langkah

1. **Fungsi aturan murni** `evaluate_device_offline(...)` di `app/rules/` (tanpa DB, `now` dari luar). Pakai `device_status.is_offline` dan `effective_interval_s` yang sudah ada. Jangan menulis ulang definisi 3b.
   - Keluaran: niat buka (`AlertIntent`) atau tutup, dengan `dedupe_key = device_offline:<device_id>` dan `period_key = <last_seen_at UTC Z>`, atau `never` untuk perangkat yang belum pernah mengirim.
   - **Judul** sesuai 04 §4.9, jam dalam zona koperasi dengan format `HH.MM`. Bila `last_seen_at` bukan hari ini (zona koperasi), tambahkan tanggal, mis. "sejak 15 Des 09.12". Ini asumsi; catat di usulan.
   - **`evidence`** (bentuknya belum ditetapkan 04; pakai bentuk ini dan ajukan di usulan): `device_uid`, `is_simulated`, `last_seen_at`, `threshold_s`, `affected_points` (kode titik pantau dengan pemetaan aktif ke perangkat itu), dan `simulated_points` (= `affected_points` bila perangkatnya simulasi, selain itu kosong), sehingga `involves_simulated` mengikuti K9.
   - `level = info`, `block_code` dan `monitoring_point_code` `null`, `device_id` terisi.
2. **Pemeriksaan tiap 10 detik** di worker (job APScheduler baru di `build_scheduler`, `coalesce=True`): untuk tiap koperasi, ambil perangkat `is_active = true`, jalankan aturan, lalu terapkan lewat lapisan penerap yang sudah ada (buat / abaikan bila `period_key` sudah dipakai). **Tanpa** antrean pesan (04 §5c, 05).
3. **Penutupan otomatis:**
   - Di `on_readings_stored` (transaksi ingest yang sama): bila perangkat pengirim punya `device_offline` terbuka, tutup otomatis. Pakai jalur `resolve` otomatis yang sudah ada, tanpa pesan.
   - Saat perangkat dinonaktifkan (`is_active = false`), tutup pemberitahuannya (DO-05). Bila endpoint nonaktifkan belum ada di P0, cukup tutup pada pemeriksaan 10 detik berikutnya dan sebutkan di laporan.
4. **Perangkat milik server `TRP-SIM-01`** punya `report_interval_s` satu tahun di fixture, jadi otomatis tidak dianggap offline. Pastikan lewat tes; **jangan** menambah pengecualian berdasarkan nama perangkat.
5. **Reset peragaan** (`resetDemo`) menghapus pemberitahuan `device_offline` seperti peringatan lain. Perhatikan: tanpa papan, TRP-D01 akan mendapat "belum pernah mengirim data" ±30 detik setelah reset. Itu perilaku yang benar; sebutkan di laporan untuk skenario 07.
6. **Web (pemeriksaan kecil):** pastikan jenis `device_offline` punya label Indonesia di peta jenis peringatan (mis. "Perangkat tidak mengirim data") dan tampil sebagai butir `info` bergaya **netral** (aturan tetap 3), bukan kuning atau merah. Bila semuanya sudah generik dan benar, jangan ubah apa pun di web dan sebutkan di laporan.
7. **Tes** (pytest):
   - `pytest.mark.parametrize` untuk **DO-01..DO-07**, hasilnya sama dengan `rules_ref.py` untuk batas waktu;
   - judul (hari ini, hari lain, belum pernah mengirim) dan bentuk `evidence`; `involves_simulated` benar untuk perangkat simulator;
   - penerap: pemeriksaan berulang tidak menggandakan; putus–sambung–putus menghasilkan dua baris (DO-07); data masuk menutup pemberitahuan; **tidak ada baris `notifications`** yang dibuat;
   - `TRP-SIM-01` tidak pernah offline dengan fixture bawaan;
   - `getOverview`: butir `info` muncul di `open_alerts` dan `count_by_level.info`, diurutkan setelah Merah dan Kuning.

## Definition of done

- [ ] `cd apps/api && uv run pytest -q && uv run ruff check . && uv run ruff format --check .` lolos.
- [ ] Bila web diubah: `cd apps/web && pnpm test && pnpm lint && pnpm typecheck` lolos.
- [ ] `just check-spec` lolos.
- [ ] Uji stack: `just demo` → `just reset-demo` → dalam ±40 detik muncul "TRP-D01 belum pernah mengirim data" (papan mati) → `docker compose stop simulator` → dalam ±40 detik muncul pemberitahuan untuk TRP-SIM-02..04 → `docker compose start simulator` → ketiganya tertutup otomatis. Tempel keluaran `just status` dan kueri `listAlerts?level=info` di laporan. Hentikan stack setelahnya.
- [ ] `just gladi-cadangan` (G01) tetap lulus 2 putaran dengan pemberitahuan TRP-D01 tercatat sebagai catatan `info`.
- [ ] `docker compose build api` sukses, lalu `docker image prune -f`.
- [ ] `git status --short` hanya `apps/api/` (+ `apps/web/` bila langkah 6 perlu, + usulan di `docs/proposals/`).
- [ ] Usulan `docs/proposals/<tanggal>-a07-device-offline.md`: bentuk `evidence`, format judul lintas hari, dan catatan untuk 07 (pemberitahuan TRP-D01 saat gladi tanpa papan).

## Bukan bagian tiket ini

Pesan WhatsApp untuk `device_offline` (05 belum menentukan penerima); endpoint `evaluateNow` (P1 terpisah); aturan P1 lain (4.2, 4.5–4.8); perubahan firmware.
