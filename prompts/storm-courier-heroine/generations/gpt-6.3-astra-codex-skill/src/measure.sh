#!/bin/bash
set -e
./blender.sh background blender_build.py ink rig sample "$@" > tests/measure.log 2>&1 || { tail tests/measure.log; exit 2; }
grep -E 'Stride|intersections|Total triangles|error|Reach' tests/measure.log|grep -v 'Collisions \[0, 0, 0, 0, 0\]'
