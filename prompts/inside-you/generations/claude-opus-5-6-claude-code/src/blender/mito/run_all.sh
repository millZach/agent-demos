#!/bin/bash
# Rebuilds the mitochondrion from nothing, about 6 minutes plus waiting. bash run_all.sh   (on the cluster, in this folder)
# Needs pdb/<entry>.cif.gz from files.rcsb.org (list in facts.md) and pylib/: pip install --target pylib numba gemmi meshoptimizer mapbox_earcut shapely
cd /root/work/insideyou/mito; mkdir -p tmp out; P=/root/work/insideyou/.venv/bin/python; export ROOM_FLOOR=40 WHO=insideyou OPENBLAS_NUM_THREADS=8; set -e
$P proteins.py out/prot > tmp/proteins.log; $P extras.py out/prot > tmp/extras.log             # molecules
room 4 $P geom.py 2.6 out/g > tmp/geom.log                                                      # distance fields, 2.6 nm cells
room 3 $P mesh.py out/g out/m 18 15 200 140 > tmp/mesh.log; $P fill.py out/m > tmp/fill.log     # membranes, then fillings
room 2 $P place.py out/g out/m out/prot out/p > tmp/place.log                                   # where every molecule sits
$P export.py out/m out/prot out/p tmp/v3 > tmp/export.log
$P check.py out/g out/m > tmp/check.log & A=$!; $P cross.py out/m > tmp/cross.log & B=$!; $P check_mol.py out/g tmp/v3 out/prot > tmp/mol.log; wait $A; wait $B      # any fault stops here
bash deliver.sh tmp/v3; bash em_all.sh; for v in whole across long cristae; do bash shot.sh $v 128; done
