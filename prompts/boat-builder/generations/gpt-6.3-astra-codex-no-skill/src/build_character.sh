#!/bin/bash
# Rebuild the working file and export from the original reference and source scripts.
set -eu
cd /path/to/build
source environment
python3 gait.py
python3 build.py
./blender.sh background ambient.py
python3 bake.py
./blender.sh background studio.py export analyze fingers
python3 verify.py

