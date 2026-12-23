#!/bin/bash
cd /root/work/alice; export OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=3
nice -n 10 /root/tools/py/bin/python src/dress/modest.py cache/dress/sim_fall.npy 14 --first 270 --to 262
rm -f cache/dress/drop_*.pc2; nice -n 10 /root/tools/py/bin/python src/dress/bake.py cache/dress/sim_fall.npy drop 264 --first 270
bash src/dress/publish.sh fall drop 264 --first 270 --out /root/work/alice/assets/dress_drop.blend
bash src/dress/preview.sh /root/work/alice/assets/dress_drop.blend 1:264:14 drop 4 --lean -8 --tilt 60
echo GO7 END
