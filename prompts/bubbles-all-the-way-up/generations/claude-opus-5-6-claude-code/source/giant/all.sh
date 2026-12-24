#!/bin/bash
# The giant planet from nothing: weather, close-ups, all maps. One card, every job under 8 GB of it.
#   tools/bg.sh giant_all 'bash giant/all.sh'                       everything, about 10 minutes and the waiting for places (log: out/log/giant_all.log, ends with DONE)
#   tools/bg.sh giant_all 'bash giant/all.sh around near place'     only these steps, about 3 minutes
#   ... place tidy: put in place what lies ready in out/giant/try and delete my old tries
# The globe in out/giant is accepted: the steps globe, old and maps leave it alone when it is there (FORCE=1 makes it again; it will be a very similar weather, not the same one).
cd "${PLANCK:-.}"; export WHO=planck PYTHONPATH=lib; O=out/giant; T=$O/try; steps=" ${*:-globe old maps storm around near place} "; set -o pipefail
q() { grep --line-buffered -v Warning; }; has() { [[ $steps == *" $1 "* ]]; }; stop() { echo "STOPPED: $1"; exit 1; }; py() { gpu py/bin/python "$@" 2>&1 | q; }
new() { [ -n "$FORCE" ] || [ ! -e "$1" ] || { echo "$1 is there and accepted: left alone"; return 1; }; }
# 1. the weather of the whole globe and of the two poles, 2.5 minutes -> run_n, run_n_caps
has globe && new $O/run_n/about.json && { bash giant/go.sh n stages=2048:2.6,4096:1.4,8192:.6 save=.26; [ -s $O/run_n/then.npy ] || stop globe; }
# 2. the close-ups that are laid into the accepted globe, 1 minute; the scripts are those of 16:15 -> run_q_w1, run_q_w2
has old && new $O/all.png && { py giant/as_of_1615/near.py run=n name=q n1=2048 n2=4096 || stop old; rm -f $O/run_q_w1/then.*; }
# 3. the globe, 1 minute -> all.png, all_1..5, height_all, height_1..3, wind.png, wind.json
has maps && new $O/all.png && { py giant/as_of_1615/maps.py run=n near=q only=globe,wind || stop maps; }
# 4. the storm with its calm arms, 2 minutes -> run_a1_w1, run_a1_w2
has storm && new $O/run_a1_w2/about.json && { py giant/near.py run=n name=a1 n1=4096 n2=4096 a1=.055 a2=.08 t1=.22 t2=.10 || stop storm; rm -f $O/run_a1_w1/then.*; }
# 5. everything round the storm, 1.5 minutes -> run_i_o1, run_i_w0
has around && { py giant/round.py run=n name=i part=o1 & p=$!; py giant/round.py run=n name=i part=w0 || stop "around w0"; wait $p || stop "around o1"; }
# 6. the close-ups, 1 minute -> out/giant/try/: w0, w1, w2 and their heights. Nothing in place is touched
has near && { py giant/maps.py run=n near=a1 round=i only=near into=$T || stop near; nice py/bin/python giant/fade.py $T; }
# 7. into place, heights first, each in one step; the originals stay in try/ until tidy (film tests may still read them)
has place && { for f in height_w0 height_w1 height_w2 w0 w1 w2; do [ -s $T/$f.png ] || stop "place: $f is missing"; done; for f in height_w0 height_w1 height_w2 w0 w1 w2; do cp $T/$f.png $O/new_$f.png && mv $O/new_$f.png $O/$f.png || stop "place: $f"; done; nice py/bin/python giant/fit.py; }
# 8. only when asked for: my old tries, and what is no longer needed once the maps are in place
has tidy && rm -rf $O/run_{e3,g,h,h1,h2,i1}_{o1,w0} $O/run_q_w1 $O/run_q_w2 $T /tmp/giant_root_*
ls -la $O/*.png | awk '{print $5, $9}'; du -sm $O
