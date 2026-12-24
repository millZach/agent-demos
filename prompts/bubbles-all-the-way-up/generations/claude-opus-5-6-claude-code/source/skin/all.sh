#!/bin/bash
# Makes the one thing the soap film needs that was computed (not in the repository): the film's own colours. 15 seconds, no card.   bash skin/all.sh
cd "$(dirname "$0")/.."; mkdir -p out/skin look/skin; tools/b cpu skin/table.py; ls -la out/skin/mirror.npy
