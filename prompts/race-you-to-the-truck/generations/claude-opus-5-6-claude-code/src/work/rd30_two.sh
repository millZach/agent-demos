#!/bin/bash
# rd30_two.sh "args1" "args2" ... : simulations on the processor, never more than two at once; NAME of the log is the 5th word
cd /root/collie/work; export DEV=cpu OMP_NUM_THREADS=1; P=../dl/rd30/venv/bin/python; L=../cache/rd30; rm -f $L/two.done
for a in "$@"; do while [ $(jobs -rp | wc -l) -ge 2 ]; do sleep .5; done; set -- $a; $P rd30_sim.py $a > $L/sim_$1_$2$5.log 2>&1 & done; wait; date > $L/two.done
