#!/bin/bash
# Builds the park from nothing: shapes, paint, the view outside, light, files for the game. Every Blender step waits its turn (one-at-a-time.sh).
# usage: bash tools/build_park.sh [--quick] [--no-shapes] [A B C]
#   --quick      grainy light and a small view, for trying things      --no-shapes  keep the model and height map as they are
# PARK_OUT=<dir> writes somewhere else than game/assets, to try a build without touching the game.
set -e -o pipefail
cd "$(dirname "$0")/.."
export PARK_OUT="${PARK_OUT:-game/assets}"; mkdir -p "$PARK_OUT/tex" work/log
quick=; shapes=1; looks=()
for a in "$@"; do case $a in --quick) quick=--quick;; --no-shapes) shapes=;; *) looks+=("$a");; esac; done
[ ${#looks[@]} = 0 ] && looks=(A B C)
blender() { # script, look: everything goes to a log, the lines that matter to the screen
  local log="work/log/$(basename "$1" .py)_${2:-all}.log"
  bash tools/bl.sh "$@" > "$log" 2>&1 || { echo "FAILED: $log"; tail -25 "$log"; return 1; }
  grep -E "PARK_GLB|VIEW_DONE|BAKED|LIGHT_DONE" "$log" || true
}
[ $shapes ] && blender blender/park_build.py
for look in "${looks[@]}"; do
  python blender/park_paint.py "$look" & paint=$! # uses the processor, the view the graphics card: they can run side by side
  blender blender/park_view.py "$look" $quick
  wait $paint
  blender blender/light_bake.py "$look" $quick # needs the paint (colour that bounces) and the view
  python blender/light_pack.py "$look"
done
