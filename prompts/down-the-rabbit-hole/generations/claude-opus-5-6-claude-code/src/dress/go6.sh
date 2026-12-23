#!/bin/bash
cd /root/work/alice; until grep -q "GO5 END" logs/dress_go5.log; do sleep 3; done
bash src/dress/card.sh out/dress/k_lean.png --f 90 --lean 40 --tilt 90 --res 1280x720 --spp 96 --blur
bash src/dress/preview.sh /root/work/alice/assets/dress_drop.blend 1:264:14 drop 4 --lean -8 --tilt 60
bash src/dress/preview.sh /root/work/alice/assets/dress_float.blend 1:285:25 float 3 --lean -8 --tilt 60
bash src/dress/preview.sh /root/work/alice/assets/dress.blend 1:301:6 billow 10
echo GO6 END
