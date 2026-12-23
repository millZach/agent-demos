#!/bin/bash
cd /root/work/alice; bash src/dress/stoprender.sh
rm -f cache/dress/billow_*.pc2; export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
nice -n 10 /root/tools/py/bin/python src/dress/bake.py cache/dress/sim_f4.npy billow 900 --sweep 4:44 --valid 170
bash src/dress/publish.sh f4 billow 900 --sweep 4:44 --valid 170
