#!/usr/bin/env bash
# rebuild mesh, uv, textures and render: ./run_look.sh <res> <views> [samples]
cd "$(dirname "$0")"; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
nice python3 gecko_mesh.py | grep -E "verts [0-9]+ faces" && ../blender.sh background uv.py 2>&1 | grep -E "UV fill|Error" && nice python3 paint.py $1 && ../blender.sh background look_tex.py $2 ${3:-20} 2>&1 | grep -iE "error|trace" | grep -v HIP
tail -2 ../blender-jobs.log
