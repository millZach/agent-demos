#!/bin/bash
# before: published blend. after: private still at the same moment (film 14.4 s = cache frame 151)
cd /root/work/alice; B=/root/work/alice/tmp/drs_look.blend; until grep -q "GO8 END" logs/dress_go8.log; do sleep 2; done
S(){ bash src/dress/card.sh out/dress/$1.png --blend $2 --f $3 --spp 48 --res 1280x720 "${@:4}"; }
[ -f out/dress/m0_pocket.png ] || S m0_pocket /root/work/alice/assets/dress.blend 151 --tilt 77 --lens 60
bash src/dress/solo.sh bin/bl src/dress/build.py cache/dress/sim_f4.npy --sweep 4:44 --valid 170 --static 150 --out $B 2>&1 | grep -E "BUILD DONE|rror"
S $1_pocket $B 1 --tilt 77 --lens 60; S $1_boot $B 1 --tilt 54 --lens 75; S $1_eye $B 1
echo GO9 END
