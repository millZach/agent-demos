#!/bin/bash
# start.sh STEP      on a new farm, in the folder that holds the .wo files (/root/work/_wo): makes the project ready to render
#   first   unpacks A1 (house 1, sky, all code), makes the Python beside Blender and the folders. After this the house and the forest can be drawn.
#   A2|B|C|D  unpacks one more file
#   bakes   the two pictures that must be made there: the worlds in the petals (needs C) and the view in the pupil (needs B)
R=/root/work/wideopen; H=$(cd "$(dirname "$0")" && pwd)
# Blender: `blender` may be a link or a small script of its own
BL=$(dirname "$(readlink -f "$(command -v blender)")"); [ -d "$BL"/[0-9]*/python ] 2>/dev/null || BL=$(dirname "$(ls -d /root/blender-*/blender /opt/blender*/blender /root/share/blender*/blender 2>/dev/null | tail -1)")
BP=$(ls "$BL"/[0-9]*/python/bin/python3* 2>/dev/null | grep -vE "config|m$" | head -1); [ -x "$BP" ] || { echo "Blender's Python not found (BL=$BL)"; exit 4; }
un() { [ -e "$H/$1.wo" ] || { echo "$1.wo is not here"; return 1; }; "$BP" "$H/squeeze.py" unpack "$H/$1.wo" $R 16; }
case "$1" in
first)
  echo "Blender: $BL  its Python: $BP"; mkdir -p $R/{out,look,logs} /root/done/wideopen
  ( { python3 -m venv $R/py || { echo "no venv here, installing it"; rm -rf $R/py; apt-get update -qq; apt-get install -y -qq python3-venv > /dev/null; python3 -m venv $R/py; }; } && $R/py/bin/pip install -q numpy scipy numba pillow opencv-python-headless scikit-image trimesh soundfile opencolorio OpenEXR && echo "Python ready: $($R/py/bin/python -c 'import cv2, numpy, OpenEXR, PyOpenColorIO; print("cv2", cv2.__version__, "numpy", numpy.__version__)')" || echo "PYTHON NOT READY: look above, then start this step again" ) &
  un A1; wait; [ "$BL" = /root/blender-5.2.1-linux-x64 ] || echo "NOTE: Blender lies elsewhere, src/finish.py needs OCIO_FILE=$(ls "$BL"/[0-9]*/datafiles/colormanagement/config.ocio)"; command -v ffmpeg gpu | tr '\n' ' '; echo "FIRST DONE $(date +%H:%M:%S)";;
bakes)
  cd $R; export WHO=wideopen; mkdir -p look/worlds; rm -f tex/worlds/pano0.json; WORLDS_SMALL=1 tools/b worlds/panorama.py > logs/bake_pano.txt 2>&1 & tools=$!
  cd $R; tools/b eye/bake_window.py > logs/bake_window.txt 2>&1 & wait; ls -la --time-style=+%H:%M $R/tex/worlds $R/assets/eye_window*; tail -n 2 $R/logs/bake_pano.txt $R/logs/bake_window.txt; echo "BAKES DONE $(date +%H:%M:%S)";;
*) un "$1"; echo "$1 DONE $(date +%H:%M:%S)";;
esac
