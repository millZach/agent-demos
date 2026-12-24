#!/bin/bash
# on the machine: rebuilds everything this place needs that is not code. About 10 seconds. The gas itself is built on the card at every start (3 to 8 s) and never stored.
cd "${PLANCK:-.}"; mkdir -p out/cloud look/cloud; tools/b cpu cloud/lut.py 2>&1 | tail -n 2; ls -la out/cloud/agx.png
