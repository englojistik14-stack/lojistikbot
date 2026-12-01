#!/usr/bin/env bash
# 30 sn otağ filmini birleştirir: 12 fps Cycles kareleri → 24 fps (hareket interpolasyonu) → 1080p,
# film greni + vinyet, son 2 sn başlık, altyazı, ses. Ayrıca SVG animatik ↔ 3D karşılaştırması üretir.
set -euo pipefail
cd "$(dirname "$0")/.."
FR=out/film30_frames
SEQ=out/film30_seq
OUT=out/tuna_golgesi_otag_30sn.mp4
FONT=/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf
FONTB=/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf

rm -rf "$SEQ" && mkdir -p "$SEQ"
i=0
for f in $(ls "$FR"/f*.png | sort); do ln -s "$(realpath "$f")" "$SEQ/$(printf 'g%04d.png' $i)"; i=$((i+1)); done
echo "kare sayısı (12 fps): $i"

SUBS="drawtext=fontfile=$FONT:text='Yıl 1462. Tuna’nın ötesinde savaşın gölgesi büyüyordu.':fontsize=40:fontcolor=0xF3EDE2:borderw=3:bordercolor=black@0.7:x=(w-tw)/2:y=h-90:enable='between(t,0.6,4.8)',\
drawtext=fontfile=$FONT:text='FATİH\: Korku, bir hükümdarın en büyük düşmanıdır.':fontsize=40:fontcolor=0xF3EDE2:borderw=3:bordercolor=black@0.7:x=(w-tw)/2:y=h-90:enable='between(t,14.0,17.8)',\
drawtext=fontfile=$FONT:text='İki hükümdar. Tek kader. Tarih onları unutmayacaktı.':fontsize=40:fontcolor=0xF3EDE2:borderw=3:bordercolor=black@0.7:x=(w-tw)/2:y=h-90:enable='between(t,26.0,27.9)'"
TITLE="drawtext=fontfile=$FONTB:text='TUNA’NIN GÖLGESİ':fontsize=110:fontcolor=0xE9D7A8:x=(w-tw)/2:y=h/2-110:alpha='if(lt(t,28),0,min(1,(t-28)/0.8))',\
drawbox=x=(iw-500)/2:y=ih/2+20:w=500:h=2:color=0xC9A227@1:t=fill:enable='gte(t,28.3)',\
drawtext=fontfile=$FONTB:text='1 4 6 2':fontsize=64:fontcolor=0xC9A227:x=(w-tw)/2:y=h/2+50:alpha='if(lt(t,28.3),0,min(1,(t-28.3)/0.8))'"

ffmpeg -y -loglevel error -framerate 12 -i "$SEQ/g%04d.png" -i out/film30_mix.wav -filter_complex "\
[0]minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,scale=1920:1080:flags=lanczos,\
noise=alls=7:allf=t,vignette=PI/5,fade=t=in:st=0:d=0.8,fade=t=out:st=27.2:d=0.8:color=black,$TITLE,$SUBS,format=yuv420p[v]" \
  -map "[v]" -map 1:a -c:v libx264 -preset slow -crf 17 -c:a aac -b:a 256k -t 30 -movflags +faststart "$OUT"
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate:format=duration -of compact "$OUT"

# karşılaştırma: aynı anlatım anı — SVG animatik (Tuna S02) ↔ 3D Cycles (12–17 sn)
CMP=out/karsilastirma_svg_vs_3d.mp4
ffmpeg -y -loglevel error -i ../tuna-golgesi/scenes/S02_animatik.mp4 -ss 12 -t 5 -i "$OUT" -filter_complex "\
[0]scale=960:540,drawtext=fontfile=$FONTB:text='ÖNCE · SVG animatik (Remotion)':fontsize=30:fontcolor=white:box=1:boxcolor=black@0.6:x=20:y=20[a];\
[1]scale=960:540,drawtext=fontfile=$FONTB:text='SONRA · 3D Cycles (filmstudio)':fontsize=30:fontcolor=white:box=1:boxcolor=black@0.6:x=20:y=20[b];\
[a][b]hstack=2,fps=24,format=yuv420p[v]" -map "[v]" -map 1:a -t 5 -c:v libx264 -crf 18 -c:a aac "$CMP"
echo "karşılaştırma: $CMP"
