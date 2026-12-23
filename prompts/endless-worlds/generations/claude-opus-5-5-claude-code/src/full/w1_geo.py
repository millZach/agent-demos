"""World 1 helper: mesh building in numpy. A shape is (V, [face arrays]); Geo collects shapes with a material key and a per-face random number."""
from base import *

def rotz(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
def rotx(a):
    c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def roty(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def face_to(d):
    """Rotation taking +z to d, keeping x level."""
    z = np.asarray(d, float) / np.linalg.norm(d); x = np.cross([0, 0, 1], z)
    x = np.array([1.0, 0, 0]) if np.linalg.norm(x) < 1e-6 else x / np.linalg.norm(x)
    return np.c_[x, np.cross(z, x), z]

class Geo:
    """Parts with material keys. V in metres (or whatever), packed lazily."""
    def __init__(s, seed=0): s.V, s.c, s.n, s.rng, s._p = [], [], 0, np.random.default_rng(seed), None
    def add(s, shape, mat, M=None, t=None, rnd=None):
        V, Fs = shape; V = np.asarray(V, float)
        if M is not None: V = V @ np.asarray(M, float).T
        if t is not None: V = V + np.asarray(t, float)
        r = s.rng.random() if rnd is None else rnd
        flip = M is not None and np.linalg.det(M) < 0
        for F in Fs:
            F = np.asarray(F, np.int32)
            if not len(F): continue
            if flip: F = F[:, ::-1]
            if isinstance(r, str): rr = s.rng.random(len(F))
            else: rr = np.broadcast_to(np.asarray(r, float), (len(F),)) if np.ndim(r) == 0 or len(r) == len(F) else np.full(len(F), .5)
            s.c.append((F + s.n, mat, rr))
        s.V.append(V); s.n += len(V); s._p = None; return s
    def pack(s):
        if s._p is None:
            V = np.concatenate(s.V).astype('f4') if s.V else np.zeros((0, 3), 'f4'); d = {}
            for F, m, r in s.c: d.setdefault((F.shape[1], m), []).append((F, r))
            s._p = V, {k: (np.concatenate([a for a, _ in v]).astype(np.int32), np.concatenate([b for _, b in v]).astype('f4')) for k, v in d.items()}
            s.V, s.c = [V], [(F, k[1], r) for k, (F, r) in s._p[1].items()]
        return s._p
    def put(s, g, M=None, t=None, remap=None, rshift=0.0):
        """Merge a copy of another Geo."""
        V, d = g.pack()
        if M is not None: V = V @ np.asarray(M, float).T
        if t is not None: V = V + np.asarray(t, float)
        flip = M is not None and np.linalg.det(M) < 0
        for (k, m), (F, r) in d.items(): s.c.append(((F[:, ::-1] if flip else F) + s.n, (remap or {}).get(m, m), (r + rshift) % 1 if rshift else r))
        s.V.append(V); s.n += len(V); s._p = None; return s
    def many(s, g, pos, rot=None, scale=1.0, vary=True, remap=None):
        """Many copies: pos (k,3), rot (k,) about z or (k,3,3), scale scalar/(k,)/(k,3)."""
        pos = np.atleast_2d(np.asarray(pos, float)); k = len(pos)
        if not k: return s
        V, d = g.pack(); sc = np.asarray(scale, float); sc = np.full((k, 3), sc) if sc.ndim == 0 else np.repeat(sc[:, None], 3, 1) if sc.ndim == 1 else sc
        if rot is None: M = np.repeat(np.eye(3)[None], k, 0)
        elif np.ndim(rot) == 1:
            c, q = np.cos(rot), np.sin(rot); M = np.zeros((k, 3, 3)); M[:, 0, 0] = c; M[:, 0, 1] = -q; M[:, 1, 0] = q; M[:, 1, 1] = c; M[:, 2, 2] = 1
        else: M = np.asarray(rot, float)
        P = np.einsum('kij,kj,vj->kvi', M, sc, V) + pos[:, None]; n = len(V); sh = s.rng.random(k) if vary else np.zeros(k)
        for (q, m), (F, r) in d.items():
            s.c.append(((F[None] + (np.arange(k, dtype=np.int32) * n)[:, None, None]).reshape(-1, q) + s.n, (remap or {}).get(m, m), ((r[None] + sh[:, None]) % 1).ravel()))
        s.V.append(P.reshape(-1, 3)); s.n += n * k; s._p = None; return s
    def faces(s): return sum(len(F) for F, _, _ in s.c)

def to_mesh(W, name, g, mats, smooth=35, proto=True, extra=None):
    """Geo -> Blender object. mats: dict key -> material. Writes the per-face random as 'rnd'."""
    V, d = g.pack(); keys = sorted({m for _, m in d}); ki = {k: i for i, k in enumerate(keys)}
    fl, ln, mi, rn = [], [], [], []
    for (k, m), (F, r) in d.items(): fl.append(F.ravel()); ln.append(np.full(len(F), k)); mi.append(np.full(len(F), ki[m])); rn.append(r)
    fl, ln, mi, rn = map(np.concatenate, (fl, ln, mi, rn))
    me = bpy.data.meshes.new(f'W{W.k + 1}_{name}'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f4').ravel())
    me.loops.add(len(fl)); me.loops.foreach_set('vertex_index', fl.astype('i4')); me.polygons.add(len(ln)); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(ln)[:-1]].astype('i4'))
    me.polygons.foreach_set('material_index', mi.astype('i4')); me.attributes.new('rnd', 'FLOAT', 'FACE').data.foreach_set('value', rn.astype('f4'))
    for an, (kind, dom, val) in (extra or {}).items(): me.attributes.new(an, kind, dom).data.foreach_set('color' if kind == 'FLOAT_COLOR' else 'vector' if 'VECTOR' in kind or kind == 'FLOAT2' else 'value', np.asarray(val, 'f4').ravel())
    me.update(calc_edges=True)
    if smooth: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(smooth))
    else: me.shade_flat()
    for k in keys: me.materials.append(mats[k])
    if not getattr(g, 'keep', False): g.V, g.c, g._p = [], [], None      # the mesh has it now: free the build copy
    ob = bpy.data.objects.new(me.name, me)
    return W.proto(ob) if proto else W.link(ob)

# ---------------------------------------------------------------- shapes
def _convex(V, Fs):
    """Turn the faces of a convex shape outwards."""
    c = V.mean(0); out = []
    for F in Fs:
        F = np.array(F); p = V[F]; nrm = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); bad = np.einsum('ij,ij->i', nrm, p.mean(1) - c) < 0; F[bad] = F[bad][:, ::-1]; out.append(F)
    return V, out
_BF = np.array([[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])
def box(x0, x1, y0, y1, z0, z1):
    return np.array([[x, y, z] for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], float), [_BF]
def bar(cx, cy, cz, sx, sy, sz): return box(cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, cz - sz / 2, cz + sz / 2)
_cb = None
def cbox(x0, x1, y0, y1, z0, z1, c=.03):
    """Box with chamfered edges."""
    global _cb
    sg = np.array([[i, j, k] for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)], float)
    h = np.array([x1 - x0, y1 - y0, z1 - z0]) / 2; c = min(c, h.min() * .9); V = np.zeros((24, 3))
    for a in range(3):
        o = np.full(3, c); o[a] = 0; V[a::3] = sg * (h - o)
    if _cb is None:
        ix = {tuple(q): i for i, q in enumerate(sg.astype(int).tolist())}; Q, T = [], [[3 * i, 3 * i + 1, 3 * i + 2] for i in range(8)]
        for a in range(3):
            b, d = [(1, 2), (0, 2), (0, 1)][a]
            for s in (-1, 1):
                q = []
                for sb, sd in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    k = [0, 0, 0]; k[a], k[b], k[d] = s, sb, sd; q.append(3 * ix[tuple(k)] + a)
                Q.append(q)
            for sb in (-1, 1):
                for sd in (-1, 1):
                    k0, k1 = [0, 0, 0], [0, 0, 0]; k0[a], k1[a] = -1, 1
                    for k in (k0, k1): k[b], k[d] = sb, sd
                    i0, i1 = ix[tuple(k0)], ix[tuple(k1)]; Q.append([3 * i0 + b, 3 * i1 + b, 3 * i1 + d, 3 * i0 + d])
        W_ = sg.repeat(3, 0) * .9
        for a in range(3): W_[a::3, a] = sg[:, a]
        _cb = [f.copy() for f in _convex(W_, [np.array(Q), np.array(T)])[1]]
    return V + [(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2], _cb
def grid(P, wrap_u=False, wrap_v=False):
    """P (a,b,3) -> quad sheet. Normal = d/db x d/da."""
    a, b = P.shape[:2]; i, j = np.meshgrid(np.arange(a if wrap_u else a - 1), np.arange(b if wrap_v else b - 1), indexing='ij'); i, j = i.ravel(), j.ravel(); i1, j1 = (i + 1) % a, (j + 1) % b
    return P.reshape(-1, 3), [np.c_[i * b + j, i * b + j1, i1 * b + j1, i1 * b + j]]
def lathe(prof, n=16, a0=0.0, a1=TAU):
    """Profile [(r,z)...] listed upwards gives outward normals."""
    p = np.asarray(prof, float); full = abs(a1 - a0 - TAU) < 1e-6; a = a0 + (a1 - a0) * np.arange(n if full else n + 1) / n
    return grid(np.stack([p[:, :1] * np.cos(a), p[:, :1] * np.sin(a), np.repeat(p[:, 1:], len(a), 1)], -1), wrap_v=full)
def cyl(r, z0, z1, n=10, r1=None): r1 = r if r1 is None else r1; return lathe([(1e-5, z0), (r, z0), (r1, z1), (1e-5, z1)], n)
def ball(r, nu=10, nv=6, sq=(1, 1, 1)):
    t = np.linspace(-math.pi / 2, math.pi / 2, nv + 1); V, F = lathe(np.c_[np.maximum(np.cos(t), 1e-4) * r, np.sin(t) * r], nu); return V * np.asarray(sq, float), F
def prism(poly, z0, z1, top=None, caps=True):
    """Side walls and flat caps of an outline (n,2), counter-clockwise."""
    p = np.asarray(poly, float); q = p if top is None else np.asarray(top, float); n = len(p); i = np.arange(n); j = (i + 1) % n
    V = np.r_[np.c_[p, np.full(n, z0)], np.c_[q, np.full(n, z1)]]; F = [np.c_[i, j, j + n, i + n]]
    if caps: F += [np.arange(n)[None, ::-1], (np.arange(n) + n)[None]]
    return V, F
def ngon(n, r, phase=0.0): a = np.arange(n) * TAU / n + phase; return np.c_[r * np.cos(a), r * np.sin(a)]
def rect(w, d): return np.array([[-w / 2, -d / 2], [w / 2, -d / 2], [w / 2, d / 2], [-w / 2, d / 2]])
def mould(poly, prof, closed=True):
    """Run a profile [(out, z)...] round an outline with mitred corners. Upward profile = outward normals."""
    p = np.asarray(poly, float); n = len(p); e = np.roll(p, -1, 0) - p; e /= np.linalg.norm(e, axis=1)[:, None]; nr = np.c_[e[:, 1], -e[:, 0]]; pr = np.roll(nr, 1, 0)
    if not closed: pr = pr.copy(); pr[0] = nr[0]; nr = nr.copy(); nr[-1] = pr[-1]
    m = (nr + pr) / (1 + np.einsum('ij,ij->i', nr, pr))[:, None]; f = np.asarray(prof, float)
    return grid(np.concatenate([p[None] + m[None] * f[:, None, :1], np.repeat(f[:, None, 1:], n, 1)], -1), wrap_v=closed)
def tube(P, r, n=6, caps=False, flat=None):
    """Sweep a circle along points P (k,3); r scalar or (k,)."""
    P = np.asarray(P, float); k = len(P); r = np.broadcast_to(np.asarray(r, float), (k,)); t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-12
    u = np.cross(t[0], [0, 0, 1] if abs(t[0][2]) < .9 else [1, 0, 0]); u /= np.linalg.norm(u); a = np.arange(n) * TAU / n; R_ = []
    for i in range(k):
        u = u - t[i] * (u @ t[i]); u /= np.linalg.norm(u); w = np.cross(t[i], u); R_.append(P[i] + r[i] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w))
    V, F = grid(np.array(R_), wrap_v=True)
    if caps: F = F + [np.arange(n)[None, ::-1], (np.arange(n) + (k - 1) * n)[None]]
    return V, F
def rod(a, b, r, n=5): return tube(np.array([a, b], float), r, n, caps=True)

# ---------------------------------------------------------------- openings in walls. Walls stand in the x-z plane, front at y=0 facing -y
def outline(kind, w, h, n=7, e=.28):
    """Left half and right half of an opening, bottom up. kinds: rect, round, point (Gothic; e = how pointed)."""
    if kind == 'rect': L = np.array([[-w / 2, 0], [-w / 2, h]])
    else:
        c = w * e if kind == 'point' else 0.0; R_ = w / 2 + c; top = math.sqrt(R_ ** 2 - c ** 2); a = np.linspace(math.pi, math.pi - math.acos(c / R_), n)
        L = np.r_[[[-w / 2, 0]], np.c_[c + R_ * np.cos(a), h - top + R_ * np.sin(a)]]; L[-1, 0] = 0
    return L, L * [-1, 1]
def path_open(L, Rr): return np.r_[L, Rr[::-1][1 if abs(L[-1, 0]) < 1e-9 else 0:]]
def hole_wall(x0, x1, z0, z1, L, Rr, y=0.0):
    """Flat wall x0..x1, z0..z1 with the opening cut out."""
    V, F = [], []
    def strip(a, b):      # a, b point lists of the same length (bottom up), a left of b
        o = len(V); m = len(a); V.extend([[p[0], y, p[1]] for p in a]); V.extend([[p[0], y, p[1]] for p in b])
        F.extend([[o + i, o + m + i, o + m + i + 1, o + i + 1] for i in range(m - 1) if a[i + 1][1] - a[i][1] > 1e-7])
    strip([(x0, p[1]) for p in L], L); strip(Rr, [(x1, p[1]) for p in Rr]); zt, zb = L[-1, 1], L[0, 1]
    if z1 - zt > 1e-6: strip([(x0, zt), (x0, z1)], [(x1, zt), (x1, z1)])
    if zb - z0 > 1e-6: strip([(x0, z0), (x0, zb)], [(x1, z0), (x1, zb)])
    return np.array(V, float), [np.array(F)]
def reveal(L, Rr, y0, y1, sill=True):
    p = path_open(L, Rr); p = np.r_[p, p[:1]] if sill else p
    return grid(np.stack([np.c_[p[:, 0], np.full(len(p), y0), p[:, 1]], np.c_[p[:, 0], np.full(len(p), y1), p[:, 1]]]))
def pane(L, Rr, y):
    n = len(L); V = np.r_[np.c_[L[:, 0], np.full(n, y), L[:, 1]], np.c_[Rr[:, 0], np.full(n, y), Rr[:, 1]]]; i = np.arange(n - 1); return V, [np.c_[i, i + n, i + n + 1, i + 1]]
def trim(L, Rr, prof, sill=False):
    """Moulding round an opening. prof [(out, y)...]: out = distance from the edge of the opening, y negative = proud of the wall."""
    p = path_open(L, Rr); e = np.diff(p, axis=0); e = e / (np.linalg.norm(e, axis=1)[:, None] + 1e-12); nr = np.c_[-e[:, 1], e[:, 0]]; a = np.r_[nr[:1], nr]; b = np.r_[nr, nr[-1:]]
    m = (a + b) / np.maximum(1 + np.einsum('ij,ij->i', a, b), .3)[:, None]; f = np.asarray(prof, float)
    return grid(np.stack([np.concatenate([(p + m * o), np.full((len(p), 1), y)], 1)[:, [0, 2, 1]] for o, y in f]))

# ---------------------------------------------------------------- noise: value noise on a lattice, periodic in x when px is given
def _hash(ix, iy, seed):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + seed * 1274126177) & 0xffffffff; h = ((h ^ (h >> 13)) * 1103515245) & 0xffffffff; h = ((h ^ (h >> 16)) * 2246822519) & 0xffffffff
    return ((h ^ (h >> 15)) & 0xffffff) / float(0xffffff)
def vnoise(x, y, seed=0, px=None):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); ix, iy = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); fx, fy = x - ix, y - iy
    fx = fx * fx * fx * (fx * (fx * 6 - 15) + 10); fy = fy * fy * fy * (fy * (fy * 6 - 15) + 10); a, b = (ix, ix + 1) if px is None else (ix % px, (ix + 1) % px)
    n00, n10, n01, n11 = _hash(a, iy, seed), _hash(b, iy, seed), _hash(a, iy + 1, seed), _hash(b, iy + 1, seed)
    return (n00 * (1 - fx) + n10 * fx) * (1 - fy) + (n01 * (1 - fx) + n11 * fx) * fy
def fbm(x, y, seed=0, oct=4, px=None, gain=.5):
    s = a = 0.0; k = 1.0
    for o in range(oct): s = s + k * vnoise(x * 2 ** o, y * 2 ** o, seed + o * 17, None if px is None else px * 2 ** o); a += k; k *= gain
    return s / a
def ridge(n): return 1 - np.abs(2 * n - 1)
