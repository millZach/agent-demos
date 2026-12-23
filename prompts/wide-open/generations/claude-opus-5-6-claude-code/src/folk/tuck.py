"""bash folk/py tuck.py [who_kind ...]   skin that lies under cloth stays under it, in all 16 phases (chest at the collar when the arms go up), and the neck joins the chest. Works on the saved bakes, can run twice, prints how many
points stuck out before and after. bake.py calls tuck() itself."""
import sys, os, glob, time
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from scipy.spatial import cKDTree
import fcore as core
GAP, H = .0035, .0095


ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def one(Y, F, st, l, C, M, tree, move):
    """Y skin points, C cloth points, M their normals. Returns moved points, how many stood out by more than half a millimetre, and how far.
    Skin that runs along the cloth but above it (shoulder, chest) goes under; skin that rises out of it (neck, arm) stays."""
    N = core.normals(Y, F)
    for _ in range(3):
        N = core.average(N, st, l)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; dist, i = tree.query(Y, distance_upper_bound=.035); ok = np.isfinite(dist) & move; i = np.where(ok, i, 0); e = Y - C[i]; m = M[i]; d = (e * m).sum(1); tan = np.linalg.norm(e - d[:, None] * m, axis=1); face = (m * N).sum(1)
    deep = .004 + .022 * ss(.45, .90, face); w = np.where(ok, ss(.15, .45, face) * (1 - ss(.7 * H, 1.7 * H, tan)) * (1 - ss(.8, 1.2, d / deep)), 0.); p = np.maximum(0, d + GAP) * w; out = ok & (d > .0005) & (w > .8); q = p.copy()
    for _ in range(8):                                        # neighbours give way too, no dents
        q = np.maximum(core.average(q[:, None] * np.ones((1, 3)), st, l)[:, 0], p)
    m = np.where(ok[:, None], m, N); m = m + N
    for _ in range(4):
        m = core.average(m, st, l)
    m /= np.linalg.norm(m, axis=1, keepdims=True) + 1e-9; q = np.where(move, q, 0.); Z = Y - m * q[:, None]; k = ss(.0005, .003, q)[:, None]
    for c in (.6, -.45, .6, -.45):
        Z = Z + (core.average(Z, st, l) - Z) * c * k * EDGE(F, len(Y))[:, None]
    return Z, int(out.sum()), float(d[out].max(initial=0))


def EDGE(F, n, memo={}):
    k = (id(F), n)
    if k not in memo:
        memo.clear(); memo[k] = 1. - core.border(F, n)
    return memo[k]


def seam(O):
    """the head's neck rises to meet the edge of the chest, so no step shows where the two meshes overlap"""
    s = float(O["scale"]); Fb, Fh = O["skin_f"], O["head_f"]; edge = np.where(core.border(Fb, O["skin_v"].shape[1]))[0]; st, l = core.near(Fh, O["head_v"].shape[1]); most = 0.; sb, lb = core.near(Fb, O["skin_v"].shape[1]); V = O["head_v"].astype(float); B = O["skin_v"].astype(float); near0 = cKDTree(V[0]).query(B[0][edge])[0]; edge = edge[near0 < .014 * s]
    if len(edge) < 20:
        return 0, 0
    hb = core.border(Fh, V.shape[1]); z = V[0][:, 2]; hb = np.where(hb & (z < z[hb].min() + .10 * s))[0]; eye = np.linalg.norm(V[0] - O["eye_v"][0].mean(0), axis=1) > .085 * s
    for k in range(len(V)):
        Y = V[k]; R = B[k][edge]; N = core.normals(Y, Fh); d, i = cKDTree(R).query(Y, k=4, distance_upper_bound=.030 * s); ok = np.isfinite(d[:, 0]) & eye; i = np.where(np.isfinite(d), i, 0); w = np.where(np.isfinite(d), 1 / (d + .002) ** 2, 0.); w /= w.sum(1, keepdims=True) + 1e-12; e = (R[i] * w[..., None]).sum(1) - Y; h = (e * N).sum(1); t = np.linalg.norm(e - h[:, None] * N, axis=1)
        own = ss(.003 * s, .010 * s, cKDTree(Y[hb]).query(Y, distance_upper_bound=.012 * s)[0].clip(0, 1))      # the neck's own lower edge stays under the chest
        q = np.where(ok, own * np.clip(h - .0004, -.004, .009) * (1 - ss(.001, .018 * s, t)), 0.)
        for _ in range(4):
            q = core.average(q[:, None] * np.ones((1, 3)), st, l)[:, 0]
        most = max(most, np.abs(q).max()); V[k] = Y = Y + N * q[:, None]
        N = core.normals(Y, Fh); X = B[k]; de = cKDTree(R).query(X, distance_upper_bound=.022 * s)[0]; j = np.where(np.isfinite(de))[0]; d, i = cKDTree(Y).query(X[j], k=3); w = 1 / (d + .001) ** 2; w /= w.sum(1, keepdims=True); n = (N[i] * w[..., None]).sum(1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; h = ((X[j] - (Y[i] * w[..., None]).sum(1)) * n).sum(1); t = np.sqrt(np.maximum(0, d[:, 0] ** 2 - h ** 2))
        P = np.zeros((len(X), 3)); P[j] = -n * (np.clip(h - .0003, 0, .012) * (1 - ss(.002, .020 * s, de[j])) * (1 - ss(.004, .009, t)))[:, None]      # what still stands off: the edge of the chest comes down to the neck
        for _ in range(2):
            P = core.average(P, sb, lb)
        B[k] = X + P
    O["head_v"] = V.astype(np.float32); O["skin_v"] = B.astype(np.float32); return len(edge), round(1000 * most, 1)


def lip(O):
    """the skin of the chest runs on under the neck (two rows, 7 and 15 mm), so a gap between the two meshes shows skin and not the dark inside"""
    s = float(O["scale"]); F, V = O["skin_f"], O["skin_v"].astype(float); n = V.shape[1]; e = np.concatenate([F[:, [i, (i + 1) % 4]] for i in range(4)]); e = e[e[:, 0] != e[:, 1]]; key = np.sort(e, 1); u, i, c = np.unique(key, axis=0, return_index=True, return_counts=True); e = e[i[c == 1]]; b = np.unique(e); near = b[cKDTree(O["head_v"][0]).query(V[0][b])[0] < .016 * s]; e = e[np.isin(e, near).all(1)]; b = np.unique(e)
    if len(b) < 20:
        return
    st, l = core.near(F, n); new = np.full(n, -1); new[b] = np.arange(len(b)); a, d = new[e[:, 0]], new[e[:, 1]]; m = len(b); out = []
    for X in V:
        N = core.normals(X, F)[b]; t = X[b] - core.average(X, st, l)[b]
        for _ in range(6):                                    # directions run smoothly along the edge
            for q in (N, t):
                k = np.zeros((m, 3)); np.add.at(k, a, q[d]); np.add.at(k, d, q[a]); q += .5 * k
                q /= np.linalg.norm(q, axis=1, keepdims=True) + 1e-12
        t -= N * (t * N).sum(1, keepdims=True); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; out.append(np.concatenate([X, X[b] + (t * .007 - N * .0012) * s, X[b] + (t * .015 - N * .0040) * s]))
    A = np.stack([e[:, 1], e[:, 0], n + a, n + d], 1); B = np.stack([n + d, n + a, n + m + a, n + m + d], 1); O["skin_v"] = np.stack(out).astype(np.float32); O["skin_f"] = np.concatenate([F, A.astype(F.dtype), B.astype(F.dtype)])
    for c in ("skin_c", "skin_rest"):
        O[c] = np.concatenate([O[c], O[c][b], O[c][b]])
    O["lip"] = np.array(m)


def folded(V, F, st, l, low):
    """points of faces that lie the wrong way round against their neighbours"""
    S = core.normals(V, F)
    for _ in range(6):
        S = core.average(S, st, l)
    S /= np.linalg.norm(S, axis=1, keepdims=True) + 1e-9; n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; b = ((n * S[F].mean(1)).sum(1) < .25) & low[F].all(1); m = np.zeros(len(V), bool); m[F[b].ravel()] = True; return m


def iron(O):
    """crumples low on the neck are smoothed away; the same places and strengths in all phases, so nothing flickers"""
    s = float(O["scale"]); F = O["head_f"]; V = O["head_v"].astype(float); st, l = core.near(F, V.shape[1]); e = V[0] - O["eye_v"][0].mean(0); low = (e[:, 2] < -.088 * s * (.80 if O["H"] < 1.3 else 1.)) & (np.linalg.norm(e[:, :2] - [0, -.06 * s], axis=1) > .045 * s); count = lambda: max(int(folded(v, F, st, l, low).sum()) for v in V); a = count()
    for _ in range(4):
        m = np.zeros(V.shape[1])
        for v in V:
            m = np.maximum(m, folded(v, F, st, l, low))
        if not m.any():
            break
        w = m.copy()
        for _ in range(5):                                    # soft border round every place
            w = np.maximum(m, core.average(w[:, None] * np.ones((1, 3)), st, l)[:, 0])
        w = np.minimum(1, w * 1.6)[:, None] * low[:, None]
        for k in range(len(V)):
            for _ in range(10):
                V[k] += (core.average(V[k], st, l) - V[k]) * w * .7
    O["head_v"] = V.astype(np.float32); O["iron"] = np.array([a, count()]); return a, int(O["iron"][1])


def under(O):
    """where the lower end of the neck lies over the chest (not only at its edge) it goes 2 mm under it, so no corner of it lies on the skin"""
    if "lip" not in O:
        return 0, 0., 0
    s = float(O["scale"]); F, V = O["head_f"], O["head_v"].astype(float); n = O["skin_v"].shape[1] - 2 * int(O["lip"]); G = O["skin_f"]; G = G[(G < n).all(1)]; B = O["skin_v"][:, :n].astype(float); edge = np.where(core.border(G, n))[0]; edge = edge[cKDTree(V[0]).query(B[0][edge])[0] < .016 * s]
    if len(edge) < 20:
        return 0, 0., 0
    st, l = core.near(F, V.shape[1]); e = V[0] - O["eye_v"][0].mean(0); low = np.where(e[:, 2] < -.080 * s * (.80 if O["H"] < 1.3 else 1.))[0]; most = c = 0; left = 0
    for k in range(len(V)):
        X = B[k]; N = core.normals(X, G); d, i = cKDTree(X).query(V[k][low], k=4, distance_upper_bound=.020 * s); ok = np.isfinite(d[:, 0]); i = np.where(np.isfinite(d), i, 0); w = np.where(np.isfinite(d), 1 / (d + .001) ** 2, 0.); w /= w.sum(1, keepdims=True) + 1e-12; p = (X[i] * w[..., None]).sum(1); m = (N[i] * w[..., None]).sum(1); m /= np.linalg.norm(m, axis=1, keepdims=True) + 1e-9; r = V[k][low] - p; h = (r * m).sum(1); t = np.linalg.norm(r - h[:, None] * m, axis=1); inside = ss(.0025 * s, .007 * s, cKDTree(X[edge]).query(p)[0]) * (1 - ss(.004 * s, .009 * s, t)) * ok; q = np.maximum(0, h + .002 * s) * inside; out = (h > .0003) & (inside > .9); c = max(c, int(out.sum())); most = max(most, h[out].max(initial=0)); P = np.zeros_like(V[k]); P[low] = -m * q[:, None]
        for _ in range(3):
            A = core.average(P, st, l); g = np.linalg.norm(A, axis=1) > np.linalg.norm(P, axis=1); P = np.where(g[:, None], A, P)
        V[k] += P; left = max(left, int((((V[k][low] - p) * m).sum(1)[out] > .0003).sum()))
    O["head_v"] = V.astype(np.float32); O["under"] = np.array(c); return c, 1000 * most, left


def tuck(O):
    if "lip" in O:                                            # finished before: only what is newer than it
        q = (0, 0) if "iron" in O else iron(O); return dict(folds=(q[0], 0, q[1]), under=(0, 0, 0) if "under" in O else under(O))
    seam(O)
    cl = [str(c) for c in O["cloths"]]; s = float(O["scale"]); rep = {}; W = []
    for k in range(len(O["skin_v"])):
        C, M = [], []
        for c in cl:                                          # without the turned-in hem: its points are copies at the end
            n = np.unique(O[f"c_{c}_rest"], axis=0, return_index=True)[1].max() + 1; f = O[f"c_{c}_f"]; f = f[(f < n).all(1)]; v = O[f"c_{c}_v"][k][:n].astype(float); a, b = core.near(f, n); m = core.average(core.normals(v, f), a, b); C.append(v); M.append(m / (np.linalg.norm(m, axis=1, keepdims=True) + 1e-9))
        C, M = np.concatenate(C), np.concatenate(M); W.append((C, M, cKDTree(C)))
    for part in ("skin", "head"):
        V = O[part + "_v"].astype(float); F = O[part + "_f"]; st, l = core.near(F, V.shape[1])
        if part == "head":                                    # only the neck and what hangs below it, never the face
            z = V[0]; eye = O["eye_v"][0].mean(0); up = O["eye_v"][0]; low = np.linalg.norm(V - O["eye_v"].mean(1)[:, None], axis=2).min(0) > .105 * s * (.80 if O["H"] < 1.3 else 1.); move = low
        else:
            move = np.ones(V.shape[1], bool)
        EDGE(F, V.shape[1])

        def go(k):
            Y = V[k]; a = None
            for q in range(2):
                Y, b, far = one(Y, F, st, l, *W[k], move); a = (b, far) if a is None else a
            return Y, a, one(Y, F, st, l, *W[k], move)[1]
        with ThreadPoolExecutor(4) as ex:
            R = list(ex.map(go, range(len(V))))
        O[part + "_v"] = np.stack([r[0] for r in R]).astype(np.float32); rep[part] = (max(r[1][0] for r in R), round(1000 * max(r[1][1] for r in R), 1), max(r[2] for r in R))
    seam(O); seam(O); lip(O); q = iron(O); rep["folds"] = (q[0], 0, q[1]); rep["under"] = under(O); return rep


if __name__ == "__main__":
    D = "/root/work/wideopen/folk/cache"; dry = "--dry" in sys.argv; A = [a for a in sys.argv[1:] if a[0] != "-"] or sorted(os.path.basename(f)[:-4] for f in glob.glob(f"{D}/*_*.npz") if not os.path.basename(f).startswith(("cl_", "head", "clay")))
    for a in A:
        t = time.time(); Z = np.load(f"{D}/{a}.npz")
        if "cloths" not in Z.files:
            continue
        O = {k: Z[k] for k in Z.files}; r = tuck(O); print(f"{a:18s} " + " | ".join(f"{k}: {v[0]:5d} points out, most {v[1]:4.1f} mm, after {v[2]}" for k, v in r.items()), f"  {time.time() - t:.1f} s", flush=True)
        if not dry:
            f = f"{D}/{a}.npz"; np.savez(f + ".tmp.npz", **O); os.replace(f + ".tmp.npz", f)
