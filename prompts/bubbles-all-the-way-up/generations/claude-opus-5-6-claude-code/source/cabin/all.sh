#!/bin/bash
# the whole cabin from nothing, processor only:   bash cabin/all.sh          (room 1 minute, clump of suds 3 minutes at the same time)
#   bash cabin/all.sh life     only what makes it move (needs assets/cabin.blend, assets/girl.blend, out/foam_cap.npz from lead/all.sh)
cd "${PLANCK:-.}" || exit 2
export PLANCK=$PWD OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1; mkdir -p out/cabin
c=; if [ ! -f out/cabin/suds.blend ] || [ out/foam_cap.npz -nt out/cabin/suds.blend ]; then      # the suds on the water ball, from the lead's foam -> out/cabin/suds.blend
  [ -f out/foam_cap.npz ] || PYTHONPATH=lib OMP_NUM_THREADS=8 py/bin/python lead/foamgeo.py cap .16 5 0 || exit 1
  bash cabin/cap.sh & c=$!
fi
if [ "$1" != life ]; then
  py/bin/python cabin/sim.py & a=$!          # cloth: pads, sleeping bag, flap, pillow, blanket, pockets, towel, shirt  -> cabin/sim
  py/bin/python cabin/draw.py & b=$!         # the children's drawings -> cabin/tex
  wait $a && wait $b || exit 1
  OMP_NUM_THREADS=10 tools/b cpu cabin/build.py || exit 1    # -> assets/cabin.blend
fi
tools/b cpu cabin/fields.py || exit 1        # how the soft things bend -> out/cabin/life.npz
if [ -f assets/girl.blend ]; then tools/b cpu cabin/specks.py || exit 1; else echo "NOT YET: assets/girl.blend. Then: tools/b cpu cabin/specks.py"; fi          # dust, droplets, crumbs, all clear of her -> out/cabin/air.npz
[ "$c" ] && { wait $c || exit 1; }
echo done
