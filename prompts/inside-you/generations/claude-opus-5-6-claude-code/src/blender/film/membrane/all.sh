#!/bin/bash
# all.sh: works out everything the scene "membrane" needs, about 3 minutes. surf.py and receptor.py 200 need PYTHONPATH=/root/work/insideyou/spine/pylib
cd /root/work/insideyou/film/membrane; export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 ROOM_FLOOR=40 WHO=insideyou PYTHONPATH=/root/work/insideyou/spine/pylib; P=/root/work/insideyou/.venv/bin/python
[ -f tmp/surf.npz ] || room 4 $P surf.py; [ -f tmp/receptor.npz ] || room 2 $P receptor.py 200
room 2 $P place.py proteins; room 3 $P flow.py; room 4 $P place.py lipids core; room 3 $P crowd.py; room 3 $P place.py rest small pairs; ls -la tmp
