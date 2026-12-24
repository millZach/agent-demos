#!/bin/bash
# Finished pictures of the galaxy, for tools/night.py.   bash tools/final/galaxy.sh <galaxy|galaxy_back|galaxy_front> <from s> <to s> <fps> <WxH> <folder of the film, from the project's root>
cd "${PLANCK:-.}"; l=all; case $1 in *_back) l=back;; *_front) l=front;; esac
galaxy/g galaxy/draw.py $2 $3 fps=$4 size=$5 spp=${SPP:-8} layer=$l out=$6/$1
