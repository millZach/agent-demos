#!/bin/bash
# jumps.sh <film>… : on any machine with ffmpeg. Finds black, repeated and jumping pictures in finished films: the change from picture to picture (YDIF, 480 px) against the middle value of the 12 around it.
one(){ f=$1; n=$(basename $f .mp4); nice -n 19 ffmpeg -v error -threads 2 -i $f -an -vf "scale=480:-2,signalstats,metadata=print:file=/tmp/jump_$n.txt:key=lavfi.signalstats.YDIF" -f null - ; nice -n 19 ffmpeg -v error -threads 2 -i $f -an -vf "scale=480:-2,signalstats,metadata=print:file=/tmp/avg_$n.txt:key=lavfi.signalstats.YAVG" -f null -
python3 - $n <<'P'
import sys,statistics as S
n=sys.argv[1];r=lambda k:[float(l.split('=')[1]) for l in open(f'/tmp/{k}_{n}.txt') if '=' in l and 'lavfi' in l]
d,a=r('jump'),r('avg');o=[]
for i in range(1,len(d)):
    w=d[max(1,i-6):i]+d[i+1:i+7];m=S.median(w)
    if d[i]>2.2*m+.6:o.append(f'{i}({i/60:.2f}s) {d[i]:.1f} against {m:.1f}')
print(f'{n}: {len(d)} pictures, brightness {min(a):.0f} to {max(a):.0f}, darker than 12: {sum(x<12 for x in a)}, exact repeats: {sum(x<.002 for x in d[1:])}, jumps: {len(o)}',*o[:12],sep='\n   ')
P
}
for f in "$@"; do one $f & done; wait; echo JUMPS DONE
