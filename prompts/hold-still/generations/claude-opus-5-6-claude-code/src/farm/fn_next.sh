#!/bin/bash
# fn_next.sh "<GO of the new stretches>" "<GO of everything allowed>"  (farm, in lead/): puts the even pictures of new stretches at the end of the running list; when all programs have emptied it, fn_all.sh goes on with everything allowed (what was missed, then the odd pictures)
cd /root/work/holdstill/lead; . ./fn.env; for p in $(pgrep -f "^bash fn_all.sh"); do kill $p; done
exec 9> fn.lock; flock 9; cp fn.txt fn_old.txt; GO=$1 ../py/bin/python fn_list.py 0 90 | head -1; cat fn.txt fn_old.txt > fn_new.txt; mv fn_new.txt fn.txt; flock -u 9; exec 9>&-; cat fn.txt
(GO=$2 setsid nohup bash -c 'while [ -s fn.txt ] || pgrep -f "^bash fn_lane.sh" > /dev/null; do sleep 5; done; exec bash fn_all.sh 3' >> logs/fn_all.log 2>&1 < /dev/null &)
