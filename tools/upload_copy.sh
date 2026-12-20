#!/usr/bin/env bash
# A smaller copy of a video for the Drive media host (profile "guy", 20.12.2026): the Drive connector takes at most ~7 MB per file.
# HEVC (hvc1, YouTube accepts it), same resolution and sound; CRF 26 and up until the file is at most MAX bytes (default 6,200,000).
# Usage: bash tools/upload_copy.sh in.mp4 out.mp4 [MAX]   – exits non-zero if it cannot get under MAX (failed step).
set -euo pipefail
IN="$1"; OUT="$2"; MAX="${3:-6200000}"
for CRF in 26 28 30 32; do
  ffmpeg -v error -y -i "$IN" -c:v libx265 -preset medium -crf "$CRF" -tag:v hvc1 -pix_fmt yuv420p -x265-params log-level=error -c:a aac -b:a 128k -movflags +faststart "$OUT"
  S=$(stat -c %s "$OUT")
  if [ "$S" -le "$MAX" ]; then
    D1=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$IN"); D2=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT")
    python3 -c "import sys; d1,d2=float('$D1'),float('$D2'); sys.exit(0 if abs(d1-d2)<0.5 else 1)" || { echo "upload copy: duration changed ($D1 -> $D2)"; exit 1; }
    echo "upload copy: $OUT $S bytes (CRF $CRF, ${D2}s) -> OK"; exit 0
  fi
done
echo "upload copy: still larger than $MAX bytes at CRF 32 – failed"; exit 1
