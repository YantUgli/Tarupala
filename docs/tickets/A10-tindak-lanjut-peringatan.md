# A10 — Tindak lanjut peringatan dan catatan tindakan PHT

**Jalur:** api · **Menulis di:** `apps/api/` (+ migrasi bila perlu) · **Prioritas:** P1 (L-A3, L-A4).
**Mulai setelah:** A09 di `main` (sudah). Boleh berjalan bersamaan dengan W09 dan gladi teknis 1; P1 baru dianggap selesai setelah gladi P0 lulus (docs/00 §2a).
**Baca dulu:** `apps/api/CLAUDE.md`; `docs/04-aturan-peringatan.md` §5a (status dan siapa yang menutup), §5b (lapisan penerap), §4.8 (hanya untuk tahu kaitannya, lihat langkah 4); `docs/03` tabel `alerts` dan `actions`; `docs/06` §4.2–4.3 (rekap memakai `follow_up`, `resolution_note`, tindakan); `docs/00` K4, K22, K33, K46; kontrak `acknowledgeAlert`, `resolveAlert`, `listActions`, `createAction`, skema `ResolveAlertRequest`, `ActionCreate`, `Action`, `ActionList`, `ActionType`, respons `Forbidden` (`auto_resolve_only`) dan `Conflict` (`alert_already_resolved`); "Catatan dari kurasi A09/W08" di `docs/tickets/README.md`. Kode: `app/routers/dashboard.py` (alerts), `app/services/reports.py`, `app/services/report_pdf.py`, `app/repositories/alerts.py`, `app/routers/deps.py` (peran dari `x-roles`). Tidak perlu membaca `apps/web`, `design/`, `firmware/`.

## Tujuan

Peringatan yang sudah dicek bisa **ditandai sedang ditangani** dan **ditutup dengan catatan**, dan apa yang dikerjakan di kebun bisa **dicatat sebagai tindakan PHT**. Rekap bulanan dan PDF (A06/A09) otomatis menampilkan peringatan itu sebagai "sudah ditindaklanjuti" beserta catatannya, tanpa perubahan di layanan rekap selain yang perlu.

## Langkah

1. **`acknowledgeAlert`** (`open → acknowledged`, K4; peran dari `x-roles`: admin, pengurus, ICS):
   - Isi `acknowledged_at = now`, `acknowledged_by` = pengguna. Balas 200 `Alert` lengkap (bentuk sama dengan `getAlert`, termasuk aturan K46 untuk `notifications`).
   - Sudah `acknowledged` → 200 tanpa perubahan (kontrak: memanggil ulang tidak mengubah apa pun; `acknowledged_by` pertama tetap).
   - Sudah `resolved` → **409 `alert_already_resolved`**.
   - Pemberitahuan level `info`: ikuti kontrak; bila kontrak tidak membedakan, izinkan sesuai `x-roles` dan tulis pilihan Anda di laporan.
2. **`resolveAlert`** (04 §5a + deskripsi kontrak):
   - `yellow`/`red`: pengurus, ICS, admin. `info`: **hanya `tarupala_admin`**; peran lain → **403 `auto_resolve_only`**. Petugas lapangan selalu 403 (K33, sudah dari `x-roles`).
   - `resolution_note` wajib, 1–2000 karakter, dipangkas spasinya; kosong setelah dipangkas → 422.
   - Dari `open` atau `acknowledged` → `resolved`: `resolved_at = now`, `resolved_by` = pengguna, `resolution_note`. Dari `open` langsung boleh (langkah ditangani boleh dilewati, 04 §5a).
   - Sudah `resolved` → **409 `alert_already_resolved`** (tidak menimpa catatan).
   - Bila `action` diisi: buat tindakan dengan `alert_id` = peringatan ini **dalam transaksi yang sama**. Bila `action.block_id` kosong dan peringatan punya `block_id`, pakai blok peringatan; `monitoring_point_id` juga diisi dari peringatan bila kosong. Gagal validasi tindakan → seluruh permintaan 422, peringatan tidak tertutup.
   - Menutup peringatan **tidak** mengirim pesan WhatsApp (04 §5c).
   - Setelah ditutup, aturan yang sama boleh membuat peringatan baru hanya sesuai 04 §5b langkah 2 (`dedupe_key` + `period_key` yang sama diabaikan). Tambahkan tes yang membuktikan menutup Kuning tangkapan minggu ini **tidak** memunculkan Kuning baru minggu yang sama saat data berikutnya masuk.
3. **`createAction`** (semua peran termasuk petugas, `x-roles`):
   - Validasi kontrak: `action_type` dari enum kontrak, `performed_at` tidak di masa depan lebih dari toleransi kecil (mis. 5 menit; tulis nilainya), `description` 1+ karakter, `quantity ≥ 0`.
   - `block_id`, `monitoring_point_id`, `alert_id` harus milik koperasi yang sama; bila tidak → 404 atau 422 sesuai pola galat yang sudah ada (tulis pilihannya). `alert_id` boleh menunjuk peringatan yang sudah ditutup (petugas mencatat hasil cek setelah pengurus menutup).
   - `performed_by` = pengguna. Balas 201 `Action` (`block_code` terisi).
   - Mencatat tindakan **tidak** menutup peringatan; menutup tetap lewat `resolveAlert` (K33: petugas tidak menutup).
4. **Kaitan pengingat feromon (04 §4.8):** aturan `pheromone_due` belum dibuat. **Jangan** membuatnya di tiket ini. Pastikan saja `pheromone_replaced` tersimpan dengan `block_id` boleh kosong (tingkat koperasi), supaya aturan itu nanti bisa membaca dasar tanggalnya.
5. **`listActions`**: urut `performed_at` terbaru lalu `id`, saringan `block_id` dan `action_type`, paging `limit` + `before` dengan aturan paging yang sama seperti `listAlerts`/`listNotifications` (K49: per detik). 422 untuk parameter kueri tidak sah.
6. **Rekap dan PDF:** pastikan `getMonthlyReportData` dan PDF A09 mengambil status, catatan penutupan, dan tindakan baru ini tanpa kode tambahan; bila ada celah, perbaiki di `services/reports.py` (satu sumber, A09 langkah 1).
7. **Perbaikan kurasi A09:** PDF menulis hujan "45,20 mm"; samakan dengan halaman web: **satu desimal** ("45,2 mm"), memakai fungsi format yang sama dengan angka desimal lain di PDF. Data API (`rain_total_mm`) tetap 2 desimal (06 §4.1).
8. **Tes** (pytest, termasuk validasi respons terhadap kontrak):
   - Transisi: open → acknowledged → resolved; open → resolved; acknowledge ulang 200 tanpa perubahan; acknowledge/resolve pada resolved → 409 `alert_already_resolved`.
   - Peran: petugas 403 pada acknowledge/resolve; ICS/pengurus menutup Kuning; ICS/pengurus menutup `info` → 403 `auto_resolve_only`; admin menutup `info`.
   - `resolveAlert` + `action` dalam satu transaksi; `action` tidak sah → 422 dan peringatan tetap terbuka.
   - Tidak ada `notifications` baru setelah menutup.
   - Menutup Kuning minggu ini lalu data tangkapan baru masuk → tidak ada Kuning kedua minggu yang sama.
   - `createAction` oleh petugas dengan `alert_id` peringatan yang sudah ditutup → 201; blok koperasi lain → ditolak.
   - `listActions`: urutan, saringan, paging, 422.
   - Rekap bulan ini setelah menutup: `alerts_resolved` naik, `follow_up = resolved`, `resolution_note` tampil; tindakan baru masuk `actions`. PDF memuat catatan itu dan "45,2 mm".

## Definition of done

- [ ] `cd apps/api && uv run pytest -q && uv run ruff check . && uv run ruff format --check .` lolos. Tempel keluarannya.
- [ ] `just check-spec` lolos.
- [ ] **Uji stack** (`just demo`, `just seed` bila DB kosong, `just reset-demo`): picu Kuning tangkapan (13× +1 tangkapan S1 di simulasi, seperti docs/07 §3 butir 5); sebagai ICS `acknowledge` lalu `resolve` dengan catatan + tindakan `inspection`; sebagai petugas `createAction` `larvae_collection` dengan `alert_id` yang sama; `getMonthlyReportData` bulan ini menunjukkan peringatan itu sudah ditindaklanjuti; buat ulang PDF dan cocokkan. Tempel permintaan dan respons ringkasnya (tanpa kata sandi).
- [ ] `docker image prune -f` setelah uji.
- [ ] `git status --short` hanya `apps/api/` (+ usulan di `docs/proposals/` bila ada).

## Bukan bagian tiket ini

Aturan `pheromone_due` (04 §4.8) dan pengingat sensus; mengubah atau menghapus tindakan; membuka kembali peringatan yang sudah ditutup; tampilan web (W09); WhatsApp Cloud API; mengubah enum `ActionType` di kontrak atau definisi di 06 (bila perlu, tulis usulan).
