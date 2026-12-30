set -e
export TMPDIR="$PWD/work/tmp" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
python model.py trim
./blender.sh background batch.py build eval qa clip dense beauty more verify > work/final.log 2>&1 || { tail -35 work/final.log; exit 4; }
grep -A7 'MOVING, "Walk"' work/final.log
python verify.py | tee work/report.log
python review.py walk hands turnaround
python compare.py > work/colour
