#!/bin/bash
# three heads of the close version as filmed: hand held, laughing beside us, the morning
cd /root/work/wideopen; for i in $(seq 60); do pgrep -f "make.py strange[r] .5 2048 form|build.py -- strange[r]$" > /dev/null || break; sleep 1; done; cat out/face/near_t.log
FACE_TRY=${FACE_TRY:-_u} tools/b light face/spots.py -- 3870,3900,3984 $1 40 .6 2>&1 | grep -E "rror|memory [0-9.]+ GB$|waiting"
