"""helpers for the workshop: noise, bulk geometry with grain direction and colour, gears, geometry nodes, baked keys. One real metre = .1"""
import sys; sys.path.insert(0, "/root/work/christmas/common")
from kit import *
RG = .7835; ZF = -.28; GA = (.0, .225); RW = .645; ON = 29.2      # inside of the glass, floor, two galleries, wall, second of the light
rng = np.random.default_rng(7)
def S(a, b, x): u = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
def _h(i, j, k):
    n = (i.astype(np.int64) * 374761393 + j.astype(np.int64) * 668265263 + k.astype(np.int64) * 1440662683) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; return ((n ^ (n >> 16)) & 0xffffff) / 0xffffff * 2 - 1
def vn(P, f=1.0, seed=0, octv=1, gain=.5):
    P = np.asarray(P, float); P = P if P.shape[-1] == 3 else np.concatenate([P, np.zeros(P.shape[:-1] + (1,))], -1); o = 0; a = 1; t = 0
    for q in range(octv):
        X = P * f + np.array([13.7, 7.1, 3.3]) * (seed + q * 5 + 1); i = np.floor(X); u = X - i; w = u * u * u * (u * (u * 6 - 15) + 10); i = i.astype(np.int64); r = 0
        for c in range(8):
            d = [(c >> b) & 1 for b in range(3)]; g = 1
            for b in range(3): g = g * (w[..., b] if d[b] else 1 - w[..., b])
            r = r + g * _h(i[..., 0] + d[0], i[..., 1] + d[1], i[..., 2] + d[2])
        o = o + a * r; t += a; a *= gain; f *= 2.03
    return o / t
def Rz(a): a = np.asarray(a, float); c, s, o, l = np.cos(a), np.sin(a), 0 * a, 0 * a + 1; return np.stack([np.stack([c, -s, o], -1), np.stack([s, c, o], -1), np.stack([o, o, l], -1)], -2)
def Ry(a): a = np.asarray(a, float); c, s, o, l = np.cos(a), np.sin(a), 0 * a, 0 * a + 1; return np.stack([np.stack([c, o, s], -1), np.stack([o, l, o], -1), np.stack([-s, o, c], -1)], -2)
def Rx(a): a = np.asarray(a, float); c, s, o, l = np.cos(a), np.sin(a), 0 * a, 0 * a + 1; return np.stack([np.stack([l, o, o], -1), np.stack([o, c, -s], -1), np.stack([o, s, c], -1)], -2)
def _bev():
    idx = lambda c, k: (c[0] * 4 + c[1] * 2 + c[2]) * 3 + k; co = np.zeros((24, 3)); wh = np.zeros((24, 3))
    for a in range(2):
        for b in range(2):
            for c in range(2):
                for k in range(3): s = np.array([a, b, c]) * 2 - 1; co[idx((a, b, c), k)] = s * .5; w = -s.astype(float); w[k] = 0; wh[idx((a, b, c), k)] = w
    F = []; T = []
    for k in range(3):
        u, v = [q for q in range(3) if q != k]
        for s in range(2):
            f = []
            for uu, vv in ((0, 0), (1, 0), (1, 1), (0, 1)): c = [0, 0, 0]; c[k] = s; c[u] = uu; c[v] = vv; f.append(idx(c, k))
            F.append(f)
        for su in range(2):
            for sv in range(2):
                c0 = [0, 0, 0]; c0[u] = su; c0[v] = sv; c1 = list(c0); c1[k] = 1; F.append([idx(c0, u), idx(c1, u), idx(c1, v), idx(c0, v)])
    for a in range(2):
        for b in range(2):
            for c in range(2): T.append([idx((a, b, c), k) for k in range(3)])
    X = co + wh * .1; fix = lambda f: f if np.cross(X[f[1]] - X[f[0]], X[f[2]] - X[f[0]]) @ X[f].mean(0) > 0 else f[::-1]
    return co, wh, np.array([fix(f) for f in F]), np.array([fix(f) for f in T])
BC, BW, BF, BT = _bev()
class G:
    """collects geometry, several materials (by name), one object. Every piece knows its own length direction (loc), tone and colour"""
    def __init__(s, seed=1): s.V, s.F4, s.F3, s.M4, s.M3, s.A, s.C, s.L, s.S4, s.S3, s.E4, s.E3, s.n = [], [], [], [], [], [], [], [], [], [], [], [], 0; s.names = []; s.c = (.5, .5, .5); s.r = np.random.default_rng(seed)
    def mi(s, m):
        if m not in s.names: s.names.append(m)
        return s.names.index(m)
    def _t(s, a, n): return s.r.random(n) if a is None else np.broadcast_to(np.asarray(a, float), (n,))
    def add(s, V, F, m, smooth=True, a=None, loc=None, c=None):
        V = np.asarray(V, float); F = np.asarray(F, int); q = F.shape[1] == 4; s.V.append(V); s.A.append(np.full(len(V), s.r.random()) if a is None else np.broadcast_to(np.asarray(a, float), (len(V),))); s.L.append((V if loc is None else loc) + s.r.random(3) * 7); s.C.append(np.broadcast_to(np.asarray(s.c if c is None else c, float), (len(V), 3)))
        (s.F4 if q else s.F3).append(F + s.n); (s.M4 if q else s.M3).append(np.full(len(F), s.mi(m))); (s.S4 if q else s.S3).append(np.full(len(F), smooth)); (s.E4 if q else s.E3).append(np.zeros(len(F))); s.n += len(V)
    def boxes(s, C, D, R=None, b=.0012, m="oak", a=None, c=None):
        C = np.atleast_2d(np.asarray(C, float)); n = len(C); D = np.broadcast_to(np.asarray(D, float), (n, 3)); b = np.minimum(np.broadcast_to(np.asarray(b, float), (n,)), D.min(1) * .42); X = BC[None] * D[:, None] + BW[None] * b[:, None, None]
        o = np.argsort(-D, 1, kind="stable"); s.L.append((np.take_along_axis(X, np.broadcast_to(o[:, None], X.shape), 2) + s.r.random((n, 1, 3)) * 7).reshape(-1, 3))
        if R is not None: X = np.einsum("nij,nkj->nki", np.broadcast_to(R, (n, 3, 3)), X)
        V = (X + C[:, None]).reshape(-1, 3); o = np.arange(n)[:, None, None] * 24; k = s.n; s.V.append(V); s.A.append(np.repeat(s._t(a, n), 24)); s.C.append(np.repeat(np.broadcast_to(np.asarray(s.c if c is None else c, float), (n, 3)), 24, 0)); i = s.mi(m)
        s.F4.append((BF[None] + o).reshape(-1, 4) + k); s.F3.append((BT[None] + o).reshape(-1, 3) + k); s.M4.append(np.full(n * len(BF), i)); s.M3.append(np.full(n * len(BT), i)); e = np.ones(len(BF)); e[[0, 1, 6, 7, 12, 13]] = 0; s.E4.append(np.tile(e, n)); s.E3.append(np.ones(n * len(BT))); s.S4.append(np.zeros(n * len(BF), bool)); s.S3.append(np.zeros(n * len(BT), bool)); s.n += len(V)
    def box(s, c, d, m="oak", R=None, b=.0012, a=None, col=None): s.boxes([c], [d], None if R is None else np.asarray(R)[None], b, m, a, col)
    def beam(s, p, q, w, h, m="oak", b=.0012, a=None, up=(0, 0, 1.0), ext=0.0):
        """square timber from p to q; many at once if p and q are lists"""
        p = np.atleast_2d(np.asarray(p, float)); q = np.atleast_2d(np.asarray(q, float)); d = q - p; L = np.linalg.norm(d, axis=1); x = d / L[:, None]; u = np.broadcast_to(np.asarray(up, float), x.shape); u = np.where(np.abs((x * u).sum(1, keepdims=True)) > .97, [[0, 1.0, .01]], u); y = np.cross(u, x); y /= np.linalg.norm(y, axis=1)[:, None]; z = np.cross(x, y)
        s.boxes((p + q) / 2, np.stack([L + ext, np.broadcast_to(w, L.shape), np.broadcast_to(h, L.shape)], 1), np.stack([x, y, z], 2), b, m, a)
    def lathe(s, prof, o=(0, 0, 0), ax="z", m="brass", seg=24, R=None, smooth=True, a=None, wob=None, c=None):
        """prof: (radius, position along the axis)"""
        p = np.asarray(prof, float); t = np.linspace(0, 2 * np.pi, seg, endpoint=False); r = np.maximum(p[:, :1], 1e-5); r = r if wob is None else r * wob(t)[None]; X = np.stack([r * np.cos(t), r * np.sin(t), np.broadcast_to(p[:, 1:2], (len(p), seg))], -1).reshape(-1, 3); loc = X[:, [2, 0, 1]]
        X = X[:, [2, 0, 1]] if ax == "x" else X[:, [1, 2, 0]] if ax == "y" else X; X = X if R is None else X @ np.asarray(R).T
        i, j = np.meshgrid(np.arange(len(p) - 1), np.arange(seg), indexing="ij"); x = i * seg + j; y = i * seg + (j + 1) % seg; F = np.stack([x, y, y + seg, x + seg], -1).reshape(-1, 4)
        if p[-1, 1] < p[0, 1]: F = F[:, ::-1]
        s.add(X + np.asarray(o, float), F, m, smooth, a, loc, c)
    def rod(s, p, q, r, m="brass", seg=10, a=None, r2=None):
        p = np.asarray(p, float); q = np.asarray(q, float); L = np.linalg.norm(q - p); s.lathe([(0, 0), (r * .8, 0), (r, min(r * .3, L * .1)), (r2 or r, L - min(r * .3, L * .1)), ((r2 or r) * .8, L), (0, L)], p, "z", m, seg, frames(((q - p) / L)[None])[0], a=a)
    def tube(s, P, r, m="brass", sides=8, a=None, closed=False):
        P = np.asarray(P, float); T = np.gradient(P, axis=0)
        if closed: T[0] = T[-1] = P[1] - P[-2]
        T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12; n = np.cross(T[0], [.31, .22, .92]); V = []; L = []; r = np.broadcast_to(r, len(P)); t = np.linspace(0, 2 * np.pi, sides, endpoint=False); w_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        for p, q, w, l in zip(P, T, r, w_): n = n - q * (n @ q); n /= np.linalg.norm(n) + 1e-12; V.append(p + w * (np.outer(np.cos(t), n) + np.outer(np.sin(t), np.cross(q, n)))); L.append(np.stack([0 * t + l, w * np.cos(t), w * np.sin(t)], 1))
        i, j = np.meshgrid(np.arange(len(P) - 1), np.arange(sides), indexing="ij"); x = i * sides + j; y = i * sides + (j + 1) % sides; s.add(np.concatenate(V), np.stack([x, y, y + sides, x + sides], -1).reshape(-1, 4), m, True, a, np.concatenate(L))
    def grid(s, X, m, smooth=True, a=0.0, flip=False, c=None, loc=None):
        h, w = X.shape[:2]; i, j = np.meshgrid(np.arange(h - 1), np.arange(w - 1), indexing="ij"); x = i * w + j; F = np.stack([x, x + 1, x + w + 1, x + w], -1).reshape(-1, 4); s.add(X.reshape(-1, 3), F[:, ::-1] if flip else F, m, smooth, a if np.ndim(a) == 0 else np.asarray(a).ravel(), None if loc is None else loc.reshape(-1, 3), c)
    def ell(s, o, r, m="paint", R=None, seg=14, rings=9, nz=0.0, seed=0, a=None, c=None, half=False):
        v = np.linspace(1e-3, np.pi * (.5 if half else 1) - 1e-3, rings + 1); u = np.linspace(0, 2 * np.pi, seg, endpoint=False); D = np.stack([np.outer(np.sin(v), np.cos(u)), np.outer(np.sin(v), np.sin(u)), np.outer(np.cos(v), 0 * u + 1)], -1).reshape(-1, 3)
        X = D * np.asarray(r, float); X = X * (1 + nz * vn(D, 1.7, seed, 2))[:, None] if nz else X; X = X if R is None else X @ np.asarray(R).T
        i, j = np.meshgrid(np.arange(rings), np.arange(seg), indexing="ij"); x = i * seg + j; y = i * seg + (j + 1) % seg; s.add(X + np.asarray(o, float), np.stack([x, x + seg, y + seg, y], -1).reshape(-1, 4), m, True, a, X, c)
    def plate(s, out, hole, y0, y1, m="brass", b=.0008, a=None, smooth_side=False):
        """flat ring between two closed outlines of the same length (x, z), thick from y0 to y1, with small chamfers. Gears, rims, washers"""
        o = np.asarray(out, float); h = np.asarray(hole, float); n = len(o); yy = lambda P, y: np.stack([P[:, 0], np.full(n, y), P[:, 1]], 1); k = lambda P, d: P - P / (np.linalg.norm(P, axis=1)[:, None] + 1e-9) * d
        rings = [yy(k(h, -b), y0), yy(k(o, b), y0), yy(o, y0 + b), yy(o, y1 - b), yy(k(o, b), y1), yy(k(h, -b), y1), yy(h, y1 - b), yy(h, y0 + b)]
        for q in range(8):
            A, B = rings[q], rings[(q + 1) % 8]; i = np.arange(n); j = (i + 1) % n; s.add(np.concatenate([A, B]), np.stack([i, j, j + n, i + n], 1), m, smooth_side and q in (2, 6), a)
    def join(s, g, R=None, o=(0, 0, 0), sc=1.0):
        """put another G into this one"""
        k = s.n; R = np.eye(3) if R is None else np.asarray(R)
        s.V += [(v * sc) @ R.T + np.asarray(o, float) for v in g.V]; s.A += g.A; s.C += g.C; s.L += g.L; s.F4 += [f + k for f in g.F4]; s.F3 += [f + k for f in g.F3]; mp = np.array([s.mi(n) for n in g.names]); s.M4 += [mp[x] for x in g.M4]; s.M3 += [mp[x] for x in g.M3]; s.S4 += g.S4; s.S3 += g.S3; s.E4 += g.E4; s.E3 += g.E3; s.n += g.n
    def obj(s, name, c, M, loc=None, clip=False):
        V = np.concatenate(s.V)
        if clip: d = np.linalg.norm(V, axis=1); V = np.where((d > RG)[:, None], V * (RG / np.maximum(d, 1e-9))[:, None], V)
        f4 = np.concatenate(s.F4) if s.F4 else np.zeros((0, 4), int); f3 = np.concatenate(s.F3) if s.F3 else np.zeros((0, 3), int)
        me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel()); lo = np.concatenate([f4.ravel(), f3.ravel()]).astype(np.int32); me.loops.add(len(lo)); me.loops.foreach_set("vertex_index", lo)
        me.polygons.add(len(f4) + len(f3)); me.polygons.foreach_set("loop_start", np.concatenate([np.arange(len(f4)) * 4, len(f4) * 4 + np.arange(len(f3)) * 3]).astype(np.int32))
        for x in s.names: me.materials.append(M[x])
        me.polygons.foreach_set("material_index", np.concatenate(s.M4 + s.M3).astype(np.int32)); me.polygons.foreach_set("use_smooth", np.concatenate(s.S4 + s.S3).astype(bool)); at = me.attributes.new
        at("tone", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(s.A).astype(np.float32)); at("loc", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.concatenate(s.L).astype(np.float32).ravel()); at("col", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.concatenate(s.C).astype(np.float32).ravel()); at("edge", "FLOAT", "FACE").data.foreach_set("value", np.concatenate(s.E4 + s.E3).astype(np.float32)); me.update(calc_edges=True)
        o = bpy.data.objects.new(name, me); c.objects.link(o)
        if loc is not None: o.location = loc
        return o
def circle(r, n, ph=0.0): t = np.linspace(0, 2 * np.pi, n, endpoint=False) + ph; return np.stack([r * np.cos(t), r * np.sin(t)], 1)
def teeth(R, z, h, per=10):
    """outline of a gear with z teeth (pitch radius R, half tooth height h), a tooth centred on angle 0"""
    u = np.array([-.5, -.42, -.27, -.19, -.13, -.07, .07, .13, .19, .27, .42])[:per + 1]; f = np.interp(np.abs(u), [0, .10, .145, .22, .30, .5], [1.0, 1.0, .82, .10, -1.0, -1.0]); t = ((np.arange(z)[:, None] + u[None]) * 2 * np.pi / z).ravel(); r = (R + h * np.tile(f, z)); return np.stack([r * np.cos(t), r * np.sin(t)], 1)
def gear(R, z, w, spokes=6, m="brass", hub=.22, rim=.10, mod=None, arm=None, armw=.10, bolt=True, y=0.0, web=False, g=None, rivet="steel"):
    """a spoked gear round the y axis, tooth centred on +x"""
    g = g or G(int(R * 1e5) + z); h = (mod or 2 * R / z) * .95; o = teeth(R, z, h); n = len(o); ri = R - h - max(R * rim, .006); a = np.arctan2(o[:, 1], o[:, 0]); g.plate(o, np.stack([ri * np.cos(a), ri * np.sin(a)], 1), y - w / 2, y + w / 2, m, min(.0010, w * .15))
    g.plate(circle(ri + .001, 96), circle(ri - R * .035, 96), y - w * .36, y + w * .36, m, .0006, smooth_side=True); rh = R * hub
    g.lathe([(rh * .5, -w * .95), (rh * .62, -w), (rh * .72, -w * .92), (rh * .74, -w * .55), (rh, -w * .5), (rh * 1.04, 0), (rh, w * .5), (rh * .74, w * .55), (rh * .72, w * .92), (rh * .62, w), (rh * .5, w * .95), (rh * .5, -w * .95)], (0, y, 0), "y", m, 40); g.lathe([(0, -w * 1.25), (rh * .34, -w * 1.25), (rh * .42, -w * 1.12), (rh * .42, w * 1.12), (rh * .34, w * 1.25), (0, w * 1.25)], (0, y, 0), "y", "steel", 24)
    if web: g.plate(circle(ri, 64), circle(rh * .9, 64), y - w * .16, y + w * .16, m, .0004)
    for k in range(spokes):
        t = 2 * np.pi * (k + .5) / spokes; d = np.array([np.cos(t), 0, np.sin(t)]); p = np.array([-np.sin(t), 0, np.cos(t)]); s_ = np.linspace(0, 1, 9); rr = rh * .95 + (ri - R * .02 - rh * .95) * s_; ww = R * armw * (1 - .35 * np.sin(s_ * np.pi) + .35 * (np.abs(s_ - .5) * 2) ** 3)
        for sg in (0,):
            X = []
            for r_, w_ in zip(rr, ww): X.append([d * r_ + p * w_ * u + np.array([0, y + w * v, 0]) for u, v in ((-.5, -.20), (-.32, -.30), (.32, -.30), (.5, -.20), (.5, .20), (.32, .30), (-.32, .30), (-.5, .20), (-.5, -.20))])
            g.grid(np.array(X), arm or m, True, None, flip=True)
        if bolt:
            for q in (-1, 1): g.lathe([(R * .026, 0), (R * .026, R * .012), (R * .016, R * .02), (0, R * .022)], d * (ri - R * .045) + np.array([0, y + q * w * .28, 0]), "y", rivet, 10, None if q > 0 else np.diag([1, -1.0, -1]))
    return g
class GN:
    """points -> geometry nodes, short"""
    def __init__(s, name, P, attrs, c):
        me = bpy.data.meshes.new(name); me.vertices.add(len(P)); me.vertices.foreach_set("co", np.asarray(P, np.float32).ravel())
        for k, v in attrs.items(): v = np.asarray(v); vec = v.ndim == 2; it = v.dtype.kind in "iu"; me.attributes.new(k, "FLOAT_VECTOR" if vec else "INT" if it else "FLOAT", "POINT").data.foreach_set("vector" if vec else "value", v.astype(np.int32 if it else np.float32).ravel())
        s.o = bpy.data.objects.new(name, me); c.objects.link(s.o); s.g = bpy.data.node_groups.new(name, "GeometryNodeTree"); [s.g.interface.new_socket("Geometry", in_out=q, socket_type="NodeSocketGeometry") for q in ("INPUT", "OUTPUT")]; s.i = s.n("NodeGroupInput"); s.e = s.n("NodeGroupOutput"); s.t = s.n("GeometryNodeInputSceneTime").outputs["Seconds"]; s.o.modifiers.new("g", "NODES").node_group = s.g
    def n(s, t, **kw): q = s.g.nodes.new(t); [setattr(q, k, v) for k, v in kw.items()]; return q
    def put(s, i, v): s.g.links.new(v, i) if isinstance(v, bpy.types.NodeSocket) else setattr(i, "default_value", (v, v, v) if i.type == "VECTOR" and not hasattr(v, "__len__") else v)
    def m(s, op, a, b=0.0, c=0.0): q = s.n("ShaderNodeMath", operation=op); [s.put(i, v) for i, v in zip(q.inputs, (a, b, c))]; return q.outputs[0]
    def v(s, op, a, b): q = s.n("ShaderNodeVectorMath", operation=op); s.put(q.inputs[0], a); s.put(q.inputs["Scale"] if op == "SCALE" else q.inputs[1], b); return q.outputs["Value" if op in ("LENGTH", "DOT_PRODUCT") else "Vector"]
    def at(s, k, ty="FLOAT"): q = s.n("GeometryNodeInputNamedAttribute", data_type=ty); q.inputs["Name"].default_value = k; return q.outputs["Attribute"]
    def step(s, x, a, b, c=0.0, d=1.0, i="SMOOTHSTEP"): q = s.n("ShaderNodeMapRange", interpolation_type=i); [s.put(i, v) for i, v in zip(q.inputs, (x, a, b, c, d))]; return q.outputs[0]
    def xyz(s, x, y, z): q = s.n("ShaderNodeCombineXYZ"); [s.put(i, v) for i, v in zip(q.inputs, (x, y, z))]; return q.outputs[0]
    def val(s, pairs):
        """a number that is animated: (second, value)"""
        q = s.n("ShaderNodeValue"); [(setattr(q.outputs[0], "default_value", v), q.outputs[0].keyframe_insert("default_value", frame=t * FPS)) for t, v in pairs]
        for f in s.g.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
            for k in f.keyframe_points: k.interpolation = "LINEAR"
            f.extrapolation = "LINEAR"
        return q.outputs[0]
def bake(o, path, fr, val, interp="LINEAR", idx=None, on=True):
    """write many keys at once; idx: only this axis. After the last key the line goes on straight"""
    val = np.asarray(val, float); val = val if val.ndim == 2 else val[:, None]
    if idx is None: o.keyframe_insert(path, frame=float(fr[0]))
    else: o.keyframe_insert(path, index=idx, frame=float(fr[0]))
    d = o.animation_data; bags = d.action.layers[0].strips[0].channelbags; fc = [f for b in bags for f in b.fcurves if f.data_path == path and (idx is None or f.array_index == idx)]
    for k, f in enumerate(sorted(fc, key=lambda f: f.array_index)):
        n = len(fr); f.keyframe_points.add(n - len(f.keyframe_points)); f.keyframe_points.foreach_set("co", np.stack([fr, val[:, k]], 1).astype(np.float32).ravel()); f.keyframe_points.foreach_set("interpolation", np.full(n, dict(CONSTANT=0, LINEAR=1, BEZIER=2)[interp], np.int32)); f.extrapolation = "LINEAR" if on else "CONSTANT"; f.update()
def sag(p, q, d, n=14): u = np.linspace(0, 1, n)[:, None]; P = np.asarray(p, float) * (1 - u) + np.asarray(q, float) * u; P[:, 2] -= d * 4 * (u * (1 - u))[:, 0]; return P
def spline(K, n=200):
    """smooth curve through points, evenly spaced"""
    K = np.asarray(K, float); P = np.concatenate([[2 * K[0] - K[1]], K, [2 * K[-1] - K[-2]]]); t = np.linspace(0, len(K) - 1 - 1e-9, n * 6); i = t.astype(int); u = (t - i)[:, None]; a, b, c, d = P[i], P[i + 1], P[i + 2], P[i + 3]; X = .5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]); w = np.linspace(0, s[-1], n); return np.stack([np.interp(w, s, X[:, k]) for k in range(3)], 1)
# ---------------------------------------------------------------- time of the machine: nothing, then with weight up to full speed
_T = np.arange(26.0, 61.0, 1 / 240); _V = S(29.22, 31.6, _T) ** 1.15; _PH = np.concatenate([[0], np.cumsum(_V[:-1]) / 240])
def run(t): return np.interp(t, _T, _PH)            # seconds of full speed since the start
FR = np.concatenate([[26.5 * 60], np.arange(29.2 * 60, 35.0 * 60 + 1, 3), [60 * 60.0]])      # pictures with a key
