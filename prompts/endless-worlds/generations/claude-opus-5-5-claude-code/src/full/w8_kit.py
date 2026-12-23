"""World 8 helper: numpy part builder. Hulls are plated by cutting every face into panels of slightly different height, then dressed with boxes, pipes, domes and windows.
Ships point along +x. Model units: a big ship is about 100 long, and its instance shrinks it."""
import math
import numpy as np
TAU = 2 * math.pi; R0, R1, WIND = .5, 38.0, 2.6       # galaxy map radii, and how tightly the arms wind: angle = WIND * ln r
def ss(a, b, x): y = np.clip((x - a) / (b - a), 0, 1); return y * y * (3 - 2 * y)
def unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def rz(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
def rx(a): c, s = math.cos(a), math.sin(a); return np.array([[1.0, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1.0, 0], [-s, 0, c]])
def frame(z, up=(0, 0, 1)):
    """Rotation taking +z to z."""
    z = unit(z); x = np.cross(up, z); x = np.array([1.0, 0, 0]) if np.linalg.norm(x) < 1e-6 else unit(x); return np.c_[x, np.cross(z, x), z]
def euler(M):
    """Rotation matrices (n,3,3) to XYZ euler angles (n,3)."""
    M = np.asarray(M).reshape(-1, 3, 3); sy = np.hypot(M[:, 0, 0], M[:, 1, 0]); return np.c_[np.arctan2(M[:, 2, 1], M[:, 2, 2]), np.arctan2(-M[:, 2, 0], sy), np.arctan2(M[:, 1, 0], M[:, 0, 0])]
BOXF = np.array([[4, 5, 6, 7], [3, 2, 1, 0], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])
SGN = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]], float)

class P:
    """A part: blocks of (vertices, faces, material, smooth, random number per face, uv per vertex)."""
    def __init__(s, seed=0): s.b = []; s.rng = np.random.default_rng(seed)
    def add(s, V, F, mat, smooth=False, rnd=None, uv=None):
        V = np.asarray(V, float).reshape(-1, 3); F = np.asarray(F, int); s.b.append((V, F, mat, smooth, s.rng.random(len(F)) if rnd is None else np.broadcast_to(np.asarray(rnd, float), (len(F),)), uv)); return s
    def put(s, p, R=None, t=(0, 0, 0), k=1.0, remap=None):
        for V, F, m, sm, r, uv in p.b: V = V * k; V = V if R is None else V @ np.asarray(R).T; s.b.append((V + np.asarray(t, float), F, (remap or {}).get(m, m), sm, r, uv))
        return s
    def many(s, p, T, R=None, k=1.0, remap=None):
        """Merge copies of p at positions T (n,3), rotations R (n,3,3), sizes k (n,) or a number."""
        T = np.atleast_2d(np.asarray(T, float)); n = len(T); k = np.broadcast_to(np.asarray(k, float), (n,)); R = np.broadcast_to(np.eye(3) if R is None else np.asarray(R, float), (n, 3, 3))
        for V, F, m, sm, r, uv in p.b:
            W = np.einsum('nij,vj->nvi', R, V) * k[:, None, None] + T[:, None]; G = F[None] + (np.arange(n) * len(V))[:, None, None]; s.b.append((W.reshape(-1, 3), G.reshape(-1, F.shape[1]), (remap or {}).get(m, m), sm, (r[None] * .6 + s.rng.random((n, 1)) * .4).ravel(), None if uv is None else np.tile(uv, (n, 1))))
        return s
    def without(s, *mats, remap=None):
        q = P(0); q.b = [(V, F, (remap or {}).get(m, m), sm, r, uv) for V, F, m, sm, r, uv in s.b if m not in mats]; return q
    def faces(s): return sum(len(b[1]) for b in s.b)
    def bounds(s): V = np.concatenate([b[0] for b in s.b]); return V.min(0), V.max(0)
    # ---- shapes
    def boxes(s, C, H, mat, R=None, top=1.0, rnd=None):
        """Many boxes at once: centres (n,3), half sizes (n,3), rotations (3,3) or (n,3,3); top shrinks the +z face."""
        C = np.atleast_2d(np.asarray(C, float)); n = len(C)
        if not n: return s
        H = np.broadcast_to(np.asarray(H, float), (n, 3)); top = np.broadcast_to(np.asarray(top, float), (n,)); q = np.empty((n, 8, 3)); q[:, :4, :2] = SGN * H[:, None, :2]; q[:, :4, 2] = -H[:, None, 2]; q[:, 4:, :2] = SGN * H[:, None, :2] * top[:, None, None]; q[:, 4:, 2] = H[:, None, 2]
        if R is not None: q = np.einsum('nij,nvj->nvi', np.broadcast_to(np.asarray(R, float), (n, 3, 3)), q)
        r = s.rng.random(n) if rnd is None else np.broadcast_to(np.asarray(rnd, float), (n,)); return s.add((q + C[:, None]).reshape(-1, 3), (BOXF[None] + (np.arange(n) * 8)[:, None, None]).reshape(-1, 4), mat, rnd=np.repeat(r, 6))
    def bars(s, A, B, w, mat, up=(0, 0, 1)):
        """Square rods from A to B."""
        A, B = np.atleast_2d(np.asarray(A, float)), np.atleast_2d(np.asarray(B, float)); d = B - A; L = np.linalg.norm(d, axis=1); ok = L > 1e-9; A, B, d, L = A[ok], B[ok], d[ok], L[ok]; z = d / L[:, None]; u = np.broadcast_to(np.asarray(up, float), z.shape).copy(); u[np.abs((u * z).sum(1)) > .98] = (1, 0, 0); x = unit(np.cross(u, z)); R = np.stack([x, np.cross(z, x), z], -1); w = np.broadcast_to(np.asarray(w, float), ok.shape)[ok]
        return s.boxes((A + B) / 2, np.c_[w, w, L / 2], mat, R)
    def lathe(s, prof, seg, mat, R=None, t=(0, 0, 0), smooth=True, a0=0.0, a1=TAU, rnd=None, uv=False):
        """Profile [(r, z), ...] turned about z."""
        p = np.asarray(prof, float); full = abs(a1 - a0 - TAU) < 1e-6; m = seg if full else seg + 1; a = a0 + (a1 - a0) * np.arange(m) / seg; k = len(p); V = np.stack([p[:, :1] * np.cos(a), p[:, :1] * np.sin(a), np.repeat(p[:, 1:2], m, 1)], -1).reshape(-1, 3)
        j = np.arange(seg); j2 = (j + 1) % m; F = np.concatenate([np.c_[i * m + j, i * m + j2, (i + 1) * m + j2, (i + 1) * m + j] for i in range(k - 1)]); V = V if R is None else V @ np.asarray(R).T; return s.add(V + np.asarray(t, float), F, mat, smooth, rnd)
    def tube(s, path, r, mat, seg=6, closed=False):
        Q = np.asarray(path, float); n = len(Q); T = np.roll(Q, -1, 0) - np.roll(Q, 1, 0) if closed else np.gradient(Q, axis=0); T = unit(T); N = np.cross(T, (0, 0, 1)); bad = np.linalg.norm(N, axis=1) < 1e-4; N[bad] = np.cross(T[bad], (0, 1, 0)); N = unit(N); B = np.cross(T, N); a = np.arange(seg) * TAU / seg; r = np.broadcast_to(np.asarray(r, float), (n,))
        V = (Q[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * N[:, None] + np.sin(a)[None, :, None] * B[:, None])).reshape(-1, 3); m = n if closed else n - 1; i, j = np.meshgrid(np.arange(m), np.arange(seg), indexing='ij'); i, j = i.ravel(), j.ravel(); i2, j2 = (i + 1) % n, (j + 1) % seg; return s.add(V, np.c_[i * seg + j, i * seg + j2, i2 * seg + j2, i2 * seg + j], mat, True)
    def ball(s, c, r, mat, nu=16, nv=8, sq=1.0, lo=-math.pi / 2): a = np.linspace(lo, math.pi / 2, nv + 1); return s.lathe(np.c_[r * np.cos(a), r * np.sin(a) * sq], nu, mat, t=c)
    def truss(s, a, b, w, bays, mat, rod=.07, up=(0, 0, 1)):
        """Square lattice girder from a to b: four rails, rungs and one diagonal a side."""
        a, b = np.asarray(a, float), np.asarray(b, float); R = frame(b - a, up); t = np.linspace(0, 1, bays + 1)[:, None]; C = a + (b - a) * t; K = [(R[:, 0] * x + R[:, 1] * y) * w / 2 for x, y in SGN]; r = w * rod; A, B = [], []
        for i in range(4):
            p, q = C + K[i], C + K[(i + 1) % 4]; A += [p[:1], p, p[:-1] if i % 2 else q[:-1]]; B += [p[-1:], q, q[1:] if i % 2 else p[1:]]
        return s.bars(np.concatenate(A), np.concatenate(B), r, mat)
    # ---- plated hulls
    def panels(s, Q, size, mat, h=(.02, .30), gap=.05, cham=.10, accent=None, skip=.04, seed=None, base='dark', jitter=.35, long=1.6):
        """Cut each quad of Q (n,4,3) into plates about 'size' wide, each with its own height and chamfered edge. accent(centres) -> bool picks plates for the accent paint. Returns (centres, normals, u axes, half sizes, height)."""
        r = s.rng if seed is None else np.random.default_rng(seed); Q = np.asarray(Q, float); n = len(Q); lu = (np.linalg.norm(Q[:, 1] - Q[:, 0], axis=1) + np.linalg.norm(Q[:, 2] - Q[:, 3], axis=1)) / 2; lv = (np.linalg.norm(Q[:, 3] - Q[:, 0], axis=1) + np.linalg.norm(Q[:, 2] - Q[:, 1], axis=1)) / 2
        s.add(Q.reshape(-1, 3), np.arange(n * 4).reshape(-1, 4), base); q = np.arange(n); B = np.tile([0.0, 1, 0, 1], (n, 1))
        for _ in range(16):
            w, hh = (B[:, 1] - B[:, 0]) * lu[q] / long, (B[:, 3] - B[:, 2]) * lv[q]; lim = size * r.uniform(1 - jitter, 1 + 2.2 * jitter, len(q)); cut = np.maximum(w, hh) > lim
            if not cut.any(): break
            c = r.uniform(.32, .68, len(q)); au = w >= hh; X, Y = B.copy(), B.copy(); mu, mv = B[:, 0] + c * (B[:, 1] - B[:, 0]), B[:, 2] + c * (B[:, 3] - B[:, 2]); X[:, 1] = np.where(au, mu, B[:, 1]); Y[:, 0] = np.where(au, mu, B[:, 0]); X[:, 3] = np.where(au, B[:, 3], mv); Y[:, 2] = np.where(au, B[:, 2], mv)
            B = np.concatenate([B[~cut], X[cut], Y[cut]]); q = np.concatenate([q[~cut], q[cut], q[cut]])
        keep = r.random(len(q)) > skip; B, q = B[keep], q[keep]; N = unit(np.cross(Q[:, 2] - Q[:, 0], Q[:, 3] - Q[:, 1]))[q]; U = unit((Q[:, 1] - Q[:, 0]) + (Q[:, 2] - Q[:, 3]))[q]
        def at(u, v): return (Q[q, 0] * ((1 - u) * (1 - v))[:, None] + Q[q, 1] * (u * (1 - v))[:, None] + Q[q, 2] * (u * v)[:, None] + Q[q, 3] * ((1 - u) * v)[:, None])
        gu, gv = np.minimum(gap / np.maximum(lu[q], 1e-6), .2 * (B[:, 1] - B[:, 0])), np.minimum(gap / np.maximum(lv[q], 1e-6), .2 * (B[:, 3] - B[:, 2])); cu, cv = gu + np.minimum(cham / np.maximum(lu[q], 1e-6), .25 * (B[:, 1] - B[:, 0])), gv + np.minimum(cham / np.maximum(lv[q], 1e-6), .25 * (B[:, 3] - B[:, 2]))
        hgt = h[0] + (h[1] - h[0]) * r.random(len(q)) ** 2.2; V = np.empty((len(q), 8, 3))
        for j, (a, b) in enumerate(((0, 2), (1, 2), (1, 3), (0, 3))):
            su, sv = (1, -1)[a == 1], (1, -1)[b == 3]; V[:, j] = at(B[:, a] + su * gu, B[:, b] + sv * gv); V[:, 4 + j] = at(B[:, a] + su * cu, B[:, b] + sv * cv) + N * hgt[:, None]
        C = V[:, 4:].mean(1); acc = np.zeros(len(q), bool) if accent is None else accent(C); rn = r.random(len(q)); F = BOXF[[0, 2, 3, 4, 5]]
        for m, k in ((mat, ~acc), ('accent', acc)):
            if k.any(): nk = k.sum(); s.add(V[k].reshape(-1, 3), (F[None] + (np.arange(nk) * 8)[:, None, None]).reshape(-1, 4), m, rnd=np.repeat(rn[k], 5))
        return C, N, U, np.c_[(B[:, 1] - B[:, 0]) * lu[q] / 2 - gap, (B[:, 3] - B[:, 2]) * lv[q] / 2 - gap], hgt
    def greeble(s, pan, n, size, mats=('hull', 'dark', 'metal'), tall=.8, seed=None):
        """Boxes, stacked boxes, pipes and little domes on plated faces, in clusters rather than evenly."""
        r = s.rng if seed is None else np.random.default_rng(seed); C, N, U, H, _ = pan
        if not len(C) or n < 1: return s
        ar = H[:, 0] * H[:, 1]; hot = r.random(len(C)) ** 3; pr = ar * hot; pr /= pr.sum(); k = r.choice(len(C), int(n), p=pr); W = np.cross(N[k], U[k]); a, b = r.uniform(-.85, .85, (2, len(k))); c = C[k] + U[k] * (a * H[k, 0])[:, None] + W * (b * H[k, 1])[:, None]; R = np.stack([U[k], W, N[k]], -1)
        sx = size * r.lognormal(-.2, .55, len(k)); sy = size * r.lognormal(-.4, .5, len(k)); sz = tall * np.minimum(sx, sy) * r.uniform(.25, 1.0, len(k)); sx, sy = np.minimum(sx, H[k, 0] * .9), np.minimum(sy, H[k, 1] * .9); kind = r.random(len(k)); m = r.choice(len(mats), len(k), p=[.79, .07, .14][:len(mats)] if len(mats) == 3 else None)
        for j, mt in enumerate(mats):
            g = (m == j) & (kind < .86); s.boxes(c[g] + N[k][g] * sz[g, None], np.c_[sx, sy, sz][g], mt, R[g], r.choice([1, 1, .82, .6], g.sum())); g2 = g & (kind < .30); s.boxes(c[g2] + N[k][g2] * (2 * sz[g2, None] + sz[g2, None] * .4), np.c_[sx * .55, sy * .6, sz * .4][g2], mt, R[g2], .8)
        g = kind >= .86; L = np.minimum(H[k, 0] * .8, size * 5)[g]; off = N[k][g] * (size * .16); s.bars(c[g] - U[k][g] * L[:, None] + off, c[g] + U[k][g] * L[:, None] + off, size * .11, 'metal', (.1, .2, 1)); return s
    def windows(s, A, B, N, n, w, hh, lit=.3, seed=None, frame_=True):
        """A row of n windows from A to B on a face with normal N; a few are lit, in runs."""
        r = s.rng if seed is None else np.random.default_rng(seed); A, B, N = np.asarray(A, float), np.asarray(B, float), unit(N); t = (np.arange(n) + .5) / n; C = A + (B - A) * t[:, None] + N * hh * .12; u = unit(B - A); R = np.stack([u, np.cross(N, u), N], -1); f = np.sin(t * r.uniform(8, 30) + r.uniform(0, 6)) + r.normal(0, .7, n); on = f > np.quantile(f, 1 - lit); k = r.random(n) > .12
        for m, g in (('lit', on & k), ('glass', ~on & k)): s.boxes(C[g], (w / 2, hh / 2, hh * .10), m, R)
        return s
    def antenna(s, p, h, w=.06, mat='metal'): p = np.asarray(p, float); s.bars([p, p + [0, 0, h * .55]], [p + [0, 0, h * .55], p + [0, 0, h]], [w, w * .5], mat); q = p + np.array([0, 0, 1])[None] * (h * np.array([.45, .62, .8]))[:, None]; e = h * np.array([.10, .07, .045])[:, None] * [0, 1, 0]; return s.bars(q - e, q + e, w * .5, mat)
    def dish(s, p, r, d, mat='hull'): a = np.linspace(0, 1, 6); R = frame(d); return s.lathe(np.c_[r * a, r * .38 * a ** 2], 20, mat, R, p).lathe(np.c_[r * a[::-1], r * .38 * a[::-1] ** 2 - .03 * r], 20, 'dark', R, p).bars([p], [np.asarray(p) + R[:, 2] * r * .6], r * .03, 'metal')
    def nozzle(s, p, r, L, d=(-1, 0, 0), seg=24):
        """Engine bell: ribbed outside, glowing throat."""
        R = frame(d); s.lathe([(r * .55, 0), (r * .62, L * .1), (r * .70, L * .1), (r * .72, L * .2), (r * .66, L * .22), (r * .80, L * .5), (r * .88, L * .5), (r * .88, L * .58), (r * .82, L * .58), (r * .98, L), (r * .90, L), (r * .74, L * .55), (r * .5, L * .2)], seg, 'metal', R, p, False); s.lathe([(r * .66, L * .34), (r * .34, L * .30), (1e-4, L * .28)], seg, 'throat', R, p)
        z = np.linspace(0, 1, 9); m = 16; pr = np.c_[r * .80 * (1 - .62 * z ** .8), L * .5 + z * L * 3.4]; s.lathe(pr, m, 'plume', R, p); V, F, mt, sm, rn, _ = s.b.pop(); s.b.append((V, F, mt, sm, rn, np.c_[np.repeat(z, m), np.zeros((len(V), 2))])); s.ball(np.asarray(p, float) + R[:, 2] * L * .7, r * 1.9, 'halo', 12, 6); return s
    def loft(s, X, S):
        """Quads between cross-sections S (k sections, m points (y,z)) at stations X; returns them as [side][segment]."""
        S = np.asarray(S, float); V = np.concatenate([np.broadcast_to(np.asarray(X, float)[:, None, None], S.shape[:2] + (1,)), S], -1); m = S.shape[1]; out = []
        for j in range(m): a, b = V[:, j], V[:, (j + 1) % m]; out.append(np.stack([a[1:], a[:-1], b[:-1], b[1:]], 1))
        return out
    def caps(s, X, S, mat='dark'):
        for i in (0, -1): V = np.c_[np.full(len(S[i]), X[i]), S[i]]; c = V.mean(0); n = len(V); j = np.arange(n); q = np.c_[j, (j + 1) % n, np.full(n, n)]; s.add(np.r_[V, c[None]], q if i else q[:, ::-1], mat)
        return s

def octo(w, h, c=.35, y=0.0, z=0.0, fl=1.0):
    """Eight-sided hull section, wider at the belt; fl scales the keel width. Counter-clockwise seen from +x."""
    a, b, k = w / 2, h / 2, c; return np.array([(-a * k * fl, -b), (a * k * fl, -b), (a, -b * .25), (a, b * .2), (a * (1 - k * .55), b * .85), (a * (1 - k) * .55, b), (-a * (1 - k) * .55, b), (-a * (1 - k * .55), b * .85), (-a, b * .2), (-a, -b * .25)]) + [y, z]

# ---- rocks
def vn3(p, seed=0):
    """Smooth value noise in space, 0..1, the same on every machine."""
    i = np.floor(p).astype(np.int64); f = p - i; f = f * f * (3 - 2 * f); out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = ((i[:, 0] + dx) * 374761393 + (i[:, 1] + dy) * 668265263 + (i[:, 2] + dz) * 2147483647 + seed * 1274126177) & 0xffffffff; h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff; h = (h ^ (h >> 16)) / 4294967296.0
                out = out + h * np.where(dx, f[:, 0], 1 - f[:, 0]) * np.where(dy, f[:, 1], 1 - f[:, 1]) * np.where(dz, f[:, 2], 1 - f[:, 2])
    return out
def fb3(p, seed=0, oct=4): return sum(vn3(p * 2 ** k, seed + k) * .5 ** k for k in range(oct)) / sum(.5 ** k for k in range(oct))
def rock_shape(d, seed, rough=1.0, crat=10, flat=3):
    """Radius of a rock in directions d: lumps, a few sliced faces, craters."""
    r = np.random.default_rng(seed); q = .62 + .75 * fb3(d * 1.3 + seed * 7.1, seed, 3) + .16 * rough * (fb3(d * 5 + seed, seed + 9, 4) - .5)
    for _ in range(flat): n = unit(r.normal(size=3)); h = r.uniform(.62, .9); q = np.minimum(q, h / np.maximum(d @ n, 1e-3) * (d @ n > .05) + 9 * (d @ n <= .05))
    for _ in range(crat): n = unit(r.normal(size=3)); a = r.uniform(.10, .42); x = np.arccos(np.clip(d @ n, -1, 1)) / a; q = q + a * .30 * (np.where(x < 1, x * x - 1, 0) + .35 * np.exp(-((x - 1) / .18) ** 2))
    return q
def rock(seed, nu=28, nv=14, **k):
    """A rock of radius about 1 (cube sphere, so no pinched poles)."""
    p = P(seed); n = max(nu // 4, 3); g = np.linspace(-1, 1, n + 1); g = np.tan(g * math.pi / 4); a, b = np.meshgrid(g, g, indexing='ij'); st = np.array([.8, .95, 1.2])[np.random.default_rng(seed).permutation(3)]
    for ax in range(3):
        for sg in (-1, 1):
            d = np.empty((n + 1, n + 1, 3)); d[..., ax] = sg; d[..., (ax + 1) % 3] = a; d[..., (ax + 2) % 3] = b * sg; d = unit(d.reshape(-1, 3)); V = d * rock_shape(d, seed, **k)[:, None] * st; i, j = np.meshgrid(np.arange(n), np.arange(n), indexing='ij'); i, j = i.ravel(), j.ravel(); m = n + 1; p.add(V, np.c_[i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1], 'rock', True)
    return p
