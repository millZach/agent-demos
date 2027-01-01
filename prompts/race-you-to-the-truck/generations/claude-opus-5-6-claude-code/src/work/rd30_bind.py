"""rd30_bind.py: clothes on the skeleton: weights, rest lengths, threads and their colours, reach of every point.  bind(who, what) -> dictionary (kept in cache/rd30/bind_*.npz)"""
import numpy as np, os, rd30_kin as K; from scipy.spatial import cKDTree; import scipy.sparse as sp
D = "/root/collie/cache/rd30/"
def edges(f4, f3):
    e = np.concatenate([f4[:, [0, 1]], f4[:, [1, 2]], f4[:, [2, 3]], f4[:, [3, 0]]] + ([f3[:, [0, 1]], f3[:, [1, 2]], f3[:, [2, 0]]] if len(f3) else [])); e.sort(1); u, c = np.unique(e, axis=0, return_counts=True); return u, c
def colour(C, n):
    m = [0] * n; col = np.empty(len(C), int)
    for i, q in enumerate(C.tolist()):
        b = 0
        for a in q: b |= m[a]
        k = 0
        while b >> k & 1: k += 1
        col[i] = k; b = 1 << k
        for a in q: m[a] |= b
    o = np.argsort(col, kind="stable"); return o, np.concatenate([[0], np.cumsum(np.bincount(col))])
def bind(who, what, new=False):
    f = D + "bind_%s_%s.npz" % (who, what); g = D + "quad_%s_%s.npz" % (who, what)
    if os.path.exists(f) and not new and os.path.getmtime(f) > os.path.getmtime(g): return dict(np.load(f))
    z = np.load(g); v, f4, f3 = z["v"].astype(float), z["f4"], z["f3"]; B = K.Body(who); n = len(v); ix = B.ix; w = who == "woman"; J = B.J; S = lambda *q: B.W[:, [i for b, i in ix.items() if any(b.startswith(x) for x in q)]].sum(1)
    # weights: from the nearest skin, sleeves only from arms, trunk only from the trunk; then smoothed over the cloth
    arm, leg = S("upperarm", "lowerarm", "wrist", "meta", "finger"), S("upperleg", "lowerleg", "foot"); W0 = B.W.copy()
    for q in "RL":
        W0[:, ix["lowerarm02." + q]] += W0[:, [i for b, i in ix.items() if b.endswith("." + q) and b[:4] in ("wris", "meta", "fing")]].sum(1); W0[:, [i for b, i in ix.items() if b.endswith("." + q) and b[:4] in ("wris", "meta", "fing")]] = 0; W0[:, ix["lowerleg02." + q]] += W0[:, ix["foot." + q]]; W0[:, ix["foot." + q]] = 0
    nk = [ix[b] for b in ("neck02", "neck03", "head")]; W0[:, ix["neck01"]] += W0[:, nk].sum(1); W0[:, nk] = 0
    side = np.sign(v[:, 0]); W = np.zeros((n, B.nb)); ok = (B.v[:, 2] < J("neck03")[2] + .02)
    if what == "shorts": ok &= arm < .05; same = lambda q: ok & (B.v[:, 0] * q > -.004)
    else: ok &= leg < .7; same = lambda q: ok & (B.v[:, 0] * q > -.03)
    for q in (1, -1):
        m = side * q >= 0; b = np.where(same(q))[0]; t = cKDTree(B.v[b]); d, i = t.query(v[m], k=10); wt = 1 / (d + .006) ** 3; wt /= wt.sum(1)[:, None]; W[m] = (W0[b][i] * wt[..., None]).sum(1)
    e, cnt = edges(f4, f3); A = sp.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); A = sp.diags(1 / np.asarray(A.sum(1)).ravel()) @ A
    for _ in range(9 if what == "jacket" else 5): W = .5 * W + .5 * (A @ W)
    o = np.argsort(-W, 1)[:, :6]; wt = np.take_along_axis(W, o, 1); wt /= wt.sum(1)[:, None]
    # threads: along the four-sided mesh, its diagonals, and a stiffness against bending over every crossing
    diag = np.concatenate([f4[:, [0, 2]], f4[:, [1, 3]]]); ln = lambda c: np.linalg.norm(v[c[:, 0]] - v[c[:, 1]], axis=1); nb = [[] for _ in range(n)]; [(nb[a].append(b), nb[b].append(a)) for a, b in e.tolist()]; border = np.zeros(n, bool); be = e[cnt == 1]; border[be] = True; fs = [set() for _ in range(n)]
    for k, q in enumerate(f4.tolist()): [fs[a].add(k) for a in q]
    bend = []
    for a in range(n):
        if len(nb[a]) == 4 and not border[a]:
            p = nb[a][0]; op = [q for q in nb[a][1:] if not (fs[p] & fs[q])]
            if len(op) == 1: r = [q for q in nb[a][1:] if q != op[0]]; bend += [(p, a, op[0]), (r[0], a, r[1])]
        elif border[a] and len(nb[a]) == 3:
            q = [b for b in nb[a] if (min(a, b), max(a, b)) in set(map(tuple, be.tolist()))] if False else [b for b in nb[a] if border[b]]
            if len(q) == 2: bend.append((q[0], a, q[1]))
    bend = np.array(bend); h0 = np.linalg.norm(v[bend[:, 1]] - (v[bend].sum(1)) / 3, axis=1)
    o1, c1 = colour(e, n); o2, c2 = colour(diag, n); o3, c3 = colour(bend, n)
    # borders: which opening
    bl, seen = np.full(n, -1), set(); adj = {}
    for a, b in be.tolist(): adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    loops = []
    for a in adj:
        if a in seen: continue
        st, l = [a], []; seen.add(a)
        while st:
            x = st.pop(); l.append(x)
            for y in adj[x]:
                if y not in seen: seen.add(y); st.append(y)
        bl[l] = len(loops); loops.append(l)
    lc = np.array([v[l].mean(0) for l in loops]); print(who, what, "loops", [(len(l), c.round(2).tolist()) for l, c in zip(loops, lc)], "colours", len(c1) - 1, len(c2) - 1, len(c3) - 1, "valence4 %.3f" % np.mean([len(q) == 4 for q in nb]))
    L1 = ln(e).copy(); eb = cnt == 1; dist = lambda l: cKDTree(v[l]).query(v)[0]; r = np.full(n, .06); rs = np.ones(len(e)); part = np.zeros(n, int); ds = np.full(n, 9.0)
    if what == "jacket":
        cu = []; rs[:] = 1.055 if w else 1.055; r = np.where((v[:, 1] < .05) & (np.abs(v[:, 0]) < .24), .095, r)      # room for the air under the back
        for q_ in "RL":                                                    # sleeves are cut longer than the arm: they pile up in rings
            S_, E_, W_ = J("upperarm01." + q_), J("lowerarm01." + q_), J("wrist." + q_); m_ = v[e].mean(1); dv_ = (v[e[:, 1]] - v[e[:, 0]]) / (L1[:, None] + 1e-9)
            for a_, b_ in ((S_, E_), (E_, W_)): u_ = (b_ - a_) / np.linalg.norm(b_ - a_); t_ = (m_ - a_) @ u_ / np.linalg.norm(b_ - a_); d_ = np.linalg.norm(m_ - a_ - np.clip(t_, 0, 1)[:, None] * (b_ - a_), axis=1); on_ = (t_ > .12) & (t_ < 1.0) & (d_ < .11) & (np.abs(m_[:, 0]) > J("upperarm01.R")[0] + .02); rs[on_] = 1.055 + .055 * np.abs(dv_[on_] @ u_) ** 2
        for l, c in zip(loops, lc):
            if len(l) < 12: continue
            d = dist(l); nm = "collar" if c[2] > J("upperarm01.R")[2] else "hem" if abs(c[0]) < .1 else "cuff"
            if nm == "collar": r = np.minimum(r, .009 + .40 * d); dcol = d
            if nm == "cuff": r = np.minimum(r, .006 + .30 * d); rs[(d[e] < .014).all(1)] = .97; cu.append(d)
            if nm == "hem": rs[(d[e] < .070).all(1)] = 1.09; rs[(d[e] < .014).all(1)] = .95 if w else .96; r = np.minimum(r, .070 + .3 * d); cu.append(d + .01)
        top = np.clip((v[:, 2] - J("upperarm01.R")[2] + .02) / .06, 0, 1) * (np.abs(v[:, 0]) < J("upperarm01.R")[0] + .02); r = r * (1 - top) + np.minimum(r, .028) * top
    elif w: r[:] = .011; rs[:] = .955; r = np.minimum(r, .11); hm = [l for l, c in zip(loops, lc) if abs(c[0]) > .05]; [rs.__setitem__((dist(l)[e] < .012).all(1), .93) for l in hm]
    else:
        for l, c in zip(loops, lc):
            if len(l) > 12 and abs(c[0]) < .05: d = dist(l); r = np.minimum(r, .007 + .35 * d); rs[(d[e] < .03).all(1)] = .96; hz = J("pelvis")[2] - .01; r = np.where(d > .03, r + .03, r); r = np.minimum(r, .010 + .5 * np.clip(hz + .035 - v[:, 2], 0, None))
    out = dict(v=v, f4=f4, f3=f3, e=e[o1], eL=(L1 * rs)[o1], ec=c1, s=diag[o2], sL=ln(diag)[o2], sc=c2, b=bend[o3], bh=h0[o3], bc=c3, wi=o.astype(np.int32), ww=wt.astype(np.float32), r=r.astype(np.float32), border=bl, lc=lc); np.savez(f, **out); return out
if __name__ == "__main__":
    import sys; bind(sys.argv[1], sys.argv[2], True)
