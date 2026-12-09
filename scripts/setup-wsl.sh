#!/usr/bin/env bash
# Setup Tarupala di WSL (Ubuntu 22.04/24.04): alat kerja, FigCraft + MCP, repo, dan pemeriksaan.
# Aman dijalankan ulang: yang sudah terpasang dilewati.
#
# Pemakaian (biasanya lewat setup-tarupala.sh):
#   bash scripts/setup-wsl.sh [--source DIR] [--target DIR] [--skip-tools] [--skip-figcraft]
# Variabel opsional: TARUPALA_DIR (bawaan ~/project/tarupala), FIGCRAFT_DEB (path .deb lokal)
set -euo pipefail

SRC="$(cd "$(dirname "$0")/.." && pwd)"
TARGET="${TARUPALA_DIR:-$HOME/project/tarupala}"
SKIP_TOOLS=0; SKIP_FIGCRAFT=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --source) SRC="$(cd "$2" && pwd)"; shift 2 ;;
    --target) TARGET="$2"; shift 2 ;;
    --skip-tools) SKIP_TOOLS=1; shift ;;
    --skip-figcraft) SKIP_FIGCRAFT=1; shift ;;
    -h|--help) sed -n 2,9p "$0"; exit 0 ;;
    *) echo "Opsi tidak dikenal: $1" >&2; exit 2 ;;
  esac
done

export PATH="$HOME/.local/bin:$PATH"
step() { printf '\n\033[1;32m==> %s\033[0m\n' "$*"; }
note() { printf '    %s\n' "$*"; }
warn() { printf '\033[1;33m  ! %s\033[0m\n' "$*"; WARNINGS+=("$*"); }
have() { command -v "$1" >/dev/null 2>&1; }
WARNINGS=()

grep -qi microsoft /proc/version 2>/dev/null || warn "Sepertinya bukan WSL. Skrip tetap jalan untuk Ubuntu biasa."
[[ "$(uname -m)" == "x86_64" ]] || warn "Arsitektur $(uname -m): paket FigCraft yang diunduh hanya x86_64."

# ---------------------------------------------------------------------------
if [[ $SKIP_TOOLS == 0 ]]; then
  step "Paket sistem (apt) — mungkin diminta kata sandi sudo sekali"
  sudo apt-get update -qq
  sudo apt-get install -y -qq git curl ca-certificates build-essential unzip jq python3 python3-venv \
       pkg-config fontconfig xdg-utils >/dev/null
  note "git, curl, jq, build-essential, fontconfig"

  step "uv + Python 3.12"
  have uv || curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
  uv python install 3.12 >/dev/null
  note "$(uv --version), $(uv python find 3.12)"

  step "Node.js (≥20) + pnpm"
  node_major="$(node -p 'process.versions.node.split(".")[0]' 2>/dev/null || echo 0)"
  if (( node_major < 20 )); then
    curl -fsSL https://deb.nodesource.com/setup_24.x | sudo -E bash - >/dev/null
    sudo apt-get install -y -qq nodejs >/dev/null
  fi
  if ! have pnpm; then
    corepack enable pnpm 2>/dev/null || sudo env "PATH=$PATH" corepack enable pnpm 2>/dev/null \
      || npm install -g pnpm >/dev/null 2>&1 || sudo env "PATH=$PATH" npm install -g pnpm >/dev/null 2>&1 \
      || warn "pnpm gagal dipasang otomatis; jalankan: npm install -g pnpm"
  fi
  note "node $(node --version), pnpm $(pnpm --version 2>/dev/null || echo '?')"

  step "just"
  if ! have just; then
    sudo apt-get install -y -qq just >/dev/null 2>&1 || uv tool install rust-just >/dev/null
  fi
  note "$(just --version)"

  step "PlatformIO (firmware)"
  have pio || uv tool install platformio >/dev/null
  note "$(pio --version 2>/dev/null || echo 'pio belum terbaca; buka terminal baru')"

  step "Claude Code"
  if ! have claude; then
    curl -fsSL https://claude.ai/install.sh | bash \
      || npm install -g @anthropic-ai/claude-code >/dev/null 2>&1 \
      || warn "Claude Code gagal dipasang otomatis; lihat https://docs.claude.com/en/docs/claude-code/setup"
    export PATH="$HOME/.local/bin:$PATH"
  fi
  note "$(claude --version 2>/dev/null || echo 'claude belum terbaca; buka terminal baru')"

  step "Docker (dari Docker Desktop untuk Windows)"
  if docker version >/dev/null 2>&1 && docker compose version >/dev/null 2>&1; then
    note "docker $(docker version --format '{{.Server.Version}}'), compose $(docker compose version --short)"
  else
    warn "Docker belum terjangkau dari WSL. Buka Docker Desktop → Settings → Resources → WSL integration → aktifkan distro ini, lalu Apply & restart. (Hanya perlu untuk 'just dev'/'just demo'; desain dan check-spec tidak butuh Docker.)"
  fi

  step "Font Plus Jakarta Sans (dipakai FigCraft untuk usulan huruf merek)"
  fontdir="$HOME/.local/share/fonts/plus-jakarta-sans"; mkdir -p "$fontdir"
  base="https://raw.githubusercontent.com/google/fonts/main/ofl/plusjakartasans"
  if curl -fsSL -o "$fontdir/PlusJakartaSans[wght].ttf" "$base/PlusJakartaSans%5Bwght%5D.ttf" \
     && curl -fsSL -o "$fontdir/PlusJakartaSans-Italic[wght].ttf" "$base/PlusJakartaSans-Italic%5Bwght%5D.ttf"; then
    fc-cache -f >/dev/null; note "terpasang di $fontdir (lisensi OFL)"
  else
    warn "Font Plus Jakarta Sans gagal diunduh; FigCraft memakai font bawaannya."
  fi
fi

# ---------------------------------------------------------------------------
if [[ $SKIP_FIGCRAFT == 0 ]]; then
  step "FigCraft (aplikasi desain + figcraft-cli untuk MCP)"
  glibc="$(ldd --version 2>/dev/null | head -1 | grep -oE '[0-9]+\.[0-9]+$' || echo 0)"
  if [[ "$(printf '%s\n2.35\n' "$glibc" | sort -V | head -1)" != "2.35" ]]; then
    warn "glibc $glibc < 2.35: FigCraft butuh Ubuntu 22.04 atau lebih baru (cek: lsb_release -a)."
  fi
  if have figcraft-cli; then
    note "sudah ada: $(figcraft-cli --version 2>/dev/null)"
  else
    deb="${FIGCRAFT_DEB:-}"
    if [[ -z "$deb" ]]; then
      rel="$(curl -fsSL https://api.github.com/repos/storytold/figcraft/releases/latest || true)"
      url="$(jq -r '.assets[]? | select(.name | test("linux-x86_64\\.deb$")) | .browser_download_url' <<<"$rel" 2>/dev/null | head -1 || true)"
      tgz="$(jq -r '.assets[]? | select(.name | test("linux-x86_64\\.tar\\.gz$")) | .browser_download_url' <<<"$rel" 2>/dev/null | head -1 || true)"
      if [[ -n "$url" ]]; then
        deb="/tmp/$(basename "$url")"; note "unduh $(basename "$url")"
        curl -fL --progress-bar -o "$deb" "$url"
      fi
    fi
    if [[ -n "$deb" && -f "$deb" ]] && sudo apt-get install -y -qq "$deb" >/dev/null; then
      note "terpasang dari $(basename "$deb")"
    elif [[ -n "${tgz:-}" ]]; then
      note ".deb gagal; pakai tarball"
      dest="$HOME/.local/opt/figcraft"; rm -rf "$dest"; mkdir -p "$dest" "$HOME/.local/bin"
      curl -fL --progress-bar "$tgz" | tar -xz -C "$dest" --strip-components=1
      ln -sf "$dest/bin/figcraft" "$HOME/.local/bin/figcraft"
      ln -sf "$dest/bin/figcraft-cli" "$HOME/.local/bin/figcraft-cli"
      sudo apt-get install -y -qq libxkbcommon0 libxkbcommon-x11-0 libwayland-client0 libx11-6 libx11-xcb1 \
           libxcb1 libxcursor1 libxi6 libegl1 mesa-vulkan-drivers >/dev/null || true
    else
      warn "Rilis FigCraft untuk Linux x86_64 tidak ditemukan. Unduh .deb manual dari https://github.com/storytold/figcraft/releases lalu jalankan ulang dengan FIGCRAFT_DEB=/path/berkas.deb"
    fi
  fi
  if have figcraft-cli; then
    n="$(figcraft-cli commands 2>/dev/null | wc -l || echo 0)"
    note "$(figcraft-cli --version 2>/dev/null) — $n perintah tersedia untuk agent"
  fi
fi

# ---------------------------------------------------------------------------
step "Repo Tarupala → $TARGET"
if [[ -e "$TARGET/.git" ]]; then
  note "repo sudah ada; berkas yang ada tidak ditimpa"
else
  if [[ -e "$TARGET" && -n "$(ls -A "$TARGET" 2>/dev/null)" ]]; then
    echo "  Folder $TARGET sudah berisi berkas lain. Pindahkan dulu, atau jalankan dengan TARUPALA_DIR=/folder/lain." >&2
    exit 1
  fi
  mkdir -p "$TARGET"
  if [[ "$SRC" != "$TARGET" ]]; then
    tar -C "$SRC" --exclude=.git -cf - . | tar -C "$TARGET" -xf -
  fi
  chmod +x "$TARGET"/scripts/*.sh
  cd "$TARGET"
  git init -q -b main
  if ! git config user.name >/dev/null; then git config user.name "Bryant"; fi
  if ! git config user.email >/dev/null; then git config user.email "bryant@localhost"; note "git user.email lokal diisi sementara; ganti dengan: git config user.email <email>"; fi
  git add -A
  git commit -q -m "Kerangka repo Tarupala: spesifikasi 00–05, kontrak, fixtures, template WhatsApp, CLAUDE.md, tiket A01/W01/D01"
  note "git init + commit awal di branch main"
fi
cd "$TARGET"

if [[ ! -f .env ]]; then
  pw="$(head -c 18 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 20)"
  sed -e "s/ganti-saya/$pw/g" .env.example > .env
  note ".env dibuat dengan kata sandi PostgreSQL acak"
fi

if have figcraft-cli; then bash scripts/write-mcp.sh . | sed 's/^/    /'; fi

step "Pemeriksa spesifikasi (just check-spec)"
if have just; then
  just check-spec || warn "check-spec gagal — lihat keluaran di atas."
fi

step "Ringkasan"
bash scripts/doctor.sh || true
if (( ${#WARNINGS[@]} )); then
  printf '\nPerlu perhatian:\n'; for w in "${WARNINGS[@]}"; do printf '  - %s\n' "$w"; done
fi
cat <<EOF

Selesai. Langkah berikutnya:
  cd $TARGET
  just design        # agent desain + FigCraft mengerjakan tiket D01
  just agent api     # worktree ../tarupala-api untuk Agent 1 (tiket A01)
  just agent web     # worktree ../tarupala-web untuk Agent 2 (tiket W01)

Pertama kali membuka Claude Code di repo ini, setujui server MCP "figcraft" saat ditanya.
Buka terminal baru (atau: source ~/.bashrc) bila perintah claude/uv/pio belum dikenali.
EOF
