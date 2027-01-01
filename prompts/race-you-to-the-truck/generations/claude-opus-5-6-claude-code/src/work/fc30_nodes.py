"""fc30_nodes.py: helpers for materials and bending meshes (three shape keys, one for each instant)"""
import bpy, numpy as np
L = "/root/collie/lib/"
_sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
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
