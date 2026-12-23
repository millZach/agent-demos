#!/bin/bash
cd /root/work/alice
for p in $(pgrep -x blender -a | grep "src/dress/" | awk '{print $1}'); do kill $p; done; sleep 1
rm -f cache/dress/*.pc2 cache/dress/sim_c4.* cache/dress/sim_f1.* cache/dress/sim_f2.* cache/dress/sim_f3.* cache/dress/sim_s0.*
T=4 bash src/dress/startsim.sh fall --behave fall --coarse 0.8 --frames 270 --skip 2 --warm 34 --q 5 --cq 2 --press 0.36
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
nice -n 10 /root/tools/py/bin/python src/dress/bake.py cache/dress/sim_f4.npy billow 900 --sweep 6:100 --valid 170
