#!/bin/bash
# final.sh : last cut and the pictures of the membrane patch
cd /root/work/insideyou/membrane; P=/root/work/insideyou/.venv/bin/python; export NUMBA_NUM_THREADS=8
$P cut.py -14.5; ./pictures.sh ${W:-1600} ${H:-1000} ${S:-110} cut cutclose close whole; date; echo ready
