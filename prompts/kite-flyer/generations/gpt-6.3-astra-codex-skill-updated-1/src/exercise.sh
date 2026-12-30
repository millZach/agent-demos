set -e
./blender.sh background build.py qa > work/build.log 2>&1 || { tail -30 work/build.log; exit 1; }
./blender.sh background evaluate.py qa >work/eval_qa.log 2>&1 || { tail -15 work/eval_qa.log; exit 1; }
./blender.sh background ~/.agents/skills/blender-game-assets/scripts/clip_check.py "$PWD/work/qa.glb" 8 Exercise >work/stress.log 2>&1
tail -20 work/stress.log
