#!/bin/bash
set -eu
cd /path/to/kite
./blender.sh background ~/.agents/skills/blender-game-assets/scripts/clip_check.py "$PWD/${1:-check/proof.glb}" "${2:-24}" > check/clip.log 2>&1
tail -64 check/clip.log
