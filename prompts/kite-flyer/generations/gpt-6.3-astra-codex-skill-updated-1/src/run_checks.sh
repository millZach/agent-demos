set -e
OPENBLAS_NUM_THREADS=1 python model.py trim
./blender.sh background batch.py build eval clip qa beauty more > work/test3.log 2>&1 || { tail -20 work/test3.log; exit 3; }
grep -E -A5 '(MOVING, "Walk"|MOVING, "Exercise"|EXPORTED final|Checked Walk)' work/test3.log
python review.py walk hands turnaround
python compare.py >work/colour
./blender.sh window window.py >work/window.log 2>&1 || { tail -25 work/window.log; exit 4; }
tail -7 work/window.log
