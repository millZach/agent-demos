#!/bin/bash
# makes everything in cache/wallb (about 3 minutes on a quiet machine), then the six single pictures with their EXR. Run in /root/worlds:
#   bash src/wallb/all.sh        forms only
#   bash src/wallb/all.sh pics   forms and pictures
#   bash src/wallb/all.sh only   pictures only
cd /root/worlds || exit 1
if [ "$1" != only ]; then
  ./W -p -m 2 -t 4 src/wallb/build_giant.py body h=.0075 & ./W -p -m 2 -t 4 src/wallb/build_giant.py hall hh=.0155 & ./W -p -m 2 -t 4 src/wallb/build_giant.py desk h=.010 &
  ./W -p -m 2 -t 4 src/wallb/build_tortoise.py body h=.0062 & ./W -p -m 2 -t 4 src/wallb/build_tortoise.py den h=.0062 hh=.012 &
  ./W -p -m 2 -t 4 src/wallb/build_walrus.py body h=.0072 & ./W -p -m 2 -t 4 src/wallb/build_walrus.py ice h=.0072 hh=.0135 &
  ./W -p -m 2 -t 3 src/wallb/build_dunes.py &
  ./W -p -m 2 -t 4 src/wallb/build_sloth.py & ./W -p -m 2 -t 4 src/wallb/build_pangolin.py h=.007 &
  wait
fi
[ -z "$1" ] && exit
S="q=still:w=1600:s=400:exr"
./W -m 4 -t 4 src/wallb/pics.py giant:$S:name=still_giant sloth:$S:name=still_sloth plant:$S:name=still_plant tortoise:$S:name=still_tortoise walrus:$S:t=20.3:name=still_walrus pangolin:$S:t=20.3:name=still_pangolin
