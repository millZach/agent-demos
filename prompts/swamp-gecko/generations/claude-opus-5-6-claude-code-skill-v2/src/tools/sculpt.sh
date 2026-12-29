#!/usr/bin/env bash
# usage: tools/sculpt.sh <voxel> <tag> <views,comma> [detail]   builds the sculpt and tiles its clay renders into renders/<tag>.png
cd /path/to/gecko; python3 -c "import sys;sys.path.insert(0,\"work\");import numpy as np,gecko_sdf as G;G.sdf(np.random.rand(500,3)-.5);import detail" || exit 1
./blender.sh background work/01_sculpt.py "$@" 2>&1 | grep -v -E "ALSOFT|HIPEW|^$|Time:|Saved|Blender"
cd renders; magick montage $(echo "$3" | tr ',' '\n' | sed "s/.*/$2_&.png/") -tile 3x -geometry 860x660+2+2 "$2.png"; tail -1 ../blender-jobs.log
