set -e
TMPDIR="$PWD/work/tmp" ./blender.sh background verify_blend.py > work/verify_blend.log 2>&1
tail -8 work/verify_blend.log
python verify.py
