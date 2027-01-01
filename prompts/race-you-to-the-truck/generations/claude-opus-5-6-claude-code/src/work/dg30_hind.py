"""dg30_hind.py skin | merge : fuller hind legs and tail on top of the finished dog; everything else keeps every point and every hair.
skin : lower thigh, hock, middle foot, paws and their claws get fuller -> dg30_skin_h.npz (with wr = where hair is exchanged), dg30_parts_h.npz
merge: old coat outside that place + new hair (ONLY=hind dg30_fur.py) inside it -> dg30_coat_h.npz"""
import numpy as np, sys; from scipy.sparse import coo_matrix, diags; from scipy.spatial import cKDTree
import dg30_body as D; from dg30_body import *
W_ = "/root/collie/cache/dg30_source/work/"; sm = lambda x: (lambda q: q * q * (3 - 2 * q))(np.clip(x, 0, 1))
def rest_of(X, W): return np.einsum("nb,nbi->ni", W, np.einsum("bji,nbj->nbi", R0, X[:, None] - Q0[None]) + REST[None])
def fuller(V, W):
    """how far every point moves (bind pose)"""
    d = np.zeros_like(V); X = rest_of(V, W)
    for S in ("Left", "Right"):
        K, H, E = [np.array(RA[S + q], float) for q in ("Leg", "Foot", "Foot_end")]; wl, wf = W[:, BI[S + "Leg"]], W[:, BI[S + "Foot"]]; wb = wl + wf; i = np.where(wb > .25)[0]; x = X[i]; a = (wf[i] / wb[i])[:, None]
        def rad(P, Q): m = Q - P; l = np.linalg.norm(m); m = m / l; t = (x - P) @ m; return t / l, x - P - t[:, None] * m
        t1, r1 = rad(K, H); t2, r2 = rad(H, E); d1 = r1 * (np.interp(t1, [0, .12, .35, .62, .84, 1.0], [1, 1.12, 1.36, 1.66, 1.50, 1.20]) - 1)[:, None]; d2 = r2 * (np.interp(t2, [0, .18, .5, .85], [1.14, 1.32, 1.34, 1.24]) - 1)[:, None]; dp = (x - E) * .22; wp = sm((t2 - .78) / .22)[:, None]
        d[i] += (d1 * (1 - a) + (d2 * (1 - wp) + dp * wp) * a) * sm((wb[i] - .25) / .5)[:, None]
    return np.einsum("nb,nbi->ni", W, np.einsum("bij,nj->nbi", R0, d))
if sys.argv[1] == "skin":
    Z = dict(np.load(W_ + "dg30_skin.npz")); V, F, W = Z["V"].astype(float), Z["F"], Z["W"].astype(float); n = len(V); nm = Z["name"].astype(str)
    for S in ("Left", "Right"):          # the middle foot hangs on its own bone alone, otherwise it loses its thickness in flight
        b_ = BI[S + "Foot"]; J_ = np.array(Q0[b_], float); A_ = R0[b_] @ (np.array(RA[S + "Foot_end"], float) - np.array(RA[S + "Foot"], float)); q_ = ((V - J_) @ A_) / (A_ @ A_); pu = sm((q_ - .02) / .14) * (Z["group"] == 0) * (W[:, b_] > .5) * (q_ < .8) * (np.linalg.norm(V - J_ - q_[:, None] * A_, axis=1) < .03); print("HIND %s rebound %d points, other bones held at most %.2f" % (S, (pu > 0).sum(), (1 - W[pu > 0, b_]).max())); W = W * (1 - pu)[:, None]; W[:, b_] += pu * (1 - W.sum(1)) / np.maximum(pu, 1e-9)
    X = rest_of(V, W); e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); M = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); M = diags(1 / np.asarray(M.sum(1)).ravel()) @ M
    d = fuller(V, W); hk = np.zeros(n); RIM = []
    for S in ("Left", "Right"): P_, Q_ = np.array(RA[S + "Foot"], float), np.array(RA[S + "Foot_end"], float); qf = ((X - P_) @ (Q_ - P_)) / ((Q_ - P_) @ (Q_ - P_)); hk = np.maximum(hk, sm((.040 - np.linalg.norm(X - P_, axis=1)) / .018) * (1 - sm((qf + .04) / .12)) * (Z["group"] == 0)); ip_ = 2 + [str(b) for b in Z["paws"]].index(S + "Foot"); ax_ = P_ + np.clip(qf, -1, 2)[:, None] * (Q_ - P_); RIM.append((Z["group"] == ip_, qf, ax_))
    V2 = V + d
    for _ in range(40): V2 = V2 + (M @ V2 - V2) * (hk * .6)[:, None]          # the heel no longer a bare knob
    for m_, qf, ax_ in RIM: rr = rest_of(V2, W) - ax_; rn = np.linalg.norm(rr, axis=1); up = np.clip(.0141 * sm((qf - .02) / .15) - rn, 0, .0065) * (Z["group"] == 0) * (rn < .03) * (qf < .60); V2 = V2 + np.einsum("nb,nbi->ni", W, np.einsum("bij,nj->nbi", R0, rr / (rn + 1e-9)[:, None] * up[:, None])); r_ = np.einsum("nb,nbi->ni", W, np.einsum("bij,nj->nbi", R0, X + 0 * ax_ - ax_)); V2 = V2 - r_ * (.30 * (1 - sm((qf - .29) / .08)) * m_)[:, None]          # the open rim of the finer paw skin stays hidden inside the leg
    mv = np.linalg.norm(V2 - V, axis=1); fn = np.cross(V2[F[:, 1]] - V2[F[:, 0]], V2[F[:, 2]] - V2[F[:, 0]]); N = np.zeros((n, 3)); [np.add.at(N, F[:, j], fn) for j in range(3)]; N = nrm(N); N0 = Z["N"].astype(float); N *= np.sign(np.median((N * N0).sum(1))); mk = mv > 1e-6; N2 = np.where(mk[:, None], N, N0)
    # ---- where hair is exchanged
    wr = np.zeros(n); RT, R1, R2 = [np.array(RA[q], float) for q in ("Tail", "Tail1", "Tail1_end")]; td = nrm(R2 - R1); TP = np.array([RT, R1, R2, R2 + td * .060 + A(0, -.010, .003), R2 + td * .115 + A(0, -.034, .010), R2 + td * .165 + A(0, -.066, .022), R2 + td * .186 + A(0, -.084, .030)]); TL = np.r_[0, np.cumsum(np.linalg.norm(np.diff(TP, axis=0), axis=1))]; tt = np.linspace(0, TL[-1], 200); u = (tt[cKDTree(np.stack([np.interp(tt, TL, TP[:, i]) for i in range(3)], 1)).query(X)[1]] - TL[1]) / (TL[-1] - TL[1]); wr = np.where(nm == "tail", 1 - sm((u - .52) / .24), wr)
    for S in ("Left", "Right"):
        U, K = np.array(RA[S + "UpLeg"], float), np.array(RA[S + "Leg"], float); sU = ((X - U) @ (K - U)) / ((K - U) @ (K - U)); kn = np.linalg.norm(X - K, axis=1)
        for q, w in ((S + "UpLeg", sm((sU - .25) / .30)), (S + "hams", sm((sU - .30) / .30)), (S + "flank", sm((.13 - kn) / .05))): wr = np.where(nm == q, w, wr)
        wr = np.where((nm == S + "Leg") | (nm == S + "achilles") | (nm == S + "heel") | np.char.startswith(nm, S + "Foot"), 1, wr)
    for _ in range(4): wr = M @ wr
    wr = np.where(wr < .004, 0, wr); print("HIND points moved %d, most %.1f mm; moved points where hair is not fully exchanged: %d (most %.2f mm)" % (mk.sum(), 1000 * mv.max(), (mk & (wr < .98)).sum(), 1000 * mv[wr < .98].max()))
    assert abs(W.sum(1) - 1).max() < 1e-4; Z.update(W=W.astype(Z["W"].dtype), V=V2.astype(Z["V"].dtype), N=N2.astype(Z["N"].dtype)); np.savez(W_ + "dg30_skin_h.npz", wr=wr.astype(np.float32), **Z); P = dict(np.load(W_ + "dg30_parts.npz")); dv = fuller(P["V"].astype(float), P["W"].astype(float)); print("HIND claw points moved", (np.linalg.norm(dv, axis=1) > 1e-6).sum()); P["V"] = (P["V"] + dv).astype(P["V"].dtype); np.savez(W_ + "dg30_parts_h.npz", **P)
else:
    S = np.load(W_ + "dg30_skin_h.npz"); H, G = np.load(W_ + "dg30_coat.npz"), np.load(W_ + "dg30_coat_hair.npz"); F, wr = S["F"], S["wr"].astype(float); rng = np.random.default_rng(77); at = lambda C: (C["bc"] * wr[F[C["tri"]]]).sum(1); k0 = at(H) <= rng.random(len(H["cnt"])); k0 |= H["rad"] > .00016; k1 = G["rad"] < .00016; per = [q for q in H.files if len(H[q]) == len(H["cnt"]) and q not in ("vcol", "vwet")]; DV = S["V"].astype(float) - np.load(W_ + "dg30_skin.npz")["V"]; dh = (H["bc"][:, :, None] * DV[F[H["tri"]]]).sum(1); HP = {q: H[q] for q in H.files}; HP["pts"] = (H["pts"] + np.repeat(dh, H["cnt"], axis=0)).astype(H["pts"].dtype); H = type("C", (dict,), {"files": list(HP)})(HP); print("HIND kept hairs moved along %d" % (k0 & (np.abs(dh).max(1) > 1e-6)).sum()); out = {q: H[q] for q in H.files}; B = []
    for C, k in ((H, k0), (G, k1)): of = np.r_[0, np.cumsum(C["cnt"])]; B.append((C, k, of))
    # no new hair may run under the new skin: every point gets its height over the nearest skin, rising along the hair
    G = {q: G[q] for q in G.files}; Vn, Nn = S["V"].astype(float), S["N"].astype(float); m_ = np.where((wr > 0) & (S["name"].astype(str) != "tail"))[0]; tr = cKDTree(Vn[m_]); hi_ = S["name"].astype(str)[F[G["tri"], 0]] != "tail"; pi_ = np.repeat(hi_, G["cnt"]); st_ = np.r_[0, np.cumsum(G["cnt"])][:-1]; j_ = np.arange(len(pi_)) - np.repeat(st_, G["cnt"]); P_ = G["pts"].astype(float); Lh = np.repeat(np.linalg.norm(P_[st_ + G["cnt"] - 1] - P_[st_], axis=1), G["cnt"]); s_ = j_ / np.repeat(G["cnt"] - 1, G["cnt"]) * Lh; rn_ = np.repeat(rng.uniform(.7, 1.3, len(st_)), G["cnt"]); k_ = np.where(pi_ & (j_ > 0))[0]; before = None
    for it in range(3):
        D_, I_ = tr.query(P_[k_], k=8, workers=6); h_ = ((P_[k_][:, None] - Vn[m_][I_]) * Nn[m_][I_]).sum(2); h_ = np.where(D_ < np.maximum(.012, D_[:, :1] * 1.3), h_, 9); w_ = h_.argmin(1); r_ = np.arange(len(k_)); hmin = h_[r_, w_]; want = np.minimum(.0006 + .24 * s_[k_], .0045) * rn_[k_]; lift = np.clip(want - hmin, 0, .012) * (D_[:, 0] < .020)
        if it == 0: before = (hmin[D_[:, 0] < .02] < 0).mean()
        P_[k_] += Nn[m_][I_[r_, w_]] * lift[:, None]
    print("HIND new hair points under the skin: %.1f%% before, %.2f%% after" % (100 * before, 100 * (hmin[D_[:, 0] < .02] + lift[D_[:, 0] < .02] < 0).mean())); G["pts"] = P_.astype(np.float32); f0 = F[G["tri"], 0]; rt = (G["bc"][:, :, None] * S["V"].astype(float)[F[G["tri"]]]).sum(1)
    for i, b in enumerate([str(x) for x in S["paws"]]):          # dark hock and pale foot meet hair by hair, not at a line (colours that are there already)
        if not b.endswith("Foot"): continue
        b_ = BI[b]; J_ = np.array(Q0[b_], float); A_ = R0[b_] @ (np.array(RA[b + "_end"], float) - np.array(RA[b], float)); q_ = ((rt - J_) @ A_) / (A_ @ A_); near = np.linalg.norm(rt - J_ - q_[:, None] * A_, axis=1) < .035; g_ = S["group"][f0]; up, lo = np.where(near & (g_ == 0) & (q_ > .0) & (q_ < .40))[0], np.where(near & (g_ == 2 + i) & (q_ > .28) & (q_ < .62))[0]; hi = np.where(near & (g_ == 0) & (q_ > .10) & (q_ < .26))[0]; c0 = {k: G[k].copy() for k in ("col", "rgh", "ior")}
        t_ = up[rng.random(len(up)) < .5 * sm((q_[up] + .02) / .34)]; fr = rng.choice(lo, len(t_)); u_ = lo[rng.random(len(lo)) < .5 * (1 - sm((q_[lo] - .28) / .30))]; fu = rng.choice(hi, len(u_))
        for k in c0: G[k] = G[k].copy(); G[k][t_] = c0[k][fr]; G[k][u_] = c0[k][fu]
        print("HIND", b, "hairs that swapped colour", len(t_), len(u_), "mean above %s below %s" % (c0["col"][hi].mean(0).round(3), c0["col"][lo].mean(0).round(3)))
    B[1] = (G,) + B[1][1:]; R = {q: [] for q in per + ["pts", "fac"]}
    for c in (4, 6, 9):
        for C, k, of in B:
            i = np.where(k & (C["cnt"] == c))[0]; ix = (of[i][:, None] + np.arange(c)).ravel(); [R[q].append(C[q][i]) for q in per]; [R[q].append(C[q][ix]) for q in ("pts", "fac")]
    out.update({q: np.concatenate(v) for q, v in R.items()}); print("HIND hairs kept %d of %d, new %d, now %d, points %d" % (k0.sum(), len(k0), k1.sum(), len(out["cnt"]), len(out["pts"]))); np.savez(W_ + "dg30_coat_h.npz", **out)
