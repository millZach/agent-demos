#!/bin/bash
# every person: body and things, cloth on the card, then the finished frames.  bash src/people/all_people.sh [ids...]
cd /root/worlds; S=${PEOPLE_SRC:-src/people}; L=${PEOPLE_LOG:-/tmp/people}          # PEOPLE_SRC = a test copy of this folder
ids="$@"; [ -z "$ids" ] && ids=$(python3 -c "
import sys; sys.path[:0]=['$S/..','src']
from people import cast; print(*[c['id'] for c in cast.CAST])")
set -- $ids; n=3; [ $# -lt 6 ] && n=1
part() { local k=$1; shift; local i=0; for x in "$@"; do [ $((i % n)) = $k ] && echo -n "$x "; i=$((i+1)); done; }
for k in $(seq 0 $((n-1))); do ./W -p -m 1 -t 2 $S/person.py $(part $k $ids) plain > ${L}_a$k.log 2>&1 & done; wait
./W -p -m 5 -t 2 $S/drape.py $ids 2>&1 | tail -20
for k in $(seq 0 $((n-1))); do ./W -p -m 1 -t 2 $S/person.py $(part $k $ids) > ${L}_b$k.log 2>&1 & done; wait
grep -hE "FAILED|Error|BAD" ${L}_[ab]?.log; grep -h points ${L}_b?.log | wc -l
