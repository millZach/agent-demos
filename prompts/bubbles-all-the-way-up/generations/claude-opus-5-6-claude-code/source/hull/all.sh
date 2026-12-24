#!/bin/bash
# Builds assets/window.blend and assets/hull.blend from nothing (about 40 s, processor only, one Blender at a time).
# Run:  bash hull/all.sh
set -e; cd "$(dirname "$0")/.."
py/bin/python hull/tex.py; tools/b cpu hull/window.py; tools/b cpu hull/hull.py
