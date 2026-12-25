"""cut faces that were closed wrongly (a hole filled, a ring lost): cuts the layer again a hair (up to 0.4 nm) beside the plane until the face has the area the field asks for. Swaps the file in one move, so a running drawing is not disturbed. python repair.py [limit in %]"""
import sys; LIM = float(sys.argv[1]) if len(sys.argv) > 1 else .8; sys.argv = ['cuts.py']; import numpy as np, cuts, glob, os, json
from concurrent.futures import ProcessPoolExecutor
M = json.load(open(cuts.G + '/meta.json'))
def field(y): d, b, _ = cuts.section(y, 1.); return dict(inner=float(((d > 0) & (d < M['t_im']) & (b < -11)).sum() * 1e-4), outer=float(((b > -M['t_om']) & (b < 0)).sum() * 1e-4))
def area(v, f, m): f = f[m == 1]; return float(np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1).sum() / 2) if len(f) else 0.
def one(p):
    D = dict(np.load(p)); y = int(os.path.basename(p)[2:-4]) / 1e4; T = field(min(y, 1e-5)); s = os.path.basename(p); change = False
    for k in ('inner', 'outer'):
        if k + '.f' not in D: continue
        a = area(D[k + '.v'], D[k + '.f'], D[k + '.m']); e0 = abs(a - T[k]); s += f'  {k} {a:.3f} of {T[k]:.3f}'
        if e0 < LIM / 100 * T[k] + .004: continue
        best = (e0, None, 0)
        for e in (0., .0007, -.0007, .0013, -.0013, .002, -.002, .003, -.003, .004, -.004):
            r = cuts.one(k, min(y, 1e-5) + e, False); q = abs(area(r[0], r[2], r[3]) - T[k])
            if q < best[0]: best = (q, r, e)
            if q < .004 * T[k] + .006: break
        if best[1] is not None: v, n, f, m, u = best[1]; D.update({k + '.v': v.astype('f4'), k + '.n': n.astype('f4'), k + '.f': f.astype('i4'), k + '.m': m, k + '.u': u.astype('f4')}); change = True; s += f' -> {area(v, f, m):.3f} (moved {best[2] * 100:+.2f} nm)'
        else: s += ' NOT BETTER'
    if change: np.savez(p[:-4] + '.part.npz', **D); os.replace(p[:-4] + '.part.npz', p)
    return s
if __name__ == '__main__':
    P = sorted(glob.glob(cuts.OUT + '/y_*.npz')); P.sort(key=lambda p: abs(int(os.path.basename(p)[2:-4]) + 18845))
    with ProcessPoolExecutor(2) as ex: [print(x, flush=True) for x in ex.map(one, P)]
