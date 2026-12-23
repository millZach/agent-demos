#!/bin/bash
# moving previews of the published blends, body and head angles close to the film's
cd /root/work/alice
bash src/dress/preview.sh /root/work/alice/assets/dress_drop.blend 1:200:10 drop 6 --lean 5 --tilt 70
bash src/dress/preview.sh /root/work/alice/assets/dress_float.blend 1:272:15 float 4 --lean 2 --tilt 66
echo GO11 END
