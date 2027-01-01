# hd30_fresh.sh : bring my stored parts up to date; does nothing when all is. Run before a final render.
#  1. lib/fc30_<who>.npz newer than my glasses, straps and hair built on that face -> build them again (15 s)      2. ride, body or her jacket newer than the ponytail -> swing it again (40 s). Processor only.
cd /root/collie/work; V=../cache/venv/bin/python; export OMP_NUM_THREADS=4
for w in woman man; do F=../lib/fc30_$w.npz; [ -f $F ] || continue; O=../lib/hd30_${w}_hairf.npz; if [ ! -f $O ] || [ $F -nt $O ] || [ hd30_parts.py -nt $O ] || [ hd30_hair.py -nt $O ]; then echo "building on the face of fc30: $w"; (FC=1 $V hd30_parts.py $w && FC=1 $V hd30_hair.py $w) > ../dl/hd30/f_$w.log 2>&1 & fi; done; wait
O=../lib/hd30_woman_pony.npz; N=""
for f in ride.py rd30_kin.py rd30.py ../lib/rd30_woman.npz ../lib/rd30_cloth_woman_jacket.npy; do [ $f -nt $O ] && N="$N $f"; done
[ -z "$N" ] && { echo "ponytail is up to date"; exit 0; }
echo "newer than the ponytail:$N"; ../blender/blender -b -P hd30_ponycol.py 2>&1 | grep "JACKET\|Error"; $V hd30_pony.py | grep "done\|jump"; $V hd30_ponyjk.py
