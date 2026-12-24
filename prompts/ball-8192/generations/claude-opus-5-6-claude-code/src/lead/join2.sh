#!/bin/bash
# join2.sh <out.mp4> [sound] : the corrected film. Pictures 0 to 835 from the first film (shots/final), 836 to 855 fade from the first film's pictures to the new ones (same balls, same view; only the counter's cover is new), 856 on from shots/final2. All together as links in shots/final3, then joined with the sound at 60 pictures a second.
# The new pictures 836 to 855 are in shots/$NEW (default final2).
cd /root/work/ball/shots || exit 1; P=/root/tools/py/bin/python; O=$1; S=${2:-../sound/out/mix_A_t8.wav}; NEW=${NEW:-final2}; [ -s $S ] || { echo "no sound $S"; exit 1; }; mkdir -p final3; rm -f final3/*.png
for ((f=0; f<3720; f++)); do printf -v p %05d.png $f; if [ $f -lt 836 ]; then ln final/$p final3/$p; elif [ $f -ge 856 ]; then ln final2/$p final3/$p; fi || exit 1; done
$P - $NEW <<'PY' || exit 1
import cv2, numpy as np, sys
for f in range(836, 856):
    a, b = (cv2.imread(f'{d}/{f:05d}.png', cv2.IMREAD_UNCHANGED).astype('f4') for d in ('final', sys.argv[1])); assert a.shape == b.shape; w = (f - 835) / 21; w = w * w * (3 - 2 * w)
    cv2.imwrite(f'final3/{f:05d}.png', np.round(a * (1 - w) + b * w).astype('u1'))
PY
echo "$(ls final3 | grep -c png) pictures"; [ -z "$O" ] || nice -n 5 $P ../lead/join.py final3 $S $O
