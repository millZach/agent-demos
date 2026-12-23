"""small fake cache in the lead's format: fake/balls/%05d.npy (N, 30) and fake/rigid.npz. 90 frames, arm 1.6 rad/s."""
import sys, os, math, numpy as np
sys.path.insert(0, '/root/work/ball'); import geo
R = geo.BALL_R; F = 90; OUT = '/root/work/ball/machine/fake'; os.makedirs(OUT + '/balls', exist_ok=True); rng = np.random.default_rng(1)
def qmul(a, b): w, x, y, z = a; W, X, Y, Z = b; return np.array([w*W-x*X-y*Y-z*Z, w*X+x*W+y*Z-z*Y, w*Y-x*Z+y*W+z*X, w*Z+x*Y-y*X+z*W])
def axq(ax, a): ax = np.asarray(ax, float); ax = ax / np.linalg.norm(ax); return np.array([math.cos(a / 2), *(math.sin(a / 2) * ax)])
def rnd(): q = rng.normal(size=4); return q / np.linalg.norm(q)
def zto(v): v = np.asarray(v, float); ax = np.cross((0, 0, 1), v); s = np.linalg.norm(ax); return axq(ax, math.atan2(s, v[2])) if s > 1e-9 else np.array([1., 0, 0, 0])
arm = lambda t: -1.75 + 1.6 * t / 60
N = 40; base = [rnd() for _ in range(N)]; tex = [rnd() for _ in range(N)]; SPLIT = 45      # balls 8..15 are born at frame 45
rad = [.183] + [.030 + .0195 * (i % 8) for i in range(1, N)]; lag = [.0] + [.12 + .16 * (i // 8) + .05 * (i % 3) for i in range(1, N)]
def ball(i, t):
    """x y z, q, h of ball i"""
    j = i - 8 if 8 <= i < 16 else i; s = min(1, max(0, (t - SPLIT) / 14)); s = s * s * (3 - 2 * s)
    phi = arm(t) - (.0 if j == 0 else 0) + (.045 if j == 0 else lag[j] + .10); r = rad[j]; f = geo.f_dir(phi); x, y = geo.pol(r, phi); roll = (phi - arm(0)) * r / R
    q = qmul(axq((-f[1], f[0], 0), roll), base[j]); h = 1.
    if j < 8 and t >= SPLIT - 1e-9:      # split along the direction of travel: two halves part, then swell
        d = np.array([*f, 0.]) * (1 if i == j else -1); h = s; q = zto(d); x, y = np.array([x, y]) + d[:2] * (.0002 + s * R)
    return [x, y, geo.Z0 + R + .00002, *q, h]
for f in range(F):
    rows = []
    for i in range(N):
        alive = not (8 <= i < 16) or f >= SPLIT + 1; w = min(1, max(0, (f - SPLIT - 3) / 14)) if 8 <= i < 16 else 1.
        rows.append(sum((ball(i, f + d) if alive else [0.] * 8 for d in (-.25, 0, .25)), []) + [w, *tex[i], float(alive)])
    np.save(f'{OUT}/balls/{f:05d}.npy', np.array(rows, np.float32))
T = np.arange(F)[:, None] + np.array([-.25, 0, .25]); A = np.vectorize(arm)(T); sl = np.array([[[geo.slat_height(i, a) for i in range(geo.N_SLATS)] for a in r] for r in A])
wh = np.zeros((F, 3, 4)); wh[..., 3] = (8 + np.clip((T - 40) / 10, 0, 1) * -2) * math.pi / 5; wh[..., 2] = np.clip((T - 40) / 10, 0, 1) * math.pi / 5
np.savez(OUT + '/rigid.npz', arm=A, gate=np.ones((F, 3)), slats=sl, wheels=wh, bow=np.zeros((F, 3)), cover=np.zeros((F, 3)))
# a still crowd of 900 in one layer, for the view from below (frame 200)
P = []
while len(P) < 420:
    p = rng.uniform(-.168, .168, (4000, 2)); 
    for q in p:
        if np.hypot(*q) > .166 or np.hypot(*q) < .024: continue
        if P and (np.hypot(*(np.array(P) - q).T) < 2 * R).any(): continue
        P.append(q)
        if len(P) >= 420: break
    break
rows = [[*(([p[0], p[1], geo.Z0 + R + .00002, *b, 1.]) * 3), 1., *rnd(), 1.] for p in P for b in [rnd()]]; np.save(OUT + '/balls/00200.npy', np.array(rows, np.float32)); print('fake ok', len(rows))
