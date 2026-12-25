"""Grows the skeleton of a human Purkinje neuron. Units: micrometres, z up (towards the brain surface), the fan lies in x-z.
   python grow.py out.npz [seed]"""
import sys, time, numpy as np
from scipy.spatial import cKDTree
out = sys.argv[1]; rng = np.random.default_rng(int(sys.argv[2]) if len(sys.argv) > 2 else 7); t0 = time.time()
A = dict(kv.split('=') for kv in sys.argv[3:]); GAP = float(A.get('gap', 4.8)); TWIG = float(A.get('twig', 9)); NOISE = float(A.get('noise', 0.85)); UP = float(A.get('up', 0.10)); RUN = float(A.get('run', 0.45)); BEND = float(A.get('bend', 1.0)); FAT = float(A.get('fat', 2.65)); BIG = float(A.get('big', 30))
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
        k = made[int(np.argmin(np.abs(x - e)))]; b = pos[k]; h = rng.uniform(30, 60); m = int(h / STEP); u = np.linspace(0, 1, m)[1:]
        path(k, np.stack([b[0] + side * 16 * u ** 1.6 + wander(m - 1, 26) * u, b[1] + wander(m - 1, 14) * u, b[2] + h * u], 1))

pos = np.array(pos); par = np.array(par)
v_up = lambda q: q[:, 2] / (np.linalg.norm(q, axis=1) + 1e-9)   # already upright: less push
def colonise(goal, reach, kill, noise, up, run, rounds, loose=None, memory=0.0, space=0.0, least=4.0):
    """Branches grow towards targets in the space around them, and every target that is reached is taken away."""
    global pos, par
    alive = np.ones(len(goal), bool); way = np.zeros_like(pos); way[1:] = pos[1:] - pos[par[1:]]; sway = rng.normal(0, 1, pos.shape)
    for it in range(rounds):
        g = goal[alive]
        if not len(g): break
        d, n = cKDTree(pos).query(g, distance_upper_bound=reach if it < (loose or rounds) else 40)
        ok = np.isfinite(d)
        if not ok.any(): break
        u = (g[ok] - pos[n[ok]]) / d[ok, None]; acc = np.zeros_like(pos); np.add.at(acc, n[ok], u)
        grow = np.unique(n[ok])
        if space:                                                     # tips grow freely; a new side branch needs room to the next fork
            kids = np.bincount(par[1:], minlength=len(pos)); side = rng.permutation(grow[kids[grow] > 0])[:600]; fork = np.where(kids > 1)[0]; tip_ = grow[kids[grow] == 0]
            if len(fork): side = side[cKDTree(pos[fork]).query(pos[side])[0] > space] if len(side) else side
            took = []
            for j in side:
                if not took or np.min(np.linalg.norm(pos[took] - pos[j], axis=1)) > space: took.append(j)
            grow = np.concatenate([tip_, np.array(took, int)]).astype(int)
            if len(tip_) < 12 and len(took) < 12: space *= 0.85
            if space < least: break
            if not len(grow): continue
        a = acc[grow]; a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-9
        w = way[grow]; w = w / (np.linalg.norm(w, axis=1, keepdims=True) + 1e-9)
        new = memory * sway[grow] + np.sqrt(1 - memory ** 2) * rng.normal(0, 1, a.shape)                    # a slowly turning whim, so a branch swings to one side for a while
        v = a + run * w + np.array([0, 0, up]) * np.clip(1.25 - v_up(way[grow]), 0.1, 1.2)[:, None] + noise * new; v /= np.linalg.norm(v, axis=1, keepdims=True)
        q = pos[grow] + v * STEP; far = cKDTree(pos).query(q)[0] > STEP * 0.72
        if not far.any():
            if space: space *= 0.85; continue
            break
        par = np.concatenate([par, grow[far]]); pos = np.concatenate([pos, q[far]]); way = np.concatenate([way, v[far] * STEP]); sway = np.concatenate([sway, new[far]])
        idx = np.where(alive)[0]; alive[idx[cKDTree(q[far]).query(g)[0] < kill]] = False
    return alive.sum()
# first the strong branches, far apart, wandering; then the fine ones everywhere between them
def spread(gap):
    q = goal[rng.permutation(len(goal))]; keep = np.ones(len(q), bool); t = cKDTree(q)
    for i in range(len(q)):
        if keep[i]:
            for j in t.query_ball_point(q[i], gap):
                if j > i: keep[j] = False
    return q[keep]
big = spread(BIG); colonise(big + rng.normal(0, 3, (len(big), 3)) * [1, 0.6, 1], 75, BIG * 0.55, 0.85, 0.25, 0.9, 420, memory=0.80); strong = len(pos)
MID = float(A.get('mid', 13)); colonise(spread(MID), MID * 1.9, MID * 0.8, 0.95, 0.10, 0.9, 260, memory=0.85); middle = len(pos)
def prune(short):
    """Drops twigs shorter than `short`."""
    global pos, par
    for _ in range(8):
        N = len(pos); kids = np.bincount(par[1:], minlength=N); run = np.zeros(N); L = np.linalg.norm(pos - pos[np.maximum(par, 0)], axis=1); dead = np.zeros(N, bool)
        for tip_ in np.where(kids == 0)[0]:
            k, c, l = tip_, [], 0.0
            while k > 0 and kids[k] < 2: c.append(k); l += L[k]; k = par[k]
            if l < short and k > 0: dead[c] = True; kids[k] -= 1
        if not dead.any(): break
        new = np.cumsum(~dead) - 1; q = ~dead; par = np.where(par[q] >= 0, new[np.maximum(par[q], 0)], -1); pos = pos[q]
SPACE = float(A.get('space', 16)); LEAST = float(A.get('least', 5))
left = colonise(goal, REACH, KILL, NOISE, UP, RUN, 1500, memory=0.80, space=SPACE, least=LEAST); prune(TWIG)
free = goal[cKDTree(pos).query(goal)[0] > KILL]; left = colonise(free, REACH * 1.5, KILL, NOISE, UP, RUN, 600, memory=0.80, space=SPACE * 0.7, least=LEAST); prune(TWIG)
pos[:, 1] *= 0.80; N = len(pos)
kids = np.bincount(par[1:], minlength=N)
E = FAT; tip = 0.46; s = np.where(kids == 0, tip ** E, 0.0)         # radii: children add up at every fork
for i in range(N - 1, 0, -1): s[par[i]] += s[i]
r = s ** (1 / E); r = r / (1 + (r / 5.2) ** 5) ** 0.2                # thick ones stop growing at about 5 um
for _ in range(5):                                                  # soft bends, no zigzag
    m = np.zeros_like(pos); np.add.at(m, par[1:], pos[1:]); c = np.maximum(kids, 1)[:, None]
    t = np.where(kids[:, None] > 0, (m / c + pos[np.maximum(par, 0)]) / 2, pos); t[:1] = pos[:1]; pos = 0.6 * pos + 0.4 * t
k_ = rng.normal(0, 1, (6, 3)); k_ /= np.linalg.norm(k_, axis=1)[:, None]                              # uneven thickness, smooth along the branch
r *= 1 + 0.055 * sum(np.sin(pos @ k_[i] * 2 * np.pi / l + i) for i, l in enumerate((9, 13, 17, 23, 31, 41))) * np.clip(np.linalg.norm(pos, axis=1) / 30, 0, 1)
w_ = np.clip((np.linalg.norm(pos, axis=1) - 14) / 50, 0, 1)[:, None] * BEND; shift = np.zeros_like(pos)   # every branch swings and kinks a little, none is straight
for l, a in ((95, 6.0), (62, 4.2), (34, 2.0), (21, 1.1), (13, 0.55)):
    for m in range(3): q = rng.normal(0, 1, 3) * [1, 0.7, 1]; q /= np.linalg.norm(q); e = rng.normal(0, 1, 3) * [1, 0.3, 1]; shift += np.sin(pos @ q * 2 * np.pi / l + rng.uniform(0, 6.28))[:, None] * e / np.linalg.norm(e) * a * 0.75
pos = pos + shift * w_
up_ = [np.arange(N)]                                                  # branches that come too close are pushed apart, so nothing fuses
for _ in range(9): up_.append(np.maximum(par[up_[-1]], 0))
up_ = np.stack(up_, 1); m_ = np.maximum(kids, 1)[:, None]; hold = np.clip((np.linalg.norm(pos, axis=1) - 20) / 20, 0, 1)
for it in range(60):
    q = cKDTree(pos).query_pairs(2 * r.max() + 0.9 if it % 10 == 0 else 3.4, output_type='ndarray'); a, b = q[:, 0], q[:, 1]
    e = pos[a] - pos[b]; e_ = np.linalg.norm(e, axis=1) + 1e-6; want = r[a] + r[b] + 0.9; t = e_ < want; a, b, e, e_, want = a[t], b[t], e[t], e_[t], want[t]
    t = ~(up_[a][:, :, None] == up_[b][:, None, :]).any((1, 2)); a, b, e, e_, want = a[t], b[t], e[t], e_[t], want[t]
    if it in (0, 59): print('too close', len(a), 'touching', int((e_ < want - 0.9).sum()))
    if not len(a): break
    n_ = e / e_[:, None] + np.array([0, 1, 0]) * (0.6 * np.where(e[:, 1] >= 0, 1, -1))[:, None]; n_ /= np.linalg.norm(n_, axis=1)[:, None]; share = (r[b] / (r[a] + r[b]))[:, None]; mv = np.zeros_like(pos); c_ = np.zeros(N)
    d_ = n_ * (want - e_)[:, None]; np.add.at(mv, a, d_ * share); np.add.at(mv, b, -d_ * (1 - share)); np.add.at(c_, a, 1); np.add.at(c_, b, 1); mv /= np.maximum(c_, 1)[:, None]
    for _ in range(4): t = np.zeros_like(mv); np.add.at(t, par[1:], mv[1:]); mv = 0.4 * mv + 0.3 * (t / m_) + 0.3 * mv[np.maximum(par, 0)]
    pos = pos + mv * 1.6 * hold[:, None]
seg = np.linalg.norm(pos[1:] - pos[par[1:]], axis=1)

# axon from the bottom: hillock, bare start, then insulated stretches with gaps
s1 = np.linspace(0, 1, 420); L = 330.0
ax = np.stack([10 * np.sin(s1 * 3.1) + 26 * s1 ** 2, 5 * np.sin(s1 * 4.2), -25 - L * s1], 1)
dist = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ax, axis=0), axis=1))])
ar = np.interp(dist, [0, 6, 14, 35, 40, 400], [4.6, 1.9, 0.75, 0.5, 0.62, 0.62])
np.savez_compressed(out, pos=pos.astype('f4'), par=par.astype('i4'), r=r.astype('f4'), axon=ax.astype('f4'), axon_r=ar.astype('f4'), axon_d=dist.astype('f4'))
thin = r[1:] < 0.655; print('human: 63.6 mm, 2750 segments, 1377 tips, 644 wide, 366 high; segments here', int((kids == 0).sum() + (kids > 1).sum()))
print(f'{N} nodes, {(kids == 0).sum()} tips, {(kids > 1).sum()} forks, branches {seg.sum() / 1000:.1f} mm, thin ones {seg[thin].sum() / 1000:.1f} mm')
print(f'fan {np.ptp(pos[:, 0]):.0f} wide, {np.ptp(pos[:, 2]):.0f} high, {np.ptp(pos[:, 1]):.0f} deep, trunk radius {r[1:40].max():.1f}, targets left {left} of {len(goal)}, strong branches {strong} points, middle {middle}, {time.time() - t0:.0f} s')
import PIL.Image as I, PIL.ImageDraw as Dr
im = I.new('L', (1700, 1250), 255); dr = Dr.Draw(im); f = lambda q: (850 + q[0] * 2.55, 1000 - q[2] * 2.55)
for i in range(1, N): dr.line([f(pos[par[i]]), f(pos[i])], fill=0, width=max(1, round(r[i] * 5.1)))
for i in range(1, len(ax)): dr.line([f(ax[i - 1]), f(ax[i])], fill=0, width=max(1, int(ar[i] * 5.2)))
im.save(out.replace('.npz', '.png'))
