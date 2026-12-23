#!/bin/bash
# after the clothes runs: changed heads and hair, then every seated and every late asset. Four threads in all.
cd /root/work/wideopen; export PYTHONPATH=people OMP_NUM_THREADS=2 NUMBA_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2; exec 9>/tmp/wideopen-people.quick; flock 9
while pgrep -f '[b]ash people/late.sh' > /dev/null; do sleep 1; done
printf '%s\n' "kithead.py 4 1.4 1024" "kithead.py 6 1.4 1024" "kithead.py 7 1.4 1024" "kithead.py 2 1.4 1024" "hairtest.py 6" "kithead.py 8 1.4 1024" "kithead.py 9 1.4 1024" "hairtest.py 8" | xargs -P 2 -I{} bash -c 'py/bin/python people/{}' 2>&1 | grep -v "points hung"
SKIP="head hair cloth" bash people/make.sh sit 5 4 6 2 3 8 9 7 > logs/people_make.log 2>&1; grep SAVED logs/people_make.log
SKIP="head hair cloth" bash people/make.sh late 5 4 6 3 2 7 8 9 > logs/people_makelate.log 2>&1; grep -v "late {" logs/people_makelate.log
