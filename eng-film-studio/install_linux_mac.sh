#!/usr/bin/env bash
# ENG AI Film Studio - Linux / macOS installer: venv, dependencies, voices, desktop launcher.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
PY="$(command -v python3.12 || command -v python3.11 || command -v python3 || true)"
[ -z "$PY" ] && { echo "Python 3.10+ gerekli"; exit 1; }
"$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)' || { echo "Python 3.10+ gerekli"; exit 1; }
command -v ffmpeg >/dev/null || echo "UYARI: FFmpeg yok. macOS: brew install ffmpeg | Ubuntu: sudo apt install ffmpeg"
[ -d .venv ] || "$PY" -m venv .venv
./.venv/bin/python -m pip install --upgrade pip
./.venv/bin/python -m pip install -e .
./.venv/bin/filmstudio setup
./.venv/bin/filmstudio hardware > HARDWARE_REPORT.json || true

DESK="$HOME/Desktop"; mkdir -p "$DESK"
if [ "$(uname)" = "Darwin" ]; then
  L="$DESK/ENG AI Film Studio.command"
  printf '#!/bin/bash\ncd "%s"\n./.venv/bin/python -m filmstudio ui\n' "$ROOT" > "$L"
  chmod +x "$L"
else
  L="$DESK/eng-ai-film-studio.desktop"
  cat > "$L" <<EOF
[Desktop Entry]
Type=Application
Name=ENG AI Film Studio
Comment=Reklam filmi üretimi
Exec=$ROOT/.venv/bin/python -m filmstudio ui
Path=$ROOT
Icon=$ROOT/assets/icon_512.png
Terminal=false
Categories=AudioVideo;Video;
EOF
  chmod +x "$L"
  mkdir -p "$HOME/.local/share/applications" && cp "$L" "$HOME/.local/share/applications/"
  command -v gio >/dev/null && gio set "$L" metadata::trusted true 2>/dev/null || true
fi
echo "KURULUM TAMAM - masaüstündeki 'ENG AI Film Studio' ikonunu kullanın (http://127.0.0.1:8765)."
