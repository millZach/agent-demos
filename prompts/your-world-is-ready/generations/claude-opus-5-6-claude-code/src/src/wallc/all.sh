#!/bin/bash
# everything of wallc from nothing: data first (about a minute), then the five stills
cd /root/worlds
for x in mole snail mushrooms hermit stick; do ./W -p -m 1 -t 4 src/wallc/${x}_build.py || exit 1; done
for x in mole snail mushrooms hermit stick; do ./W -m 3 -t 3 src/wallc/show.py $x:1600:512:q=still:exr:name=still || exit 1; done
