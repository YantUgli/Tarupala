# Spesifikasi Arsitektur

**Status:** TERKUNCI (9 Desember 2026). Keputusan yang dipakai: K25–K30, K37, dan K39–K42 di `00-brief-dan-rencana-kerja.md`. · **Pemilik:** Bryant
**Pembaruan 9 Des malam (K39–K42):** build context api dari akar repo (Bagian 5a–5b), struktur repo ditambah `whatsapp/`, `design/`, `docs/tickets/`, dan `CLAUDE.md` (Bagian 9), perintah `justfile` baru (Bagian 5e).
**Dipakai oleh:** Agent 1 (api, worker, Compose), Agent 2 (web), Bryant (firmware dan jaringan), serta `07-skenario-peragaan.md`.
**Rujukan:** `02-payload-perangkat.md` (kontrak perangkat), `03-model-data.md` (tabel), `04-aturan-peringatan.md` (mesin aturan dan jadwal evaluasi).

Konvensi: nama layanan, variabel, dan kode berbahasa Inggris (K13). Status: **✓** sudah diperiksa, **[H]** asumsi, **[U]** wajib diuji di gladi teknis 1.

---

## 1. Gambaran

### 1a. Peragaan (laptop + hotspot HP)

```mermaid
flowchart LR
  subgraph HOTSPOT["Hotspot HP 2,4 GHz"]
    ESP["Papan ESP32<br/>S1, H1, G1 fisik"]
    HP["HP presenter<br/>sensus + dasbor"]
    subgraph LAPTOP["Laptop Dell 5320 · Docker Compose"]
      CADDY["caddy :80"]
      WEB["web · Next.js"]
      API["api · FastAPI"]
      WORKER["worker · APScheduler"]
      DB[("db · PostgreSQL 16")]
      SIM["simulator · S2–S4<br/>(profil demo)"]
    end
  end
  WA["WhatsApp Cloud API"]
  ESP -- "POST /api/v1/ingest" --> CADDY
  HP --> CADDY
  CADDY -- "/api/*" --> API
  CADDY -- "selain /api" --> WEB
  SIM --> CADDY
  API --> DB
  WORKER --> DB
  WORKER -- "internet HP" --> WA
```

Proyektor menampilkan dasbor dari browser laptop (`http://localhost/dasbor`).

### 1b. Produksi (VPS, nanti)

```mermaid
flowchart LR
  S["Sentinel ×4<br/>+ Hujan/Gambut"] -- "LoRa P2P 920–923 MHz" --> R["Penerima<br/>kantor koperasi"]
  R -- "HTTPS, Wi-Fi kantor" --> C["caddy :443<br/>VPS"]
  U["Dasbor & sensus<br/>HP/PC pengurus, petugas"] -- HTTPS --> C
  C --> A["api"] --> D[("db")]
  W["worker"] --> D
  W --> M["WhatsApp Cloud API"]
  M -. webhook status baca .-> C
```

Isi Compose produksi **sama** dengan peragaan. Yang berbeda hanya `.env` dan `compose.prod.yaml` (Bagian 5c). Penerima LoRa adalah satu pengirim tambahan ke endpoint yang sama dengan payload yang sama (02 Bagian 8). Penerima tidak perlu antrean, karena penghitung kumulatif membuat kiriman yang hilang tidak menghilangkan hitungan.

---

## 2. Komponen

| Komponen | Teknologi | Tugas | Tidak boleh | Tahap |
|---|---|---|---|---|
| **firmware** | PlatformIO, Arduino-ESP32 | Hitung IR dan pulsa tombol, ukur jarak, kirim payload 02, simpan penghitung, `seq`, dan pengaturan di NVS, terima perintah Serial (Bagian 6) | Menghitung selisih atau konversi satuan (tugas server, 02 prinsip 4) | P0; WiFiManager P1 |
| **caddy** | Caddy 2 | Pintu tunggal port 80: `/api/*` ke `api`, sisanya ke `web`. Di produksi: HTTPS otomatis (K27) | Logika aplikasi | P0 |
| **web** | Next.js (App Router), TypeScript | `/dasbor` (pengurus, admin) dan `/sensus` (petugas). Data diambil di browser lewat TanStack Query ke `/api` pada origin yang sama | Mengakses basis data langsung; menyimpan aturan bisnis | P0; PWA P1 |
| **api** | FastAPI, uvicorn (1 proses) | Ingest (02 Bagian 6), REST untuk web, evaluasi aturan saat kejadian (04 Bagian 6, baris "diterima/dicatat/dibuat"), memasukkan pesan ke antrean, endpoint admin peragaan, membuat PDF sesuai permintaan | Menjalankan jadwal berkala; mengirim WhatsApp | P0 |
| **worker** | Python, APScheduler 3.x, image yang sama dengan api | Jadwal berkala 04 Bagian 6 (tiap 10 detik, harian, mingguan), mengirim antrean WhatsApp, membuat PDF bulanan otomatis (K26) | Menerima permintaan HTTP | Jadwal P1; pengirim antrean P0 (mode pratinjau) |
| **db** | PostgreSQL 16 | Semua data (03), termasuk antrean pesan dan sesi login | Dibuka ke jaringan luar | P0 |
| **simulator** | Skrip Python | Meniru TRP-SIM-02..04 (S2–S4) dan, bila perlu, papan lengkap; dipakai juga untuk tes otomatis | Masuk ke Compose biasa (hanya profil `demo`) | P1 (P0: data contoh + input tiruan) |

### 2a. Lapisan kode `apps/api`

```
routers/       HTTP saja: validasi masukan, autentikasi, panggil service
services/      alur kerja: ingest, census, actions, alerts (lapisan penerap 04 §5b), notifications, reports, demo
rules/         fungsi murni 04 §7 — tanpa akses DB, tanpa jam sistem
repositories/  semua kueri SQLAlchemy
senders/       preview.py, cloud_api.py
models/        ORM;  schemas/  Pydantic
main.py        aplikasi FastAPI;  worker.py  titik masuk worker
```

Aturan ketergantungan: `rules/` tidak boleh mengimpor `repositories/`, `models/`, atau membaca jam sistem. `routers/` tidak boleh mengimpor `repositories/`. Keduanya dicek otomatis di tes (P1, mis. dengan import-linter).

Fungsi yang dipakai bersama (mis. "jalankan evaluasi harian untuk koperasi X pada waktu `now`") ada di `services/`. `worker` memanggilnya dari jadwal, sedangkan `api` memanggilnya dari tombol admin "Jalankan evaluasi sekarang". Tabrakan antara keduanya dicegah indeks unik di `alerts` (04 §5b), sehingga tidak perlu komunikasi antarproses.

**Berkas spesifikasi yang dipakai saat berjalan (K39).** api memuat `fixtures/demo/cooperative.json` untuk reset peragaan dan mengimpor renderer `whatsapp/templates.py` untuk `rendered_text`. Keduanya tidak disalin ke `apps/api`; image api dibangun dari akar repo dan menyalin `fixtures/`, `whatsapp/`, dan `contracts/` ke `/app/spec/` (Bagian 5b). Lokasinya dibaca dari variabel `SPEC_DIR` (bawaan `/app/spec`; saat tes di luar kontainer: akar repo).

---

## 3. Alur data

### 3a. Data perangkat → peringatan → pesan

1. ESP32 mengirim `POST /api/v1/ingest` ke caddy, yang meneruskannya ke api.
2. api menjalankan 02 Bagian 6: validasi, autentikasi, anti-dobel, simpan mentah, normalisasi, simpan `readings`.
3. api menjalankan aturan 04 untuk titik yang terdampak. Lapisan penerap membuat atau memperbarui `alerts`. Untuk peringatan baru atau naik tingkat, api menyisipkan baris `notifications` berstatus `queued` per penerima, **dalam transaksi yang sama**.
4. api membalas 200 dengan `next_interval_s`. Pengiriman WhatsApp tidak menahan respons ini.
5. worker mengambil `notifications` berstatus `queued` tiap 2 detik dan mengirimnya lewat pengirim yang aktif (3c).
6. Dasbor (polling 3 detik) menampilkan peringatan baru beserta **pratinjau pesannya**.

### 3b. Sensus

1. Petugas membuka `/sensus` di HP, mengisi angka mentah (K24). Formulir membuat UUID isian di HP.
2. `POST /api/v1/census-surveys` dengan UUID tersebut. Bila UUID sudah ada, server membalas isian yang sudah tersimpan (idempoten), sehingga kiriman ulang dari antrean HP (P1) aman.
3. Server menghitung nilai turunan (03), lalu menjalankan 04 §4.3 dan penutupan 04 §4.7. Selanjutnya sama dengan 3a langkah 3–6.

### 3c. Antrean dan pengirim WhatsApp (K28)

- **Antrean** = tabel `notifications`. worker mengambil baris `queued` yang `next_attempt_at ≤ now` dengan `SELECT … FOR UPDATE SKIP LOCKED`, lalu mengirimnya.
- **Pengirim** dipilih lewat `WA_SENDER`:
  - `preview`: tidak ada jaringan; status langsung `sent`, channel `preview`.
  - `cloud`: kirim lewat WhatsApp Cloud API dengan httpx; `provider_message_id` disimpan.
  - `openwa`: hanya uji/peragaan (K50, K52); kirim teks lewat OpenWA di profil Compose `openwa` (port hanya `127.0.0.1:2785`), hanya bila `APP_ENV=demo` dan hanya ke `DEMO_RECIPIENT_PHONES` (05 §7.1).
- **Coba ulang:** paling banyak 3 kali (`attempt_count`), jeda 10 detik lalu 60 detik [H]. Setelah itu status `failed`, pesan galat disimpan, dan dasbor menampilkannya.
- **Pratinjau selalu tampil** di dasbor dari `rendered_text`, apa pun pengirimnya. Bila internet putus saat peragaan, yang hilang hanya kiriman ke HP, bukan langkah peragaannya.
- Template, variabel, dan penerima per jenis pesan diatur di 05.

### 3d. Jadwal berkala

worker mendaftarkan jadwal 04 Bagian 6 saat menyala, **per koperasi dengan zona waktunya masing-masing**. Jadwal memakai `coalesce=True` dan batas keterlambatan yang longgar, sehingga jadwal yang terlewat (laptop mati, worker restart) dijalankan sekali begitu worker menyala. Hasilnya tetap aman karena semua aturan bisa dijalankan ulang tanpa menggandakan peringatan (`period_key`, 04 §6).

| Jadwal | Isi |
|---|---|
| Tiap 2 detik | Kirim antrean pesan |
| Tiap 10 detik | 04 §4.9 perangkat offline |
| Harian 06.00 waktu koperasi | 04 §4.5, §4.7, §4.8 |
| Mingguan Senin 00.05 | 04 §4.2, penutupan §4.6 |
| Bulanan tanggal 1, 07.00 | PDF rekap ISPO bulan sebelumnya (P1, 06) |

### 3e. Rekap ISPO

- **P0:** halaman `/dasbor/rekap?bulan=YYYY-MM` yang rapi saat dicetak dari browser.
- **P1:** PDF berkop dibuat worker setiap tanggal 1 untuk bulan sebelumnya, dan bisa dibuat ulang lewat tombol (api membuatnya langsung, di thread terpisah). File disimpan di volume `reports`, dicatat di `monthly_reports`. Isi rekap diatur di 06.

### 3f. Mode cadangan peragaan

| Gangguan | Yang tetap berjalan | Cara melanjutkan |
|---|---|---|
| Sensor fisik atau papan ESP32 bermasalah | Seluruh server dan dasbor | Admin memindahkan sumber S1/H1/G1 dari `TRP-D01` ke perangkat tiruan `TRP-SIM-01` (satu klik), lalu memakai tombol input tiruan |
| Hotspot atau Wi-Fi gagal | Dasbor di `http://localhost` pada laptop | Sama seperti di atas; sensus diisi dari browser laptop |
| Internet HP mati | Semua kecuali kiriman WhatsApp dan NTP | Pratinjau pesan tetap tampil; perangkat memakai waktu terima server (02) |
| Template WhatsApp belum disetujui | Semua | Penerima membalas pesan dulu sebelum peragaan agar teks bebas boleh dikirim (00 Bagian 9) |

**Input tiruan (P0, hanya saat `demo_mode`):** panel admin dengan tombol "+1 tangkapan", "+1 pulsa hujan", dan geser "kedalaman muka air" untuk titik yang sumbernya sedang `TRP-SIM-01`. Server menyusun payload 02 atas nama `TRP-SIM-01` (penghitung kumulatifnya dihitung dari bacaan terakhir perangkat itu) dan memprosesnya lewat **service ingest yang sama** dengan data asli. Karena `TRP-SIM-01` berstatus `is_simulated`, semua angka dan peringatan darinya otomatis berlabel "simulasi" (K9). Pemindahan sumber aman karena titik awal penghitung dihitung per pemetaan (K29): sisa total dari papan fisik tidak pernah menjadi tangkapan palsu, ke arah mana pun sumbernya dialihkan. Saat sumber dialihkan ke perangkat simulasi, server langsung menulis satu kiriman titik awal untuk pemetaan baru itu, sehingga tekanan pertama "+1 tangkapan" langsung terhitung (K37).

---

## 4. Jaringan

### 4a. Peragaan (K25)

- **Satu jaringan:** hotspot HP presenter, WPA2, **pita 2,4 GHz** (ESP32 tidak mendukung 5 GHz). Di Android pilih pita 2,4 GHz; di iPhone nyalakan "Maximize Compatibility" [U].
- **Anggota jaringan:** laptop (server), papan ESP32, dan HP presenter itu sendiri untuk mengisi sensus.
- **Alamat server di ESP32** disimpan di NVS (`server_url`) dan bisa diganti tanpa flash ulang lewat Serial (Bagian 6) karena IP laptop bisa berubah setiap hotspot dinyalakan. Di P1, alamat ini juga bisa diubah dari portal WiFiManager.
- **Port:** hanya caddy yang membuka port ke luar (`80:80`). api, web, dan db hanya bisa diakses di jaringan internal Compose.
- **Firewall Windows:** jaringan hotspot biasanya dianggap "Public", jadi perlu aturan masuk TCP 80 [U]. Perintah PowerShell (sebagai admin):

```powershell
New-NetFirewallRule -DisplayName "Tarupala HTTP 80" -Direction Inbound -Protocol TCP -LocalPort 80 -Action Allow -Profile Any
```

- **Internet** datang dari data seluler HP, dan hanya dibutuhkan untuk WhatsApp Cloud API dan NTP.
- **Daya laptop:** mode tidur dimatikan selama peragaan; laptop tercolok listrik.
- **Keamanan:** percontohan memakai HTTP biasa di jaringan hotspot tertutup berpassword. Ini diterima untuk peragaan, tidak untuk produksi.

### 4b. Produksi

- VPS (2 core/4 GB sesuai RAB) dengan domain. `SITE_ADDRESS` diisi nama domain, sehingga Caddy membuka port 80 dan 443 dan mengurus sertifikat HTTPS sendiri.
- Penerima LoRa dan semua pengguna mengakses lewat HTTPS. Kunci perangkat tidak pernah lewat HTTP biasa.
- Webhook status baca WhatsApp (`/api/v1/webhooks/whatsapp`) bisa langsung dipakai karena VPS punya URL publik. Di laptop, webhook butuh tunnel dan tetap opsional (03 keputusan 7).
- Cadangan basis data harian (`pg_dump` terjadwal) ditetapkan saat pindah ke VPS.

---

## 5. Docker Compose

### 5a. Layanan

| Layanan | Image | Port ke host | Bergantung pada | Catatan |
|---|---|---|---|---|
| `caddy` | `caddy:2` | `80:80` (produksi + `443:443`) | web, api | Caddyfile di `infra/` |
| `web` | build `apps/web` | — | — | Next.js `output: "standalone"` |
| `api` | build dari **akar repo** dengan `apps/api/Dockerfile` → `tarupala-api` (K39) | — | db sehat | Menjalankan `alembic upgrade head` sebelum uvicorn; healthcheck `/api/v1/health`; menyalin `fixtures/`, `whatsapp/`, `contracts/` ke `/app/spec/` |
| `worker` | `tarupala-api` (image sama) | — | api sehat | `python -m app.worker` |
| `db` | `postgres:16` | — (dev: `5432` lewat override) | — | Volume `pgdata`; healthcheck `pg_isready` |
| `simulator` | build `tools/simulator` | — | caddy | Hanya profil `demo`; mengirim lewat `http://caddy/api/v1/ingest`, jalur yang sama dengan ESP32 |

Volume: `pgdata`, `reports` (dipakai api dan worker), `caddy_data`.

### 5b. Kerangka berkas

```yaml
# compose.yaml (kerangka; isi lengkap dibuat Agent 1)
services:
  caddy:
    image: caddy:2
    ports: ["80:80"]
    environment: [SITE_ADDRESS]
    volumes: ["./infra/Caddyfile:/etc/caddy/Caddyfile:ro", "caddy_data:/data"]
    depends_on: [web, api]
  web:
    build: apps/web
  api:
    build: {context: ., dockerfile: apps/api/Dockerfile}   # K39: akar repo, agar spec ikut
    image: tarupala-api
    command: sh -c "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"
    env_file: .env
    volumes: ["reports:/data/reports"]
    depends_on: {db: {condition: service_healthy}}
  worker:
    image: tarupala-api
    command: python -m app.worker
    env_file: .env
    volumes: ["reports:/data/reports"]
    depends_on: {api: {condition: service_healthy}}
  db:
    image: postgres:16
    env_file: .env
    volumes: ["pgdata:/var/lib/postgresql/data"]
  simulator:
    build: tools/simulator
    profiles: [demo]
    depends_on: [caddy]
volumes: {pgdata: {}, reports: {}, caddy_data: {}}
```

Bagian `apps/api/Dockerfile` yang wajib (K39):

```dockerfile
COPY apps/api/ /app/
COPY fixtures/  /app/spec/fixtures/
COPY whatsapp/  /app/spec/whatsapp/
COPY contracts/ /app/spec/contracts/
ENV SPEC_DIR=/app/spec
```

`.dockerignore` di akar repo mengecualikan `apps/web`, `firmware`, `design`, `docs`, `node_modules`, `.git`, dan `.env`.

```
# infra/Caddyfile
{$SITE_ADDRESS::80} {
    handle /api/* {
        reverse_proxy api:8000
    }
    handle {
        reverse_proxy web:3000
    }
}
```

### 5c. Lingkungan

| Lingkungan | Dipakai untuk | Bedanya |
|---|---|---|
| `dev` | Agent bekerja | Agent 2 memakai MSW tanpa backend; Agent 1 memakai `compose.dev.yaml` (db dibuka hanya ke `127.0.0.1:${DB_HOST_PORT}`, kode dipasang sebagai volume, reload otomatis) |
| `demo` | Gladi dan peragaan di laptop | `docker compose --profile demo up -d`; `WA_SENDER=preview` atau `cloud`; `cooperative_settings.demo_mode = true` |
| `prod` | VPS | `compose.prod.yaml`: port 443, `SITE_ADDRESS=<domain>`, `WA_SENDER=cloud`, tanpa profil demo |

`demo_mode` disimpan di basis data (03), bukan di `.env`, supaya bisa diubah dari dasbor tanpa restart.

### 5d. Variabel `.env`

| Variabel | Contoh | Keterangan |
|---|---|---|
| `APP_ENV` | `demo` | `dev`, `demo`, `prod` |
| `SITE_ADDRESS` | `:80` | Domain di produksi |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | `tarupala` | Dipakai image postgres |
| `DATABASE_URL` | `postgresql+psycopg://tarupala:…@db:5432/tarupala` | Dipakai api dan worker |
| `WA_SENDER` | `preview` | `preview`, `cloud`, atau `openwa` (hanya `demo`, K50) |
| `WA_PHONE_NUMBER_ID`, `WA_ACCESS_TOKEN` | — | Dari akun Meta developer; token *system user* permanen di P1 (00 Bagian 9) |
| `WA_WEBHOOK_VERIFY_TOKEN` | — | Opsional, untuk webhook |
| `REPORTS_DIR` | `/data/reports` | Lokasi PDF |
| `SPEC_DIR` | `/app/spec` | Lokasi `fixtures/`, `whatsapp/`, `contracts/` di dalam image (K39) |
| `DB_HOST_PORT` | `5434` | Hanya `dev`: port host untuk db di `compose.dev.yaml` (bawaan `5432`; ganti bila PostgreSQL lokal sudah memakai 5432). Diikat ke `127.0.0.1` saja (K47) |
| `DEMO_RECIPIENT_PHONES` | `+62812…,+62813…` | Hanya `demo`: nomor E.164 dipisah koma yang menggantikan nomor penerima koperasi contoh secara berurutan saat reset, untuk uji WhatsApp tanpa memasukkan nomor pribadi ke Git (K37, `fixtures/README.md`) |
| `OPENWA_BASE_URL` | `http://openwa:2785` | Hanya `WA_SENDER=openwa`: alamat OpenWA dalam jaringan Compose (bawaan sudah benar) |
| `OPENWA_API_KEY` | (dibuat OpenWA saat boot pertama) | Hanya di `.env`, tidak pernah di Git |
| `OPENWA_SESSION` | `sessionId` dari OpenWA | Id sesi yang sudah di-scan QR, bukan nama sesi (K52) |
| `OPENWA_TIMEOUT_S` | `10` | Opsional: batas waktu satu permintaan kirim (detik) |

`.env` tidak pernah masuk Git. Repo menyimpan `.env.example` tanpa rahasia. Variabel tambahan dari 05 §12 (`WA_GRAPH_VERSION`, `WA_SEND_MODE`, `WA_APP_SECRET`) dicantumkan di `.env.example` sebagai komentar sampai 05 dikunci.

### 5e. Perintah `justfile`

| Perintah | Isi |
|---|---|
| `just dev` | Compose dev |
| `just demo` | Compose profil demo, tunggu semua sehat, tampilkan IP laptop |
| `just reset-demo` | Panggil endpoint reset peragaan (04 §8c) |
| `just backup` | `pg_dump` ke `backups/<tanggal>.sql` |
| `just test` | Tes api (pytest, ruff) dan web |
| `just check-spec` | `check_contract.py`, `verify_fixtures.py`, `rules_ref.py`, `build_templates.py` + cek teks template tidak berubah (K40) |
| `just doctor` | Cek semua alat terpasang (uv, node, pnpm, docker, pio, claude, figcraft) |
| `just design` / `just design-app` | Claude Code untuk desain dengan FigCraft headless / buka aplikasi FigCraft yang bisa dikendalikan agent (K42) |
| `just agent <api\|web\|design>` | Buat worktree `../tarupala-<nama>` di branch `agent/<nama>` (00 Bagian 6a) |

---

## 6. Firmware: penyimpanan dan perintah Serial

**NVS (Preferences):**

| Kunci | Isi |
|---|---|
| `seq` | Nomor urut kiriman (02) |
| `catch_total`, `rain_total` | Penghitung kumulatif (02) |
| `wifi_ssid`, `wifi_pass` | Jaringan Wi-Fi |
| `server_url` | Mis. `http://192.168.43.120` (tanpa garis miring di akhir) |
| `device_id`, `device_key` | Identitas dan kunci API perangkat |

Nilai awal diambil dari *build flag* saat flash pertama. Setelah itu, NVS yang berlaku.

**Perintah Serial (115200 baud), P0:**

| Perintah | Hasil |
|---|---|
| `status` | Wi-Fi tersambung atau tidak, IP papan, `server_url`, `device_id`, kode HTTP kiriman terakhir, `next_interval_s`, nilai penghitung |
| `wifi <ssid> <password>` | Simpan ke NVS, sambung ulang |
| `url <http://…>` | Simpan ke NVS; kiriman berikutnya memakai alamat ini |
| `id <TRP-…>` dan `key <kunci>` | Simpan identitas dan kunci perangkat |

**Perilaku kirim:** batas waktu HTTP 5 detik. Bila gagal, papan mencoba lagi pada interval berikutnya, bukan lebih cepat. Ini aman karena penghitung kumulatif. Setiap payload juga dicetak ke Serial sebagai satu baris JSON untuk pemeriksaan.

---

## 7. Keamanan

| Hal | Ketentuan |
|---|---|
| Kunci perangkat | Acak 32 byte, ditampilkan sekali saat perangkat didaftarkan; disimpan sebagai SHA-256 (`devices.api_key_hash`) |
| Kata sandi pengguna | argon2id |
| Sesi login | Token acak di cookie `trp_session` (httpOnly, SameSite=Lax, Secure di produksi). Server menyimpan hash token di tabel `sessions` (03), berlaku 7 hari sejak terakhir dipakai (K30). Keluar = baris sesi dihapus |
| CSRF | Satu origin lewat caddy + SameSite=Lax + permintaan pengubah data (POST/PUT/PATCH/DELETE, selain `/ingest` dan `/webhooks`) wajib `Content-Type: application/json`, juga bila tanpa body. Bila tidak: 422 `validation_error` dengan `errors[].field = "Content-Type"` (K47) |
| Peran | Diperiksa di api untuk setiap endpoint (03 `users.role`); web hanya menyembunyikan tombol |
| Endpoint admin peragaan | Hanya `tarupala_admin`, dan hanya bila `demo_mode = true` (04 PN-08) |
| Basis data | Tidak dibuka ke host di lingkungan `demo` dan `prod` |
| Rahasia | Di `.env`, tidak di Git, tidak di log |

---

## 8. Waktu, log, dan kesehatan sistem

- **Waktu:** semua kolom waktu `timestamptz` dalam UTC. Minggu, hari, dan jadwal dihitung dengan zona koperasi (03 keputusan 8). Zona waktu kontainer tidak dipakai.
- **Log:** baris JSON ke stdout (`docker compose logs`), memuat `device_id`, `seq`, dan id peringatan bila relevan. Payload mentah tidak perlu dicatat ulang karena sudah ada di `ingest_messages`.
- **Kesehatan:** `GET /api/v1/health` mengecek koneksi db. Halaman admin "Kesehatan sistem" (P1) menampilkan `last_seen_at` tiap perangkat, jumlah pesan `queued` dan `failed`, serta waktu terakhir tiap jadwal berjalan.
- **Beban:** peragaan sekitar 4 perangkat × 1 kiriman per 5 detik; lapangan 1 kiriman harian per perangkat. Laptop 16 GB (K8) dan VPS 2 core/4 GB lebih dari cukup.

---

## 9. Struktur repo

```
tarupala/
├── CLAUDE.md               aturan umum + peta dokumen untuk agent
├── .mcp.json               server MCP proyek (FigCraft headless, K42)
├── apps/
│   ├── api/                FastAPI + worker (satu paket Python, 2a); CLAUDE.md, Dockerfile
│   │   ├── app/
│   │   ├── migrations/     Alembic
│   │   └── tests/
│   └── web/                Next.js: /dasbor, /sensus; CLAUDE.md
├── firmware/               PlatformIO: env esp32doit, heltec_v3, native (tes); CLAUDE.md
├── tools/simulator/
├── contracts/              openapi.yaml, device-payload.schema.json, check_contract.py
├── fixtures/               data contoh berlabel + tools/ (resolver, pemeriksa, rules_ref)
├── whatsapp/               templates.py (sumber + renderer), build_templates.py, templates/*.json (hasil build)
├── design/                 berkas .figcraft, exports/, reference/ (logo raster, hanya acuan); CLAUDE.md
├── docs/                   salinan dokumen 00–07, design-inputs.md, tickets/
├── infra/                  Caddyfile, backups/
├── compose.yaml, compose.dev.yaml, compose.prod.yaml
├── .env.example, .dockerignore
└── justfile
```

`docs/`, `contracts/`, `fixtures/`, dan `whatsapp/` hanya diubah lewat Bryant (00 Bagian 6a, diperluas K40). `fixtures/tools/fixtures_resolver.py` mencari `whatsapp/templates.py` di folder induknya, jadi `fixtures/` dan `whatsapp/` harus tetap bersebelahan.

---

## 10. Checklist jaringan (gladi teknis 1, ±16–17 Des)

| No | Langkah | Hasil yang diharapkan |
|---|---|---|
| 1 | Nyalakan hotspot HP: WPA2, pita 2,4 GHz | Laptop dan ESP32 bisa melihat jaringannya |
| 2 | Laptop tersambung; jalankan `ipconfig` | Catat IPv4 adaptor Wi-Fi |
| 3 | Buat aturan firewall (4a) | — |
| 4 | `just demo` | Semua layanan sehat; dasbor terbuka di `http://localhost` |
| 5 | Dari HP presenter, buka `http://<IP laptop>/sensus` | Halaman sensus terbuka [U: Docker Desktop meneruskan port ke jaringan luar] |
| 6 | Di Serial ESP32: `wifi …`, `url http://<IP laptop>`, `status` | Wi-Fi tersambung, kiriman terakhir HTTP 200 |
| 7 | Jatuhkan satu benda ke ember | Tangkapan S1 bertambah di dasbor dalam ±5 detik |
| 8 | Matikan lalu nyalakan hotspot | Bila IP laptop berubah, ulangi langkah 6 dengan `url` saja; catat berapa lama |
| 9 | Matikan data seluler HP (hotspot tetap menyala) | Dasbor dan sensus tetap jalan; pesan WhatsApp menjadi `failed`, pratinjau tetap tampil |
| 10 | Uji mode cadangan: pindahkan sumber S1 ke `TRP-SIM-01`, tekan "+1 tangkapan" | Tangkapan bertambah berlabel "simulasi" |
| 11 | `just backup` | Berkas cadangan terbentuk |

Hasil checklist ini dicatat di 07 sebagai bagian uji penerimaan.

---

## 11. Keputusan tambahan saat penulisan

| No | Butir | Keputusan dan alasan |
|---|---|---|
| B1 (O7, K29) | **Titik awal penghitung per pemetaan, bukan per titik pantau** | Masalahnya muncul saat sumber titik berganti, baik karena papan diganti di lapangan maupun mode cadangan di peragaan. Contoh: papan lama berhenti di total 57, papan pengganti membawa sisa total 300 di NVS-nya. Bila titik awal dihitung per titik, server mencatat 243 tangkapan palsu. Karena itu kiriman pertama dari pemetaan baru (`device_sensors`) selalu menjadi titik awal (selisih 0), dan `readings` menyimpan `device_sensor_id`. Tangkapan yang terjadi saat sumber dialihkan tidak terhitung; ini diterima. 02 Bagian 6 sudah diperbarui |
| B2 (O8, K30) | Masa berlaku sesi 7 hari sejak terakhir dipakai | Petugas lapangan jarang membuka aplikasi; 7 hari menyeimbangkan kemudahan dan keamanan. Bisa diubah tanpa mengubah arsitektur |
| B3 (K39) | **Image api dibangun dari akar repo** | api butuh `fixtures/` (reset peragaan) dan `whatsapp/templates.py` (renderer) saat berjalan. Menyalinnya ke `apps/api` membuat dua salinan yang bisa berbeda isi; build dari akar repo menjaga satu sumber |

---

## 12. Dampak ke dokumen lain

| Dokumen | Perubahan |
|---|---|
| `00-brief-dan-rencana-kerja.md` | Baris stack (tugas berkala di worker, pintu masuk Caddy, autentikasi, infrastruktur), K25–K28, gambar arsitektur ringkas, status daftar hasil; K39–K42 |
| `03-model-data.md` | Tabel baru `sessions`; kolom `attempt_count` dan `next_attempt_at` di `notifications`; kolom `readings.device_sensor_id` (sudah diperbarui) |
| `04-aturan-peringatan.md` | Bagian 6: tugas berkala berjalan di worker, bukan di proses api (sudah diperbarui) |
| `02-payload-perangkat.md` | Bagian 6 langkah 6–7: titik awal per pemetaan (sudah diperbarui); Bagian 9 menunjuk `contracts/device-payload.schema.json` (K41) |
| `openapi.yaml` | Sudah dibuat dan terkunci (K36) |
| `07-skenario-peragaan.md` | Checklist Bagian 10 sebagai uji penerimaan; urutan menyalakan perangkat; mode cadangan 3f |
