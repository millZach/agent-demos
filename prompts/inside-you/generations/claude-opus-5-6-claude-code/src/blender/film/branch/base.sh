#!/bin/bash
# rebuilds the mitochondrion of this scene: fields, membranes, molecules. bash base.sh [from: geom|mesh|place]
cd /root/work/insideyou/film/branch; P=/root/work/insideyou/.venv/bin/python; M=/root/work/insideyou/mito; export ROOM_FLOOR=40 WHO=insideyou OPENBLAS_NUM_THREADS=8; set -e; f=${1:-geom}
[ $f = geom ] && room 4 $P geom_b.py 2.6 out/g > tmp/geom.log 2>&1
[ $f != place ] && { room 3 $P $M/mesh.py out/g out/m 18 15 200 140 > tmp/mesh.log 2>&1; $P $M/fill.py out/m > tmp/fill.log 2>&1; }
room 2 $P place_b.py out/g out/m $M/out/prot out/p > tmp/place.log 2>&1
echo BASE DONE >> tmp/place.log
