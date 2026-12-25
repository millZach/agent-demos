#!/bin/bash
# fin_go.sh [processes=21]   (farm, in lead/) the ONLY way to start the finishing by hand: takes the settings of the film from fn.env. The number can be changed later without a new start: echo 28 > fn_most
cd /root/work/holdstill/lead || exit 1; . ./fn.env; echo ${1:-21} > fn_most; pgrep -f "[f]n_fin.py procs=" > /dev/null && { echo "runs already, number is now $(cat fn_most)"; exit 0; }
rm -f out/fn/DONE; (WHO=holdstill setsid nohup room 18 nice -n 5 ../py/bin/python -u fn_fin.py procs=${1:-21} >> logs/fn_fin.log 2>&1 < /dev/null &); echo started
