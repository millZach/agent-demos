cd /root/work/beats/sound; P="nice -n 10 ../py/bin/python"; export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
[ "$1" = d ] && { timeout 280 $P design.py > work/design.log 2>&1 || tail -3 work/design.log; shift; }
for k in ${@:-A B C}; do (timeout 280 $P mix.py $k ${STEMS:-nostems} && timeout 280 $P check.py $k) & done; wait; timeout 280 $P -c "import check;check.mix('design')"; date; echo FINISHED
