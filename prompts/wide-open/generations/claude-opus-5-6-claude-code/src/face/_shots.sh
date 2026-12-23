#!/bin/bash
# _shots.sh tag suffix frames [spp] [scale]     heads as filmed from the trial with this suffix
cd /root/work/wideopen; FACE_TRY=$2 tools/b light face/spots.py -- $3 $1 ${4:-40} ${5:-1} 2>&1 | grep -E "rror|memory [0-9.]+ GB$|waiting"
