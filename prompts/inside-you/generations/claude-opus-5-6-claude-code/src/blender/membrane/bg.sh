#!/bin/bash
# bg.sh <name> <command...> : run detached with a log and its number; look with: tail tmp/bg_<name>.log
cd /root/work/insideyou/membrane; n=$1; shift; export NUMBA_NUM_THREADS=${T:-24}; nohup nice -n 10 "$@" > tmp/bg_$n.log 2>&1 < /dev/null & echo $! > /root/work/insideyou/membrane/tmp/bg_$n.pid
