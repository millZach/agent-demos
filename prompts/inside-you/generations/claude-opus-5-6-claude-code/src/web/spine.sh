#!/bin/bash
# spine.sh: after crease.sh, carve the organelles out of the cell fluid and pack for the page
cd /root/work/insideyou/web; RAW=1 node pack.mjs ../tmp/spine.crease.glb ../tmp/spine.clean.glb && PYTHONPATH=../spine/pylib OMP_NUM_THREADS=8 WHO=insideyou room 3 ../.venv/bin/python hollow.py ../tmp/spine.clean.glb ../tmp/spine.hollow.glb && node pack.mjs ../tmp/spine.hollow.glb dist/parts/spine/spine.glb; node closed.mjs dist/parts/spine/spine.glb; ls -la dist/parts/spine/spine.glb
