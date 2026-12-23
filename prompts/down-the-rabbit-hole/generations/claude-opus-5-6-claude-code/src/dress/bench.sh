#!/bin/bash
# timing of the solver settings, one Blender at a time, 11 s of simulation each
cd /root/work/alice
run(){ echo "== $*"; T=$TT timeout 14 bin/bl src/dress/sim.py tmp/drs_b.npy --coarse 0.5 --frames 30 --warm 60 "$@" 2>&1 | grep -E "^[0-9]+ [0-9.]+s|Error|error" | tail -1; }
TT=10 run --q 3
TT=10 run --q 3 --cq 1
TT=10 run --q 6 --self 0
TT=4 run --q 3 --cq 1
