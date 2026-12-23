#!/bin/bash
# look.sh <sim name> <static frame> <tag> <views...>   still build in a private file, then small pictures one after another
cd /root/work/alice; n=$1; f=$2; t=$3; shift 3
bin/bl src/dress/build.py cache/dress/sim_$n.npy --static $f --out /root/work/alice/tmp/drs_look.blend 2>&1 | grep -E "BUILD DONE|Error|error"
for v in "$@"; do bin/bl src/dress/shot.py out/dress/${t}_$v.png --view $v --blend /root/work/alice/tmp/drs_look.blend --res ${RES:-960x540} --spp ${SPP:-20} $X 2>&1 | grep -E "SHOT|Error|error"; done
