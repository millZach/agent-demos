#!/usr/bin/env bash
# Wait for the builder in <project_dir> to end its turn. Runs on the build host.
# Usage: wait-builder.sh <project_dir> [max_seconds, default 6600]
# Prints DONE with the exit code and the builder's REVIEW.md or last reply,
# or STILL RUNNING with the latest PROGRESS.md lines when max_seconds passes first.
set -uo pipefail
[ $# -ge 1 ] || { sed -n '2,5p' "$0"; exit 2; }
dir=$(realpath "$1") max=${2:-6600}
logs="$dir/logs"
start=$(date +%s)
while [ ! -f "$logs/builder.exit" ]; do
  if [ $(( $(date +%s) - start )) -ge "$max" ]; then
    echo "STILL RUNNING (pid $(cat "$logs/builder.running" 2>/dev/null || echo '?'))"
    tail -n 5 "$dir/PROGRESS.md" 2>/dev/null
    exit 0
  fi
  sleep 30
done
echo "DONE exit $(cat "$logs/builder.exit")"
tail -n 3 "$logs/timeline.txt"
tail -n 5 "$dir/PROGRESS.md" 2>/dev/null
if [ "$dir/REVIEW.md" -nt "$logs/turn-started" ]; then
  echo "--- REVIEW.md (written this turn)"; head -n 60 "$dir/REVIEW.md"
fi
last=$(ls -t "$logs"/builder-*.log 2>/dev/null | head -1)
[ -n "$last" ] && { echo "--- last lines of $last"; tail -c 2000 "$last"; echo; }
