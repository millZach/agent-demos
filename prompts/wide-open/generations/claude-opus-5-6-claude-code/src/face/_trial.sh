#!/bin/bash
# trial of both versions under the name ..._t, nothing in the film changes.   _trial.sh far|near|maps
cd /root/work/wideopen; export FACE_TRY=${FACE_TRY:-_u}
case $1 in
 maps) py/bin/python face/make.py stranger .5 4096 maps 2>&1 | grep -E "maps|rror|line ";;
 far) OUT_AS=_far py/bin/python face/make.py stranger .9 2048 form 2>&1 | grep -E "saved|rror|line "; CUDA_VISIBLE_DEVICES= blender -b --factory-startup -t 4 --python-exit-code 3 -P face/build.py -- stranger far 2>&1 | grep -E "points|rror|line |saved";;
 near) py/bin/python face/make.py stranger .5 2048 form 2>&1 | grep -E "saved|rror|line "; CUDA_VISIBLE_DEVICES= blender -b --factory-startup -t 4 --python-exit-code 3 -P face/build.py -- stranger 2>&1 | grep -E "points|rror|line |saved";;
esac; date
