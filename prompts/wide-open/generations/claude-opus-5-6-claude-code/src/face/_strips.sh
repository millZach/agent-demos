#!/bin/bash
# _strips.sh suffix tag:range:step ...      how he moves, small pictures
cd /root/work/wideopen; x=$1; shift; for j in "$@"; do IFS=: read t r s <<< "$j"; FACE_TRY=$x tools/b light face/strip.py -- $r:$s $t 1600 16 2>&1 | grep -E "rror|memory [0-9.]+ GB$|waiting|out of"; done
