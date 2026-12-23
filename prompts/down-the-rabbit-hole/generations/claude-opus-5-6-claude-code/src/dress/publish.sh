#!/bin/bash
# publish.sh <sim> <name> <frames> [build args]   Alembic from the baked frames, then the blend that loads them
cd /root/work/alice; s=$1; n=$2; f=$3; shift 3
until [ -f cache/dress/${n}_petti.pc2 ] && [ -f cache/dress/${n}_skirt.pc2 ] && [ -f cache/dress/${n}_apron.pc2 ]; do sleep 2; done; sleep 1
bash src/dress/solo.sh bin/bl src/dress/build.py cache/dress/sim_$s.npy --name $n --frames $f "$@" > logs/dress_pub_$n.log 2>&1
grep -E "CACHE|BUILD|rror|path" logs/dress_pub_$n.log; ls -la cache/dress/${n}_*.abc
