"""bk30_sdf.py: small kit for solid modelling with distance fields (numpy + openvdb), lathes, tubes. Every mesh = dict(V, T, Q, N, cav) in metres."""
import numpy as np, openvdb as vdb
F4 = np.float32; ADAPT = .006
def smin(a, b, k):
    if k <= 0: return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def smax(a, b, k): return -smin(-a, -b, k)
def spline(P, n):
    """smooth curve through the rows of P (any number of columns, the first three are the place)"""
    P = np.asarray(P, float); t = np.r_[0, np.cumsum(np.sqrt((np.diff(P[:, :3], axis=0) ** 2).sum(1)) + 1e-9)]; m = np.gradient(P, t, axis=0) if len(P) > 2 else np.repeat((P[1] - P[0])[None] / t[1], 2, 0)
    u = np.linspace(0, t[-1], n); i = np.clip(np.searchsorted(t, u, "right") - 1, 0, len(t) - 2); h = (t[i + 1] - t[i])[:, None]; s = (u[:, None] - t[i][:, None]) / h
    return (2 * s ** 3 - 3 * s ** 2 + 1) * P[i] + (s ** 3 - 2 * s ** 2 + s) * h * m[i] + (-2 * s ** 3 + 3 * s ** 2) * P[i + 1] + (s ** 3 - s ** 2) * h * m[i + 1]
class Vol:
    def __init__(s, lo, hi, h):
        s.lo = np.array(lo, float); s.h = np.ones(3) * h; s.n = np.ceil((np.array(hi, float) - s.lo) / s.h).astype(int) + 1; s.d = np.full(s.n, .05, F4)
    def grid(s, lo=None, hi=None):
        a = np.zeros(3, int) if lo is None else np.clip(np.floor((np.array(lo) - s.lo) / s.h).astype(int), 0, s.n - 1); b = s.n.copy() if hi is None else np.clip(np.ceil((np.array(hi) - s.lo) / s.h).astype(int) + 1, a + 1, s.n)
        ax = [(s.lo[i] + s.h[i] * np.arange(a[i], b[i])).astype(F4) for i in range(3)]; return tuple(slice(a[i], b[i]) for i in range(3)), (ax[0][:, None, None], ax[1][None, :, None], ax[2][None, None, :])
    def put(s, f, lo=None, hi=None, k=0., op="u"):
        """f(x,y,z) -> distance; box lo..hi of the primitive (without margin)"""
        pad = k + 4 * s.h.max(); sl, g = s.grid(None if lo is None else np.array(lo) - pad, None if hi is None else np.array(hi) + pad); d = f(*g); a = s.d[sl]
        s.d[sl] = smin(a, d, k) if op == "u" else smax(a, -d, k) if op == "s" else smax(a, d, k); return s
    def sweep(s, P, side=(1, 0, 0), n=2., k=0., op="u", m=24, grow=0., clip=None):
        """tube along rows (x, y, z, a, b): b = half width along 'side', a = half width across it; n = roundness (2 ellipse, 4 boxy)"""
        P = spline(P, m) if m else np.asarray(P, float); a_, b_ = P[:, 3] + grow, P[:, 4] + grow; R = max(a_.max(), b_.max()); pad = k + 4 * s.h.max(); lo, hi = P[:, :3].min(0) - R - pad, P[:, :3].max(0) + R + pad; sl, g = s.grid(lo, hi); org = [q.start for q in sl]; D = np.full([q.stop - q.start for q in sl], .05, F4); side = np.array(side, float)
        for i in range(len(P) - 1):
            p, q = P[i, :3], P[i + 1, :3]; L = np.linalg.norm(q - p)
            if L < 1e-9: continue
            t = (q - p) / L; B = side - t * (side @ t); B /= np.linalg.norm(B); A = np.cross(t, B); r = max(a_[i], a_[i + 1], b_[i], b_[i + 1]) + pad; s2, (x, y, z) = s.grid(np.minimum(p, q) - r, np.maximum(p, q) + r); loc = tuple(slice(s2[c].start - org[c], s2[c].stop - org[c]) for c in range(3))
            x, y, z = x - F4(p[0]), y - F4(p[1]), z - F4(p[2]); w = x * F4(t[0]) + y * F4(t[1]) + z * F4(t[2]); tt = np.clip(w / F4(L), 0, 1); a = F4(a_[i]) + tt * F4(a_[i + 1] - a_[i]); b = F4(b_[i]) + tt * F4(b_[i + 1] - b_[i]); w = w - tt * F4(L); u = x * F4(A[0]) + y * F4(A[1]) + z * F4(A[2]); v = x * F4(B[0]) + y * F4(B[1]) + z * F4(B[2])
            if n == 2: g_ = np.sqrt((u / a) ** 2 + (v / b) ** 2 + (w / np.minimum(a, b)) ** 2)
            else: g_ = (np.abs(u / a) ** n + np.abs(v / b) ** n + np.abs(w / np.minimum(a, b)) ** n) ** F4(1 / n)
            d = (g_ - 1) * np.sqrt(u * u + v * v + w * w) / np.maximum(g_, F4(1e-4)); d = np.where(g_ < .35, -.65 * np.minimum(a, b), d); D[loc] = np.minimum(D[loc], d)
        if clip is not None: D = clip(D, *g)
        a = s.d[sl]; s.d[sl] = smin(a, D, k) if op == "u" else smax(a, -D, k); return s
    def sample(s, P):
        q = np.clip((P - s.lo) / s.h, 0, s.n - 1.001); i = q.astype(int); f = (q - i).astype(F4); o = 0
        for c in range(8):
            e = [(c >> j) & 1 for j in range(3)]; w = np.prod([f[:, j] if e[j] else 1 - f[:, j] for j in range(3)], 0); o = o + w * s.d[i[:, 0] + e[0], i[:, 1] + e[1], i[:, 2] + e[2]]
        return o
    def mesh(s, adapt=0., cav=.007):
        for a in range(3):
            for e in (0, -1): sl = [slice(None)] * 3; sl[a] = e; s.d[tuple(sl)] = np.maximum(s.d[tuple(sl)], 1e-4)          # closed at the walls of the volume
        g = vdb.FloatGrid(1.0); hm = s.h.min(); g.copyFromArray(np.clip(s.d / hm, -4, 4).astype(F4)); p, t, q = g.convertToPolygons(0.0, max(adapt, ADAPT)); V = p.astype(float) * s.h + s.lo
        e = s.h * .9; N = np.stack([s.sample(V + np.eye(3)[i] * e[i]) - s.sample(V - np.eye(3)[i] * e[i]) for i in range(3)], 1) / e; N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9
        c = np.clip(1 - s.sample(V + N * cav) / cav, 0, 1); return dict(V=V, T=t.astype(np.int64)[:, ::1], Q=q.astype(np.int64), N=N, cav=c)
def cyl(c, ax, r, l, rnd=.0008):
    """cylinder with centre c along axis number ax, half length l, rounded edge"""
    o = [i for i in range(3) if i != ax]
    def f(*g):
        d = np.sqrt((g[o[0]] - F4(c[o[0]])) ** 2 + (g[o[1]] - F4(c[o[1]])) ** 2) - F4(r - rnd); e = np.abs(g[ax] - F4(c[ax])) - F4(l - rnd); return np.minimum(np.maximum(d, e), 0) + np.sqrt(np.maximum(d, 0) ** 2 + np.maximum(e, 0) ** 2) - F4(rnd)
    lo = np.array(c, float); hi = lo.copy(); e = np.ones(3) * r; e[ax] = l; return f, lo - e, hi + e
def box(c, half, rnd=.002, R=None):
    c = np.array(c, float); half = np.array(half, float); M = np.eye(3) if R is None else np.array(R, float)          # rows of R = own axes of the box
    def f(x, y, z):
        x, y, z = x - F4(c[0]), y - F4(c[1]), z - F4(c[2]); q = [np.abs(x * F4(M[i, 0]) + y * F4(M[i, 1]) + z * F4(M[i, 2])) - F4(half[i] - rnd) for i in range(3)]
        return np.minimum(np.maximum(q[0], np.maximum(q[1], q[2])), 0) + np.sqrt(np.maximum(q[0], 0) ** 2 + np.maximum(q[1], 0) ** 2 + np.maximum(q[2], 0) ** 2) - F4(rnd)
    e = np.abs(M.T) @ half; return f, c - e, c + e
def ball(c, r): return (lambda x, y, z: np.sqrt((x - F4(c[0])) ** 2 + (y - F4(c[1])) ** 2 + (z - F4(c[2])) ** 2) - F4(r)), np.array(c) - r, np.array(c) + r
# ---------------------------------------------------------------- direct meshes
def _E(): return np.zeros((0, 3), np.int64)
def fnormals(V, T, Q):
    N = np.zeros_like(V)
    for f in (T, Q):
        if len(f):
            n = np.cross(V[f[:, 2]] - V[f[:, 0]], V[f[:, -1]] - V[f[:, 1]]) if f.shape[1] == 4 else np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]])
            for c in range(f.shape[1]): np.add.at(N, f[:, c], n)
    return N / (np.linalg.norm(N, axis=1)[:, None] + 1e-12)
def lathe(prof, n=48, axis=0, c=(0, 0, 0), sharp=30):
    """turned part: rows (position along the axis, radius), listed so that the outside lies to the left when walking (axis to the right, radius up): from + to -; corners sharper than 'sharp' degrees are split"""
    p = np.asarray(prof, float); keep = np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-7]; p = p[keep]; q = np.r_[p, p[:1]]; vol = ((q[:-1, 1] ** 2 + q[:-1, 1] * q[1:, 1] + q[1:, 1] ** 2) * np.diff(q[:, 0])).sum(); p = p[::-1] if vol > 0 else p; rows, seg = [p[0]], []          # any order is fine: the solid decides what is outside
    for i in range(1, len(p)):
        rows.append(p[i]); seg.append((len(rows) - 2, len(rows) - 1))
        if i < len(p) - 1:
            a, b = p[i] - p[i - 1], p[i + 1] - p[i]; an = np.degrees(np.arccos(np.clip(a @ b / np.linalg.norm(a) / np.linalg.norm(b), -1, 1)))
            if an > sharp: rows.append(p[i])
    R = np.array(rows); th = np.linspace(0, 2 * np.pi, n, endpoint=False); ca, sa = np.cos(th), np.sin(th); o = [(1, 2), (2, 0), (0, 1)][axis]; V = np.zeros((len(R), n, 3)); V[..., axis] = R[:, 0:1]; V[..., o[0]] = R[:, 1:2] * ca; V[..., o[1]] = R[:, 1:2] * sa; j = np.arange(n); j2 = (j + 1) % n
    Q = np.concatenate([np.stack([a * n + j, a * n + j2, b * n + j2, b * n + j], 1) for a, b in seg]); V = V.reshape(-1, 3); N = np.zeros((len(R), 2))
    for a, b in seg: d = R[b] - R[a]; nn = np.array([-d[1], d[0]]); N[a] += nn; N[b] += nn          # left of the walking direction
    N = -N; out = np.zeros((len(R), n, 3)); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12; out[..., axis] = N[:, 0:1]; out[..., o[0]] = N[:, 1:2] * ca; out[..., o[1]] = N[:, 1:2] * sa; out = out.reshape(-1, 3)
    f = np.cross(V[Q[:, 2]] - V[Q[:, 0]], V[Q[:, 3]] - V[Q[:, 1]]); m = out[Q].mean(1)
    if (f * m).sum() < 0: Q = Q[:, ::-1]
    return dict(V=V + np.array(c, float), T=_E(), Q=Q, N=out, cav=np.zeros(len(V)))
def rod(prof, **k):
    """like lathe, profile listed from low to high position along the axis"""
    return lathe(np.asarray(prof, float)[::-1], **k)
def frames(P, side=(1, 0, 0)):
    t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; b = np.array(side, float); B = []
    for q in t: b = b - q * (b @ q); b = b / np.linalg.norm(b); B.append(b.copy())
    B = np.array(B); return t, B, np.cross(t, B)
def tube(P, r, n=12, side=(1, 0, 0), cap=True):
    """round tube along the points P with radius r (number, per ring, or rings x n for a relief)"""
    P = np.asarray(P, float); t, B, A = frames(P, side); r = np.broadcast_to(np.asarray(r, float).reshape(-1, 1) if np.ndim(r) < 2 else r, (len(P), n)); th = np.linspace(0, 2 * np.pi, n, endpoint=False); D = B[:, None] * np.cos(th)[None, :, None] + A[:, None] * np.sin(th)[None, :, None]; V = (P[:, None] + D * r[..., None]).reshape(-1, 3); j = np.arange(n); j2 = (j + 1) % n
    Q = np.concatenate([np.stack([i * n + j, i * n + j2, (i + 1) * n + j2, (i + 1) * n + j], 1) for i in range(len(P) - 1)]); T = _E()
    if cap: V = np.r_[V, P[:1], P[-1:]]; a, b = len(V) - 2, len(V) - 1; k = (len(P) - 1) * n; T = np.r_[np.stack([np.full(n, a), j2, j], 1), np.stack([np.full(n, b), k + j, k + j2], 1)]
    N = fnormals(V, T, Q); m = N[:len(P) * n]; 
    if (m * D.reshape(-1, 3)).sum() < 0: Q = Q[:, ::-1]; T = T[:, ::-1]; N = -N
    return dict(V=V, T=T, Q=Q, N=N, cav=np.zeros(len(V)))
def bolt(c, d, r=.0045, h=.004, hexr=None, n=24):
    """bolt head at c, pointing along d, with hexagon socket"""
    hexr = hexr or r * .52; d = np.array(d, float); d /= np.linalg.norm(d); a = np.cross(d, [1, 0, 0] if abs(d[0]) < .8 else [0, 1, 0]); a /= np.linalg.norm(a); b = np.cross(d, a); th = np.linspace(0, 2 * np.pi, n, endpoint=False); hx = hexr * np.cos(np.pi / 6) / np.cos((th + np.pi / 6) % (np.pi / 3) - np.pi / 6)
    rings = [(0, r), (h * .8, r), (h * .8, r), (h, r * .86), (h, r * .86), (h, None), (h, None), (h * .25, None), (h * .25, None), (h * .25, 0)]; V = []
    for z, q in rings: R = hx if q is None else np.full(n, q); V.append(np.array(c) + d * z + (a[None] * np.cos(th)[:, None] + b[None] * np.sin(th)[:, None]) * R[:, None])
    V = np.concatenate(V); j = np.arange(n); j2 = (j + 1) % n; Q = np.concatenate([np.stack([i * n + j, i * n + j2, (i + 1) * n + j2, (i + 1) * n + j], 1) for i in (0, 2, 4, 6, 8)]); N = fnormals(V, _E(), Q); N[-n:] = d
    if (N[:n] * (V[:n] - np.array(c))).sum() < 0: Q = Q[:, ::-1]; N = -N; N[-n:] = d
    cav = np.zeros(len(V)); cav[7 * n:] = .9; return dict(V=V, T=_E(), Q=Q, N=N, cav=cav)
def place(m, R=None, t=(0, 0, 0)):
    """R: columns = where the own axes x, y, z go"""
    R = np.eye(3) if R is None else np.array(R, float); V = m["V"] @ R.T + np.array(t, float); N = m["N"] @ R.T; f = np.linalg.det(R) < 0; return dict(V=V, T=m["T"][:, ::-1] if f else m["T"], Q=m["Q"][:, ::-1] if f else m["Q"], N=N, cav=m["cav"])
def mirror(m): return place(m, np.diag([-1., 1, 1]))
def rx(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def join(ms):
    ms = [m for m in ms if m is not None]; o = np.cumsum([0] + [len(m["V"]) for m in ms]); return dict(V=np.concatenate([m["V"] for m in ms]), T=np.concatenate([m["T"].reshape(-1, 3) + o[i] for i, m in enumerate(ms)]), Q=np.concatenate([m["Q"].reshape(-1, 4) + o[i] for i, m in enumerate(ms)]), N=np.concatenate([m["N"] for m in ms]), cav=np.concatenate([m["cav"] for m in ms]))
def gear2d(T, pitch=.0127, top=.0031, gap=.0039):
    """distance field of a sprocket in its plane: f(r, theta)"""
    rp = pitch / 2 / np.sin(np.pi / T)
    def f(r, th):
        a = ((th * T / 2 / np.pi + .5) % 1 - .5) * 2 * np.pi / T; t = np.abs(r * np.sin(a)); q = r * np.cos(a) - F4(rp); inside = F4(gap) - np.sqrt(q * q + t * t); slot = (F4(gap) + q * F4(.46) - t) * F4(.87); return smax(r - F4(rp + top), np.where(q > 0, slot, inside), .0010)
    return f, rp
