#!/bin/bash
# Everything of the signs again, from nothing: bash src/signs/all.sh          (in /root/worlds; about 6 minutes of work, plus waiting in the line)
# Order matters: colour table -> labels -> things drawn in Blender (parts) -> pictures with type -> ribbons -> check
cd /root/worlds || exit 1
set -e
mkdir -p cache/signs/parts out/signs raw/signs
./W -m 2 -t 4 src/signs/lut.py
./W -m 5 -t 4 src/signs/many.py labels:can:dial:screen p_chip labels:bag p_bag p_top p_soda p_shoe p_phone p_watch &
A=$!
./W -m 5 -t 4 src/signs/many.py p_flame:glow p_coat p_travel p_airline p_ink &
B=$!
wait $A
wait $B
./W -m 3 -t 2 -p src/signs/art_big.py &
A=$!
./W -m 3 -t 2 -p src/signs/art_small.py &
B=$!
./W -m 3 -t 2 -p src/signs/art_ink.py &
C=$!
./W -m 3 -t 2 -p src/signs/art_painted.py &
D=$!
wait $A
wait $B
wait $C
wait $D
# second round: the eight of 12-29
./W -m 2 -t 2 -p src/signs/labels_ads.py
./W -m 3 -t 4 src/signs/many.py p_loop p_smallworld p_goldfish p_snail &
A=$!
./W -m 3 -t 4 src/signs/many.py p_unravel p_dusk p_odd p_sequel &
B=$!
wait $A
wait $B
./W -m 3 -t 3 -p src/signs/art_ads.py
./W -m 3 -t 2 -p src/signs/art_more.py
./W -m 1 -t 1 -p src/signs/ribbons.py
./W -m 1 -t 1 -p src/signs/sheetpy.py check
