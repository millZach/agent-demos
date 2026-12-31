#!/bin/bash
# rebuilds everything of `woman` from nothing (cache/woman) and draws the stills (out/woman, raw/woman)
# libraries once:  python3 -m pip install --target /root/worlds/cache/woman/pylib numba scipy scikit-image
cd /root/worlds; set -e; W="./W -p -m 2 -t 3"
($W src/woman/handkit/sculpt.py WR --h .5) & ($W src/woman/handkit/sculpt.py WL --h .5) & (./W -p -m 1 -t 1 src/woman/job.py tile) & wait
for k in type click push up; do (./W -p -m 1 -t 2 src/woman/solve.py $k) & done; wait          # needs the hands
./W -p -m 1 -t 2 src/woman/solve.py follow                    # the hand that shuts the lid
for k in up push click type; do (./W -p -m 1 -t 3 src/woman/job.py head:$k body:$k hair:$k cloth:$k:.0052) & done; wait
./W -p -m 1 -t 3 src/woman/job.py take:push:.0052:7.3,7.4,7.6,7.75,7.9,8.0,8.1,8.18,8.25,8.3          # the cloth while the lid goes down
./W -p -m 1 -t 3 src/woman/job.py body:push_7.3 body:push_7.4 body:push_7.6 body:push_7.75 body:push_7.9 body:push_8.0 body:push_8.1 body:push_8.18 body:push_8.25 body:push_8.3          # and her body
./W -p -m 1 -t 1 src/woman/camdist.py; ./W -p -m 1 -t 2 src/woman/clothcheck.py up push click type
for t in 9.45 7.4 6.75 5.0; do ./W -m 3 -t 3 src/common/shot.py woman $t 2560x1440 512 q=still exr; done
