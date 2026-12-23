#!/bin/bash
# laptop helper: eye/r.sh tag stretch times width spp   -> look/eye/tag_*.jpg, log in look/eye/_<tag>.log
# The cup needs 2.3 to 3.4 GB: normal queue. The great eye needs 1.5 GB: light.
cd "$(dirname "$0")/.."; python -u tools/farm.py --who eye --get "look/eye/$1_*" -- "tools/b $([ "$2" = great ] && echo light) eye/shots.py -- $2 $3 $4 $5 ${6:-final} $1" 2>&1 | grep --line-buffered -v -E "Saved|HIPEW|^device|Blender" > look/eye/_$1.log; tail -5 look/eye/_$1.log
