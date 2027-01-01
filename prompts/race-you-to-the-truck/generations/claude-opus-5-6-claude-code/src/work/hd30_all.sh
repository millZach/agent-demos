# hd30_all.sh : rebuild every stored part of both heads (about 40 s)
cd /root/collie/work; V=../cache/venv/bin/python; export OMP_NUM_THREADS=4
for w in woman man; do (../blender/blender -b -P hd30_base.py -- $w > ../dl/hd30/base_$w.log 2>&1; $V hd30_sculpt.py $w; [ -n "$HELM" ] && $V hd30_helm.py $w 1.0; $V hd30_parts.py $w; $V hd30_hair.py $w) > ../dl/hd30/all_$w.log 2>&1 & done; wait; echo ok
