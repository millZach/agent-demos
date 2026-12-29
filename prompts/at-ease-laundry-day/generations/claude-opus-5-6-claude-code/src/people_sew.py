"""At Ease (copied from By Land, pe_sew.py): flat patterns -> cloth mesh on a level-armed body. A garment = a front and a back panel (rest shape in the plane x,z), sewn together along the seams.
  shirt(V, h) / trousers(V, h) -> dict(rest (n,2), side (n) 0 seam 1 front 2 back, x0 (n,3), tri, seam (distance to the sewn edge), hem (distance to the raw edge), top = seam points in order along each sleeve for the fringe, arm (0 body .. 1 cuff), belt (n) height above the belt line)"""
import numpy as np
from scipy.spatial import Delaunay, cKDTree
def resample(P, ds):
    P = np.asarray(P, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = max(1, int(round(L[-1] / ds))); t = np.linspace(0, L[-1], n + 1); return np.stack([np.interp(t, L, P[:, k]) for k in range(P.shape[1])], 1)
def curve(P, n=24):
    """soft curve through points"""
    from scipy.interpolate import CubicSpline
    P = np.asarray(P, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; return CubicSpline(t, P)(np.linspace(0, t[-1], n * (len(P) - 1)))
def inside(P, q):
    x, y = q[:, 0], q[:, 1]; c = np.zeros(len(q), bool); j = len(P) - 1
    for i in range(len(P)):
        a, b = P[i], P[j]; k = ((a[1] > y) != (b[1] > y)); c ^= k & (x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1] + 1e-15) + a[0]); j = i
    return c
def panel(edges, ds, seed):
    """edges = [(points, sewn)] around the panel -> points, triangles, and for every edge its point numbers"""
    B, idx = [], []; n = 0
    for P, _ in edges: q = resample(P, ds)[:-1]; idx.append(np.arange(n, n + len(q) + 1)); B.append(q); n += len(q)
    idx[-1][-1] = 0; B = np.concatenate(B); lo, hi = B.min(0), B.max(0); r = np.random.default_rng(seed); a = r.uniform(0, 1.05); s = ds * 1.03; m = int(np.linalg.norm(hi - lo) / s) + 4; I, J = np.meshgrid(np.arange(-m, m), np.arange(-m, m)); g = np.stack([(I + .5 * (J % 2)).ravel() * s, J.ravel() * s * .866], 1); g = g @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]) + (lo + hi) / 2; g = g[(g > lo).all(1) & (g < hi).all(1)]; g = g[inside(B, g)]; g = g[cKDTree(B).query(g)[0] > .62 * ds]; g += r.normal(0, .10 * ds, g.shape); P = np.concatenate([B, g]); T = Delaunay(P).simplices; c = P[T].mean(1); T = T[inside(B, c)]; e1, e2 = P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]; ar = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]; T = T[np.abs(ar) > 1e-9]; ar = ar[np.abs(ar) > 1e-9]; T[ar < 0] = T[ar < 0][:, ::-1]; return P, T, idx
def join(front, back, ds):
    """both panels with the same list of edges; sewn edges must have the same points"""
    Pf, Tf, If = panel(front, ds, 1); Pb, Tb, Ib = panel(back, ds, 2); n = len(Pf); mp = np.full(len(Pb), -1)
    for (e, s), a, b in zip(front, If, Ib):
        if s: assert len(a) == len(b), (len(a), len(b)); mp[b] = a
    new = mp < 0; mp[new] = n + np.arange(new.sum()); rest = np.concatenate([Pf, Pb[new]]); side = np.r_[np.ones(n, int), np.full(new.sum(), 2)]; sewn = np.unique(np.concatenate([a for (e, s), a in zip(front, If) if s])); side[sewn] = 0; T = np.concatenate([Tf, mp[Tb][:, ::-1]]); raw = np.unique(np.concatenate([a for (e, s), a in zip(front, If) if not s] + [mp[b] for (e, s), b in zip(back, Ib) if not s])); used = np.zeros(len(rest), bool); used[T] = True; assert used.all(), "loose points"
    return rest, side, T, sewn, raw, If
def shirt(V, h, ds=.0075, ease=.375, long=.66, cuff=.084, neck=.070):
    """V = body with level arms. Square-cut shirt as sewn at the time: straight body, straight sleeves, no shoulder seam but the one the fringe hangs from"""
    sh, wr = h.J[h.I["upperarm_l"]], None; full = V; V = V[(V[:, 2] < sh[2] + .085) | (np.abs(V[:, 0]) > .13)]; X = np.linspace(.07, V[:, 0].max(), 60); top = np.array([V[(np.abs(np.abs(V[:, 0]) - x) < .012), 2].max() if (np.abs(np.abs(V[:, 0]) - x) < .012).any() else np.nan for x in X]); L = np.linalg.norm(h.J[h.I["hand_l"]] - h.J[h.I["upperarm_l"]]) + abs(sh[0]); L += .070; zc = np.interp(.45, X, top) - .045; zw = np.interp(L - .02, X, top) - .03
    ztop = np.maximum.accumulate((top + .022)[::-1])[::-1]; xs = [neck, .15, .21, .33, .48, L]; zs = [np.interp(neck, X, ztop) , np.interp(.15, X, ztop), np.interp(.21, X, ztop) + .006, zc + .092, zc * .6 + zw * .4 + .080, zw + cuff * .52]; up = curve(np.stack([xs, zs], 1))
    zh = full[:, 2].max() - .70 - .245 - (long - .60); und = curve([(L, zw - cuff * .48), (.50, zc * .7 + zw * .3 - .088), (.385, zc - .150), (ease + .006, zc - .215), (ease, zc - .30), (ease + .004, zh + .25), (ease + .035, zh)]); mir = lambda P: np.asarray(P)[::-1] * [-1, 1]
    zn = up[0, 1]; hemf = np.stack([np.linspace(ease + .035, -ease - .035, 60), zh + .010 * np.sin(np.linspace(0, 9, 60)) * np.sin(np.linspace(0, np.pi, 60))], 1); hemb = hemf - np.c_[np.zeros(60), .03 * np.sin(np.linspace(0, np.pi, 60))]; nk = lambda d: curve([(-neck, zn), (-neck * .62, zn - d * .8), (0, zn - d), (neck * .62, zn - d * .8), (neck, zn)])
    cl = [(L, up[-1, 1]), (L, und[0, 1])]; cr = [(-L, und[0, 1]), (-L, up[-1, 1])]; E = lambda hem, d: [(up, 1), (cl, 0), (und, 1), (hem, 0), (mir(und), 1), (cr, 0), (mir(up), 1), (nk(d), 0)]
    rest, side, T, sewn, raw, If = join(E(hemf, .075), E(hemb, .012), ds); yc = .5 * (V[np.abs(V[:, 2] - zc) < .1, 1].min() + V[np.abs(V[:, 2] - zc) < .1, 1].max()); G = dict(rest=rest, side=side, tri=T, sewn=sewn, raw=raw, top=[If[0][:-1], If[6][1:][::-1]], under=[If[2], If[4]], L=L, neck=neck)
    d = cKDTree(resample(np.concatenate([up, und]), .003)); d = np.minimum(d.query(rest)[0], d.query(rest * [-1, 1])[0]); Y = V[:, 1]; bx = np.array([np.interp(abs(x), X, [Y[np.abs(np.abs(V[:, 0]) - q) < .02].mean() if (np.abs(np.abs(V[:, 0]) - q) < .02).any() else yc for q in X]) for x in rest[:, 0]]); y = np.minimum(np.sqrt(np.clip(d, 0, None) * .24), .185); G["x0"] = np.stack([rest[:, 0], bx + np.where(side == 1, -y, np.where(side == 2, y, 0)), rest[:, 1]], 1); G["d"] = d; G["raw_d"] = cKDTree(rest[raw]).query(rest)[0]; G["armhole"] = .245; return G
def filled(L): q = np.array([x.mean() if len(x) else np.nan for x in L]); i = np.arange(len(q)); ok = ~np.isnan(q); return np.interp(i, i[ok], q[ok])
def trousers(V, h, ds=.0085, wide=.135):
    P = h.J; hip, kn, an = [P[h.I[k + "_l"]] for k in ("thigh", "calf", "foot")]; T0 = V; xm = lambda z: np.abs(T0[(np.abs(T0[:, 2] - z) < .03) & (np.abs(T0[:, 0]) < .6)][:, 0]).mean(); lx = lambda z: np.interp(z, [an[2], kn[2], hip[2]], [xm(an[2]), xm(kn[2]), hip[0]]); zc = hip[2] - .115; zw = hip[2] + .13; za = an[2] + .02
    out = curve([(.225, zw), (lx(hip[2]) + .155, hip[2] - .05), (lx(kn[2]) + .125, kn[2]), (lx(za) + .092, za)]); inn = curve([(lx(za) - .092, za), (lx(kn[2]) - .108, kn[2]), (max(.03, lx(zc) - .10), zc - .03), (0, zc)]); mir = lambda Q: np.asarray(Q)[::-1] * [-1, 1]; hm = [(out[-1, 0], za), (inn[0, 0], za)]
    E = [(out, 1), (hm, 0), (inn, 1), (mir(inn), 1), (mir(np.array(hm)), 0), (mir(out), 1), ([(-.225, zw), (0, zw + .004), (.225, zw)], 0)]; rest, side, T, sewn, raw, If = join(E, E, ds); d = cKDTree(resample(np.concatenate([out, inn]), .003)); d = np.minimum(d.query(rest)[0], d.query(rest * [-1, 1])[0]); yb = filled([V[(np.abs(V[:, 2] - z) < .02) & (np.abs(V[:, 0]) < .35), 1] for z in np.linspace(0, 1.2, 61)]); y = np.minimum(np.sqrt(np.clip(d, 0, None) * .26), .17); y0 = np.interp(rest[:, 1], np.linspace(0, 1.2, 61), yb)
    return dict(rest=rest, side=side, tri=T, sewn=sewn, raw=raw, d=d, raw_d=cKDTree(rest[raw]).query(rest)[0], x0=np.stack([rest[:, 0], y0 + np.where(side == 1, -y, np.where(side == 2, y, 0)), rest[:, 1]], 1), waist=If[6], zw=zw)
