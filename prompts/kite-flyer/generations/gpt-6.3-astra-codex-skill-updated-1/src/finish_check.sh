set -e -o pipefail
export TMPDIR="$PWD/work/tmp" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
./blender.sh background batch.py build eval clip dense beauty more verify > work/result.log 2>&1 || { tail -35 work/result.log; exit 4; }
grep -A7 'MOVING, "Walk"' work/result.log
python verify.py | tee work/report.log
python review.py walk hands turnaround
python compare.py >work/colour
