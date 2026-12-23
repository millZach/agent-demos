#!/bin/bash
# KEEP_SHAPES on and off: four neighbouring frames of the gust, times and picture difference
f=${1:-60:64}; for k in 1 ""; do n=n_${k:-0}; rm -rf out/$n; KEEP_SHAPES=$k WHO=grass-meadow gpu blender -b --log cycles --log-level debug --factory-startup -t 12 --python-exit-code 3 -P src/film.py -- --frames $f --size 960x540 --spp 48 --out out/$n > $n.log 2>&1; echo "keep=$k"; python3 src/meadow_time.py $n.log; done
nice /work/grass/venv/bin/python src/meadow_same.py out/n_1 out/n_0
