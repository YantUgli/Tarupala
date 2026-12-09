#!/usr/bin/env bash
# Cek alat yang dibutuhkan repo Tarupala. Tidak mengubah apa pun.
set -uo pipefail
export PATH="$HOME/.local/bin:$PATH"
ok=0; warn=0
row() { printf '  %-14s %s\n' "$1" "$2"; }
check() { # nama, perintah versi, wajib(1/0)
  local name="$1" cmd="$2" must="$3" out
  if out="$(bash -c "$cmd" 2>/dev/null | head -1)" && [[ -n "$out" ]]; then
    row "$name" "✓ $out"; ok=$((ok+1))
  else
    if [[ "$must" == 1 ]]; then row "$name" "✗ belum ada"; warn=$((warn+1)); else row "$name" "– belum ada (opsional)"; fi
  fi
}
echo "Alat Tarupala:"
check git        "git --version" 1
check uv         "uv --version" 1
check python3.12 "uv python find 3.12" 1
check node       "node --version" 1
check pnpm       "pnpm --version" 1
check just       "just --version" 1
check docker     "docker version --format 'server {{.Server.Version}}'" 1
check compose    "docker compose version --short" 1
check pio        "pio --version" 1
check claude     "claude --version" 1
check figcraft-cli "figcraft-cli --version" 1
check figcraft   "command -v figcraft" 0
check font-PJS   "fc-list | grep -i 'Plus Jakarta' | head -1 | cut -d: -f2" 0
if [[ -n "${WAYLAND_DISPLAY:-}${DISPLAY:-}" ]]; then row "GUI (WSLg)" "✓ tersedia — just design-app bisa membuka FigCraft"; else row "GUI (WSLg)" "– tidak ada; FigCraft tetap jalan headless"; fi
[[ -f .mcp.json ]] && row ".mcp.json" "✓ ada" || row ".mcp.json" "– belum ada (scripts/write-mcp.sh)"
echo
if [[ $warn -eq 0 ]]; then echo "Semua alat wajib siap."; else echo "$warn alat wajib belum siap. Lihat pesan di atas."; exit 1; fi
