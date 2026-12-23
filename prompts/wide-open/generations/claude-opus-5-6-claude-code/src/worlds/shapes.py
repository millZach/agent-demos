"""Meshes from numpy, materials written as sums, and crowds that move by film time. Used by worlds 1 to 3."""
import math
import numpy as np
import bpy, bmesh
from mathutils import Matrix, Vector
import look, wkit


def fbm(p, octaves=5, seed=0, gain=.5, lac=2.03, billow=False, ridge=False):
    p = np.asarray(p, float); out, a, tot = 0, 1.0, 0
    for k in range(octaves):
        n = look.noise(p * lac ** k + 31.7 * k, seed + k)
        if billow:
            n = np.abs(n) * 2.2 - .55
        if ridge:
            n = .55 - np.abs(n) * 2.2
        out = out + a * n; tot += a; a *= gain
    return out / tot


def mesh(name, V, F, col, mat=None, smooth=True, attrs=None, uv=None, matid=None, link=True):
    """V (n, 3), F (m, 4) or (m, 3) or a list of faces."""
    me = bpy.data.meshes.new(name); V = np.asarray(V, float)
    if isinstance(F, np.ndarray):
        k = F.shape[1]; me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel().astype(int)); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, k))
        me.update(calc_edges=True)
    else:
        me.from_pydata(V.tolist(), [], [list(map(int, f)) for f in F])
    me.polygons.foreach_set("use_smooth", np.full(len(me.polygons), smooth))
    if matid is not None:
        me.polygons.foreach_set("material_index", np.asarray(matid, int))
    for k, a in (attrs or {}).items():
        a = np.asarray(a, float); t = me.attributes.new(k, "FLOAT" if a.ndim == 1 else "FLOAT_VECTOR", "POINT"); t.data.foreach_set("value" if a.ndim == 1 else "vector", a.ravel())
    if uv is not None:
        me.uv_layers.new(name="uv").data.foreach_set("uv", np.asarray(uv)[np.asarray(F).ravel()].ravel())
    for m in (mat if isinstance(mat, (list, tuple)) else [mat] if mat else []):
        me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    if link:
        col.objects.link(o)
    return o


def grid(nu, nv, closed_u=False):
    i = np.arange(nu * nv).reshape(nv, nu)
    if closed_u:
        i = np.concatenate([i, i[:, :1]], 1)
    return np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)


def frames(P):
    """Smooth sideways and upward directions along a line of points."""
    P = np.asarray(P, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12; n = np.zeros_like(P); a = np.array([0, 0, 1.0]) if abs(T[0, 2]) < .9 else np.array([1.0, 0, 0])
    for i in range(len(P)):
        a = a - T[i] * a.dot(T[i]); a /= np.linalg.norm(a) + 1e-12; n[i] = a
    return T, np.cross(T, n), n


def tube(P, R, seg=10, wob=0, seed=0):
    """A tube along P with radii R. Returns V, F, (along 0..1, around 0..1)."""
    P = np.asarray(P, float); R = np.broadcast_to(np.asarray(R, float), (len(P),)); T, a, b = frames(P); th = np.linspace(0, 2 * np.pi, seg + 1)[:-1]
    V = P[:, None] + R[:, None, None] * (np.cos(th)[None, :, None] * a[:, None] + np.sin(th)[None, :, None] * b[:, None]); V = V.reshape(-1, 3)
    if wob:
        V = V + (V - np.repeat(P, seg, 0)) * (wob * fbm(V * 2.0, 3, seed))[:, None]
    return V, grid(seg, len(P), True), (np.repeat(np.linspace(0, 1, len(P)), seg), np.tile(th / (2 * np.pi), len(P)))


def join(parts):
    """parts = [(V, F), ...] -> V, F, part number per point."""
    V, F, N, k = [], [], [], 0
    for i, (v, f) in enumerate(parts):
        V.append(v); F.append(f + k); N.append(np.full(len(v), i)); k += len(v)
    return np.concatenate(V), np.concatenate(F), np.concatenate(N)


def curve(pts, n=40):
    """Smooth line through points (Catmull-Rom)."""
    p = np.asarray(pts, float); p = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]); s = np.linspace(0, len(p) - 3 - 1e-9, n); i = s.astype(int); u = (s - i)[:, None]; a, b, c, d = p[i], p[i + 1], p[i + 2], p[i + 3]
    return .5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3)


def sphere(nu=24, nv=16):
    th, ph = np.meshgrid(np.linspace(0, np.pi, nv), np.linspace(0, 2 * np.pi, nu + 1)[:-1], indexing="ij"); return np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)], -1).reshape(-1, 3), grid(nu, nv, True)[:, ::-1]


# ---- materials written as sums ----
class M:
    """m = M("name"); m.out(shader). Every method returns a socket; numbers and tuples are fine as inputs."""

    def __init__(s, name, sampling=False):
        s.m = bpy.data.materials.new(name); s.nt = s.m.node_tree; s.nt.nodes.clear()
        if not sampling:
            s.m.cycles.emission_sampling = "NONE"

    def put(s, sock, x):
        if x is None:
            return
        if isinstance(x, bpy.types.NodeSocket):
            s.nt.links.new(x, sock)
        elif isinstance(x, (tuple, list)):
            sock.default_value = (*x, 1) if len(x) == 3 and hasattr(sock.default_value, "__len__") and len(sock.default_value) == 4 else x
        else:
            sock.default_value = x

    def n(s, kind, *ins, out=0, **props):
        q = s.nt.nodes.new("ShaderNode" + kind); named = {k: v for k, v in props.items() if k[0].isupper()}
        for k, v in props.items():
            if k not in named:
                setattr(q, k, v)
        for i, x in enumerate(ins):
            s.put(q.inputs[i], x)
        for k, v in named.items():
            s.put(q.inputs[k.replace("_", " ")], v)
        return q.outputs[out]

    def f(s, op, a, b=None, c=None, clamp=False):
        return s.n("Math", a, b, c, operation=op, use_clamp=clamp)

    def add(s, a, b): return s.f("ADD", a, b)
    def sub(s, a, b): return s.f("SUBTRACT", a, b)
    def mul(s, a, b, clamp=False): return s.f("MULTIPLY", a, b, clamp=clamp)
    def pow(s, a, b): return s.f("POWER", a, b)

    def step(s, x, lo, hi, a=0., b=1.):
        q = s.nt.nodes.new("ShaderNodeMapRange"); q.interpolation_type = "SMOOTHSTEP"; s.put(q.inputs[0], x)
        for i, v in zip((1, 2, 3, 4), (lo, hi, a, b)):
            s.put(q.inputs[i], v)
        return q.outputs[0]

    def mix(s, f, a, b, kind="MIX"):
        q = s.nt.nodes.new("ShaderNodeMix"); q.data_type = "RGBA"; q.blend_type = kind; s.put(q.inputs[0], f); s.put(q.inputs[6], a); s.put(q.inputs[7], b); return q.outputs[2]

    def ramp(s, x, stops, ease="LINEAR"):
        q = s.nt.nodes.new("ShaderNodeValToRGB"); s.put(q.inputs[0], x); e = q.color_ramp; e.interpolation = ease
        while len(e.elements) < len(stops):
            e.elements.new(.5)
        for el, (p, c) in zip(e.elements, stops):
            el.position = p; el.color = (*c, 1)
        return q.outputs[0]

    def attr(s, name, kind="GEOMETRY", vec=False): return s.n("Attribute", attribute_name=name, attribute_type=kind, out="Vector" if vec else "Fac")
    def pos(s): return s.n("NewGeometry", out="Position")
    def obj(s): return s.n("TexCoord", out="Object")
    def rand(s): return s.n("ObjectInfo", out="Random")
    def xyz(s, v):
        q = s.nt.nodes.new("ShaderNodeSeparateXYZ"); s.put(q.inputs[0], v); return q.outputs[0], q.outputs[1], q.outputs[2]
    def vec(s, x, y, z): return s.n("CombineXYZ", x, y, z)
    def v(s, op, a, b=None, scale=None, out=0):
        q = s.nt.nodes.new("ShaderNodeVectorMath"); q.operation = op; s.put(q.inputs[0], a); s.put(q.inputs[1], b)
        if scale is not None:
            s.put(q.inputs["Scale"], scale)
        return q.outputs["Value"] if op in ("LENGTH", "DOT_PRODUCT", "DISTANCE") else q.outputs[0]
    def noise(s, v, scale, detail=4, rough=.5, color=False): return s.n("TexNoise", Vector=v, Scale=scale, Detail=detail, Roughness=rough, out="Color" if color else 0)
    def cells(s, v, scale, feature="F1", out="Distance"): return s.n("TexVoronoi", Vector=v, Scale=scale, feature=feature, out=out)
    def bump(s, h, dist, strength=1.0, normal=None): return s.n("Bump", Height=h, Distance=dist, Strength=strength, Normal=normal)
    def skin(s, color, rough=.5, **k): return s.n("BsdfPrincipled", Base_Color=color, Roughness=rough, **k)
    def glow(s, color, strength=1.0): return s.n("Emission", color, strength)
    def blend(s, f, a, b): return s.n("MixShader", f, a, b)
    def leaf(s, color, back=None, rough=.45, thin=.5, normal=None): return s.blend(thin, s.skin(color, rough, Normal=normal), s.n("BsdfTranslucent", back or color, Normal=normal))
    def path(s, what): return s.n("LightPath", out=what)

    def out(s, shader):
        s.nt.links.new(shader, s.nt.nodes.new("ShaderNodeOutputMaterial").inputs[0]); return s.m


# ---- crowds: things repeated on points, moving by film time ----
def swarm(name, col, things, P, yaw=None, pitch=None, roll=None, scale=1.0, vel=None, sway=None, sway_hz=None, sway_rot=0.0, phase=None, which=None, seed=0, t0=0.0, copy=True):
    """Repeats things (objects) at P (n, 3). At film time t each stands at P + vel * (t - t0) + sway * sin(2 pi hz t + phase), turned by yaw/pitch/roll (radians, order: roll about y, pitch about x, yaw about z)
    and rocking by sway_rot (radians) round its own z. Things look along +y. Returns the object."""
    r = np.random.default_rng(seed); P = np.asarray(P, float).reshape(-1, 3); n = len(P); full = lambda x, d: np.broadcast_to(np.asarray(d if x is None else x, float), (n,)).copy()
    vel = np.zeros((n, 3)) if vel is None else np.broadcast_to(np.asarray(vel, float), (n, 3)); sway = np.zeros((n, 3)) if sway is None else np.broadcast_to(np.asarray(sway, float), (n, 3))
    sc = np.asarray(scale, float); sc = np.broadcast_to(sc if sc.ndim == 2 else sc.reshape(-1, 1) if sc.ndim == 1 else sc, (n, 3)).copy()
    which = r.integers(0, len(things), n) if which is None else np.asarray(which)
    at = dict(rot=np.stack([full(pitch, 0), full(roll, 0), full(yaw, 0)], 1), siz=sc, vel=vel, sway=sway, hz=full(sway_hz, .5), ph=r.uniform(0, 6.283, n) if phase is None else full(phase, 0), rock=full(sway_rot, 0))
    o = mesh(name, P, [], col, attrs=at); ia = o.data.attributes.new("which", "INT", "POINT"); ia.data.foreach_set("value", which.astype(np.int32))
    src = bpy.data.collections.new(name + "_things")
    for k, th in enumerate(things):
        th.name = f"{name}_{k:03d}"
        for c in list(th.users_collection):
            c.objects.unlink(th)
        src.objects.link(th)
    g = bpy.data.node_groups.new(name, "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = g.nodes.new, g.links.new; I, O = N("NodeGroupInput"), N("NodeGroupOutput"); tm = N("GeometryNodeInputSceneTime").outputs["Frame"]

    def named(nm, kind):
        q = N("GeometryNodeInputNamedAttribute"); q.data_type = kind; q.inputs[0].default_value = nm; return [x for x in q.outputs if x.enabled and x.name == "Attribute"][0]

    def m(op, a, b):
        q = N("ShaderNodeMath"); q.operation = op
        for i, x in enumerate((a, b)):
            if isinstance(x, (int, float)):
                q.inputs[i].default_value = x
            elif x is not None:
                L(x, q.inputs[i])
        return q.outputs[0]

    def vm(op, a, b=None, k=None):
        q = N("ShaderNodeVectorMath"); q.operation = op; L(a, q.inputs[0])
        if b is not None:
            L(b, q.inputs[1])
        if k is not None:
            L(k, q.inputs["Scale"])
        return q.outputs[0]
    t = m("DIVIDE", tm, 60.0); s = m("SINE", m("ADD", m("MULTIPLY", m("MULTIPLY", t, 6.28318), named("hz", "FLOAT")), named("ph", "FLOAT")), None)
    move = vm("ADD", vm("SCALE", named("vel", "FLOAT_VECTOR"), k=m("SUBTRACT", t, float(t0))), vm("SCALE", named("sway", "FLOAT_VECTOR"), k=s))
    sp = N("GeometryNodeSetPosition"); L(I.outputs[0], sp.inputs["Geometry"]); L(move, sp.inputs["Offset"])
    ci = N("GeometryNodeCollectionInfo"); ci.inputs[0].default_value = src; ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
    ip = N("GeometryNodeInstanceOnPoints"); L(sp.outputs[0], ip.inputs["Points"]); L(ci.outputs[0], ip.inputs["Instance"]); ip.inputs["Pick Instance"].default_value = True; L(named("which", "INT"), ip.inputs["Instance Index"])
    cx = N("ShaderNodeCombineXYZ"); L(m("MULTIPLY", s, named("rock", "FLOAT")), cx.inputs[2]); L(vm("ADD", named("rot", "FLOAT_VECTOR"), cx.outputs[0]), ip.inputs["Rotation"]); L(named("siz", "FLOAT_VECTOR"), ip.inputs["Scale"]); L(ip.outputs[0], O.inputs[0])
    md = o.modifiers.new("swarm", "NODES"); md.node_group = g; return o
