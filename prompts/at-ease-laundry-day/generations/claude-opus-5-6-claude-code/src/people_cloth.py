"""At Ease (copied from By Land, pe_cloth.py): clothes of any cloth on any moving body (extended position based dynamics, Warp; card or one processor thread).
Garments are cut flat (pe_sew.join), sewn on the body with level arms, one after the other from the skin outwards; each lies on the body and on the ones before.
  tee(V, h, ...)  square-cut shirt, frock or dress      legs(...) = pe_sew.trousers      band(...) wrap round the trunk
  wear(g, solids, T, out, ...)  simulates; stops by itself after `box` seconds, keeps its state beside `out` and goes on at the next call (exit code 7 = not finished)
All movements are stored 30 pictures a second as 16 bit numbers: pack(X) / unpack(d, name, k)."""
import sys, os, time, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import warp as wp, people_sew as S, people_human as H
from scipy.spatial import cKDTree
wp.config.quiet = True; wp.init(); V3 = lambda a: wp.array(np.asarray(a, np.float32), dtype=wp.vec3); FL = lambda a: wp.array(np.asarray(a, np.float32), dtype=float); IN = lambda a, t=int: wp.array(np.asarray(a, np.int32), dtype=t); FPS = 30


def pack(X): X = np.asarray(X, np.float32); lo = X.reshape(-1, 3).min(0); sp = float((X.reshape(-1, 3).max(0) - lo).max()) + 1e-6; return dict(q=np.round((X - lo) / sp * 65535).astype(np.uint16), lo=lo, sp=sp)
def unpack(d, k=None): q = d["q"] if k is None else d["q"][k]; return q.astype(np.float32) * (float(d["sp"]) / 65535) + d["lo"]


# ---------------------------------------------------------------- patterns
def tee(V, h, ds=.0075, half=.46, flare=.02, hem=.75, L=.78, top=(.105, .10), low=(.115, .10), depth=.20, neck=.13, nf=.09, nb=.02, vent=0., open_=None, side=None, gn=.6, gc=.45, band=.013, ease=.022, wave=.008, seed=1):
    """square cut. half = half the width of the body, hem = height of the hem, L = half span to the cuffs, top/low = sleeve above/below the arm at the middle and at the cuff, neck = half width of the opening, gn/gc = gathering at neck and cuffs (1 = none), vent = metres of side seam left open from the hem, open_ = (x0, x1) part of the sleeve left open underneath, side = metres left open below the arm"""
    sh = h.J[h.I["upperarm_l"]]; full = V; V = V[(V[:, 2] < sh[2] + .085) | (np.abs(V[:, 0]) > .13)]; X = np.linspace(.07, V[:, 0].max(), 60); ax = np.abs(V[:, 0]); tp = np.array([V[np.abs(ax - x) < .014, 2].max() if (np.abs(ax - x) < .014).any() else np.nan for x in X]); ok = ~np.isnan(tp); tp = np.interp(X, X[ok], tp[ok]); r = np.random.default_rng(seed); zc = np.interp(.42, X, tp) - .045; zw = np.interp(min(L, .70), X, tp) - .03; zt = np.maximum.accumulate((tp + ease)[::-1])[::-1]; xm = (half + L) / 2
    up = S.curve(np.stack([[neck, max(.16, neck + .03), .22, .34, xm, L], [np.interp(neck, X, zt), np.interp(max(.16, neck + .03), X, zt), np.interp(.22, X, zt) + .006, max(zc + top[0], np.interp(.34, X, zt)), (zc + zw) / 2 + (top[0] + top[1]) / 2, zw + top[1]]], 1)); und = S.curve([(L, zw - low[1]), (xm + .02, (zc + zw) / 2 - low[0]), (half + .045, zc - (low[0] + depth) / 2), (half + .004, zc - depth - .03), (half + flare * .3, zc - depth - .16), (half + flare * .7, (hem + zc - depth) / 2), (half + flare, hem)])
    def cut(P, a, b):
        """splits the seam into sewn and open pieces"""
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; z = S.resample(P, .004); out = []; t = np.linspace(0, 1, len(z)); f = np.ones(len(z), bool)
        if open_: f &= ~((z[:, 0] > open_[0]) & (z[:, 0] < open_[1]) & (z[:, 1] > zc - depth - .02))
        i0 = np.argmax(z[:, 1] < zc - depth - .02)
        if side: f[i0:] &= z[i0:, 1] < z[i0, 1] - side
        if vent: f &= z[:, 1] > hem + vent
        i = 0
        while i < len(z) - 1:
            j = i + 1
            while j < len(z) - 1 and f[j] == f[i]: j += 1
            out.append((z[i:j + 1], int(f[i]))); i = j
        return out
    mir = lambda P: np.asarray(P)[::-1] * [-1, 1]; xs = np.linspace(half + flare, -half - flare, 70); u = np.linspace(0, np.pi, 70); ph = r.uniform(0, 6, 3); wv = wave * (np.sin(xs * 9 + ph[0]) + .6 * np.sin(xs * 23 + ph[1]) + .3 * np.sin(xs * 47 + ph[2])) * np.sin(u); hf = np.stack([xs, hem + wv], 1); hb = np.stack([xs, hem + wv[::-1] - .02 * np.sin(u)], 1); zn = up[0, 1]; nk = lambda d: S.curve([(-neck, zn), (-neck * .62, zn - d * .8), (0, zn - d), (neck * .62, zn - d * .8), (neck, zn)]); cl = [(L, up[-1, 1]), (L, und[0, 1])]; cr = [(-L, und[0, 1]), (-L, up[-1, 1])]; U = cut(und, 0, 0)
    E = lambda he, d: [(up, 1), (cl, 0)] + U + [(he, 0)] + [(mir(p), s) for p, s in U[::-1]] + [(cr, 0), (mir(up), 1), (nk(d), 0)]
    rest, sd, T, sewn, raw, If = S.join(E(hf, nf), E(hb, nb), ds); d = cKDTree(S.resample(np.concatenate([up, und]), .003)); d = np.minimum(d.query(rest)[0], d.query(rest * [-1, 1])[0]); Y = V[:, 1]; yc = .5 * (Y.min() + Y.max()); bx = np.array([Y[np.abs(ax - q) < .02].mean() if (np.abs(ax - q) < .02).any() else yc for q in X]); y0 = np.interp(np.abs(rest[:, 0]), X, bx); y = np.minimum(np.sqrt(np.clip(d, 0, None) * .26), .20)
    rd = cKDTree(rest[raw]).query(rest)[0]; a = np.abs(rest[:, 0]); bl = np.clip((rd - band) / .02, 0, 1); atn = (a < neck + .05) & (rest[:, 1] > zn - max(nf, nb) - .06); atc = a > L - .05; ga = np.where(atn, gn + (1 - gn) * bl, np.where(atc, gc + (1 - gc) * bl, 1.)); n_ = len(U); nh = 2 + n_
    return dict(rest=rest, side=sd, tri=T, d=d, raw_d=rd, ga=ga, x0=np.stack([rest[:, 0], y0 + np.where(sd == 1, -y, np.where(sd == 2, y, 0)), rest[:, 1]], 1), top=[If[0][:-1], If[-2][1:][::-1]], hem=If[nh], zc=zc, zn=zn, L=L, part=np.where(atn & (rd < band), 1, np.where(atc & (rd < band), 2, 0)))


@wp.kernel
def rayhit(m: wp.uint64, o: wp.array(dtype=wp.vec3), d: wp.array(dtype=wp.vec3), t: wp.array(dtype=float)):
    i = wp.tid(); q = wp.mesh_query_ray(m, o[i], d[i], 1.0); t[i] = -1.0
    if q.result: t[i] = q.t
def neckband(G, V, T, h, neck=.10, up=(.030, .000, .034), gap=.006, room=1.):
    """the band the shirt is gathered into: lies round the root of the neck and cannot slip over a shoulder. up = height over the neck joint at the sides, in front (hollow of the throat), at the back.
    -> numbers of the edge points, their places on the resting body; sets the gathering so that the band has exactly this length (times room)"""
    R, sd = G["rest"], G["side"]; e = np.flatnonzero((G["raw_d"] < 1e-6) & (np.abs(R[:, 0]) < neck + .004) & (R[:, 1] > G["zn"] - .13)); J = h.J[h.I["neck_01"]]; a = np.zeros(len(e)); L = 0
    for s in (1, 2):
        q = np.flatnonzero((sd[e] == s) | (sd[e] == 0)); q = q[np.argsort(R[e[q], 0])]; c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R[e[q]], axis=0), axis=1))]; L += c[-1]; w = np.pi * (1 - c / c[-1]); a[q] = np.where(sd[e[q]] == 0, np.where(R[e[q], 0] > 0, 0., np.pi), w if s == 2 else -w)
    dr = np.stack([np.cos(a), np.sin(a), 0 * a], 1); f = np.sin(a); z = J[2] + np.where(f < 0, up[0] + (up[1] - up[0]) * (-f) ** 1.5, up[0] + (up[2] - up[0]) * f ** 1.5) * h.k / .1; m = wp.Mesh(points=V3(V), indices=IN(np.asarray(T).ravel())); n = len(e)
    def ring(a, z, dr): o = np.stack([0 * a, np.full(len(a), J[1] + .004), z], 1); t = FL(np.zeros(len(a))); wp.launch(rayhit, len(a), [m.id, V3(o), V3(dr), t]); t = t.numpy(); t = np.where((t < .02) | (t > .13), np.nan, t); ok = ~np.isnan(t); t = np.interp(a, a[ok][np.argsort(a[ok])], t[ok][np.argsort(a[ok])], period=2 * np.pi); return o + dr * (t + gap)[:, None]
    P = ring(a, z, dr); o = np.argsort(a); Q = P[o]; length = np.linalg.norm(np.roll(Q, -1, 0) - Q, axis=1).sum(); gn = length * room / L; rd = np.maximum(G["raw_d"], 0); near = (np.abs(R[:, 0]) < neck + .05) & (R[:, 1] > G["zn"] - .17); dn = cKDTree(R[e]).query(R)[0]; bl = np.clip((dn - .016) / .02, 0, 1); G["ga"] = np.where(near, np.minimum(gn, 1.05) * (1 - bl) + bl, G["ga"]); print("  neckband %.1f cm round the neck, cloth %.1f cm, gathered to %.2f, radius %.1f to %.1f cm" % (length * 100, L * 100, gn, 100 * np.linalg.norm((P - [0, J[1], 0])[:, :2], axis=1).min(), 100 * np.linalg.norm((P - [0, J[1], 0])[:, :2], axis=1).max()), flush=True); G["band"] = e; G["band_a"] = a; return e, P
def collar(z, high=.085, spread=1.16, ds=.0062, gap=.022, lean=40., mid=100):
    """limp collar sewn to the neckband of a finished shirt (z = its file): starts standing, leaning outwards, and falls over by itself -> garment, pins"""
    X = lambda k: unpack(dict(q=z["q"], lo=z["lo"], sp=z["sp"]), k); b, a = z["band"], z["band_a"]; an = np.mod(a + np.pi / 2, 2 * np.pi); o = np.argsort(an); b = b[o]; n = len(b); P = X(min(mid, len(z["q"]) - 1))[b]; c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[P, P[:1]], axis=0), axis=1))]; Lc = c[-1] - gap; f = c / c[-1]
    w = lambda y: Lc / 2 * (1 + (spread - 1) * y / high); xs = np.linspace(-1, 1, 60); E = [(np.stack([xs * w(0), 0 * xs], 1), 0), (np.array([(w(0), 0), (w(high) + .012, high + .010)]), 0), (np.stack([xs[::-1] * (w(high) + .012), high + .010 * np.abs(xs[::-1]) ** 6], 1), 0), (np.array([(-w(high) - .012, high + .010), (-w(0), 0)]), 0)]
    R, T, idx = S.panel(E, ds, 3); lo = idx[0]; t = gap / 2 / c[-1] + (R[:, 0] / w(R[:, 1]) / 2 + .5).clip(0, 1) * (1 - gap / c[-1]); i = np.clip(np.searchsorted(f, t, side="right") - 1, 0, n - 1); u = (t - f[i]) / np.maximum(f[i + 1] - f[i], 1e-9); at = lambda x: x[b[i]] * (1 - u[:, None]) + x[b[(i + 1) % n]] * u[:, None]
    x0 = X(0); q = at(x0); ct = x0[b].mean(0); d = (q - ct) * [1, 1, 0]; d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; le = np.radians(lean); q = q + R[:, 1:2] * (np.array([0, 0, 1.]) * np.cos(le) + d * np.sin(le)) + [0, 0, .003]; e = np.concatenate([k for k in idx[1:]]); pin = lambda k: (lambda y: (at(y) + [0, 0, .003])[lo].astype(np.float32))(X(k))
    if np.cross(q[T[0, 1]] - q[T[0, 0]], q[T[0, 2]] - q[T[0, 0]]) @ d[T[0, 0]] < 0: T = T[:, ::-1]
    return dict(rest=R, side=np.ones(len(R), int), tri=T, d=np.minimum(R[:, 1] + .02, .05), raw_d=cKDTree(R[e]).query(R)[0], ga=np.ones(len(R)), x0=q), (np.unique(lo), lambda k: (lambda y: (at(y) + [0, 0, .003])[np.unique(lo)].astype(np.float32))(X(k)))
def merge(G1, G2, shift=50.):
    """two garments as one system: they feel each other. part tells them apart afterwards"""
    n = len(G1["rest"]); g = dict(rest=np.concatenate([G1["rest"], G2["rest"] + [shift, 0]]), side=np.r_[G1["side"], G2["side"]], tri=np.concatenate([G1["tri"], G2["tri"] + n]), which=np.r_[np.zeros(n, int), np.ones(len(G2["rest"]), int)])
    for k in ("d", "raw_d", "ga"): g[k] = np.r_[G1[k], G2[k]]
    g["x0"] = np.concatenate([G1["x0"], G2["x0"]]); return g
def split(f, G1, G2, f1, f2, shift=50.):
    z = np.load(f); n = len(G1["rest"])
    for G, a, b, o in ((G1, 0, n, f1), (G2, n, None, f2)): np.savez(o + ".tmp.npz", q=z["q"][:, a:b], lo=z["lo"], sp=z["sp"], **{k: v for k, v in G.items() if isinstance(v, np.ndarray)}); os.replace(o + ".tmp.npz", o)
    os.remove(f)
def wrap(U, z0, z1, big, ds=.0085, tight=.97, wave=.012, seed=4, front=(.13, .055), clear=.010):
    """cloth tied round trunk and child, in front only front[0] high (bunched), its middle front[1] below the upper edge. U = points it goes round, z0, z1 = lower and upper edge, big = points it must start outside of -> garment, factor to begin with"""
    from scipy.spatial import ConvexHull
    zs = np.linspace(z0, z1, 9); arc = np.linspace(0, 1, 121); r = np.random.default_rng(seed)
    def hull(Q, z, w=.035): q = Q[np.abs(Q[:, 2] - z) < w][:, :2]; h = q[ConvexHull(q).vertices]; a = np.argmin(np.abs(np.arctan2(h[:, 1] - h[:, 1].mean(), h[:, 0] - h[:, 0].mean()))); h = np.roll(h, -a, 0); h = np.r_[h, h[:1]]; c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(h, axis=0), axis=1))]; P = np.stack([np.interp(arc * c[-1], c, h[:, k]) for k in (0, 1)], 1); return P, c[-1]
    H_ = [hull(U, z) for z in zs]; B = [hull(np.concatenate([big, U]), z) for z in zs]; Lt = np.array([h[1] for h in H_]) * tight; Lb = np.array([b[1] for b in B]) * 1.05; hw = Lt / 4; Rg = [(hw[i], zs[i]) for i in range(8, -1, -1)]; G = tube(Rg, ds); x, z = G["rest"][:, 0], G["rest"][:, 1]; w = np.interp(z, zs, hw); fr = np.clip(x / w, -1, 1); t = np.where(G["side"] == 1, .75 + fr * .25, .25 - fr * .25); t = np.where(G["side"] == 0, np.where(x > 0, 0., .5), t); BP = np.array([b[0] for b in B]); ci = np.clip((z - zs[0]) / (zs[1] - zs[0]), 0, 7.999); i = ci.astype(int); f = ci - i; 
    TP = np.array([h[0] for h in H_]); pos = lambda A: (lambda at_: at_(i) * (1 - f[:, None]) + at_(np.minimum(i + 1, 8)) * f[:, None])(lambda j: np.stack([np.interp(t, arc, A[k][:, c]) for k in range(9) for c in (0, 1)], 1).reshape(len(t), 9, 2)[np.arange(len(t)), j])
    fw = np.clip((np.cos((t - .75) * 2 * np.pi) + .55) / 1.55, 0, 1); zm = z1 - front[1]; zn = zm + (z - zm) * (1 - fw * (1 - front[0] * 1.0 / (z1 - z0))); xy = pos(BP); c = BP.mean((0, 1)); xy = c + (xy - c) * 1.05; G["x0"] = np.c_[xy, zn + wave * np.sin(t * 2 * np.pi * 2 + 1.)]
    q = pos(TP); c2 = TP.mean((0, 1)); dn = q - c2; dn /= np.linalg.norm(dn, axis=1)[:, None]; G["tight"] = np.c_[q + dn * clear, zn]; R_ = G["rest"].copy(); zr = zm + (z - zm) * (1 - fw * (1 - 1.55 * front[0] / (z1 - z0))); G["rest"] = np.stack([x, zr], 1); G["frac"] = t; return G, float((Lb * 1.05 / Lt).max())
def tube(rings, ds, drop=0.):
    """closed band: rings = [(half width, height)] from top to bottom, as front and back panel sewn at both sides"""
    R = S.curve(np.array(rings, float)); mir = R[::-1] * [-1, 1]; E = [(R, 1), ([(R[-1, 0], R[-1, 1]), (-R[-1, 0], R[-1, 1])], 0), (mir, 1), ([(-R[0, 0], R[0, 1]), (R[0, 0], R[0, 1])], 0)]; rest, sd, T, sewn, raw, If = S.join(E, E, ds); d = np.interp(rest[:, 1], np.sort(R[:, 1]), R[np.argsort(R[:, 1]), 0]) - np.abs(rest[:, 0]); return dict(rest=rest, side=sd, tri=T, d=np.maximum(d, 0), raw_d=cKDTree(rest[raw]).query(rest)[0], ga=np.ones(len(rest)))


# ---------------------------------------------------------------- matter
@wp.kernel
def predict(x: wp.array(dtype=wp.vec3), xp: wp.array(dtype=wp.vec3), v: wp.array(dtype=wp.vec3), w: wp.array(dtype=float), tg: wp.array(dtype=wp.vec3), nr: wp.array(dtype=wp.vec3), air: wp.array(dtype=float), shade: wp.array(dtype=float), wind: wp.vec3, t: float, pull: wp.array(dtype=float), axp: wp.vec3, axd: wp.vec3, kp: float, bz: wp.array(dtype=float), h: float, drag: float, vmax: float):
    i = wp.tid(); xp[i] = x[i]
    if w[i] == 0.0: x[i] = tg[i]; return
    p = x[i]; g = 1.0 + 0.5 * wp.sin(p[0] * 7.0 + p[2] * 5.0 - t * 9.0) + 0.35 * wp.sin(p[2] * 13.0 - p[0] * 4.0 - t * 17.0 + 1.7) + 0.3 * wp.sin(t * 2.6 + 0.6)
    r = v[i] - wind * (g * shade[i]); n = nr[i]; rn = wp.dot(r, n); a = wp.vec3(0.0, 0.0, -9.81) - n * (rn * wp.abs(rn) * air[i]) - r * (drag * (0.2 + air[i] * 0.4))
    if pull[i] > 0.0 and kp > 0.0:
        r = x[i] - axp; s = wp.dot(r, axd); rad = r - axd * s; L = wp.length(rad) + 1.0e-6; a = a - rad * (pull[i] * kp * 220.0 / L) * wp.min(1.0, L * 10.0) - axd * ((s - bz[i]) * 2500.0 * pull[i] * kp) - axd * (wp.dot(v[i], axd) * 60.0 * pull[i] * kp)
    u = v[i] + a * h; s2 = wp.length(u)
    if s2 > vmax: u = u * (vmax / s2)
    x[i] = x[i] + u * h
@wp.kernel
def stretch(x: wp.array(dtype=wp.vec3), w: wp.array(dtype=float), e: wp.array(dtype=wp.vec2i), l: wp.array(dtype=float), al: wp.array(dtype=float), k0: int, h: float):
    k = k0 + wp.tid(); i = e[k][0]; j = e[k][1]; ws = w[i] + w[j]
    if ws == 0.0: return
    d = x[i] - x[j]; L = wp.length(d) + 1.0e-9; q = d * (-(L - l[k]) / ((ws + al[k] / (h * h)) * L)); x[i] = x[i] + q * w[i]; x[j] = x[j] - q * w[j]
@wp.func
def flat(a: wp.vec3, b: wp.vec3) -> float:
    if a[2] * b[2] < 0.0: return wp.sqrt((a[0] - b[0]) * (a[0] - b[0]) + (wp.abs(a[2]) + wp.abs(b[2])) * (wp.abs(a[2]) + wp.abs(b[2])))
    return wp.sqrt((a[0] - b[0]) * (a[0] - b[0]) + (a[1] - b[1]) * (a[1] - b[1]))
@wp.kernel
def selfhit(grid: wp.uint64, x: wp.array(dtype=wp.vec3), xp: wp.array(dtype=wp.vec3), w: wp.array(dtype=float), rs: wp.array(dtype=wp.vec3), r: float, mu: float, dx: wp.array(dtype=wp.vec3)):
    i = wp.tid(); dx[i] = wp.vec3(0.0, 0.0, 0.0)
    if w[i] == 0.0: return
    p = x[i]; s = wp.vec3(0.0, 0.0, 0.0); n = int(0); q = wp.hash_grid_query(grid, p, r); j = int(0)
    while wp.hash_grid_query_next(q, j):
        if j == i: continue
        d = p - x[j]; L = wp.length(d)
        if L >= r or L < 1.0e-7: continue
        if flat(rs[i], rs[j]) < r * 1.8: continue
        u = (p - xp[i]) - (x[j] - xp[j]); ut = u - d * (wp.dot(u, d) / (L * L)); lt = wp.length(ut); f = float(0.0)
        if lt > 1.0e-9: f = wp.min(1.0, mu * (r - L) / lt)
        s = s + d * ((r - L) / L * 0.25) - ut * (f * 0.25); n = n + 1
    if n > 0: dx[i] = s * (1.7 / wp.sqrt(float(n)))
@wp.kernel
def add(x: wp.array(dtype=wp.vec3), dx: wp.array(dtype=wp.vec3), lim: float):
    i = wp.tid(); d = dx[i]; L = wp.length(d)
    if L > lim: d = d * (lim / L)
    x[i] = x[i] + d
@wp.kernel
def hit(m: wp.uint64, x: wp.array(dtype=wp.vec3), xp: wp.array(dtype=wp.vec3), w: wp.array(dtype=float), thick: float, mu: float, h: float, far: float, lim: float, floor: float, deep: float):
    i = wp.tid()
    if w[i] == 0.0: return
    if x[i][2] < floor: x[i] = wp.vec3(xp[i][0] * 0.7 + x[i][0] * 0.3, xp[i][1] * 0.7 + x[i][1] * 0.3, floor)
    q = wp.mesh_query_point_sign_normal(m, x[i], far)
    if not q.result: return
    c = wp.mesh_eval_position(m, q.face, q.u, q.v); n = wp.mesh_eval_face_normal(m, q.face); d = x[i] - c; L = wp.length(d); s = q.sign * L
    if s >= thick: return
    if deep > 0.0:                         # an open sheet has two sides and a border: nothing is pulled through it from far behind or from beside it
        if s < -deep: return
        if L > 2.0e-4 and wp.abs(wp.dot(d, n)) < 0.75 * L: return
    N = n
    if L > 2.0e-4: N = d * (q.sign / L)
    pen = wp.min(thick - s, lim); p = x[i] + N * pen; vb = wp.mesh_eval_velocity(m, q.face, q.u, q.v) * h; u = (p - xp[i]) - vb; ut = u - N * wp.dot(u, N); lt = wp.length(ut)
    if lt > 1.0e-9: p = p - ut * wp.min(1.0, mu * pen / lt)
    x[i] = p
@wp.kernel
def attract(ix: wp.array(dtype=int), tg: wp.array(dtype=wp.vec3), x: wp.array(dtype=wp.vec3), s: wp.array(dtype=float), k: float): i = wp.tid(); j = ix[i]; x[j] = x[j] + (tg[i] - x[j]) * (s[i] * k)
@wp.kernel
def finish(x: wp.array(dtype=wp.vec3), xp: wp.array(dtype=wp.vec3), v: wp.array(dtype=wp.vec3), h: float, damp: float): i = wp.tid(); v[i] = (x[i] - xp[i]) * (damp / h)
@wp.kernel
def lerp(a: wp.array(dtype=wp.vec3), b: wp.array(dtype=wp.vec3), k: float, o: wp.array(dtype=wp.vec3)): i = wp.tid(); o[i] = a[i] * (1.0 - k) + b[i] * k
@wp.kernel
def vel(a: wp.array(dtype=wp.vec3), b: wp.array(dtype=wp.vec3), f: float, o: wp.array(dtype=wp.vec3)): i = wp.tid(); o[i] = (b[i] - a[i]) * f
@wp.kernel
def norm0(t: wp.array(dtype=wp.vec3i), x: wp.array(dtype=wp.vec3), n: wp.array(dtype=wp.vec3)): f = t[wp.tid()]; c = wp.cross(x[f[1]] - x[f[0]], x[f[2]] - x[f[0]]); wp.atomic_add(n, f[0], c); wp.atomic_add(n, f[1], c); wp.atomic_add(n, f[2], c)
@wp.kernel
def norm1(n: wp.array(dtype=wp.vec3)): i = wp.tid(); n[i] = wp.normalize(n[i])
@wp.kernel
def smooth(e: wp.array(dtype=wp.vec2i), v: wp.array(dtype=wp.vec3), s: wp.array(dtype=wp.vec3), c: wp.array(dtype=float)):
    k = wp.tid(); i = e[k][0]; j = e[k][1]; d = v[j] - v[i]; wp.atomic_add(s, i, d); wp.atomic_add(s, j, -d); wp.atomic_add(c, i, 1.0); wp.atomic_add(c, j, 1.0)
@wp.kernel
def smooth2(v: wp.array(dtype=wp.vec3), w: wp.array(dtype=float), s: wp.array(dtype=wp.vec3), c: wp.array(dtype=float), k: float):
    i = wp.tid()
    if w[i] > 0.0: v[i] = v[i] + s[i] * (k / wp.max(c[i], 1.0))
@wp.kernel
def deep(m: wp.uint64, x: wp.array(dtype=wp.vec3), o: wp.array(dtype=float), far: float):
    i = wp.tid(); q = wp.mesh_query_point_sign_normal(m, x[i], far); o[i] = far
    if q.result: o[i] = q.sign * wp.length(x[i] - wp.mesh_eval_position(m, q.face, q.u, q.v))


def colour(E, n):
    used = [0] * n; out = np.empty(len(E), np.int32)
    for k, (a, b) in enumerate(E.tolist()):
        m = used[a] | used[b]; c = 0
        while m >> c & 1: c += 1
        out[k] = c; used[a] |= 1 << c; used[b] |= 1 << c
    o = np.argsort(out, kind="stable"); return o, np.r_[0, np.cumsum(np.bincount(out))]
class Solid:
    """moving surface that things lie on; X(k) = points at picture k (30 a second)"""
    def __init__(s, X, T, thick=.003, mu=.35, deep=0.): s.deep = deep; s.X = X; x = X(0); s.n = len(x); s.m = wp.Mesh(points=V3(x), indices=IN(np.asarray(T).ravel()), velocities=V3(np.zeros_like(x))); s.a = s.b = V3(x); s.k = 0; s.thick = thick; s.mu = mu
    def frame(s, k, fps=None): s.a = s.b if s.k == k - 1 else V3(s.X(max(k - 1, 0))); s.b = V3(s.X(k)); s.k = k; wp.launch(vel, s.n, [s.a, s.b, float(fps or FPS), s.m.velocities])
    def to(s, f): wp.launch(lerp, s.n, [s.a, s.b, float(f), s.m.points]); s.m.refit()


def links(g, bend, st=4e-7):
    T, R, ga = g["tri"], g["rest"], g["ga"]; E = {}
    for a, b, c in T.tolist():
        for p, q, r in ((a, b, c), (b, c, a), (c, a, b)): E.setdefault((min(p, q), max(p, q)), []).append(r)
    ed = np.array(list(E)); le = np.linalg.norm(R[ed[:, 0]] - R[ed[:, 1]], axis=1); pr = np.array([(v[0], v[1], *k) for k, v in E.items() if len(v) == 2]); a, b, p, q = [R[pr[:, i]] for i in range(4)]
    def hinge(z): d = (q - p) / np.linalg.norm(q - p, axis=1)[:, None]; r = z - p; al = (r * d).sum(1); return al, np.sqrt(np.maximum((r * r).sum(1) - al ** 2, 0))
    (sa, ha), (sb, hb) = hinge(a), hinge(b); lb = np.sqrt((sa - sb) ** 2 + (ha + hb) ** 2); le = le * (ga[ed[:, 0]] + ga[ed[:, 1]]) / 2; lb = lb * (ga[pr[:, 0]] + ga[pr[:, 1]]) / 2; return np.concatenate([ed, pr[:, :2]]), np.r_[le, lb], np.r_[np.full(len(ed), st), np.full(len(pr), bend)], len(ed)


def wear(g, solids, N, out, bend=.02, air=1.5, wind=lambda t: (0, 0, 0), shade=None, sub=24, turns=2, mu=.35, damp=.9985, soft=.05, r=None, pins=None, belt=None, box=1e9, tag="", drag=1., floor=.003, vmax=4., early=.35, hold=None, masks=None, scale=None, grab=None, fine=None):
    """grab = (picture, choose(x) -> numbers, places in a bone's frame, frame(k) -> 3x4, strength): from that picture on these points stay with the bone (cloth under a tight band). bend: 0 = stiff, .02 linen, .004 hide. air = push of the wind (1.5 wet hide, 6 linen). pins = (numbers, f(k) -> places). belt = (pull, height above the belt line, f(k) -> point, direction). hold = (numbers, f(k) -> places, strength): soft hold of the neckband. masks = one array per solid: 0 = these points do not feel it. scale = f(t) -> factor for every link (a wrap that is pulled tight)"""
    t0 = time.time(); E, l, al, ne = links(g, bend); n = len(g["x0"]); o, c = colour(E, n); E_, l_, al_ = IN(E[o], wp.vec2i), FL(l[o]), FL(al[o]); sd = np.where(g["side"] == 1, -1., np.where(g["side"] == 2, 1., 0)); rs = V3(np.c_[g["rest"], sd * g["d"]]); st = out + ".state.npz"; k0 = 1; w = np.ones(n)
    x = g["x0"].astype(np.float32); v = np.zeros_like(x); keep = [x.copy()]
    if os.path.exists(st): q = np.load(st); x, v, k0 = q["x"], q["v"], int(q["k"]) + 1; keep = list(unpack(q)); print(f"  {tag} goes on at picture {k0}", flush=True)
    if pins is not None: w[pins[0]] = 0
    x, v, xp, tg, dx, nr, s, cn, W = V3(x), V3(v), V3(x), V3(x), V3(np.zeros((n, 3))), V3(np.zeros((n, 3))), V3(np.zeros((n, 3))), FL(np.zeros(n)), FL(w); A = FL(np.broadcast_to(air, n)); SH = FL(np.ones(n) if shade is None else shade); Pu, Bz = (FL(belt[0]), FL(belt[1])) if belt else (FL(np.zeros(n)), FL(np.zeros(n))); tri = IN(g["tri"], wp.vec3i); r = r or .95 * float(np.median(l[:ne])); dt = 1. / FPS / sub; grid = wp.HashGrid(128, 128, 128)
    grabs = [[g_, None] for g_ in (grab if isinstance(grab, list) else [grab] if grab else [])]
    MW = [W if masks is None or masks[q] is None else FL(w * masks[q]) for q in range(len(solids))]; lo_ = l[o].astype(np.float32)
    full = sub
    for k in range(k0, N):
        half = fine is not None and k > fine; sub = full // 2 if half else full          # after picture `fine` the pictures are 1/60 s apart, the steps stay as they are
        for so in solids: so.frame(k, FPS * 2 if half else FPS)
        if scale: l_.assign((lo_ * scale(k / FPS, E[o])).astype(np.float32))
        if pins is not None: a0, a1 = pins[1](k - 1), pins[1](k); P = np.zeros((n, 3), np.float32)
        if hold: h0, h1 = hold[1](k - 1), hold[1](k); hi = IN(hold[0]); hs = FL(np.broadcast_to(hold[2](k) if callable(hold[2]) else hold[2], len(hold[0]))); hk = float(np.clip(k / 12, 0.05, 1))
        for g_ in grabs:                                                   # several groups of points, each held from its own picture on
            if k == g_[0][0] or (k == k0 and k > g_[0][0]): i_, l_g = g_[0][1](keep[g_[0][0] - 1]); g_[1] = (IN(i_), l_g, FL(np.full(len(i_), g_[0][3]))); print(f'  {tag} {len(i_)} points held from picture {k}', flush=True)
        now = [(g_[1][0], *((lambda m: (g_[1][1] @ m[:, :3].T + m[:, 3]).astype(np.float32))(g_[0][2](q)) for q in (k - 1, k)), g_[1][2], float(np.clip((k - g_[0][0] + 1) / 8, 0, 1))) for g_ in grabs if k >= g_[0][0]]
        ax = belt[2](k) if belt else ((0, 0, 0), (0, 0, 1)); kp = float(np.clip((k / FPS - early) / .6, 0, 1)) if belt else 0.; dm = .97 if k < .4 * FPS else damp; axp, axd = wp.vec3(*map(float, ax[0])), wp.vec3(*map(float, ax[1]))
        for u in range(sub):
            f = (u + 1) / sub; t = (fine + (k - 1 + f - fine) / 2) / FPS if half else (k - 1 + f) / FPS
            for so in solids: so.to(f)
            if pins is not None: P[pins[0]] = a0 * (1 - f) + a1 * f; tg.assign(P)
            if u % 4 == 0: nr.zero_(); wp.launch(norm0, len(tri), [tri, x, nr]); wp.launch(norm1, n, [nr])
            wp.launch(predict, n, [x, xp, v, W, tg, nr, A, SH, wp.vec3(*map(float, wind(t))), float(t), Pu, axp, axd, kp, Bz, dt, drag, vmax])
            if hold: wp.launch(attract, len(hold[0]), [hi, V3(h0 * (1 - f) + h1 * f), x, hs, hk])
            for gi, Ga, Gb, gs, gk in now: wp.launch(attract, len(gi), [gi, V3(Ga * (1 - f) + Gb * f), x, gs, gk])
            for _ in range(turns):
                for q in range(len(c) - 1): wp.launch(stretch, int(c[q + 1] - c[q]), [x, W, E_, l_, al_, int(c[q]), dt])
            if u % 2 == 0: grid.build(x, r * 1.1); wp.launch(selfhit, n, [grid.id, x, xp, W, rs, r, .3, dx]); wp.launch(add, n, [x, dx, .0015])
            for q, so in enumerate(solids): wp.launch(hit, n, [so.m.id, x, xp, MW[q], so.thick, so.mu, dt, .05, .0025, floor, so.deep])
            wp.launch(finish, n, [x, xp, v, dt, dm])
            if soft and u % 2: s.zero_(); cn.zero_(); wp.launch(smooth, len(E_), [E_, v, s, cn]); wp.launch(smooth2, n, [v, W, s, cn, soft])
        keep.append(x.numpy().copy())
        if k % 15 == 0: q = keep[-1]; z = np.linalg.norm(q[E[:ne, 0]] - q[E[:ne, 1]], axis=1) / l[:ne]; print(f"  {tag} {k / FPS:.1f} s  stretch {np.percentile(z, [1, 50, 99]).round(2)} fastest {np.linalg.norm(v.numpy(), axis=1).max():.1f} m/s  {time.time() - t0:.0f} s", flush=True); assert np.isfinite(q).all()
        if time.time() - t0 > box and k < N - 1: np.savez(st + ".tmp.npz", x=x.numpy(), v=v.numpy(), k=k, **pack(keep)); os.replace(st + ".tmp.npz", st); print("  not finished, picture", k, "of", N, flush=True); sys.exit(7)
    X = np.array(keep, np.float32); np.savez(out + ".tmp.npz", **pack(X), **{k: v for k, v in g.items() if isinstance(v, np.ndarray)}); os.replace(out + ".tmp.npz", out)
    if os.path.exists(st): os.remove(st)
    print(f"  {tag} done, {n} points, {time.time() - t0:.0f} s", flush=True); return X


def poke(x, X, T, far=.05):
    """signed distance of points x to the surface (X, T): below 0 = inside"""
    m = wp.Mesh(points=V3(X), indices=IN(np.asarray(T).ravel())); o = FL(np.zeros(len(x))); wp.launch(deep, len(x), [m.id, V3(x), o, far]); return o.numpy()


def hang(root, d0, length, m, solids, warm=60, bend=1e-3, air=.6, wind=lambda t: (0, 0, 0), drag=1.6, mu=.3, thick=None, sub=14, turns=6, damp=.997, first=None, tag="", vmax=4.):
    """loose strands (fringe, hair, thong ends): root (N, n, 3) places through all pictures, d0 (N, n, 3) direction at the root, length (n). The first picture is held for `warm` pictures. -> (N, n, m, 3)"""
    t0 = time.time(); N, n = root.shape[:2]; s = np.linspace(0, 1, m)[None, :, None]; seg = length / (m - 1); f0 = d0[0] if first is None else first; x0 = root[0][:, None] + f0[:, None] * (s * length[:, None, None]); x0[:, 1] = root[0] + d0[0] * seg[:, None]; i = np.arange(n * m).reshape(n, m); E = np.concatenate([np.stack([i[:, :-1], i[:, 1:]], 2).reshape(-1, 2), np.stack([i[:, :-2], i[:, 2:]], 2).reshape(-1, 2)]); l = np.r_[np.repeat(seg, m - 1), np.repeat(seg * 2, m - 2)]; al = np.r_[np.full(n * (m - 1), 1e-8), np.full(n * (m - 2), bend)]; o, c = colour(E, n * m); E_, l_, al_ = IN(E[o], wp.vec2i), FL(l[o]), FL(al[o]); w = np.ones(n * m); w[::m] = 0; w[1::m] = 0; k_ = n * m; W = FL(w); x, xp, v, tg, nr = V3(x0.reshape(-1, 3)), V3(x0.reshape(-1, 3)), V3(np.zeros((k_, 3))), V3(x0.reshape(-1, 3)), V3(np.zeros((k_, 3))); A, SH, Z = FL(np.full(k_, air)), FL(np.ones(k_)), FL(np.zeros(k_)); T = x0.reshape(-1, 3).astype(np.float32).copy(); dt = 1. / FPS / sub; out = []; th = thick or [q.thick for q in solids]; z3 = wp.vec3(0., 0., 0.)
    for k in range(-warm, N):
        q, p = max(k, 0), max(k - 1, 0)
        for so in solids:
            if k <= 0: so.a = so.b = V3(so.X(0)); so.k = 0; so.m.velocities.zero_()
            else: so.frame(k)
        for u in range(sub):
            f = (u + 1) / sub; r = root[p] * (1 - f) + root[q] * f; T[::m] = r; T[1::m] = r + (d0[p] * (1 - f) + d0[q] * f) * seg[:, None]; tg.assign(T); t = (k - 1 + f) / FPS
            if k > 0 or u == 0: [so.to(f) for so in solids]
            wp.launch(predict, k_, [x, xp, v, W, tg, nr, A, SH, wp.vec3(*map(float, wind(max(t, 0.)))), float(t), Z, z3, z3, 0., Z, dt, drag, vmax])
            for _ in range(turns):
                for j in range(len(c) - 1): wp.launch(stretch, int(c[j + 1] - c[j]), [x, W, E_, l_, al_, int(c[j]), dt])
            for so, h in zip(solids, th): wp.launch(hit, k_, [so.m.id, x, xp, W, h, mu, dt, .04, .003, .003, so.deep])
            wp.launch(finish, k_, [x, xp, v, dt, .96 if k < -warm // 2 else damp])
        if k >= 0: out.append(x.numpy().reshape(n, m, 3).copy())
    out = np.array(out, np.float32); assert np.isfinite(out).all(); print("  ", tag, "strands", out.shape, "%.0f s" % (time.time() - t0), flush=True); return out
def vnormals(x, T):
    n = np.zeros_like(x); c = np.cross(x[T[:, 1]] - x[T[:, 0]], x[T[:, 2]] - x[T[:, 0]])
    for k in range(3): n[:, 0] += np.bincount(T[:, k], c[:, 0], len(x)); n[:, 1] += np.bincount(T[:, k], c[:, 1], len(x)); n[:, 2] += np.bincount(T[:, k], c[:, 2], len(x))
    return n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)
def rings(X, on, ax, gap=.0032, nang=240, reach=.03, soft=2.):
    """tight line round the points `on` of every picture: where a belt lies. ax(k) -> point, direction"""
    from scipy.spatial import ConvexHull; from scipy.ndimage import gaussian_filter1d as gf
    an = np.linspace(-np.pi, np.pi, nang, endpoint=False); dirs = np.stack([np.cos(an), np.sin(an)], 1); out = []
    for k in range(len(X)):
        c, a = ax(k); e1 = np.array([1., 0, 0]); e1 = H.unit(e1 - a * (e1 @ a)); e2 = np.cross(a, e1); q = X[k][on] - c; s = np.stack([q @ e1, q @ e2], 1)[np.abs(q @ a) < reach]; hu = s[ConvexHull(s).vertices]; ct = hu.mean(0); hu = hu - ct; nx = np.roll(hu, -1, 0); rad = np.zeros(nang)
        for p, w in zip(hu, nx): ed = w - p; den = dirs[:, 0] * ed[1] - dirs[:, 1] * ed[0]; tt = (p[0] * ed[1] - p[1] * ed[0]) / (den + 1e-12); uu = (p[0] * dirs[:, 1] - p[1] * dirs[:, 0]) / (den + 1e-12); ok = (tt > 0) & (uu >= -1e-6) & (uu <= 1 + 1e-6); rad[ok] = tt[ok]
        rad = gf(rad + gap, soft, mode="wrap"); out.append(c + ct[0] * e1 + ct[1] * e2 + dirs[:, :1] * rad[:, None] * e1 + dirs[:, 1:] * rad[:, None] * e2)
    return np.array(out), an
def strap(R, axd, w=.030, t=.0035, sides=10, wob=.0015):
    """flat belt of width w along the rings R (N, n, 3) -> points (N, n * sides, 3), faces, rest places"""
    N, n, _ = R.shape; ct = R.mean(1, keepdims=True); tn = H.unit(np.roll(R, -1, 1) - np.roll(R, 1, 1)); up = H.unit(axd[:, None] - tn * (tn * axd[:, None]).sum(2, keepdims=True)); ou = np.cross(tn, up); ou = ou * np.sign((ou * (R - ct)).sum(2, keepdims=True)); a = np.linspace(0, 2 * np.pi, sides, endpoint=False) + np.pi / sides; ca = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .45 * w / 2; sa = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .6 * t / 2; j = np.arange(n) / n * 2 * np.pi; wz = wob * (np.sin(2 * j + .4) + .5 * np.sin(5 * j)); X = R[:, :, None] + up[:, :, None] * (ca + wz[:, None])[None, ..., None] + ou[:, :, None] * (sa + t / 2)[None, None, :, None]; i = np.arange(n * sides).reshape(n, sides); F = np.stack([i, np.roll(i, -1, 1), np.roll(np.roll(i, -1, 0), -1, 1), np.roll(i, -1, 0)], 2).reshape(-1, 4); per = np.linalg.norm(np.diff(R[0], axis=0), axis=1).mean(); return X.reshape(N, -1, 3), F, np.stack([np.repeat(np.arange(n) * per, sides), np.tile(ca, n), np.tile(sa, n)], 1)
