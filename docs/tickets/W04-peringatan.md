# W04 — Daftar dan rincian peringatan (HP + desktop), perbaikan Keluar

**Jalur:** web · **Menulis di:** `apps/web/` · **Prioritas:** P0 (L-A1, L-A2). Tutup peringatan dan catat tindakan (L-A3, L-A4) adalah P1: **bukan** tiket ini.
**Mulai setelah:** W03 dan kontrak 1.0.2 (K47), keduanya sudah di `main`.
**Baca dulu:** `apps/web/CLAUDE.md`; `design/D04-peta-layar.md` 4.0, **L-A1**, **L-A2**; `design/NOTES.md` bagian D06 "Layar 2"; `DESIGN.md` Do/Don't; `docs/04` 8a; catatan W04 di `docs/tickets/README.md`; kontrak `listAlerts`, `getAlert`, contoh `AlertSummaryCatchYellow`, `AlertDetailCatchYellow`, `OverviewDemo.open_alerts`.
**Acuan gambar:** HP `design/exports/v3/2-peringatan-rincian.png` dan `12-petugas-rincian-peringatan.png` (tata letak saja; warna dari token palet B); desktop `design/exports/v4/2-peringatan-desktop.png`.

## Tujuan

Pengurus, ICS, admin, dan petugas bisa melihat semua peringatan dan membuka rinciannya: apa yang harus dilakukan, kenapa muncul, dan apa yang sudah dikerjakan. Ditambah satu perbaikan keamanan dari kurasi A02.

## Langkah

0. **Perbaikan Keluar (wajib, dari kurasi A02).** API sungguhan menolak `POST` tanpa `Content-Type: application/json` dengan 422 (K47, 01 §7), sehingga `use-sign-out.ts` sekarang tidak menghapus sesi di server. Tambahkan middleware `onRequest` di `src/lib/api/client.ts` yang memasang header itu pada setiap permintaan non-GET yang belum punya. Handler MSW meniru aturan ini (422 bila header tidak ada), dan tes memastikan Keluar mengirim header serta sesi tiruan terhapus.
1. **Data tiruan daftar.** Contoh `listAlerts` di kontrak hanya berisi 1 peringatan, padahal `OverviewDemo` punya 3 yang terbuka. `gen-mocks.ts` membentuk respons tab "Terbuka" dari `OverviewDemo.open_alerts.items` (sudah berbentuk `AlertSummary` lengkap), divalidasi terhadap skema. Tab "Selesai" memakai peringatan yang sudah selesai di fixture bila bisa dibentuk tanpa mengarang field; bila tidak, kosong ("Belum ada peringatan yang selesai.").
2. **Data tiruan rincian.** `getAlert` untuk `a…0001` = `AlertDetailCatchYellow`. Untuk `a…0002` (Merah sensus B3) dan `a…0003` (Kuning gambut G1) kontrak **belum punya** contoh `AlertDetail`: jangan mengarang. MSW membalas 404 `not_found`, dan layar menampilkan keadaan netral "Rincian peringatan ini belum tersedia." Tulis usulan `docs/proposals/2026-12-<tgl>-contoh-alert-detail-merah-gambut.md` berisi rancangan dua contoh itu, dihitung dari aturan 04 §4.3 dan §4.4 dengan angka peragaan (B3: 6 pokok terserang, 1 ha → 6,0/ha; G1 37 cm, batas 40) supaya Bryant bisa menambahkannya ke kontrak.
3. **Daftar (L-A1).** Tab "Terbuka" (`status=open&status=acknowledged`) dan "Selesai" (`status=resolved`), halaman berikutnya dengan `limit` + `before`. Urut Merah → Kuning, lalu pemberitahuan `info` dikelompokkan di bawah judul "Pemberitahuan" dengan gaya netral. Baris: lencana tingkat (kata + bentuk), judul pendek dan kalimat tindakan (peta `type` yang sama dengan Beranda, `src/lib/alerts.ts`), SIMULASI bila `involves_simulated`, waktu dibuka. Saring tingkat dengan tombol segmen berlabel. Muat sekali, lalu muat ulang saat `overview.open_alerts` berubah (id, tingkat, atau `last_triggered_at`). **Tanpa polling baru.**
4. **Rincian (L-A2), `/dasbor/peringatan/[id]`.** Lencana + SIMULASI, judul, kotak "Yang harus dilakukan", angka utama dengan batas (10,3 / batas 10), dibuka (WIB), status. Lipatan: "Angka per perangkap" (`evidence.points`, fisik/simulasi), "Angka saat dibuat dan terakhir" (`evidence` vs `latest_evidence`, "dipicu N kali", angka asli 10,25), "Pesan yang dikirim" (`notifications[]` teks utuh + label pratinjau), "Tindakan yang dicatat" (`actions[]`; kosong: "Belum ada tindakan yang dicatat."). Muat ulang saat peringatan ini berubah di `overview`. Tanpa tombol tutup (P1): pengurus/ICS/admin melihat teks netral "Menutup peringatan tersedia di versi berikutnya." atau tidak ada apa-apa (pilih satu, sebutkan di laporan).
5. **Petugas.** Daftar sama. Di rincian: tanpa bagian pesan (K46, larik kosong), teks "Pengurus yang menutup peringatan ini." dan "Laporkan hasil cek ke pengurus." (D03b, karena L-A4 belum ada).
6. **Desktop (≥1024).** Daftar–rincian sesuai D06 Layar 2 (368 / sisa, celah 24): baris terpilih ditandai garis `primary` 2 px, **bukan** warna status; kolom status "Terbuka · Dipicu 1× · Dibuka 09.xx". Tanpa pilihan, peringatan pertama (Merah) langsung terbuka. Rincian dua kolom dengan semua lipatan terbuka; panel bergulir sendiri. Mode panggung tidak punya layar Peringatan sendiri; cukup pastikan tidak ada teks <18 px bila `data-stage` aktif.
7. **Tes:** urutan Merah → Kuning → pemberitahuan; tab dan halaman berikutnya; rincian `AlertDetailCatchYellow` (10,3; 10,25; S1 13 fisik; S2–S4 simulasi; teks pesan utuh; "dipicu 1 kali"); 404 → keadaan netral; petugas tanpa teks pesan; desktop menampilkan daftar + rincian sekaligus dan memilih Merah lebih dulu; daftar/rincian dimuat ulang saat overview berubah tanpa polling baru; Keluar mengirim `Content-Type` dan sesi terhapus; kuning/merah hanya di lencana tingkat.

## Definition of done

- [ ] `cd apps/web && pnpm lint && pnpm typecheck && pnpm test && pnpm check:api && pnpm check:colors` lolos.
- [ ] `pnpm dev` (MSW): tangkapan layar atau deskripsi untuk daftar + rincian di 360 px (pengurus dan petugas) dan 1280×800 (pengurus).
- [ ] Tidak ada polling selain `getOverview` (cara memeriksanya disebutkan).
- [ ] Keluar terhadap API sungguhan: bila stack backend tersedia (`just dev` + `just seed`), tunjukkan bahwa setelah Keluar `GET /api/v1/auth/me` dengan cookie lama membalas 401. Bila tidak tersedia, sebutkan dan andalkan tes MSW.
- [ ] `docker compose build web` sukses, `grep` data tiruan di image → 0, lalu `docker image prune -f`.
- [ ] `just check-spec` lolos; `git status --short` hanya `apps/web/` + usulan di `docs/proposals/`.

## Bukan bagian tiket ini

Tutup peringatan, sedang ditangani, catat tindakan (L-A3, L-A4, P1); halaman Pesan; Grafik penuh; backend.
