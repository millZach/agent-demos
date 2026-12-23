#!/bin/bash
# one round: light version as a trial, then three heads as filmed; meanwhile the close version (log in out/face/near_t.log)
cd /root/work/wideopen; bash face/_trial.sh far; [ "$2" ] && (setsid nohup bash face/_trial.sh near > out/face/near_t.log 2>&1 &)
FACE_TRY=${FACE_TRY:-_u} tools/b light face/spots.py -- 3564,3676,3750 $1 48 2>&1 | grep -E "rror|memory [0-9.]+ GB$|waiting"
