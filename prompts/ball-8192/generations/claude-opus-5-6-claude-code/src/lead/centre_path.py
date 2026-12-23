"""centre_path.py <run> : the camera in the middle of the burst. It rides on top of the burst until 43.5 s and then lets the cloud overtake it, always keeping away from everything solid, so that nothing goes through the lens.
Writes cache/<run>/cam_centre.npy (one place per film frame, world metres) and prints the room around it."""
import sys, json, math, numpy as np
from scipy.ndimage import gaussian_filter1d
run = sys.argv[1]; A = dict(a.split('=') for a in sys.argv[2:]); g = lambda k, d: float(A.get(k, d)); C = f'/root/work/ball/cache/{run}/'; Z = .95; F = 3720; f0, f1 = 2340, 3166; N = 8192
S = json.load(open('/root/work/ball/breaking/shapes.json'))['pieces']; pz = np.load(C + 'pieces.npz'); X, Q = pz['x'].astype(float), pz['q'].astype(float); rad = np.array([max(math.hypot(x - p['com'][0], y - p['com'][1]) for r in p['prisms'] for x, y in r['poly']) for p in S])
def rot(q, v): w, u = q[0], q[1:]; t = 2 * np.cross(u, v); return v + w * t + np.cross(u, t)
def piece(p, k, i):      # distance to the solid itself and the way out (world)
    d = p - X[k, i]; q = Q[k, i]; l = rot(np.r_[q[0], -q[1:]], d); com = np.array(S[i]['com']); best = (9., d)
    for pr in S[i]['prisms']:
        pl = np.array(pr['poly']) - com[:2]; nx = np.roll(pl, -1, 0) - pl; nn = np.stack([nx[:, 1], -nx[:, 0]], 1) / np.linalg.norm(nx, axis=1)[:, None]; e = ((l[:2] - pl) * nn).sum(1); j = int(e.argmax()); lo, hi = pr['z0'] - com[2], pr['z1'] - com[2]; dz = max(lo - l[2], l[2] - hi); a, b = max(e[j], 0), max(dz, 0); m = math.hypot(a, b)
        if m < best[0]: s = 1. if l[2] > (lo + hi) / 2 else -1.; v = np.r_[nn[j] * max(a, 1e-4 if dz < e[j] else 0), s * max(b, 1e-4 if dz >= e[j] else 0)]; best = (m, rot(q, v))
    return best
def load(f): d = np.load(C + f'balls/{f:05d}.npy', mmap_mode='r'); return np.array(d[:N, 8:11], float), np.array(d[:N, 29] > .5)
p = np.array([g('x', 0), g('y', 0), Z + g('z', .115)]); v = np.zeros(3); out = np.zeros((F, 3)); out[:f0 + 1] = p; B, al = load(f0); D0, DP, near, solid = g('ball', .03), g('piece', .05), [], []
for f in range(f0, f1):
    B2, al2 = load(f + 1); ok = al & al2; d = p - B; r = np.linalg.norm(d, axis=1); r[~ok] = 9; V = (B2 - B) * 60; n = r < .10; want = np.zeros(3)
    if n.sum() >= 3: w = np.exp(-(r[n] / .05) ** 2); want = (V[n] * w[:, None]).sum(0) / w.sum() * min(1, n.sum() / 12) * (1 - (1 - g('ride', .2)) * np.clip((f / 60 - g('t0', 43.5)) / 2, 0, 1))
    c = r < D0 + .006; push = (d[c] / r[c, None] * ((D0 + .006 - r[c]) / D0)[:, None] ** 1.5).sum(0) * g('kb', .8); k = f - f0; near.append(r.min() - .006); sm = 9.
    for i in np.flatnonzero(np.linalg.norm(X[k] - p, axis=1) - rad < DP):
        m, way = piece(p, k, i); sm = min(sm, m)
        if m < DP: push = push + way / max(np.linalg.norm(way), 1e-9) * ((DP - m) / DP) ** 1.5 * g('kp', .5); want = want * .7 + .3 * (X[min(k + 1, len(X) - 1), i] - X[k, i]) * 60
    push[2] = push[2] * (1 - (1 - g('up', 0)) * np.clip((f / 60 - g('t0', 43.5)) / 2, 0, 1)) if push[2] > 0 else push[2]
    solid.append(sm); goal = want + push; s = np.linalg.norm(goal); goal *= min(1, g('max', .45) / max(s, 1e-9)); v += (goal - v) * min(1, 1 / 60 / g('lag', .05)); p = p + v / 60; out[f + 1] = p; B, al = B2, al2
out[f1:] = p; sm_ = gaussian_filter1d(out, g('smooth', 7), axis=0, mode='nearest'); np.save(C + 'cam_centre.npy', sm_)
m = [(float(np.linalg.norm(np.array(load(f)[0]) - sm_[f], axis=1)[load(f)[1]].min() - .006), f / 60) for f in range(f0, f1, 3)]; q = [(min([piece(sm_[f], f - f0, i)[0] for i in np.flatnonzero(np.linalg.norm(X[f - f0] - sm_[f], axis=1) - rad < .06)] or [9.]), f / 60) for f in range(f0, f1, 3)]
sp = np.linalg.norm(np.gradient(sm_, 1 / 60, axis=0), axis=1); print('nearest ball %.0f mm at %.2f s, under 20 mm in %d of %d pictures' % (min(m)[0] * 1000, min(m)[1], sum(a < .02 for a, _ in m), len(m)), '| nearest piece %.0f mm at %.2f s, under 15 mm in %d' % (min(q)[0] * 1000, min(q)[1], sum(a < .015 for a, _ in q)), '| fastest %.2f m/s at %.2f s' % (sp.max(), sp.argmax() / 60))
def around(t): P, o = load(t * 60); n = (np.linalg.norm(P - sm_[t * 60], axis=1) < .25) & o; up = P[:, 2] > sm_[t * 60, 2]; return '%d:%d/%d' % (t, (n & up).sum(), (n & ~up).sum())
print('balls within 25 cm, above/below the camera:', ' '.join(around(t) for t in range(40, 53)))
print('place each second:', ' '.join('%d:(%.2f %.2f %.2f)' % (s, *(sm_[s * 60] - [0, 0, Z])) for s in range(39, 54)))
