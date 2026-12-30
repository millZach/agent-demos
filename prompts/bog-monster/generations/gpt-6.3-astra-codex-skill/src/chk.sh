set -e
export OPENBLAS_NUM_THREADS=1
python saveform.py
bash run final qa
cp diagview.py views.py
bash run reimport views fast
./blender.sh background inspectmotion.py >health5.log 2>&1 
cat health5.log|cut -c1-79
