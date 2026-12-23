#!/bin/bash
# did the look change against the preview (out/rough2/space, 1280x720, 32 samples)? One run, single frames from all stretches.   bash space/proof2.sh "FRAMES"
cd /root/work/wideopen; export WHO=wideopen; F="$1"; tools/b src/render.py -- space $(echo $F | tr ' ' ,) --film --out look/space/against --res 1280x720 --spp 32 --force > logs/alone/against.log 2>&1
py/bin/python space/alone_look.py look/space/against.jpg look/space/against out/rough2/space $F
