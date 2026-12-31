"""Blender side helpers of the reef: meshes from numpy, small node language."""
try:
    import bpy
except ImportError:                              # the builders use the pose without Blender
    bpy = None
import numpy as np

import os
CACHE = os.environ.get("REEF_CACHE", "/root/worlds/cache/reef")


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

    def at(self, f):
        """a number that changes with the second: f(t). See common/move.py"""
        from common import move
        x = self.node("ShaderNodeValue")
        move.num(x.outputs[0], "default_value", f)
        return x.outputs[0]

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
