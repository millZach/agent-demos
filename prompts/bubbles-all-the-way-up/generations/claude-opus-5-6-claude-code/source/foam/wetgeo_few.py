"""Water in the seams, as in real suds: a small ball (radius r) rolls inside every bubble; where it cannot reach there is water.
PYTHONPATH=lib py/bin/python lead/wetgeo.py name r_mm grid_mm x0,x1,y0,y1,z0,z1 [fine=2] [thin=.7] [new name] [wide=0]   reads out/foam_<name>.npz, writes out/wet_<name>.npz: water mesh and the walls without their wet edges
The line on which the ball's middle runs while it touches two walls at once is computed exactly (by Newton steps against both walls), and the water is cut out on a finer grid near the seams only: otherwise the seams look like strings of beads."""
import sys, time, numpy as np
from numba import njit, prange
from scipy.spatial import cKDTree
name, r, h = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); box = np.array([float(x) for x in sys.argv[4].split(",")]).reshape(3, 2); T = 14; FINE = int(sys.argv[5]) if len(sys.argv) > 5 else 2; h2 = h / FINE; THIN = (float(sys.argv[6]) if len(sys.argv) > 6 else .7) * h2; NEW = sys.argv[7] if len(sys.argv) > 7 else name      # where the water is thinner than THIN on each side of the wall, it counts as wall
t0 = time.time(); say = lambda *a: print(f"{time.time() - t0:5.1f}s", *a, flush=True)
z = np.load(f"out/foam_{name}.npz"); V = z["V"].astype(np.float64) * 1e3; Q, A, B = z["Q"], z["A"].astype(np.int64), z["B"].astype(np.int64)
pad = 2 * r + .3; c = V[Q].mean(1); near = ((c > box[:, 0] - pad) & (c < box[:, 1] + pad)).all(1); Qn, An, Bn = Q[near].astype(np.int64), A[near], B[near]; uw, wall = np.unique(An * 100000 + Bn, return_inverse=True)
q = V[Qn]; fn = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); full = Qn * len(uw) + wall[:, None]; u, inv = np.unique(full, return_inverse=True); inv = inv.reshape(Qn.shape); vn = np.stack([np.bincount(inv.ravel(), np.repeat(fn[:, k], 4), len(u)) for k in range(3)], 1); vn /= np.linalg.norm(vn, axis=1)[:, None] + 1e-20; qn = vn[inv]; S, SN = [], []
for a in (.17, .5, .83):
    for b in (.17, .5, .83): k = ((1 - a) * (1 - b), a * (1 - b), a * b, (1 - a) * b); S.append(sum(q[:, i] * k[i] for i in range(4))); SN.append(sum(qn[:, i] * k[i] for i in range(4)))
S = np.concatenate(S); SN = np.concatenate(SN); SN /= np.linalg.norm(SN, axis=1)[:, None] + 1e-20; SW = np.tile(wall, 9); say("wall samples", len(S)); tree = cKDTree(S.astype(np.float32), leafsize=24, balanced_tree=False, compact_nodes=False); say("tree")
# ---------- the lines on which the ball touches two walls
seam = z["seam"].astype(np.int64); m = V[seam].mean(1); seam = seam[((m > box[:, 0] - r * 2) & (m < box[:, 1] + r * 2)).all(1)]; N = len(V); sc = np.sort(np.minimum(seam[:, 0], seam[:, 1]) * N + np.maximum(seam[:, 0], seam[:, 1]))
qa = Qn.ravel(); qb = np.roll(Qn, -1, 1).ravel(); code = np.minimum(qa, qb) * N + np.maximum(qa, qb); i = np.minimum(np.searchsorted(sc, code), len(sc) - 1); on = sc[i] == code; o = np.argsort(i[on], kind="stable"); grp = i[on][o]; face = np.repeat(np.arange(len(Qn)), 4)[on][o]; start = np.searchsorted(grp, np.arange(len(sc) + 1)); say("seam edges", len(sc))
@njit
def sectors(sc, N, start, face, V, cen, A, B, wall, r, sub):
    out = []; ids = []
    for e in range(len(sc)):
        a, b = sc[e] // N, sc[e] % N; t = V[b] - V[a]; t = t / (np.sqrt((t * t).sum()) + 1e-12)
        for x in range(start[e], start[e + 1]):
            for y in range(x + 1, start[e + 1]):
                f, g = face[x], face[y]
                if wall[f] == wall[g]: continue
                X = -1
                if A[f] == A[g] or A[f] == B[g]: X = A[f]
                elif B[f] == A[g] or B[f] == B[g]: X = B[f]
                if X < 0: continue
                for s in range(sub):
                    p = V[a] + (V[b] - V[a]) * ((s + .5) / sub); u = cen[f] - p; v = cen[g] - p; u = u - (u * t).sum() * t; v = v - (v * t).sum() * t; u = u / (np.sqrt((u * u).sum()) + 1e-12); v = v / (np.sqrt((v * v).sum()) + 1e-12); w = u + v; l = np.sqrt((w * w).sum())
                    if l < .12: continue
                    k = r / max(np.sqrt(max((1 - (u * v).sum()) / 2, 0.)), .45) / l; out.append((p[0] + w[0] * k, p[1] + w[1] * k, p[2] + w[2] * k)); ids.append((wall[f], wall[g], 1 if X == B[f] else -1, 1 if X == B[g] else -1))
    return out, ids
cen = V[Qn].mean(1); C, I = sectors(sc, N, start, face, V, cen, An, Bn, wall, r, 4); C = np.array(C); I = np.array(I); say("places on the lines", len(C))
@njit(parallel=True)
def step(C, idx, I, S, SN, SW, r, TG):
    n = len(C); bad = np.zeros(n, np.bool_); err = np.zeros(n)
    for m in prange(n):
        a = b = -1
        for k in range(idx.shape[1]):
            s = idx[m, k]
            if s >= len(S): break
            if a < 0 and SW[s] == I[m, 0]: a = s
            if b < 0 and SW[s] == I[m, 1]: b = s
            if a >= 0 and b >= 0: break
        if a < 0 or b < 0: bad[m] = True; continue
        na = SN[a] * I[m, 2]; nb = SN[b] * I[m, 3]; ra = r - ((C[m] - S[a]) * na).sum(); rb = r - ((C[m] - S[b]) * nb).sum(); g = (na * nb).sum(); det = 1 - g * g; err[m] = max(abs(ra), abs(rb))
        if det < .02: bad[m] = True; continue
        l = det ** .5; TG[m, 0] = (na[1] * nb[2] - na[2] * nb[1]) / l; TG[m, 1] = (na[2] * nb[0] - na[0] * nb[2]) / l; TG[m, 2] = (na[0] * nb[1] - na[1] * nb[0]) / l
        x, y = (ra - g * rb) / det, (rb - g * ra) / det; d = x * na + y * nb; l = np.sqrt((d * d).sum())
        if l > .35 * r: d = d * (.35 * r / l)
        C[m] += d
    return bad, err
for it, k in enumerate((160, 96, 64, 48)):
    keep = []; E = []; TG = np.zeros_like(C)
    for s in range(0, len(C), 250000):
        _, idx = tree.query(C[s:s + 250000].astype(np.float32), k=k, distance_upper_bound=2.2 * r, workers=T); part = C[s:s + 250000]; bad, err = step(part, idx, I[s:s + 250000], S, SN, SW, r, TG[s:s + 250000]); C[s:s + 250000] = part; keep.append(~bad); E.append(err)
    keep = np.concatenate(keep); E = np.concatenate(E)[keep]; C, I, TG = C[keep], I[keep], TG[keep]; say("  Newton", it, "left", len(C), "distance off by, half and most:", np.percentile(E, [50, 98]).round(4))
@njit(parallel=True)
def even(C, TG, gs, RR):
    """every line made even: a gentle curve laid through its own points within RR, so the water does not ripple along the seam. Also returns how strongly the line bends"""
    U = C.copy(); D = TG.copy(); K = np.zeros(len(C))
    for g in prange(len(gs) - 1):
        M = np.zeros((3, 3)); Y = np.zeros((3, 3)); p = np.zeros(3)
        for i in range(gs[g], gs[g + 1]):
            M[:] = 0; Y[:] = 0; m = 0; lo = hi = 0.; R = RR[i]
            for j in range(gs[g], gs[g + 1]):
                d0, d1, d2 = C[j, 0] - C[i, 0], C[j, 1] - C[i, 1], C[j, 2] - C[i, 2]; q = (d0 * d0 + d1 * d1 + d2 * d2) / (R * R)
                if q >= 1: continue
                t = (d0 * TG[i, 0] + d1 * TG[i, 1] + d2 * TG[i, 2]) / R; e = (1 - q) ** 2; p[0], p[1], p[2] = 1., t, t * t; m += 1; lo = min(lo, t); hi = max(hi, t)
                for a in range(3):
                    for b in range(3): M[a, b] += e * p[a] * p[b]
                    Y[a, 0] += e * p[a] * d0; Y[a, 1] += e * p[a] * d1; Y[a, 2] += e * p[a] * d2
            if m < 8 or hi - lo < .5: continue
            M[2, 2] += .02 * M[0, 0] * (4. if min(hi, -lo) < .3 else .05); X = np.linalg.solve(M, Y); l = np.sqrt((X[1] * X[1]).sum())
            if l < .3 * R or (X[0] * X[0]).sum() > .0064: continue
            U[i] = C[i] + X[0]; D[i] = X[1] / l; a0, a1, a2 = X[1, 1] * X[2, 2] - X[1, 2] * X[2, 1], X[1, 2] * X[2, 0] - X[1, 0] * X[2, 2], X[1, 0] * X[2, 1] - X[1, 1] * X[2, 0]; K[i] = 2 * np.sqrt(a0 * a0 + a1 * a1 + a2 * a2) / l ** 3
    return U, D, K
lo, hi = np.minimum(I[:, 0], I[:, 1]), np.maximum(I[:, 0], I[:, 1]); f = I[:, 0] < I[:, 1]; key = (lo.astype(np.int64) * len(uw) + hi) * 4 + np.where(f, I[:, 2] > 0, I[:, 3] > 0) * 2 + np.where(f, I[:, 3] > 0, I[:, 2] > 0); good = E < .02; C, TG, E, key = C[good], TG[good], E[good], key[good]; o_ = np.argsort(key, kind="stable"); C, TG, E, key = C[o_], TG[o_], E[o_], key[o_]; gs = np.concatenate(([0], np.nonzero(np.diff(key))[0] + 1, [len(key)]))
C0 = C; C, TG, K = even(C, TG, gs, np.full(len(C), .42)); WIDE = float(sys.argv[8]) if len(sys.argv) > 8 else 0.      # second pass, off for the five stills (1.1 makes long straight seams a little cleaner): far along straight seams, never more than .55 of the bend
if WIDE: C, TG, K = even(C, TG, gs, np.clip(.55 / np.maximum(K, 1e-6), .42, WIDE)); say("bends, radius in mm:", np.percentile(1 / np.maximum(K, 1e-6), [5, 50, 95]).round(2))
say("lines", len(gs) - 1, "made even; moved by, half and most:", np.percentile(np.linalg.norm(C - C0, axis=1), [50, 98]).round(4)); d1, _ = tree.query(C.astype(np.float32), workers=T); ok = (d1 > r - .015) & (E < .02); C, TG = C[ok], TG[ok]; tc = cKDTree(C.astype(np.float32), leafsize=24); say("exact places", len(C))
def middle(X):
    """for each point: the ball's middle nearest to it on the exact lines, and how far away it is"""
    d, i = tc.query(X.astype(np.float32), distance_upper_bound=1.5 * r, workers=T); far = i >= len(C); i = np.where(far, 0, i); c = C[i] + TG[i] * np.clip(((X - C[i]) * TG[i]).sum(1), -.019, .019)[:, None]; d = np.linalg.norm(X - c, axis=1); d[far] = 9.; return c, d
# ---------- everywhere else: where the ball just fits, on the coarse grid
o = box[:, 0]; n = np.ceil((box[:, 1] - o) / h).astype(int) + 1; ax = [(o[i] + np.arange(n[i]) * h).astype(np.float32) for i in range(3)]; P = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3); say("grid", n, len(P))
D, _ = tree.query(P, distance_upper_bound=r + 1.8 * h, workers=T); D = np.minimum(D, r + 1.8 * h).reshape(n).astype(np.float32); say("distance to walls"); L = [C.astype(np.float32)]
for a in range(3):
    s0 = [slice(None)] * 3; s1 = [slice(None)] * 3; s0[a] = slice(0, -1); s1[a] = slice(1, None); d0, d1 = D[tuple(s0)], D[tuple(s1)]; i = np.stack(np.nonzero((d0 < r) != (d1 < r)), 1); x, y = d0[tuple(i.T)], d1[tuple(i.T)]
    p = o + i * h; p[:, a] += h * (r - x) / (y - x); L.append(p.astype(np.float32))
L = np.concatenate(L); t2 = cKDTree(L, leafsize=24, balanced_tree=False, compact_nodes=False); say("ball centres", len(L)); need = np.nonzero(D.ravel() < r)[0]; e, _ = t2.query(P[need], distance_upper_bound=2.6 * r, workers=T); w = np.full(D.size, -r, np.float32); w[need] = np.minimum(e, 2.6 * r) - r; w = w.reshape(n); del P; say("water field", (w > 0).mean().round(4))
# ---------- finer near the seams only
from scipy.ndimage import binary_dilation
m = w > -.35 * h; m = m[:-1, :-1, :-1] | m[1:, :-1, :-1] | m[:-1, 1:, :-1] | m[:-1, :-1, 1:] | m[1:, 1:, :-1] | m[1:, :-1, 1:] | m[:-1, 1:, 1:] | m[1:, 1:, 1:]; m = binary_dilation(m); n2 = (n - 1) * FINE + 1; w2 = np.full(n2, -r, np.float32); q = np.stack(np.nonzero(m), 1); g = np.stack(np.meshgrid(*[np.arange(FINE + 1)] * 3, indexing="ij"), -1).reshape(-1, 3)
mk = np.zeros(n2, bool)
for k in g: mk[tuple((q * FINE + k).T)] = True
j = np.stack(np.nonzero(mk), 1); del mk; e, _ = t2.query((o + j * h2).astype(np.float32), distance_upper_bound=2.6 * r, workers=T); w2[tuple(j.T)] = np.minimum(e, 2.6 * r) - r; w, n, hc, h = w2, n2, h, h2; eps = .10 * h; say("fine field", n, "points looked at", len(j))
@njit(parallel=True)
def nets(w, n, eps):
    """surface nets: one point per cell that the surface crosses"""
    idx = np.full((n[0] - 1, n[1] - 1, n[2] - 1), -1, np.int32); cnt = np.zeros(n[0] - 1, np.int64)
    for i in prange(n[0] - 1):
        m = 0
        for j in range(n[1] - 1):
            for k in range(n[2] - 1):
                s = 0
                for a in range(2):
                    for b in range(2):
                        for c in range(2): s += w[i + a, j + b, k + c] > eps
                if s != 0 and s != 8: idx[i, j, k] = m; m += 1
        cnt[i] = m
    off = np.concatenate((np.zeros(1, np.int64), np.cumsum(cnt))); V = np.zeros((off[-1], 3), np.float32)
    for i in prange(n[0] - 1):
        for j in range(n[1] - 1):
            for k in range(n[2] - 1):
                if idx[i, j, k] >= 0:
                    x = y = z = 0.; m = 0
                    for a in range(2):
                        for b in range(2):
                            p, q = w[i, j + a, k + b] - eps, w[i + 1, j + a, k + b] - eps
                            if (p > 0) != (q > 0): x += p / (p - q); y += a; z += b; m += 1
                            p, q = w[i + a, j, k + b] - eps, w[i + a, j + 1, k + b] - eps
                            if (p > 0) != (q > 0): x += a; y += p / (p - q); z += b; m += 1
                            p, q = w[i + a, j + b, k] - eps, w[i + a, j + b, k + 1] - eps
                            if (p > 0) != (q > 0): x += a; y += b; z += p / (p - q); m += 1
                    v = idx[i, j, k] + off[i]; idx[i, j, k] = v; V[v, 0] = i + x / m; V[v, 1] = j + y / m; V[v, 2] = k + z / m
    return idx, V
idx, W = nets(w, n, eps); F = []; ins = w > eps
for a in range(3):
    b, cc = (a + 1) % 3, (a + 2) % 3; s0 = [slice(None)] * 3; s1 = [slice(None)] * 3; s0[a] = slice(0, -1); s1[a] = slice(1, None); la, lb = ins[tuple(s0)], ins[tuple(s1)]; I = np.stack(np.nonzero(la != lb), 1); I = I[(I[:, b] > 0) & (I[:, cc] > 0) & (I[:, b] < n[b] - 1) & (I[:, cc] < n[cc] - 1)]; k = []
    for db, dc in ((1, 1), (0, 1), (0, 0), (1, 0)): J = I.copy(); J[:, b] -= db; J[:, cc] -= dc; k.append(idx[tuple(J.T)])
    k = np.stack(k, 1); f = ~la[tuple(I.T)]; k[f] = k[f][:, ::-1]; F.append(k)
F = np.concatenate(F).astype(np.int64); W = o + W * h; say("water", len(W), "points", len(F), "faces")
@njit
def neighbours(F, n):
    c = np.zeros(n + 1, np.int64)
    for k in range(len(F)):
        for i in range(4): c[F[k, i] + 1] += 2
    for i in range(n): c[i + 1] += c[i]
    p = c[:-1].copy(); N = np.empty(c[-1], np.int32)
    for k in range(len(F)):
        for i in range(4): a = F[k, i]; N[p[a]] = F[k, (i + 1) & 3]; N[p[a] + 1] = F[k, (i + 3) & 3]; p[a] += 2
    return c, N
@njit(parallel=True)
def smooth(V, c, N, its):
    n = len(V); U = V.copy()
    for it in range(its):
        lam = .5 if it % 2 == 0 else -.52
        for i in prange(n):
            k = c[i + 1] - c[i]
            if k == 0: U[i] = V[i]; continue
            for j in range(3):
                s = 0.
                for q in range(c[i], c[i + 1]): s += V[N[q], j]
                U[i, j] = V[i, j] + lam * (s / k - V[i, j])
        V, U = U, V
    return V
W = smooth(W, *neighbours(F, len(W)), 60); c, d = middle(W); k = np.abs(d - r) < 1.3 * h; W[k] = c[k] + (W[k] - c[k]) * (r / d[k])[:, None]; say("smoothed; laid exactly on the rolling ball:", k.mean().round(3))
from scipy.ndimage import map_coordinates
# which way the surface looks: exactly from the rolling ball; towards its paper-thin edge it turns into the wall's own direction, so the water begins without a step
q = W[F]; fn = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); wn = np.stack([np.bincount(F.ravel(), np.repeat(fn[:, k_], 4), len(W)) for k_ in range(3)], 1); wn /= np.linalg.norm(wn, axis=1)[:, None] + 1e-20; ex = (c - W) / r; ex /= np.linalg.norm(ex, axis=1)[:, None] + 1e-20; turn = np.sign(np.median((wn[k] * ex[k]).sum(1))); say("faces look out:", turn); wn = np.where(k[:, None], ex * turn, wn)
_, i = tree.query(W.astype(np.float32), distance_upper_bound=5 * THIN + .05, workers=T); none = i >= len(S); i = np.where(none, 0, i); tw = np.where(none, 5 * THIN, np.minimum(np.abs(((W - S[i]) * SN[i]).sum(1)), 5 * THIN)); f = SN[i] * (np.sign(((W - S[i]) * SN[i]).sum(1)) * turn)[:, None]; m = np.clip((tw / THIN - 1.) / 2.2, 0, 1); m = np.where(none | ((f * wn).sum(1) < .5), 1., m * m * (3 - 2 * m))[:, None]; wn = f * (1 - m) + wn * m; wn /= np.linalg.norm(wn, axis=1)[:, None] + 1e-20
wv = map_coordinates(w, ((V - o) / h).T, order=1, mode="constant", cval=-r); k = wv > .5 * h; c, d = middle(V[k]); wv[k] = np.where(d < 1.5 * r, np.minimum(d - r, 1.6 * r), wv[k]); out = ((V < box[:, 0]) | (V > box[:, 1])).any(1); wv[out] = -r; keep = ~(wv[Q] > 1.8 * THIN).all(1); say("walls kept", keep.mean().round(3))
np.savez(f"out/new_wet_{NEW}.npz", V=(V * 1e-3).astype(np.float32), Q=Q[keep], A=A[keep].astype(np.int32), B=B[keep].astype(np.int32), inw=(wv / THIN).astype(np.float32), W=(W * 1e-3).astype(np.float32), tw=(tw / THIN).astype(np.float32), wn=wn.astype(np.float32), F=F.astype(np.int32), seam=z["seam"], deg=z["deg"], C=z["C"], R=z["R"]); import os; os.replace(f"out/new_wet_{NEW}.npz", f"out/wet_{NEW}.npz"); say("saved")
