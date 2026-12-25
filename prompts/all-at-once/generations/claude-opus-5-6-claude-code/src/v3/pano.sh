#!/bin/bash
# bash v3/pano.sh state...: panoramas of our own forest, one after the other in two rows
cd "$(dirname "$0")/.."; mkdir -p v3/pano; one() { STATE=$1 blender -b --factory-startup -t 8 --python-exit-code 3 -P v4/forest.py -- --shot pano --res ${RES:-2048x1024} --spp ${SPP:-64} --out v3/pano/$1.exr > v3/pano/$1.log 2>&1; echo "$1: exit $?"; }
export -f one; printf "%s\n" "$@" | xargs -P 2 -I{} bash -c "one {}"; echo end
