#!/bin/bash
# prepare.sh <folder> [CARDS=all|old] : the last step before a preview or a final with changed worlds: real cards of all ten worlds, extra globes, strict frozen copy in <folder>/snap
# CARDS=old draws only cards older than their world. Ends with an error if a world, picture or card is missing.
cd /root/work/christmas/film; D=$1; mkdir -p $D/log; [ -f $D/snap/film/film.py ] && { echo "frozen copy is there already: $D/snap"; exit 0; }
need=""; for w in ice harbour ginger desert train balloon lagoon workshop carousel moon; do [ -f ../w_$w/world.blend ] || { echo "MISSING w_$w/world.blend"; exit 1; }; [ "${CARDS:-all}" = old ] && [ cards/$w.exr -nt ../w_$w/world.blend ] && [ cards/$w.exr -nt ../common/kit.py ] || need="$need $w"; done; echo "cards:$need"; touch $D/begin
i=0; for w in $need; do WHO=christmas gpu blender -b --factory-startup -t 12 --python-exit-code 3 -P worldcards.py -- --world $w > $D/log/card_$w.txt 2>&1 < /dev/null & sleep 3; i=$((i+1)); [ $((i%5)) = 0 ] && wait; done; wait
for w in $need; do [ cards/$w.exr -nt $D/begin ] || { echo "CARD NOT DRAWN: $w, see $D/log/card_$w.txt"; exit 1; }; done
if [ extras.blend -ot ../tree/tree.blend ] || [ extras.blend -ot ../tree/bulbs.npz ] || [ extras.blend -ot ../common/law_new.py ]; then WHO=christmas room 3 blender -b --factory-startup --python-exit-code 3 -P extras.py > $D/log/extras.txt 2>&1 || { echo "extras.py failed"; exit 1; }; echo "extra globes rebuilt"; fi
WHO=christmas room 5 blender -b --factory-startup --python-exit-code 3 -P snapshot.py -- --strict --to $D/snap > $D/log/snapshot.txt 2>&1; [ -f $D/snap/film/film.py ] || { grep -a -A20 "NOT MADE\|rror" $D/log/snapshot.txt; exit 1; }; grep -a "^SNAPSHOT" $D/log/snapshot.txt
