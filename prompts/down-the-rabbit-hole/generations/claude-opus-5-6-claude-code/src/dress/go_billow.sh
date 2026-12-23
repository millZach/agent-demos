#!/bin/bash
# when the skirt run has enough frames: stop it, start the fall run, write the billow loop (paused in between, one Blender at a time)
cd /root/work/alice
for p in $(pgrep -x blender -a | grep "src/dress/sim.py" | awk '{print $1}'); do kill $p; done; sleep 2
bin/bl src/dress/build.py cache/dress/sim_f4.npy --name billow --valid 170 --sweep 6:100 --frames 900 > logs/dress_pub_billow.log 2>&1
grep -E "CACHE|BUILD|Error|path" logs/dress_pub_billow.log; ls -la cache/dress/*.abc assets/dress.blend
T=4 bash src/dress/startsim.sh fall --behave fall --coarse 0.8 --frames 270 --skip 2 --warm 34 --q 5 --cq 2 --press 0.36
