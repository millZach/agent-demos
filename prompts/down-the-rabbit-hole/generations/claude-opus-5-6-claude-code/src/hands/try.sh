#!/bin/bash
# try.sh "views" [spp] [clips] [extra shot args]   build a trial file and render it, never touching assets
cd /root/work/alice; T=6 bin/bl src/hands/build.py --clips ${3:-take_jar,rest,test} --out cache/hands/n0.blend 2>&1 | grep -E 'rror:|saved'
T=6 bin/blg src/hands/shot.py out/hands --file cache/hands/n0.blend --light lamp --at .35,-.15,.35 --watt 14 --ev .7 --res 1000x800 --spp ${2:-16} --views "$1" $4 2>&1 | grep -E 'rror:|SHOT'; date
