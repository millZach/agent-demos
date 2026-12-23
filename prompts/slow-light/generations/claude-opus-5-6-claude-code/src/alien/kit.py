"""Sculpting kit for the listener: distance-field shapes, an adaptive mesher and a quick software preview.
Plain Python + numba, no Blender. Lengths are centimetres. x = the creature's right, y = ahead, z = up. Inside is negative."""
import ctypes, math, os, pathlib, time
os.environ.setdefault("NUMBA_NUM_THREADS", "8")
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; CACHE = HERE / "cache"; CACHE.mkdir(exist_ok=True)
os.environ.setdefault("NUMBA_CACHE_DIR", str(CACHE / "numba"))
try: ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x4000)          # below normal: the laptop is shared
except Exception: pass
import numpy as np
from numba import njit, prange
from scipy.interpolate import PchipInterpolator, make_interp_spline
from scipy.ndimage import spline_filter
J = dict(parallel=True, fastmath=True, cache=True)
A = lambda *v: np.array(v, float)
def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def smooth(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t

# ---------- joining fields ----------
@njit(**J)
def smin(a, b, k):
    o = np.empty(a.size)
    for i in prange(a.size):
        h = max(k - abs(a[i] - b[i]), 0.0) / k if k > 0 else 0.0
        o[i] = min(a[i], b[i]) - h * h * h * k / 6.0
    return o
@njit(**J)
def sminv(a, b, k):
    o = np.empty(a.size)
    for i in prange(a.size):
        kk = max(k[i], 1e-6); h = max(kk - abs(a[i] - b[i]), 0.0) / kk
        o[i] = min(a[i], b[i]) - h * h * h * kk / 6.0
    return o
def smax(a, b, k): return -smin(-a, -b, k)

# ---------- shapes ----------
@njit(**J)
def ball(P, c, r):
    o = np.empty(P.shape[0])
    for i in prange(P.shape[0]): o[i] = math.sqrt((P[i, 0] - c[0]) ** 2 + (P[i, 1] - c[1]) ** 2 + (P[i, 2] - c[2]) ** 2) - r
    return o
@njit(**J)
def _ellip(P, c, R, r):
    o = np.empty(P.shape[0])
    for i in prange(P.shape[0]):
        x, y, z = P[i, 0] - c[0], P[i, 1] - c[1], P[i, 2] - c[2]
        a = (R[0, 0] * x + R[0, 1] * y + R[0, 2] * z) / r[0]; b = (R[1, 0] * x + R[1, 1] * y + R[1, 2] * z) / r[1]; e = (R[2, 0] * x + R[2, 1] * y + R[2, 2] * z) / r[2]
        k0 = math.sqrt(a * a + b * b + e * e); k1 = math.sqrt((a / r[0]) ** 2 + (b / r[1]) ** 2 + (e / r[2]) ** 2)
        o[i] = k0 * (k0 - 1.0) / k1 if k1 > 1e-9 else -min(r[0], min(r[1], r[2]))
    return o
def axes(z=None, y=None, x=None):
    """Rows are the local x, y, z directions, built from whichever two are given."""
    if x is None: y = unit(y); z = unit(np.asarray(z, float) - np.dot(z, y) * y) if z is not None else z; x = np.cross(y, z)
    elif y is None: z = unit(z); x = unit(np.asarray(x, float) - np.dot(x, z) * z); y = np.cross(z, x)
    else: x = unit(x); y = unit(np.asarray(y, float) - np.dot(y, x) * x); z = np.cross(x, y)
    return np.stack([x, y, z])
def ellip(P, c, r, R=None): return _ellip(P, np.asarray(c, float), np.eye(3) if R is None else np.asarray(R, float), np.asarray(r, float))
@njit(**J)
def _cone(P, a, b, ra, rb):
    bx, by, bz = b[0] - a[0], b[1] - a[1], b[2] - a[2]; l2 = bx * bx + by * by + bz * bz; rr = ra - rb; a2 = l2 - rr * rr; il2 = 1.0 / l2; sr = (1.0 if rr > 0 else -1.0 if rr < 0 else 0.0) * rr * rr
    o = np.empty(P.shape[0])
    for i in prange(P.shape[0]):
        px, py, pz = P[i, 0] - a[0], P[i, 1] - a[1], P[i, 2] - a[2]; y = px * bx + py * by + pz * bz; z = y - l2
        ux, uy, uz = px * l2 - bx * y, py * l2 - by * y, pz * l2 - bz * y; x2 = ux * ux + uy * uy + uz * uz; y2 = y * y * l2; z2 = z * z * l2; k = sr * x2
        if (1.0 if z > 0 else -1.0) * a2 * z2 > k: o[i] = math.sqrt(x2 + z2) * il2 - rb
        elif (1.0 if y > 0 else -1.0) * a2 * y2 < k: o[i] = math.sqrt(x2 + y2) * il2 - ra
        else: o[i] = (math.sqrt(x2 * a2 * il2) + y * rr) * il2 - ra
    return o
def cone(P, a, b, ra, rb): return _cone(P, np.asarray(a, float), np.asarray(b, float), float(ra), float(rb))

def curve(pts, m=48, k=3):
    """Smooth line through pts, m samples evenly spaced along its length. Returns points and tangents."""
    pts = np.asarray(pts, float)
    if len(pts) == 2: s = np.linspace(0, 1, m)[:, None]; C = pts[0] * (1 - s) + pts[1] * s
    else:
        t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1) ** .7)]; sp = make_interp_spline(t, pts, k=min(k, len(pts) - 1)); fine = sp(np.linspace(0, t[-1], m * 6))
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=1))]; C = np.stack([np.interp(np.linspace(0, L[-1], m), L, fine[:, i]) for i in range(3)], 1)
    return C, unit(np.gradient(C, axis=0))
def along(pts, C):
    """Where each of pts sits along the sampled line C, 0..1."""
    i = np.argmin(((np.asarray(pts, float)[:, None] - C[None]) ** 2).sum(-1), 1); return i / (len(C) - 1)

@njit(**J)
def _sweep(P, C, T, U, V, A0, A1, B0, B1, E, c0, c1):
    n, M = P.shape[0], C.shape[0]; D = np.empty(n); S = np.empty(n); XS = np.empty(n); YS = np.empty(n)
    for i in prange(n):
        px, py, pz = P[i, 0], P[i, 1], P[i, 2]; best = 1e30; j = 0; t = 0.0
        for q in range(M - 1):
            ax, ay, az = C[q, 0], C[q, 1], C[q, 2]; dx, dy, dz = C[q + 1, 0] - ax, C[q + 1, 1] - ay, C[q + 1, 2] - az
            tt = ((px - ax) * dx + (py - ay) * dy + (pz - az) * dz) / (dx * dx + dy * dy + dz * dz); tt = min(max(tt, 0.0), 1.0)
            ex, ey, ez = px - ax - tt * dx, py - ay - tt * dy, pz - az - tt * dz; d2 = ex * ex + ey * ey + ez * ez
            if d2 < best: best = d2; j = q; t = tt
        s = 1.0 - t; w = 0.0; cc = 1.0
        qx, qy, qz = px - s * C[j, 0] - t * C[j + 1, 0], py - s * C[j, 1] - t * C[j + 1, 1], pz - s * C[j, 2] - t * C[j + 1, 2]
        x = qx * (s * U[j, 0] + t * U[j + 1, 0]) + qy * (s * U[j, 1] + t * U[j + 1, 1]) + qz * (s * U[j, 2] + t * U[j + 1, 2])
        y = qx * (s * V[j, 0] + t * V[j + 1, 0]) + qy * (s * V[j, 1] + t * V[j + 1, 1]) + qz * (s * V[j, 2] + t * V[j + 1, 2])
        if j == 0 and t <= 0.0: w = -(qx * T[0, 0] + qy * T[0, 1] + qz * T[0, 2]); cc = c0
        elif j == M - 2 and t >= 1.0: w = qx * T[M - 1, 0] + qy * T[M - 1, 1] + qz * T[M - 1, 2]; cc = c1
        a = s * A1[j] + t * A1[j + 1] if x > 0 else s * A0[j] + t * A0[j + 1]; b = s * B1[j] + t * B1[j + 1] if y > 0 else s * B0[j] + t * B0[j + 1]; p = s * E[j] + t * E[j + 1]
        X, Y, Z = abs(x) / a, abs(y) / b, max(w, 0.0) / cc; F = (X ** p + Y ** p + Z ** p) ** (1.0 / p)
        if F < 0.08: D[i] = (F - 1.0) * min(a, b)
        else:
            g = math.sqrt((X ** (p - 1) / a) ** 2 + (Y ** (p - 1) / b) ** 2 + (Z ** (p - 1) / cc) ** 2) * F ** (1.0 - p); D[i] = (F - 1.0) / g
        S[i] = (j + t) / (M - 1); XS[i] = x; YS[i] = y
    return D, S, XS, YS
class Tube:
    """A limb: a centre line with a section that changes along it. v = the 'up' side of the section, u = v x tangent (to the right when looking along the limb with v up).
    a, a0 = half-width to +u, -u.  b, b0 = half-depth to +v, -v.  e = squareness (2 round, 3 boxy)."""
    def __init__(s, pts, up, a, b, a0=None, b0=None, e=2.0, m=56, caps=(1, 1), at=None):
        s.C, s.T = curve(pts, m); k = len(pts); at = along(pts, s.C) if at is None else np.asarray(at, float); x = np.linspace(0, 1, m)
        up = np.asarray(up, float); up = np.repeat(up[None], m, 0) if up.ndim == 1 else np.stack([PchipInterpolator(at, up[:, i])(x) for i in range(3)], 1)
        s.V = unit(up - (up * s.T).sum(1, keepdims=True) * s.T); s.U = np.cross(s.T, s.V)
        f = lambda q: np.full(m, float(q)) if np.ndim(q) == 0 else PchipInterpolator(at, np.asarray(q, float))(x)
        s.a1, s.b1 = f(a), f(b); s.a0 = s.a1 if a0 is None else f(a0); s.b0 = s.b1 if b0 is None else f(b0); s.e = f(e); s.caps = (float(caps[0]), float(caps[1])); R = max(s.a1.max(), s.a0.max(), s.b0.max(), s.b1.max()) + max(s.caps)
        s.lo, s.hi = s.C.min(0) - R, s.C.max(0) + R
    def full(s, P):
        """Distance, place along the limb (0..1), and offsets to the u and v sides."""
        return _sweep(P, s.C, s.T, s.U, s.V, s.a0, s.a1, s.b0, s.b1, s.e, *s.caps)
    def __call__(s, P): return s.full(P)[0]
    def on(s, t, u=0.0, v=0.0, lift=0.0):
        """A point on the skin at position t along, in section direction (u, v); lift moves it off the skin."""
        x = np.linspace(0, 1, len(s.C)); g = lambda q: np.stack([np.interp(t, x, q[:, i]) for i in range(3)], -1); q = lambda r: np.interp(t, x, r)
        C, U, V = g(s.C), unit(g(s.U)), unit(g(s.V)); n = math.hypot(u, v) or 1; u, v = u / n, v / n; a = q(s.a1 if u > 0 else s.a0); b = q(s.b1 if v > 0 else s.b0); p = q(s.e)
        r = 1 / ((abs(u) / a) ** p + (abs(v) / b) ** p) ** (1 / p) + lift; return C + U * (u * r)[..., None] + V * (v * r)[..., None] if np.ndim(r) else C + U * u * r + V * v * r

# ---------- strokes: ridges, creases, folds laid along lines ----------
@njit(**J)
def _stroke(D, P, C, R, H, S, kind, lo, hi):
    M = C.shape[0]
    for i in prange(P.shape[0]):
        px, py, pz = P[i, 0], P[i, 1], P[i, 2]
        if px < lo[0] or py < lo[1] or pz < lo[2] or px > hi[0] or py > hi[1] or pz > hi[2]: continue
        best = 1e30; j = 0; t = 0.0
        for q in range(M - 1):
            ax, ay, az = C[q, 0], C[q, 1], C[q, 2]; dx, dy, dz = C[q + 1, 0] - ax, C[q + 1, 1] - ay, C[q + 1, 2] - az
            tt = ((px - ax) * dx + (py - ay) * dy + (pz - az) * dz) / (dx * dx + dy * dy + dz * dz + 1e-12); tt = min(max(tt, 0.0), 1.0)
            ex, ey, ez = px - ax - tt * dx, py - ay - tt * dy, pz - az - tt * dz; d2 = ex * ex + ey * ey + ez * ez
            if d2 < best: best = d2; j = q; t = tt
        r = (1 - t) * R[j] + t * R[j + 1]; q_ = math.sqrt(best) / r
        if q_ >= 1.0: continue
        h = (1 - t) * H[j] + t * H[j + 1]
        if kind == 0: D[i] -= h * (1 - q_ * q_) ** 2                       # soft ridge or groove
        elif kind == 1: D[i] -= h * (1 - q_) ** 2                          # sharp line
        elif kind == 2: D[i] -= h * (1 - q_ * q_) ** 1.25                  # round cord
        else:                                                              # overlapping fold: a step at the line, high on the S side and fading away from it
            w = ((px - (1 - t) * C[j, 0] - t * C[j + 1, 0]) * S[j, 0] + (py - (1 - t) * C[j, 1] - t * C[j + 1, 1]) * S[j, 1] + (pz - (1 - t) * C[j, 2] - t * C[j + 1, 2]) * S[j, 2]) / r
            e = max(0.10, 0.14 / r); k = min(max((w + e) / (2 * e), 0.0), 1.0); k = k * k * (3 - 2 * k); up = (1 - min(max(w, 0.0), 1.0)) ** 2 * (1 - q_ * q_); dn = -0.45 * (1 - q_) ** 2
            D[i] -= h * (k * up + (1 - k) * dn)
KIND = dict(soft=0, line=1, cord=2, fold=3)
def stroke(D, P, pts, r, h, kind="soft", side=(0, 0, 1), m=28, at=None, taper=0.0):
    """Lay a ridge (h > 0) or groove (h < 0) along the line through pts. r, h may change along it. taper fades both ends over that share of the length."""
    C, T = curve(pts, m); x = np.linspace(0, 1, m); at = (along(pts, C) if at is None else np.asarray(at, float))
    f = lambda q: np.full(m, float(q)) if np.ndim(q) == 0 else PchipInterpolator(at, np.asarray(q, float))(x)
    R, H = f(r), f(h); S = np.asarray(side, float); S = np.repeat(S[None], m, 0) if S.ndim == 1 else np.stack([np.interp(x, at, S[:, i]) for i in range(3)], 1)
    if kind == "fold": S = unit(S); S = S - (S * T).sum(1, keepdims=True) * T                          # square to the line, also where the line runs steeply
    if taper: H = H * smooth(0, taper, x) * smooth(0, taper, 1 - x)
    _stroke(D, P, C, np.maximum(R, 1e-3), H, unit(S), KIND[kind], C.min(0) - R.max(), C.max(0) + R.max()); return D

def snap(f, pts, it=7, sink=0.0):
    """Move points on to the surface of f (sink > 0: that far under it)."""
    p = np.array(pts, float); e = .06
    for _ in range(it):
        d = f(p); g = np.stack([f(p + e * np.eye(3)[i]) - f(p - e * np.eye(3)[i]) for i in range(3)], 1) / (2 * e); p = p - np.clip(d + sink, -1, 1)[:, None] * g / np.maximum((g * g).sum(1, keepdims=True), .25)
    return p
@njit(**J)
def near(P, C):
    """Distance to a line, and where along it (0..1)."""
    n, M = P.shape[0], C.shape[0]; D = np.empty(n); S = np.empty(n)
    for i in prange(n):
        px, py, pz = P[i, 0], P[i, 1], P[i, 2]; best = 1e30; j = 0; t = 0.0
        for q in range(M - 1):
            ax, ay, az = C[q, 0], C[q, 1], C[q, 2]; dx, dy, dz = C[q + 1, 0] - ax, C[q + 1, 1] - ay, C[q + 1, 2] - az
            tt = ((px - ax) * dx + (py - ay) * dy + (pz - az) * dz) / (dx * dx + dy * dy + dz * dz + 1e-12); tt = min(max(tt, 0.0), 1.0)
            ex, ey, ez = px - ax - tt * dx, py - ay - tt * dy, pz - az - tt * dz; d2 = ex * ex + ey * ey + ez * ez
            if d2 < best: best = d2; j = q; t = tt
        D[i] = math.sqrt(best); S[i] = (j + t) / (M - 1)
    return D, S

# ---------- noise ----------
@njit(cache=True, inline="always")
def _h(i, j, k, s):
    n = (i * 374761393 + j * 668265263 + k * 2147483647 + s * 1274126177) & 0xFFFFFFFF; n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF; n = (n ^ (n >> 16)) & 0xFFFFFFFF; return n
@njit(cache=True, inline="always")
def _g(i, j, k, s, x, y, z):
    n = _h(i, j, k, s); a = (n & 1023) / 1023.0 * 6.2831853; c = ((n >> 10) & 1023) / 511.5 - 1.0; r = math.sqrt(max(1 - c * c, 0.0)); return x * r * math.cos(a) + y * r * math.sin(a) + z * c
@njit(**J)
def noise(P, f, seed):
    o = np.empty(P.shape[0])
    for q in prange(P.shape[0]):
        X, Y, Z = P[q, 0] * f, P[q, 1] * f, P[q, 2] * f; i, j, k = int(math.floor(X)), int(math.floor(Y)), int(math.floor(Z)); x, y, z = X - i, Y - j, Z - k
        u, v, w = x * x * x * (x * (x * 6 - 15) + 10), y * y * y * (y * (y * 6 - 15) + 10), z * z * z * (z * (z * 6 - 15) + 10); r = 0.0
        for a in range(2):
            for b in range(2):
                for c in range(2): r += (u if a else 1 - u) * (v if b else 1 - v) * (w if c else 1 - w) * _g(i + a, j + b, k + c, seed, x - a, y - b, z - c)
        o[q] = r * 1.6
    return o
def fbm(P, f, seed=0, n=4, gain=.5):
    o = 0; g = 1.0
    for i in range(n): o = o + g * noise(P, f * 2.03 ** i, seed + 17 * i); g *= gain
    return o

# ---------- a field kept on a grid and read back smoothly ----------
@njit(**J)
def _bs(P, c, lo, h):
    nx, ny, nz = c.shape; o = np.empty(P.shape[0])
    for q in prange(P.shape[0]):
        out = 0.0; g = np.empty(3); ii = np.empty(3, np.int64); W = np.empty((3, 4)); nn = (nx, ny, nz)
        for a in range(3):
            x = (P[q, a] - lo[a]) / h; m = nn[a] - 2.001; xc = min(max(x, 1.0), m); out += ((x - xc) * h) ** 2; ii[a] = int(xc); t = xc - ii[a]
            W[a, 0] = (1 - t) ** 3 / 6; W[a, 1] = (3 * t ** 3 - 6 * t * t + 4) / 6; W[a, 2] = (-3 * t ** 3 + 3 * t * t + 3 * t + 1) / 6; W[a, 3] = t ** 3 / 6
        r = 0.0
        for a in range(4):
            for b in range(4):
                s = 0.0
                for e in range(4): s += W[2, e] * c[ii[0] - 1 + a, ii[1] - 1 + b, ii[2] - 1 + e]
                r += W[0, a] * W[1, b] * s
        o[q] = r + math.sqrt(out)
    return o
class Grid:
    def __init__(s, fn, lo, hi, h):
        s.lo, s.h = np.asarray(lo, float), float(h); n = np.ceil((np.asarray(hi, float) - s.lo) / h).astype(int) + 1; ax = [s.lo[i] + h * np.arange(n[i]) for i in range(3)]; v = np.empty(n, np.float32)
        for i in range(0, n[0], 16): G = np.stack(np.meshgrid(ax[0][i:i + 16], ax[1], ax[2], indexing="ij"), -1); v[i:i + 16] = fn(G.reshape(-1, 3)).reshape(G.shape[:3])
        s.c = spline_filter(v, order=3, output=np.float32, mode="mirror")
    def __call__(s, P): return _bs(P, s.c, s.lo, s.h)
@njit(**J)
def bs2(X, Y, c, x0, y0, h):
    """Smooth lookup in a 2-D table (already spline-filtered)."""
    nx, ny = c.shape; o = np.empty(X.size)
    for q in prange(X.size):
        x = min(max((X[q] - x0) / h, 1.0), nx - 2.001); y = min(max((Y[q] - y0) / h, 1.0), ny - 2.001); i, j = int(x), int(y); t, u = x - i, y - j
        a = ((1 - t) ** 3 / 6, (3 * t ** 3 - 6 * t * t + 4) / 6, (-3 * t ** 3 + 3 * t * t + 3 * t + 1) / 6, t ** 3 / 6); b = ((1 - u) ** 3 / 6, (3 * u ** 3 - 6 * u * u + 4) / 6, (-3 * u ** 3 + 3 * u * u + 3 * u + 1) / 6, u ** 3 / 6); r = 0.0
        for m in range(4):
            for n in range(4): r += a[m] * b[n] * c[i - 1 + m, j - 1 + n]
        o[q] = r
    return o

# ---------- mesher: small cells where asked, no cracks between sizes ----------
_C8 = np.array([[i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
_pk = lambda I: I[:, 0].astype(np.int64) | (I[:, 1].astype(np.int64) << 20) | (I[:, 2].astype(np.int64) << 40)
def _find(keys, q):
    if len(keys) == 0: return np.full(len(q), -1)
    i = np.searchsorted(keys, q); i[i == len(keys)] = 0; return np.where(keys[i] == q, i, -1)
def ev(f, P, n=400000): return np.concatenate([f(P[i:i + n]) for i in range(0, len(P), n)]) if len(P) > n else f(P)
def mesh(f, lo, hi, h, size=None, lmax=5, slack=1.7, relax=4, say="", rounds=60):
    """The surface f = 0 as quads. h = finest cell. size(P) = wanted cell size at P (None: h everywhere). rounds: fewer when only a box of something bigger is wanted."""
    t0 = time.time(); lo = np.asarray(lo, float); top = h * 2 ** lmax; n = np.ceil((np.asarray(hi, float) - lo) / top).astype(int); I = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing="ij"), -1).reshape(-1, 3); leaf, inner = {}, {}
    for L in range(lmax, -1, -1):
        s = h * 2 ** L; c = lo + (I + .5) * s; keep = np.abs(ev(f, c)) < slack * .87 * s + (.15 if L else 0); I, c = I[keep], c[keep]; sp = np.broadcast_to(s > (size(c) if size else h) * 1.01, len(I)).copy() if L else np.zeros(len(I), bool)
        for D, m in ((leaf, ~sp), (inner, sp)): J_ = I[m]; k = _pk(J_); o = np.argsort(k); D[L] = (J_[o], k[o])
        I = (I[sp][:, None] * 2 + _C8[None]).reshape(-1, 3)
        if len(I) == 0: break
    Ls = sorted(leaf); KU, KV = np.zeros(0, np.int64), np.zeros(0); pairs = [(a, b) for a in range(8) for b in range(8) if b > a and np.abs(_C8[a] - _C8[b]).sum() == 1]
    for turn in range(rounds):                                                           # where a neighbour is missing, add it and look again, until the surface is closed
        off = {}; tot = 0; EA, EB, EX, EL, more = [], [], [], [], {}
        for L in Ls: off[L] = tot; tot += len(leaf[L][1])
        ks = [_pk(((leaf[L][0][:, None] + _C8[None]) << L).reshape(-1, 3)) for L in Ls]; U = np.unique(np.concatenate(ks)); X = np.stack([U & 0xFFFFF, (U >> 20) & 0xFFFFF, U >> 40], 1); j = _find(KU, U); val = np.empty(len(U)); val[j >= 0] = KV[j[j >= 0]] if len(KV) else 0; val[j < 0] = ev(f, lo + X[j < 0] * h); val[val == 0] = 1e-9; KU, KV = U, val
        for L, k in zip(Ls, ks):
            v = np.searchsorted(U, k).reshape(-1, 8)
            for a, b in pairs: m = (val[v[:, a]] < 0) != (val[v[:, b]] < 0); EA.append(v[m, a]); EB.append(v[m, b]); EX.append(np.full(m.sum(), np.argmax(_C8[b] - _C8[a]))); EL.append(np.full(m.sum(), L))
        EA, EB, EX, EL = map(np.concatenate, (EA, EB, EX, EL)); _, q = np.unique(EA.astype(np.int64) * 256 + EX * 32 + EL, return_index=True); EA, EB, EX, EL = EA[q], EB[q], EX[q], EL[q]; ids = np.full((len(EA), 4), -1); ok = np.ones(len(EA), bool)
        for L in Ls:
            sel = np.where(EL == L)[0]; p = X[EA[sel]] >> L; ax = EX[sel]; b, c = (ax + 1) % 3, (ax + 2) % 3; r = np.arange(len(sel)); more[L] = []
            for q, (db, dc) in enumerate(((0, 0), (-1, 0), (-1, -1), (0, -1))):
                g = p.copy(); g[r, b] += db; g[r, c] += dc; bad = (g < 0).any(1); g[bad] = 0; k = _pk(g); split = _find(inner[L][1], k) >= 0; ok[sel[split]] = False; found = np.full(len(sel), -1)
                for M in Ls:
                    if M < L: continue
                    w = _find(leaf[M][1], _pk(g >> (M - L))); found = np.where((found < 0) & (w >= 0), w + off[M], found)
                ids[sel, q] = np.where(bad, -1, found); more[L].append((g, sel, (found < 0) & ~bad & ~split))
        hole = ok & (ids < 0).any(1); grown = 0
        for L in Ls:
            G = np.concatenate([g[m & ok[sel]] for g, sel, m in more[L]])
            if len(G): I = np.concatenate([leaf[L][0], G]); k, o = np.unique(_pk(I), return_index=True); grown += len(k) - len(leaf[L][1]); leaf[L] = (I[o], k)
        if not grown: break
    ok &= ~hole; EA, EB, ids = EA[ok], EB[ok], ids[ok]; va, vb = val[EA], val[EB]; x = lo + h * (X[EA] + (va / (va - vb))[:, None] * (X[EB] - X[EA]))
    flat = ids.ravel(); cnt = np.bincount(flat, minlength=tot); V = np.stack([np.bincount(flat, np.repeat(x[:, i], 4), tot) for i in range(3)], 1) / np.maximum(cnt, 1)[:, None]
    Q = np.where((va < 0)[:, None], ids, ids[:, ::-1]); used = np.where(cnt > 0)[0]; re = np.full(tot, -1); re[used] = np.arange(len(used)); V, Q = V[used], re[Q]
    Q = clean(Q)
    if relax: V = settle(V, Q, f, relax)
    if say: print(f"{say}: {len(V)} points, {len(Q)} quads, {hole.sum()} holes, {turn + 1} rounds, {time.time() - t0:.1f} s", flush=True)
    return V, Q
def clean(Q):
    """Quads with a doubled corner become triangles, written with the double at the end; slivers go."""
    d = Q == np.roll(Q, -1, 1); n = d.sum(1); i = np.argmax(d, 1); T = np.take_along_axis(Q, (i[:, None] + np.arange(2, 6)) % 4, 1); return np.where((n == 1)[:, None], T, Q)[(n < 2) & (Q[:, 0] != Q[:, 2]) & (Q[:, 1] != Q[:, 3])]
def tris(Q):
    """Quads (some folded to triangles) to triangles."""
    T = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]); return T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
def normals(V, F):
    T = tris(F) if F.shape[1] == 4 else F; n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); f = T.ravel(); return unit(np.stack([np.bincount(f, np.repeat(n[:, i], 3), len(V)) for i in range(3)], 1))
def settle(V, Q, f, it=4, k=.55):
    """Even out the points along the surface, then drop them back on to it."""
    a = Q.ravel(); b = np.roll(Q, -1, 1).ravel(); m = a != b; a, b = a[m], b[m]; n = len(V); deg = np.maximum(np.bincount(a, minlength=n) + np.bincount(b, minlength=n), 1)
    for i in range(it + 2):
        N = normals(V, Q)
        if i < it: d = np.stack([np.bincount(a, V[b, c], n) + np.bincount(b, V[a, c], n) for c in range(3)], 1) / deg[:, None] - V; V = V + k * (d - (d * N).sum(1, keepdims=True) * N)
        ell = .5 * (np.bincount(a, np.linalg.norm(V[a] - V[b], axis=1), n) + np.bincount(b, np.linalg.norm(V[a] - V[b], axis=1), n)) / deg; V = V - N * np.clip(ev(f, V), -ell, ell)[:, None]        # never further than half a cell
    return V

# ---------- quick preview ----------
@njit(**J)
def _raster(SX, SY, SW, F, W, H, bands):
    Z = np.full((H, W), -1e30, np.float32); ID = np.full((H, W), -1, np.int32); B1 = np.zeros((H, W), np.float32); B2 = np.zeros((H, W), np.float32)
    for q in prange(bands):
        y0, y1 = H * q // bands, H * (q + 1) // bands
        for t in range(F.shape[0]):
            a, b, c = F[t, 0], F[t, 1], F[t, 2]; ya, yb, yc = SY[a], SY[b], SY[c]; lo = min(ya, min(yb, yc)); hi = max(ya, max(yb, yc))
            if hi < y0 or lo > y1: continue
            xa, xb, xc = SX[a], SX[b], SX[c]; ar = (xb - xa) * (yc - ya) - (xc - xa) * (yb - ya)
            if ar == 0 or not (SW[a] > -1e29 and SW[b] > -1e29 and SW[c] > -1e29): continue
            i0 = max(int(math.ceil(lo - .5)), y0); i1 = min(int(math.floor(hi - .5)), y1 - 1); j0 = max(int(math.ceil(min(xa, min(xb, xc)) - .5)), 0); j1 = min(int(math.floor(max(xa, max(xb, xc)) - .5)), W - 1)
            for i in range(i0, i1 + 1):
                for j in range(j0, j1 + 1):
                    x, y = j + .5, i + .5; u = ((x - xa) * (yc - ya) - (xc - xa) * (y - ya)) / ar; v = ((xb - xa) * (y - ya) - (x - xa) * (yb - ya)) / ar
                    if u < -1e-6 or v < -1e-6 or u + v > 1.000001: continue
                    w = SW[a] + u * (SW[b] - SW[a]) + v * (SW[c] - SW[a])
                    if w > Z[i, j]: Z[i, j] = w; ID[i, j] = t; B1[i, j] = u; B2[i, j] = v
    return Z, ID, B1, B2
def frame(fwd, up=(0, 0, 1)):
    f = unit(fwd); r = np.cross(f, up); r = unit(r) if np.linalg.norm(r) > 1e-6 else A(1, 0, 0); return r, np.cross(r, f), f
def persp(eye, target, hfov=40, up=(0, 0, 1)): return dict(eye=np.asarray(eye, float), R=frame(np.asarray(target, float) - np.asarray(eye, float), up), k=1 / math.tan(math.radians(hfov / 2)), ortho=0)
def ortho(fwd, center, width, up=(0, 0, 1)): f = unit(fwd); return dict(eye=np.asarray(center, float) - f * 500, R=frame(f, up), k=2 / width, ortho=1)
def _project(V, c, W, H):
    d = V - c["eye"]; r, u, f = c["R"]; x, y, z = d @ r, d @ u, d @ f
    if c["ortho"]: return W / 2 + x * c["k"] * W / 2, H / 2 - y * c["k"] * W / 2, -z
    zz = np.maximum(z, .5); return W / 2 + x / zz * c["k"] * W / 2, H / 2 - y / zz * c["k"] * W / 2, np.where(z > .5, 1 / zz, -1e30)
def _dirs(n):
    i = np.arange(n) + .5; z = 1 - 2 * i / n; p = math.pi * (1 + 5 ** .5) * i; r = np.sqrt(1 - z * z); return np.stack([r * np.cos(p), r * np.sin(p), z], 1)
class Scene:
    """Meshes with their sky light worked out once, so many views are cheap. parts: list of (V, F, colour)."""
    def __init__(s, parts, sky=None, ndir=40, ground=None, amb=1.0):
        Vs, Fs, Cs, Ns, o = [], [], [], [], 0
        for V, F, c in parts:
            T = tris(F) if F.shape[1] == 4 else F; Vs.append(V); Fs.append(T + o); Cs.append(np.broadcast_to(np.asarray(c, float), (len(V), 3))); Ns.append(normals(V, F)); o += len(V)
        body = np.concatenate(Vs); s.cen, s.rad = (body.min(0) + body.max(0)) / 2, np.linalg.norm(body.max(0) - body.min(0)) / 2 * 1.02
        if ground is not None:
            n = 120; k = np.linspace(-700, 700, n); X, Y = np.meshgrid(k, k, indexing="ij"); V = np.stack([X.ravel(), Y.ravel(), np.full(n * n, float(ground))], 1); i = np.arange(n * n).reshape(n, n); Q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
            Vs.append(V); Fs.append(tris(Q) + o); Cs.append(np.full((n * n, 3), .42)); Ns.append(np.repeat(A(0, 0, 1)[None], n * n, 0))
        s.V, s.F, s.C, s.N = np.concatenate(Vs), np.concatenate(Fs).astype(np.int32), np.concatenate(Cs), np.concatenate(Ns); s.suns = {}
        px = 2 * s.rad / 640; s.L = np.zeros((len(s.V), 3)); sk = sky or (lambda d: .35 + .65 * max(d[2], 0) if d[2] > -.1 else .16)
        for d in _dirs(ndir):
            nl = np.maximum(s.N @ d, 0); b = sk(d)
            if b > 0: c, Z = s.depth(d, 640); s.L += (nl * s.seen(c, Z, s.V + s.N * 1.5 * px, 1.0 * px) * b * 4 / ndir * amb)[:, None] * A(.92, .97, 1.08)
    def depth(s, d, S):
        c = ortho(-np.asarray(d, float), s.cen, 2 * s.rad, (0, 0, 1) if abs(d[2]) < .95 else (0, 1, 0)); x, y, w = _project(s.V, c, S, S); return c, _raster(x, y, w, s.F, S, S, 16)[0]
    def seen(s, c, Z, Q, bias):
        S = Z.shape[0]; x, y, w = _project(Q, c, S, S); r = np.zeros(len(Q))
        for dx, dy in ((-.6, -.2), (.2, -.6), (.6, .2), (-.2, .6)): i, j = np.floor(y + dy).astype(int), np.floor(x + dx).astype(int); ok = (i >= 0) & (j >= 0) & (i < S) & (j < S); z = np.full(len(Q), -1e30); z[ok] = Z[i[ok], j[ok]]; r += w + bias >= z
        return r / 4
    def view(s, cam, W=700, H=700, sun=(-.42, -.65, .5), sunlight=2.6, bg=(.10, .12, .16), black=False, ss=1):
        W, H = W * ss, H * ss; V, F = s.V, s.F; sx, sy, sw = _project(V, cam, W, H); Z, ID, b1, b2 = _raster(sx, sy, sw, F, W, H, 16); m = ID >= 0; img = np.empty((H, W, 3)); img[:] = bg[::-1]
        if black: img[:] = 1; img[m] = 0
        else:
            t = F[ID[m]]; w1, w2 = b1[m][:, None].astype(float), b2[m][:, None].astype(float); w0 = 1 - w1 - w2; mix = lambda q: q[t[:, 0]] * w0 + q[t[:, 1]] * w1 + q[t[:, 2]] * w2; P, N, K, L = mix(V), unit(mix(s.N)), mix(s.C), mix(s.L); d = tuple(unit(A(*sun))); S = 1800
            if d not in s.suns: s.suns[d] = s.depth(A(*d), S)
            px = 2 * s.rad / S; L = L + (np.maximum(N @ A(*d), 0) * s.seen(*s.suns[d], P + N * 1.5 * px, px) * sunlight)[:, None] * A(1.06, 1.0, .9); img[m] = (K * L)[:, ::-1]; img = np.clip((img * (2.51 * img + .03)) / (img * (2.43 * img + .59) + .14), 0, 1) ** (1 / 1.9)
        img = (np.clip(img, 0, 1) * 255).astype(np.uint8)
        if ss > 1: import cv2; img = cv2.resize(img, (W // ss, H // ss), interpolation=cv2.INTER_AREA)
        return img
def sheet(path, pics, cols=3, labels=None):
    import cv2; h = max(p.shape[0] for p in pics); out = []
    for i, p in enumerate(pics):
        p = p.copy()
        if labels: cv2.putText(p, labels[i], (12, 28), cv2.FONT_HERSHEY_SIMPLEX, .7, (60, 200, 255), 2, cv2.LINE_AA)
        out.append(cv2.copyMakeBorder(p, 0, h - p.shape[0], 0, 0, cv2.BORDER_CONSTANT))
    rows = [np.concatenate(out[i:i + cols], 1) for i in range(0, len(out), cols)]; w = max(r.shape[1] for r in rows); img = np.concatenate([cv2.copyMakeBorder(r, 0, 4, 0, w - r.shape[1], cv2.BORDER_CONSTANT) for r in rows]); path = ROOT / path; path.parent.mkdir(parents=True, exist_ok=True); cv2.imwrite(str(path), img, [cv2.IMWRITE_JPEG_QUALITY, 92]); print("picture", path, img.shape, flush=True)
