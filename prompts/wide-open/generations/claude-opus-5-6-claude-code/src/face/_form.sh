#!/bin/bash
# the light version again, shapes only; then a preview
cd /root/work/wideopen; OUT_AS=_far py/bin/python face/make.py stranger .9 2048 form 2>&1 | grep -E "grid|saved|rror|line "; OUT_AS=_far timeout 60 py/bin/python face/quick.py stranger front ${1:-M,J,K,N} ${2:-760} ${3:-_n2}
