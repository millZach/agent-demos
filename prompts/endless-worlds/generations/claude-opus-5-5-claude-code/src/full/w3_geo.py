"""World 3 helper: shapes that grow. Part = Geo with one number per vertex ('va': 0 base or valley, 1 tip or ridge), batches of tubes,
blobs melted together on a grid (Blob), real labyrinth folds (labyrinth), branching nets (venation), and the sunlight net seen under ripples (caustic)."""
from w1_geo import *

class Part(Geo):
    """Geo that also carries a per-vertex number."""
    def __init__(s, seed=0): super().__init__(seed); s.A = []
    def add(s, shape, mat, M=None, t=None, rnd=None, a=0.0):
        n0 = s.n; super().add(shape[:2], mat, M, t, rnd); s.A.append(np.array(np.broadcast_to(np.asarray(a, 'f4').ravel() if np.ndim(a) else a, (s.n - n0,)), 'f4')); return s
    def attr(s):
        s.A = [np.concatenate(s.A) if s.A else np.zeros(0, 'f4')]; return s.A[0]
    def _other(s, g): return g.attr() if isinstance(g, Part) else np.zeros(g.n, 'f4')
    def put(s, g, M=None, t=None, remap=None, rshift=0.0): super().put(g, M, t, remap, rshift); s.A.append(s._other(g)); return s
    def many(s, g, pos, rot=None, scale=1.0, vary=True, remap=None):
        n0 = s.n; super().many(g, pos, rot, scale, vary, remap); k = (s.n - n0) // max(g.n, 1)
        if k: s.A.append(np.tile(s._other(g), k))
        return s
    def warp(s, fn):
        """Move every vertex: fn(V) -> V."""
        V, _ = s.pack(); s.V = [np.asarray(fn(V.astype(float)))]; s._p = None; return s
    def size(s): V = s.pack()[0]; return V.min(0), V.max(0)
def obj(W, name, g, mats, smooth=40, proto=True, extra=None):
    e = {'va': ('FLOAT', 'POINT', g.attr() if isinstance(g, Part) else np.zeros(g.n, 'f4'))}; e.update(extra or {}); return to_mesh(W, name, g, mats, smooth, proto, e)

def unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def frames(d, roll=0.0):
    """Rotations (n,3,3) taking +z to each direction d, turned about it by roll."""
    z = unit(np.atleast_2d(d)); x = np.cross(np.broadcast_to([0, 0, 1.0], z.shape), z); bad = np.linalg.norm(x, axis=1) < 1e-5; x[bad] = [1.0, 0, 0]; x = unit(x); y = np.cross(z, x)
    c, s_ = np.cos(roll), np.sin(roll); c, s_ = [np.broadcast_to(q, len(z))[:, None] for q in (c, s_)]; return np.stack([x * c + y * s_, y * c - x * s_, z], -1)
def euler(M):
    """XYZ euler angles of rotation matrices (n,3,3)."""
    M = np.atleast_3d(M).reshape(-1, 3, 3); y = np.arcsin(np.clip(-M[:, 2, 0], -1, 1)); return np.c_[np.arctan2(M[:, 2, 1], M[:, 2, 2]), y, np.arctan2(M[:, 1, 0], M[:, 0, 0])]
def tubes(P, R_, n=6, flat=None, cap=True, ref=(0, 0, 1.0)):
    """Many tubes at once. P (b,k,3) centre lines, R_ (b,k) radii, flat = squash of the second axis. Returns the shape and how far along each vertex is (0..1)."""
    P = np.asarray(P, float); b, k = P.shape[:2]; R_ = np.broadcast_to(np.asarray(R_, float), (b, k)); t = unit(np.gradient(P, axis=1)); up = np.broadcast_to(np.asarray(ref, float), (b, 3)).copy(); lv = np.abs((t.mean(1) * up).sum(1)) > .93; up[lv] = [.96, .28, .05]
    u = unit(np.cross(up[:, None], t)); w = np.cross(t, u); a = np.arange(n) * TAU / n; f = 1.0 if flat is None else np.broadcast_to(np.asarray(flat, float), (b, k))[..., None, None]
    V = P[:, :, None] + R_[..., None, None] * (np.cos(a)[:, None] * u[:, :, None] + f * np.sin(a)[:, None] * w[:, :, None]); i, j = np.meshgrid(np.arange(k - 1), np.arange(n), indexing='ij'); i, j = i.ravel(), j.ravel(); j2 = (j + 1) % n
    q = np.c_[i * n + j, i * n + j2, (i + 1) * n + j2, (i + 1) * n + j]; o = (np.arange(b) * k * n)[:, None, None]; F = [(q[None] + o).reshape(-1, 4)]
    if cap: F.append(((np.arange(n) + (k - 1) * n)[None, None] + o).reshape(-1, n))
    return (V.reshape(-1, 3), F), np.broadcast_to(np.linspace(0, 1, k)[None, :, None], (b, k, n)).ravel()
def rings(P, R_, n, phase=0.0):
    """Circles in the x-y plane stacked along P; R_ may be (k,) or (k,n)."""
    a = np.arange(n) * TAU / n + phase; R_ = np.asarray(R_, float); R_ = R_[:, None] if R_.ndim == 1 else R_; P = np.asarray(P, float); return grid(np.stack([P[:, :1] + R_ * np.cos(a), P[:, 1:2] + R_ * np.sin(a), np.repeat(P[:, 2:], n, 1)], -1), wrap_v=True)
def sunflower(n, r=1.0): i = np.arange(n) + .5; q = r * np.sqrt(i / n); a = i * 2.39996323; return np.c_[q * np.cos(a), q * np.sin(a)]
def disc(m):
    """Square grid bent into the unit disc: no pinched middle. Returns xy (m,m,2)."""
    g = np.linspace(-1, 1, m); x, y = np.meshgrid(g, g, indexing='ij'); s = np.abs(x) > np.abs(y); r = np.where(s, x, y); q = np.where(s, np.divide(y, x, out=np.zeros_like(x), where=np.abs(x) > 1e-9) * math.pi / 4, math.pi / 2 - np.divide(x, y, out=np.zeros_like(x), where=np.abs(y) > 1e-9) * math.pi / 4); return np.stack([r * np.cos(q), r * np.sin(q)], -1)

# ---------------------------------------------------------------- folds, veins and light, each solved rather than drawn
def labyrinth(n=256, waves=17, seed=0, steps=170, g=0.0):
    """Swift-Hohenberg pattern on a tile: meandering ridges of even width, the way brain coral grows. Returns about -1..1."""
    rng = np.random.default_rng(seed); u = rng.normal(0, .3, (n, n)); k = np.fft.fftfreq(n, 1 / n); q = np.hypot(k[:, None], k[None, :n // 2 + 1]) / waves; eps, dt = .55, .55; den = 1 - dt * (eps - (1 - q * q) ** 2); uh = np.fft.rfft2(u)
    for _ in range(steps): u = np.fft.irfft2(uh, (n, n)); uh = (uh + dt * np.fft.rfft2(g * u * u - u ** 3)) / den
    return np.clip(np.fft.irfft2(uh, (n, n)) / math.sqrt(eps * 4 / 3), -1.3, 1.3)
def sample(T, u, v):
    """Smooth lookup in a tile, u and v in 0..1 and wrapping."""
    n, m = T.shape; x, y = np.asarray(u) * n, np.asarray(v) * m; i, j = np.floor(x).astype(int), np.floor(y).astype(int); a, b = x - i, y - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    return (T[i % n, j % m] * (1 - a) + T[(i + 1) % n, j % m] * a) * (1 - b) + (T[i % n, (j + 1) % m] * (1 - a) + T[(i + 1) % n, (j + 1) % m] * a) * b
def venation(pts, roots, step, reach, kill, rounds=220, seed=0, jit=.12):
    """Space colonisation in the plane: veins grow towards free points. Returns nodes (n,2), parents, pipe radius number."""
    rng = np.random.default_rng(seed); N = [np.asarray(r, float) for r in roots]; par = [-1] * len(N); A = np.asarray(pts, float); near = np.full(len(A), 1e9); who = np.zeros(len(A), int); done = 0
    for _ in range(rounds):
        new = np.array(N[done:]);
        if len(new):
            d = np.linalg.norm(A[:, None] - new[None], axis=2); j = d.argmin(1); dm = d[np.arange(len(A)), j]; b = dm < near; near[b] = dm[b]; who[b] = j[b] + done
        done = len(N); ok = near > kill; A, near, who = A[ok], near[ok], who[ok]; use = near < reach
        if not len(A) or not use.any(): break
        P = np.array(N); d = unit(A[use] - P[who[use]]); acc = np.zeros((len(P), 2)); np.add.at(acc, who[use], d); src = np.unique(who[use]); dr = unit(acc[src] + rng.normal(0, jit, (len(src), 2))); q = P[src] + dr * step
        for s_, p in zip(src, q): N.append(p); par.append(int(s_))
    P = np.array(N); par = np.array(par); w = np.ones(len(P))
    for i in range(len(P) - 1, -1, -1):
        if par[i] >= 0: w[par[i]] += w[i]
    return P, par, w
def caustic(n=512, seed=4, waves=44, depth=.034, rays=2048):
    """Sunlight through ripples: send rays down through a periodic wavy surface and count where they land. Mean 1."""
    rng = np.random.default_rng(seed); g = (np.arange(rays) + .5) / rays; hx = np.zeros((rays, rays), 'f4'); hy = np.zeros((rays, rays), 'f4')
    for _ in range(waves):
        a = rng.uniform(0, TAU); k = rng.uniform(2.2, 8.5); kx, ky = round(k * math.cos(a)), round(k * math.sin(a)); kk = math.hypot(kx, ky)
        if kk < 1: continue
        am = kk ** -1.5; ph = rng.uniform(0, TAU); cx, sx = np.cos(TAU * kx * g + ph), np.sin(TAU * kx * g + ph); cy, sy = np.cos(TAU * ky * g), np.sin(TAU * ky * g); d = (am * (cx[:, None] * cy[None] - sx[:, None] * sy[None])).astype('f4'); hx += kx * d; hy += ky * d
    sc = depth / math.sqrt(float((hx ** 2 + hy ** 2).mean())); x = (g[:, None] + hx * sc) * n; y = (g[None] + hy * sc) * n; i, j = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); a, b = x - i, y - j; out = np.zeros(n * n)
    for di, dj, w in ((0, 0, (1 - a) * (1 - b)), (1, 0, a * (1 - b)), (0, 1, (1 - a) * b), (1, 1, a * b)): out += np.bincount((((i + di) % n) * n + (j + dj) % n).ravel(), w.ravel(), n * n)
    return (out / out.mean()).reshape(n, n).astype('f4')

# ---------------------------------------------------------------- melted solids
class Blob:
    """Solids melted together on a grid, then skinned. Distances are only kept right near the surface, which is all the skin needs."""
    def __init__(s, lo, hi, res):
        s.lo = np.asarray(lo, float); hi = np.asarray(hi, float); s.h = (hi - s.lo).max() / res; s.n = np.maximum(np.ceil((hi - s.lo) / s.h).astype(int) + 1, 4); s.F = np.full(s.n, 9.0, 'f4'); s.ax = [(s.lo[i] + np.arange(s.n[i]) * s.h).astype('f4') for i in range(3)]
    def _win(s, lo, hi, m):
        a = np.clip(np.floor((np.asarray(lo) - m - s.lo) / s.h).astype(int), 0, s.n - 1); b = np.clip(np.ceil((np.asarray(hi) + m - s.lo) / s.h).astype(int) + 1, 1, s.n); sl = tuple(slice(i, j) for i, j in zip(a, b)); return sl, np.meshgrid(*[s.ax[i][sl[i]] for i in range(3)], indexing='ij', sparse=True)
    def _mix(s, sl, d, k, cut):
        f = s.F[sl]
        if cut: d = -d; h = np.maximum(k - np.abs(f - d), 0) / max(k, 1e-6); s.F[sl] = np.maximum(f, d) + h * h * k * .25
        else: h = np.maximum(k - np.abs(f - d), 0) / max(k, 1e-6); s.F[sl] = np.minimum(f, d) - h * h * k * .25
        return s
    def cap(s, a, b, ra, rb=None, k=.02, cut=False, sq=(1, 1, 1)):
        """Round-ended stick from a to b."""
        a, b = np.asarray(a, float), np.asarray(b, float); rb = ra if rb is None else rb; r = max(ra, rb); sl, (X, Y, Z) = s._win(np.minimum(a, b), np.maximum(a, b), r / min(sq) + k + 2 * s.h); d = (b - a); L = max(float(d @ d), 1e-12)
        t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1] + (Z - a[2]) * d[2]) / L, 0, 1); q = np.sqrt(((X - a[0] - t * d[0]) * sq[0]) ** 2 + ((Y - a[1] - t * d[1]) * sq[1]) ** 2 + ((Z - a[2] - t * d[2]) * sq[2]) ** 2) - (ra + (rb - ra) * t); return s._mix(sl, q / max(sq), k, cut)
    def ell(s, c, r, M=None, k=.02, cut=False):
        c, r = np.asarray(c, float), np.broadcast_to(np.asarray(r, float), 3); m = r.max(); sl, (X, Y, Z) = s._win(c - m, c + m, k + 2 * s.h); q = [X - c[0], Y - c[1], Z - c[2]]
        if M is not None: M = np.asarray(M, float); q = [q[0] * M[0, i] + q[1] * M[1, i] + q[2] * M[2, i] for i in range(3)]
        l = np.sqrt((q[0] / r[0]) ** 2 + (q[1] / r[1]) ** 2 + (q[2] / r[2]) ** 2); return s._mix(sl, (l - 1) * r.min(), k, cut)
    def box(s, c, r, M=None, k=.02, rd=.0, cut=False):
        c, r = np.asarray(c, float), np.asarray(r, float); m = float(np.linalg.norm(r)); sl, (X, Y, Z) = s._win(c - m, c + m, k + 2 * s.h); q = [X - c[0], Y - c[1], Z - c[2]]
        if M is not None: M = np.asarray(M, float); q = [q[0] * M[0, i] + q[1] * M[1, i] + q[2] * M[2, i] for i in range(3)]
        e = [np.abs(q[i]) - r[i] + rd for i in range(3)]; d = np.sqrt(sum(np.maximum(x, 0) ** 2 for x in e)) + np.minimum(np.maximum(np.maximum(e[0], e[1]), e[2]), 0) - rd; return s._mix(sl, d, k, cut)
    def warp(s, fn): s.F += fn(*np.meshgrid(*s.ax, indexing='ij', sparse=True)).astype('f4'); return s
    def skin(s):
        """Surface nets."""
        F = s.F; S = F < 0; c = tuple(q - 1 for q in F.shape); acc = np.zeros(c + (3,), 'f4'); cnt = np.zeros(c, 'i2')
        for ax in range(3):
            o = [i for i in range(3) if i != ax]; a = F.take(np.arange(c[ax]), ax); b = F.take(np.arange(1, c[ax] + 1), ax); ch = (a < 0) != (b < 0); t = np.where(ch, a / np.where(ch, a - b, 1), 0).astype('f4')
            for da in (0, 1):
                for db in (0, 1):
                    sl = [slice(None)] * 3; sl[o[0]] = slice(da, da + c[o[0]]); sl[o[1]] = slice(db, db + c[o[1]]); q = ch[tuple(sl)]; acc[..., ax] += t[tuple(sl)]; acc[..., o[0]] += q * da; acc[..., o[1]] += q * db; cnt += q
        m = cnt > 0; ix = np.full(c, -1, 'i4'); ix[m] = np.arange(m.sum()); V = (np.argwhere(m) + acc[m] / cnt[m][:, None]) * s.h + s.lo; out = []
        for ax in range(3):
            o = [(ax + 1) % 3, (ax + 2) % 3]; n0 = F.shape[ax] - 1; a = S.take(np.arange(n0), ax); b = S.take(np.arange(1, n0 + 1), ax); e = np.argwhere(a != b); ok = (e[:, o[0]] > 0) & (e[:, o[1]] > 0) & (e[:, o[0]] < c[o[0]]) & (e[:, o[1]] < c[o[1]]); e = e[ok]; fl = a[tuple(e.T)]; q = []
            for da, db in ((1, 1), (0, 1), (0, 0), (1, 0)): p = e.copy(); p[:, o[0]] -= da; p[:, o[1]] -= db; q.append(ix[tuple(p.T)])
            q = np.stack(q, 1); q[~fl] = q[~fl][:, ::-1]; out.append(q)
        Q = np.concatenate(out); return V, [Q[(Q >= 0).all(1)]]
