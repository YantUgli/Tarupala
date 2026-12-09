#!/usr/bin/env bash
# Tulis .mcp.json untuk satu salinan repo (repo utama atau worktree agent).
# Server "figcraft": memakai jendela FigCraft yang terbuka bila agen diizinkan di sana,
# selain itu sesi headless. Akses file dibatasi ke folder design/ salinan ini (K42).
set -euo pipefail

REPO="$(cd "${1:-$(dirname "$0")/..}" && pwd)"
DESIGN="$REPO/design"
mkdir -p "$DESIGN/exports"

CLI="$(command -v figcraft-cli || true)"
if [[ -z "$CLI" ]]; then
  echo "! figcraft-cli tidak ditemukan; .mcp.json tidak ditulis. Jalankan ulang scripts/setup-wsl.sh." >&2
  exit 1
fi

# Rilis yang lebih tua belum punya mode jendela (--when-closed): pakai headless murni.
if "$CLI" mcp --help 2>/dev/null | grep -q -- "--when-closed"; then
  MODE_ARGS='"--when-closed", "headless"'
  MODE="jendela FigCraft bila terbuka, selain itu headless"
else
  MODE_ARGS='"--headless"'
  MODE="headless"
fi

cat > "$REPO/.mcp.json" <<JSON
{
  "mcpServers": {
    "figcraft": {
      "command": "$CLI",
      "args": ["mcp",
               "--automation-read-root", "$DESIGN",
               "--automation-write-root", "$DESIGN",
               $MODE_ARGS]
    }
  }
}
JSON
echo "✓ .mcp.json → figcraft ($MODE), folder kerja $DESIGN"
