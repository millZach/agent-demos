#!/bin/bash
# _cup.sh try|film frames tag [spp] [width]
cd /root/work/wideopen; CUP=$1 tools/b light face/cupeye.py -- $2 $3 ${4:-24} ${5:-1280} 2>&1 | grep -vE "HIP|^$" | tail -n 30 | cut -c1-220
