#!/bin/bash
# Builds assets/hands.blend from tex/ and grips.json. Needs no graphics card: 4 processor threads, about 10 s.
cd /root/work/wideopen && nice blender -b --factory-startup -t 4 --python-exit-code 3 -P hands/assets.py 2>&1 | grep -E "Error|missing|line [0-9]|POINTS|SAVED"
