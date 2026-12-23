#!/bin/bash
# people/assets.sh sit|late seat ...    only the Blender assets again, two at a time (materials, maps, glow)
cd /root/work/wideopen; export ph=$1; shift; printf '%s\n' "$@" | xargs -P 2 -I{} bash -c 'blender -b --factory-startup -t 2 --python-exit-code 3 -P people/asset.py -- {} $ph 2>&1 | grep -E "SAVED|rror"'
