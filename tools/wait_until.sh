#!/usr/bin/env bash
# Wait for a clock time today, Israel time (PUBLISH_YOUTUBE.md section 2B). Usage: bash tools/wait_until.sh 12:00
# Waits at most 9 minutes per call (the Bash tool stops a call after 10). Prints WAIT = call again, GO = it is time,
# LATE <minutes> = the time already passed when the call started. Run it in the foreground, never in the background.
set -euo pipefail
export TZ=Asia/Jerusalem
target=$(date -d "today $1" +%s); now=$(date +%s); left=$((target - now))
if [ "$left" -le -60 ]; then echo "LATE $((-left / 60))"; exit 0; fi
if [ "$left" -gt 540 ]; then sleep 540; echo "WAIT $(( (target - $(date +%s)) / 60 )) min left, now $(date +%T)"; exit 0; fi
if [ "$left" -gt 0 ]; then sleep "$left"; fi
echo "GO $(date +%T)"
