#!/bin/bash
# Everything the place "ring" needs, from nothing, processor only, about two minutes. Needs out/storm_s2.npy (lead/all.sh).   bash ring/all.sh
set -e; cd "${PLANCK:-.}"; mkdir -p out/ring look/ring
tools/b cpu ring/bake.py -- 2048 | grep -E "BAKED|Error" || true; [ -f out/ring/clouds.png ] && [ -f out/ring/ring.png ]
py/bin/python ring/maps.py planet & py/bin/python ring/maps.py ring & py/bin/python ring/maps.py noise & [ -f out/ring/rocks.npz ] || py/bin/python ring/rocks.py 6 & wait
py/bin/python ring/blocks.py
