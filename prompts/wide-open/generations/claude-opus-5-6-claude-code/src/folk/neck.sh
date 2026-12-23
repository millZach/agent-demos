#!/bin/bash
# on the farm: folk/neck.sh who_kind ...   the finishing of the skin (tuck.py) on the saved people and their .blend again; no bake, no card, about 15 s each
cd /root/work/wideopen
for x in "$@"; do c=; case $x in *_lift) c=+lumi_held-${x%_lift}; nice bash folk/py tuck.py lumi_held-${x%_lift} 2>&1 | grep -E "out|Error|error";; esac
 nice bash folk/py tuck.py $x 2>&1 | grep -E "out|Error|error"; nice bash folk/bl fasset.py -- $x$c 2>&1 | grep -E "SAVED|Error"; done
