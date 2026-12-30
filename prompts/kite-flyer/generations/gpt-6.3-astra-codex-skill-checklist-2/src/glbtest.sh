set -eu
python build.py
./blender.sh background scene.py save export batch > xl 2>&1
./blender.sh background scene.py load qa parts > ql 2>&1
python sheets.py
python color.py
./blender.sh background ~/.agents/skills/blender-game-assets/scripts/clip_check.py "$PWD/final/kite.glb" 48 > finalcheck 2>&1
tail -12 xl
tail -6 ql
tail -13 finalcheck
