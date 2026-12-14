# G02 — Gladi teknis 1 (papan sungguhan, P0 ujung ke ujung)

**Jalur:** api (alat) untuk persiapan, lalu **Bryant** untuk gladi · **Menulis di:** `scripts/gladi/`, resep di `justfile` · **Prioritas:** P0 (gerbang ±16–17 Des, docs/00 §6; kriteria sukses §2b no. 1 dan 4).
**Mulai setelah:** A13, W11 di `main` (sudah); semua barang Skema Satu Papan sudah tiba (F01 langkah 8 lolos 13 Des). Boleh berjalan bersamaan dengan A14, asal stack agent lain tidak memakai port 80 saat gladi.
**Baca dulu:** `docs/07-skenario-peragaan.md` (seluruhnya); `docs/09-panduan-menjalankan.md` §2, §4 (papan, usbipd, `url http://<IP>`), §5, §7; `docs/00` K9, K25, K28, K29, K44, K45, K48, K53; `scripts/gladi/gladi_cadangan.py` dan `scripts/gladi/CHECKLIST.md` (G01); kontrak `getSystemHealth`, `listDevices`, `getOverview`, `setMonitoringPointSource`. Tidak perlu membaca `design/` atau isi rinci `apps/web`.

## Tujuan

Membuktikan bahwa 6 langkah peragaan berjalan **dengan papan `TRP-D01` sungguhan** (IR → S1, `IO0` → H1, JSN-SR04T → G1), **dua kali berturut-turut tanpa gagal**, dalam ±3 menit per putaran. Gladi ini juga menutup butir kurasi yang selama ini ditunda "cek saat gladi". Setelah lulus, butir P1 boleh dinyatakan selesai (§2b no. 4).

## Bagian A — persiapan oleh agent (api alat)

1. **Cek pra-gladi** `scripts/gladi/preflight.py` (Python 3.12, pustaka standar saja, hanya lewat API di Caddy seperti G01) dan resep `just preflight`. Mencetak `OK`/`GAGAL` per butir dan keluar bukan 0 bila ada yang gagal:
   - API dan web menjawab lewat `http://localhost` (dan lewat IP Wi-Fi laptop bila `--ip` diberikan, untuk HP dan papan).
   - `demo_mode` menyala.
   - `getSystemHealth`: `TRP-D01` **online** (bila tidak, cetak petunjuk singkat dari 09 §4 dan §7: usbipd, `url http://<IP>`, hotspot 2,4 GHz K25), `TRP-SIM-02..04` online, kelima tugas worker `ok` (tugas yang belum pernah berjalan dicetak sebagai catatan, bukan galat), antrean `failed` = 0, selisih `server_time` dengan jam laptop ≤ 1 menit.
   - Sumber S1, H1, G1 = `TRP-D01` (bukan simulasi); S2–S4 = simulator. Bila S1/H1/G1 masih di `TRP-SIM-01` (sisa uji `demo/inject` atau gladi cadangan), cetak cara mengembalikannya; jangan mengubahnya otomatis.
   - `getOverview` sebagai pengurus: baseline 07 §4 Langkah 1 (S1 = 0, S2/S3/S4 = 9/10/9, tidak ada Kuning/Merah terbuka). Butir `info` (masa rawan B3) dicetak sebagai catatan.
2. **Daftar periksa** `scripts/gladi/CHECKLIST-TEKNIS.md`, mengikuti 07 §2–§4 dengan papan (bukan mode cadangan), dua kolom putaran, kolom waktu, kolom catatan. Rujuk bagian 07, jangan menyalin seluruhnya. Wajib memuat **butir susulan kurasi** berikut, masing-masing dengan cara cek dan kolom lulus/gagal:
   - Palet di proyektor (K44): Kuning `#FFD54A` dan Merah terbaca jelas dari belakang kelas; Mode panggung terbaca.
   - Kepala 360 px di HP sungguhan: nama koperasi, chip PERAGAAN, tombol Akun (W05/W06).
   - Sensus luring dari HP (W08): matikan data/Wi-Fi HP, isi sensus, kartu "belum terkirim" muncul; nyalakan lagi → terkirim sekali, tanpa Merah ganda.
   - Tombol "+1 tangkapan" dari HP admin di panel peragaan (W07), setelah S1 dipindah ke simulasi; lalu kembalikan S1 ke papan.
   - Kesehatan sistem (W11) dari HP: `TRP-D01` online; cabut daya papan → setelah ±30 detik dan "Muat ulang", Offline; colok lagi → Online. Pemberitahuan `device_offline` tidak membuat Kuning/Merah.
   - "Jalankan evaluasi sekarang" Keduanya → "0 baru" (data contoh).
   - Mode cadangan di tengah putaran: papan dicabut saat Langkah 4 → lanjut lewat 07 §6 tanpa mengulang dari awal (cukup satu kali, di luar dua putaran lulus).
   - (Opsional, bila OpenWA siap) satu pesan Kuning tiba di HP uji dengan penanda simulasi (07 §3 butir 5).
3. **Tes kecil** untuk `preflight.py` bila ada logika selain memanggil API (mis. pembanding baseline), dijalankan dengan pytest dari `apps/api` atau `python -m unittest`; tidak perlu stack.

## Bagian B — gladi oleh Bryant (dan kelompok bila ada)

1. `just demo`, `just reset-demo`, nyalakan papan, `just preflight --ip <IP laptop>` → semua `OK`.
2. Jalankan 07 §4 Langkah 1–6 **dua putaran berturut-turut** dengan `just reset-demo` di antaranya. Isi `CHECKLIST-TEKNIS.md`: waktu per putaran, angka yang terlihat, apa yang gagal.
3. Kerjakan butir susulan kurasi (Bagian A langkah 2).
4. Laporkan ke orkestrator: hasil `just preflight`, checklist yang terisi, foto/tangkapan layar Beranda Mode panggung setelah Langkah 5 dan Rekap setelah Langkah 6, dan setiap ketidaksesuaian dengan 07.

## Definition of done

- [ ] Bagian A: `just preflight` berjalan terhadap `just demo` **tanpa papan** dan melaporkan `TRP-D01` offline dengan petunjuk (tempel keluarannya), lalu **dengan papan** semua `OK` (boleh diserahkan ke Bryant bila agent tidak punya papan). `uv run ruff check scripts/gladi` dan `uv run ruff format --check scripts/gladi` lolos (dari `apps/api`). `just check-spec` lolos.
- [ ] Bagian B: dua putaran berturut-turut lulus dengan papan, masing-masing ≤ ±3 menit; checklist terisi; butir susulan kurasi masing-masing lulus atau tercatat sebagai bug dengan langkah ulangnya.
- [ ] Ketidaksesuaian dengan 07 ditulis di `docs/proposals/<tanggal>-g02-skenario-07.md` (apa, kenapa, dampak); bug aplikasi tidak diperbaiki di tiket ini, dicatat untuk tiket berikutnya.
- [ ] Stack dihentikan setelah gladi (`just down`), `docker image prune -f`.
- [ ] `git status --short` hanya `scripts/gladi/`, `justfile`, dan usulan di `docs/proposals/` bila ada.

## Bukan bagian tiket ini

Perbaikan bug yang ditemukan (tiket berikutnya); perubahan `apps/api`, `apps/web`, `firmware/`, atau `docs/07`; kalibrasi ulang JSN di luar yang sudah ada di F01; WhatsApp Cloud API; gladi bersama kelompok ×2 sebelum hari H (Jan 2027).
