#!/bin/bash
# the apron without pockets for all three caches. Blends go to tmp first, publish10.sh puts them in place after a look
cd /root/work/alice; export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2; PY="nice -n 10 /root/tools/py/bin/python"; F4="--sweep 4:44 --valid 170"

$PY src/dress/bake.py cache/dress/sim_fall.npy float 285 --first 0 &
$PY src/dress/bake.py cache/dress/sim_fall.npy drop 264 --first 270 & wait
B(){ bash src/dress/solo.sh bin/bl src/dress/build.py cache/dress/sim_$1.npy --name $2 --frames $3 --layers $L --out /root/work/alice/tmp/drs_$2.blend "${@:4}" 2>&1 | grep -E "CACHE|BUILD|rror"; }
L=skirt,apron,petti; B fall float 285 --first 0; B fall drop 264 --first 270
bash src/dress/solo.sh bin/bl src/dress/seam.py tmp/drs_float.blend tmp/drs_drop.blend 2>&1 | grep -E "SEAM|rror"
echo GO10 END
