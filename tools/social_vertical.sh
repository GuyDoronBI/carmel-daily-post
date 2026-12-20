#!/usr/bin/env bash
# סרטון אנכי לפרופיל הפייסבוק של גיא (Reel): הסרטון האנכי של היום, 9:16, 720x1280, H.264 + AAC, עד 3,700,000 בתים.
# Usage: bash tools/social_vertical.sh <vertical video mp4 (1080x1920)> <out mp4>
# Why (Guy, 20.12.2026): Guy's Facebook profile gets the vertical video itself as a Reel, like Carmel's page.
#   Chrome file_upload takes at most 3.8 MB per call and the artifact read tool returns at most 4 MB.
#   Facebook Reels: 3–90 s, 9:16, min 540x960, fixed 24–60 fps, H.264, AAC, closed GOP 2–5 s (developers.facebook.com, checked 20.12.2026).
# Exits non-zero (= failed step) if the result is too big, not 9:16, or its duration changed.
set -euo pipefail
SRC="$1"; OUT="$2"
LIMIT=3700000
WORK="$(mktemp -d "$PWD/.socialvXXXX")"; trap 'rm -rf "$WORK"' EXIT
DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$SRC")
# video bitrate = what is left of ~3.55 MB after 64 kb/s audio, at most 900 kb/s
BR=$(python3 -c "print(min(900, int((3550000*8/$DUR - 64000)/1000)))")
VF="scale=720:1280:flags=lanczos,setsar=1,fps=30,format=yuv420p"
for TRY in 1 2 3 4; do
  for PASS in 1 2; do
    if [ $PASS = 1 ]; then DEST=(-an -f mp4 /dev/null); else DEST=(-c:a aac -b:a 64k -ar 48000 -ac 2 -movflags +faststart "$OUT"); fi
    ffmpeg -y -v error -i "$SRC" -vf "$VF" -c:v libx264 -preset slow -profile:v high -tune animation \
      -b:v ${BR}k -maxrate $((BR * 2))k -bufsize $((BR * 4))k -g 60 -keyint_min 60 -sc_threshold 0 -flags +cgop \
      -pass $PASS -passlogfile "$WORK/pl" "${DEST[@]}"
  done
  SIZE=$(stat -c %s "$OUT")
  if [ "$SIZE" -le $LIMIT ]; then break; fi
  BR=$((BR * 85 / 100)); echo "too big ($SIZE), retry at ${BR}k" >&2
done
SIZE=$(stat -c %s "$OUT")
INFO=$(ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height -show_entries format=duration -of csv=p=0 "$OUT" | tr '\n' ',')
python3 - "$DUR" "$SIZE" "$INFO" <<'EOF'
import sys
src, size, info = float(sys.argv[1]), int(sys.argv[2]), [x for x in sys.argv[3].split(',') if x]
codec, w, h, out = info[0], int(info[1]), int(info[2]), float(info[3])
ok = size <= 3700000 and codec == "h264" and w * 16 == h * 9 and abs(out - src) < 0.5
warn = "" if out <= 90 else " (WARNING: over 90 s – Facebook may publish it as a regular video, not a Reel)"
print(f"social vertical: {size} bytes, {w}x{h} {codec}, {out:.1f}s (source {src:.1f}s) -> {'OK' if ok else 'FAILED'}{warn}")
sys.exit(0 if ok else 1)
EOF
