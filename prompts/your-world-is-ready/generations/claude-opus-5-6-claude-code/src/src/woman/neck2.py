"""Neck of the yawn (lead, 30 December 01:10 UTC). The net with the open mouth was built with raised shoulders that leave the neck right below the jaw: in motion they stood out like a shelf over the collar.
So while she yawns BOTH nets are there: the head of the yawn, and the neck of the closed net (its collar.py works well). What the yawn's net has of neck and shoulders goes into the inside of that neck,
the head of the closed net shrinks to a small ball behind the throat. Along the line where they meet, the yawn's skin is laid onto the other one, so there is no step.
  once per pair of nets:  ./W -p -m 1 -t 2 src/woman/neck2.py      -> cache/woman/take/neck2_<points up>_<points click>.npz ; numpy only for moving.py"""
import os, sys
import numpy as np
D = "/root/worlds/cache/woman/take"; ROUNDS = 150


def ss(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def path(nu, nc): return f"{D}/neck2_{nu}_{nc}.npz"


class Neck2:
    def __init__(s, nu, nc):
        z = np.load(path(nu, nc)); s.g, s.o, s.c = z["g"][:, None], z["o"], z["c"][:, None]; s.iu = np.flatnonzero((z["g"] > 0) | (np.abs(z["o"]).max(1) > 1e-6)); s.ic = np.flatnonzero(z["c"] > 0); s.b, s.nb, s.nw, s.wb = z["b"], z["nb"], z["nw"][..., None], z["wb"][:, None]; s.b2, s.nb2, s.nw2, s.wb2 = z["b2"], z["nb2"], z["nw2"][..., None], z["wb2"][:, None]
    def stay(s, f): return s.g[:, 0][f].min(1) < .999
    def up(s, p, j):
        """the yawn's net: neck and shoulders into the inside of the neck, at most 2.4 cm from its middle line, under the jaw 4.5: a shallow hollow"""
        i = s.iu; q = p[i].astype(float) + s.o[i] @ np.asarray(j["Rh"]).T; A = np.asarray(j["C7"], float); d = np.asarray(j["C1"], float) - A; u = (q - A) @ d / (d @ d); r = q - A - u[:, None] * d; n = np.linalg.norm(r, axis=1)[:, None] + 1e-9; m = A + np.clip(u, -.1, 1.05)[:, None] * d + r / n * np.minimum(n, .024 + .021 * ss(.55, .90, u)[:, None]); p[i] = q + s.g[i] * (m - q)
        for _ in range(ROUNDS): p[s.b] += s.wb * ((p[s.nb] * s.nw).sum(1) - p[s.b])                      # under the jaw, where skin goes from the outside to the inside: a smooth web without creases
        return p
    def click(s, p, j):
        """the closed net while she yawns: only the neck stays, the head becomes a small ball behind the throat"""
        i = s.ic; q = p[i].astype(float); m = np.asarray(j["C1"], float) + np.asarray(j["Rh"]) @ [0, .004, -.004]; p[i] = q + s.c[i] * .90 * (m - q)
        for _ in range(ROUNDS // 2): p[s.b2] += s.wb2 * ((p[s.nb2] * s.nw2).sum(1) - p[s.b2])
        return p


def make(full=False):
    sys.path.insert(0, "/root/worlds/src")
    from woman import env
    from scipy.spatial import cKDTree
    import scipy.sparse as sp
    from woman import pose, jaw, take
    N = {}
    for n in ("click", "up"):
        h = np.load(f"{env.CACHE}/head_{n}.npz"); J = pose.at(n)
        if full: i, f = np.arange(len(h["v"])), h["f"]
        else: q = np.load(f"{D}/low_head_{n}_0.220.npz"); i, f = q["i"], q["f"]
        r = h["rest"][i].astype(float); v = h["v"][i].astype(float); a = pose.numbers(n)["jaw"]; w = np.array(jaw.carry(r, v, J, a, n)); f = np.asarray(f)[:, :3].astype(int); e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); A = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(r),) * 2).tocsr(); A = ((A + A.T) > 0).astype(float); A = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
        N[n] = dict(r=r, v=v, f=f, w=w, A=A, jaw=a, J=J, inv=[np.linalg.inv(x) for x in (fr(J["Rh"], J["head"]), fr(J["Rn"], J["C7"]), fr(J["Rc"], J["T12"]))])
    U, K = N["up"], N["click"]; wj = jaw.closing(U["r"], U["jaw"], U["J"]); q0 = jaw.jawed(U["r"], -U["jaw"], wj); bary = np.array([(1, 0, 0), (0, 1, 0), (0, 0, 1), (.5, .5, 0), (0, .5, .5), (.5, 0, .5), (1 / 3, 1 / 3, 1 / 3)])
    def surface(V, F):
        T = V[F]; n_ = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n_ /= np.linalg.norm(n_, axis=1)[:, None] + 1e-20; return cKDTree(np.einsum("bk,fkc->fbc", bary, T).reshape(-1, 3)), np.repeat(n_, len(bary), 0)
    def onto(T, q, reach):
        """the way from q along the normal to the surface, and how far away the surface is at all"""
        t, n_ = T; d, j = t.query(q, distance_upper_bound=reach); ok = np.isfinite(d); j = np.where(ok, j, 0); away = q - t.data[j]; h = (away * n_[j]).sum(1); return -h[:, None] * n_[j] * ok[:, None], np.where(ok, d, reach)
    def edge(q):
        """where the head ends (head space, jaw closed): under the chin, along the jaw, under the hairline"""
        y = q[:, 1]; return np.where(y < -30, -100 + (-30 - y) * .60, -100.) - 19 * ss(-34, -16, y)
    def box(q, low):
        """underside of the chin and of the jaw between its two sides: it belongs to the head, although neck and chest carry a part of it"""
        return ss(45, 37, np.abs(q[:, 0])) * ss(-42, -30, q[:, 1]) * ss(36, 28, q[:, 1]) * ss(-6, 6, q[:, 2] - edge(q) - low)
    x, y, z = q0.T; _, d = onto(surface(K["r"], K["f"]), q0, 60.); chin = ss(50, 42, np.abs(x)) * ss(-28, -12, y) * ss(36, 28, y); fw = ss(-45, -20, y)
    for _ in range(4): d = U["A"] @ d
    tube = ss(2.5 + 2.5 * fw, 6. + 3 * fw, d) * ss(-52, -62, z) * (1 - chin); g = np.maximum(1 - np.maximum(ss(.45, .90, U["w"][0]) * (1 - ss(32, 40, y) * ss(-62, -76, z)), box(q0, -8.)), tube)
    for _ in range(14): g = U["A"] @ g
    g = ss(.22, .72, g)                                                    # a smooth line round the neck instead of a ragged one
    g = np.where(g > .995, 1, np.where(g < .005, 0, g)); un = cKDTree(q0[g > .35]); e, _ = un.query(K["r"]); bk = box(K["r"], 0.); c = np.maximum(ss(8, 22, e) * ss(.5, .8, K["w"][0]), ss(2, 9, e) * bk)
    for _ in range(8): c = K["A"] @ c
    c = np.where(c > .995, 1, np.where(c < .005, 0, c)); eu, _ = un.query(q0); band = np.flatnonzero((eu < 26) & (np.abs(x) < 90) & (z > -130)); H = np.load(f"{D}/hoodie_take.npz"); first = int(H["first"]); tq = np.load(f"{D}/tuck_head_click.npy", mmap_mode="r"); si = np.load(f"{D}/skin_head_click.npz")["i"]; O, W = np.zeros((len(q0), 3)), np.zeros(len(q0))
    for t in (8.82, 8.92, 9.05, 9.2, 9.45, 9.8, 10.1, 10.3, 10.42):
        J = take.at(t); jn = take.numbers(t)["jaw"]; Ms = [fr(J["Rh"], J["head"]), fr(J["Rn"], J["C7"]), fr(J["Rc"], J["T12"])]; P = {}
        for n, V in (("click", K["v"]), ("up", U["v"] + (jaw.jawed(U["r"], jn - U["jaw"], wj) - U["r"]) @ U["J"]["Rh"].T * 1e-3)): M = [m @ q for m, q in zip(Ms, N[n]["inv"])]; P[n] = sum(N[n]["w"][b][:, None] * (V @ M[b][:3, :3].T + M[b][:3, 3]) for b in range(3))
        if len(P["click"]) > si.max() and not full: P["click"][si] += tq[int(round(t * 60)) - first] * 2e-6
        way, far = onto(surface(P["click"], K["f"]), P["up"][band], .02); k = ss(.011, .006, far); O[band] += way @ J["Rh"] * k[:, None]; W[band] += k
    o = O / np.maximum(W, 1e-9)[:, None] * (ss(24, 7, eu) * ss(.5, 3, W) * (1 - ss(.15, .5, wj)))[:, None]
    for _ in range(4): o = U["A"] @ o
    def web(A, v, y, n, lo, hi, a_, b_):
        """points round the places where v goes from 0 to 1 in front of the ears, with their neighbours: they are drawn smooth in every picture"""
        q = ((v > .001) & (v < .999)).astype(float)
        for _ in range(n): q = A @ q
        q = ss(lo, hi, q) * ss(a_, b_, y) * .9; b = np.flatnonzero(q > .01); M = A.tocsr(); k_ = np.diff(M.indptr)[b]; nb, nw = np.tile(b[:, None], (1, k_.max())), np.zeros((len(b), k_.max()))
        for k, i in enumerate(b): i0, i1 = M.indptr[i], M.indptr[i + 1]; nb[k, :i1 - i0], nw[k, :i1 - i0] = M.indices[i0:i1], M.data[i0:i1]
        return b.astype("i4"), nb.astype("i4"), nw.astype("f4"), q[b].astype("f4")
    b, nb, nw, wb = web(U["A"], g, y, 14, .02, .22, 16, -2); b2, nb2, nw2, wb2 = web(K["A"], c, K["r"][:, 1], 5, .10, .50, 20, 5)
    p = path(len(g), len(c)); np.savez(p + ".tmp.npz", g=g.astype("f4"), o=o.astype("f4"), c=c.astype("f4"), b=b, nb=nb, nw=nw, wb=wb, b2=b2, nb2=nb2, nw2=nw2, wb2=wb2); os.replace(p + ".tmp.npz", p)
    print(p, "smoothed under the jaw", len(b), len(b2), "| yawn: inside", int((g == 1).sum()), "between", int(((g > 0) & (g < 1)).sum()), "of", len(g), "| laid on by at most mm", round(float(np.linalg.norm(o, axis=1).max()) * 1e3, 1), "median in the band", round(float(np.median(np.linalg.norm(o[band], axis=1))) * 1e3, 2), "| closed net: gone", int((c == 1).sum()), "between", int(((c > 0) & (c < 1)).sum()), "of", len(c))


def fr(R, p): m = np.eye(4); m[:3, :3] = R; m[:3, 3] = p; return m


if __name__ == "__main__": make("full" in sys.argv)
