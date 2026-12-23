"""Mesh kit for the props: numpy geometry with per-corner UVs, joined and painted (wear, dust, dirt) at the end."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
TAU = 2 * math.pi


def rng(s): return np.random.default_rng(s)


class G:
    """triangles/quads with uv per corner, material name per face, item number per vertex"""
    def __init__(s): s.V = np.zeros((0, 3)); s.L = np.zeros(0, int); s.S = np.zeros(0, int); s.UV = np.zeros((0, 2)); s.M = np.zeros(0, int); s.names = []; s.var = np.zeros(0); s.chip = np.zeros(0)

    def add(s, V, faces, uv, mat, chip=None):
        """faces: (m,k) index array, uv: (m,k,2)"""
        V = np.asarray(V, float).reshape(-1, 3); faces = np.asarray(faces, int); o = len(s.V)
        s.V = np.concatenate([s.V, V]); s.L = np.concatenate([s.L, faces.ravel() + o]); s.S = np.concatenate([s.S, np.full(len(faces), faces.shape[1])]); s.UV = np.concatenate([s.UV, np.asarray(uv, float).reshape(-1, 2)])
        s.var = np.concatenate([s.var, np.zeros(len(V))]); s.chip = np.concatenate([s.chip, np.zeros(len(V)) if chip is None else chip])
        if isinstance(mat, str): mat = [mat] * len(faces)
        idx = []
        for m in mat:
            if m not in s.names: s.names.append(m)
            idx.append(s.names.index(m))
        s.M = np.concatenate([s.M, np.array(idx, int)]); return s

    def join(s, *gs):
        for g in gs:
            if g is None: continue
            o = len(s.V); mp = []
            for m in g.names:
                if m not in s.names: s.names.append(m)
                mp.append(s.names.index(m))
            s.V = np.concatenate([s.V, g.V]); s.L = np.concatenate([s.L, g.L + o]); s.S = np.concatenate([s.S, g.S]); s.UV = np.concatenate([s.UV, g.UV]); s.var = np.concatenate([s.var, g.var]); s.chip = np.concatenate([s.chip, g.chip])
            s.M = np.concatenate([s.M, np.array(mp, int)[g.M] if len(g.M) else g.M])
        return s

    def copy(s): return G().join(s)

    def setvar(s, v): s.var[:] = v; return s

    def tf(s, loc=(0, 0, 0), rot=(0, 0, 0), sc=1.0):
        """rot in degrees, xyz order"""
        from mathutils import Euler
        R = np.array(Euler([math.radians(a) for a in rot], 'XYZ').to_matrix()); s.V = (s.V * np.asarray(sc)) @ R.T + np.asarray(loc, float); return s

    def rest(s, z=0.0): s.V[:, 2] += z - s.V[:, 2].min(); return s

    def warp(s, amp, freq=12, seed=0):
        """low, soft unevenness of a hand-made thing"""
        r = rng(seed); d = np.zeros_like(s.V)
        for k in range(5):
            w = r.normal(0, freq, 3); p = r.uniform(0, 6.28); a = r.normal(0, amp / 2.2, 3); d += np.sin(s.V @ w + p)[:, None] * a
        s.V = s.V + d; return s

    def lean(s, a, b=0): s.V[:, 0] += s.V[:, 2] * a; s.V[:, 1] += s.V[:, 2] * b; return s

    def split(s, pred):
        """take out the faces whose material name satisfies pred; returns (rest, taken)"""
        out = []
        st = np.concatenate([[0], np.cumsum(s.S)]); face_of = np.repeat(np.arange(len(s.S)), s.S)
        for want in (False, True):
            fm = np.array([pred(s.names[m]) == want for m in s.M], bool) if len(s.M) else np.zeros(0, bool); lm = fm[face_of]; g = G(); used, inv = np.unique(s.L[lm], return_inverse=True)
            g.V = s.V[used]; g.L = inv; g.S = s.S[fm]; g.UV = s.UV[lm]; g.var = s.var[used]; g.chip = s.chip[used]; m = s.M[fm]; ids = sorted(set(m)); g.names = [s.names[i] for i in ids]; g.M = np.array([ids.index(i) for i in m], int); out.append(g)
        return out


# ---------- shapes
def fillet(pts, n=4):
    """[(r, z, fillet radius)] -> polyline with rounded corners. Radius 0 keeps the point sharp-ish"""
    pts = [p for i, p in enumerate(pts) if i == 0 or abs(p[0] - pts[i - 1][0]) + abs(p[1] - pts[i - 1][1]) > 1e-9]
    P = [np.array(p[:2], float) for p in pts]; R = [p[2] if len(p) > 2 else 0 for p in pts]; out = []
    for i, p in enumerate(P):
        if i in (0, len(P) - 1) or R[i] <= 0: out.append(p); continue
        a, b = P[i - 1] - p, P[i + 1] - p; la, lb = np.linalg.norm(a), np.linalg.norm(b); a, b = a / la, b / lb; ang = math.acos(np.clip(a @ b, -1, 1))
        if ang > 3.10: out.append(p); continue
        t = min(R[i] / math.tan(ang / 2), la * .49, lb * .49); A, B = p + a * t, p + b * t
        m = max(n, int((math.pi - ang) / .15)) if t > .7 or t < .0007 * 0 else n
        for k in range(m + 1): u = k / m; out.append((1 - u) ** 2 * A + 2 * u * (1 - u) * p + u * u * B)
    return np.array(out)


def soft(p, n=26):
    """smooth run of profile points for fillet lists"""
    return [(float(a), float(b)) for a, b in spline([q[:2] for q in p], n)]


def dense(P, step):
    """subdivide long runs of a polyline"""
    out = [P[0]]
    for a, b in zip(P, P[1:]):
        k = max(1, int(np.linalg.norm(b - a) / step))
        for i in range(1, k + 1): out.append(a + (b - a) * i / k)
    return np.array(out)


def grid(P, UV, mat, close=False, chip=None):
    """P (m rows, n cols, 3). close joins the last column to the first; UV then has n+1 columns. outward = d(col) x d(row)"""
    m, n = P.shape[:2]; idx = np.arange(m * n).reshape(m, n); nc = n if close else n - 1; j = np.arange(nc); j2 = (j + 1) % n
    i = np.arange(m - 1)[:, None]; F = np.stack([idx[i, j], idx[i, j2], idx[i + 1, j2], idx[i + 1, j]], -1).reshape(-1, 4)
    U = np.stack([UV[i, j], UV[i, j + 1], UV[i + 1, j + 1], UV[i + 1, j]], 2).reshape(-1, 4, 2)
    if not isinstance(mat, str): mat = [mat[k] for k in range(m - 1) for _ in range(nc)]
    return G().add(P.reshape(-1, 3), F, U, mat, None if chip is None else chip.ravel())


def lathe(pts, seg=48, mat='x', unit=.001, uv='metric', n=4, step=None, v0=None, v1=None, shape=None):
    """turn a profile listed from the bottom centre, up the outside, over the rim and down the inside.
    mat: name, or a function (row midpoint r, z, k) -> name. uv 'metric' metres, 'unit' u 0..1 and v by height between v0 and v1, 'planar' disc"""
    p = fillet(pts, n) * unit
    if step: p = dense(p, step)
    keep = [0] + [i for i in range(1, len(p)) if np.linalg.norm(p[i] - p[i - 1]) > 1e-7]; p = p[keep]
    r, z = p[:, 0], p[:, 1]; th = np.arange(seg) / seg * TAU; c = np.stack([-np.sin(th), np.cos(th)], -1)
    if shape is not None: c = c * shape(th)[:, None]
    P = np.concatenate([r[:, None, None] * c[None], np.broadcast_to(z[:, None, None], (len(p), seg, 1))], -1)
    arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); u = np.arange(seg + 1) / seg
    if uv == 'metric': rm = r.max(); UV = np.stack(np.broadcast_arrays(u[None] * TAU * rm, arc[:, None]), -1)
    elif uv == 'unit': UV = np.stack(np.broadcast_arrays(u[None], ((z - v0) / (v1 - v0))[:, None]), -1)
    elif uv == 'arc': UV = np.stack(np.broadcast_arrays(u[None], ((arc - v0) / v1)[:, None]), -1)
    else: q = r[:, None] / v1; tt = u[None] * TAU; UV = np.stack([.5 - np.sin(tt) * q * .5, .5 + np.cos(tt) * q * .5], -1)
    if not isinstance(mat, str): mat = [mat((r[k] + r[k + 1]) / 2, (z[k] + z[k + 1]) / 2, k) for k in range(len(p) - 1)]
    g = grid(P, UV, mat, True)
    return poles(g)


def poles(g):
    """weld the zero-radius rings: quads that collapse become triangles"""
    k = np.round(g.V, 7); _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); L = first[inv][g.L]
    out = G(); F = L.reshape(-1, 4); U = g.UV.reshape(-1, 4, 2); q = []; tr = []; tu = []; tm = []; good = np.ones(len(F), bool)
    d01 = F[:, 0] == F[:, 1]; d23 = F[:, 2] == F[:, 3]
    qf = ~(d01 | d23); names = np.array(g.names); mats = names[g.M]
    out.add(g.V, F[qf], U[qf], list(mats[qf])); o = 0
    a = d01 & ~d23; b = d23 & ~d01
    for sel, ks in ((a, [0, 2, 3]), (b, [0, 1, 2])):
        if sel.any(): h = G(); h.add(np.zeros((0, 3)), F[sel][:, ks], U[sel][:, ks], list(mats[sel])); mp = [out.names.index(x) if x in out.names else (out.names.append(x) or len(out.names) - 1) for x in h.names]; out.L = np.concatenate([out.L, h.L]); out.S = np.concatenate([out.S, h.S]); out.UV = np.concatenate([out.UV, h.UV]); out.M = np.concatenate([out.M, np.array(mp)[h.M]])
    out.chip = g.chip.copy(); return clean(out)


def clean(g):
    used, inv = np.unique(g.L, return_inverse=True); g.V = g.V[used]; g.var = g.var[used]; g.chip = g.chip[used]; g.L = inv.ravel(); return g


def frames(path, up=None):
    P = np.asarray(path, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    if up is not None: B = np.broadcast_to(np.asarray(up, float), P.shape).copy(); N = np.cross(B, T); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12; B = np.cross(T, N); return P, T, N, B
    a = np.array([0, 0, 1.]) if abs(T[0][2]) < .9 else np.array([1., 0, 0]); n = np.cross(a, T[0]); n /= np.linalg.norm(n); N = [n]
    for i in range(1, len(P)): n = N[-1] - (N[-1] @ T[i]) * T[i]; N.append(n / (np.linalg.norm(n) + 1e-12))
    N = np.array(N); return P, T, N, np.cross(T, N)


def tube(path, r, seg=8, mat='x', up=None, flat=1.0, caps=True, closed=False, round_ends=False):
    """r: scalar or per point; flat: ratio of thickness (along N) to width (along B)"""
    P, T, N, B = frames(path, up); n = len(P); r = np.broadcast_to(np.asarray(r, float), (n,)).copy()
    if closed: T = np.roll(P, -1, 0) - np.roll(P, 1, 0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    if closed and up is not None: B = np.broadcast_to(np.asarray(up, float), P.shape); N = np.cross(B, T); N /= np.linalg.norm(N, axis=1, keepdims=True)
    if round_ends:
        ext = []
        for e, s in ((0, -1), (-1, 1)): ext.append([(P[e] + T[e] * s * r[e] * k, r[e] * math.sqrt(max(0, 1 - k * k)) + 1e-6, N[e], B[e]) for k in (.5, .87, 1.0)])
        a = ext[0][::-1]; b = ext[1]; P = np.concatenate([[q[0] for q in a], P, [q[0] for q in b]]); r = np.concatenate([[q[1] for q in a], r, [q[1] for q in b]]); N = np.concatenate([[q[2] for q in a], N, [q[2] for q in b]]); B = np.concatenate([[q[3] for q in a], B, [q[3] for q in b]]); n = len(P)
    th = np.arange(seg) / seg * TAU; X = P[:, None] + r[:, None, None] * (np.cos(th)[None, :, None] * N[:, None] * flat + np.sin(th)[None, :, None] * B[:, None])
    arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); UV = np.stack(np.broadcast_arrays(np.arange(seg + 1)[None] / seg * TAU * r.max(), arc[:, None]), -1)
    if closed: X = np.concatenate([X, X[:1]]); UV = np.concatenate([UV, UV[-1:] + [0, .001]])
    g = grid(X, UV, mat, True)
    if closed: return g
    if caps:
        for e, row in ((0, 0), (1, n - 1)):
            ids = np.arange(seg) + row * seg; ids = ids[::-1] if e == 0 else ids; c = G().add(X[row], [np.arange(seg)[::-1] if e == 0 else np.arange(seg)], np.zeros((1, seg, 2)) + .01 * np.stack([np.cos(th), np.sin(th)], -1)[None] * r[row] * 100, mat); g.join(c)
    return g


def bez(*p, n=16):
    p = np.array(p, float); t = np.linspace(0, 1, n)[:, None]; k = len(p) - 1; return sum(math.comb(k, i) * t ** i * (1 - t) ** (k - i) * p[i] for i in range(k + 1))


def spline(p, n=40):
    """smooth curve through the points"""
    p = np.array(p, float); q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]); out = []; m = len(p) - 1
    for u in np.linspace(0, m, n):
        i = min(int(u), m - 1); t = u - i; a, b, c, d = q[i:i + 4]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)


def ring(R, r, mat, seg=48, s=8, z=0, flat=1.0, ry=None):
    th = np.arange(seg) / seg * TAU; ry = R if ry is None else ry; return tube(np.stack([R * np.cos(th), ry * np.sin(th), 0 * th + z], -1), r, s, mat, up=(0, 0, 1), closed=True, flat=flat)


def handle(p0, p1, out, w, t, mat, n=22, seg=12, drop=.3, flare=.6, thumb=0):
    """a pulled handle in the XZ plane from p0 (top) to p1 (bottom), reaching `out` beyond them"""
    x0, z0 = p0; x1, z1 = p1; h = z0 - z1; m = max(x0, x1) + out
    P = spline([(x0, 0, z0), (x0 + (m - x0) * .55, 0, z0 + h * .07), (m, 0, z0 - h * drop), (x1 + (m - x1) * .72, 0, z1 + h * .22), (x1, 0, z1)], n); u = np.linspace(0, 1, n); f = 1 + flare * (np.exp(-u / .07) + np.exp(-(1 - u) / .07)) - .12 * np.sin(u * math.pi)
    return tube(P, w / 2 * f, seg, mat, up=(0, 1, 0), flat=t / w)


_boxes = {}
def box(size, b=.0015, mat='wood', loc=(0, 0, 0), rot=(0, 0, 0), grain=0, sub=1, seg=2, uvo=None):
    """bevelled board; grain = axis the wood grain runs along"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    b = min(b, min(size) * .45); bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=b, segments=seg, profile=.5, affect='EDGES')
    if sub > 1:
        ax = int(np.argmax(size))
        for k in range(1, sub): co = [0, 0, 0]; co[ax] = size[ax] * (k / sub - .5); no = [0, 0, 0]; no[ax] = 1; bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
    bm.verts.ensure_lookup_table(); bm.normal_update(); V = np.array([v.co[:] for v in bm.verts]); g = G(); g.V = V; g.var = np.zeros(len(V)); g.chip = np.zeros(len(V)); g.names = [mat]; L = []; S = []; UV = []
    o = uvo if uvo is not None else (abs(hash((round(loc[0], 4), round(loc[2], 4), round(size[0], 4)))) % 1000 / 1000, abs(hash((round(loc[1], 4), round(size[1], 4)))) % 997 / 997); ot = [a for a in (0, 1, 2) if a != grain]
    for f in bm.faces:
        n = [abs(c) for c in f.normal]; S.append(len(f.verts)); d = max(range(3), key=lambda a: n[a])
        cross = [a for a in ot if a != d] if d != grain else ot
        for v in f.verts:
            L.append(v.index); c = v.co
            UV.append((c[cross[0]] + o[0], c[grain] + o[1]) if d != grain else (c[ot[0]] + o[0], c[ot[1]] * .15 + o[1]))
    bm.free(); g.L = np.array(L); g.S = np.array(S); g.UV = np.array(UV); g.M = np.zeros(len(S), int); return g.tf(loc, rot)


def outline(w, d, r, n=10, p=None):
    """rounded rectangle (or superellipse when p is given) as points and outward normals, starting at the back middle, going the lathe's way round"""
    if p:
        t = np.arange(n * 8) / (n * 8) * TAU; x = -np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / p) * w / 2; y = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / p) * d / 2; P = np.stack([x, y], -1)
    else:
        P = []
        for cx, cy, a0 in ((-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180), (w / 2 - r, -d / 2 + r, 270), (w / 2 - r, d / 2 - r, 0)):
            for k in range(n + 1): a = math.radians(a0 + 90 * k / n); P.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        P = np.array(P); Q = []
        for a, b in zip(P, np.roll(P, -1, 0)):  # split the long sides
            k = max(1, int(np.linalg.norm(b - a) / (max(w, d) / 8)))
            for i in range(k): Q.append(a + (b - a) * i / k)
        P = np.array(Q); i = int(np.argmin(np.abs(P[:, 0]) + (P[:, 1] < 0) * 9)); P = np.roll(P, -i, 0)
    T = np.roll(P, -1, 0) - np.roll(P, 1, 0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12; return P, np.stack([T[:, 1], -T[:, 0]], -1)


def loft(ol, prof, mat, n=4, uv='metric', v0=0, v1=1, unit=.001):
    """like lathe for any outline: prof [(inset from the outline, z, fillet)] ; inset 1e9 = close to the middle"""
    P, N = ol; q = fillet([(min(a[0], 900), *a[1:]) for a in prof], n); rows = []
    for ins, z in q:
        if ins > 500: rows.append(np.concatenate([P * 0 + P.mean(0), np.full((len(P), 1), z * unit)], 1)); continue
        rows.append(np.concatenate([P - N * ins * unit, np.full((len(P), 1), z * unit)], 1))
    X = np.array(rows); per = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(P, -1, 0) - P, axis=1))]); arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=2).mean(1))])
    if uv == 'metric': UV = np.stack(np.broadcast_arrays(per[None], arc[:, None]), -1)
    else: UV = np.stack(np.broadcast_arrays(per[None] / per[-1], ((q[:, 1] * unit - v0) / (v1 - v0))[:, None]), -1)
    if not isinstance(mat, str): mat = [mat((q[k, 0] + q[k + 1, 0]) / 2, (q[k, 1] + q[k + 1, 1]) / 2, k) for k in range(len(q) - 1)]
    return poles(grid(X, UV, mat, True))


def sphere(r, mat, loc=(0, 0, 0), seg=24, sc=(1, 1, 1), uv='unit'):
    a = np.linspace(-90, 90, seg // 2 + 1); g = lathe([(r * 1000 * math.cos(math.radians(t)) if abs(t) < 90 else 0, r * 1000 * math.sin(math.radians(t))) for t in a], seg, mat, uv='arc', v0=0, v1=math.pi * r); return g.tf(loc, sc=sc)


def ico(r, sub, mat):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r); V = np.array([v.co[:] for v in bm.verts]); F = np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free(); return G().add(V, F, np.zeros((len(F), 3, 2)), mat)


def plate_poly(pts, th, b, mat, n=2):
    """flat cut-out in the XZ plane, thickness along Y, bevelled"""
    bm = bmesh.new(); vs = [bm.verts.new((x, -th / 2, z)) for x, z in pts]; f = bm.faces.new(vs); r = bmesh.ops.extrude_face_region(bm, geom=[f]);
    for v in [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]: v.co.y += th
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); ed = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .9 and abs(e.verts[0].co.y - e.verts[1].co.y) < 1e-6]
    bmesh.ops.bevel(bm, geom=ed, offset=b, segments=n, profile=.5, affect='EDGES'); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); g = G(); bm.verts.index_update()
    V = [v.co[:] for v in bm.verts]
    for k in (3, 4):
        F = [[v.index for v in f.verts] for f in bm.faces if len(f.verts) == k]
        if F:
            co = np.array(V); h = G().add(V, F, co[np.array(F)][:, :, [0, 2]], mat); g.join(h)
    bm.free(); return clean(g)


def cloth(rr, z, tie, rt, skirt, seed=0, mat='cloth', folds=15, seg=96, square=False, clear=None):
    """cloth over a jar mouth (radius rr, height z), tied `tie` below the top at radius rt, with a ruffled skirt"""
    r = rng(seed); rows = [];  th = np.arange(seg) / seg * TAU; ph = r.uniform(0, 6.28, 4); am = r.uniform(.6, 1.2, 4)
    fold = (am[0] * np.sin(folds * th + ph[0] + .8 * np.sin(2 * th + ph[1])) + .5 * am[1] * np.sin((folds - 4) * th + ph[2]) + .25 * np.sin(2 * folds * th + ph[3])) / 1.4; low = np.sin(3 * th + ph[1]) * .5 + np.sin(2 * th + ph[3]) * .5
    prof = [(0, -.0012, 0), (.35, -.001, .1), (.7, -.0004, .2), (.9, .0004, .3), (1.0, -.0004, .4), (1.03, -.003, .5)]
    for q, dz, f in prof: rows.append((rr * q + 0 * th, z + dz + .0012 * low * q + .0005 * fold * f, q * rr + 0 * th))
    L = rr
    for q in (.3, .55, .75, .88, .96, 1.0): R = rr * 1.03 + (rt - rr * 1.03) * q ** 3.2; rows.append((R + fold * .0014 * (.4 + q * .4), z - .003 - (tie - .003) * q + 0 * th, L + (tie) * q + 0 * th))
    L += tie; sk = skirt * (1 + .18 * low + (.25 * np.cos(4 * th) if square else 0))
    for q in (.10, .25, .45, .7, 1.0):
        dz = sk * q * (.86 - .2 * low * q); rad = rt + (.35 + .30 * low) * sk * q ** .8 * .75 + fold * .0052 * q ** .7
        if clear: t = np.clip(dz / clear[1], 0, 1); rad = np.maximum(rad, rt + (clear[0] - rt) * t ** .75 + .0012 + (1 + fold) * .0016 * q)
        rows.append((rad, z - tie - dz, L + sk * q))
    P = np.array([np.stack([-np.sin(th) * a, np.cos(th) * a, b], -1) for a, b, c in rows]); C = np.array([c for a, b, c in rows]); C = np.concatenate([C, C[:, :1]], 1); t2 = np.arange(seg + 1) / seg * TAU; UV = np.stack([-np.sin(t2)[None] * C, np.cos(t2)[None] * C], -1)
    P[0] = P[0].mean(0); g = grid(P, UV, mat, True); g = poles(g); g.V[:, 0] += 0; k = r.uniform(0, 360); g.tf(rot=(0, 0, k)); g.UV += r.uniform(0, 5, 2)
    s = G()
    for i in range(2): t3 = np.arange(40) / 40 * TAU; s.join(tube(np.stack([(rt + .0022) * np.cos(t3), (rt + .0022) * np.sin(t3), z - tie + .0006 + .0016 * (i - .5) + .0007 * np.sin(t3 * 2 + i)], -1), .0010, 6, 'string', closed=True, up=(0, 0, 1)))
    a = r.uniform(-2.2, -.9); c, d = math.cos(a), math.sin(a); X = lambda u, v, w: ((rt + .003 + v) * c - u * d, (rt + .003 + v) * d + u * c, z - tie + w)
    for sg in (-1, 1):
        s.join(tube(spline([X(0, .001, 0), X(sg * .007, .006, .004), X(sg * .014, .007, -.001), X(sg * .009, .008, -.006), X(0, .003, 0)], 16), .0009, 5, 'string')); e = r.uniform(.018, .035); s.join(tube(spline([X(0, .002, 0), X(sg * .004, .008, -.006), X(sg * (.006 + e * .2), .010, -e)], 10), .0009, 5, 'string'))
    s.join(sphere(.0022, 'string', X(0, .002, 0), 8)); return g.join(s)


# ---------- paint and make objects
def normals(g):
    st = np.concatenate([[0], np.cumsum(g.S)[:-1]]); a, b, c = g.V[g.L[st]], g.V[g.L[st + 1]], g.V[g.L[st + 2]]; n = np.cross(b - a, c - a); d = g.S == 4
    if d.any(): e = g.V[g.L[st[d] + 3]]; n[d] += np.cross(c[d] - a[d], e - a[d])
    N = np.zeros_like(g.V)
    for k in range(3): N[:, k] = np.bincount(g.L, np.repeat(n[:, k], g.S), len(g.V))
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-15)


def edges(g):
    st = np.concatenate([[0], np.cumsum(g.S)]); nx = np.arange(len(g.L)) + 1; nx[st[1:] - 1] = st[:-1]; e = np.stack([g.L, g.L[nx]], 1); e.sort(1); return np.unique(e, axis=0)


def paint(g, bvh, floor, reach, rays=10):
    """per vertex: R rubbed edges, G dust, B dirt in corners, A item number"""
    N = normals(g); E = edges(g); d = g.V[E[:, 0]] - g.V[E[:, 1]]; l = np.linalg.norm(d, axis=1) + 1e-9; n = len(g.V); cnt = np.bincount(E.ravel(), minlength=n) + 1e-9
    k = (np.bincount(E[:, 0], (N[E[:, 0]] * d).sum(1) / l, n) + np.bincount(E[:, 1], -(N[E[:, 1]] * d).sum(1) / l, n)) / cnt; convex = np.clip((k - .06) / .3, 0, 1)
    r = rng(1); u = r.random((rays, 2)); z = np.sqrt(1 - u[:, 0] * .96); s = np.sqrt(1 - z * z); D = np.stack([s * np.cos(TAU * u[:, 1] + 1), s * np.sin(TAU * u[:, 1] + 1), z], 1)
    a = np.where(np.abs(N[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); T = np.cross(a, N); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12; B = np.cross(N, T); occ = np.zeros(n); up = np.zeros(n); O = g.V + N * 6e-4
    rc = bvh.ray_cast; upd = [Vector((.12, .05, 1)).normalized(), Vector((-.5, -.3, 1)).normalized(), Vector((.35, -.5, 1)).normalized()]
    for i in range(n):
        o = Vector(O[i]); W = D[:, 0:1] * T[i] + D[:, 1:2] * B[i] + D[:, 2:3] * N[i]; h = 0.
        for w in W:
            q = rc(o, Vector(w), reach)[3]
            if floor and w[2] < -1e-3: t = (o.z - floor[0]) / -w[2]; q = t if q is None or t < q else q
            if q is not None and q < reach: h += 1 - max(q, 0) / reach
        occ[i] = h / rays
        if N[i][2] > .1: up[i] = sum(rc(o, v, .5)[3] is None for v in upd) / 3
    dust = np.clip((N[:, 2] - .25) / .6, 0, 1) * up
    for _ in range(2):
        for f in (occ, dust): m = (np.bincount(E[:, 0], f[E[:, 1]], n) + np.bincount(E[:, 1], f[E[:, 0]], n)) / cnt; f[:] = .5 * f + .5 * m
    return np.stack([np.maximum(convex * (1 - occ), g.chip), dust, np.clip(occ, 0, 1), g.var], 1).astype(np.float32)


def mesh(name, g, mats, col, sharp=64):
    me = bpy.data.meshes.new(name); nf = len(g.S); me.vertices.add(len(g.V)); me.vertices.foreach_set('co', g.V.astype(np.float32).ravel()); me.loops.add(len(g.L)); me.loops.foreach_set('vertex_index', g.L.astype(np.int32))
    me.polygons.add(nf); me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(g.S)[:-1]]).astype(np.int32)); me.polygons.foreach_set('material_index', g.M.astype(np.int32)); me.update(calc_edges=True)
    uv = me.uv_layers.new(name='uv'); uv.data.foreach_set('uv', g.UV.astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', np.ones(nf, bool))
    a = me.color_attributes.new('prp', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', col.ravel())
    for m in g.names: me.materials.append(mats(m))
    if me.validate(): print('  repaired', name)
    me.set_sharp_from_angle(angle=math.radians(sharp)); soft_ = [i for i, m in enumerate(g.names) if m in ('cloth', 'gingham', 'gingham_red', 'sacking', 'feather')]
    if soft_ and 'sharp_edge' in me.attributes:
        le = np.zeros(len(me.loops), int); me.loops.foreach_get('edge_index', le); at = me.attributes['sharp_edge'].data; sh = np.zeros(len(me.edges), bool); at.foreach_get('value', sh); sh[le[np.isin(np.repeat(g.M, g.S), soft_)]] = False; at.foreach_set('value', sh)
    me.update(); return me
