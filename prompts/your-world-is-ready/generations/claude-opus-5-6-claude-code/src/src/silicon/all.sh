#!/bin/bash
# everything in cache/silicon from nothing
cd /root/worlds
./W -m 3 -t 2 -p src/silicon/diemap.py
./W -m 1 -t 1 -p src/silicon/tile.py
for k in far mid; do ./W -m 3 -t 1 -p src/silicon/clouds.py field $k; ./W -m 2 -t 1 src/silicon/clouds.py vdb $k; done
./W -m 3 -t 2 src/silicon/tear.py                   # the round clouds under the camera at 28.3 s become shreds
./W -m 3 -t 2 src/silicon/low.py
./W -m 4 -t 2 src/silicon/die.py                    # the rooms' lights for the film
./W -m 3 -t 2 src/silicon/top.py
