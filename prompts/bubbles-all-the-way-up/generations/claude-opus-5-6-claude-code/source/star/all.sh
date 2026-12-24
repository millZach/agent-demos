#!/bin/bash
# Everything of `star` that is computed once: the torn skins of the sun's bubble (about 10 s, 60 MB in out/star/kept). Without it place.py computes them itself.      bash star/all.sh
cd "${PLANCK:-.}"; mkdir -p out/star; PYTHONPATH=src:star py/bin/python star/skin.py
