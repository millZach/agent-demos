#!/usr/bin/env bash
# Lays the code out the way the film was made: three projects side by side. The village and the ending have changed copies of some common files.
#   bash setup.sh [folder]        default ~/film. Afterwards: export FILM=<folder>
set -eu
here="$(cd "$(dirname "$0")" && pwd)"; FILM="${1:-$HOME/film}"; mkdir -p "$FILM"; FILM="$(cd "$FILM" && pwd)"; M="$FILM/projects/taking-the-day-down"
for p in main:taking-the-day-down village:tdd-village ending:tdd-finale; do from="$here/${p%%:*}" to="$FILM/projects/${p#*:}"
  mkdir -p "$to/src" "$to/tools" "$to/logs" "$to/out/look" "$to/data/pull"; [ "${p%%:*}" = ending ] && mkdir -p "$to/data/fin"
  cp "$here"/main/src/*.py "$to/src/"; cp "$from"/src/*.py "$to/src/"; cp "$from"/tools/* "$to/tools/"; [ -e "$to/tools/run.sh" ] || cp "$here/main/tools/run.sh" "$to/tools/"; chmod +x "$to"/tools/*.sh; done
if [ ! -x "$M/.venv/bin/python" ]; then python3 -m venv "$M/.venv"; "$M/.venv/bin/pip" install -q numpy==2.5.5 scipy==1.18.1 numba==0.68.1 warp-lang==1.20.1 opencv-python-headless==5.1.0.95 OpenEXR==3.5.5 imageio-ffmpeg; fi
for p in tdd-village tdd-finale; do [ -e "$FILM/projects/$p/.venv" ] || ln -s "$M/.venv" "$FILM/projects/$p/.venv"; done
command -v blender > /dev/null || echo "Blender 5.2 is not on the PATH yet."
echo "Ready. Blender's own Python also needs scipy (blender/5.2/python/bin/python3.* -m pip install scipy)."
echo "Now: export FILM=$FILM; cd \$FILM/projects/taking-the-day-down"
