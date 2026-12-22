#!/usr/bin/env bash
# Screenshot the world on the build host's RTX 4060 and copy the pictures back to shots/<name>/.
#
#   tools/shot.sh <your-name> [view ...] [options]
#     views          names from world/src/views.js (default: hero)
#     --cam label=x,y,z,tx,ty,tz    custom camera (repeatable)
#     --fov 40       --t 0,6         render each view at these clock times
#     --only city    --skip life     load only / skip modules
#     --size 1920x1080   --quality medium|high|ultra   --ss 1.5 (supersample)
#     --jpg  --no-bench  --wait 900 (seconds to wait for a free the build host)
#     --live   run the real page: UI, view buttons, keys and frames per second
#     --eval 'js'   run an expression after load and print the result (--evalfile path for a longer one)
#     --laptop      run here instead, in headless Edge or Chrome on the RTX 5070 (one at a time, checks memory)
#     --motion      real page with a moving camera: frame times per view (--frames 120, --uncapped, --dpr 1.5)
#     --root dir    serve another copy of world/ instead, to compare before and after
#
# Safe to run from several agents at once: each run has its own remote folder, renders are
# serialised with flock, and nothing is stopped that this script did not start.
set -uo pipefail
HOST="${SHOT_HOST:-buildhost}"
REMOTE='Projects/floating-sakura-city'

if [ $# -lt 1 ] || ! [[ "$1" =~ ^[a-z0-9_-]+$ ]]; then
  echo "usage: tools/shot.sh <your-name a-z0-9_-> [view ...] [options]" >&2
  exit 64
fi
NAME="$1"; shift
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/shots/$NAME"
mkdir -p "$OUT"
STAMP="$(date +%Y%m%d-%H%M%S)-$$-$RANDOM"
# --evalfile is read here, so the build host gets the script itself
argv=()
ALT=""
while [ $# -gt 0 ]; do
  if [ "$1" = --evalfile ]; then argv+=(--eval "$(cat "$2")") || exit 64; shift 2
  elif [ "$1" = --root ]; then ALT="$(cd "$2" && pwd)" || exit 64; shift 2
  else argv+=("$1"); shift; fi
done
set -- "${argv[@]}"
ARGS=""
for a in "$@"; do ARGS+=" $(printf '%q' "$a")"; done

# local parse check: the browser cannot say where a syntax error is, node can
node --experimental-vm-modules --no-warnings "$ROOT/tools/check.mjs" >&2 || true

for a in "$@"; do
  if [ "$a" = --laptop ]; then
    cd "$ROOT" && exec node tools/shot.mjs --out "shots/$NAME" "$@" ${ALT:+--root "$ALT"}
  fi
done

EXTRA=()
if [ -n "$ALT" ]; then
  EXTRA=(-C "$(dirname "$ALT")" "$(basename "$ALT")")
  [ "$(basename "$ALT")" != world ] || { echo "--root: give the copy another folder name than world" >&2; exit 64; }
  ARGS+=" --root $(printf '%q' "$(basename "$ALT")")"
fi

# stdout of the remote script is a tar of the pictures; everything else goes to stderr
read -r -d '' SCRIPT <<EOF
set -u
base="\$HOME/$REMOTE"
run="\$base/callers/$NAME/run-$STAMP"
mkdir -p "\$run/out" || exit 1
trap 'rm -rf "\$run"' EXIT
find "\$base/callers/$NAME" -maxdepth 1 -name 'run-*' -mmin +360 -exec rm -rf {} + 2>/dev/null
cd "\$run" && tar -xzf - || exit 1
exec 9>"\$base/render.lock"
if ! flock -n 9; then
  echo "another screenshot is rendering; queued..." >&2
  flock -w 2400 9 || { echo "gave up waiting for the render lock" >&2; exit 75; }
fi
status=0
for attempt in 1 2; do
  timeout -k 15 1500 node tools/shot.mjs --out out $ARGS 9>&- 1>&2
  status=\$?
  # 86 = browser died; 137/143 = node itself was killed (earlyoom)
  if [ \$attempt = 1 ] && { [ \$status = 86 ] || [ \$status = 137 ] || [ \$status = 143 ]; }; then
    echo "browser or node was killed (status \$status); retrying once in 20 s" >&2
    sleep 20
    continue
  fi
  break
done
exec 9>&-
tar -czf - -C out .
exit \$status
EOF

tar -C "$ROOT" -czf - world tools/shot.mjs "${EXTRA[@]}" | ssh -o ConnectTimeout=15 -o ServerAliveInterval=30 "$HOST" "$SCRIPT" | tar --warning=no-timestamp -xzf - -C "$OUT"
status=("${PIPESTATUS[@]}")
if [ "${status[1]}" -ne 0 ]; then
  echo "shot.sh: finished with problems (exit ${status[1]}; 2 = page errors, 87 = no NVIDIA GPU, 88 = the build host busy). Pictures, if any: $OUT" >&2
  exit "${status[1]}"
fi
echo "shot.sh: pictures in $OUT" >&2
