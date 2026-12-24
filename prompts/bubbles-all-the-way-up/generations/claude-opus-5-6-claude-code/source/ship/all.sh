#!/bin/bash
# Builds assets/ship.blend from nothing (about 25 s, processor only). hull/all.sh builds the piece of hull and the window that belong to it.
# Run:  bash ship/all.sh
set -e; cd "$(dirname "$0")/.."
tools/b cpu ship/build.py
