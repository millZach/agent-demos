"""worst single-frame jumps in finished frames.  jumps.py <sim.npy> <first> <last> <step> [--sweep a:b --valid n --first n]"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from frames import Frames
a = sys.argv; opt = lambda n, d: type(d)(a[a.index(n) + 1]) if n in a else d
fr = Frames(a[1], valid=opt('--valid', 0), sweep=opt('--sweep', ''), first=opt('--first', 0))
for f in range(int(a[2]), int(a[3]), int(a[4])):
    r = 'f%4d ' % f
    for l in ('skirt', 'petti', 'apron'):
        p, q = fr.verts(l, f), fr.verts(l, f + 1); d = np.linalg.norm(q - p, axis=1) * 6000; i = d.argmax(); r += '%s mean %.1f max %.0f at %s | ' % (l, d.mean(), d[i], p[i].round(2))
    print(r, flush=True)
