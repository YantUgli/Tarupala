# Usulan: contoh `AlertDetail` untuk Merah sensus B3 dan Kuning gambut G1

**Dari:** Agent 2 (web), tiket W04 · **Tanggal:** 10 Des 2026 · **Untuk:** Bryant (`contracts/` hanya diubah Bryant, K40) · **Status:** diterima Bryant 10 Des 2026 (K48)

## Apa

Tambahkan dua contoh di `components.examples` dan rujuk keduanya dari respons 200 `getAlert`:

- `AlertDetailCensusRed` untuk `a0000000-0000-4000-8000-000000000002` (Merah, sensus blok B3)
- `AlertDetailPeatYellow` untuk `a0000000-0000-4000-8000-000000000003` (Kuning, muka air G1)

## Kenapa

`OverviewDemo.open_alerts` punya 3 peringatan terbuka, tetapi kontrak hanya punya `AlertDetailCatchYellow`. Karena itu MSW membalas 404 `not_found` untuk dua peringatan lainnya, dan layar rincian menampilkan "Rincian peringatan ini belum tersedia." Di desktop, peringatan pertama (Merah) langsung terbuka (D04 L-A1), jadi saat peragaan panel kanan menampilkan keadaan netral itu lebih dulu. Dengan dua contoh ini, rincian ketiga peringatan bisa diperagakan dengan angka yang sama dengan backend.

## Cara angka dihitung

Semua nilai diambil dari contoh dan aturan yang sudah ada. Tidak ada angka baru.

| Field | Merah B3 (04 §4.3) | Kuning G1 (04 §4.4) |
|---|---|---|
| Ringkasan (`id`, `title`, `opened_at`, …) | Sama dengan `OverviewDemo.open_alerts.items[0]` | Sama dengan `OverviewDemo.open_alerts.items[1]` |
| `block_id` | `b0000000-…-000000000003` (B3, fixture `blocks`) | `b0000000-…-000000000003` |
| `monitoring_point_id` | `null` | `50000000-…-000000000021` (G1) |
| `dedupe_key` | `census_red:<block_id>` | `peat_water_low:<monitoring_point_id>` |
| `period_key` | `CensusSurveyDemo.id` | `null` |
| `evidence` | Bentuk 04 §4.3 dengan nilai `CensusSurveyDemo`: `attacked_palms_per_ha` 6,0 (6 pokok / 1 ha) ≥ ambang 5. `damaged_frond_pct` null (tidak ada pelepah diamati), jadi dilewati | Bentuk 04 §4.4: dua bacaan terakhir 36 dan 37 cm (contoh di 04 §4.4; bacaan terakhir = `OverviewDemo` G1 37 cm 02:20:10Z). Garis peringatan 40 − 5 = 35, keduanya di 35–40 → `near_limit` → Kuning |
| `latest_evidence` | Sama dengan `evidence` (baru dibuat, `trigger_count` 1) | Sama |
| `notifications[0].rendered_text` | `whatsapp/templates.py` `render("tarupala_alert_census", examples)` | `render("tarupala_alert_peat", examples)` |
| Penerima pesan | Pengurus Contoh, sama dengan `AlertDetailCatchYellow` | Sama |

Yang masih perlu diputuskan Bryant: id notifikasi (`90000000-…-0002` dan `…-0003` di bawah hanya usulan), serta `sent_at` (di sini dibuat +2 detik dari `created_at`, meniru pola `AlertDetailCatchYellow`).

## Rancangan YAML

```yaml
    AlertDetailCensusRed:
      value:
        id: a0000000-0000-4000-8000-000000000002
        type: census_red
        level: red
        status: open
        title: 'Sensus blok B3: 6,0 pokok terserang/ha (ambang 5)'
        block_code: B3
        monitoring_point_code: null
        opened_at: '2026-12-16T02:14:02Z'
        last_triggered_at: '2026-12-16T02:14:02Z'
        trigger_count: 1
        involves_simulated: false
        block_id: b0000000-0000-4000-8000-000000000003
        monitoring_point_id: null
        device_id: null
        dedupe_key: 'census_red:b0000000-0000-4000-8000-000000000003'
        period_key: e0000000-0000-4000-8000-000000000001
        evidence:
          survey_id: e0000000-0000-4000-8000-000000000001
          surveyed_at: '2026-12-16'
          damaged_frond_pct: null
          attacked_palms_per_ha: 6.0
          triggered_by: [attacked_palms_per_ha]
          thresholds: {census_red_frond_pct: 5, census_red_palms_per_ha: 5}
        latest_evidence:
          survey_id: e0000000-0000-4000-8000-000000000001
          surveyed_at: '2026-12-16'
          damaged_frond_pct: null
          attacked_palms_per_ha: 6.0
          triggered_by: [attacked_palms_per_ha]
          thresholds: {census_red_frond_pct: 5, census_red_palms_per_ha: 5}
        escalated_at: null
        acknowledged_at: null
        acknowledged_by: null
        resolved_at: null
        resolved_by: null
        resolution_note: null
        actions: []
        notifications:
          - id: 90000000-0000-4000-8000-000000000002
            recipient: {id: 9a000000-0000-4000-8000-000000000001, name: Pengurus Contoh, role_label: Pengurus}
            alert_id: a0000000-0000-4000-8000-000000000002
            message_type: alert_yellow_red
            template_name: tarupala_alert_census
            channel: preview
            status: sent
            rendered_text: 'Tarupala – PERINGATAN MERAH. Sensus 16 Des 2026 di blok B3 mencatat 6,0 pokok terserang per ha (ambang 5), melewati ambang pengendalian. Mohon segera lakukan pengendalian kumbang tanduk di blok tersebut dan catat tindakannya di Tarupala. Rincian di dasbor Tarupala.'
            attempt_count: 1
            error: null
            sent_at: '2026-12-16T02:14:04Z'
            status_updated_at: '2026-12-16T02:14:04Z'
            created_at: '2026-12-16T02:14:02Z'
    AlertDetailPeatYellow:
      value:
        id: a0000000-0000-4000-8000-000000000003
        type: peat_water_low
        level: yellow
        status: open
        title: 'Muka air G1 37 cm di bawah permukaan, mendekati batas 40 cm'
        block_code: B3
        monitoring_point_code: G1
        opened_at: '2026-12-16T02:20:10Z'
        last_triggered_at: '2026-12-16T02:20:10Z'
        trigger_count: 1
        involves_simulated: false
        block_id: b0000000-0000-4000-8000-000000000003
        monitoring_point_id: 50000000-0000-4000-8000-000000000021
        device_id: null
        dedupe_key: 'peat_water_low:50000000-0000-4000-8000-000000000021'
        period_key: null
        evidence:
          readings:
            - {measured_at: '2026-12-16T02:20:05Z', depth_cm: 36.0}
            - {measured_at: '2026-12-16T02:20:10Z', depth_cm: 37.0}
          zone: near_limit
          thresholds: {peat_max_depth_cm: 40, peat_warning_margin_cm: 5, peat_confirm_readings: 2}
        latest_evidence:
          readings:
            - {measured_at: '2026-12-16T02:20:05Z', depth_cm: 36.0}
            - {measured_at: '2026-12-16T02:20:10Z', depth_cm: 37.0}
          zone: near_limit
          thresholds: {peat_max_depth_cm: 40, peat_warning_margin_cm: 5, peat_confirm_readings: 2}
        escalated_at: null
        acknowledged_at: null
        acknowledged_by: null
        resolved_at: null
        resolved_by: null
        resolution_note: null
        actions: []
        notifications:
          - id: 90000000-0000-4000-8000-000000000003
            recipient: {id: 9a000000-0000-4000-8000-000000000001, name: Pengurus Contoh, role_label: Pengurus}
            alert_id: a0000000-0000-4000-8000-000000000003
            message_type: alert_yellow_red
            template_name: tarupala_alert_peat
            channel: preview
            status: sent
            rendered_text: 'Tarupala – PERINGATAN KUNING. Muka air gambut di sumur pantau G1 blok B3 berada 37 cm di bawah permukaan, mendekati batas 40 cm (PP 57/2016). Mohon periksa sekat kanal dan pintu air di sekitarnya. Rincian di dasbor Tarupala.'
            attempt_count: 1
            error: null
            sent_at: '2026-12-16T02:20:12Z'
            status_updated_at: '2026-12-16T02:20:12Z'
            created_at: '2026-12-16T02:20:10Z'
```

`device_id` diisi `null` di kedua contoh karena kontrak tidak menyebut perangkat G1 secara pasti di contoh mana pun. Bila backend mengisinya dengan perangkat pemetaan G1 (fixture `device_sensors`), samakan di sini.

## Dampak

- **Kontrak:** hanya contoh baru, tanpa perubahan skema. Versi cukup naik patch (1.0.3).
- **Web:** tidak perlu mengubah kode. Handler `getAlert` di MSW sudah melayani setiap contoh `AlertDetail` menurut `id`; setelah `pnpm gen:api`, peringatan 0002 dan 0003 tidak lagi 404. Layar sudah membaca bentuk `evidence` 04 §4.3/§4.4: angka utama "6,0 pokok terserang per ha / batas 5" dan "37 cm di bawah permukaan / batas 40".
- **Backend (A05):** contoh ini menjadi patokan tes `getAlert`, termasuk aturan K46 (larik `notifications` kosong untuk `field_officer`).

## Catatan lain dari W04 (untuk diputuskan sekalian)

- Fixture `alerts[]` punya pemberitahuan `high_risk_period` (`…00f2`) berstatus `open`, tetapi `OverviewDemo.open_alerts` berisi 3 butir dengan `count_by_level.info = 0`. Sesuai tiket, tab "Terbuka" di MSW mengikuti `OverviewDemo`, jadi pemberitahuan ini tidak tampil di data tiruan. Mohon putuskan mana yang benar: `OverviewDemo` ditambah pemberitahuan itu, atau statusnya di fixture diubah.
