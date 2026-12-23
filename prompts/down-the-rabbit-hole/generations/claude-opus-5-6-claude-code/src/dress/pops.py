"""speed of the finished garments from film frame to film frame, looks for jumps. pops.py <sim> <first> <last> [loop]"""
import sys, json, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import common as C, garment as G
n, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); SW = sys.argv[4] if len(sys.argv) > 4 else ''; p = '%s/sim_%s.npy' % (C.CACHE, n); inf = json.load(open(p.replace('.npy', '.json'))); C.BEH = inf.get('beh', 'billow'); SK = inf['skip']; R = inf['ranges']
P = np.load(p if os.path.exists(p) else p + '.part.npy', mmap_mode='r'); sh = {k: (v[1], v[2]) for k, v in R.items()}; pa = G.skirt_patches(sh, .008)
def raw(l, i): o, nv, nu = R[l]; return G.smooth_grid(np.array(P[i, o:o + nv * nu]).reshape(nv, nu, 3))
def grid(l, f):
    x = f / SK
    if SW: lo, hi = map(float, SW.split(':')); x = lo + (hi - lo) * (.5 - .5 * np.cos(2 * np.pi * f / 300))
    i = int(x); r = x - i; q = raw(l, i) * (1 - r) + raw(l, i + 1) * r
    return G.flutter(G.shape(q, l, f / 60, .26, 15.), f / 60, .35 if l == 'petti' else 0)
last = {}
for f in ([a, a + 1] if b < 0 else range(a, b)):
    s = grid('skirt', f); pt = grid('petti', f); out = {'skirt': pa['skirt'][0].verts(s, f / 60), 'petti': pa['petti'][0].verts(pt, f / 60)}
    for i, x in enumerate(pa['apron'][:2]): out['apron%d' % i] = x.verts(s, f / 60)
    hs = s[-1]; line = 'f%4d ' % f
    for k, v in out.items():
        if k in last: d = np.linalg.norm(v - last[k], axis=1) * 6000; line += '%s mean %.1f max %.1f cm/s | ' % (k, d.mean(), d.max())
        last[k] = v
    gap = np.linalg.norm(s[::4, None, ::9] - pt[None, ::2, ::3].reshape(1, -1, 1, 3)[:, :0], axis=-1) if False else 0
    print(line + 'skirt hem top %.3f petti top %.3f width %.2f' % (hs[:, 2].max(), pt[-1, :, 2].max(), hs[:, 0].max() - hs[:, 0].min()), flush=True)
