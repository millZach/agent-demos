#!/usr/bin/env bash
# Headless Blender on one script, waiting its turn. usage: bash tools/bl.sh blender/<script>.py [args...]
cd "$(dirname "$0")/.."
s=$1; shift
bash tools/one-at-a-time.sh "/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup --python-exit-code 1 --python "$s" -- "$@"
