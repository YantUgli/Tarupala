# A08 — Pengirim OpenWA dengan pengaman K50

**Jalur:** api · **Menulis di:** `apps/api/`, layanan `openwa` di `compose.yaml`, `.env.example`, `.bayen/tech-map.md` · **Prioritas:** P1, opsional (K50)
**Mulai setelah:** Bryant memindahkan kode OpenWA yang belum di-commit ke branch `agent/openwa` (perintahnya ada di laporan kurasi 12 Des). Kerjakan di worktree `../tarupala-openwa`, branch `agent/openwa`. Kode awal sudah ada di sana: `app/senders/openwa.py`, `tests/test_openwa_sender.py`, `get_sender("openwa")`, setelan `openwa_*` di `config.py`, dan layanan `openwa` (profil `openwa`) di `compose.yaml`.
**Baca dulu:** `apps/api/CLAUDE.md`; `docs/00` **K50**, K6, K9, K28, K37, K49; `docs/05-pesan-whatsapp.md` §7 (pengirim, status, coba ulang); `docs/01-arsitektur.md` §3c, §5d (`DEMO_RECIPIENT_PHONES`); kode: `app/senders/`, `app/worker.py`, `app/services/message_queue.py`, `app/config.py`, `app/services/seed.py` (penggantian nomor saat reset). Tidak perlu membaca `apps/web`, `design/`, `firmware/`.

## Tujuan

Dengan `WA_SENDER=openwa`, pesan peringatan peragaan sampai ke HP uji lewat nomor WhatsApp cadangan. Pengirim ini **tidak mungkin** mengirim ke nomor di luar daftar uji, dan tidak mungkin berjalan di luar mode `demo`.

## Langkah

1. **Pengaman K50 (1): hanya `demo`.** Bila `APP_ENV` bukan `demo`, setiap kirim lewat OpenWA langsung `PermanentSendError("pengirim OpenWA hanya untuk mode peragaan (K50)")`, sehingga pesan `failed` tanpa coba ulang. Pola ini sama dengan `cloud_api.py` sebelum P1. Selain itu, tolak menyala dengan pesan jelas bila `WA_SENDER=openwa` tetapi `APP_ENV` bukan `demo`: lakukan pemeriksaan saat worker mulai dan catat satu baris log.
2. **Pengaman K50 (2): hanya nomor uji.** Sebelum memanggil HTTP, normalkan `to_e164` lalu bandingkan dengan `demo_recipient_phone_list`.
   - Nomor yang tidak ada di daftar → `PermanentSendError("nomor tidak ada di daftar uji")`. Permintaan HTTP **tidak boleh** dikirim.
   - Daftar kosong → semua pesan `failed` dengan galat yang sama.
   - Nomor HP tidak boleh muncul di log maupun di `error` (aturan yang sudah ada di `message_queue.py`).
3. **Image dipatok (K50 (4)).** Cari repositori sumber image `rmyndharis/openwa`, pilih versi rilis bertag, lalu tulis di `compose.yaml` sebagai `image: rmyndharis/openwa:<tag>@sha256:<digest>`.
   - Di laporan, catat repositori sumber, tag, digest, lisensi, dan endpoint yang dipakai (`/api/sessions/{sessionId}/messages/send-text`, header `X-API-Key`; dikoreksi K52). Cocokkan endpoint itu dengan dokumentasi versi yang dipatok.
   - Bila sumber image tidak jelas atau tidak ada tag versi, **berhenti di langkah ini** dan laporkan. Jangan memakai `latest`.
4. **Compose dan env.**
   - Port tetap hanya `127.0.0.1`.
   - `OPENWA_API_KEY` hanya di `.env`, tidak pernah di Git. Di `.env.example`, tambahkan komentar singkat: nomor cadangan, profil `openwa`, cara scan QR (rujuk dokumentasi OpenWA), dan bahwa penerima hanya `DEMO_RECIPIENT_PHONES`.
   - Pastikan `worker` bisa menjangkau `openwa` lewat jaringan Compose bila profil `openwa` aktif.
5. **Tes** (pytest, tanpa jaringan; pakai `httpx.MockTransport` atau klien tiruan):
   - mode non-`demo` → `failed`, tanpa permintaan HTTP;
   - nomor di luar daftar → `failed`, tanpa permintaan HTTP; daftar kosong → `failed`;
   - nomor di daftar → permintaan dengan `chatId` `<digit>@c.us`, `text` = `rendered_text`, header `X-API-Key`;
   - 429/5xx/timeout → transient (coba ulang sesuai 05 §7.3); 4xx lain → `failed`;
   - `provider_message_id` diisi dari respons; channel `whatsapp`;
   - penanda simulasi (K9) tetap ada di teks yang dikirim, karena teks diambil apa adanya dari `rendered_text`.
6. **Tech-map** `.bayen/tech-map.md`: entri OpenWA berisi nama, peran (pengirim opsional uji/peragaan), alasan dipilih (tanpa Meta Business dan persetujuan template), alternatif (Cloud API = jalur resmi P1, pratinjau = P0), dan file yang memakainya.
7. **Usulan dokumen** `docs/proposals/<tanggal>-a08-openwa.md`: baris `WA_SENDER=openwa` untuk 05 §7, langkah persiapan untuk 07 §3 butir 5 (scan QR, nomor cadangan, `DEMO_RECIPIENT_PHONES`), dan baris variabel `OPENWA_*` untuk tabel env di 01.

## Definition of done

- [ ] `cd apps/api && uv run pytest -q && uv run ruff check . && uv run ruff format --check .` lolos. Tempel keluarannya. Bila unduhan paket gagal karena jaringan, ulangi dengan `UV_HTTP_TIMEOUT=120`, dan jangan melaporkan lolos sebelum benar-benar berjalan.
- [ ] `just check-spec` lolos.
- [ ] `docker compose config` valid untuk profil `demo` dan `demo` + `openwa`. Image yang dipatok bisa ditarik (`docker compose --profile openwa pull openwa`).
- [ ] **Uji sungguhan oleh Bryant** (agent menyiapkan langkahnya di laporan, tidak menjalankannya): scan QR dengan nomor cadangan, isi `DEMO_RECIPIENT_PHONES` dengan HP uji, `just reset-demo`, 13× +1 tangkapan S1 → satu pesan Kuning tiba di HP uji dengan penanda simulasi.
- [ ] `docker image prune -f` setelah uji.
- [ ] `git status --short` hanya `apps/api/`, `compose.yaml`, `.env.example`, dan usulan di `docs/proposals/`. `.bayen/` tidak ikut ke Git (sudah di-ignore global).

## Bukan bagian tiket ini

Pengirim Cloud API (P1 tersendiri); tampilan web; template Meta; webhook status terkirim/dibaca; mengubah `docs/` selain usulan.
