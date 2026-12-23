#!/bin/bash
# rebake, publish and preview the float and the drop
cd /root/work/alice; export OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=3 PYTHONUNBUFFERED=1; PY="nice -n 10 /root/tools/py/bin/python"
rm -f cache/dress/float_*.pc2 cache/dress/drop_*.pc2
$PY src/dress/bake.py cache/dress/sim_fall.npy float 285 --first 0 &
$PY src/dress/bake.py cache/dress/sim_fall.npy drop 264 --first 270 & wait
bash src/dress/publish.sh fall drop 264 --first 270 --out /root/work/alice/assets/dress_drop.blend
bash src/dress/publish.sh fall float 285 --first 0 --out /root/work/alice/assets/dress_float.blend
bash src/dress/preview.sh /root/work/alice/assets/dress_drop.blend 1:205:12 drop 5 --lean -8 --tilt 60
bash src/dress/preview.sh /root/work/alice/assets/dress_float.blend 1:285:20 float 3 --lean -8 --tilt 60
echo GO8 END
