#!/bin/bash
set -e
export TMPDIR="$PWD/work/tmp"
./blender.sh background build.py driver export blend final >work/lastbuild 2>&1
python audit.py final/kite.glb >work/laststats
./blender.sh background verify.py final/kite.glb measure screens >work/lastverify 2>&1
python compare.py >work/lastcolors
./blender.sh background quality.py final/kite.blend >work/lastquality 2>&1
./blender.sh background verify.py final/kite.blend measure >work/lastnative 2>&1
./blender.sh background ~/.agents/skills/blender-game-assets/scripts/clip_check.py final/kite.glb 72 >work/lastclip 2>&1
tail -8 work/lastclip
