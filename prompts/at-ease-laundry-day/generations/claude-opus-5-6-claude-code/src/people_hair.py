"""Hair, brows, lashes and eyeballs on the resting head (copied from By Land, pe_trim.py)."""
import os, sys, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import people_cloth as C, people_human as H, people_make as K, warp as wp
from scipy.spatial import cKDTree
unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


@wp.kernel
def near(m: wp.uint64, x: wp.array(dtype=wp.vec3), f: wp.array(dtype=int), uv: wp.array(dtype=wp.vec2)):
    i = wp.tid(); q = wp.mesh_query_point_no_sign(m, x[i], .2); f[i] = q.face; uv[i] = wp.vec2(q.u, q.v)
def frame(a, b, c): x = unit(b - a); n = unit(np.cross(b - a, c - a)); return np.stack([x, np.cross(n, x), n], 1)
def scatter(v, T, n, w, r):
    """n places on triangles T, density w per point"""
    e = np.cross(v[T[:, 1]] - v[T[:, 0]], v[T[:, 2]] - v[T[:, 0]]); ar = np.linalg.norm(e, axis=1); p = ar * w[T].mean(1); i = r.choice(len(T), n, p=p / p.sum()); a, b = r.random(n), r.random(n); f = a + b > 1; a[f], b[f] = 1 - a[f], 1 - b[f]; return v[T[i, 0]] + (v[T[i, 1]] - v[T[i, 0]]) * a[:, None] + (v[T[i, 2]] - v[T[i, 0]]) * b[:, None], (e / (ar[:, None] + 1e-12))[i]
def grow(p, d, L, k, bend=0., curl=0., r=None, down=(0, 0, -1.)):
    """strand from p along d, length L, bent towards `down`"""
    out = [p]; st = (L / (k - 1))[:, None]; q = r.normal(0, 1, (len(p), 3)) if r is not None else np.zeros((len(p), 3))
    for j in range(1, k): d = unit(d + np.array(down) * bend + q * curl); out.append(out[-1] + d * st)
    return np.stack(out, 1)


def margin(h, p):
    """how far inside the hair a place on the resting head lies (metres, below 0 = bare): nape, over the ear, sideburn, temple, forehead"""
    v = h.v0[:13380]; W = h.b["W"][:13380, h.I["head"]]; s = h.k / .1; z1 = v[:, 2].max(); b = (W > .5) & (v[:, 2] > z1 - .16) & (v[:, 2] < z1 - .07); e = np.flatnonzero(b & (np.abs(v[:, 0]) > np.abs(v[b, 0]).max() - .012)); y0, y1, z0, zt = v[e, 1].min(), v[e, 1].max(), v[e, 2].min(), v[e, 2].max(); yf = v[W > .5, 1].min() - h.__dict__.get("low_hair", 0.) * s; y, z = p[:, 1], p[:, 2]
    low = np.interp(y, [yf + .040 * s, y0 - .030 * s, y0 - .024 * s, y0 - .001, y0 + .004, y1 - .002, y1 + .004, y1 + .012 * s, y1 + .05 * s], [zt + .040 * s, zt + .004, .45 * z0 + .55 * zt, .45 * z0 + .55 * zt, zt - .009 * s, zt - .009 * s, .5 * (z0 + zt), z0 - .012 * s, z0 - .036 * s]); return np.minimum((z - low) * .85, y - (yf + .040 * s + .10 * np.maximum(z1 - .060 * s - z, 0)))
def roots(h, n, r):
    """places where hair grows: thin and uneven at the edge"""
    v = h.v0[:13380]; T = K.tris(h); m = margin(h, v); ear = np.abs(v[:, 0]) > .088 * h.k / .1; T = T[(m[T] > -.02).any(1) & ~ear[T].any(1) & (h.b["W"][:13380, h.I["head"]][T] > .3).all(1)]; P, N = [], []; k = 0
    while k < n: p, no = scatter(v, T, 2 * n, np.ones(13380), r); on = margin(h, p) + r.normal(0, .0016, len(p)) + .0018 * np.sin(p[:, 1] * 900) * np.sin(p[:, 2] * 700 + 1) > r.random(len(p)) ** 2 * .007; P.append(p[on]); N.append(no[on]); k += on.sum()
    return np.concatenate(P)[:n], np.concatenate(N)[:n]
def clumps(S, r, size=.006, much=.8, p=1.2, stray=.08):
    """hairs lie together in locks of about `size` metres, closer towards the tips"""
    n = len(S); c = np.sort(r.choice(n, max(8, int(n * .5)), replace=False)); keep = []; tree = cKDTree(S[c, 0]); gone = np.zeros(len(c), bool)
    for i in r.permutation(len(c)):
        if not gone[i]: keep.append(c[i]); gone[tree.query_ball_point(S[c[i], 0], size)] = True
    keep = np.array(keep); i = cKDTree(S[keep, 0]).query(S[:, 0] + r.normal(0, size * .18, (n, 3)))[1]; u = np.linspace(0, 1, S.shape[1]) ** p * much; w = u[None] * np.where(r.random(n) < stray, .1, r.uniform(.8, 1.08, n))[:, None]; return S + (S[keep][i] - S) * np.minimum(w, .97)[..., None]
def eye_at(h): e = [h.v0[a:b] for a, b in ((14598, 14670), (14670, 14742))]; return [((q.min(0) + q.max(0)) / 2, np.ptp(q[:, 0]) / 2) for q in e]
def front(h, x, z):
    """points on the face at (x, z), from the front, and their normals"""
    v = h.v0[:13380]; T = K.tris(h); m = wp.Mesh(points=C.V3(v), indices=C.IN(T.ravel())); n = len(x); o = C.V3(np.c_[x, np.full(n, -.6), z]); f = wp.zeros(n, dtype=int); u = wp.zeros(n, dtype=wp.vec2); wp.launch(ray, n, [m.id, o, f, u]); f, u = f.numpy(), u.numpy(); t = T[f]; b = np.c_[u, 1 - u.sum(1)]; a = v[t]; return np.einsum("nk,nkd->nd", b, a), unit(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])), f >= 0
@wp.kernel
def ray(m: wp.uint64, o: wp.array(dtype=wp.vec3), f: wp.array(dtype=int), uv: wp.array(dtype=wp.vec2)):
    i = wp.tid(); q = wp.mesh_query_ray(m, o[i], wp.vec3(0.0, 1.0, 0.0), 2.0); f[i] = -1
    if q.result: f[i] = q.face; uv[i] = wp.vec2(q.u, q.v)
def brows(h, n=1100, seed=5, L=.0085, thick=1., high=0., out_=1.):
    r = np.random.default_rng(seed); s = h.k / .1; A = []
    for c, _ in eye_at(h): sg = np.sign(c[0]); u = r.random(n // 2) ** .9; x = c[0] + sg * (-.017 + .042 * u * out_) * s; z = c[2] + (.0185 + high + .0055 * np.sin(u * 2.6) + r.normal(0, .0019 * thick, n // 2) * (1.25 - .7 * u)) * s; p, m, ok = front(h, x, z); d = np.stack([sg * (.4 + .6 * u), 0 * u, .5 - .9 * u], 1) + m * .30; A.append(grow(p - m * .0004, unit(d), L * s * r.uniform(.6, 1.2, len(u)), 5, .05, .06, r)[ok])
    return np.concatenate(A)
def lashes(h, seed=6, n=150):
    """upper and lower edge of the lids: skin points that touch the eyeball"""
    r = np.random.default_rng(seed); s = h.k / .1; v = h.v0[:13380]; A = []
    for c, R in eye_at(h):
        d = np.linalg.norm(v - c, axis=1); m = np.flatnonzero((d < R * 1.16) & (v[:, 1] < c[1] - R * .30)); q = v[m]; x = (q[:, 0] - c[0]) / R
        for up in (1, -1):
            g = np.linspace(-1.0, 1.05, 24); e = []
            for a in g: w = np.abs(x - a) < .12; w &= (q[:, 2] - c[2]) * up > -.25 * R; w &= np.abs(q[:, 2] - c[2]) < .75 * R; e.append(np.nan if not w.any() else (q[w, 2].min() if up > 0 else q[w, 2].max()))
            e = np.array(e); ok = ~np.isnan(e)
            if ok.sum() < 6: continue
            u = r.uniform(-.95, 1., n if up > 0 else n // 2); z = np.interp(u, g[ok], e[ok]) + up * .0006; p, mm, k = front(h, c[0] + u * R, z); D = np.stack([u * .8 * np.sign(1), np.full(len(u), -1.), up * np.full(len(u), .25)], 1); A.append(grow(p, unit(D + r.normal(0, .12, D.shape)), (.0075 if up > 0 else .0042) * s * r.uniform(.6, 1.1, len(u)), 5, .22, 0, r, (0, -.1, up))[k])
    return np.concatenate(A) if A else np.zeros((1, 5, 3))
def balls(h):
    """eyeballs at rest, looking ahead: points, faces, angle from the pupil, place around it"""
    V, F, A, B, I = [], [], [], [], []; nu, nv = 56, 44; th = np.r_[np.linspace(.001, 42, 26), np.linspace(47, 179.99, nv - 26)]; ph = np.arange(nu) * 2 * np.pi / nu; tt, pp = np.meshgrid(np.radians(th), ph, indexing="ij"); D = np.stack([np.sin(tt) * np.cos(pp), -np.cos(tt), np.sin(tt) * np.sin(pp)], 2).reshape(-1, 3); i = np.arange(nu * nv).reshape(nv, nu); Q = np.stack([i[:-1], np.roll(i[:-1], -1, 1), np.roll(i[1:], -1, 1), i[1:]], 2).reshape(-1, 4); a = np.degrees(tt).ravel()
    for j, (c, R) in enumerate(eye_at(h)): V.append(c + D * (R * (1 + .045 * np.exp(-(a / 24) ** 2)) * .992)[:, None]); F.append(Q[:, ::-1] + j * len(D)); A.append(a); B.append(D); I.append(np.full(len(D), j))
    return dict(v=np.concatenate(V), F=np.concatenate(F), a=np.concatenate(A), d=np.concatenate(B), i=np.concatenate(I), c=np.array([c for c, _ in eye_at(h)]))


def lay(h, p, no, d, L, k, lift, bend=.1, wob=.05, r=None, down=(0, 0, -1.)):
    """strands that lie on the skin of the resting head: each step is pushed out to `lift` (n)"""
    v = h.v0[:13380]; T = K.tris(h); m = wp.Mesh(points=C.V3(v), indices=C.IN(T.ravel())); n = len(p); X = [p]; st = (L / (k - 1))[:, None]; d = unit(d); q = r.normal(0, 1, (n, 3)); f, u, o = wp.zeros(n, dtype=int), wp.zeros(n, dtype=wp.vec2), wp.zeros(n, dtype=float)
    for j in range(1, k):
        d = unit(d + np.array(down) * bend + q * wob); x = X[-1] + d * st; w = C.V3(x); wp.launch(C.deep, n, [m.id, w, o, .05]); wp.launch(near, n, [m.id, w, f, u]); s = o.numpy(); t = T[f.numpy()]; e = unit(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])); li = lift * min(1, j / 2); x = x + e * np.maximum(li - s, 0)[:, None]; d = unit(x - X[-1]); X.append(x)
    return np.stack(X, 1)
def short(h, n=26000, L=.05, seed=9, lift=(.001, .010), fro=-.1, z0=None, lock=None):
    """hair cut with a knife weeks ago, lies back and down; n strands"""
    r = np.random.default_rng(seed); p, no = roots(h, n, r); top = h.v0[:13380, 2].max(); s = h.k / .1; up = np.clip((p[:, 2] - (top - .07 * s)) / (.05 * s), 0, 1)[:, None]; side = np.sign(p[:, 0])[:, None] * np.array([[1, 0, 0]]); d = (1 - up) * (np.array([0, .55, -.8]) + no * .25) + up * (np.array([.1, .55, 0]) + side * .5 + no * .3); return lay(h, p - no * .0006, no, d, L * r.uniform(.45, 1.15, n), 9, r.uniform(*lift, n), .16, .10, r) if not lock else clumps(lay(h, p - no * .0006, no, d, L * r.uniform(.6, 1.1, n), 9, r.uniform(*lift, n), .16, .06, r), r, *lock)
