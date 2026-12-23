#!/bin/bash
cd /root/work/alice; export OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=3; PY="nice -n 10 /root/tools/py/bin/python"; F="--sweep 4:44 --valid 170"
$PY src/dress/draw.py cache/dress/sim_f4.npy out/dress/$1.png 12.8,13.6,14.4,15.2,16.0,18.0 $F &
$PY src/dress/modest.py cache/dress/sim_f4.npy 40 $F --to 300 | cut -d'|' -f1-3; wait
