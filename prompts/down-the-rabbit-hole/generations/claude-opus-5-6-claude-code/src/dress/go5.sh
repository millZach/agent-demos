#!/bin/bash
cd /root/work/alice; until grep -qE "SIM DONE|rror" logs/dress_fall.log; do sleep 3; done; tail -2 logs/dress_fall.log
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2; rm -f cache/dress/float_*.pc2 cache/dress/drop_*.pc2
nice -n 10 /root/tools/py/bin/python src/dress/bake.py cache/dress/sim_fall.npy float 285 --first 0 &
nice -n 10 /root/tools/py/bin/python src/dress/bake.py cache/dress/sim_fall.npy drop 264 --first 270 & wait
bash src/dress/publish.sh fall float 285 --first 0 --out /root/work/alice/assets/dress_float.blend
bash src/dress/publish.sh fall drop 264 --first 270 --out /root/work/alice/assets/dress_drop.blend
echo GO5 END
