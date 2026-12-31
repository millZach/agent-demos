#!/bin/bash
# everything `cosmos` needs, from an empty cache (about 3 minutes, processor only), then the two stills
cd /root/worlds
./W -m 2 -t 3 src/cosmos/universe.py sim pull=.25 field=.03 || exit 1
./W -m 1 -t 2 src/cosmos/vdb.py
./W -p -m 1 -t 2 src/cosmos/tex.py arms
./W -p -m 1 -t 1 src/cosmos/tex.py die
./W -m 1 -t 2 src/cosmos/top.py            # needs cache/silicon/big_top_*.exr
[ "$1" = data ] && exit
bash src/cosmos/stills.sh
