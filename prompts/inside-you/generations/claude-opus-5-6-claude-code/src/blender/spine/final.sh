#!/bin/bash
# final.sh : last cut and the pictures of the spine
cd /root/work/insideyou/spine; P=/root/work/insideyou/.venv/bin/python; export NUMBA_NUM_THREADS=12
timeout 170 $P build.py fine zone & $P place.py transporters & wait
$P cut.py mix cut -0.1 0 0 1 0 0; NEIGHBOURS=1 $P em.py tmp/em.png -0.1 0.5 -8 8 9 19 1.0 &
L=mix ./pictures.sh ${W:-1600} ${H:-1000} ${S:-110} cut cutclose whole synapse end; wait; date; echo ready
