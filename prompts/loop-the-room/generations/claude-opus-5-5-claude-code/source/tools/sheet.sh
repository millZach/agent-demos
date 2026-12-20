#!/usr/bin/env bash
# Pictures of the game at the usual places, then all of them on one sheet. usage: PW_DIR=<folder with node_modules/playwright-core> bash tools/sheet.sh <name> [WxH] [cam]
# Writes checks/<name>-<place>.jpg and checks/sheet-<name>.jpg
cd "$(dirname "$0")/.." || exit 1
name=$1 size=${2:-1280x720} cam=${3:-A}
bash a one-job-at-a-time lock node tools/shots.mjs "${URL:-http://localhost:8075/}" "checks/$name" "$size" "$cam" "${TAGS:-grid,gapStart,loopBoost,shark,crossA,cat}" || exit 1
uv run --no-project --with pillow python tools/sheet.py "checks/sheet-$name.jpg" 960 2 $(for t in $(echo "${TAGS:-grid,gapStart,loopBoost,shark,crossA,cat}" | tr , ' '); do echo "checks/$name-$t.jpg"; done)
