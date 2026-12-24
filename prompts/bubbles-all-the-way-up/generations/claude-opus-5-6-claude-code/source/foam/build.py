"""One net for all times: the foam of still 1 with every wall that ever bursts, set into a wide sheet of suds.
PYTHONPATH=lib py/bin/python foam/build.py      reads out/foam_d.npz, writes out/foam/net.npz (millimetres, frame of still 1: seen from -y)
Fine cells (0.15 mm) where still 1 is, coarse ones (0.45 mm) around it, joined without a gap: every edge between two owners gives one face with the points of the cells round it, whatever their size."""
import sys, time, numpy as np
from numba import njit, prange
from scipy import ndimage
from scipy.spatial import cKDTree
from plan import POPS, RIM
t0 = time.time(); say = lambda *a: print(f"{time.time() - t0:5.1f}s", *a, flush=True); rng = np.random.default_rng(5)
z = np.load("out/foam_d.npz"); Cd, Rd, Vd = z["C"] * 1e3, z["R"] * 1e3, z["V"].astype(np.float64) * 1e3; nd = len(Rd); h, K = .15, 3; H = h * K
lo, hi = np.array([-30., 0., -19.]), np.array([30., 13., 19.]); o0 = lo - [0, 2.2, 0]; dims = np.ceil((hi - o0) / h).astype(int) + 1
# ---------------------------------------------------------------- bubbles round the piece of still 1: thrown in at random, then pushed apart until they lie close
dens = nd / (60. * 38.); n = int(dens * (np.pi * RIM ** 2 - 60 * 38)); p = rng.uniform(-RIM, RIM, (int(n * 1.6), 2)); p = p[(np.hypot(*p.T) < RIM) & ~((np.abs(p[:, 0]) < 29.5) & (np.abs(p[:, 1]) < 18.5))][:n]; R1 = rng.choice(Rd[6:], len(p)); C1 = np.stack([p[:, 0], rng.uniform(.5, 13., len(p)), p[:, 1]], 1)
C = np.r_[Cd, C1]; R = np.r_[Rd, R1]; free = np.arange(len(R)) >= nd
for it in range(260):
    t = cKDTree(C); a, b = t.query_pairs(2 * .86 * 4.0, output_type="ndarray").T; d = C[b] - C[a]; l = np.linalg.norm(d, axis=1) + 1e-9; o = .86 * (R[a] + R[b]) - l; k = o > 0; a, b, d, l, o = a[k], b[k], d[k], l[k], o[k]; wa = np.where(free[a], np.where(free[b], .5, 1.), 0.); wb = np.where(free[b], np.where(free[a], .5, 1.), 0.); u = d / l[:, None] * (o * .6)[:, None]; m = np.zeros_like(C); np.add.at(m, a, -u * wa[:, None]); np.add.at(m, b, u * wb[:, None]); C += m
    C[free, 1] = np.clip(C[free, 1] - .012, R[free] * .93 + .25 * (R[free] < 1.7), 13.2)
big = 2 * .86 * 5.4; say("bubbles", nd, "+", len(R) - nd, "still too close by at most", o.max().round(2))
@njit(parallel=True, fastmath=True)
def own(dims, o, h, C, R, lists, cnt):
    L = np.zeros((dims[0], dims[1], dims[2]), np.int32); F = np.zeros((dims[0], dims[1], dims[2]), np.bool_)
    for i in prange(dims[0]):
        x = o[0] + i * h; near = lists[i]
        for l in range(dims[2]):
            z = o[2] + l * h; few = np.empty(cnt[i], np.int64); m = 0
            for q in range(cnt[i]):
                k = near[q]
                if abs(C[k, 2] - z) < R[k] + 6.: few[m] = k; m += 1
            for j in range(dims[1]):
                y = o[1] + j * h; b = 1e9; w = 0; g = 1e9
                for q in range(m):
                    k = few[q]; d2 = (C[k, 0] - x) ** 2 + (C[k, 1] - y) ** 2 + (C[k, 2] - z) ** 2; p = d2 - R[k] ** 2
                    if p < b: b = p; w = k + 1
                    e = d2 ** .5 - 1.14 * R[k] - .10
                    if e < g: g = e
                L[i, j, l] = w; F[i, j, l] = g > 0
    return L, F
def label(dims, o, h, C, R):
    ix = [np.nonzero(np.abs(C[:, 0] - (o[0] + i * h)) < R + 6.)[0] for i in range(dims[0])]; cnt = np.array([len(w) for w in ix]); lists = np.zeros((dims[0], max(cnt.max(), 1)), np.int64)
    for i, w in enumerate(ix): lists[i, :len(w)] = w
    L, far = own(np.array(dims), o, h, C, R, lists, cnt); lab, _ = ndimage.label(far); L[lab == lab[dims[0] // 2, 0, dims[2] // 2]] = 0; return L
Ld = label(dims, o0, h, Cd, Rd); Lf = label(dims, o0, h, C, R); say("fine owners; changed by the new neighbours:", (Ld != Lf).mean().round(4))
# ---------------------------------------------------------------- the walls that burst: bubbles that exist only for a while
X = lambda: np.stack(np.meshgrid(*[o0[i] + np.arange(dims[i]) * h for i in range(3)], indexing="ij"), -1); G = X(); extra = []; NEW = {}
for e in POPS:
    n_ = len(R) + 1 + len(NEW)
    if e["kind"] == "split":                                              # a bubble of still 1 that used to be two
        b = e["of"]; m = Lf == b; c = G[m].mean(0); nn = np.array(e["normal"], float); nn /= np.linalg.norm(nn); s = (G - c) @ nn; bend = e.get("bend", 0.) * ((G - c) ** 2).sum(-1); m &= s + bend > e["off"]; Lf[m] = n_; NEW[e["name"]] = n_; say(e["name"], "splits", b, "share", (m.sum() / (Lf == b).sum()).round(2))
    if e["kind"] == "front":                                              # a small one that sits on the front
        x, zz = e["at"]; i, k = int(round((x - o0[0]) / h)), int(round((zz - o0[2]) / h)); j = int(np.argmax(Lf[i, :, k] > 0)); c = np.array([x, o0[1] + j * h - e["r"] * .42, zz]); m = (np.linalg.norm(G - c, axis=-1) < e["r"]) & (Lf == 0); Lf[m] = n_; NEW[e["name"]] = n_; say(e["name"], "sits on", int(Lf[i, j, k]), "voxels", int(m.sum()))
# ---------------------------------------------------------------- coarse owners all around, equal to the fine ones where they meet
c0 = np.array([2, 0, 1]); nf = np.array([396, 102, 252]); off = np.ceil((RIM + 6. - np.array([30., 0, 19.])) / H).astype(int); off[1] = 0; nc = nf // K + 2 * off; O = o0 + c0 * h - off * H; Lc = label(nc + 1, O, H, C, R); s = tuple(slice(off[i], off[i] + nf[i] // K + 1) for i in range(3)); Lf = Lf[2:2 + nf[0] + 1, 0:nf[1] + 1, 1:1 + nf[2] + 1]; Ld_ = Ld[2:2 + nf[0] + 1, 0:nf[1] + 1, 1:1 + nf[2] + 1]; Lc[s] = Lf[::K, ::K, ::K]; say("coarse owners", nc)
NF = int(np.prod(nf)); fid = lambda J: (J[:, 0].astype(np.int64) * nf[1] + J[:, 1]) * nf[2] + J[:, 2]; cid = lambda J: NF + (J[:, 0].astype(np.int64) * nc[1] + J[:, 1]) * nc[2] + J[:, 2]
def faces(L, n, fine):
    Q, A, B = [], [], []
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3; s0 = [slice(None)] * 3; s1 = [slice(None)] * 3; s0[a] = slice(0, -1); s1[a] = slice(1, None); la, lb = L[tuple(s0)], L[tuple(s1)]; I = np.stack(np.nonzero(la != lb), 1)
        if fine: I = I[(I[:, 1] > 0) & (I[:, 1] < n[1])] if a != 1 else I
        else:
            inside = np.ones(len(I), bool)                                # edges that lie in the closed fine box are done there
            for i in range(3): e = I[:, i] + (i == a); inside &= (I[:, i] >= off[i]) & (e <= off[i] + nf[i] // K)
            I = I[~inside]; I = I[(I[:, b] > 0) & (I[:, c] > 0) & (I[:, b] < n[b]) & (I[:, c] < n[c])]
        q = []
        for db, dc in ((1, 1), (0, 1), (0, 0), (1, 0)):
            J = I.copy(); J[:, b] -= db; J[:, c] -= dc
            if fine: o_ = ((J < 0) | (J >= n)).any(1); r = fid(J); r[o_] = cid(J[o_] // K + off); q.append(r)
            else: q.append(cid(J))
        q = np.stack(q, 1); x, y = la[tuple(I.T)], lb[tuple(I.T)]; f = x > y; q[f] = q[f][:, ::-1]; Q.append(q); A.append(np.minimum(x, y)); B.append(np.maximum(x, y))
    return map(np.concatenate, (Q, A, B))
Q1, A1, B1 = faces(Lf, nf, True); Q2, A2, B2 = faces(Lc, nc, False); Q, A, B = np.r_[Q1, Q2], np.r_[A1, A2].astype(np.int32), np.r_[B1, B2].astype(np.int32); u, inv = np.unique(Q, return_inverse=True); Q = inv.reshape(Q.shape).astype(np.int32); fine = u < NF; V = np.empty((len(u), 3)); V[fine] = np.stack(np.unravel_index(u[fine], nf), 1) * h + o0 + c0 * h + h / 2; V[~fine] = np.stack(np.unravel_index(u[~fine] - NF, nc), 1) * H + O + H / 2; say("faces fine", len(Q1), "coarse", len(Q2), "points", len(V))
# ---------------------------------------------------------------- where every point was in still 1
nD = dims - 1; ids = []
for a in range(3):
    b, c = (a + 1) % 3, (a + 2) % 3; s0 = [slice(None)] * 3; s1 = [slice(None)] * 3; s0[a] = slice(0, -1); s1[a] = slice(1, None); I = np.stack(np.nonzero(Ld[tuple(s0)] != Ld[tuple(s1)]), 1); I = I[(I[:, b] > 0) & (I[:, c] > 0) & (I[:, b] < nD[b]) & (I[:, c] < nD[c])]
    for db, dc in ((1, 1), (0, 1), (0, 0), (1, 0)): J = I.copy(); J[:, b] -= db; J[:, c] -= dc; ids.append((J[:, 0].astype(np.int64) * nD[1] + J[:, 1]) * nD[2] + J[:, 2])
ud = np.unique(np.concatenate(ids)); assert len(ud) == len(Vd), (len(ud), len(Vd)); J = np.stack(np.unravel_index(u[fine], nf), 1) + c0; g = (J[:, 0].astype(np.int64) * nD[1] + J[:, 1]) * nD[2] + J[:, 2]; i = np.minimum(np.searchsorted(ud, g), len(ud) - 1); hit = ud[i] == g; same = np.ones(len(J), bool); Lnow = Lf.copy()
for k_, v in NEW.items(): e = next(e for e in POPS if e["name"] == k_); Lnow[Lnow == v] = e.get("of", 0)
for c in np.ndindex(2, 2, 2): j = J - c0 + np.array(c); same &= Lnow[tuple(j.T)] == Ld_[tuple(j.T)]
known = np.zeros(len(V), bool); fi = np.nonzero(fine)[0]; k = hit & same; known[fi[k]] = True; start = V.copy(); V[fi[k]] = Vd[i[k]]; e = np.minimum.reduce([V[:, 0] + 29.4, 29.4 - V[:, 0], V[:, 2] + 18.4, 18.4 - V[:, 2]]); core = np.where(known, np.clip((e - 1.5) / 4., 0, 1), 0.); core = core * core * (3 - 2 * core); say("points known from still 1:", int(known.sum()), "of", len(Vd))
key = A.astype(np.int64) * 100000 + B; e = np.sort(np.concatenate([Q[:, [i, (i + 1) % 4]] for i in range(4)]), 1).astype(np.int64); ek = np.tile(key, 4); good = e[:, 0] != e[:, 1]; e, ek = e[good], ek[good]; ue, ei = np.unique(e[:, 0] * len(V) + e[:, 1], return_inverse=True); E = np.stack([ue // len(V), ue % len(V)], 1); o = np.lexsort((ek, ei)); sm = ei[o][1:] == ei[o][:-1]; dif = sm & (ek[o][1:] != ek[o][:-1]); nk = np.ones(len(E), int); np.add.at(nk, ei[o][1:][dif], 1); seam = E[nk >= 3]; deg = np.bincount(seam.ravel(), minlength=len(V)); say("seam edges", len(seam))
back = V[:, 1] > hi[1] - 1.2
np.savez("out/foam/net0.npz", Lf=Lf, cell=u, V=V, Q=Q, A=A, B=B, fine=fine, known=known, core=core, back=back, seam=seam.astype(np.int32), deg=deg.astype(np.int16), C=C, R=R, new=np.array([NEW[e["name"]] for e in POPS if e["name"] in NEW], np.int32), names=np.array([e["name"] for e in POPS if e["name"] in NEW])); say("saved")
