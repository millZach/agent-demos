#!/bin/bash
# bash tools/freeze.sh r1      Code and data as they are now, copied to /root/work/beats_r1, so that a long batch does not see what the builders change meanwhile.
# Then: cd /root/work/beats_r1 && py/bin/python tools/batch.py r1 ...     Pictures and logs still go to /root/work/beats/out and logs.
s=/root/work/beats; d=${s}_$1; [ -n "$1" ] && cd $s || exit 2; mkdir -p $d
nice -n 15 rsync -a --delete --exclude=/out --exclude=/look --exclude=/logs --exclude=/ref --exclude=/py --exclude=/test --exclude=/tmp --exclude=/sound --exclude=__pycache__ --exclude='*.blend1' ./ $d/ || exit 3
for x in out look logs py; do ln -sfn $s/$x $d/$x; done
grep -rlI --include='*.py' --include='*.sh' --include='*.osl' --include='*.h' --include=b "$s" $d/src $d/tools $d/person $d/skin $d/blood $d/cell $d/dna $d/atom $d/core | xargs -r sed -i -E "s#$s(/|\"|'| |\$)#$d\1#g"
grep -rhoE --include='*.py' --include='*.sh' --include=b "/root/work/beats[^ \"')]*" $d/src $d/tools/b $d/tools/batch.py | sort | uniq -c; (cd $d && find src tools person skin blood cell dna atom core -name '*.py' -newer $s/tools/freeze.sh | head -3); du -sh $d | tail -1
