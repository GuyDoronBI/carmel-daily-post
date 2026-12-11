#!/usr/bin/env bash
# סרטון מוכן לפייסבוק וללינקדאין: 2.5 שניות של גרפיקת הפוסט ואחריהן הסרטון הריבועי, 720x900, עד 3,700,000 בתים.
# Usage: tools/social_video.sh <post graphic png 1080x1350> <square video mp4> <out mp4>
# Why: the artifact read tool returns at most 4 MB and Chrome file_upload takes at most 3.8 MB (Guy, 10.12.2026).
set -euo pipefail
IMG="$1"; SRC="$2"; OUT="$3"
LIMIT=3700000
WORK="$(mktemp -d "$PWD/.socialXXXX")"; trap 'rm -rf "$WORK"' EXIT
DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$SRC")
F="[0:v]scale=720:900,setsar=1,format=yuv420p,fade=t=out:st=2.1:d=0.4[intro];[1:v]split[a][b];[a]scale=720:900:force_original_aspect_ratio=increase,crop=720:900,boxblur=20:3,eq=brightness=-0.15[bg];[b]scale=720:720[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,fps=25,format=yuv420p,fade=t=in:st=0:d=0.3[main];[intro][2:a][main][1:a]concat=n=2:v=1:a=1[v][au]"
BR=$(python3 -c "print(min(600, int((3500000*8/($DUR+2.5) - 50000)/1000)))")
for TRY in 1 2 3 4; do
  for PASS in 1 2; do
    if [ $PASS = 1 ]; then DEST=(-f mp4 /dev/null); else DEST=(-movflags +faststart "$OUT"); fi
    ffmpeg -y -v error -loop 1 -t 2.5 -framerate 25 -i "$IMG" -i "$SRC" -f lavfi -t 2.5 -i anullsrc=r=44100:cl=stereo \
      -filter_complex "$F" -map "[v]" -map "[au]" -c:v libx264 -preset slow -b:v ${BR}k -pass $PASS -passlogfile "$WORK/pl" \
      -c:a aac -b:a 48k -ac 1 "${DEST[@]}"
  done
  SIZE=$(stat -c %s "$OUT")
  if [ "$SIZE" -le $LIMIT ]; then break; fi
  BR=$((BR * 85 / 100)); echo "too big ($SIZE), retry at ${BR}k" >&2
done
SIZE=$(stat -c %s "$OUT"); ODUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT")
python3 - "$DUR" "$ODUR" "$SIZE" <<'EOF'
import sys
src, out, size = float(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3])
ok = size <= 3700000 and abs(out - (src + 2.5)) < 1.0
print(f"social video: {size} bytes, {out:.1f}s (source {src:.1f}s + 2.5s) -> {'OK' if ok else 'FAILED'}")
sys.exit(0 if ok else 1)
EOF
