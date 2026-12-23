#!/bin/bash
# bash src/meadow_shots.sh <name> <frames> <size> <samples> <columns> [args of film.py]: film pictures with the phone look, put together in <name>.jpg
n=$1; f=$2; z=$3; s=$4; c=$5; shift 5; rm -rf out/$n out/${n}_jpg
WHO=${WHO:-grass-meadow} gpu blender -b ${LOG:+--log cycles --log-level debug} --factory-startup -t 12 --python-exit-code 3 -P src/film.py -- --frames $f --size $z --spp $s --out out/$n "$@" 2>&1 | tee $n.log | grep --line-buffered -v "Fra:\|Saved\|Time:\|HIP\|DEBUG\|Deprec\|^$"
OMP_NUM_THREADS=4 nice -n 10 /work/grass/venv/bin/python src/post.py out/$n out/${n}_jpg --size $z --still 2>&1 | tail -1
/work/grass/venv/bin/python src/meadow_strip.py $n.jpg $c $((2560 / c)) out/${n}_jpg/*.png
