"""numpy shapes for the gingerbread town: noise, flat pieces with thick rounded edges, icing sheets that run over an edge, pipes, blobs. Everything is triangles."""
import numpy as np, contextlib, math
RNG = np.random.default_rng(20261224)
def _hash(i, j, k, s):
    h = (i * 73856093) ^ (j * 19349663) ^ (k * 83492791) ^ (int(s) * 2654435 + 1013); h &= 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff; h = ((h ^ (h >> 16)) * 668265263) & 0xffffffff; return h ^ (h >> 15)
def pn(P, f=1.0, seed=0):
    """gradient noise about -1..1; f = 1 / wavelength"""
    P = np.asarray(P, np.float64)
    if P.shape[1] == 2: P = np.concatenate([P, np.zeros((len(P), 1))], 1)
    if len(P) > 300000: return np.concatenate([pn(P[i:i + 300000], f, seed) for i in range(0, len(P), 300000)])
    X = P * f + 37.13 + seed * 5.171; I = np.floor(X).astype(np.int64); X = X - I; W = X * X * X * (X * (X * 6 - 15) + 10); o = 0.0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                h = _hash(I[:, 0] + a, I[:, 1] + b, I[:, 2] + c, seed)
                g = ((h & 1023) / 511.5 - 1) * (X[:, 0] - a) + (((h >> 10) & 1023) / 511.5 - 1) * (X[:, 1] - b) + (((h >> 20) & 1023) / 511.5 - 1) * (X[:, 2] - c)
                o = o + g * (W[:, 0] if a else 1 - W[:, 0]) * (W[:, 1] if b else 1 - W[:, 1]) * (W[:, 2] if c else 1 - W[:, 2])
    return o * 1.35
def fbm(P, f, oct=3, seed=0, gain=.5):
    a, s, t = 1.0, 0.0, 0.0
    for i in range(oct): s = s + a * pn(P, f * 2.03 ** i, seed + i * 11); t += a; a *= gain
    return s / t
def S(a, b, v): u = np.clip((np.asarray(v, float) - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
# ---- matrices
def T(x=0, y=0, z=0): M = np.eye(4); M[:3, 3] = (x, y, z); return M
def Rz(a): c, s = math.cos(a), math.sin(a); M = np.eye(4); M[0, 0] = c; M[0, 1] = -s; M[1, 0] = s; M[1, 1] = c; return M
def Rx(a): c, s = math.cos(a), math.sin(a); M = np.eye(4); M[1, 1] = c; M[1, 2] = -s; M[2, 1] = s; M[2, 2] = c; return M
def Ry(a): c, s = math.cos(a), math.sin(a); M = np.eye(4); M[0, 0] = c; M[0, 2] = s; M[2, 0] = -s; M[2, 2] = c; return M
def Sc(k): M = np.eye(4); k = (k, k, k) if np.isscalar(k) else k; M[0, 0], M[1, 1], M[2, 2] = k; return M
def frame(O, X, Y, Nn):
    M = np.eye(4); M[:3, 0] = X; M[:3, 1] = Y; M[:3, 2] = Nn; M[:3, 3] = O; return M
CUR = [np.eye(4)]; LOD = [1.0]
@contextlib.contextmanager
def at(*Ms):
    M = CUR[-1]
    for m in Ms: M = M @ m
    CUR.append(M)
    try: yield
    finally: CUR.pop()
def app(M, V): return np.asarray(V) @ M[:3, :3].T + M[:3, 3]
# ---- bags: one per material
class Bag:
    all = {}
    def __init__(s, name): s.name = name; s.V = []; s.F = []; s.E = []; s.R = []; s.C = []; s.n = 0; Bag.all[name] = s
    def add(s, V, F, e=1.0, r=None, c=(1, 1, 1), closed=False):
        V = np.asarray(V, float); F = np.asarray(F, np.int64)
        if len(F) == 0: return
        if F.shape[1] == 4: F = np.concatenate([F[:, :3], F[:, [0, 2, 3]]])
        if closed:
            a, b, d = V[F[:, 0]] - V.mean(0), V[F[:, 1]] - V.mean(0), V[F[:, 2]] - V.mean(0)
            if (a * np.cross(b, d)).sum() < 0: F = F[:, ::-1]
        if np.linalg.det(CUR[-1][:3, :3]) < 0: F = F[:, ::-1]
        s.V.append(app(CUR[-1], V).astype(np.float32)); s.F.append(F + s.n); s.n += len(V); n = len(V)
        s.E.append(np.broadcast_to(np.asarray(e, np.float32), n)); s.R.append(np.full(n, RNG.random() if r is None else r, np.float32) if np.ndim(r) == 0 else np.asarray(r, np.float32))
        s.C.append(np.broadcast_to(np.asarray(c, np.float32), (n, 3)))
    def arrays(s): return [np.concatenate(x) for x in (s.V, s.F, s.E, s.R, s.C)]
def B(name): return Bag.all.get(name) or Bag(name)
# ---- two-dimensional distances (negative inside)
def poly_sd(U, P):
    P = np.asarray(P, float); d = np.full(len(U), 1e9); ins = np.zeros(len(U), bool)
    for a, b in zip(P, np.roll(P, -1, 0)):
        ab = b - a; w = U - a; t = np.clip((w @ ab) / (ab @ ab + 1e-15), 0, 1); q = w - t[:, None] * ab; d = np.minimum(d, (q ** 2).sum(1))
        c = (a[1] > U[:, 1]) != (b[1] > U[:, 1]); x = (b[0] - a[0]) * (U[:, 1] - a[1]) / ((b[1] - a[1]) or 1e-15) + a[0]; ins ^= c & (U[:, 0] < x)
    d = np.sqrt(d); return np.where(ins, -d, d)
def caps_sd(U, a, b, r0, r1=None):
    a, b = np.asarray(a, float), np.asarray(b, float); r1 = r0 if r1 is None else r1; ab = b - a; w = U - a; t = np.clip((w @ ab) / (ab @ ab + 1e-15), 0, 1)
    return np.linalg.norm(w - t[:, None] * ab, axis=1) - (r0 + (r1 - r0) * t)
def rect(x0, y0, x1, y1): return np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], float)
def arch(cx, y0, w, h, pointed=.0, n=9):
    """window outline: straight sides, round or pointed top. h is the whole height"""
    r = w / 2; k = 1 + pointed; a = np.linspace(0, np.pi, 2 * n - 1); top = np.stack([cx + r * np.cos(a), y0 + h - r * k + r * k * np.sin(a) ** (1 / (1 + .35 * pointed))], 1)
    if pointed: top[:, 1] = y0 + h - r * k + r * k * (1 - np.abs(np.cos(a)) ** 1.35)
    return np.concatenate([[(cx - r, y0), (cx + r, y0)], top])
def resample(P, step, closed=False):
    P = np.asarray(P, float); P = np.concatenate([P, P[:1]]) if closed else P; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = max(3, int(np.ceil(l[-1] / step)) + 1); g = np.linspace(0, l[-1], n); return np.stack([np.interp(g, l, P[:, i]) for i in range(P.shape[1])], 1)
def smoothline(P, k=3):
    P = np.asarray(P, float).copy()
    for _ in range(k): P[1:-1] = .5 * P[1:-1] + .25 * (P[:-2] + P[2:])
    return P
# ---- a flat piece with thickness and rounded edge, or a layer of icing
def rnd_prof(e, b, p): return (1 - (1 - np.clip(e / b, 0, 1)) ** p) ** (1 / p)
def sheet(bag, df, box, s, zf, mapf, zb=None, r=None, c=(1, 1, 1), ecap=.03, cf=None, bm=None):
    """df(U) distance, box (u0, v0, u1, v1), s = grid step, zf(e, U) front height, mapf(U, z) -> 3D, zb(e, U) back height or None (open behind)"""
    u0, v0, u1, v1 = box; nu = max(3, int(np.ceil((u1 - u0) / s)) + 1); nv = max(3, int(np.ceil((v1 - v0) / s)) + 1); gu = np.linspace(u0, u1, nu); gv = np.linspace(v0, v1, nv)
    U = np.stack(np.meshgrid(gu, gv), -1).reshape(-1, 2); d = df(U); D = d.reshape(nv, nu); gy, gx = np.gradient(D, gv, gu); G = np.stack([gx, gy], -1).reshape(-1, 2); gn = np.maximum(np.linalg.norm(G, axis=1), .3)
    m = np.abs(d) < .62 * s; U[m] -= (d[m] / gn[m] ** 2)[:, None] * G[m]; d = np.where(m, 0, d); ok = d <= 0
    i, j = np.meshgrid(np.arange(nv - 1), np.arange(nu - 1), indexing="ij"); a = (i * nu + j).ravel(); b = a + 1; q = a + nu; w = q + 1; alt = ((i + j) % 2 == 0).ravel()
    F = np.concatenate([np.stack([a, b, w], 1)[alt], np.stack([a, w, q], 1)[alt], np.stack([a, b, q], 1)[~alt], np.stack([b, w, q], 1)[~alt]]); F = F[ok[F].all(1)]
    A = U[F]; ar = (A[:, 1, 0] - A[:, 0, 0]) * (A[:, 2, 1] - A[:, 0, 1]) - (A[:, 1, 1] - A[:, 0, 1]) * (A[:, 2, 0] - A[:, 0, 0]); F = F[np.abs(ar) > 1e-10]
    if not len(F): return
    use = np.unique(F); ix = -np.ones(len(U), int); ix[use] = np.arange(len(use)); F = ix[F]; U = U[use]; e = -d[use]
    zt = zf(e, U); V = mapf(U, zt); Vn = mapf(U, zt + 1e-3) - V; n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    if (n * Vn[F[:, 0]]).sum() < 0: F = F[:, ::-1]
    E = np.minimum(e, ecap); col = c if cf is None else cf(e, U)
    if zb is not None:
        rim = e <= 1e-9; V2 = mapf(U, zb(e, U)); k = np.where(rim, np.arange(len(U)), np.arange(len(U)) + len(U)); F2 = F if bm is None else F[bm(U)[F].any(1)]; F = np.concatenate([F, k[F2][:, ::-1]]); V = np.concatenate([V, V2]); E = np.concatenate([E, E]); col = np.concatenate([col, col]) if cf is not None else c
        if r is not None and np.ndim(r): r = np.concatenate([r, r])
    bag.add(V, F, E, r, col)
def plane(M):
    M = np.asarray(M); return lambda U, z: np.concatenate([U, np.broadcast_to(np.asarray(z, float), len(U))[:, None]], 1) @ M[:3, :3].T + M[:3, 3]
def slab(bag, outline, M, t=.008, s=.0025, holes=(), back=False, b=None, p=3.0, wob=.0008, rough=.0015, seed=None, c=(1, 1, 1), r=None):
    """piece of dough: outline in the plane of M (x, y), front towards M's z. The front surface is at z = 0, the back at -t"""
    P = np.asarray(outline, float); b = b or t * .5; sd = int(RNG.integers(1, 9999)) if seed is None else seed; lo, hi = P.min(0) - s, P.max(0) + s
    def df(U):
        d = poly_sd(U, P)
        for h in holes: d = np.maximum(d, -poly_sd(U, h))
        return d + wob * pn(U, 70, sd) + wob * .6 * pn(U, 190, sd + 1)
    lump = lambda U: rough * (pn(U, 24, sd + 2) * 1.1 + pn(U, 75, sd + 3) * .6 + pn(U, 160, sd + 4) * .35)
    if back: zf = lambda e, U: -t / 2 + t / 2 * rnd_prof(e, b, p) + lump(U) * np.clip(e / b, 0, 1); zb = lambda e, U: -t / 2 - t / 2 * rnd_prof(e, b, p) + lump(U + 3) * np.clip(e / b, 0, 1)
    else: zf = lambda e, U: -t + t * rnd_prof(e, b, p) + lump(U) * np.clip(e / b, 0, 1); zb = None
    sheet(bag, df, (*lo, *hi), s, zf, plane(M), zb, r=r, c=c)
def roofmap(O, D, Nn, X, L, ang, bend=.012):
    """u along the ridge (X), v down the slope (D), after v = L the way bends to straight down"""
    O, D, Nn, X = (np.asarray(q, float) for q in (O, D, Nn, X)); h = np.linalg.norm([D[0], D[1]]); H = np.array([D[0] / h, D[1] / h, 0]); g = np.linspace(0, L + .2, 900); th = ang + (np.pi / 2 - ang) * np.clip((g - L) / bend, 0, 1)
    st = g[1] - g[0]; hx = np.r_[0, np.cumsum(np.cos(th))[:-1]] * st; dz = np.r_[0, np.cumsum(np.sin(th))[:-1]] * st
    def f(U, z):
        v = U[:, 1]; a = np.interp(v, g, hx) + np.where(v < 0, v * math.cos(ang), 0); d = np.interp(v, g, dz) + np.where(v < 0, v * math.sin(ang), 0); t = np.interp(v, g, th); z = np.broadcast_to(np.asarray(z, float), len(U))
        return O + U[:, :1] * X + H * (a + z * np.sin(t))[:, None] + np.array([0, 0, 1.0]) * (-d + z * np.cos(t))[:, None]
    return f
def icing(bag, mapf, half, V0, L, T0=.007, s=.002, drips=9, dlen=(.006, .03), dr=(.0028, .0052), wave=.006, seed=None, vtop=0.0, hang=False, ufun=None):
    """a coat of icing from the ridge down to V0 with a wavy edge and drips; with V0 >= L it hangs over the eave"""
    sd = int(RNG.integers(1, 9999)) if seed is None else seed; r = np.random.default_rng(sd); us = np.sort(r.uniform(-half + .004, half - .004, drips)); ls = r.uniform(*dlen, drips) * (1 + (r.random(drips) > .8) * .7); rs = r.uniform(*dr, drips)
    edge = lambda u: V0 + wave * pn(np.stack([u, 0 * u], 1), 38, sd) + wave * .5 * pn(np.stack([u, 0 * u], 1), 95, sd + 1)
    ve = edge(us)
    def df(U):
        d = np.maximum(U[:, 1] - edge(U[:, 0]), np.abs(U[:, 0]) - half - .0012 * pn(U, 90, sd + 5))
        for u, v, l, q in zip(us, ve, ls, rs): d = smin(d, caps_sd(U, (u, v - .01), (u + .0008, v + l), q * 1.05, q), .006)
        return d
    def zf(e, U):
        t = T0 * (1 + .22 * pn(U, 45, sd + 2) + .10 * pn(U, 120, sd + 3)); z = t * rnd_prof(e, T0 * 1.15, 2.0)
        for u, v, l, q in zip(us, ve, ls, rs): z = z + .0022 * np.exp(-(((U[:, 0] - u) / q) ** 2 + ((U[:, 1] - v - l + q * .2) / (q * 1.2)) ** 2)) * np.clip(e / .002, 0, 1)
        return z - .0006
    sheet(bag, df, (-half - .004, vtop, half + .004, V0 + wave * 2 + max(ls.max() if drips else 0, 0) + .008), s, zf, mapf, *((lambda e, U: -.0006 - .62 * (zf(e, U) + .0006),) if V0 > L - .02 else ()), **(dict(bm=lambda U: U[:, 1] > L - .001) if V0 > L - .02 else {}))
# ---- round things
def pipe(bag, P, r, sides=9, ridges=0, amp=.2, twist=0.0, bead=0.0, blen=.006, noise=.12, closed=False, step=None, seed=None, c=(1, 1, 1), cap=True, flat=1.0, cf=None, rr=None):
    """squeezed line of icing: P points, r radius (number or per point); ridges = star nozzle, bead = swelling along the way"""
    P = np.asarray(P, float); rin = np.broadcast_to(np.asarray(r, float), len(P)); step = (step or max(.0018, float(np.min(rin)) * .8)) * LOD[0]; sides = max(5, round(sides / LOD[0] ** .6)); Q = resample(np.concatenate([P, rin[:, None]], 1), step, closed); P, rad = Q[:, :3], Q[:, 3].copy(); n = len(P); sd = int(RNG.integers(1, 9999)) if seed is None else seed
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    if bead: rad = rad * (1 - bead + bead * 1.6 * np.abs(np.sin(np.pi * l / blen)) ** .6)
    rad = rad * (1 + noise * pn(np.stack([l, 0 * l], 1), 55, sd) + noise * .5 * pn(np.stack([l, 0 * l], 1), 160, sd + 1))
    if noise and len(P) > 5:
        q = np.stack([l, 0 * l], 1); fa = np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1]) / 4.)[:, None] if True else 1; P = P + fa * rad[:, None] * .30 * np.stack([pn(q, 42, sd + 7), pn(q, 42, sd + 8), pn(q, 42, sd + 9)], 1)
    if closed: Tn = np.roll(P[:-1], -1, 0) - np.roll(P[:-1], 1, 0); Tn = np.concatenate([Tn, Tn[:1]])
    else: Tn = np.gradient(P, axis=0)
    Tn = Tn / (np.linalg.norm(Tn, axis=1)[:, None] + 1e-12); a = np.linspace(0, 2 * np.pi, sides, endpoint=False); up = np.array([.31, .22, .92]) if abs(Tn[0][2]) < .8 else np.array([.9, .3, .1]); nn = np.cross(Tn[0], up); V = np.empty((n, sides, 3))
    for i in range(n):
        t = Tn[i]; nn = nn - t * (nn @ t); nn = nn / (math.sqrt(nn @ nn) + 1e-12); b = np.array([t[1] * nn[2] - t[2] * nn[1], t[2] * nn[0] - t[0] * nn[2], t[0] * nn[1] - t[1] * nn[0]])
        q = rad[i] * (1 + (amp * np.cos(ridges * a + twist * l[i]) if ridges else 0)); V[i] = P[i] + np.outer(q * np.cos(a), nn) + np.outer(q * np.sin(a) * flat, b)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(sides), indexing="ij"); x = i * sides + j; y = i * sides + (j + 1) % sides; F = np.stack([x, y, y + sides, x + sides], -1).reshape(-1, 4); F = np.concatenate([F[:, :3], F[:, [0, 2, 3]]]); V = V.reshape(-1, 3)
    if cap and not closed:
        k = len(V); V = np.concatenate([V, [P[0] - Tn[0] * rad[0] * .7, P[-1] + Tn[-1] * rad[-1] * .7]]); jj = np.arange(sides); F = np.concatenate([F, np.stack([0 * jj + k, (jj + 1) % sides, jj], 1), np.stack([0 * jj + k + 1, (n - 1) * sides + jj, (n - 1) * sides + (jj + 1) % sides], 1)])
    col = c
    if cf is not None: L = np.repeat(l, sides); A = np.tile(a, n); L = np.r_[L, 0, l[-1]] if len(V) > n * sides else L; A = np.r_[A, 0, 0] if len(V) > n * sides else A; col = cf(L, A)
    bag.add(V, F, 1.0, rr, col, closed=not closed)
def blob(bag, p, r, seg=14, noise=.12, f=None, flat=0.0, c=(1, 1, 1), seed=None, rr=None, sq=2.0):
    """lump: r number or (x, y, z); flat cuts the bottom; sq > 2 makes it boxy"""
    r = np.broadcast_to(np.asarray(r, float), 3); seg = max(7, round(seg / LOD[0] ** .6)); m = max(5, seg * 2 // 3); u = np.linspace(0, 2 * np.pi, seg, endpoint=False); v = np.linspace(0, np.pi, m + 1); D = np.stack([np.outer(np.sin(v), np.cos(u)), np.outer(np.sin(v), np.sin(u)), np.outer(np.cos(v), np.ones(seg))], -1).reshape(-1, 3)
    if sq != 2: D = D / (np.abs(D) ** sq).sum(1)[:, None] ** (1 / sq)
    sd = int(RNG.integers(1, 9999)) if seed is None else seed; f = f or .9 / float(r.max()); V = D * r; V = V * (1 + noise * pn(V, f, sd) + noise * .5 * pn(V, f * 2.7, sd + 1))[:, None]
    if flat: V[:, 2] = np.maximum(V[:, 2], -r[2] * (1 - flat))
    i, j = np.meshgrid(np.arange(m), np.arange(seg), indexing="ij"); a = i * seg + j; b = i * seg + (j + 1) % seg; F = np.stack([a, a + seg, b + seg, b], -1).reshape(-1, 4); bag.add(V + np.asarray(p, float), F, 1.0, rr, c, closed=True)
def revolve(bag, prof, n=20, c=(1, 1, 1), e=1.0, rr=None, noise=0.0, wav=None, seed=None, cf=None, closed=True):
    """profile [(radius, z), ...] turned about z; wav(angle, k) scales the radius"""
    prof = np.asarray(prof, float); a = np.linspace(0, 2 * np.pi, n, endpoint=False); m = len(prof); R = np.repeat(prof[:, :1], n, 1)
    if wav is not None: R = R * wav(a[None, :], np.arange(m)[:, None])
    V = np.stack([R * np.cos(a), R * np.sin(a), np.repeat(prof[:, 1:], n, 1)], -1).reshape(-1, 3)
    if noise: sd = int(RNG.integers(1, 9999)) if seed is None else seed; V = V + noise * np.stack([pn(V, 60, sd), pn(V, 60, sd + 1), pn(V, 60, sd + 2) * .5], 1)
    i, j = np.meshgrid(np.arange(m - 1), np.arange(n), indexing="ij"); x = i * n + j; y = i * n + (j + 1) % n; col = c if cf is None else cf(V, np.tile(a, m)); bag.add(V, np.stack([x, y, y + n, x + n], -1).reshape(-1, 4), e, rr, col, closed=closed)
def rbox(bag, size, r=.002, n=5, noise=.0006, c=(1, 1, 1), rr=None, seed=None):
    """box with round edges, centre at 0"""
    h = np.asarray(size, float) / 2; V, F, k = [], [], 0; g = np.linspace(-1, 1, n + 1); g = np.sign(g) * np.abs(g) ** .7
    for ax in range(3):
        for sg in (-1, 1):
            u, v = np.meshgrid(g, g); P = np.empty((u.size, 3)); P[:, ax] = sg; P[:, (ax + 1) % 3] = u.ravel(); P[:, (ax + 2) % 3] = v.ravel(); V.append(P * h); i, j = np.meshgrid(np.arange(n), np.arange(n), indexing="ij"); a = (i * (n + 1) + j).ravel() + k
            q = np.stack([a, a + 1, a + n + 2, a + n + 1], 1); F.append(q if sg > 0 else q[:, ::-1]); k += len(P)
    V = np.concatenate(V); F = np.concatenate(F); r = min(r, h.min() * .95); q = np.clip(V, -(h - r), h - r); w = V - q; l = np.linalg.norm(w, axis=1)[:, None]; e = r + 0 * l[:, 0]; V = q + w / np.maximum(l, 1e-9) * np.minimum(l, r)
    if noise: sd = int(RNG.integers(1, 9999)) if seed is None else seed; V = V + noise * np.stack([pn(V, 60, sd), pn(V, 60, sd + 1), pn(V, 60, sd + 2)], 1)
    ed = np.sort(h - np.abs(V), 1)[:, 1]; bag.add(V, F, np.clip(ed, 0, .03), rr, c, closed=True)
