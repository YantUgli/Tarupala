# Usulan: tambahkan respons 422 pada `getRainDailySeries` dan `listCensusSurveys`

**Dari:** A11 (api) · **Tanggal:** 14 Des 2026 · **Status:** diterima (K55, kontrak 1.0.6; `listActions` ikut ditambahkan).

## Masalah

Tiket A11 meminta 422 `validation_error` untuk `days=0` pada `getRainDailySeries` dan untuk `block_id`
yang bukan milik koperasi pada `listCensusSurveys` (pola sama dengan form sensus). Kontrak 1.0.5
hanya mendeklarasikan `401/403/404` pada kedua operasi itu (`getPeatDepthSeries` sudah punya `422`).
Server sudah menjawab 422 untuk keduanya (dan untuk `limit`/`before`/`block_id` yang bukan UUID),
jadi respons itu sah menurut tiket tetapi belum tertulis di kontrak. Tes kontrak otomatis
(`assert_matches_contract`) menolaknya, sehingga tes 422 kedua operasi memakai klien mentah.

## Usulan

Tambah pada `getRainDailySeries` dan `listCensusSurveys`:

```yaml
'422': {$ref: '#/components/responses/ValidationError'}
```

Tidak mengubah respons 200, jadi tambahan murni (naik patch). Web (W10) tidak terpengaruh:
ia tidak mengirim `days` di luar 1–366 dan hanya memakai `block_id` dari `listBlocks`.
