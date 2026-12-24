#!/bin/bash
# Finished pictures of the cloud, for tools/night.py.   bash tools/final/cloud.sh <cloud|cloud_back|cloud_front> <from s> <to s> <fps> <WxH> <folder of the film, from the project's root>
cd "${PLANCK:-.}"; l=all; case $1 in *_back) l=back;; *_front) l=front;; esac
cloud/g cloud/draw.py $2 $3 fps=$4 size=$5 spp=${SPP:-24} N=256 layer=$l out=$6/cloud
