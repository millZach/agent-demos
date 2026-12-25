#!/bin/bash
# all.sh : everything after a change of shapes, in the right order
cd /root/work/insideyou/spine; P=/root/work/insideyou/.venv/bin/python; export NUMBA_NUM_THREADS=20
for l in microtubules glia er mito synapse; do $P build.py web $l & done; wait; $P place.py vesicles; $P place.py channels transporters receptors & $P place.py actin & $P place.py slab ends & $P place.py proteins & wait
$P cut.py mix cut -0.1 0 0 1 0 0 | tail -3; $P em.py tmp/em.png -0.1 0.5 -8 8 9 19 1.0 & L=mix ./pictures.sh 1200 750 40 cut cutclose whole synapse; wait; date
