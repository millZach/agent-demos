"""Blender side of the furry dog (dog4.npz from mkdog4.py)"""
import bpy, os, math, numpy as np
from mathutils import Matrix, Vector
Z = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dog4.npz")); BN = [str(b) for b in Z["bones"]]; BI = {b: i for i, b in enumerate(BN)}; REST = Z["rest"].astype(float); HX, H0 = Z["HX"], Z["H"]; LQ, LM = Z["LQ"].astype(float), Z["LM"].astype(float); GQ, GM = Z["GQ"].astype(float), Z["GM"].astype(float); LEAP0 = 976
col = None
def principled(name, rough=.5, spec=.4, colour=None, sheen=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = rough; b.inputs["Specular IOR Level"].default_value = spec; b.inputs["Coat Weight"].default_value = coat
    if colour is None: a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "col"; nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
    else: b.inputs["Base Color"].default_value = (*colour, 1)
    return m
def mesh(name, v, F, m, rgb=None, smooth=False):
    me = bpy.data.meshes.new(name); v = np.asarray(v, np.float32); F = np.asarray(F, np.int32); k = F.shape[1]; me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, k, dtype=np.int32))
    if smooth: me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    me.update(calc_edges=True); me.materials.append(m)
    if rgb is not None: c = me.color_attributes.new("col", "FLOAT_COLOR", "POINT"); c.data.foreach_set("color", np.c_[np.asarray(rgb, np.float32), np.ones(len(rgb), np.float32)].ravel())
    o = bpy.data.objects.new(name, me); (col or bpy.context.scene.collection).objects.link(o); return o
def ball(c, r, ax=None, n=20, k=12):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); b = np.linspace(-np.pi / 2, np.pi / 2, k + 1); v = np.stack([np.cos(b)[:, None] * np.cos(a)[None], np.cos(b)[:, None] * np.sin(a)[None], np.sin(b)[:, None].repeat(n, 1)], -1).reshape(-1, 3) * np.asarray(r); v = v if ax is None else v @ np.asarray(ax).T
    return v + np.asarray(c), np.array([[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(k) for j in range(n)])
def join(P):
    V, F, k = [], [], 0
    for v, f in P: V.append(v); F.append(f + k); k += len(v)
    return np.concatenate(V), np.concatenate(F)
hh = lambda a, b, c: H0 + HX @ np.array([a, b, c], float)
def quat_blend(A, B, f):
    a, b = Matrix(A.tolist()).to_quaternion(), Matrix(B.tolist()).to_quaternion(); return np.array(a.slerp(b, f).to_matrix())
class Skin:
    def __init__(s, o, W):
        s.o = o; n = len(W); k = np.argsort(-W, axis=1)[:, :4]; w = np.take_along_axis(W, k, 1); s.k = k; s.w = (w / w.sum(1, keepdims=True)).astype(np.float32); v = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", v); s.v = v.reshape(-1, 3).copy()
    def pose(s, M, T, extra=None):
        A = np.concatenate([M, T[:, :, None]], 2).astype(np.float32); out = np.zeros_like(s.v)
        for q in range(4): B = A[s.k[:, q]]; out += s.w[:, q:q + 1] * (np.einsum("nij,nj->ni", B[:, :, :3], s.v) + B[:, :, 3])
        if extra is not None: out += extra
        s.o.data.vertices.foreach_set("co", out.ravel()); s.o.data.update(); return out
class Dog3:
    def __init__(s, collection=None, fly=1.0):
        global col
        col = collection; fur = principled("dogfur", .42, .30); s.skin = Skin(mesh("Dog skin", Z["v"], Z["F"], principled("dogskin", .8, .2), Z["C"] * .55, True), Z["W"]); s.fur = Skin(mesh("Dog fur", Z["fv"], Z["fF"], fur, Z["fC"]), Z["fW"]); bn = principled("dogbandana", .85, .15, (.360, .072, .012)); s.band = Skin(mesh("Dog bandana", Z["bv"], Z["bF"], bn, None, True), Z["bW"])
        ey = [ball(hh(x * .0268, .0800, .0085), (.0098, .0098, .0098)) for x in (-1, 1)]; s.head = [mesh("Dog eyes", *join(ey), principled("dogeye", .06, .6, (.020, .010, .005), coat=1.0), None, True)]
        s.head.append(mesh("Dog nose", *join([ball(hh(0, .1800, -.0030), (.0138, .0100, .0100), HX), ball(hh(.0072, .1800, -.0045), (.0078, .0098, .0080), HX), ball(hh(-.0072, .1800, -.0045), (.0078, .0098, .0080), HX)]), principled("dognose", .38, .4, (.007, .007, .0075)), None, True))
        # tongue out on his right side, blown back
        q = np.linspace(0, 1, 14); cl = np.stack([np.interp(q, [0, .25, .6, 1], [.002, .012, .026, .036]), np.interp(q, [0, .25, .6, 1], [.105, .142, .140, .112]), np.interp(q, [0, .25, .6, 1], [-.026, -.030, -.046, -.060])], 1); wd = np.interp(q, [0, .5, .85, 1], [.012, .0125, .010, .003]); a = np.linspace(-1, 1, 7); tv = np.array([[c[0] + w * x * .55, c[1] + w * x * .55, c[2] - .004 * (1 - x * x) + w * abs(x) * .22] for c, w in zip(cl, wd) for x in a]); tv = H0 + tv @ HX.T; s.head.append(mesh("Dog tongue", np.concatenate([tv, tv - HX[:, 2] * .003]), np.concatenate([np.array([[i * 7 + k, i * 7 + k + 1, (i + 1) * 7 + k + 1, (i + 1) * 7 + k] for i in range(13) for k in range(6)]) + o_ for o_ in (0, 98)]), principled("dogtongue", .30, .5, (.42, .095, .10)), None, True))
        r = np.random.default_rng(3); ev, ef, fv, ff, n0 = [], [], [], [], 0
        for x in (-1, 1):                          # half raised ears, tips folded over; in the air they fly up and back
            b = np.linspace(0, 1, 16); dirs = np.stack([np.interp(b, [0, .45, .7, 1], [x * .42, x * .46, x * .62, x * .66]), np.interp(b, [0, .45, .7, 1], [-.42, -.50, -.80 * fly + .4 * (1 - fly), -.72 * fly + .55 * (1 - fly)]), np.interp(b, [0, .45, .7, 1], [.90, .80, .12, -.38 * fly - .60 * (1 - fly)])], 1); dirs /= np.linalg.norm(dirs, axis=1)[:, None]; cen = np.array([x * .0355, .018, .044]) + np.concatenate([[[0, 0, 0]], np.cumsum(dirs[:-1], 0)]) * .086 / 15; wdt = .0300 * (1 - b ** 1.7) ** .75 + .0030; sd = np.stack([np.full(16, x * .80), np.full(16, .58), np.full(16, -.12)], 1); sd /= np.linalg.norm(sd, axis=1)[:, None]
            g = np.array([cen[i] + sd[i] * wdt[i] * c_ + np.array([x * .45, -.85, .1]) * (.011 * (1 - c_ * c_) * (1 - .8 * b[i])) for i in range(16) for c_ in np.linspace(-1, 1, 9)]); F_ = np.array([[i * 9 + k, i * 9 + k + 1, (i + 1) * 9 + k + 1, (i + 1) * 9 + k] for i in range(15) for k in range(8)]); ev.append(g); ef.append(F_ + n0); n0 += len(g)
            m = 9000; i_ = r.integers(0, 15, m); c_ = np.sign(r.uniform(-1, 1, m)) * r.random(m) ** .6; f_ = r.random(m); k0 = np.clip(((c_ + 1) * 4).astype(int), 0, 7); p = g.reshape(16, 9, 3); X = p[i_, k0] * (1 - f_)[:, None] + p[i_ + 1, k0] * f_[:, None] + (p[i_, k0 + 1] - p[i_, k0]) * ((c_ + 1) * 4 - k0)[:, None]; sg = r.choice([-1, 1], m); d = dirs[i_] * .8 + sd[i_] * c_[:, None] * .75 + np.array([x * .45, -.85, .1]) * (sg * .32)[:, None] + r.normal(0, .18, (m, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; L = (.010 + .014 * np.abs(c_) ** 3) * r.uniform(.6, 1.2, m); w_ = np.cross(d, r.normal(0, 1, (m, 3))); w_ /= np.linalg.norm(w_, axis=1)[:, None]; fv.append(np.stack([X - w_ * .0003, X + w_ * .0003, X + d * L[:, None]], 1).reshape(-1, 3))
        ev = H0 + np.concatenate(ev) @ HX.T; s.head.append(mesh("Dog ears", ev, np.concatenate(ef), principled("dogear", .8, .2, (.016, .014, .014)), None, True)); fv = H0 + np.concatenate(fv) @ HX.T; s.head.append(mesh("Dog ear fur", fv, np.arange(len(fv)).reshape(-1, 3), fur, np.repeat(np.array([[.011, .0105, .0105]]) * np.random.default_rng(1).uniform(.6, 1.5, (len(fv) // 3, 1)), 3, 0)))
        s.obs = [s.skin.o, s.fur.o, s.band.o] + s.head
    def leap(s, k):
        """pose at recording picture k (976..1044, may be a fraction)"""
        x = np.clip(k - LEAP0, 0, len(LQ) - 1.001); i = int(x); f = x - i; return LQ[i] * (1 - f) + LQ[i + 1] * f, np.stack([quat_blend(LM[i, b], LM[i + 1, b], f) for b in range(len(BN))])
    def air(s, ph, u):
        """stretched flight: the recorded gallop near the end of its stride (ph .80 .. 1.09), hind legs streaming back, front legs reaching (u = share of the flight)"""
        x = 24 * ((ph - .5) % 1.0 + .5); i = int(x); f = x - i; Q = GQ[i] * (1 - f) + GQ[i + 1] * f; M = np.stack([quat_blend(GM[i, b], GM[i + 1, b], f) for b in range(len(BN))]); Q[:, 0] -= (Q[BI["Hips"], 0] + Q[BI["Neck"], 0]) / 2; e = math.sin(math.pi * min(max(u, 0), 1)) ** .8; late = min(max((u - .55) / .45, 0), 1)
        def turn(bone, kids, deg):
            a = math.radians(deg); R = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); p = Q[BI[bone]].copy()
            for b in (bone,) + kids: k = BI[b]; Q[k] = p + R @ (Q[k] - p); M[k] = R @ M[k]
        for sd, w in (("Left", 1.0), ("Right", .82)):
            turn(sd + "UpLeg", (sd + "Leg", sd + "Foot"), -24 * e * w * (1 - .7 * late)); turn(sd + "Leg", (sd + "Foot",), -9 * e * w * (1 - .5 * late)); turn(sd + "Foot", (), -26 * e * w)
            turn(sd + "Arm", (sd + "ForeArm", sd + "Hand"), 13 * e * w); turn(sd + "Hand", (), -16 * e * (1.4 - w))
        turn("Neck", ("Head",), 5 * e); turn("Tail", ("Tail1",), -50 * e * (1 - .75 * late)); turn("Tail1", (), -10 * e)
        d_ = Q[BI["Tail1"]] - Q[BI["Tail"]]; z_ = -math.atan2(d_[0], -d_[1]) * .85 * min(1, 1.4 * e); R = np.array([[math.cos(z_), -math.sin(z_), 0], [math.sin(z_), math.cos(z_), 0], [0, 0, 1]]); p = Q[BI["Tail"]].copy(); Q[BI["Tail1"]] = p + R @ (Q[BI["Tail1"]] - p); M[BI["Tail"]] = R @ M[BI["Tail"]]; M[BI["Tail1"]] = R @ M[BI["Tail1"]]          # streams straight back, not to the side
        return Q, M
    def pose(s, Q, M, world, flutter=0.0):
        """Q, M: joints and turns in the dog's frame; world: 4x4"""
        Wd = np.array(world); Rw, tw = Wd[:3, :3], Wd[:3, 3]; M2 = np.einsum("ab,jbc->jac", Rw, M); Q2 = Q @ Rw.T + tw; T = Q2 - np.einsum("jab,jb->ja", M2, REST)
        for k in (s.skin, s.band, s.fur): k.pose(M2, T)
        b = BI["Head"]; m = np.eye(4); m[:3, :3] = M2[b]; m[:3, 3] = T[b]
        for o in s.head: o.matrix_world = Matrix(m.tolist())
    def show(s, on):
        for o in s.obs: o.hide_render = not on
