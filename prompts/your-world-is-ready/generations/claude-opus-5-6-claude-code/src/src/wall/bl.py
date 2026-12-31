"""Blender helpers of the wall, taken from reef/bl.py: meshes from numpy, small node language. Extended below."""
try:
    import bpy
except ImportError:                              # the builders use the pose without Blender
    bpy = None
import numpy as np

CACHE = "/root/worlds/cache/wall"


def data(name):
    return np.load(f"{CACHE}/{name}.npz")


def mesh(name, V, F, mat=None, attrs=None, smooth=True, coll=None, uv=None):
    """V [n,3], F [m,3 or 4] (a quad that repeats a point is a triangle), attrs {name: [n], [n,3] or [n,4]}"""
    V, F = np.asarray(V, np.float32), np.asarray(F, np.int32)
    me = bpy.data.meshes.new(name)
    if F.shape[1] == 4:
        tri = F[:, 2] == F[:, 3]
        if tri.any():
            n = np.where(tri, 3, 4).astype(np.int32)
            keep = np.ones(F.shape, bool)
            keep[tri, 3] = False
            loops = F[keep]
        else:
            n, loops = np.full(len(F), 4, np.int32), F.ravel()
    else:
        n, loops = np.full(len(F), 3, np.int32), F.ravel()
    start = np.r_[0, np.cumsum(n)[:-1]].astype(np.int32)
    me.vertices.add(len(V)); me.loops.add(len(loops)); me.polygons.add(len(F))
    me.vertices.foreach_set("co", V.ravel())
    me.loops.foreach_set("vertex_index", loops)
    me.polygons.foreach_set("loop_start", start)
    if smooth:
        me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    else:
        me.polygons.foreach_set("use_smooth", np.zeros(len(F), bool))
    me.update(calc_edges=True)
    for k, a in (attrs or {}).items():
        a = np.asarray(a, np.float32)
        if a.ndim == 1:
            me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", a)
        elif a.shape[1] == 3:
            me.attributes.new(k, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", a.ravel())
        else:
            me.attributes.new(k, "FLOAT_COLOR", "POINT").data.foreach_set("color", a.ravel())
    if uv is not None:
        L = me.uv_layers.new(name="UVMap")
        L.data.foreach_set("uv", np.asarray(uv, np.float32)[loops].ravel())
    if mat:
        for m in (mat if isinstance(mat, (list, tuple)) else [mat]):
            me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


def empty(name, M=None, parent=None):
    from mathutils import Matrix
    ob = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(ob)
    if M is not None:
        ob.matrix_world = Matrix([list(map(float, r)) for r in M])
    if parent:
        ob.parent = parent
    return ob


def tube(P, R, nv=10, up=(0, 0, 1)):
    P = np.asarray(P, float)
    R = np.broadcast_to(np.asarray(R, float), (len(P),))
    T = np.gradient(P, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-12)
    B = np.empty_like(P)
    b = np.asarray(up, float)
    for i in range(len(P)):
        b = b - T[i] * (b @ T[i]); b = b / max(np.linalg.norm(b), 1e-9); B[i] = b
    A = np.cross(B, T)
    a = np.linspace(0, 2 * np.pi, nv, endpoint=False)
    V = (P[:, None] + R[:, None, None] * (np.cos(a)[None, :, None] * A[:, None] + np.sin(a)[None, :, None] * B[:, None])).reshape(-1, 3)
    n = len(P)
    I, K = np.meshgrid(np.arange(n - 1), np.arange(nv), indexing="ij")
    q = np.stack([I * nv + K, I * nv + (K + 1) % nv, (I + 1) * nv + (K + 1) % nv, (I + 1) * nv + K], -1).reshape(-1, 4)
    m = len(V)
    V = np.concatenate([V, P[:1], P[-1:]])
    k = np.arange(nv); e = (n - 1) * nv
    F = np.concatenate([q, np.stack([np.full(nv, m), (k + 1) % nv, k, k], 1), np.stack([np.full(nv, m + 1), e + k, e + (k + 1) % nv, e + (k + 1) % nv], 1)])
    return V, F.astype(np.int32)


def join(items):
    VV, FF, A, b = [], [], [], 0
    for it in items:
        V, F = np.asarray(it[0], float), np.asarray(it[1])
        if F.shape[1] == 3:
            F = np.concatenate([F, F[:, 2:]], 1)
        VV.append(V); FF.append(F + b); b += len(V)
        if len(it) > 2:
            a = np.asarray(it[2], float)
            A.append(np.broadcast_to(a, (len(V),) + a.shape) if a.ndim < 2 or len(a) != len(V) else a)
    return np.concatenate(VV), np.concatenate(FF).astype(np.int32), (np.concatenate(A) if A else None)


def normals(V, F):
    N = np.zeros_like(V)
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    n = np.cross(b - a, c - a)
    for i in range(3):
        for k in range(3):
            N[:, k] += np.bincount(F[:, i], n[:, k], len(V))
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-20)


def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class N:
    """nodes with little typing: n = N(material or world or lamp); n.mix(a, b, f), n.math("ADD", a, b) ... values may be numbers, colours or sockets"""

    def __init__(self, owner):
        if hasattr(owner, "use_nodes"):
            owner.use_nodes = True
        self.nt = owner.node_tree if hasattr(owner, "node_tree") else owner
        self.owner = owner

    def clear(self):
        self.nt.nodes.clear()
        return self

    def put(self, sock, v):
        if v is None:
            return
        if hasattr(v, "is_output"):
            self.nt.links.new(v, sock)
        elif hasattr(sock.default_value, "__len__"):
            n = len(sock.default_value)
            if not hasattr(v, "__len__"):
                v = (v,) * 3
            sock.default_value = tuple(v)[:n] if len(v) >= n else tuple(v) + (1,) * (n - len(v))
        else:
            sock.default_value = v

    def node(self, kind, inputs=None, **props):
        x = self.nt.nodes.new(kind)
        for k, v in props.items():
            setattr(x, k, v)
        for k, v in (inputs or {}).items():
            self.put(x.inputs[k], v)
        return x

    def attr(self, name, out="Fac"):
        return self.node("ShaderNodeAttribute", attribute_name=name).outputs[out]

    def math(self, op, a, b=None, c=None, clamp=False):
        x = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            self.put(x.inputs[i], v)
        return x.outputs[0]

    def vec(self, op, a, b=None, scale=None, out=0):
        x = self.node("ShaderNodeVectorMath", operation=op)
        self.put(x.inputs[0], a)
        self.put(x.inputs[1], b)
        if scale is not None:
            self.put(x.inputs["Scale"], scale)
        return x.outputs[out]

    def ramp(self, x, a, b, lo=0.0, hi=1.0, kind="SMOOTHSTEP"):
        m = self.node("ShaderNodeMapRange", interpolation_type=kind)
        for i, v in enumerate((x, a, b, lo, hi)):
            self.put(m.inputs[i], v)
        return m.outputs[0]

    def mix(self, a, b, f, blend="MIX", clamp=False):
        m = self.node("ShaderNodeMix", data_type="RGBA", blend_type=blend, clamp_result=clamp)
        self.put(m.inputs[0], f); self.put(m.inputs[6], a); self.put(m.inputs[7], b)
        return m.outputs[2]

    def noise(self, v, scale, detail=3, rough=.5, dist=0.0, out=0, dims="3D", w=None):
        x = self.node("ShaderNodeTexNoise", noise_dimensions=dims)
        self.put(x.inputs["Vector"], v)
        for k, y in (("Scale", scale), ("Detail", detail), ("Roughness", rough), ("Distortion", dist), ("W", w)):
            if y is not None and k in x.inputs:
                self.put(x.inputs[k], y)
        return x.outputs[out]

    def voro(self, v, scale, feature="F1", rand=1.0, out="Distance", dims="3D"):
        x = self.node("ShaderNodeTexVoronoi", feature=feature, voronoi_dimensions=dims)
        self.put(x.inputs["Vector"], v)
        self.put(x.inputs["Scale"], scale)
        self.put(x.inputs["Randomness"], rand)
        return x.outputs[out]

    def curve(self, x, pts):
        """colour ramp: pts = [(place, colour or grey)]"""
        r = self.node("ShaderNodeValToRGB")
        e = r.color_ramp.elements
        while len(e) > 1:
            e.remove(e[-1])
        for i, (p, c) in enumerate(pts):
            c = (c, c, c, 1) if not hasattr(c, "__len__") else (*c, 1)[:4]
            if i == 0:
                e[0].position, e[0].color = p, c
            else:
                k = e.new(p); k.color = c
        self.put(r.inputs[0], x)
        return r.outputs[0]

    def bump(self, h, dist, strength=1.0, normal=None):
        b = self.node("ShaderNodeBump")
        self.put(b.inputs["Height"], h); self.put(b.inputs["Distance"], dist); self.put(b.inputs["Strength"], strength)
        if normal is not None:
            self.put(b.inputs["Normal"], normal)
        return b.outputs[0]

    def sep(self, v):
        x = self.node("ShaderNodeSeparateXYZ")
        self.put(x.inputs[0], v)
        return x.outputs

    def comb(self, a, b, c):
        x = self.node("ShaderNodeCombineXYZ")
        for i, v in enumerate((a, b, c)):
            self.put(x.inputs[i], v)
        return x.outputs[0]

    def principled(self, **k):
        """names with _ for blanks: Base_Color=..."""
        p = self.node("ShaderNodeBsdfPrincipled")
        for a, v in k.items():
            self.put(p.inputs[a.replace("_", " ")], v)
        return p

    def out(self, shader, target="ShaderNodeOutputMaterial", volume=None):
        o = self.node(target)
        if shader is not None:
            self.nt.links.new(shader.outputs[0] if hasattr(shader, "outputs") else shader, o.inputs[0])
        if volume is not None:
            self.nt.links.new(volume.outputs[0] if hasattr(volume, "outputs") else volume, o.inputs[1])
        return o


def material(name):
    m = bpy.data.materials.new(name)
    return m, N(m).clear()


# ---------------------------------------------------------------- additions of the wall
def coll(name):
    return bpy.data.collections.new(name)


def lamp(c, name, pos, power, color=(1, 1, 1), size=.05, kind="POINT", look=None, spread=None, angle=60, blend=.4, camera=False):
    """size: radius (point, spot), width or (width, height) (area), degrees (sun)"""
    l = bpy.data.lights.new(name, kind)
    l.energy, l.color = power, color[:3]
    if kind == "AREA":
        l.shape = "RECTANGLE" if isinstance(size, tuple) else "DISK"
        if isinstance(size, tuple):
            l.size, l.size_y = size
        else:
            l.size = size
        if spread:
            l.spread = np.radians(spread)
    elif kind == "SUN":
        l.angle = np.radians(size)
    else:
        l.shadow_soft_size = size
        if kind == "SPOT":
            l.spot_size, l.spot_blend = np.radians(angle), blend
    o = bpy.data.objects.new(name, l)
    o.location = pos
    if look is not None:
        from mathutils import Vector
        o.rotation_euler = (Vector(look) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = camera
    c.objects.link(o)
    return o


def hair(name, P, r, mat, attrs=None, coll=None):
    """P [n, k, 3], r [n, k] or [k]"""
    n, k = P.shape[:2]
    c = bpy.data.hair_curves.new(name)
    c.add_curves([k] * n)
    c.points.foreach_set("position", P.astype("f4").ravel())
    c.points.foreach_set("radius", np.broadcast_to(r, (n, k)).astype("f4").ravel())
    for m, a in (attrs or {}).items():
        a = np.asarray(a, "f4")
        if a.ndim == 1:
            c.attributes.new(m, "FLOAT", "CURVE").data.foreach_set("value", a)
        else:
            c.attributes.new(m, "FLOAT_VECTOR", "CURVE").data.foreach_set("vector", a.ravel())
    c.materials.append(mat)
    o = bpy.data.objects.new(name, c)
    (coll or bpy.context.scene.collection).objects.link(o)
    return o


def rot(axis, deg):
    a = np.radians(deg)
    x, y, z = np.asarray(axis, float) / np.linalg.norm(axis)
    c, s = np.cos(a), np.sin(a)
    C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s], [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def spline(p, n):
    """n points on a smooth line through the points p (any number of columns), evenly spaced"""
    p = np.asarray(p, float)
    q = np.vstack([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        t = np.linspace(0, 1, 16, endpoint=False)[:, None]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    out = np.vstack(out + [q[-2:-1]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out[:, :3], axis=0), axis=1))]
    t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, out[:, k]) for k in range(out.shape[1])], 1)


def rbox(size, bevel=.004, seg=2):
    """box with round edges round the origin: V, F"""
    s = np.asarray(size, float) / 2
    bevel = min(bevel, s.min() * .98)
    th = np.linspace(0, np.pi / 4, seg + 1)
    V, F, b = [], [], 0
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        e = np.tan(th) * bevel
        a1, a2 = (np.concatenate([-(s[k] - bevel) - e[::-1], (s[k] - bevel) + e]) for k in (u, v))
        A, B = np.meshgrid(a1, a2, indexing="ij")
        for sg in (-1, 1):
            P = np.zeros(A.shape + (3,))
            P[..., ax], P[..., u], P[..., v] = sg * s[ax], A, B
            core = np.clip(P, -(s - bevel), s - bevel)
            P = core + unit(P - core) * bevel
            n, m = A.shape
            I, K = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij")
            f = np.stack([I * m + K, (I + 1) * m + K, (I + 1) * m + K + 1, I * m + K + 1], -1).reshape(-1, 4)
            F.append((f if sg > 0 else f[:, ::-1]) + b)
            V.append(P.reshape(-1, 3))
            b += A.size
    return np.vstack(V), np.vstack(F).astype(np.int32)


def lathe(prof, k=40, wob=None):
    """prof [(r, z)] from bottom to top: V, F"""
    prof = np.asarray(prof, float)
    a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    r = prof[:, :1] * np.ones(k)
    if wob is not None:
        r = r * wob(a[None], prof[:, 1:2])
    V = np.stack([r * np.cos(a), r * np.sin(a), prof[:, 1:2] * np.ones(k)], -1).reshape(-1, 3)
    n = len(prof)
    I, K = np.meshgrid(np.arange(n - 1), np.arange(k), indexing="ij")
    return V, np.stack([I * k + K, I * k + (K + 1) % k, (I + 1) * k + (K + 1) % k, (I + 1) * k + K], -1).reshape(-1, 4).astype(np.int32)


def move(VF, at=(0, 0, 0), R=None, s=1.0):
    V = np.asarray(VF[0]) * s
    if R is not None:
        V = V @ np.asarray(R).T
    return (V + np.asarray(at, float), VF[1]) + tuple(VF[2:])


def basis(x, z):
    """columns: x direction kept, z as near as possible"""
    x = unit(x)
    y = unit(np.cross(z, x))
    return np.stack([x, y, np.cross(x, y)], 1)


def scatter(name, P, quat, scale, idx, kinds, coll, attrs=None):
    """many copies as one object. P [n,3], quat [n,4] (w x y z), scale [n], idx [n] which of the collection's objects (in order of name), attrs {name: [n]}: read in the shader with attribute type INSTANCER"""
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(P))
    me.vertices.foreach_set("co", np.asarray(P, "f4").ravel())
    me.attributes.new("q", "QUATERNION", "POINT").data.foreach_set("value", np.asarray(quat, "f4").ravel())
    me.attributes.new("s", "FLOAT", "POINT").data.foreach_set("value", np.asarray(scale, "f4"))
    me.attributes.new("k", "INT", "POINT").data.foreach_set("value", np.asarray(idx, "i4"))
    for a, v in (attrs or {}).items():
        me.attributes.new(a, "FLOAT", "POINT").data.foreach_set("value", np.asarray(v, "f4"))
    g = bpy.data.node_groups.new(name, "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N_, L = g.nodes, g.links
    i, o, inst, ci = N_.new("NodeGroupInput"), N_.new("NodeGroupOutput"), N_.new("GeometryNodeInstanceOnPoints"), N_.new("GeometryNodeCollectionInfo")
    ci.inputs[0].default_value = kinds
    ci.inputs[1].default_value = True
    ci.inputs[2].default_value = True
    inst.inputs["Pick Instance"].default_value = True

    def at(n, t):
        x = N_.new("GeometryNodeInputNamedAttribute")
        x.data_type = t
        x.inputs[0].default_value = n
        return x.outputs[0]
    L.new(i.outputs[0], inst.inputs["Points"])
    L.new(ci.outputs[0], inst.inputs["Instance"])
    L.new(at("k", "INT"), inst.inputs["Instance Index"])
    L.new(at("q", "QUATERNION"), inst.inputs["Rotation"])
    L.new(at("s", "FLOAT"), inst.inputs["Scale"])
    L.new(inst.outputs[0], o.inputs[0])
    ob = bpy.data.objects.new(name, me)
    ob.modifiers.new("scatter", "NODES").node_group = g
    coll.objects.link(ob)
    return ob


def quats(R):
    """rotation matrices [n,3,3] -> w x y z"""
    R = np.asarray(R, float)
    m00, m11, m22 = R[:, 0, 0], R[:, 1, 1], R[:, 2, 2]
    q = np.stack([1 + m00 + m11 + m22, 1 + m00 - m11 - m22, 1 - m00 + m11 - m22, 1 - m00 - m11 + m22], 1)
    q = np.sqrt(np.maximum(q, 0)) / 2
    k = q.argmax(1)
    a, b, c = R[:, 2, 1] - R[:, 1, 2], R[:, 0, 2] - R[:, 2, 0], R[:, 1, 0] - R[:, 0, 1]
    d, e, f = R[:, 1, 0] + R[:, 0, 1], R[:, 0, 2] + R[:, 2, 0], R[:, 2, 1] + R[:, 1, 2]
    out = np.empty_like(q)
    for w, cols in enumerate(((None, a, b, c), (a, None, d, e), (b, d, None, f), (c, e, f, None))):
        m = k == w
        s = 4 * q[m, w]
        for j, v in enumerate(cols):
            out[m, j] = q[m, w] if v is None else v[m] / s
    return out


class Bag:
    """collects pieces into one mesh. Every piece keeps its own coordinates in the attribute "g" (x = along the grain, shifted by chance) and a random number in "tone" """

    def __init__(self, seed=0):
        self.r = np.random.default_rng(seed)
        self.V, self.F, self.g, self.t, self.n = [], [], [], [], 0

    def add(self, VF, at=(0, 0, 0), R=None, s=1.0, tone=None, g=None):
        V, F = np.asarray(VF[0], float) * s, np.asarray(VF[1])
        if F.shape[1] == 3:
            F = np.concatenate([F, F[:, 2:]], 1)
        self.g.append((V if g is None else g) + self.r.uniform(-50, 50, 3))
        if R is not None:
            V = V @ np.asarray(R).T
        self.V.append(V + np.asarray(at, float))
        self.F.append(F + self.n)
        self.t.append(np.full(len(V), self.r.random() if tone is None else tone))
        self.n += len(V)
        return self

    def box(self, at, size, bevel=.004, R=None, tone=None, seg=2, grain=0):
        """grain: axis (0, 1, 2) along which the wood runs"""
        V, F = rbox(size, bevel, seg)
        g = np.roll(V, -grain, axis=1)
        return self.add((V, F), at, R, 1, tone, g)

    def tube(self, p, r, nv=10, tone=None, up=(0, 0, 1)):
        p = np.asarray(p, float)
        V, F = tube(p, r, nv, up)
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        a = np.tile(np.linspace(0, 6.283, nv, endpoint=False), len(p))
        rr = np.repeat(np.broadcast_to(np.asarray(r, float), (len(p),)), nv)
        g = np.stack([np.repeat(L, nv), rr * np.cos(a), rr * np.sin(a)], 1)
        g = np.vstack([g, [[0, 0, 0], [L[-1], 0, 0]]])
        return self.add((V, F), tone=tone, g=g)

    def lathe(self, prof, at=(0, 0, 0), R=None, s=1.0, k=40, wob=None, tone=None):
        return self.add(lathe(prof, k, wob), at, R, s, tone)

    def done(self, name, mat, coll, smooth=True, attrs=None):
        if not self.n:
            return None
        a = {"g": np.vstack(self.g), "tone": np.concatenate(self.t)}
        a.update(attrs or {})
        return mesh(name, np.vstack(self.V), np.vstack(self.F), mat, a, smooth, coll)


def rz(deg):
    return rot((0, 0, 1), deg)


def quad(a, b, c, d):
    return np.array([a, b, c, d], float), np.array([[0, 1, 2, 3]])


def sheet(o, u, v, nu, nv, f=None):
    """grid o + u*s + v*t, s, t 0..1, moved by f(s, t) -> [.., 3]"""
    s, t = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
    P = np.asarray(o, float) + s[..., None] * np.asarray(u, float) + t[..., None] * np.asarray(v, float)
    if f is not None:
        P = P + f(s, t)
    I, K = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing="ij")
    return P.reshape(-1, 3), np.stack([I * nv + K, (I + 1) * nv + K, (I + 1) * nv + K + 1, I * nv + K + 1], -1).reshape(-1, 4)


def hsh(*k):
    v = np.zeros_like(np.asarray(k[0], float))
    for a, m in zip(k, (127.1, 311.7, 74.7, 269.5)):
        v = v + np.asarray(a, float) * m
    v = np.sin(v) * 43758.5453
    return v - np.floor(v)


def vnoise(P, f=1., seed=0, o=1):
    """smooth noise -1..1 of points [.., 3] (numpy only)"""
    P0, tot, amp, t = np.asarray(P, float), 0, 1, 0
    for q in range(o):
        P = P0 * f * 2 ** q + (seed + q) * 13.37
        i = np.floor(P)
        u = P - i
        u = u * u * (3 - 2 * u)
        r = 0
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    w = (u[..., 0] if a else 1 - u[..., 0]) * (u[..., 1] if b else 1 - u[..., 1]) * (u[..., 2] if c else 1 - u[..., 2])
                    r = r + w * hsh(i[..., 0] + a, i[..., 1] + b, i[..., 2] + c, seed + q)
        tot, t = tot + amp * (r * 2 - 1), t + amp
        amp *= .5
    return tot / t
