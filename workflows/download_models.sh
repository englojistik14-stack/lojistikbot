#!/usr/bin/env bash
# Download studio weights into $STUDIO_MODELS_DIR (outside git).
# usage: download_models.sh [cpu|gpu24|gpu80]
set -euo pipefail
TIER=${1:-cpu}
DIR=${STUDIO_MODELS_DIR:-$HOME/models_cache}
PY=${PY:-$HOME/studio-venv/bin/python}
mkdir -p "$DIR/realesrgan"
dl() { HF_HUB_DISABLE_XET=1 "$PY" -c "from huggingface_hub import snapshot_download as s; s('$1', local_dir='$DIR/${1##*/}', ignore_patterns=['assets/*','examples/*'])"; }
dl Wan-AI/Wan2.1-T2V-1.3B-Diffusers                      # Apache-2.0
[ -f "$DIR/realesrgan/realesr-general-x4v3.pth" ] || curl -fL -o "$DIR/realesrgan/realesr-general-x4v3.pth" \
  https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-general-x4v3.pth   # BSD-3
if [ "$TIER" = gpu24 ] || [ "$TIER" = gpu80 ]; then dl Wan-AI/Wan2.2-TI2V-5B-Diffusers; fi  # Apache-2.0
if [ "$TIER" = gpu80 ]; then dl Wan-AI/Wan2.2-T2V-A14B-Diffusers; dl Wan-AI/Wan2.2-I2V-A14B-Diffusers; fi
echo "weights in $DIR"
