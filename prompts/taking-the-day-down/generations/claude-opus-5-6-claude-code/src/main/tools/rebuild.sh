#!/usr/bin/env bash
# Everything from the land to the meshes.  tools/rebuild.sh "near hero" tag q      first word empty: keep the land
export RAIN=.12,3.0,.08; P=.venv/bin/python; t=$SECONDS
[ -n "$1" ] && { $P src/terrain.py $1 2>&1 | grep -E "^hero|^near|rror|line " | tail -4; echo "land $((SECONDS-t)) s"; }
$P src/cover.py 2>&1 | grep -E "trees|rror|line "; $P src/rocks.py cell=.5 2>&1 | grep -E "^rock|rror|line "; echo "cover and rock $((SECONDS-t)) s"
$P src/silk.py size=2048 tag=$2 2>&1 | grep -E "2048|lowest|held|rror|line "; echo "cloth $((SECONDS-t)) s"
$P src/prep.py tag=$2 q=$3 2>&1 | grep -E "silk|rror|line "; $P src/check.py tag=$2 2>&1 | grep -E "lowest|standing|rror"; echo "all $((SECONDS-t)) s"
