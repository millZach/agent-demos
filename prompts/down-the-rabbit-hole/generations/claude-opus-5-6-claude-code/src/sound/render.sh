#!/bin/bash
# render.sh [parts...]  render the buses side by side, one thread each. default: all
cd /root/work/alice/cache/sound || exit 1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1; V=$PWD/venv/bin/python; S=/root/work/alice/src/sound
[ $# = 0 ] && set -- air:a foley:a foley:b foley:c clocks:a clocks:b music:a
export V S; one() { nice -n 10 $V $S/${1%%:*}.py ${1##*:} > r_${1/:/_}.log 2>&1 || { echo "FAILED $1"; tail -5 r_${1/:/_}.log; }; }; export -f one
printf '%s\n' "$@" | xargs -P 5 -I{} bash -c 'one {}'
grep -h "peak\|lamps\|leaves\|last" r_*.log
