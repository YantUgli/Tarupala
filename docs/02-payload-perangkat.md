# Spesifikasi Payload Perangkat

**Status:** TERKUNCI (9 Desember 2026) · **Pemilik:** Bryant
**Pembaruan 9 Des (K29):** titik awal penghitung kumulatif dihitung per pemetaan perangkat, bukan per titik pantau (Bagian 6 langkah 6–7). Format payload tidak berubah.
**Berlaku untuk:** ESP32 percontohan (Wi-Fi), simulator, dan penerima LoRa di alat lapangan nanti. Ketiganya mengirim format yang **sama persis**.

Konvensi: semua nama field dan nilai enum memakai bahasa Inggris (keputusan K13). Waktu dalam ISO 8601 dengan zona waktu.

---

## 1. Prinsip

1. **Penghitung kumulatif.** Perangkat mengirim total sejak penghitung terakhir direset (mis. `catch_total: 57`), bukan jumlah baru sejak kiriman sebelumnya. Server menghitung selisihnya. Akibatnya kiriman yang hilang tidak menghilangkan hitungan (hanya rincian waktunya), dan **perangkat tidak perlu antrean** saat jaringan putus.
2. **Nomor urut (`seq`) naik terus** dan disimpan di NVS, sehingga tetap berlanjut setelah papan mati. Pasangan `(device_id, seq)` dipakai untuk menolak kiriman ganda.
3. **Satu papan boleh membawa beberapa sensor.** Server memetakan `sensor` → titik pantau lewat tabel `device_sensors`. Di percontohan satu papan membawa tiga sensor; di lapangan satu papan = satu modul. Formatnya sama.
4. **Konversi satuan dilakukan di server**, bukan di firmware. Kalibrasi bisa diubah tanpa flash ulang.
5. **Status simulasi tercatat di registri perangkat** (`devices.is_simulated`), bukan di payload. Simulator mengirim format yang sama persis.
6. **Server mengatur interval kirim** lewat respons. Mode peragaan (beberapa detik) dan mode lapangan (harian) diubah dari dasbor tanpa flash ulang.

---

## 2. Endpoint

```
POST /api/v1/ingest
Content-Type: application/json
X-Device-Key: <kunci API per perangkat>
```

## 3. Contoh payload

```json
{
  "schema": 1,
  "device_id": "TRP-D01",
  "seq": 1532,
  "sent_at": "2026-12-16T09:12:30+07:00",
  "time_ok": true,
  "via": "wifi",
  "gateway_id": null,
  "rssi": -61,
  "battery_mv": null,
  "readings": [
    { "sensor": "ir1",  "kind": "catch_total",       "value": 57 },
    { "sensor": "btn1", "kind": "rain_tips_total",   "value": 12 },
    { "sensor": "us1",  "kind": "water_distance_cm", "value": 43.5 }
  ]
}
```

## 4. Definisi field

| Field | Tipe | Wajib | Keterangan |
|---|---|---|---|
| `schema` | integer, nilai `1` | ya | Nomor format payload |
| `device_id` | string, pola `^TRP-[A-Z0-9-]{2,32}$` | ya | Harus cocok dengan perangkat pemilik `X-Device-Key` |
| `seq` | integer ≥ 0 | ya | Naik 1 per kiriman, disimpan di NVS |
| `sent_at` | string date-time atau `null` | ya | Waktu perangkat saat mengirim |
| `time_ok` | boolean | ya | `true` bila jam perangkat sudah sinkron (NTP di percontohan, RTC di lapangan) |
| `via` | `"wifi"` \| `"lora"` | ya | Jalur kirim |
| `gateway_id` | string atau `null` | ya | Diisi penerima LoRa; `null` untuk Wi-Fi langsung |
| `rssi` | integer (dBm) atau `null` | ya | Kekuatan sinyal; boleh `null` di percontohan (K14) |
| `battery_mv` | integer atau `null` | ya | Tegangan baterai; `null` di percontohan (K14) |
| `readings` | array, minimal 1 item | ya | Lihat tabel berikut |

**Item `readings`**

| Field | Tipe | Keterangan |
|---|---|---|
| `sensor` | string, pola `^[a-z0-9_]{1,16}$` | Kunci sensor di papan (mis. `ir1`, `btn1`, `us1`) |
| `kind` | enum | Lihat tabel jenis |
| `value` | number | Nilai mentah sesuai jenis |

**Jenis pembacaan (`kind`)**

| `kind` | Sumber | Arti `value` | Normalisasi di server |
|---|---|---|---|
| `catch_total` | Sensor inframerah E18-D80NK (sentinel) | Total benda lewat sejak penghitung direset | Selisih dengan kiriman sebelumnya → jumlah tangkapan |
| `rain_tips_total` | Penakar jungkit (percontohan: tombol) | Total pulsa sejak direset | Selisih × `mm_per_tip` (bawaan 0,2) → mm hujan |
| `water_distance_cm` | Sensor ultrasonik JSN-SR04T (percontohan Gambut) | Jarak sensor ke permukaan air | `value − sensor_offset_cm` → kedalaman muka air di bawah permukaan gambut (cm, positif = di bawah permukaan) |
| `water_column_cm` | Sensor tekanan celup (alat lapangan Gambut, nanti) | Tinggi kolom air di atas sensor | Dinormalkan ke besaran yang sama dengan `water_distance_cm`; parameter kalibrasinya ditambahkan saat alat lapangan dibuat |

---

## 5. Respons

**200 OK** (diterima, termasuk kiriman ganda):

```json
{
  "accepted": true,
  "duplicate": false,
  "next_interval_s": 5,
  "server_time": "2026-12-16T02:12:31Z"
}
```

- `duplicate: true` bila `(device_id, seq)` sudah pernah diterima. Perangkat tidak perlu berbuat apa-apa.
- `next_interval_s`: interval kirim berikutnya yang harus dipakai perangkat (dari pengaturan koperasi atau perangkat).
- `server_time`: boleh dipakai perangkat sebagai cadangan jam bila NTP gagal.

**Galat**

| Kode | Kapan |
|---|---|
| 401 | `X-Device-Key` tidak ada atau tidak dikenal |
| 403 | Kunci valid tetapi `device_id` tidak cocok, atau perangkat dinonaktifkan |
| 422 | Payload tidak sesuai skema |

---

## 6. Pemrosesan di server (urutan)

1. Validasi skema → autentikasi kunci → cocokkan `device_id`.
2. Cek ganda `(device_id, seq)`. Bila ganda: balas 200 `duplicate: true`, berhenti.
3. Simpan payload mentah ke `ingest_messages` (jejak audit; semua angka bisa dihitung ulang dari sini).
4. Tentukan waktu efektif: `sent_at` bila `time_ok: true`, selain itu waktu terima server.
5. Untuk tiap item `readings`: cari pemetaan `device_sensors(device_id, sensor)` yang aktif pada **waktu efektif** kiriman (`active_from ≤ t < active_to`, atau `active_to` kosong; K48) → titik pantau. Item tanpa pemetaan disimpan mentah saja dan dicatat sebagai peringatan operasional.
6. Normalisasi penghitung kumulatif, selalu dibandingkan dengan **bacaan sebelumnya dari pemetaan yang sama** (K29):
   - **Kiriman pertama dari suatu pemetaan** = titik awal (selisih 0), agar total lama tidak terhitung sekaligus. Pemetaan baru dibuat setiap kali papan dipasang, diganti, atau dipindah, dan setiap kali sumber titik dialihkan ke perangkat tiruan atau dikembalikan (mode cadangan, `01-arsitektur.md` Bagian 3f). Dengan begitu, sisa total dari papan lain tidak pernah menjadi tangkapan palsu. Tangkapan yang terjadi selama sumber dialihkan tidak terhitung.
   - **Total turun** (mis. flash dihapus) = penghitung direset: selisih = `value`, tandai `counter_reset = true`. Tidak pernah menghasilkan angka negatif.
   - **`seq` lebih kecil dari `last_seq` tetapi bukan ganda** (mungkin terjadi di LoRa): simpan mentah, lewati perhitungan selisih, tandai di log.
7. Simpan ke `readings` beserta `device_sensor_id` (pemetaan yang dipakai), perbarui `devices.last_seen_at` dan `last_seq`.
8. Jalankan evaluasi aturan untuk titik pantau yang terdampak (`04-aturan-peringatan.md`).
9. Balas 200 dengan `next_interval_s`.

---

## 7. Catatan firmware (percontohan)

- Penghitung (`catch_total`, `rain_tips_total`) dan `seq` disimpan di NVS (Preferences).
- Debounce: inframerah memakai jeda kunci ±300 ms setelah satu hitungan [H, dikalibrasi saat uji benda jatuh]; tombol ±50 ms.
- Jangkauan E18-D80NK diatur lewat potensiometer agar dinding ember seberang tidak ikut terdeteksi.
- ECHO JSN-SR04T melewati pembagi tegangan (5 V → 3,3 V).
- `water_distance_cm` dikirim sebagai median beberapa sampel untuk meredam pantulan.
- Wi-Fi dikonfigurasi lewat WiFiManager; jam dari NTP; interval kirim mengikuti `next_interval_s`.

## 8. Catatan LoRa (alat lapangan, nanti)

Sentinel mengirim paket biner ringkas lewat LoRa P2P (920–923 MHz). Penerima di kantor koperasi menerjemahkannya menjadi JSON di atas, mengisi `via: "lora"`, `gateway_id`, dan `rssi`, lalu meneruskannya ke endpoint yang sama. Server tidak membedakan sumbernya. Format biner LoRa didefinisikan saat alat lapangan dibuat.

---

## 9. JSON Schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://tarupala.id/schemas/device-payload.schema.json",
  "title": "Tarupala device payload",
  "type": "object",
  "additionalProperties": false,
  "required": ["schema", "device_id", "seq", "sent_at", "time_ok", "via", "gateway_id", "rssi", "battery_mv", "readings"],
  "properties": {
    "schema": { "const": 1 },
    "device_id": { "type": "string", "pattern": "^TRP-[A-Z0-9-]{2,32}$" },
    "seq": { "type": "integer", "minimum": 0 },
    "sent_at": { "type": ["string", "null"], "format": "date-time" },
    "time_ok": { "type": "boolean" },
    "via": { "enum": ["wifi", "lora"] },
    "gateway_id": { "type": ["string", "null"], "maxLength": 64 },
    "rssi": { "type": ["integer", "null"], "minimum": -150, "maximum": 0 },
    "battery_mv": { "type": ["integer", "null"], "minimum": 0, "maximum": 10000 },
    "readings": {
      "type": "array",
      "minItems": 1,
      "maxItems": 16,
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": ["sensor", "kind", "value"],
        "properties": {
          "sensor": { "type": "string", "pattern": "^[a-z0-9_]{1,16}$" },
          "kind": { "enum": ["catch_total", "rain_tips_total", "water_distance_cm", "water_column_cm"] },
          "value": { "type": "number", "minimum": 0 }
        }
      }
    }
  }
}
```

Salinan berkasnya ada di `contracts/device-payload.schema.json` (K41). `contracts/check_contract.py` memastikan keduanya sama.
