#!/usr/bin/env bash
# Bakes the volumes for the sea of clouds. Run on Linux from the folder that holds src/ and assets/.
run() { nice "$@"; }
set -e; T=${T:-assets}; ONLY=${1:-all}; [ "$ONLY" = vdb ] && sim() { :; } || sim() { run /tmp/sakura_sea "$@"; }; B=src/parts/sky_bake; R=assets/raw; mkdir -p $R; gcc -O3 -march=native -ffast-math -fopenmp $B/sea.c -o /tmp/sakura_sea -lm; [ -f $R/rock.raw ] || run python3 $B/rock.py $R/rock.raw
PAR="-7000 -7000 -270 700 700 16 20"; sim $R/par $PAR $R/rock.raw
NEAR="-1250 -700 -270 780 780 88 2.5"; sim $R/near $NEAR $R/rock.raw $R/par $PAR
# the odd offsets keep the storage blocks of the two grids from sharing a plane, which shows up as striped patches
MID="-6003.3 -6001.7 -273.4 1200 1200 24 10"; sim $R/mid $MID $R/rock.raw $R/par $PAR
WISP="-150 -76 -26 150 76 27 2"; for i in 1 2 3; do sim $R/wisp$i $WISP =$i; done
run python3 $B/tovdb.py $R/near $T/clouds_near.vdb $NEAR + $R/mid $T/clouds_mid.vdb $MID ; run python3 $B/cards.py $R $T/shreds.npz 
# lighter copies for the film shots: each holds only what its own camera sees, and slightly larger cells close by
NEARF="-1250.7 -700.3 -270.2 610 610 69 3.2"; sim $R/nearf $NEARF $R/rock.raw $R/par $PAR; run python3 $B/seen.py $R/seen
for s in fly_in pagoda finale; do run python3 $B/tovdb.py $R/nearf $T/clouds_near_$s.vdb $NEARF $R/seen_$s.npy; done
for s in fly_in street pagoda finale; do run python3 $B/tovdb.py $R/mid $T/clouds_mid_$s.vdb $MID $R/seen_$s.npy; done; ls -la $T/*.vdb
