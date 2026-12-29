#!/usr/bin/env bash
# usage: tools/verify.sh <tag>   validator, clean Blender re-import and a Godot run of final/gecko.glb; pictures land in renders/<tag>_*.png
cd /path/to/gecko/work; T=$1; cp ../final/gecko.glb godot/; export XDG_DATA_HOME=$PWD/godot/.xdg/data XDG_CONFIG_HOME=$PWD/godot/.xdg/config XDG_CACHE_HOME=$PWD/godot/.xdg/cache
(cd godot && timeout 100 godot --headless --path . --import >import.log 2>&1; timeout 100 xvfb-run -a -s "-screen 0 1280x800x24" godot --path . --rendering-driver opengl3 >run.log 2>&1; grep -E "^anims|^mesh|^done|SCRIPT|Parse" run.log; magick montage shots/g_*.png -tile 4x -geometry 800x500+2+2 ../../renders/${T}_godot.png) &
node gltfcheck/check.js ../final/gecko.glb | grep -vE '^\{' & (cd .. && ./blender.sh background work/12_reimport.py 2>&1 | grep -E "^tris|^bounds|^max|rror"; magick montage renders/g1_*.png -tile 3x -geometry 860x660+2+2 renders/${T}_blender.png) & wait
