#!/bin/bash
# chain.sh : takes the good starts of round 11 on through rounds 12 and 13 (three jobs of 1 GB each time)
cd /root/work/ball/lead; L=../tmp/s; P=/root/tools/py/bin/python
fin(){ until [ $(cat $L/$1_[123].log 2>/dev/null | grep -c "^round") = 3 ]; do sleep 2; done; sleep 1; }
best(){ $P - $1 $2 <<'PY'
import re, sys
q = []
for k in '123':
    s = [float(m) for m in re.findall(r'score\s+([\d.]+)', open(f'../tmp/s/{sys.argv[1]}_{k}.log').read())]; q += list(zip(s, open(f'{sys.argv[1]}_{k}.txt').read().split('\n')))
q.sort(); q = [x for x in q if x[1].strip()][:int(sys.argv[2])]; print([round(a, 2) for a, _ in q])
for k in range(3): open(f'/tmp/ball_{sys.argv[1]}_{k + 1}', 'w').write('\n'.join(l for _, l in q[k::3]) + '\n')
PY
}
fin n11; best n11 12; for k in 1 2 3; do env RG12=5.3,6.09 DR=1.5,4.5 TR=-.16,0 MR=25,70 PER=3 J=10 SEED=30$k OUT=n12_$k.txt bash r1.sh n12_$k $P beam2.py 12 14 8 /tmp/ball_n11_$k; done
fin n12; best n12 12; for k in 1 2 3; do env RG13=3.9,6.0 DR=0,4 TR=0,0 MR=30,80 PER=4 J=10 SEED=40$k OUT=n13_$k.txt bash r1.sh n13_$k $P beam2.py 13 14 8 /tmp/ball_n12_$k; done; fin n13; best n13 12; echo "CHAIN DONE $(date -u +%T)"
