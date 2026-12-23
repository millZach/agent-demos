"""plain Python: writes cache/dress/<name>_<layer>.pc2.   bake.py <sim.npy> <name> <frames> [--sweep a:b] [--first n] [--valid n]
With --sweep only one loop is computed and then repeated."""
import sys, os, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import common as C; from frames import Frames
a = sys.argv; opt = lambda n, d: type(d)(a[a.index(n) + 1]) if n in a else d
NF = int(a[3]); fr = Frames(a[1], valid=opt('--valid', 0), sweep=opt('--sweep', ''), first=opt('--first', 0)); L = int(60 * C.LOOP) if fr.sweep else NF
WHAT = opt('--layers', 'skirt,apron,petti').split(','); out = {}; t0 = time.time(); last = {}; top = [-9, -9]; sp = {}
for f in range(min(L, NF)):
    for l in WHAT:
        v = fr.verts(l, f).astype('<f4')
        if l not in out:
            fh = open('%s/%s_%s.pc2.part' % (C.CACHE, a[2], C.FILES[l]), 'wb'); fh.write(b'POINTCACHE2\0'); np.array([1, len(v)], '<i4').tofile(fh); np.array([0, 1], '<f4').tofile(fh); np.array([NF], '<i4').tofile(fh); out[l] = fh
        v.tofile(out[l])
        if l in last: d = np.linalg.norm(v - last[l], axis=1) * 6000; sp.setdefault(l, []).append((d.mean(), d.max()))
        last[l] = v
    if f % 50 == 0: print('BAKE', f, '%.0fs' % (time.time() - t0), 'highest hem: skirt %.3f petticoat %.3f' % tuple(fr.grid(l, f)[-1, :, 2].max() for l in ('skirt', 'petti')), flush=True)
for l, fh in out.items():
    fh.close(); p = fh.name; n = os.path.getsize(p); h = 32
    if NF > L:
        body = np.fromfile(p, 'u1', offset=h); one = len(body) // L
        with open(p, 'ab') as g:
            for f in range(L, NF): body[(f % L) * one:(f % L + 1) * one].tofile(g)
    os.replace(p, p[:-5]); s = np.array(sp[l]); print('BAKED', l, 'mean speed %.1f (lowest %.1f) cm/s, fastest point %.1f cm/s' % (s[:, 0].mean(), s[:, 0].min(), s[:, 1].max()))
print('BAKE DONE', a[2], NF)
