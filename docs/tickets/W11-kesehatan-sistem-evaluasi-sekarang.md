# W11 — Kesehatan sistem dan tombol "Jalankan evaluasi sekarang"

**Jalur:** web · **Menulis di:** `apps/web/` · **Prioritas:** P1 (L-D4, 04 §6).
**Mulai setelah:** A11/W10 di `main` (sudah). Bisa mulai bersamaan dengan A12 memakai MSW; **uji stack sungguhan menunggu A12 di `main`** (bila A12 belum di-merge saat Anda sampai di DoD, laporkan uji MSW dan tandai uji stack sebagai tertunda).
**Baca dulu:** `apps/web/CLAUDE.md`; `design/D04-peta-layar.md` **L-D2**, **L-D4** (dan prinsip "Teknologi yang bekerja diam-diam"); `DESIGN.md` Do/Don't (Kuning/Merah hanya untuk peringatan); `docs/04` §6 (tombol hanya saat `demo_mode`); `docs/00` K9, K34, K56; kontrak `getSystemHealth` (`SystemHealth`), `evaluateNow` (`DemoEvaluateRequest`, `DemoEvaluateResult`, 403 `demo_mode_off`). Kode: `src/app/dasbor/kesehatan/page.tsx` (masih `NotYet`), `src/components/demo/demo-panel.tsx` (pola tombol, log hasil, reset dua langkah), `src/components/devices/devices-screen.tsx` (penanda online/offline/simulasi yang sudah ada), `src/lib/api/queries.ts`.

## Tujuan

Saat gladi dan peragaan, admin bisa melihat dari HP **apakah perangkat, antrean pesan, dan jadwal worker sehat**, dan bisa **menjalankan evaluasi harian/mingguan seketika** dari panel peragaan untuk memperlihatkan pemberitahuan masa rawan atau Kuning tren.

## Langkah

1. **Kesehatan sistem** (L-D4, `/dasbor/kesehatan`, hanya `tarupala_admin`, menggantikan `NotYet`):
   - **Perangkat:** `device_uid`, Online/Offline/Belum pernah mengirim, "terakhir terlihat" (relatif + waktu WIB), lencana SIMULASI bila `is_simulated`. Pakai penanda yang **sama** dengan layar Perangkat (L-D2); gaya netral (offline bukan Merah).
   - **Antrean pesan:** angka `queued` dan `failed`. Bila `failed > 0`, tautan ke layar Pesan. Gaya netral, angka tebal.
   - **Jadwal:** satu baris per `jobs[]` dengan nama Indonesia (`message_queue` → "Kirim pesan", `device_offline` → "Cek perangkat offline", `monthly_report` → "Rekap bulanan", `daily_evaluation` → "Evaluasi harian 06.00", `weekly_evaluation` → "Evaluasi mingguan Senin 00.05"; nama yang tidak dikenal tampil apa adanya), waktu terakhir berjalan, dan status. `null` → "Belum pernah berjalan". `error` ditulis jelas ("Gagal") dengan ikon, **bukan** Kuning/Merah.
   - Baris atas: "Waktu server" dari `server_time` (WIB) + selisih dengan jam HP bila lebih dari 1 menit (membantu saat jam laptop salah).
   - **Tanpa polling** (K34): dimuat saat layar dibuka, plus tombol "Muat ulang" dan waktu "Diperbarui …". Galat 403/401 memakai keadaan bersama yang sudah ada.
   - HP: kartu bertumpuk. Desktop: tiga panel/tabel. Tidak masuk Mode panggung.
2. **Tombol "Jalankan evaluasi sekarang"** di panel peragaan (`/dasbor/peragaan`, admin):
   - Pilihan cakupan: Harian, Mingguan, Keduanya (`scope` `daily`/`weekly`/`all`; bawaan Keduanya). Satu ketukan, tanpa konfirmasi kedua (aman diulang).
   - Hasil masuk ke log hasil panel yang sudah ada: "Evaluasi keduanya: 1 baru, 0 diperbarui, 0 ditutup" + waktu.
   - 403 `demo_mode_off` → pesan "Mode peragaan sedang mati" (netral).
   - Sesudah berhasil, batalkan cache `overview`, daftar peringatan, dan Kesehatan sistem supaya pemberitahuan baru tampil segera.
   - Letakkan di atas "Reset peragaan", terpisah jelas dari tombol berbahaya itu.
3. **Navigasi:** "Kesehatan" sudah ada di peta navigasi admin; pastikan tampil di menu "Lainnya" (HP) dan samping (desktop), dan tidak tampil untuk peran lain.
4. **Tes** (Vitest + MSW, data dari contoh kontrak `getSystemHealth`/`evaluateNow`): label nama tugas + nama tak dikenal; `null` → "Belum pernah berjalan"; `error` tanpa kelas warna Kuning/Merah; tautan Pesan hanya bila `failed > 0`; tidak ada `refetchInterval`; tombol evaluasi mengirim `scope` yang dipilih, menulis log, membatalkan cache; 403 `demo_mode_off`; peran selain admin tidak melihat menu maupun tombol.

## Definition of done

- [ ] `cd apps/web && pnpm lint && pnpm typecheck && pnpm test && pnpm check:api && pnpm check:colors` lolos. Tempel keluarannya.
- [ ] **Uji stack sungguhan** (setelah A12 di `main`: `just demo`, `just reset-demo`): Kesehatan sistem menunjukkan `TRP-SIM-01..04` online dan kelima tugas dengan waktu terakhir; hentikan simulator `TRP-SIM-02` (`docker compose stop simulator` atau sejenis) → setelah ±30 detik dan "Muat ulang", perangkat itu Offline; "Jalankan evaluasi sekarang" Keduanya dua kali → log menunjukkan kali kedua "0 baru". Tangkapan layar 360 px dan 1280 px untuk Kesehatan sistem dan panel peragaan dengan log evaluasi.
- [ ] `docker compose build web` sukses; data tiruan dan `mockServiceWorker.js` tetap tidak ada di image; lalu `docker image prune -f`.
- [ ] `just check-spec` lolos; `git status --short` hanya `apps/web/` (+ usulan di `docs/proposals/` bila ada).

## Bukan bagian tiket ini

Backend (A12); RSSI/sinyal atau ikon Wi-Fi (hanya data yang ada di kontrak); mengubah atau mengirim ulang pesan `failed`; kelola perangkat (L-D2 ubah); pengingat sensus/feromon; Mode panggung.
