"""Small tools for the moth's place: noise, meshes, tubes, fur curves, materials. Works inside Blender only."""
import bpy
import numpy as np

CACHE = "/root/worlds/cache/moth"


# ------------------------------------------------------------ numbers
def hsh(*k):
    v = np.zeros_like(np.asarray(k[0], float))
    for a, m in zip(k, (127.1, 311.7, 74.7, 269.5)):
        v = v + np.asarray(a, float) * m
    v = np.sin(v) * 43758.5453
    return v - np.floor(v)


def noise(P, f=1., seed=0):
    """smooth noise -1..1 of points (n,3)"""
    P = np.asarray(P, float) * f + seed * 13.37
    i = np.floor(P)
    u = P - i
    u = u * u * (3 - 2 * u)
    r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (u[..., 0] if a else 1 - u[..., 0]) * (u[..., 1] if b else 1 - u[..., 1]) * (u[..., 2] if c else 1 - u[..., 2])
                r = r + w * hsh(i[..., 0] + a, i[..., 1] + b, i[..., 2] + c, seed)
    return r * 2 - 1


def fbm(P, f=1., o=4, seed=0, gain=.5):
    s, a, t = 0, 1, 0
    for i in range(o):
        s = s + a * noise(P, f * 2 ** i, seed + i)
        t += a
        a *= gain
    return s / t


def smooth(x, a=0., b=1.):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def catmull(p, n=12):
    p = np.asarray(p, float)
    q = np.vstack([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(q[-2:-1])
    return np.vstack(out)


def resample(p, n):
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p[:, :3], axis=0), axis=1))])
    t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, p[:, k]) for k in range(p.shape[1])], 1)


def frames(p):
    """tangent, side, up along a line, without twist"""
    t = unit(np.gradient(p, axis=0))
    s = np.zeros_like(t)
    a = np.array([0, 0, 1.]) if abs(t[0, 2]) < .8 else np.array([1., 0, 0])
    s[0] = unit(np.cross(a, t[0]))
    for i in range(1, len(p)):
        v = s[i - 1] - t[i] * np.dot(s[i - 1], t[i])
        s[i] = v / max(np.linalg.norm(v), 1e-9)
    return t, s, np.cross(t, s)


def rot(axis, deg):
    a = np.radians(deg)
    x, y, z = unit(np.asarray(axis, float))
    c, s = np.cos(a), np.sin(a)
    C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s], [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


# ------------------------------------------------------------ objects
def link(ob, parent=None):
    bpy.context.scene.collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def mesh(name, V, F, mat=None, uv=None, attrs=None, smooth_=True, parent=None):
    """F: (n,4) or (n,3) array. uv: one per vertex. attrs: {name: (n,) or (n,3)} per vertex"""
    V = np.asarray(V, "f4")
    F = np.asarray(F, "i4")
    me = bpy.data.meshes.new(name)
    k = F.shape[1]
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.ravel())
    me.loops.add(F.size)
    me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, k, dtype="i4"))
    if uv is not None:
        l = me.uv_layers.new(name="UV")
        l.data.foreach_set("uv", np.asarray(uv, "f4")[F.ravel()].ravel())
    for n, a in (attrs or {}).items():
        a = np.asarray(a, "f4")
        if a.ndim == 1:
            me.attributes.new(n, "FLOAT", "POINT").data.foreach_set("value", a)
        else:
            me.attributes.new(n, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", a.ravel())
    me.update(calc_edges=True)
    if smooth_:
        me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    if mat is not None:
        me.materials.append(mat)
    return link(bpy.data.objects.new(name, me), parent)


def grid(nu, nv, close_u=False, close_v=False, base=0):
    """quads of a grid of points in the order [u][v]"""
    a = np.arange(nu if close_u else nu - 1)
    b = np.arange(nv if close_v else nv - 1)
    i, j = np.meshgrid(a, b, indexing="ij")
    i2, j2 = (i + 1) % nu, (j + 1) % nv
    return np.stack([i * nv + j, i2 * nv + j, i2 * nv + j2, i * nv + j2], -1).reshape(-1, 4) + base


class Bag:
    """collects many pieces into one mesh"""
    def __init__(self):
        self.V, self.F, self.A, self.U, self.n = [], [], [], [], 0

    def add(self, V, F, tone=0., uv=None):
        self.V.append(V)
        self.F.append(np.asarray(F) + self.n)
        self.A.append(np.broadcast_to(np.asarray(tone, float), (len(V),)))
        self.U.append(np.zeros((len(V), 2)) if uv is None else uv)
        self.n += len(V)

    def tube(self, p, r, k=8, tone=0., caps=True, side=None):
        """side: direction (or one per point) that counts as sideways: then the tube never turns round by itself while it moves"""
        p = np.asarray(p, float)
        r = np.broadcast_to(np.asarray(r, float), (len(p),))
        if side is None:
            t, s, u = frames(p)
        else:
            t = unit(np.gradient(p, axis=0))
            u = unit(np.cross(t, side))
            s = np.cross(u, t)
        if caps:
            p = np.vstack([p[:1], p, p[-1:]])
            r = np.concatenate([[r[0] * .02], r, [r[-1] * .02]])
            s, u = np.vstack([s[:1], s, s[-1:]]), np.vstack([u[:1], u, u[-1:]])
        a = np.linspace(0, 2 * np.pi, k, endpoint=False)
        V = p[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * s[:, None] + np.sin(a)[None, :, None] * u[:, None])
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        uv = np.stack(np.broadcast_arrays(L[:, None], a[None] / 6.2832), -1).reshape(-1, 2)
        self.add(V.reshape(-1, 3), grid(len(p), k, close_v=True)[:, ::-1], tone, uv)

    def done(self, name, mat, parent=None, smooth_=True):
        if not self.n:
            return None
        return mesh(name, np.vstack(self.V), np.vstack(self.F), mat, np.vstack(self.U), {"tone": np.concatenate(self.A)}, smooth_, parent)


def box(bag, c, s, bevel=.003, R=None, tone=0., seg=2):
    """a box with rounded edges: a subdivided cube pushed onto a rounded box"""
    s = np.asarray(s, float) / 2
    n = 2 + 2 * seg
    g = np.concatenate([-1 - np.zeros(0), np.linspace(-1, -1, 0)])
    V, F, b = [], [], 0
    th = np.linspace(0, np.pi / 4, seg + 1)
    for ax in range(3):
        for sg in (-1, 1):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            def line(L):
                e = np.tan(th) * bevel
                return np.concatenate([-(L - bevel) - e[::-1], (L - bevel) + e])
            a, c2 = line(s[u]), line(s[v])
            A, B = np.meshgrid(a, c2, indexing="ij")
            P = np.zeros(A.shape + (3,))
            P[..., ax], P[..., u], P[..., v] = sg * s[ax], A, B
            core = np.clip(P, -(s - bevel), s - bevel)
            d = P - core
            P = core + unit(d) * bevel
            f = grid(len(a), len(c2), base=b)
            F.append(f if sg > 0 else f[:, ::-1])
            V.append(P.reshape(-1, 3))
            b += A.size
    V = np.vstack(V)
    if R is not None:
        V = V @ np.asarray(R).T
    bag.add(V + np.asarray(c, float), np.vstack(F), tone)


def lathe(bag, prof, c=(0, 0, 0), k=48, R=None, tone=0., wob=None):
    """prof: (r, z) from bottom to top"""
    prof = np.asarray(prof, float)
    a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    r = prof[:, 0][:, None] * np.ones(k)
    if wob is not None:
        r = r * wob(a[None], prof[:, 1][:, None])
    V = np.stack([r * np.cos(a), r * np.sin(a), prof[:, 1][:, None] * np.ones(k)], -1).reshape(-1, 3)
    uv = np.stack(np.broadcast_arrays(a[None] / 6.2832, np.linspace(0, 1, len(prof))[:, None]), -1).reshape(-1, 2)
    if R is not None:
        V = V @ np.asarray(R).T
    bag.add(V + np.asarray(c, float), grid(len(prof), k, close_v=True)[:, ::-1], tone, uv)


def hair(name, P, r, mat, attrs=None, parent=None):
    """P (n,k,3), r (n,k) or (k,)"""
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
    return link(bpy.data.objects.new(name, c), parent)


def ball(c, r, nu=14, nv=20, sc=(1, 1, 1), R=None):
    a, b = np.meshgrid(np.linspace(0, np.pi, nu), np.linspace(0, 2 * np.pi, nv, endpoint=False), indexing="ij")
    V = np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a)], -1).reshape(-1, 3) * r * np.asarray(sc)
    if R is not None:
        V = V @ np.asarray(R).T
    return V + np.asarray(c), grid(nu, nv, close_v=True)


# ------------------------------------------------------------ materials
class G:
    """short way to write node graphs"""
    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()
        self.o = self.t.nodes.new("ShaderNodeOutputMaterial")

    def put(self, sock, v):
        if v is None:
            return
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        elif isinstance(v, (tuple, list, np.ndarray)):
            v = tuple(float(x) for x in v)
            sock.default_value = v + (1.,) if len(sock.default_value) == 4 and len(v) == 3 else v
        else:
            try:
                sock.default_value = v
            except TypeError:
                sock.default_value = (v,) * len(sock.default_value)

    def n(self, kind, props=None, out=0, **ins):
        x = self.t.nodes.new("ShaderNode" + kind)
        for k, v in (props or {}).items():
            setattr(x, k, v)
        for k, v in ins.items():
            k = k.replace("_", " ")
            s = x.inputs[int(k[1:])] if k[0] == "i" and k[1:].isdigit() else x.inputs[k]
            self.put(s, v)
        return x if out is None else x.outputs[out]

    def m_(self, op, a, b=0., c=0., clamp=False):
        return self.n("Math", dict(operation=op, use_clamp=clamp), i0=a, i1=b, i2=c)

    def mul(self, a, b): return self.m_("MULTIPLY", a, b)
    def add(self, a, b): return self.m_("ADD", a, b)

    def v(self, op, a, b=(0, 0, 0), s=1., out=0):
        x = self.t.nodes.new("ShaderNodeVectorMath")
        x.operation = op
        self.put(x.inputs[0], a)
        self.put(x.inputs[1], b)
        if op == "SCALE":
            self.put(x.inputs["Scale"], s)
        return x.outputs[1 if op in ("LENGTH", "DOT_PRODUCT", "DISTANCE") else 0]

    def mix(self, f, a, b, mode="MIX"):
        x = self.t.nodes.new("ShaderNodeMix")
        x.data_type, x.blend_type = "RGBA", mode
        self.put(x.inputs[0], f)
        self.put(x.inputs[6], a)
        self.put(x.inputs[7], b)
        return x.outputs[2]

    def ramp(self, f, stops, mode="LINEAR"):
        x = self.t.nodes.new("ShaderNodeValToRGB")
        x.color_ramp.interpolation = mode
        e = x.color_ramp.elements
        while len(e) < len(stops):
            e.new(.5)
        for q, (p, c) in zip(e, stops):
            q.position = p
            q.color = (c, c, c, 1) if np.isscalar(c) else tuple(c) + (1,)
        self.put(x.inputs[0], f)
        return x.outputs[0]

    def rng(self, f, a, b, c=0., d=1.):
        return self.n("MapRange", dict(interpolation_type="SMOOTHSTEP"), i0=f, i1=a, i2=b, i3=c, i4=d)

    def noise(self, p, f, detail=3., rough=.55, dist=0., color=False):
        return self.n("TexNoise", out=1 if color else 0, Vector=p, Scale=f, Detail=detail, Roughness=rough, Distortion=dist)

    def obj(self): return self.n("TexCoord", out=3)
    def pos(self): return self.n("NewGeometry", out=0)
    def uv(self): return self.n("TexCoord", out=2)
    def attr(self, name, out=2): return self.n("Attribute", dict(attribute_name=name), out=out)

    def bump(self, h, dist, strength=1., normal=None):
        x = self.n("Bump", out=None, Height=h, Distance=dist, Strength=strength)
        if normal is not None:
            self.put(x.inputs["Normal"], normal)
        return x.outputs[0]

    def bsdf(self, **k):
        return self.n("BsdfPrincipled", **k)

    def img(self, path, uv, data=True, ext="CLIP", interp="Linear"):
        im = bpy.data.images.load(path, check_existing=True)
        im.colorspace_settings.name = "Non-Color" if data else "sRGB"
        x = self.n("TexImage", dict(image=im, extension=ext, interpolation=interp), out=None, Vector=uv)
        return x

    def out(self, s, disp=None):
        self.t.links.new(s, self.o.inputs[0])
        if disp is not None:
            self.t.links.new(disp, self.o.inputs[2])
        return self.m


def lamp(name, pos, power, color, size, kind="POINT", look=None, parent=None, spread=None):
    l = bpy.data.lights.new(name, kind)
    l.energy, l.color = power, color
    if kind == "AREA":
        l.shape = "RECTANGLE" if isinstance(size, tuple) else "DISK"
        if isinstance(size, tuple):
            l.size, l.size_y = size
        else:
            l.size = size
        if spread:
            l.spread = np.radians(spread)
    else:
        l.shadow_soft_size = size
    o = bpy.data.objects.new(name, l)
    o.location = pos
    if look is not None:
        from mathutils import Vector
        o.rotation_euler = (Vector(look) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    return link(o, parent)
