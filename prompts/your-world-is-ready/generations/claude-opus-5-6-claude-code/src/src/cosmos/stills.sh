#!/bin/bash
# the two pictures at final quality: out/cosmos/still_*.jpg, raw/cosmos/still_*.exr
cd /root/worlds
./W -m 2 -t 3 src/common/shot.py cosmos 31.15 2560x1440 1024 q=still exr name=still_wafer2
./W -m 2 -t 3 src/common/shot.py cosmos 32.95 2560x1440 512 q=still exr name=still_block2
