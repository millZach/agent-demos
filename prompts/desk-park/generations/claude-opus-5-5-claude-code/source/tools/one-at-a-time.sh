#!/usr/bin/env bash
# Run one heavy job (Blender, headless browser, encode) at a time on this laptop. usage: bash tools/one-at-a-time.sh <command...>
# Waits for its turn, up to 25 minutes. A holder whose process is gone, or older than 25 minutes, is cleared.
lock="$(cd "$(dirname "$0")/.." && pwd)/work/.heavy.lock"
for i in $(seq 1 750); do
  if mkdir "$lock" 2>/dev/null; then
    echo "$$" > "$lock/pid"
    trap 'rm -f "$lock/pid"; rmdir "$lock" 2>/dev/null' EXIT INT TERM
    "$@"; code=$?
    exit $code
  fi
  holder=$(cat "$lock/pid" 2>/dev/null)
  if [ -n "$holder" ] && ! kill -0 "$holder" 2>/dev/null; then rm -f "$lock/pid"; rmdir "$lock" 2>/dev/null; continue; fi
  if [ -n "$(find "$lock" -maxdepth 0 -mmin +25 2>/dev/null)" ]; then rm -f "$lock/pid"; rmdir "$lock" 2>/dev/null; continue; fi
  [ "$i" = 1 ] && echo "waiting for the other heavy job" >&2
  sleep 2
done
echo "gave up waiting for the heavy-job lock" >&2; exit 99
