#!/bin/bash
# finishloop.sh [jobs]      on the farm: turns raw pictures of the final into finished ones while they arrive (src/finish.py skips what is done and does again what was rendered again). Ends by itself when every picture is there and nothing new came.
cd /root/work/wideopen || exit 2; J=${1:-4}; export WHO=wideopen OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1; LAST=$(PYTHONPATH=src python3 -c 'import film; print(film.LAST)'); mkdir -p out/final_done
while :; do
  r=$(nice -n 12 py/bin/python src/finish.py 0-$LAST --raw out/final --out out/final_done --jobs $J | tail -1 | grep -oE "finished [0-9]+"); n=$(ls out/final_done | grep -cE "^[0-9]{4}\.png$")
  echo "$(date +%H:%M:%S) $n of $((LAST + 1)) finished pictures"; [ $n -gt $LAST ] && [ -e logs/final_all_there ] && break; sleep 45
done; echo "FINISHED ALL"
