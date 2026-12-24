"""nest, round 2: the large foam as real single walls that one can see through. PYTHONPATH=lib py/bin/python nest/big.py [h=.02] [its=170] [seed=11] [out=out/nest]     -> foam.npz (processor only, about a minute)
Frame q while building: the camera stands on -y, x = right and z = up in the picture at 3.1 s. Saved in the frame of the place (the same as the place foam; 1 unit here = 1.249 m there).
Bubbles of very different size are packed into a clump some layers deep, small ones near the origin, large ones outside. Who owns which point (power distance) -> walls between owners -> walls pull tight under constant volumes, as soap does. The outline is made of the bubbles' own round fronts."""
import sys, time, os, json, numpy as np
from numba import njit, prange
from scipy.spatial import cKDTree
from scipy import ndimage
sys.path.insert(0, "src"); import path
kw = dict(x.split("=") for x in sys.argv[1:]); H = float(kw.get("h", .02)); ITS = int(kw.get("its", 170)); SEED = int(kw.get("seed", 11)); OUT = kw.get("out", "out/nest"); os.makedirs(OUT, exist_ok=True); t0 = time.time(); say = lambda *a: print(f"{time.time() - t0:6.1f}s", *a, flush=True)
def rot(a, ax): a = np.radians(a); c, s = np.cos(a), np.sin(a); return np.array({"X": [[1, 0, 0], [0, c, -s], [0, s, c]], "Y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "Z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])
yaw, pitch = np.mean([path.drift(t) for t in np.linspace(59.5, 61.2, 18)], 0); B_ = rot(path.TURN["nest"], "Y") @ rot(yaw, "Z") @ rot(-pitch, "X") @ rot(-path.roll(60.7), "Y")                    # q -> place
# ---------------------------------------------------------------- the clump
LOBES = np.array([(.1, 2.15, 0, 2.10), (1.35, 1.25, .75, 1.59), (-1.55, 1.35, .35, 1.44), (-.35, 1.35, -1.45, 1.49), (1.75, 1.70, -.95, 1.14), (-.60, 1.90, 1.90, 1.09), (-2.0, 2.20, -1.20, .89)]); KS = .28
PIT = np.array([(0, -.20, 0, .205), (.01, -.45, 0, .40), (0, -.95, 0, .85)])                # air in front of the origin: the way the camera takes
def clump(p):
    """distance to the rough outline (negative = inside) and the direction outwards"""
    v = p[:, None] - LOBES[None, :, :3]; l = np.linalg.norm(v, axis=2) + 1e-9; d = l - LOBES[:, 3]; m = d.min(1); w = np.exp(-(d - m[:, None]) / KS); s = w.sum(1); g = ((w / s[:, None])[:, :, None] * v / l[:, :, None]).sum(1); g = g / (np.linalg.norm(g, axis=1)[:, None] + 1e-9); m = m - KS * np.log(s); v = p[:, None] - PIT[None, :, :3]; l = np.linalg.norm(v, axis=2) + 1e-9; d = PIT[:, 3] - l; i = d.argmax(1); q = np.arange(len(p)); f = d[q, i] > m; return np.where(f, d[q, i], m), np.where(f[:, None], -v[q, i] / l[q, i][:, None], g)
ease = lambda u: (lambda c: c * c * (3 - 2 * c))(np.clip(u, 0, 1)); rng = np.random.default_rng(SEED)
HAND = np.array([(0, .165, 0, .175), (.285, .00, .125, .135), (.290, .00, -.125, .125), (.03, .005, -.31, .125), (-.275, .00, -.19, .150), (-.305, .00, .145, .155), (-.02, .00, .30, .130),          # 0 behind the origin, 1 and 2 will join, 5 will burst
                 (.165, -.05, .235, .050), (-.150, -.06, .262, .038), (.130, -.07, -.205, .040), (-.205, -.075, -.018, .048), (.47, -.02, .30, .075), (-.45, -.03, -.03, .060)])                       # small ones stuck in the seams
base = lambda p: .120 + .16 * ease((np.hypot(p[:, 0], p[:, 2]) - .45) / 2.3); depth = lambda p: 5.2 * base(p)
lo, hi = np.array([-3.45, -.95, -3.35]), np.array([3.45, 2.90, 3.35]); p = rng.uniform(lo, hi, (400000, 3)); s, _ = clump(p); r = base(p); ring = lambda p, r: (np.hypot(p[:, 0], p[:, 2]) < np.where(r > .06, .42, .16)) & (p[:, 1] < .14); ok = (s < -.7 * r) & (s > -depth(p)) & (p[:, 1] < 2.6) & ~ring(p, r); p, r = p[ok], r[ok]
dens = .70 / (4 / 3 * np.pi * (.83 * r) ** 3) / (400000 / np.prod(hi - lo)); k = rng.random(len(p)) < dens; p, r = p[k], r[k] * np.exp(rng.normal(-.05, .36, k.sum())).clip(.42, 1.9)
free = (np.linalg.norm(p[:, None] - HAND[None, :, :3], axis=2) > .6 * (HAND[:, 3] + r[:, None])).all(1); C = np.r_[HAND[:, :3], p[free]]; R = np.r_[HAND[:, 3], r[free]]; nh = len(HAND)
for it in range(300):                                                   # push apart until nothing overlaps too much
    i, j = cKDTree(C).query_pairs(2 * .83 * R.max(), output_type="ndarray").T; d = C[i] - C[j]; l = np.linalg.norm(d, axis=1) + 1e-9; o = .83 * (R[i] + R[j]) - l; m = o > 0; i, j = i[m], j[m]; f = (d[m] / l[m][:, None]) * o[m][:, None]; w = (R[j] ** 2 / (R[i] ** 2 + R[j] ** 2))[:, None]; F = np.stack([np.bincount(i, (f * w)[:, a], len(C)) - np.bincount(j, (f * (1 - w))[:, a], len(C)) for a in range(3)], 1) * .55; F[:nh] = 0; C += F
    s, g = clump(C); e = np.clip(s + .80 * R, 0, None); e[:nh] = 0; C -= g * e[:, None]; e = np.clip(-depth(C) - s, 0, None); e[:nh] = 0; C += g * (e * .5)[:, None]
    m = ring(C, R); m[:nh] = False; q = np.hypot(C[:, 0], C[:, 2]); C[m] *= (1 + .3 * (.42 - q[m]).clip(.03) / q[m])[:, None] * [1, 0, 1] + [0, 1, 0]
N = len(C); NB = N + 1; say("bubbles", N, "radius, small to large", np.percentile(R, [2, 50, 98]).round(3), "overlap left", np.percentile(o[o > 0], [50, 98]).round(4))
# ---------------------------------------------------------------- who owns which point
o0 = np.array([C[:, a].min() - R.max() * 1.2 for a in range(3)]) - 3 * H; n = np.ceil((np.array([(C[:, a] + R).max() for a in range(3)]) + .12 - o0) / H).astype(np.int64) + 4
@njit(parallel=True, fastmath=True, cache=True)
def own(o, n, h, C, R):
    L = np.zeros((n[0], n[1], n[2]), np.int32); G = np.zeros((n[0], n[1], n[2]), np.bool_); K = 8; m0, m1, m2 = (n[0] + K - 1) // K, (n[1] + K - 1) // K, (n[2] + K - 1) // K
    for a in prange(m0):
        near = np.empty(len(C), np.int64)
        for b in range(m1):
            for c in range(m2):
                x, y, z = o[0] + (a * K + 3.5) * h, o[1] + (b * K + 3.5) * h, o[2] + (c * K + 3.5) * h; q = 0
                for s in range(len(C)):
                    if ((C[s, 0] - x) ** 2 + (C[s, 1] - y) ** 2 + (C[s, 2] - z) ** 2) ** .5 < 1.35 * R[s] + 7 * h + .06: near[q] = s; q += 1
                for i in range(a * K, min(a * K + K, n[0])):
                    for j in range(b * K, min(b * K + K, n[1])):
                        for k in range(c * K, min(c * K + K, n[2])):
                            x, y, z = o[0] + i * h, o[1] + j * h, o[2] + k * h; bst = 1e9; w = 0; g = 1e9
                            for e in range(q):
                                s = near[e]; d2 = (C[s, 0] - x) ** 2 + (C[s, 1] - y) ** 2 + (C[s, 2] - z) ** 2; p = d2 - R[s] ** 2
                                if p < bst: bst = p; w = s + 1
                                f = d2 ** .5 - 1.10 * R[s] - .004
                                if f < g: g = f
                            L[i, j, k] = w; G[i, j, k] = g > 0
    return L, G
L, air = own(o0, n, H, C, R); lab, cnt = ndimage.label(air); big = np.bincount(lab.ravel()) > 4000; big[0] = False; L[big[lab]] = 0; say("owners", n, "rooms of air", big.sum()); del lab, air
m = n - 1; Q, A, B = [], [], []; vid = lambda I: (I[:, 0].astype(np.int64) * m[1] + I[:, 1]) * m[2] + I[:, 2]
for a in range(3):
    b, c = (a + 1) % 3, (a + 2) % 3; s0 = [slice(None)] * 3; s1 = [slice(None)] * 3; s0[a] = slice(0, -1); s1[a] = slice(1, None); la, lb = L[tuple(s0)], L[tuple(s1)]; I = np.stack(np.nonzero(la != lb), 1); I = I[(I[:, b] > 0) & (I[:, c] > 0) & (I[:, b] < m[b]) & (I[:, c] < m[c])]; q = []
    for db, dc in ((1, 1), (0, 1), (0, 0), (1, 0)): J = I.copy(); J[:, b] -= db; J[:, c] -= dc; q.append(vid(J))
    q = np.stack(q, 1); x, y = la[tuple(I.T)], lb[tuple(I.T)]; f = x > y; q[f] = q[f][:, ::-1]; Q.append(q); A.append(np.minimum(x, y)); B.append(np.maximum(x, y))
Q, A, B = map(np.concatenate, (Q, A, B)); A, B = A.astype(np.int64), B.astype(np.int64); u, inv = np.unique(Q, return_inverse=True); Q = inv.reshape(Q.shape).astype(np.int64); V = np.stack(np.unravel_index(u, m), 1) * H + o0 + H / 2; key = A * 1000000 + B
e = np.sort(np.concatenate([Q[:, [i, (i + 1) % 4]] for i in range(4)]), 1); ek = np.tile(key, 4); ue, ei = np.unique(e[:, 0] * len(V) + e[:, 1], return_inverse=True); E = np.stack([ue // len(V), ue % len(V)], 1); o_ = np.lexsort((ek, ei)); same = ei[o_][1:] == ei[o_][:-1]; dif = same & (ek[o_][1:] != ek[o_][:-1]); nk = np.ones(len(E), int); np.add.at(nk, ei[o_][1:][dif], 1); seam = E[nk >= 3]; deg = np.bincount(seam.ravel(), minlength=len(V)); say("quads", len(Q), "points", len(V), "seam edges", len(seam)); del L
# ---------------------------------------------------------------- the walls pull tight
sys.path.insert(0, "nest"); from soap import pull, corners, volumes as vol_
volumes = lambda V, Q, A, B: vol_(V, Q, A, B, NB)
if __name__ == "__main__":
    k = .3 / H; W = V * k; v0 = volumes(W, Q, A, B); v0[0] = 0; sg = np.sign(v0[v0 != 0]).mean(); say("sign of volumes", sg)
    if sg < 0: Q = Q[:, ::-1].copy(); v0 = -v0
    P = np.zeros(NB); cs, cq = corners(Q, len(V)); vol0 = np.maximum(v0, 0); U = np.zeros_like(W); vol = pull(W, P, Q, A, B, np.ones(len(Q)), np.arange(NB), vol0, np.ones(len(V)), ITS, .5, .35, seam, np.ones(len(seam)), 1., cs, cq, U, .85); ok = vol0 > 0; X = W / k; say("pulled tight, volumes kept to", np.percentile(np.abs(vol[ok] / vol0[ok] - 1), [50, 90, 99]).round(3), "moved", np.percentile(np.linalg.norm(X - V, axis=1), [50, 99.9]).round(3))
    c0 = (A == 0) & (B == 1); e = X[np.unique(Q[c0])]; i = np.argsort(np.hypot(e[:, 0], e[:, 2]))[:12]; y0 = e[i, 1].mean(); X[:, 1] -= y0; e = e - [0, y0, 0]; r = np.hypot(e[:, 0], e[:, 2]); f = r < .11; fit = np.linalg.lstsq(np.stack([np.ones(f.sum()), e[f, 0], e[f, 2], e[f, 0] ** 2, e[f, 2] ** 2, e[f, 0] * e[f, 2]], 1), e[f, 1], rcond=None)[0]; say("the wall at the origin was at y =", y0.round(4), "and reaches", r.max().round(3), "its shape y =", fit.round(3), "(1, x, z, xx, zz, xz)")
    d, _ = cKDTree(X[np.unique(seam)]).query(X, workers=8); uk, w = np.unique(key, return_inverse=True); full = Q * len(uk) + w[:, None]; u, inv = np.unique(full, return_inverse=True); save = lambda x: (x @ B_.T).astype(np.float32)
    np.savez(f"{OUT}/foam.npz", X=save(X), vi=(u // len(uk)).astype(np.int32), wall=(u % len(uk)).astype(np.int32), F=inv.reshape(Q.shape).astype(np.int32), ds=d.astype(np.float32), WA=(uk // 1000000).astype(np.int32), WB=(uk % 1000000).astype(np.int32), seam=seam.astype(np.int32), deg=deg.astype(np.int8), C=save(C - [0, y0, 0]), R=R.astype(np.float32), frame=B_, fit=fit, P=P.astype(np.float32), k=k); say("saved", len(uk), "walls", len(u), "points")
