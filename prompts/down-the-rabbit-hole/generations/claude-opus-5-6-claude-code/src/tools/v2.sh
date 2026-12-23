#!/bin/bash
# v2.sh : out/film/v2 and v2_g hold the newest valid version of every frame (hard links, no copies). OLD = frames of the first render that no longer count
cd /root/work/alice/out/film; mkdir -p v2 v2_g
python3 - <<'P'
import os, glob
def spec(t):
    s = set()
    for q in t.split(','): a, _, b = q.partition('-'); s |= set(range(int(a), int(b or a) + 1))
    return s
OLD = spec('61-137,217-271,276-324,378-400,640-668,692-1404,1710-1770,1980-2012,2046-2130'); n = 0
for src, bad in (('final', OLD), ('redo', spec('692-1320')), ('redo2', spec('692-1320')), ('redo_fade', spec('692-1320,1710-1770')), ('v2b', set()), ('v2c', set())):
    for suf, ext in (('', 'exr'),):      # the pictures of the first rounds are linked already; what is new is graded straight into v2_g
        for p in glob.glob(f'{src}{suf}/0*.{ext}'):
            b = os.path.basename(p)
            if len(b) != 9 or int(b[:5]) in bad or os.path.getsize(p) < 1000: continue
            q = f'v2{suf}/{b}'
            if os.path.exists(q): continue
            os.link(p, q); n += 1
print('linked', n, 'v2', len(glob.glob('v2/0*.exr')), 'v2_g', len(glob.glob('v2_g/0*.png')))
P
