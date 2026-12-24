#!/bin/bash
# one queue slot: solve, then pictures.   go.sh <run> <proxy|real> [solver options]
cd /work/crash/steel; r=$1; n=$2; shift 2
../py/bin/python sim.py $n out=$r "$@" 2>&1 | grep --line-buffered -E '^(t |done|BLEW|[0-9]+ |with |Trace|  File|[A-Za-z]*Error)' | awk 'NR%3==1||/done|BLEW|Err|File/{print; fflush()}' ; ../py/bin/python quick.py $r $n q_$r ${TIMES:-2,2.75,3.5,4.25,5,5.75,6.5,7.25,8} ${CAMS:-low+top} ${RES:-640x360} 3 2>&1 | grep -E 'Error|File'
