"""Blender side: meshes, hair and materials from the .npz files."""
import bpy, math
import numpy as np


def mesh(name, V, F, attrs=None, mats=(), k=None, smooth=True):
    m = bpy.data.meshes.new(name); F = np.asarray(F); m.vertices.add(len(V)); m.vertices.foreach_set("co", np.asarray(V, np.float32).ravel()); m.loops.add(F.size); m.loops.foreach_set("vertex_index", F.astype(np.int32).ravel()); m.polygons.add(len(F)); m.polygons.foreach_set("loop_start", np.arange(0, F.size, F.shape[1], dtype=np.int32)); m.update(calc_edges=True)
    if smooth:
        m.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    for x in mats:
        m.materials.append(x)
    if k is not None:
        m.polygons.foreach_set("material_index", np.asarray(k).astype(np.int32))
    for n, a in (attrs or {}).items():
        a = np.asarray(a, np.float32)
        if a.ndim == 1:
            q = m.attributes.new(n, "FLOAT", "POINT"); q.data.foreach_set("value", a)
        elif n == "Cd":
            q = m.attributes.new(n, "FLOAT_COLOR", "POINT"); q.data.foreach_set("color", np.concatenate([a, np.ones((len(a), 1), np.float32)], 1).ravel())
        else:
            q = m.attributes.new(n, "FLOAT_VECTOR", "POINT"); q.data.foreach_set("vector", a.ravel())
    return bpy.data.objects.new(name, m)


def curves(name, S, R, tone, mat):
    n, m = S.shape[:2]; c = bpy.data.hair_curves.new(name); c.add_curves([m] * n); c.attributes["position"].data.foreach_set("vector", np.asarray(S, np.float32).ravel()); r = c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT"); r.data.foreach_set("value", np.asarray(R, np.float32).ravel()); a = c.attributes.new("tone", "FLOAT", "POINT"); a.data.foreach_set("value", np.asarray(tone, np.float32).ravel()); c.materials.append(mat); return bpy.data.objects.new(name, c)


class Nodes:
    def __init__(s, name):
        s.m = bpy.data.materials.get(name) or bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear()

    def __call__(s, kind, _out=0, _set=None, **inp):
        n = s.t.nodes.new(kind)
        for k, v in (_set or {}).items():
            setattr(n, k, v)
        for k, v in inp.items():
            i = n.inputs[int(k[1:]) if k[0] == "i" and k[1:].isdigit() else k.replace("_", " ")]
            if isinstance(v, bpy.types.NodeSocket):
                s.t.links.new(v, i)
            else:
                i.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 and i.type == "RGBA" else v
        return n.outputs[_out] if _out is not None else n

    def attr(s, name, out="Color"):
        n = s.t.nodes.new("ShaderNodeAttribute"); n.attribute_name = name; return n.outputs[out]

    def math(s, op, a, b=0., c=0.):
        return s("ShaderNodeMath", _set=dict(operation=op), i0=a, i1=b, i2=c)

    def ramp(s, x, a, b, c=0., d=1.):
        return s("ShaderNodeMapRange", Value=x, From_Min=a, From_Max=b, To_Min=c, To_Max=d)

    def noise(s, vec, scale, detail=2., rough=.5):
        return s("ShaderNodeTexNoise", Vector=vec, Scale=scale, Detail=detail, Roughness=rough)

    def mix(s, a, b, f, mode="MIX"):
        n = s.t.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = mode
        for v, i in ((f, 0), (a, 6), (b, 7)):
            if isinstance(v, bpy.types.NodeSocket):
                s.t.links.new(v, n.inputs[i])
            else:
                n.inputs[i].default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 else v
        return n.outputs[2]

    def end(s, shader, disp=None):
        o = s.t.nodes.new("ShaderNodeOutputMaterial"); s.t.links.new(shader, o.inputs[0]); return s.m


def skin(name, sss=.16, wet=.0, fine=1.):
    """Colour from the points (Cd), pores and small unevenness from noise on the rest place (rest, metres)."""
    s = Nodes(name); r = s.attr("rest", "Vector"); lip = s.attr("lip", "Fac"); a = s.noise(r, 900., 2.); b = s.noise(r, 260., 3.); c = s.noise(r, 60., 2.); h = s.math("ADD", s.math("MULTIPLY", a, .35), s.math("MULTIPLY", b, .65)); bump = s("ShaderNodeBump", Strength=.32 * fine, Distance=.0006, Height=h)
    ro = s.math("ADD", s.ramp(c, .3, .7, .40, .56), s.math("MULTIPLY", s.math("SUBTRACT", b, .5), .22)); ro = s.math("SUBTRACT", ro, s.math("MULTIPLY", lip, .12)); cd = s.attr("Cd"); cd = s.mix(cd, (.0, .0, .0), s.ramp(b, .62, .30, 0., .10))
    p = s("ShaderNodeBsdfPrincipled", _out=None, Base_Color=cd, Roughness=ro, Normal=bump, Subsurface_Weight=sss * 4, Subsurface_Radius=(1., .36, .20), Subsurface_Scale=.0050, Specular_IOR_Level=.46, Coat_Weight=.10 + wet, Coat_Roughness=.28); p.name = "Principled BSDF"; return s.end(p.outputs[0])


def plain(name, col, rough=.5, sss=0., coat=0.):
    s = Nodes(name); p = s("ShaderNodeBsdfPrincipled", _out=None, Base_Color=col, Roughness=rough, Subsurface_Weight=sss, Subsurface_Scale=.003, Coat_Weight=coat, Coat_Roughness=.06); p.name = "Principled BSDF"; return s.end(p.outputs[0])


def eye(name, iris=(.10, .045, .018)):
    """ang = degrees from the middle of the iris."""
    s = Nodes(name); a = s.attr("ang", "Fac"); v = s.attr("rest", "Vector"); n = s.noise(v, 1600., 3., .7); vein = s.noise(v, 420., 4., .65); white = s.mix((.50, .44, .39), (.46, .24, .19), s.ramp(vein, .56, .74, 0., .55)); ir = s.mix(tuple(x * .45 for x in iris), tuple(x * 1.7 for x in iris), s.ramp(n, .35, .68)); ir = s.mix(ir, (.012, .008, .006), s.ramp(a, 23., 28.5)); c = s.mix(ir, white, s.ramp(a, 27.5, 30.)); c = s.mix((.003, .003, .003), c, s.ramp(a, 9.6, 11.2)); p = s("ShaderNodeBsdfPrincipled", _out=None, Base_Color=c, Roughness=.25, Specular_IOR_Level=.3, Coat_Weight=.45, Coat_Roughness=.05); p.name = "Principled BSDF"; return s.end(p.outputs[0])


def hairmat(name, melanin=.9, red=.35, tint=None, rough=.32, grey=0., greys=(.62, .60, .56)):
    """Strand shader: melanin 0 white to 1 black. grey = share of white hairs."""
    s = Nodes(name); t = s.attr("tone", "Fac"); rnd = s.t.nodes.new("ShaderNodeHairInfo").outputs["Random"]; m = s.math("ADD", melanin, s.math("MULTIPLY", t, .10))
    if grey > 0:
        m = s.math("MULTIPLY", m, s.ramp(s.math("ADD", rnd, s.math("MULTIPLY", t, .25)), grey - .02, grey + .02, .10, 1.))
    b = s("ShaderNodeBsdfHairPrincipled", _out=None, _set=dict(parametrization="MELANIN")); b.inputs["Melanin Redness"].default_value = red; b.inputs["Roughness"].default_value = rough; b.inputs["Radial Roughness"].default_value = .45; b.inputs["Random Roughness"].default_value = .15; b.inputs["Random Color"].default_value = .12
    s.t.links.new(m, b.inputs["Melanin"]); return s.end(b.outputs[0])


HAIR = {5: dict(melanin=.93, red=.15, grey=.40), 4: dict(melanin=.99, red=.2), 6: dict(melanin=.86, red=.35, grey=.28), 3: dict(melanin=.985, red=.1, rough=.24), 7: dict(melanin=.12, red=.2, rough=.4), 2: dict(melanin=.99, red=.2), 8: dict(melanin=.50, red=.55), 9: dict(melanin=.62, red=.15, grey=.55)}
IRIS = {5: (.060, .026, .012), 4: (.045, .020, .010), 6: (.11, .065, .025), 3: (.050, .022, .012), 7: (.10, .17, .22), 2: (.040, .018, .010), 8: (.10, .15, .08), 9: (.075, .035, .015)}
