#!/bin/bash
# everything of `pixel` again: data (about 2 minutes of work plus waiting in line), then the three stills. all.sh data = only the data
cd /root/worlds || exit 1
D=cache/pixel
mkdir -p $D out/pixel raw/pixel
[ -f $D/agx.npy ] || ./W -m 1 -t 2 src/pixel/lut.py
./W -p -m 1 -t 2 src/pixel/maps.py
./W -p -m 3 -t 2 src/pixel/earth.py globe 400 && cp $D/globe_400.npy $D/globe_keep.npy
./W -p -m 3 -t 2 src/pixel/earth.py near 2400
./W -p -m 2 -t 1 src/pixel/sign.py
[ "$1" = data ] && exit
./W -m 2 -t 3 src/common/shot.py pixel 36.6 2560x1440 512 q=still exr name=earth_36.60
./W -m 2 -t 3 src/common/shot.py pixel 33.95 2560x1440 512 q=still exr name=cup_33.95
./W -m 2 -t 3 src/common/shot.py pixel 34.75 2560x1440 384 q=still exr name=rows_34.75
