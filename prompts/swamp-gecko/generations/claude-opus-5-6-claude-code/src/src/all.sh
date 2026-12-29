#!/usr/bin/env bash
# full rebuild: shape -> mesh -> uv -> textures -> rig, walk, export
set -e; cd "$(dirname "$0")"; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
nice python3 gecko_mesh.py | grep -E "faces [0-9]+ tris"; ../blender.sh background uv.py 2>&1 | grep -E "UV fill|Error"; nice python3 paint.py ${1:-2048}; python3 tojpg.py; ../blender.sh background build.py 2>&1 | grep -E "Error|error|SAVED|WALK|IK|line" | grep -v HIP; tail -2 ../blender-jobs.log
