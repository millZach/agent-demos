#!/bin/bash
# rd30_cut.sh: both people, both garments: fields, then quads (four small jobs side by side)
cd /root/collie/work; export OMP_NUM_THREADS=2; P=../dl/rd30/venv/bin/python
one() { timeout 60 $P rd30_garm.py $1 $2 2>&1 | tail -2; timeout 170 ../blender/blender -b -P rd30_quad.py -- $1 $2 $3 2>&1 | grep -v "INFO\|^Blender\|^$\|Extens" | tail -4; }
one woman jacket .0078 & one man jacket .0086 & one woman shorts .0080 & one man shorts .0088 & wait; $P rd30_gv.py > /dev/null; echo DONE; date
