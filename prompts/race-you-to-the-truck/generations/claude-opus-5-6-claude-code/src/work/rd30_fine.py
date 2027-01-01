"""rd30_fine.py who [f0 f1] [tag] [key=value] : the small sharp folds. The simulated jacket (smoothed) is divided once more (four times the points); on it lies a second sheet that wants to keep its full length
and is held near the first one: wherever cloth is too long it buckles into small folds. Processor only. In: sim_<who>_jacket.npy, out: fine_<who><tag>.npy (int8, .1 mm along the normal), up_<who>.npz (how the fine points follow from the coarse ones)"""
import sys, os, time; sys.path.insert(0, "/root/collie/work"); os.environ.get("KIN") and sys.path.insert(0, os.environ["KIN"]); import numpy as np, scipy.sparse as sp, warp as wp, ride, rd30_kin as K, rd30_bind as G; from scipy.spatial import cKDTree
wp.config.quiet = True; wp.init(); wp.set_device("cpu"); D = "/root/collie/cache/rd30/"; v3 = wp.vec3; who = sys.argv[1]; num = [a for a in sys.argv[2:] if a.lstrip("-").isdigit()]; tag = next((a for a in sys.argv[2:] if a.startswith("_")), ""); P = dict(it=40, bend=.22, pull=.0015, out=.0125, inn=.009, ex=.10, src=tag); [P.__setitem__(a.split("=")[0], a.split("=")[1] if a.startswith("src") else float(a.split("=")[1])) for a in sys.argv[2:] if "=" in a]
B = K.Body(who); Z = G.bind(who, "jacket"); v, f4, n = Z["v"].astype(float), Z["f4"], len(Z["v"]); w = who == "woman"
def divide(v, f4):
    """Catmull-Clark: matrix from coarse to fine points, borders as a curve of their own"""
    n, m = len(v), len(f4); e = np.concatenate([f4[:, [0, 1]], f4[:, [1, 2]], f4[:, [2, 3]], f4[:, [3, 0]]]); es = np.sort(e, 1); u, inv, cnt = np.unique(es, axis=0, return_inverse=True, return_counts=True); inv = inv.ravel(); ne = len(u); F = sp.csr_matrix((np.full(4 * m, .25), (np.repeat(np.arange(m), 4), f4.ravel())), (m, n)); fe = np.tile(np.arange(m), 4)
    bd = cnt == 1; EM = sp.csr_matrix((np.full(2 * ne, .5), (np.repeat(np.arange(ne), 2), u.ravel())), (ne, n)); EF = sp.csr_matrix((np.ones(4 * m), (inv, fe)), (ne, m)); E = sp.diags(np.where(bd, 1.0, .5)) @ EM + sp.diags(np.where(bd, 0.0, .25)) @ EF @ F
    VF = sp.csr_matrix((np.ones(4 * m), (f4.ravel(), np.repeat(np.arange(m), 4))), (n, m)); k = np.asarray(VF.sum(1)).ravel(); VE = sp.csr_matrix((np.ones(2 * ne), (u.ravel(), np.repeat(np.arange(ne), 2))), (n, ne)); ke = np.asarray(VE.sum(1)).ravel(); vb = np.zeros(n, bool); vb[u[bd]] = True
    I = sp.identity(n, format="csr"); Vi = sp.diags(1 / k ** 2) @ VF @ F + sp.diags(2 / (ke * k)) @ VE @ EM + sp.diags((k - 3) / k) @ I; BE = VE @ sp.diags(bd.astype(float)); Vb = .5 * I + .25 * BE @ EM; V_ = sp.diags((~vb).astype(float)) @ Vi + sp.diags(vb.astype(float)) @ Vb
    U = sp.vstack([V_, E, F]).tocsr(); q = inv.reshape(4, m).T; a, b, c, d = f4.T; ab, bc, cd, da = (n + q).T; g = n + ne + np.arange(m); return U, np.concatenate([np.c_[a, ab, g, da], np.c_[ab, b, bc, g], np.c_[g, bc, c, cd], np.c_[da, g, cd, d]]).astype(np.int32), np.r_[vb, bd, np.zeros(m, bool)]
U, ff, fb = divide(v, f4); N = U.shape[0]; vf = U @ v; print(who, "coarse", n, "fine", N, "row sums", float(abs(U.sum(1) - 1).max()).__round__(9), flush=True)
o = np.zeros((N, 24), np.int32); wt = np.zeros((N, 24), np.float32)
for i in range(N): a, b = U.indptr[i], U.indptr[i + 1]; c = np.argsort(-np.abs(U.data[a:b]))[:24]; o[i, :len(c)] = U.indices[a:b][c]; wt[i, :len(c)] = U.data[a:b][c] / U.data[a:b][c].sum()
# lengths: the pattern of the coarse cloth, a little more where jackets pile up
e, cnt = G.edges(ff, np.zeros((0, 3), int)); diag = np.concatenate([ff[:, [0, 2]], ff[:, [1, 3]]]); ln = lambda c: np.linalg.norm(vf[c[:, 0]] - vf[c[:, 1]], axis=1); ce = cKDTree(v[Z["e"]].mean(1)); ratio = Z["eL"] / np.linalg.norm(v[Z["e"][:, 0]] - v[Z["e"][:, 1]], axis=1); J = B.J; mid = vf[e].mean(1); _, near = ce.query(mid, k=4); rs = ratio[near].mean(1)
S = lambda q: (np.isin(Z["wi"], [i for b, i in B.ix.items() if b.startswith(q)]) * Z["ww"]).sum(1); aw = U @ S(("upperarm", "lowerarm", "wrist")); g = lambda x, c, s: np.exp(-(np.linalg.norm(x - c, axis=1) / s) ** 2); ab = np.abs(vf) * [1, 0, 0] + vf * [0, 1, 1]; Sh, El, Wr = J("upperarm01.R"), J("lowerarm01.R"), J("wrist.R"); lp = [np.where(Z["border"] == i)[0] for i in range(len(Z["lc"]))]; lc = Z["lc"]; ring = lambda f: np.concatenate([l for l, c in zip(lp, lc) if len(l) > 12 and f(c)]); dist = lambda l: cKDTree(v[l]).query(vf)[0]; hem, cuf, col = [dist(ring(f)) for f in (lambda c: abs(c[0]) < .1 and c[2] < Sh[2], lambda c: abs(c[0]) >= .1, lambda c: abs(c[0]) < .1 and c[2] > Sh[2])]
more = P["ex"] * (1 + 1.1 * g(ab, El, .10) + 1.0 * g(ab, Sh + [-.02, 0, -.10], .11) + .8 * np.exp(-(hem / .06) ** 2) + .7 * np.exp(-(cuf / .05) ** 2) + .5 * np.exp(-((vf[:, 2] - J("pelvis")[2] - .16) / .07) ** 2) * (aw < .5)); more = np.where(col < .055, .25 * more, more); 
def field(sc, seed, k=1):                                                  # a smooth random field over the cloth, about -1..1
    r_ = np.random.default_rng(seed); Q_ = r_.normal(size=(24, 3)); Q_ /= np.linalg.norm(Q_, axis=1)[:, None]; ph = r_.uniform(0, 6.28, 24); fr = r_.uniform(.6, 1.5, 24); return np.cos((vf @ Q_.T) * (6.28 / sc * fr) + ph).sum(1) / np.sqrt(12)
pat = np.clip(.35 + .75 * field(.16, 3) + .55 * field(.07, 5), 0, 2.2)                # surplus in patches, none in between
n0_ = None; ax1 = np.stack([field(.22, 11), field(.22, 12), field(.22, 13)], 1); arm_ = np.where((aw > .5)[:, None], K.nz((El - Sh) * 1.0) * np.c_[np.sign(vf[:, 0]), np.ones(N), np.ones(N)], np.array([[0, 0, 1.0]])); ax1 = K.nz(arm_ * 1.1 + ax1 * .9)      # mostly folds across the length, turned at random
de = (vf[e[:, 1]] - vf[e[:, 0]]) / (ln(e)[:, None] + 1e-9); al = np.einsum("ij,ij->i", de, K.nz(ax1[e].mean(1))) ** 2; more = more * pat; L = ln(e) * rs * (1 + more[e].mean(1) * (.15 + 1.5 * al)); L = np.where((cuf[e] < .013).all(1) | (hem[e] < .013).all(1), ln(e) * rs * .985, L); Ls = ln(diag) * 1.05
bn = []; nb = [[] for _ in range(N)]; [(nb[a].append(b), nb[b].append(a)) for a, b in e.tolist()]; fs = [set() for _ in range(N)]; [fs[a].add(k) for k, q in enumerate(ff.tolist()) for a in q]
for a in range(N):
    if len(nb[a]) == 4 and not fb[a]:
        p = nb[a][0]; op = [q for q in nb[a][1:] if not (fs[p] & fs[q])]
        if len(op) == 1: r = [q for q in nb[a][1:] if q != op[0]]; bn += [(p, a, op[0]), (r[0], a, r[1])]
bn = np.array(bn); o1, c1 = G.colour(e, N); o2, c2 = G.colour(diag, N); o3, c3 = G.colour(bn, N); print("threads", len(e), "colours", len(c1) - 1, len(c2) - 1, len(c3) - 1, flush=True)
seam = np.minimum(1, .25 + np.minimum(hem, np.minimum(cuf, col)) / .03); zipd = np.where((vf[:, 1] > 0) & (aw < .5), np.abs(vf[:, 0]), 1); seam *= np.clip(.25 + zipd / .02, 0, 1); A1 = lambda a: wp.array(np.asarray(a, np.float32), dtype=float); A3 = lambda a: wp.array(np.asarray(a, np.float32), dtype=v3); AI = lambda a: wp.array(np.asarray(a, np.int32), dtype=int)
@wp.kernel
def stretch(x: wp.array(dtype=v3), c: wp.array2d(dtype=int), L: wp.array(dtype=float), o: int, k: float, kc: float):
    i = wp.tid() + o; a = c[i, 0]; b = c[i, 1]; d = x[b] - x[a]; l = wp.length(d) + 1.0e-9; e = l - L[i]; q = k
    if e < 0.0: q = kc
    m = d * (0.5 * q * e / l); x[a] = x[a] + m; x[b] = x[b] - m
@wp.kernel
def bendk(x: wp.array(dtype=v3), c: wp.array2d(dtype=int), o: int, k: float):
    i = wp.tid() + o; a = c[i, 0]; m = c[i, 1]; b = c[i, 2]; d = (x[a] + x[b]) * .5 - x[m]; q = d * k; x[m] = x[m] + q; x[a] = x[a] - q * .5; x[b] = x[b] - q * .5
@wp.kernel
def hold(x: wp.array(dtype=v3), y: wp.array(dtype=v3), n: wp.array(dtype=v3), s: wp.array(dtype=float), pull: float, lo: float, hi: float):
    i = wp.tid(); d = x[i] - y[i]; h = wp.dot(d, n[i]); t = d - n[i] * h; l = wp.length(t); m = .0035 * s[i]
    if l > m: t = t * (m / l)
    h = wp.clamp(h * (1.0 - pull), -lo * s[i], hi * s[i]); x[i] = y[i] + t + n[i] * h
Ce, Cs, Cb = [wp.array(q.astype(np.int32), dtype=int) for q in (e[o1], diag[o2], bn[o3])]; Le, LS = A1(L[o1]), A1(Ls[o2]); SE = A1(seam); tau = np.asarray(ride.C.tau, float); wi, ww = Z["wi"], Z["ww"]; tri = np.concatenate([ff[:, [0, 1, 2]], ff[:, [0, 2, 3]]]); fn = np.cross(vf[tri[:, 1]] - vf[tri[:, 0]], vf[tri[:, 2]] - vf[tri[:, 0]]); c = vf[tri].mean(1); sg = 1 if ((c - [0, .02, 0])[:, :2] * fn[:, :2])[np.abs(c[:, 0]) < .2].sum() > 0 else -1
def normal(x): a, b, c_, d = x[ff[:, 0]], x[ff[:, 1]], x[ff[:, 2]], x[ff[:, 3]]; q = np.cross(c_ - a, d - b); r = np.stack([np.bincount(ff.T.ravel(), np.tile(q[:, i], 4), N) for i in range(3)], 1) * sg; return r / (np.linalg.norm(r, axis=1)[:, None] + 1e-12)
ej = Z["e"]; A_ = sp.coo_matrix((np.ones(2 * len(ej)), (np.r_[ej[:, 0], ej[:, 1]], np.r_[ej[:, 1], ej[:, 0]])), (n, n)).tocsr(); SMO = float(os.environ.get("SMO", ".7")); SM = sp.identity(n) * (1 - SMO) + sp.diags(SMO / np.maximum(np.asarray(A_.sum(1)).ravel(), 1)) @ A_
Q = np.load(D + "sim_%s_jacket%s.npy" % (who, P["src"]), mmap_mode="r"); f0, f1 = (int(num[0]), int(num[1])) if len(num) > 1 else (0, len(Q)); base = f0 if P["src"] else 0; res = np.zeros((f1 - f0, N), np.int8); XF = []; h = None; t0 = time.time(); X = A3(np.zeros((N, 3))); SMQ = np.zeros((f1 - f0, n, 3), np.int16)
for f in range(f0, f1):
    a = K.lerp_args(who, float(np.interp(f / 30, tau, np.arange(ride.N)))); a["tau"] = f / 30; Po = B.solve(a); oo = Po["p"] - np.einsum("bij,bj->bi", Po["R"], B.h); A = np.einsum("nk,nkij->nij", ww, Po["R"][wi]); xc = np.einsum("nij,nj->ni", A, v + SM @ (Q[f - base] / 200000.)) + np.einsum("nk,nkj->nj", ww, oo[wi]); y = U @ xc; nn = normal(y); Y, NN = A3(y), A3(nn)
    if h is None: rng = np.random.default_rng(4); h = .0012 * rng.normal(size=N); td = np.zeros((N, 3)); its = 160
    X.assign(np.asarray(y + nn * h[:, None], np.float32)); 
    for it in range(int(its)):
        for C_, L_, c_, k, kc in ((Cs, LS, c2, .10, .02), (Ce, Le, c1, .95, .95)):
            for j in range(len(c_) - 1): wp.launch(stretch, int(c_[j + 1] - c_[j]), [X, C_, L_, int(c_[j]), k, kc])
        if it % 2 == 0:
            for j in range(len(c3) - 1): wp.launch(bendk, int(c3[j + 1] - c3[j]), [X, Cb, int(c3[j]), P["bend"]])
        wp.launch(hold, N, [X, Y, NN, SE, P["pull"], P["inn"], P["out"]])
    its = P["it"]; x = X.numpy(); h_ = ((x - y) * nn).sum(1); h = h_ if f == f0 else .72 * h_ + .28 * h; res[f - f0] = np.clip(np.round(h * 10000), -127, 127)
    if (f - f0) % 100 == 0: print("  at", f, "%.0f s" % (time.time() - t0), "height mm: spread %.2f, 1..99 %% %.1f %.1f" % (h.std() * 1000, *np.percentile(h, [1, 99]) * 1000), flush=True)
    SMQ[f - f0] = np.round(np.clip(SM @ (Q[f - base] / 200000.), -.16, .16) * 200000)
    if P.get("x"): XF.append((y + nn * h[:, None]).astype(np.float32))
np.save(D + "fine_%s%s.npy" % (who, tag), res); np.save(D + "sm_%s%s.npy" % (who, tag), SMQ); np.savez(D + "up_%s.npz" % who, idx=o, wt=wt, f4=ff, v=vf, sg=sg, border=fb); d = np.diff(res.astype(int), axis=0); print("done %.0f s" % (time.time() - t0), "change per picture mm: mean %.2f, 99 %% %.2f" % (np.abs(d).mean() / 10, np.percentile(np.abs(d), 99) / 10))
if XF: np.save(D + "finex_%s%s.npy" % (who, tag), np.array(XF))
