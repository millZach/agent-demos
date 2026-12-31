#!/bin/bash
# everything of "people" from nothing: motion capture -> walks -> bodies, cloth, finished people -> cars.   bash src/people/all.sh     about 15 min of machine time
set -e
cd /root/worlds
mkdir -p cache/people/{clips,cloth_in,cloth,A,cars} raw/people out/people dl/people/bvh
# free motion capture of Carnegie Mellon University (mocap.cs.cmu.edu), BVH files; only fetched when they are missing
[ "$(ls dl/people/bvh | wc -l)" -gt 100 ] || { echo "motion capture is missing in dl/people/bvh, see NOTES.md"; exit 1; }
./W -p -m 2 -t 3 src/people/mocap.py                    # walk rings and takes          cache/people/clips
bash src/people/all_people.sh                           # every person of cast.py, cloth  cache/people/A
for x in x01 x02 x03; do ./W -p -m 3 -t 6 src/crowd2/special.py finish $x; done      # child on the shoulders, wheelchair, stroller (wallc)  cache/crowd2/A; reads cache/people/dev/people, keep that folder
./W -p -m 2 -t 3 src/people/carform.py                  # cab, sedan, suv, van, bus     cache/people/cars
STRICT=1 ./W -m 5 -t 4 src/common/shot.py people 0.0 2560x1440 512 q=still exr
STRICT=1 ./W -m 5 -t 4 src/common/shot.py people 1.8 2560x1440 512 q=still exr
