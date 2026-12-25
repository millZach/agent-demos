"""small tools for the ice world: noise, shapes, mesh builder, node expressions"""
import sys; sys.path.insert(0, "/root/work/christmas/common"); from kit import *
rng = np.random.default_rng(11)
# ---------- noise ----------
def _h(ix, iy, iz, s):
    h = (ix.astype(np.uint32) * np.uint32(374761393) + iy.astype(np.uint32) * np.uint32(668265263) + iz.astype(np.uint32) * np.uint32(2147483647) + np.uint32((s * 1274126177) & 0xffffffff))
    h = (h ^ (h >> np.uint32(13))) * np.uint32(1274126177); h = (h ^ (h >> np.uint32(16))) * np.uint32(2246822519); return h ^ (h >> np.uint32(13))
_G = np.random.default_rng(3).normal(size=(256, 3)); _G /= np.linalg.norm(_G, axis=1)[:, None]
def gn(P, s=0):
    P = np.asarray(P, float); i = np.floor(P).astype(np.int64); f = P - i; u = f * f * f * (f * (f * 6 - 15) + 10); r = 0
    with np.errstate(over="ignore"):
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    g = _G[_h(i[..., 0] + a, i[..., 1] + b, i[..., 2] + c, s) & np.uint32(255)]
                    w = (u[..., 0] if a else 1 - u[..., 0]) * (u[..., 1] if b else 1 - u[..., 1]) * (u[..., 2] if c else 1 - u[..., 2])
                    r = r + w * (g[..., 0] * (f[..., 0] - a) + g[..., 1] * (f[..., 1] - b) + g[..., 2] * (f[..., 2] - c))
    return r * 1.6
def fbm(P, o=5, s=0, gain=.5):
    P = np.asarray(P, float); r = 0; a = 1.0; t = 0
    for k in range(o): r = r + a * gn(P * 2.03 ** k + k * 7.3, s + k); t += a; a *= gain
    return r / t * 1.4
def fb2(x, y, sc, o=5, s=0): return fbm(np.stack([x * sc, y * sc, np.full(np.shape(x), s * 1.7 + .37)], -1), o, s)
def ss(a, b, v): u = np.clip((np.asarray(v, float) - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
def unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def rot(ax, a):
    ax = unit(ax); c, s = np.cos(a), np.sin(a); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + s * K + (1 - c) * K @ K
def euler(x=0, y=0, z=0): return rot((0, 0, 1), z) @ rot((0, 1, 0), y) @ rot((1, 0, 0), x)
def frame(z, spin=0.0):
    z = unit(z); x = np.cross([.13, .31, .94] if abs(z[2]) < .9 else [1, .1, 0], z); x = unit(x); M = np.stack([x, np.cross(z, x), z], 1); return M @ rot((0, 0, 1), spin)
# ---------- shapes: return V, F ----------
def grid(n, m, wrap=False):
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m if wrap else m - 1), indexing="ij"); a = i * m + j; b = i * m + (j + 1) % m; return np.stack([a, b, b + m, a + m], -1).reshape(-1, 4)
def sph(r=1, seg=16, rings=10):
    v = np.linspace(0, np.pi, rings + 1); u = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    V = np.stack([np.outer(np.sin(v), np.cos(u)), np.outer(np.sin(v), np.sin(u)), np.outer(np.cos(v), np.ones(seg))], -1).reshape(-1, 3) * np.asarray(r); return V, grid(rings + 1, seg, True)[:, ::-1]
def tub(P, r, sides=8, cap=True):
    P = np.asarray(P, float); T = unit(np.gradient(P, axis=0)); n = np.cross(T[0], [0.3, 0.2, 0.93]); r = np.broadcast_to(r, len(P)); a = np.linspace(0, 2 * np.pi, sides, endpoint=False); V = []
    for p, t, q in zip(P, T, r):
        n = n - t * (n @ t); n = n / (np.linalg.norm(n) + 1e-12); b = np.cross(t, n); V.append(p + q * (np.outer(np.cos(a), n) + np.outer(np.sin(a), b)))
    V = np.concatenate(V); F = grid(len(P), sides, True)
    if cap:
        k = len(V); V = np.concatenate([V, P[:1], P[-1:]]); j = np.arange(sides); e = (len(P) - 1) * sides
        F = np.concatenate([F, np.stack([np.full(sides, k), (j + 1) % sides, j, j], -1), np.stack([np.full(sides, k + 1), e + j, e + (j + 1) % sides, e + (j + 1) % sides], -1)])
    return V, F
def rev(prof, seg=48, ax="x"):
    """turn a profile [(along, radius)] round an axis"""
    p = np.asarray(prof, float); a = np.linspace(0, 2 * np.pi, seg, endpoint=False); c, s = np.cos(a), np.sin(a); L = np.repeat(p[:, 0], seg); y = np.outer(p[:, 1], c).ravel(); z = np.outer(p[:, 1], s).ravel()
    V = dict(x=np.stack([L, y, z], -1), y=np.stack([z, L, y], -1), z=np.stack([y, z, L], -1))[ax]; return V, grid(len(p), seg, True)
def rbox(h, b=.1, n=5):
    """box of half size h with round edges of radius b"""
    h = np.asarray(h, float); b = min(b, h.min() * .95); V = []; F = []; g = np.linspace(-1, 1, n + 1); g = np.sign(g) * np.abs(g) ** .8
    for ax in range(3):
        for sg in (-1, 1):
            u, v = np.meshgrid(g, g, indexing="ij"); p = np.zeros((n + 1, n + 1, 3)); p[..., ax] = sg; p[..., (ax + 1) % 3] = u; p[..., (ax + 2) % 3] = v; q = grid(n + 1, n + 1) + (n + 1) ** 2 * len(V); F.append(q if sg > 0 else q[:, ::-1]); V.append(p.reshape(-1, 3))
    V = np.concatenate(V) * h; c = np.clip(V, -(h - b), h - b); d = V - c; return c + unit(d) * b * (np.linalg.norm(d, axis=1, keepdims=True) > 1e-9), np.concatenate(F)[:, ::-1]
def tor(R0, r, seg=48, sides=10, ax="y"):
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False); b = np.linspace(0, 2 * np.pi, sides, endpoint=False); A, B = np.meshgrid(a, b, indexing="ij"); q = R0 + r * np.cos(B); V = np.stack([q * np.cos(A), r * np.sin(B), q * np.sin(A)], -1).reshape(-1, 3)
    if ax == "x": V = V[:, [1, 0, 2]]
    if ax == "z": V = V[:, [0, 2, 1]]
    i, j = np.meshgrid(np.arange(seg), np.arange(sides), indexing="ij"); f = lambda i, j: (i % seg) * sides + j % sides; return V, np.stack([f(i, j), f(i + 1, j), f(i + 1, j + 1), f(i, j + 1)], -1).reshape(-1, 4)
def rock(seed, r=1, seg=28, rings=18, cuts=9, rough=.25):
    q = np.random.default_rng(seed); V, F = sph(1, seg, rings)
    for _ in range(cuts): n = unit(q.normal(size=3)); d = q.uniform(.5, .85); V = V - np.maximum(0, V @ n - d)[:, None] * n
    V = V * (1 + rough * fbm(V * 1.7 + seed, 4, seed % 97)[:, None]); return V * r, F
def norm_of(V, F):
    F = np.asarray(F); a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; n = np.cross(b - a, c - a); N_ = np.zeros_like(V)
    for k in range(F.shape[1]): np.add.at(N_, F[:, k], n)
    return unit(N_)
class B:
    """collects parts into one mesh: b.add((V, F), mat=index, attributes...)"""
    def __init__(s, *attrs, vec=()): s.V, s.F, s.M, s.n, s.vec, s.A = [], [], [], 0, vec, {a: [] for a in (*attrs, *vec)}
    def add(s, vf, mat=0, /, **kw):
        V, F = vf; V = np.asarray(V, float); F = np.asarray(F)
        if F.shape[1] == 4: F = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]][F[:, 2] != F[:, 3]]])
        s.V.append(V); s.F.append(F + s.n); s.M.append(np.full(len(F), mat) if np.isscalar(mat) else mat); s.n += len(V)
        for a in s.A: s.A[a].append(np.broadcast_to(np.asarray(kw.get(a, 0.0), float), (len(V), 3) if a in s.vec else (len(V),)))
        return s
    def build(s, name, c, mats, smooth=True):
        V = np.concatenate(s.V); F = np.concatenate(s.F); o = quads(name, V, F, c, None, smooth); m = o.data
        for x in (mats if isinstance(mats, (list, tuple)) else [mats]): m.materials.append(x)
        m.polygons.foreach_set("material_index", np.concatenate(s.M).astype(np.int32))
        for a, L in s.A.items():
            if a in s.vec: q = m.attributes.new(a, "FLOAT_VECTOR", "POINT"); q.data.foreach_set("vector", np.concatenate(L).astype(np.float32).ravel())
            else: q = m.attributes.new(a, "FLOAT", "POINT"); q.data.foreach_set("value", np.concatenate(L).astype(np.float32).ravel())
        print(f"{name}: {len(F)} triangles", flush=True); return o
# ---------- node expressions, for shaders and geometry nodes ----------
def put(t, i, v):
    if isinstance(v, X): v = v.v
    if isinstance(v, bpy.types.NodeSocket): t.links.new(v, i)
    elif isinstance(v, bpy.types.Node): t.links.new(v.outputs[0], i)
    else: i.default_value = v
class X:
    def __init__(s, t, v): s.t = t; s.v = v.v if isinstance(v, X) else v
    def op(s, o, b=None, c=None, rev=False):
        q = s.t.nodes.new("ShaderNodeMath"); q.operation = o; a = s
        if rev: a, b = b, s
        put(s.t, q.inputs[0], a)
        if b is not None: put(s.t, q.inputs[1], b)
        if c is not None: put(s.t, q.inputs[2], c)
        return X(s.t, q.outputs[0])
    def __add__(s, b): return s.op("ADD", b)
    __radd__ = __add__
    def __mul__(s, b): return s.op("MULTIPLY", b)
    __rmul__ = __mul__
    def __sub__(s, b): return s.op("SUBTRACT", b)
    def __rsub__(s, b): return s.op("SUBTRACT", b, rev=True)
    def __truediv__(s, b): return s.op("DIVIDE", b)
    def __rtruediv__(s, b): return s.op("DIVIDE", b, rev=True)
    def __pow__(s, b): return s.op("POWER", b)
    def __mod__(s, b): return s.op("FLOORED_MODULO", b)
    def __neg__(s): return s * -1.0
    def sin(s): return s.op("SINE")
    def cos(s): return s.op("COSINE")
    def exp(s): return s.op("EXPONENT")
    def sqrt(s): return s.op("SQRT")
    def abs(s): return s.op("ABSOLUTE")
    def min(s, b): return s.op("MINIMUM", b)
    def max(s, b): return s.op("MAXIMUM", b)
    def clamp(s): return s.op("MINIMUM", 1.0).op("MAXIMUM", 0.0)
    def ss(s, a, b): u = ((s - a) / (b - a)).clamp(); return u * u * (3.0 - u * 2.0)
def comb(t, x, y, z):
    q = t.nodes.new("ShaderNodeCombineXYZ"); [put(t, q.inputs[i], v) for i, v in enumerate((x, y, z))]; return q.outputs[0]
def sep(t, v):
    q = t.nodes.new("ShaderNodeSeparateXYZ"); put(t, q.inputs[0], v); return [X(t, q.outputs[i]) for i in range(3)]
def vm(t, op, a, b=None, scale=None):
    q = t.nodes.new("ShaderNodeVectorMath"); q.operation = op; put(t, q.inputs[0], a)
    if b is not None: put(t, q.inputs[1], b)
    if scale is not None: put(t, q.inputs["Scale"], scale)
    return q.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else q.outputs[0]
class GN:
    """geometry nodes that move the points of a mesh: g = GN("sway"); x = g.attr("h"); ... g.offset(x, y, z); g.on(obj)"""
    def __init__(s, name):
        s.t = t = bpy.data.node_groups.new(name, "GeometryNodeTree"); t.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); t.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        s.i = t.nodes.new("NodeGroupInput"); s.o = t.nodes.new("NodeGroupOutput"); s.time = X(t, t.nodes.new("GeometryNodeInputSceneTime").outputs["Seconds"])
    def attr(s, name, typ="FLOAT"):
        q = s.t.nodes.new("GeometryNodeInputNamedAttribute"); q.data_type = typ; q.inputs["Name"].default_value = name; o = [z for z in q.outputs if z.enabled and z.name == "Attribute"][0]; return X(s.t, o) if typ == "FLOAT" else sep(s.t, o)
    def _set(s, key, x, y, z):
        q = s.t.nodes.new("GeometryNodeSetPosition"); s.t.links.new(s.i.outputs[0], q.inputs["Geometry"]); put(s.t, q.inputs[key], comb(s.t, x, y, z)); s.t.links.new(q.outputs[0], s.o.inputs[0])
    def offset(s, x, y, z): s._set("Offset", x, y, z)
    def position(s, x, y, z): s._set("Position", x, y, z)
    def on(s, *obs):
        for o in obs: m = o.modifiers.new(s.t.name, "NODES"); m.node_group = s.t
_N = N
class N(_N):
    def put(s, q, key, val): _N.put(s, q, key, val.v if isinstance(val, X) else val)
import kit; kit.N = N
