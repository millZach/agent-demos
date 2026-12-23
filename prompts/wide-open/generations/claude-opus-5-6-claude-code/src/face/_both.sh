#!/bin/bash
# _both.sh suffix : light and close version side by side as a trial, about 70 s
cd /root/work/wideopen; export FACE_TRY=$1; bash face/_trial.sh far > out/face/far$1.log 2>&1 & bash -c "FACE_TRY=$1 bash face/_trial.sh near" ; wait; tail -n 3 out/face/far$1.log
