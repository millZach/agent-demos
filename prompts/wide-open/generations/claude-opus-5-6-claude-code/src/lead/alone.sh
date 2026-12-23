#!/bin/bash
# alone.sh <part> <film frame> <film frame> ...      on the farm: does a picture depend on which other frames are in the same run? Renders every frame alone and all of them in one run (640x360), then compares.
# Must be equal (difference near 0): otherwise the final, which is made of hundreds of runs, jumps at every border between two runs. AT=2 jobs at a time
cd /root/work/wideopen || exit 2
p=$1; shift; o=out/alone/$p${ROOT:+-$ROOT}; mkdir -p $o/one $o/all logs/alone; export WHO=wideopen PYTHONUNBUFFERED=1; AT=${AT:-2}; l=$(echo "$@" | tr ' ' ,)
r(){ tools/b src/render.py -- $p $1 --film --out $2 --res 640x360 --spp 16 --force > logs/alone/$p${ROOT:+-$ROOT}-$3.log 2>&1; }
r $l $o/all all & for f in "$@"; do while [ $(jobs -rp | wc -l) -ge $AT ]; do sleep .5; done; r $f $o/one $f & done; wait
nice -n 10 py/bin/python - $o "$@" <<'P'
import sys, os, cv2, numpy as np
o = sys.argv[1]
for f in sys.argv[2:]:
    a, b = (cv2.imread(f"{o}/{k}/{int(f):04d}.jpg") for k in ("one", "all"))
    if a is None or b is None: print(f, "MISSING"); continue
    a, b = a.astype(np.float32), b.astype(np.float32); d = np.abs(a - b); print(f"{o.split('/')[-1]} {f}: difference {d.mean():.2f}, mean colour {np.abs(a.mean((0, 1)) - b.mean((0, 1))).max():.2f}, largest field {cv2.resize(d.mean(2), (16, 9), interpolation=cv2.INTER_AREA).max():.1f}", "" if d.mean() < 1 and np.abs(a.mean((0, 1)) - b.mean((0, 1))).max() < .5 else "  LOOK")
P
