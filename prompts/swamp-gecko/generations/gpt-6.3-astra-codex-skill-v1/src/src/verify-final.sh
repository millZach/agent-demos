#!/bin/bash
set -e
./blender.sh background src/deliver.py >build/deliver4.log 2>&1
./blender.sh background src/playblast.py >build/loop.log 2>&1
# Video encoded separately
./blender.sh background src/proof.py blend >build/finalblend.log 2>&1
./blender.sh background src/proof.py glb >build/finalglb.log 2>&1
python src/verify.py >build/final.log 2>&1
cat build/final.log
