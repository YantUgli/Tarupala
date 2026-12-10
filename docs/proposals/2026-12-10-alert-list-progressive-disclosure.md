# Usulan: angka pemicu peringatan cukup di layar rincian (04 §8a)

- **Tanggal:** 10 Des 2026
- **Asal:** desain D03 (revisi mobile-first), disetujui arahnya oleh Bryant
- **Berkas yang diubah bila disetujui:** `docs/04-aturan-peringatan.md` §8a, butir "Daftar peringatan"
- **Kontrak:** tidak berubah
- **Diterapkan:** 10 Des 2026 (Fase 2)

## Apa

Butir §8a sekarang:

> **Daftar peringatan:** Kuning dan Merah memakai warna status, sedangkan pemberitahuan memakai gaya netral. Setiap peringatan menampilkan angka saat dibuat (`evidence`), angka terakhir (`latest_evidence`), jumlah pemicu, dan tombol tutup dengan kolom catatan.

Usulan pengganti:

> **Daftar peringatan:** Kuning dan Merah memakai warna status, sedangkan pemberitahuan memakai gaya netral. Setiap kartu di daftar menampilkan tingkat, judul pendek, satu kalimat tindakan (tempat yang dicek: blok, titik, atau `top_point`), dan label "simulasi" bila `involves_simulated`.
>
> **Rincian peringatan:** menampilkan tindakan di paling atas, lalu satu angka utama dengan batasnya. Angka saat dibuat (`evidence`), angka terakhir (`latest_evidence`), jumlah pemicu (`trigger_count`), dan teks pesan WhatsApp tetap ada di layar ini, boleh dalam baris yang bisa dibuka. Tombol tutup dengan catatan (pilihan cepat + kolom teks bebas) ada di layar rincian, hanya untuk peran yang boleh menutup (K33).

## Kenapa

1. **Pengguna.** Pengurus koperasi, ICS, dan petugas lapangan banyak yang literasi digitalnya terbatas dan memakai HP 360 px. Empat angka plus tombol tutup di setiap kartu daftar membuat satu layar HP hanya muat 1–2 peringatan dan sulit dicerna. Di D03 tiap kartu cukup menjawab "apa yang terjadi" dan "apa yang harus dilakukan".
2. **Kontrak sudah begini.** Di `contracts/openapi.yaml`, isi daftar (`AlertSummary`) tidak memuat `evidence` maupun `latest_evidence`; kedua kolom itu hanya ada di `Alert` (rincian). Jadi §8a yang sekarang tidak bisa dipenuhi daftar tanpa memanggil rincian per peringatan atau mengubah kontrak. Usulan ini menyelaraskan dokumen dengan kontrak, bukan sebaliknya.
3. **Tidak ada informasi yang dibuang.** Semua angka tetap tampil satu ketukan dari daftar, dan prinsip 6 (Kuning/Merah hanya untuk peringatan, simulasi berlabel) tetap berlaku.

## Dampak

- **Agent 2 (`apps/web`):** daftar peringatan memakai `AlertSummary` apa adanya; angka pemicu, riwayat, dan form tutup dibangun di halaman rincian (`GET /alerts/{id}`). Judul pendek dan kalimat tindakan adalah teks tampilan di kode web, dipetakan dari `alert.type` (lihat `design/NOTES.md` D03); `title` dari API tidak diubah dan menjadi cadangan untuk jenis yang belum dipetakan.
- **Agent 1 (`apps/api`), kontrak, fixtures, template WhatsApp:** tidak ada perubahan.
- **Peragaan (§8b):** langkah 2, 3, dan 5 tetap memunculkan peringatan yang sama; angka 10,25 / 6 pokok/ha / kedalaman air ditunjukkan dengan membuka rincian.
- **Risiko:** satu ketukan tambahan saat peragaan untuk menunjukkan angka. Dimitigasi dengan angka utama + batas yang tampil langsung di atas layar rincian.
