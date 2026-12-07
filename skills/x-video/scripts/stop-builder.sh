#!/usr/bin/env bash
# Stop the builder in <project_dir> in the middle of its turn. Runs on the build host.
# Usage: stop-builder.sh <project_dir>
# Ends the agent's process, waits for start-builder.sh's wrapper to record the exit in
# logs/timeline.txt, then stops any Blender still working inside the project folder.
# The session stays resumable: run start-builder.sh again with a notes file.
set -uo pipefail
[ $# -eq 1 ] || { sed -n '2,6p' "$0"; exit 2; }
dir=$(realpath "$1")
logs="$dir/logs"
pid=$(cat "$logs/builder.running" 2>/dev/null || true)
if [ -z "$pid" ] || ! kill -0 "$pid" 2>/dev/null; then
  rm -f "$logs/builder.running"
  echo "NOT RUNNING"
else
  kids=$(pgrep -P "$pid" || true)
  [ -n "$kids" ] && kill $kids 2>/dev/null
  for _ in $(seq 1 60); do
    [ -f "$logs/builder.running" ] || break
    sleep 1
  done
  if [ -f "$logs/builder.running" ]; then
    kids=$(pgrep -P "$pid" || true)
    [ -n "$kids" ] && kill -9 $kids 2>/dev/null
    sleep 2
  fi
  if [ -f "$logs/builder.running" ]; then
    echo "FAILED: builder $pid is still running"; exit 1
  fi
  echo "STOPPED builder (pid $pid)"
  tail -n 1 "$logs/timeline.txt"
fi
# Renders the builder left in the background: only Blenders working inside this folder.
for b in $(pgrep -x blender || true); do
  cwd=$(readlink "/proc/$b/cwd" 2>/dev/null || true)
  cmd=$(tr '\0' ' ' < "/proc/$b/cmdline" 2>/dev/null || true)
  case "$cwd/ $cmd" in
    *"$dir/"*) kill "$b" 2>/dev/null && echo "STOPPED blender (pid $b)" ;;
  esac
done
exit 0
