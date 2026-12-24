"""py/bin/python sound/hits.py _k   when do heavy pieces hit something, how hard, and where in the picture? From the collision run (cache/frac/run<_k>_d.npy and the plan). Writes sound/hits.json, read by effects.py:
{"glass"|"wood"|"ice": {"hits": [[second, strength 0..1, left/right -1..1, 1 = the piece breaks off at that moment], ...], "flow": [[second, 0..1], ...]}, "joints": {name: second}}"""
import sys, json, glob, numpy as np; ROOT = '/work/crash'; sys.path[:0] = [ROOT + '/frac', ROOT + '/src']; import clock as ck, cam, move
from scipy.ndimage import gaussian_filter1d
v = sys.argv[1]; F0, FPS = 210, 30; PL = np.load(glob.glob(ROOT + '/cache/frac/plan_*_210_1200.npy')[0], mmap_mode='r'); D = np.load(f'{ROOT}/cache/frac/run{v}_d.npy', mmap_mode='r'); NF = len(PL); T = (F0 + np.arange(NF)) / FPS; o = 0; out = {}
def shot(P, t):
    c, q, lens, fd, fs = cam.state(t); f = (q - c) / np.linalg.norm(q - c); r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, f); d = P - c; z = d @ f; return .5 + d @ r / z * lens / 36, .5 - d @ u / z * lens / 36 * 16 / 9, z
for k, rho, lo, gap, N in (('glass', 2500., .02, .10, 70), ('wood', 620., .02, .09, 90), ('ice', 917., .05, .11, 60)):
    z = move.Zone(k, hit=False); m = np.maximum(np.load(f'{ROOT}/cache/frac/{k}.npz')['fv'], 2e-8) * rho; i = np.nonzero((m > lo) & ~z.dummy & (z.eaten == 0))[0]; X = np.asarray(PL[:, o + i, :3], np.float64) + np.asarray(D[:, o + i]); o += z.n; tr = z.tr[i]; mi = m[i]
    dv = np.zeros(X.shape[:2]); dv[1:-1] = np.linalg.norm(X[2:] - 2 * X[1:-1] + X[:-2], axis=2) * FPS; free = T[:, None] > tr[None] - .07; near = np.abs(T[:, None] - tr[None]) < .1; S = np.minimum(mi, .6)[None] * dv * free
    see = np.zeros_like(S, bool); px = np.zeros_like(S, np.float32)
    for f in range(NF): x, y, d = shot(X[f], T[f]); see[f] = (x > -.05) & (x < 1.05) & (y > -.05) & (y < 1.05) & (d > .1) & (d < 7); S[f] *= np.clip(2.2 / np.maximum(d, .5), .3, 2); px[f] = x * 2 - 1
    S *= see; fl = gaussian_filter1d(S.sum(1), 3); fl /= fl.max() + 1e-9; top = S.max(1); who = S.argmax(1); h = []
    for f in np.argsort(-top):
        if len(h) >= N or top[f] <= 0: break
        if all(abs(T[f] - a[0]) >= gap for a in h): j = who[f]; h.append([round(float(T[f]), 3), float(top[f]), round(float(np.clip(px[f, j], -1, 1)), 2), int(near[f, j])])
    s0 = max(a[1] for a in h) if h else 1.
    out[k] = dict(hits=sorted([a, round((s / s0) ** .5, 2), p, b] for a, s, p, b in h), flow=[[round(float(T[f]), 2), round(float(fl[f]), 3)] for f in range(0, NF, 3)]); print(k, len(i), 'pieces heavier than', lo * 1000, 'g;', len(h), 'hits, of them', sum(a[3] for a in h), 'break off;', 'strongest at', [a[0] for a in h[:8]])
J = json.load(open(f'{ROOT}/cache/frac/hit{v}.json'))[2] if len(sys.argv) < 3 else {}; out['joints'] = {k: (a[0] if isinstance(a, (list, tuple)) else a) for k, a in J.items()}; print(out['joints']); json.dump(out, open(ROOT + '/sound/hits.json', 'w'))
