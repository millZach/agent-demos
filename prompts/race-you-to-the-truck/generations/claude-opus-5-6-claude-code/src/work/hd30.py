"""hd30.py: heads of the two riders (skin, eyes, teeth, hair, helmet, glasses) with acting.
  import hd30;  h = hd30.Head("woman", col);  h.pose(j, k, H, N)      j = instant 0,1,2 (scene frames), k = step of the film clock (120 a second)
  H: head -> world, origin at the joint between neck and head, +y where the face points, +x to the person's right, +z up;  N: same for the base of the neck (between the shoulders)
  rest place of N seen from H: hd30.NECK[who] (metres)."""
import bpy, os, math, numpy as np
from mathutils import Matrix, Vector, Quaternion
L = "/root/collie/lib/"
NECK = {"woman": (0., -.0416, -.1162), "man": (0., -.0318, -.0988)}
_sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
# ---------------------------------------------------------------- node helper
class NT:
    def __init__(s, m): m.use_nodes = True; s.nt = m.node_tree; s.b = s.nt.nodes.get("Principled BSDF"); s.out = s.nt.nodes["Material Output"]
    def n(s, t, inp=None, **kw):
        q = s.nt.nodes.new("ShaderNode" + t)
        for a, v in kw.items(): setattr(q, a, v)
        for a, v in (inp or {}).items():
            i = q.inputs[a]
            if hasattr(v, "is_output") or hasattr(v, "links"): s.nt.links.new(v, i)
            else: i.default_value = v
        return q
    def l(s, a, b): s.nt.links.new(a, b)
    def math(s, op, a, b=0., c=0., clamp=False): q = s.n("Math", {0: a, 1: b, 2: c}, operation=op, use_clamp=clamp); return q.outputs[0]
    def mix(s, f, a, b, mode="MIX"):
        q = s.n("Mix", data_type="RGBA", blend_type=mode, clamp_factor=True)
        for i, v in ((0, f), (6, a), (7, b)):
            if hasattr(v, "links"): s.l(v, q.inputs[i])
            else: q.inputs[i].default_value = v if i == 0 else (*v, 1)[:4]
        return q.outputs[2]
    def attr(s, name, vec=False, kind="GEOMETRY"): q = s.n("Attribute", attribute_name=name, attribute_type=kind); return q.outputs["Vector" if vec else "Fac"]
    def noise(s, vec, scale, detail=2., rough=.5, **k): return s.n("TexNoise", {"Vector": vec, "Scale": scale, "Detail": detail, "Roughness": rough, **k}).outputs[0]
    def ramp(s, f, a, b, lo=0., hi=1.): return s.n("MapRange", {"Value": f, 1: a, 2: b, 3: lo, 4: hi}, interpolation_type="SMOOTHSTEP").outputs[0]
    def bump(s, h, dist, strength=1., normal=None):
        q = s.n("Bump", {"Height": h, "Distance": dist, "Strength": strength})
        if normal is not None: s.l(normal, q.inputs["Normal"])
        return q.outputs[0]
def mat(name, **p):
    m = bpy.data.materials.new(name); t = NT(m)
    for k, v in p.items(): t.b.inputs[k.replace("_", " ")].default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 and k in ("Base_Color", "Specular_Tint", "Coat_Tint", "Sheen_Tint") else v
    return m, t
def img(f, data=False): i = bpy.data.images.load(L + f, check_existing=True); i.colorspace_settings.name = "Non-Color" if data else "sRGB"; return i
# ---------------------------------------------------------------- meshes that bend: three shape keys, one for each instant
def mesh(name, v, lt, lv, uv=None):
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set("co", np.asarray(v, np.float32).ravel()); me.loops.add(len(lv)); me.loops.foreach_set("vertex_index", np.asarray(lv, np.int32)); me.polygons.add(len(lt)); me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(lt)[:-1]]).astype(np.int32)); me.update(calc_edges=True); me.validate(); me.shade_smooth()
    if uv is not None: me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(uv, np.float32).ravel())
    return me
def fattr(me, name, a, dom="POINT"):
    a = np.asarray(a, np.float32); q = me.attributes.new(name, "FLOAT_VECTOR" if a.ndim == 2 else "FLOAT", dom); q.data.foreach_set("vector" if a.ndim == 2 else "value", a.ravel())
def linear(idb):
    a = idb.animation_data.action if idb.animation_data else None
    if not a: return
    for cb in (a.layers[0].strips[0].channelbags if hasattr(a, "layers") and a.layers else [a]):
        for fc in cb.fcurves:
            for p in fc.keyframe_points: p.interpolation = "LINEAR"
def threekeys(o):
    o.shape_key_add(name="Basis"); 
    for j in range(3):
        q = o.shape_key_add(name="i%d" % j)
        for f in range(3): q.value = float(f == j); q.keyframe_insert("value", frame=f)
    linear(o.data.shape_keys)
def setkey(o, j, co):
    k = o.data.shape_keys; a = np.asarray(co, np.float32).ravel(); k.key_blocks[j + 1].data.foreach_set("co", a)
    if j == 1: k.key_blocks[0].data.foreach_set("co", a)
    o.data.update_tag(); k.update_tag()
from hd30_act import weights          # expression of every step
import hd30_gear, hd30_strands
from hd30_skin import skin_material, eye_material, teeth_material, tongue_material, lash_material
class Head:
    def __init__(s, who, col, face=True):
        """face=False: no skin, mouth, teeth, eyes, brows, lashes, stubble, neck (fc30.Face draws them); helmet, straps, glasses, hair and ponytail stay"""
        s.who, s.col, s.face = who, col, face; z = np.load(L + ("hd30_%s_base.npz" % who if face else "hd30_%s_partsf.npz" % who)); s.B = B = {k: z[k] for k in z.files if not k.startswith("raw_")} if face else {}; s.names = {str(n): i for i, n in enumerate(z["names"])}
        if face: s.weights = weights
        else: import fc30_act; s.weights = fc30_act.weights          # the strap follows the jaw of fc30's face
        s.root = bpy.data.objects.new("hd30_%s" % who, None); s.root.rotation_mode = "QUATERNION"; col.objects.link(s.root); s.q = None; s.morph = []
        for p, m in (("skin", skin_material), ("eyes", eye_material), ("teeth", teeth_material), ("tongue", tongue_material), ("lash", lash_material)) if face else ():
            lt, lv, uv = B[p + "_lt"], B[p + "_lv"], B[p + "_uv"]
            if p == "skin": v_ = B["skin_v"]; n_ = NECK[who]; low = (v_[:, 2] < n_[2] + .012) & (np.hypot(v_[:, 0], v_[:, 1] - n_[1]) > .066); st = np.concatenate([[0], np.cumsum(lt)[:-1]]); go = np.logical_or.reduceat(low[lv], st); kl = np.repeat(~go, lt); lt, lv, uv = lt[~go], lv[kl], uv[kl]          # shoulders: hidden by the jacket, would come through it
            me = mesh("hd30_%s_%s" % (who, p), B[p + "_v"], lt, lv, uv); fattr(me, "rest", B[p + "_v"]); o = s.link(me); me.materials.append(m(s, me)); threekeys(o); s.morph.append((o, B[p + "_v"].astype(np.float32), B[p + "_d"], B["skin_t"].astype(np.float32) if p == "skin" else None))
            if p in ("skin", "teeth"): q = o.modifiers.new("S", "SUBSURF"); q.levels = q.render_levels = 1
        hd30_gear.build(s); hd30_strands.build(s)
    def link(s, me): o = bpy.data.objects.new(me.name, me); s.col.objects.link(o); o.parent = s.root; return o
    def pose(s, j, k, H, N, w=None):
        H, N = np.asarray(H, float), np.asarray(N, float); m = Matrix(H.tolist()); q = m.to_quaternion()
        if s.q is not None and q.dot(s.q) < 0: q.negate()
        s.q = q; s.root.location = m.to_translation(); s.root.rotation_quaternion = q; s.root.keyframe_insert("location", frame=j); s.root.keyframe_insert("rotation_quaternion", frame=j); linear(s.root)
        w = s.weights(s.who, k) if w is None else w; w = {a: v for a, v in w.items() if abs(v) > 1e-4 and a in s.names}; ii = [s.names[a] for a in w]; ww = np.array([w[a] for a in w], np.float32); M = np.linalg.inv(H) @ N; s.now = {}
        for o, v, d, t in s.morph:
            p = v + (np.tensordot(ww, d[ii], 1) if ii else 0)
            if t is not None: p = s.bend(p, t, M)
            setkey(o, j, p)
            if o.name.startswith("hd30_%s_skin" % s.who): sk = p
        for b in s.bound: b.pose(j, sk)          # brows and stubble, only with the face
        if s.pony: s.pony.pose(j, k)
    def bend(s, p, t, M):
        """t 0: rides with the base of the neck, 1: with the head"""
        o = t < .9995; q = p[o].astype(float); tt = t[o].astype(float)[:, None]; N0 = np.array(NECK[s.who]); c0 = N0 * (1 - tt); a = Matrix(M[:3, :3].tolist()).to_quaternion()
        if a.w < 0: a.negate()
        ax, an = np.array(a.axis), a.angle; al = an * (1 - tt); r = q - c0; ca, sa = np.cos(al), np.sin(al); r = r * ca + np.cross(ax, r) * sa + ax * (r @ ax)[:, None] * (1 - ca)
        n = M[:3, 3]; ln = np.linalg.norm(N0); d0 = M[:3, :3] @ (-N0 / ln) * ln; d1 = -N0; u = tt; c = (2*u**3 - 3*u**2 + 1) * n + (u**3 - 2*u**2 + u) * d0 + (u**3 - u**2) * d1; p = p.copy(); p[o] = c + r; return p
def rest_N(who, H): m = np.eye(4); m[:3, 3] = NECK[who]; return np.asarray(H, float) @ m
