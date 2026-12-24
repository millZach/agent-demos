#!/bin/bash
# Everything of the web that was computed, from nothing.   bash web/all.sh        about 1 minute, processor only, one job under 12 GB. Needs first: bash lead/all.sh (out/foam_d.npz, foam_b.npz, wet_d.npz) and bash foam/all.sh (its net, its water, its movement)
# bash web/all.sh ride     only the last step, after every change of foam's movement (out/foam/moves)
set -e; cd "$(dirname "$0")/.."; export NUMBA_NUM_THREADS=${NUMBA_NUM_THREADS:-10} OMP_NUM_THREADS=10 OPENBLAS_NUM_THREADS=4 MALLOC_ARENA_MAX=4 PYTHONPATH=lib:src:foam; mkdir -p out/web/lib; py="nice -n 5 py/bin/python"
[ -d out/web/lib/OpenEXR ] || ls out/web/lib/OpenEXR*.so >/dev/null 2>&1 || py/bin/pip -q install --target out/web/lib --no-deps OpenEXR
if [ "$1" != ride ]; then
    $py web/grains.py 2.8 | tail -1        # out/web/grains.npz: every grain, its place, its light, when the front reaches it (galaxy draws the same file)
    $py web/front.py net                   # out/web/tau_net.npz: when every point of foam and water turns wet
fi
$py web/front.py ride                      # out/web/ride.npz: how the moving foam carries the grains
