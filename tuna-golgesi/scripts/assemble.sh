#!/usr/bin/env bash
# Sahne kliplerini FFmpeg ile birleştirir, ses miksini ekler, süreyi doğrular ve manifesti yazar.
# Fotogerçekçi sahneler hazır olduğunda: scenes/S0x_final.mp4 dosyalarını koyup FINAL=1 ile çalıştırın.
set -euo pipefail
cd "$(dirname "$0")/.."

SUFFIX=${FINAL:+final}
SUFFIX=${SUFFIX:-animatik}
OUT=$([ "$SUFFIX" = final ] && echo tuna_golgesi_1462.mp4 || echo tuna_golgesi_1462_animatik.mp4)

: > scenes/concat.txt
for i in 1 2 3 4 5 6; do echo "file 'S0${i}_${SUFFIX}.mp4'" >> scenes/concat.txt; done

ffmpeg -y -loglevel error -f concat -safe 0 -i scenes/concat.txt -i audio/mix.wav \
  -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -ar 48000 -t 30 -movflags +faststart "$OUT"

DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT" | tr -d ",")
FRAMES=$(ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of csv=p=0 "$OUT" | tr -d ",")
echo "$OUT: süre=${DUR}s, kare=${FRAMES}"
python3 scripts/write_manifest.py "$OUT" "$DUR" "$FRAMES"
