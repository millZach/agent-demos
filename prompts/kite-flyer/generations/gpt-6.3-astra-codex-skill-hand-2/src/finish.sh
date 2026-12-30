#!/bin/bash
set -euo pipefail
cd /path/to/kite
export PYTHONDONTWRITEBYTECODE=1
bash make.sh body animate light batch final | tail -9
python src/verify.py final | tee check/glb.log
./blender.sh background src/probeanim.py >check/poses.log 2>&1
./blender.sh background src/measure.py >check/angles.log 2>&1
./blender.sh window src/view.py >check/window.log 2>&1
tail -7 check/window.log
bash qa.sh final rest hands walk game match detail suite | tail -3
python src/compare.py | tee check/match.log
python src/contact.py
python src/sidebyside.py
python src/colorsQA.py >check/colours.log
bash clip.sh final/kite.glb 36 | tail -14
