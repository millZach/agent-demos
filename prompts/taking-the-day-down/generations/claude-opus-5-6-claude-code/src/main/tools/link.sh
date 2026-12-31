#!/usr/bin/env bash
# The village and the ending read the same land, rock, trees and silk as the rest: links to everything in data/ of the main project and to its movements. Run it again after every step that makes new data.
: "${FILM:?run setup.sh first, then: export FILM=<its folder>}"; M=$FILM/projects/taking-the-day-down
for p in tdd-village tdd-finale; do for f in "$M"/data/*; do b=$(basename "$f"); case $b in pull|fin|film_*|\*) continue;; esac; [ -e "$FILM/projects/$p/data/$b" ] || ln -sfn "$f" "$FILM/projects/$p/data/$b"; done; done
for f in "$M"/data/pull/*; do b=$(basename "$f"); [ "$b" = "*" ] && continue; [ -e "$FILM/projects/tdd-village/data/pull/$b" ] || ln -sfn "$f" "$FILM/projects/tdd-village/data/pull/$b"; done
echo "$(find "$FILM"/projects/tdd-village/data "$FILM"/projects/tdd-finale/data -type l | wc -l) links"
