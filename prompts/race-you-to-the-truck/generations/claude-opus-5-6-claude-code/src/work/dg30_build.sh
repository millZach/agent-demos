#!/bin/bash
# from nothing to ../lib/dg30.blend and ../lib/dg30o.blend.  needs beside it: ride.py, course10.py, gait.npz, dog4.py, dog4.npz, and ../lib/trail30.npz, contact.npz of the film
cd "$(dirname "$0")"; mkdir -p ../lib; BL="/root/collie/blender/blender -b -t 8"; PY=/root/collie/cache/venv/bin/python; export OMP_NUM_THREADS=6; L=/root/collie/dl/py
$BL -P dg30_bones.py                                   # 1 bones of the flight -> dg30_bones.npz
PYTHONPATH=$L $PY dg30_sdfgrid.py                      # 2 rough distance field, for combing -> dg30_sdf.npz
PYTHONPATH=$L $PY dg30_mesh.py                         # 3 skin, paws, ears -> dg30_skin.npz
PYTHONPATH=$L $PY dg30_parts.py                        # 4 eyes, nose, mouth, claws, scarf -> dg30_parts.npz
PYTHONPATH=$L $PY dg30_fur.py 1100000                  # 5 coat -> dg30_coat.npz
PYTHONPATH=$L $PY dg30_hind.py skin                    # 5a fuller hind legs and paws -> dg30_skin_h.npz, dg30_parts_h.npz
PYTHONPATH=$L ONLY=hind $PY dg30_fur.py 1100000        # 5b their hair and the tail's -> dg30_coat_hair.npz
PYTHONPATH=$L $PY dg30_hind.py merge                   # 5c old coat + new hair -> dg30_coat_h.npz
$BL -P dg30_blend.py                                   # 6 -> ../lib/dg30.blend
PYTHONPATH=$L ONLY=legs $PY dg30_fur.py 340000         # 7 coat of his own forelegs -> dg30_coat_legs.npz
PYTHONPATH=$L $PY dg30_snout.py 400000                 # 8 his own muzzle -> dg30_snout.npz
$BL -P dg30_own_blend.py                               # 9 -> ../lib/dg30o.blend
