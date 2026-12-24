#!/bin/bash
# Everything of nest from nothing, about three minutes: the surroundings as one picture (a card for a moment), the large foam, the little bubbles in its seams, the motion, the round windows.   bash nest/all.sh
cd "$(dirname "$0")/.."; export NUMBA_NUM_THREADS=${NUMBA_NUM_THREADS:-10} OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4; mkdir -p out/nest; py="nice -n 10 env PYTHONPATH=lib py/bin/python -u"
[ -f out/nest/sky.exr ] || tools/b nest/sky.py 2>&1 | grep -E "sky|planet|rror"
$py nest/big.py | sed -u 's/^/shape /' && { $py nest/rolls.py | sed -u 's/^/little bubbles /' & $py nest/move.py | sed -u 's/^/motion /' & $py nest/round.py | sed -u 's/^/windows /' & wait; }
ls -la out/nest/*.npz out/nest/sky.exr
