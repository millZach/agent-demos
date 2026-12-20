#!/bin/bash
# The six spots of each look on one sheet each. usage: bash tools/looks.sh <out-prefix> [A B C]
: "${PW_DIR:?set it to a folder that holds playwright-core}"
out=$1; shift
for v in ${@:-A B C}; do
  bash tools/one-at-a-time.sh node tools/camsheet.mjs http://localhost:8073/ ${out}$v $v 2>&1 | grep errors
  python tools/sheet.py ${out}${v}_sheet.jpg ${out}$v &
done
wait
