# Usulan: saringan `alert_id` pada `listActions`

**Dari:** W09 (web) · **Tanggal:** 13 Des 2026 · **Status:** ditolak (13 Des, kurasi W09): `getAlert.actions[]` sudah cukup; kontrak tidak diubah.

## Masalah

Rincian peringatan menampilkan "Tindakan yang dicatat". `getAlert` sudah membawa `actions[]`,
tetapi setelah petugas mencatat hasil cek, web ingin daftar itu segar tanpa memuat ulang
seluruh rincian, dan ingin memastikan tindakan dari peringatan itu muncul walau `actions[]`
kosong di sebuah versi API. `listActions` hanya punya saringan `block_id` dan `action_type`.

## Yang dilakukan web sekarang

`useAlertActions` (`apps/web/src/lib/api/queries.ts`) memanggil `listActions?block_id=<blok
peringatan>&limit=50`, membaca sampai 5 halaman (`before` = `next_before`), dan menyaring
`alert_id` di klien. Hasilnya digabung dengan `getAlert.actions[]` per `id`. Untuk peringatan
tingkat koperasi (`block_id` null, mis. tangkapan Kuning) web memuat semua blok dan menyaring.

Biayanya: sampai 5 permintaan 50 baris untuk satu rincian bila koperasi punya banyak tindakan.

## Usulan

Tambah parameter kueri opsional pada `listActions`:

```yaml
- name: alert_id
  in: query
  schema: {type: string, format: uuid}
```

Perilaku: hanya tindakan dengan `alert_id` itu, urutan dan halaman sama seperti sekarang.
Tidak mengubah respons, jadi tambahan murni (kontrak 1.0.x → naik patch). Setelah itu web
mengganti penyaringan di klien dengan satu permintaan.

Alternatif: tidak menambah apa-apa dan mengandalkan `getAlert.actions[]` (sudah di kontrak).
Itu cukup bila A10 mengisinya dan rincian dimuat ulang setelah `createAction`/`resolveAlert`
(web memang membatalkan cache rincian). Usulan ini hanya menghapus pekerjaan sampingan di klien.
