#!/bin/bash
# bash prepare.sh      once, after the folder has been put in its place: makes Python ready, paints the maps for the drums, shapes the frozen spray and the foam. Everything else is built and kept when it is first needed.
# The light of the deep rows (assets/well/smear.npz) comes with this folder, as the film used it. Without that file it is measured again, about a quarter of an hour
cd /root/work/lastminute || exit 2; say() { echo "PREPARE $(date +%H:%M:%S) $*"; }
say "$(blender --version | head -1), made with 5.2.1"
[ -x py/bin/python ] || python3 -m venv py; py/bin/pip -q install numpy scipy opencv-python-headless pillow OpenEXR soundfile
chmod +x tools/b; mkdir -p assets/drum assets/well look/drum out/lead out/look out/check sound/out
py/bin/python drum/paint.py & py/bin/python drum/paint26.py & py/bin/python drum/marks.py & blender -b --factory-startup -P roof/sculpt.py > out/sculpt.log 2>&1 & blender -b --factory-startup -P roof/froth.py > out/froth.log 2>&1 & wait
[ -s assets/well/smear.npz ] || tools/b light well/bake.py > out/bake.log 2>&1
for f in assets/drum/cap_a.png assets/drum/life_a.png assets/drum/marks.png assets/roof_spray.npz assets/roof_froth.npz assets/well/smear.npz; do [ -s $f ] && say "ready: $f" || say "MISSING: $f"; done
