#!/bin/bash
# shots.sh name "args" [name "args"...]   renders one after another
cd /root/work/alice
while [ $# -gt 0 ]; do ${BL:-bin/bl} src/lamps/dark.py out/lamps/$1.png $2 2>&1 | grep -E "rror|WROTE"; shift 2; done
