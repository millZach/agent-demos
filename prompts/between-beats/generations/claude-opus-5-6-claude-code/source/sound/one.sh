cd /root/work/beats/sound; export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4; P="nice -n 10 ../py/bin/python"
[ -f work/tone_$1.wav ] || $P -c "
import design;design.save(\"tone_F\",design.tone(25))"
$P mix.py $1 && $P check.py $1; echo FINISHED
