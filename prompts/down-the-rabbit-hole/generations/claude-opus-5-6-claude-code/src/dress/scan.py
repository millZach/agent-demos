"""scan.py <sim.npy> <layer> <first> <last> [frames options]: which finished points jump more than 25 cm/s between two film frames"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from frames import Frames
a = sys.argv; opt = lambda n, d: type(d)(a[a.index(n) + 1]) if n in a else d
fr = Frames(a[1], valid=opt('--valid', 0), sweep=opt('--sweep', ''), first=opt('--first', 0)); l = a[2]; q = None; part = np.concatenate([np.full(p.nu * p.nv, i) for i, p in enumerate(fr.patches[l])]); off = np.cumsum([0] + [p.nu * p.nv for p in fr.patches[l]])
for f in range(int(a[3]), int(a[4])):
    v = fr.verts(l, f)
    if q is not None:
        d = np.linalg.norm(v - q, axis=1) * 6000; b = np.where(d > opt('--lim', 25.))[0]
        if len(b): i = b[d[b].argmax()]; p = fr.patches[l][part[i]]; j = i - off[part[i]]; print('f%d n=%d max %.0f part %d row %d/%d col %d/%d at %s' % (f - 1, len(b), d.max(), part[i], j // p.nu, p.nv, j % p.nu, p.nu, v[i].round(3)), flush=True)
    q = v
print('scanned', a[3], a[4])
