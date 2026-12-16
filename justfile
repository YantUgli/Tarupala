# Perintah Tarupala (docs/01-arsitektur.md Bagian 5e). Jalankan dari akar repo.
set shell := ["bash", "-o", "pipefail", "-uc"]

py := "uv run --quiet --no-project --python 3.12 --with pyyaml --with jsonschema --with openapi-spec-validator --with python-dateutil --with tzdata python"
coop := "c0000000-0000-4000-8000-000000000001"

default:
    @just --list

# Cek semua alat terpasang
doctor:
    @bash scripts/doctor.sh

# Pemeriksa spesifikasi: kontrak, aturan, fixtures, template WhatsApp (K40)
check-spec:
    @{{py}} contracts/check_contract.py contracts/openapi.yaml docs/02-payload-perangkat.md docs/03-model-data.md
    @{{py}} fixtures/tools/rules_ref.py > /dev/null && echo "OK  rules_ref: semua kasus 04 cocok"
    @{{py}} fixtures/tools/verify_fixtures.py fixtures/demo/cooperative.json | tail -1
    @{{py}} whatsapp/build_templates.py | tail -1
    @git diff --quiet -- whatsapp/templates/ 2>/dev/null || (echo "GAGAL: whatsapp/templates/*.json berubah — teks template harus sama dengan yang diajukan ke Meta (K40)"; exit 1)

# Tes api, web, simulator, dan firmware
test:
    @if [ -f apps/api/pyproject.toml ]; then cd apps/api && uv run pytest -q && uv run ruff check .; else echo "apps/api belum dibuat (tiket A01)"; fi
    @if [ -f apps/web/package.json ]; then cd apps/web && pnpm lint && pnpm typecheck && pnpm test; else echo "apps/web belum dibuat (tiket W01)"; fi
    @cd tools/simulator && uv run pytest -q
    @if [ -f firmware/platformio.ini ]; then cd firmware && pio test -e native && uv run --quiet --no-project --python 3.12 --with jsonschema --with rfc3339-validator python tools/check_payload_samples.py ../contracts/device-payload.schema.json .pio/test-out; else echo "firmware belum dibuat (tiket F01)"; fi

# Compose untuk pengembangan: semua layanan (caddy, web, api, worker, db) dengan hot reload
dev:
    docker compose -f compose.yaml -f compose.dev.yaml up --build

# Frontend lokal dengan hot reload (Turbopack HMR) menyambung ke API Docker di http://localhost
dev-web:
    cd apps/web && DEV_API_PROXY=http://localhost pnpm dev:api

# Compose profil demo untuk gladi/peragaan, lalu tampilkan IP laptop untuk ESP32 dan HP
demo:
    docker compose --profile demo up -d --build --wait
    @echo "Dasbor: http://localhost/dasbor"
    @echo -n "IP Wi-Fi laptop (pakai untuk 'url http://<IP>' di ESP32 dan untuk HP): "
    @if command -v powershell.exe > /dev/null; then powershell.exe -NoProfile -Command "(Get-NetIPAddress -AddressFamily IPv4 -InterfaceAlias 'Wi-Fi*' -ErrorAction SilentlyContinue).IPAddress" 2>/dev/null | tr -d '\r'; \
    else hostname -I | awk '{print $1}'; fi

# Muat koperasi contoh lengkap (data induk + riwayat + catatan) ke DB kosong pada api yang menyala. T bawaan = sekarang.
# Setelah itu pakai reset-demo (butuh demo_mode dan sesi admin).
# Contoh: just seed --at 2026-12-16T08:55:00+07:00
seed *args:
    docker compose exec -T api python -m app.seed {{args}}

# Reset peragaan (04 §8c) — masuk sebagai admin contoh lalu panggil endpoint reset
reset-demo:
    @c=$(mktemp); curl -sf -c $c -H 'Content-Type: application/json' -d '{"phone_e164":"+6281200000001","password":"admin-peragaan"}' http://localhost/api/v1/auth/login > /dev/null \
      && curl -sf -b $c -X POST -H 'Content-Type: application/json' http://localhost/api/v1/cooperatives/{{coop}}/demo/reset && echo; rm -f $c

# Status perangkat (papan + simulator) dari API: online/offline, data terakhir, seq. Pakai: just status, atau watch -n 3 just status
status:
    @c=$(mktemp); curl -sf -c $c -H 'Content-Type: application/json' -d '{"phone_e164":"+6281200000001","password":"admin-peragaan"}' http://localhost/api/v1/auth/login > /dev/null \
      || { echo "API belum menjawab di http://localhost (jalankan 'just demo', lalu 'just seed' bila DB baru)"; rm -f $c; exit 1; }; \
      curl -sf -b $c http://localhost/api/v1/cooperatives/{{coop}}/devices \
      | jq -r '.items[] | [.device_uid, (if .is_simulated then "simulasi" else "fisik" end), (if .last_seen_at == null then "BELUM KIRIM" elif .is_offline then "OFFLINE" else "online" end), (if .last_seen_at == null then "belum kirim" else (.last_seen_at | sub("\\.[0-9]+";"") | fromdateiso8601 + 25200 | strftime("%H.%M.%S WIB")) end), "seq \(.last_seq // "-")", ([.sensors[] | "\(.sensor_key)→\(.monitoring_point_code // "-")"] | join(" "))] | @tsv' \
      | column -t -s $'\t'; rm -f $c

# Cek pra-gladi (G02): verifikasi stack, demo_mode, perangkat, sumber, dan baseline sebelum gladi dengan papan
preflight *args:
    uv run --quiet --no-project --python 3.12 python scripts/gladi/preflight.py {{args}}

# Gladi mode cadangan (tanpa papan fisik), dua putaran berturut-turut (tiket G01)
gladi-cadangan *args:
    uv run --quiet --no-project --python 3.12 python scripts/gladi/gladi_cadangan.py --ulang 2 {{args}}

# Ikuti log layanan: just logs (semua) atau just logs api simulator
logs *svc:
    docker compose --profile demo logs -f --tail 50 {{svc}}

# Matikan semua layanan (data DB tetap tersimpan di volume)
down:
    docker compose --profile demo down

# Cadangan basis data
backup:
    @mkdir -p infra/backups
    docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' > infra/backups/$(date +%Y%m%d-%H%M).sql
    @ls -1t infra/backups/*.sql | head -1

# Worktree terpisah untuk satu agent: just agent api|web|design
agent name:
    @test -d ../tarupala-{{name}} || git worktree add ../tarupala-{{name}} -b agent/{{name}}
    @cp -n .env ../tarupala-{{name}}/.env 2>/dev/null || true
    @# CLAUDE.md files are globally git-ignored, so a new worktree lacks them; copy (and refresh) from here
    @for f in CLAUDE.md apps/api/CLAUDE.md apps/web/CLAUDE.md design/CLAUDE.md firmware/CLAUDE.md; do \
        test -f "$f" && cp "$f" "../tarupala-{{name}}/$f" && echo "Disalin: $f"; \
    done; true
    @bash scripts/write-mcp.sh ../tarupala-{{name}} || echo "(FigCraft belum terpasang: .mcp.json dilewati)"
    @echo "Siap: cd ../tarupala-{{name}} && claude"

# Mulai sesi desain (tiket D01) dengan FigCraft MCP di repo ini
design:
    @bash scripts/write-mcp.sh .
    claude "Baca CLAUDE.md, design/CLAUDE.md, dan docs/tickets/D01-eksplorasi-desain.md, lalu kerjakan D01 sampai definition of done terpenuhi."

# Buka aplikasi FigCraft (WSLg) yang boleh dikendalikan agent, dibatasi ke design/
design-app:
    @test -n "${WAYLAND_DISPLAY:-}${DISPLAY:-}" || (echo "Tidak ada GUI (WSLg). Lihat PNG: explorer.exe design/exports"; exit 1)
    @files=$(ls design/*.figcraft 2>/dev/null || true); nohup figcraft --automation-read-root "$PWD/design" --automation-write-root "$PWD/design" $files > /tmp/figcraft.log 2>&1 &
    @echo "FigCraft dibuka dengan berkas di design/. Agar agent bisa memakai jendela ini: Preferences › AI agents… → centang 'Let AI agents use this window' (sekali saja), lalu mulai 'just design'."
