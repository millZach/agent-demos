"""Shapes for the cabin, all numpy. A Part is points, quads, triangles, a uv per face corner and named numbers per point.
Walls: on(wall, a, b, h, turn) gives the matrix of a place on a wall: local x and y lie in the wall, local z points into the room.
  L left (a = y, b = z)   R right (a = y, b = z)   K back (a = x, b = z)   F front (a = x, b = z)   T top (a = y, b = x)   B bottom (a = y, b = x)"""
import bpy, math
import numpy as np

X0, X1, Y0, Y1, Z0, Z1, RC = -1.35, 1.45, -.36, 3.0, -1.15, 1.15, .27          # the room; RC = radius of its long rounded corners
TAU = 2 * math.pi


# ------------------------------------------------------------------ parts
class Part:
    def __init__(s, V, Q=None, T=None, UQ=None, UT=None, **at):
        s.V = np.asarray(V, float).reshape(-1, 3); s.Q = np.zeros((0, 4), int) if Q is None else np.asarray(Q, int); s.T = np.zeros((0, 3), int) if T is None else np.asarray(T, int)
        s.UQ = np.zeros((len(s.Q), 4, 2)) if UQ is None else np.asarray(UQ, float); s.UT = np.zeros((len(s.T), 3, 2)) if UT is None else np.asarray(UT, float); s.at = {k: np.broadcast_to(np.asarray(v, float), (len(s.V),)).copy() for k, v in at.items()}
    def move(s, M):
        M = np.asarray(M, float); V = s.V @ M[:3, :3].T + M[:3, 3]; o = Part(V, s.Q, s.T, s.UQ, s.UT); o.at = dict(s.at)
        if np.linalg.det(M[:3, :3]) < 0: o.Q = o.Q[:, ::-1]; o.UQ = o.UQ[:, ::-1]; o.T = o.T[:, ::-1]; o.UT = o.UT[:, ::-1]
        return o
    def put(s, **at):
        for k, v in at.items(): s.at[k] = np.broadcast_to(np.asarray(v, float), (len(s.V),)).copy()
        return s
    def flip(s): s.Q = s.Q[:, ::-1]; s.UQ = s.UQ[:, ::-1]; s.T = s.T[:, ::-1]; s.UT = s.UT[:, ::-1]; return s


def join(parts):
    parts = [p for p in parts if p is not None and len(p.V)]; n = np.cumsum([0] + [len(p.V) for p in parts]); keys = {k for p in parts for k in p.at}
    o = Part(np.concatenate([p.V for p in parts]), np.concatenate([p.Q + a for p, a in zip(parts, n)]), np.concatenate([p.T + a for p, a in zip(parts, n)]), np.concatenate([p.UQ for p in parts]), np.concatenate([p.UT for p in parts]))
    o.at = {k: np.concatenate([p.at.get(k, np.zeros(len(p.V))) for p in parts]) for k in keys}; return o


def mat4(x=(1, 0, 0), y=(0, 1, 0), z=(0, 0, 1), o=(0, 0, 0)):
    M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, o; return M
def move(x=0, y=0, z=0): return mat4(o=(x, y, z))
def turn(axis, deg):
    a = np.asarray(dict(x=(1, 0, 0), y=(0, 1, 0), z=(0, 0, 1)).get(axis, axis) if isinstance(axis, str) else axis, float); a = a / np.linalg.norm(a); t = math.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); M = np.eye(4); M[:3, :3] = np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K; return M
def size(x, y=None, z=None): M = np.eye(4); M[0, 0] = x; M[1, 1] = x if y is None else y; M[2, 2] = x if z is None else z; return M
def aim(o, z, up=(0, 0, 1)):
    """local z along `z`"""
    z = np.asarray(z, float); z = z / np.linalg.norm(z); x = np.cross(up, z); x = x / np.linalg.norm(x) if np.linalg.norm(x) > 1e-6 else np.array([1., 0, 0]); return mat4(x, np.cross(z, x), z, o)

WALL = dict(L=((0, 1, 0), (0, 0, 1), (1, 0, 0)), R=((0, -1, 0), (0, 0, 1), (-1, 0, 0)), K=((1, 0, 0), (0, 0, 1), (0, -1, 0)), F=((-1, 0, 0), (0, 0, 1), (0, 1, 0)), T=((0, 1, 0), (1, 0, 0), (0, 0, -1)), B=((0, 1, 0), (-1, 0, 0), (0, 0, 1)))
def on(w, a, b, h=0., deg=0.):
    o = dict(L=(X0, a, b), R=(X1, a, b), K=(a, Y1, b), F=(a, Y0, b), T=(b, a, Z1), B=(b, a, Z0))[w]; M = mat4(*WALL[w], o); return M @ turn("z", deg) @ move(0, 0, h)


# ------------------------------------------------------------------ surfaces
def grid(P, wrap=False, uv=None, **at):
    """P (n, m, 3): a sheet; wrap closes the second direction. uv (n, m, 2), default = index 0..1"""
    n, m = P.shape[:2]; i, j = np.meshgrid(np.arange(n - 1), np.arange(m if wrap else m - 1), indexing="ij"); i, j = i.ravel(), j.ravel(); j1 = (j + 1) % m; Q = np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + j1, i * m + j1], 1)
    if uv is None:
        U = lambda a, b: np.stack([a / (n - 1), b / (m if wrap else m - 1)], -1); UQ = np.stack([U(i, j), U(i + 1, j), U(i + 1, j + 1), U(i, j + 1)], 1)
    else: u = np.asarray(uv).reshape(-1, 2); UQ = u[Q]
    return Part(P.reshape(-1, 3), Q, UQ=UQ, **{k: np.asarray(v).ravel() if np.ndim(v) else v for k, v in at.items()})


def shell(P, th, **kw):
    """a sheet with thickness: P (n, m, 3), closed at its rim"""
    n, m = P.shape[:2]; N = normals(P); th = np.asarray(th)[..., None] if np.ndim(th) else th; a, b = grid(P + N * th / 2, **kw), grid(P - N * th / 2, **kw).flip(); k = n * m
    r = np.concatenate([np.arange(m - 1), np.arange(n - 1) * m + m - 1, (n - 1) * m + np.arange(m - 1, 0, -1), np.arange(n - 1, 0, -1) * m]); r1 = np.roll(r, -1); o = join([a, b]); Q = np.stack([r, r1, r1 + k, r + k], 1); u = np.asarray(kw["uv"]).reshape(-1, 2) if "uv" in kw else np.stack(np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing="ij"), -1).reshape(-1, 2)
    o.Q = np.concatenate([o.Q, Q]); o.UQ = np.concatenate([o.UQ, np.stack([u[r], u[r1], u[r1], u[r]], 1)]); return o


def normals(P, wrap=False):
    a = np.gradient(P, axis=0); b = (np.roll(P, -1, 1) - np.roll(P, 1, 1)) if wrap else np.gradient(P, axis=1); n = np.cross(a, b); return n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12)


def frames(P, up=None):
    """tangent and a normal that does not twist along a line of points"""
    P = np.asarray(P, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12; N = np.zeros_like(P); u = np.asarray(up if up is not None else (0, 0, 1), float); n = u - T[0] * (u @ T[0])
    if np.linalg.norm(n) < .1: u = np.array([1., .2, 0]); n = u - T[0] * (u @ T[0])
    N[0] = n / np.linalg.norm(n)
    for i in range(1, len(P)): n = N[i - 1] - T[i] * (N[i - 1] @ T[i]); N[i] = n / (np.linalg.norm(n) + 1e-12)
    return T, N


def tube(P, r, n=12, cap=True, up=None, flat=1., **at):
    P = np.asarray(P, float); T, N = frames(P, up); B = np.cross(T, N); a = np.arange(n) * TAU / n; r = np.broadcast_to(np.asarray(r, float), (len(P),)); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    V = P[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * N[:, None] + flat * np.sin(a)[None, :, None] * B[:, None]); o = grid(V, wrap=True); o.Q = o.Q[:, ::-1]; o.UQ = o.UQ[:, ::-1]; o.UQ = np.stack([o.UQ[..., 1], o.UQ[..., 0] * L[-1]], -1); o.put(t=np.repeat(L / L[-1], n), len=np.repeat(L, n), **at)
    if cap:
        for i, s in ((0, 1), (len(P) - 1, -1)):
            c = len(o.V); o.V = np.concatenate([o.V, [P[i] - T[i] * s * r[i] * .25]]); k = i * n + np.arange(n); k1 = i * n + (np.arange(n) + 1) % n; t = np.stack([np.full(n, c), k1, k], 1) if s > 0 else np.stack([np.full(n, c), k, k1], 1); o.T = np.concatenate([o.T, t]); o.UT = np.zeros((len(o.T), 3, 2))
            for q in o.at: o.at[q] = np.append(o.at[q], o.at[q][i * n])
    return o


def spline(C, n=40, closed=False):
    """Catmull-Rom through the points"""
    C = np.asarray(C, float); k = len(C); E = np.concatenate([[C[-1]], C, C[:2]]) if closed else np.concatenate([[2 * C[0] - C[1]], C, [2 * C[-1] - C[-2]]]); s = k if closed else k - 1; t = np.linspace(0, s, n, endpoint=not closed); i = np.minimum(t.astype(int), s - 1); f = (t - i)[:, None]; a, b, c, d = E[i], E[i + 1], E[i + 2], E[i + 3]
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)


def ribbon(P, N, w, th=.0016, k=5, **at):
    """a strap: P its middle line, N where its face looks. Rounded edges, thickness th"""
    P = np.asarray(P, float); N = np.broadcast_to(np.asarray(N, float), P.shape); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12; S = np.cross(N, T); S /= np.linalg.norm(S, axis=1, keepdims=True) + 1e-12; N = np.cross(T, S); w = np.broadcast_to(np.asarray(w, float), (len(P),))
    x = np.linspace(-1, 1, k); c = np.concatenate([np.stack([x, np.full(k, 1.)], 1), np.stack([-x, np.full(k, -1.)], 1)]); e = np.abs(c[:, 0]) > .99; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    y = np.where(e, .45, 1.) * c[:, 1]; V = P[:, None] + S[:, None] * (c[:, 0][None, :, None] * w[:, None, None] / 2) + N[:, None] * (y[None, :, None] * th / 2); o = grid(V, wrap=True); m = len(c); U = np.stack([np.broadcast_to(c[:, 0] * .5 + .5, (len(P), m)), np.broadcast_to(L[:, None], (len(P), m))], -1).reshape(-1, 2); o.UQ = U[o.Q]
    o.put(t=np.repeat(L / L[-1], m), side=np.tile(np.abs(c[:, 0]), len(P)), **at)
    for i, s in ((0, 1), (len(P) - 1, -1)):
        q = np.array([[i * m + a, i * m + a + 1, i * m + 2 * k - 2 - a, i * m + 2 * k - 1 - a] for a in range(k - 1)]); q = q if s < 0 else q[:, ::-1]; o.Q = np.concatenate([o.Q, q]); o.UQ = np.concatenate([o.UQ, U[q]])
    return o


def rbox(sx, sy, sz, r=.004, seg=3, div=(1, 1, 1), **at):
    """box with rounded edges, middle at 0. edge = 1 on the roundings"""
    h = np.array([sx, sy, sz]) / 2; r = min(r, h.min() * .98); A = []
    for a in range(3):
        o = r * np.tan(np.linspace(0, math.pi / 4, seg + 1)); A.append(np.concatenate([-h[a] + r - o[::-1], np.linspace(-h[a] + r, h[a] - r, div[a] + 1)[1:-1], h[a] - r + o]))
    V, Q, U = [], [], []; n = 0
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3; B, C = np.meshgrid(A[b], A[c], indexing="ij")
        for s in (1, -1):
            P = np.zeros((*B.shape, 3)); P[..., a] = s * h[a]; P[..., b] = B; P[..., c] = C; g = grid(P, uv=np.stack([B, C], -1)); g = g if s > 0 else g.flip(); V.append(g.V); Q.append(g.Q + n); U.append(g.UQ); n += len(g.V)
    V = np.concatenate(V); Q = np.concatenate(Q); _, i, inv = np.unique(np.round(V, 7), axis=0, return_index=True, return_inverse=True); V = V[i]; Q = inv.ravel()[Q]; inn = np.clip(V, -h + r, h - r); d = V - inn; l = np.linalg.norm(d, axis=1, keepdims=True); V = inn + d / np.maximum(l, 1e-12) * r
    e = np.clip((1 - np.abs(d).max(1) / np.maximum(l[:, 0], 1e-12)) / .29, 0, 1); return Part(V, Q, UQ=np.concatenate(U), edge=e, **at)


def lathe(prof, n=48, **at):
    """prof: rows (radius, z) or (radius, z, edge), turned round z. From bottom to top on the outside"""
    k = max(len(q) for q in prof); p = np.array([[*q, *[0.] * (k - len(q))] for q in prof], float); a = np.arange(n) * TAU / n; V = np.stack([p[:, 0, None] * np.cos(a), p[:, 0, None] * np.sin(a), np.broadcast_to(p[:, 1, None], (len(p), n))], -1); o = grid(V, wrap=True); o.Q = o.Q[:, ::-1]; o.UQ = o.UQ[:, ::-1]; o.put(**at)
    if p.shape[1] > 2: o.put(edge=np.repeat(p[:, 2], n))
    return o


def soften(p, k=3, r=.35):
    """rounds the corners of a line of points (n, 2): cut corners k times. Ends stay"""
    p = np.asarray(p, float)
    for _ in range(k):
        a, b = p[:-1] + (p[1:] - p[:-1]) * r, p[1:] - (p[1:] - p[:-1]) * r; q = np.stack([a, b], 1).reshape(-1, p.shape[1]); p = np.concatenate([p[:1], q[1:-1], p[-1:]])
    return p


def bolt(r=.005, h=.003, kind=0, n=14):
    """0 pan head with slot shadow, 1 hexagon"""
    if kind: o = lathe([(0, h), (r * .80, h), (r * .95, h * .8), (r, h * .55), (r, 0)][::-1], 6, edge=.5); return join([o, lathe([(r * 1.5, 0), (r * 1.5, h * .18), (r * .9, h * .2)], n)])
    return lathe([(r, 0), (r, h * .35), (r * .86, h * .75), (r * .5, h), (r * .2, h), (0, h * .55)], n, edge=.4)


def perimeter(n=240, off=0.):
    """the closed outline of the room seen along y, off > 0 = further into the room. Points (n, 2: x, z), inward normals, length"""
    r = RC; cx = (X1 - r, X0 + r, X0 + r, X1 - r); cz = (Z1 - r, Z1 - r, Z0 + r, Z0 + r); P, N = [], []; k = 12
    for q in range(4):
        a = np.linspace(q * math.pi / 2, (q + 1) * math.pi / 2, k + 1); P.append(np.stack([cx[q] + r * np.cos(a), cz[q] + r * np.sin(a)], 1)); N.append(-np.stack([np.cos(a), np.sin(a)], 1))
        e0, e1 = P[-1][-1], (lambda a: np.array([cx[(q + 1) % 4] + r * math.cos(a), cz[(q + 1) % 4] + r * math.sin(a)]))((q + 1) * math.pi / 2); m = 26; t = np.linspace(0, 1, m + 1)[1:-1, None]; P.append(e0 + (e1 - e0) * t); N.append(np.repeat(N[-1][-1:], m - 1, 0))
    P, N = np.concatenate(P), np.concatenate(N); return P + N * off, N


# ------------------------------------------------------------------ into Blender
COLL = []
def coll():
    if not COLL: c = bpy.data.collections.new("cabin"); bpy.context.scene.collection.children.link(c); COLL.append(c)
    return COLL[0]


def obj(name, part, mat, smooth=True, origin=None, sub=0):
    """makes the object. origin: for things that will be moved later, their middle"""
    p = join(part) if isinstance(part, (list, tuple)) else part; V = p.V - (0 if origin is None else np.asarray(origin)); me = bpy.data.meshes.new(name); nq, nt = len(p.Q), len(p.T); loops = np.concatenate([p.Q.ravel(), p.T.ravel()]).astype(np.int32); start = np.concatenate([np.arange(nq) * 4, nq * 4 + np.arange(nt) * 3]).astype(np.int32)
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel()); me.loops.add(len(loops)); me.loops.foreach_set("vertex_index", loops); me.polygons.add(nq + nt); me.polygons.foreach_set("loop_start", start)
    me.update(calc_edges=True); u = me.uv_layers.new(name="uv"); u.data.foreach_set("uv", np.concatenate([p.UQ.reshape(-1, 2), p.UT.reshape(-1, 2)]).astype(np.float32).ravel())
    for k, v in p.at.items(): me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", v.astype(np.float32))
    me.polygons.foreach_set("use_smooth", np.full(nq + nt, bool(smooth))); me.materials.append(mat); o = bpy.data.objects.new(name, me); coll().objects.link(o)
    if me.validate(verbose=False): print("repaired mesh", name)
    if origin is not None: o.location = origin
    if sub: m = o.modifiers.new("soft", "SUBSURF"); m.levels = 0; m.render_levels = sub
    return o


class Pile:
    """many parts, one object per material"""
    def __init__(s, name): s.name = name; s.d = {}
    def add(s, mat, *parts, M=None, **at):
        for p in parts:
            if M is not None: p = p.move(M)
            s.d.setdefault(mat, []).append(p.put(**at) if at else p)
    def done(s, **kw):
        out = [obj(f"{s.name}.{m.name}", v, m, **kw) for m, v in s.d.items()]; s.d = {}; return out
