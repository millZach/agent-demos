#!/bin/bash
cd /root/work/wideopen; while [ $(date -u +%H%M) -lt 0500 ]; do sleep 5; done; grep -n "gpu\|tools/b" src/render.py | head -3; tools/b src/render.py -- eye 3354,3380,3398,3404 --res 1280x720 --spp 32 --out look/face/cup --force 2>&1 | grep -E "rror|PICTURE|memory|done" | cut -c1-200
