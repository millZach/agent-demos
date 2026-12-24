#!/bin/bash
# Makes assets/girl.blend from nothing (about 2 minutes on the rented machine, no card needed).
set -e
cd "${PLANCK:-.}"; P="bash girl/py.sh"; mkdir -p out/girl/hand
[ -f out/girl/hand/K.npz ] || $P girl/handkit/sculpt.py K --h .55          # her hand, sculpted
$P girl/wire.py                                                             # the wire loop
$P girl/grip.py                                                             # both hands posed, arms solved
$P girl/knit.py                                                             # the sweater, stitch by stitch
H=${GIRL_HAIR-out/girl/keep_r5.npz}; [ -s "$H" ] && export GIRL_HAIR=$H || unset GIRL_HAIR      # the approved hair, single hair by single hair; without this file (or with GIRL_HAIR=) it grows new
$P girl/make.py .42 78000                                            # head, skin, eyes, every hair
$P girl/faces.py keys                                                       # her other faces: lips let go, grin, smile, lids, brows
./tools/b cpu "$PWD/girl/build.py"                                                   # -> assets/girl.blend
