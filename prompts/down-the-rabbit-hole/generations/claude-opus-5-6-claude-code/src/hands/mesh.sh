#!/bin/bash
# geometry pipeline: child mesh, decimation, transfer, height map
set -e -o pipefail; cd /root/work/alice; export OMP_NUM_THREADS=6 OPENBLAS_NUM_THREADS=6; PY=/root/tools/py/bin/python
$PY src/hands/geom.py  && bin/bl src/hands/dec.py ${1:-90000} 2>&1 | grep -E "low|rror" && $PY src/hands/transfer.py; [ "$2" = no ] || $PY src/hands/height.py ${2:-4096}
