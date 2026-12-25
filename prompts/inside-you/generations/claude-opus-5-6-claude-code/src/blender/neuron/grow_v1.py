"""Grows the skeleton of a human Purkinje neuron. Units: micrometres, z up (towards the brain surface), the fan lies in x-z.
   python grow.py out.npz [seed]"""
import sys, time, numpy as np
from scipy.spatial import cKDTree
out = sys.argv[1]; rng = np.random.default_rng(int(sys.argv[2]) if len(sys.argv) > 2 else 7); t0 = time.time()
A = dict(kv.split('=') for kv in sys.argv[3:]); GAP = float(A.get('gap', 4.8)); TWIG = float(A.get('twig', 9)); NOISE = float(A.get('noise', 0.40)); UP = float(A.get('up', 0.35)); RUN = float(A.get('run', 0.8))
W, H, D = 318.0, 366.0, 13.0        # half width, height, half depth. Human: 644 +- 126 wide, 366 +- 58 high (eLife 105013)
STEP, KILL, REACH = 1.5, GAP * 0.95, 9.0
RISE = np.array([-262, -188, -112, -42, 38, 116, 190, 258.0]) + rng.normal(0, 9, 8)   # 7 to 8 upright sections on two sideways trunks

def low(x): return 20 + 62 * (np.abs(x) / W) ** 1.25                                  # the trunks run sideways and climb slowly
def inside(p):
    x, y, z = p.T
    top = H * (0.97 - 0.13 * (np.abs(x) / W) ** 2.4 + 0.022 * np.sin(x * 0.043) + 0.018 * np.sin(x * 0.12 + 2))
    side = W * (0.80 + 0.20 * np.sqrt(np.clip((z - 40) / 170, 0, 1))) * (1 + 0.03 * np.sin(z * 0.05))
    ok = (np.abs(x) < side) & (z < top) & (z > low(x) - 8 * np.sin(x * 0.03)) & (np.abs(y) < D * (0.75 + 0.25 * np.sin(x * 0.02 + z * 0.013)))
    mid = (RISE[1:] + RISE[:-1]) / 2                                                   # narrow uneven gaps between the sections
    for i, m in enumerate(mid):
        c = m + 0.10 * (z - 60) * np.sign(m + 1) + 9 * np.sin(z * 0.022 + i * 1.7); ok &= ~((np.abs(x - c) < 3.2 + 2.2 * np.sin(z * 0.045 + i)) & (z < H * (0.62 + 0.05 * (i % 3))))
    return ok

p = np.stack([rng.uniform(-W, W, 260000), rng.uniform(-D, D, 260000), rng.uniform(0, H, 260000)], 1); p = p[inside(p)]
keep = np.ones(len(p), bool); tr = cKDTree(p)          # evenly spread targets
for i in range(len(p)):
    if keep[i]:
        for j in tr.query_ball_point(p[i], GAP):
            if j > i: keep[j] = False
goal = p[keep]

pos, par = [np.array([0, 0, 0.0])], [-1]
def path(start, points):
    k = start; made = []
    for q in points: pos.append(np.array(q, float)); par.append(k); k = len(pos) - 1; made.append(k)
    return made
def wander(n, size): return np.convolve(rng.normal(0, 1, n + 24), np.ones(24) / 24, 'same')[12:12 + n] * size
for side in (-1, 1):
    ends = RISE[RISE * side > 0]; far = np.abs(ends).max(); n = int(far / STEP * 1.05); s = np.linspace(0, 1, n)[1:]
    x = side * (3.5 + (far - 3.5) * s ** 1.12); z = 9 + (low(x) - 2) * np.clip(s * 7, 0, 1) ** 0.8 + wander(n - 1, 16) * np.clip(s * 4, 0, 1)
    made = path(0, np.stack([x, wander(n - 1, 14), z], 1))
    for e in ends:
        k = made[int(np.argmin(np.abs(x - e)))]; b = pos[k]; h = rng.uniform(45, 95); m = int(h / STEP); u = np.linspace(0, 1, m)[1:]
        path(k, np.stack([b[0] + side * 16 * u ** 1.6 + wander(m - 1, 26) * u, b[1] + wander(m - 1, 14) * u, b[2] + h * u], 1))

pos = np.array(pos); par = np.array(par); alive = np.ones(len(goal), bool)
v_up = lambda q: q[:, 2] / (np.linalg.norm(q, axis=1) + 1e-9)   # already upright: less push
way = np.zeros_like(pos); way[1:] = pos[1:] - pos[par[1:]]
for it in range(900):
    g = goal[alive]
    if not len(g): break
    d, n = cKDTree(pos).query(g, distance_upper_bound=REACH if it < 500 else 40)
    ok = np.isfinite(d)
    if not ok.any(): break
    u = (g[ok] - pos[n[ok]]) / d[ok, None]; acc = np.zeros_like(pos); np.add.at(acc, n[ok], u)
    grow = np.unique(n[ok]); a = acc[grow]; a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-9
    w = way[grow]; w = w / (np.linalg.norm(w, axis=1, keepdims=True) + 1e-9)
    v = a + RUN * w + np.array([0, 0, UP]) * np.clip(1.25 - v_up(way[grow]), 0.1, 1.2)[:, None] + rng.normal(0, NOISE, a.shape); v /= np.linalg.norm(v, axis=1, keepdims=True)
    q = pos[grow] + v * STEP; far = cKDTree(pos).query(q)[0] > STEP * 0.72
    if not far.any(): break
    par = np.concatenate([par, grow[far]]); pos = np.concatenate([pos, q[far]]); way = np.concatenate([way, v[far] * STEP])
    idx = np.where(alive)[0]; alive[idx[cKDTree(q[far]).query(g)[0] < KILL]] = False

N = len(pos)
for _ in range(6):                                                   # drop twigs shorter than TWIG
    kids = np.bincount(par[1:], minlength=N); run = np.zeros(N); L = np.linalg.norm(pos - pos[np.maximum(par, 0)], axis=1); dead = np.zeros(N, bool)
    for tip_ in np.where(kids == 0)[0]:
        k, c, l = tip_, [], 0.0
        while k > 0 and kids[k] < 2: c.append(k); l += L[k]; k = par[k]
        if l < TWIG and k > 0: dead[c] = True; kids[k] -= 1
    if not dead.any(): break
    new = np.cumsum(~dead) - 1; q = ~dead; par = np.where(par[q] >= 0, new[np.maximum(par[q], 0)], -1); pos = pos[q]; N = len(pos)
kids = np.bincount(par[1:], minlength=N)
E = 3.2; tip = 0.46; s = np.where(kids == 0, tip ** E, 0.0)         # radii: children add up at every fork
for i in range(N - 1, 0, -1): s[par[i]] += s[i]
r = s ** (1 / E)
for _ in range(12):                                                  # soft bends, no zigzag
    m = np.zeros_like(pos); np.add.at(m, par[1:], pos[1:]); c = np.maximum(kids, 1)[:, None]
    t = np.where(kids[:, None] > 0, (m / c + pos[np.maximum(par, 0)]) / 2, pos); t[:1] = pos[:1]; pos = 0.6 * pos + 0.4 * t
r *= 1 + 0.10 * np.sin(np.cumsum(rng.normal(0, 0.5, N)) * 0.3)      # uneven thickness
seg = np.linalg.norm(pos[1:] - pos[par[1:]], axis=1)

# axon from the bottom: hillock, bare start, then insulated stretches with gaps
s1 = np.linspace(0, 1, 420); L = 330.0
ax = np.stack([10 * np.sin(s1 * 3.1) + 26 * s1 ** 2, 5 * np.sin(s1 * 4.2), -25 - L * s1], 1)
dist = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ax, axis=0), axis=1))])
ar = np.interp(dist, [0, 6, 14, 35, 40, 400], [4.6, 1.9, 0.75, 0.5, 0.62, 0.62])
np.savez_compressed(out, pos=pos.astype('f4'), par=par.astype('i4'), r=r.astype('f4'), axon=ax.astype('f4'), axon_r=ar.astype('f4'), axon_d=dist.astype('f4'))
thin = r[1:] < 0.655; print('human: 63.6 mm, 2750 segments, 1377 tips, 644 wide, 366 high; segments here', int((kids == 0).sum() + (kids > 1).sum()))
print(f'{N} nodes, {(kids == 0).sum()} tips, {(kids > 1).sum()} forks, branches {seg.sum() / 1000:.1f} mm, thin ones {seg[thin].sum() / 1000:.1f} mm')
print(f'fan {np.ptp(pos[:, 0]):.0f} wide, {np.ptp(pos[:, 2]):.0f} high, {np.ptp(pos[:, 1]):.0f} deep, trunk radius {r[1:40].max():.1f}, targets left {alive.sum()} of {len(goal)}, {time.time() - t0:.0f} s')
import PIL.Image as I, PIL.ImageDraw as Dr
im = I.new('L', (1700, 1250), 12); dr = Dr.Draw(im); f = lambda q: (850 + q[0] * 2.55, 1000 - q[2] * 2.55)
for i in range(1, N): dr.line([f(pos[par[i]]), f(pos[i])], fill=min(255, int(110 + 40 * r[i])), width=max(1, int(r[i] * 5.2)))
for i in range(1, len(ax)): dr.line([f(ax[i - 1]), f(ax[i])], fill=200, width=max(1, int(ar[i] * 5.2)))
im.save(out.replace('.npz', '.png'))
