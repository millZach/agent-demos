#!/bin/bash
# look.sh [size]  geometry, then fold map and grip side by side, then the contact check
cd /root/work/alice; renice -n 10 $$ >/dev/null; export T=6; set -e -o pipefail; PY=/root/tools/py/bin/python
bash src/hands/mesh.sh 86000 no 2>&1 | grep -E "rror|length|widths|nan [1-9]|Trace|low|moved" || true
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 $PY src/hands/height.py ${1:-2048} | tail -1 &
(OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 $PY src/hands/grip.py | tail -4; OMP_NUM_THREADS=1 $PY src/hands/check.py | grep -E "s  R|than") &
wait
