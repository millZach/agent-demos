"""Every speck of dust becomes a small turning cut stone (12 to 16 s, and 58 to 64 s): opal, garnet, citrine, emerald, sapphire."""
import math
import bpy, bmesh
import numpy as np
from nodes import G, V, material, finish
import dust, visor
from dust import attr, named, tree

STONES = dict(garnet=((.80, .02, .05), 1.78), citrine=((1.0, .52, .05), 1.60), emerald=((.03, .62, .22), 1.62), sapphire=((.04, .14, .92), 1.77))


def hull(name, pts, mat, smooth=False):
    m = bpy.data.meshes.new(name); b = bmesh.new()
    for p in pts:
        b.verts.new([float(q) for q in p])
    r = bmesh.ops.convex_hull(b, input=b.verts); bmesh.ops.delete(b, geom=list({v for v in r["geom_interior"] if isinstance(v, bmesh.types.BMVert)}), context="VERTS"); bmesh.ops.dissolve_limit(b, angle_limit=math.radians(1.5), verts=b.verts, edges=b.edges); b.to_mesh(m); b.free(); m.materials.append(mat)
    if smooth:
        m.polygons.foreach_set("use_smooth", [True] * len(m.polygons))
    return bpy.data.objects.new(name, m)


def ring(r, z, n, off=0.0, sx=1.0):
    return [(r * sx * math.cos(2 * math.pi * (k + off) / n), r * math.sin(2 * math.pi * (k + off) / n), z) for k in range(n)]


def brilliant(sx=1.0):
    return ring(.56, .30, 8, 0, sx) + ring(.80, .19, 8, .5, sx) + ring(1, .03, 16, 0, sx) + ring(1, -.03, 16, 0, sx) + ring(.52, -.42, 8, .5, sx) + ring(.05, -.80, 8, 0, sx)


def step_cut():
    def box(a, b, c, z):
        return [(sx * x, sy * y, z) for x, y in ((a, b - c), (a - c, b)) for sx in (-1, 1) for sy in (-1, 1)]
    return box(.62, .36, .12, .30) + box(.80, .54, .16, .20) + box(.95, .68, .20, .04) + box(.95, .68, .20, -.04) + box(.72, .46, .14, -.32) + box(.44, .18, .05, -.60)


def rose():
    return ring(.42, .52, 6) + ring(.82, .27, 6, .5) + ring(1, .02, 12) + ring(.92, -.08, 12) + [(0, 0, .66)]


def glint(g):
    """The sun caught in the facets: wide enough to last about ten frames, so it sparkles and never flickers."""
    D, N = g.geo("Incoming") * -1.0, g.geo("True Normal"); S = g.vec(g.val("sun x"), g.val("sun y", 1), g.val("sun z", .1)); sun = g.vec(g.val("lsun r"), g.val("lsun g"), g.val("lsun b")); low = g.vec(g.val("llow r"), g.val("llow g"), g.val("llow b"))
    R = g.vmath("REFLECT", D, N); a = g.step(.965, .9985, g.dot(R, S)); inner = g.unit(D + N * .62); b = g.step(.975, .9990, g.dot(g.vmath("REFLECT", inner, g.unit(N + (.21, -.34, .17))), S)); c = g.step(.93, .999, g.dot(g.vmath("REFLECT", inner, g.unit(N + (-.37, .11, -.28))), g.unit(S + (.12, 0, .10))))
    return (sun * .8 + low * 1.0), a, b, c


def stone_material(name, col, ior):
    m, g = material(f"air stone {name}"); light, a, b, c = glint(g); rgb = [(1, .05, .05), (.05, 1, .05), (.05, .05, 1)]; out = None
    for (w, n) in zip(rgb, (ior - .035, ior, ior + .05)):             # each colour bends a little differently: fire
        s = g.surface("ShaderNodeBsdfGlass", Color=tuple(min(1, x * (.35 + .65 * y) + x * .12) for x, y in zip(w, col)), Roughness=0.0, IOR=n); out = s if out is None else g.add(out, s)
    tint = tuple(.25 + .75 * x for x in col); body = g.math("POWER", 1.0 - g.clamp(g.abs(g.dot(g.geo("Incoming"), g.geo("True Normal")))), 1.5)
    e = light * (a * 5.0) + light * tuple(col) * (b * 6.0 + c * 1.2) + light * tint * (body * .05); finish(g, g.add(out, g.surface("ShaderNodeEmission", Color=e, Strength=1.0))); m.cycles.emission_sampling = "NONE"; return m


def opal_material():
    m, g = material("air stone opal"); light, a, b, c = glint(g); P = V(g, g.new("ShaderNodeTexCoord").outputs["Object"], "v"); N, I = g.geo("Normal"), g.geo("Incoming"); d, col, pos = g.voro(P + g.noise(P, 2.0, 1, color=True) * .5, 3.2, "F1"); f = g.clamp(g.dot(N, I))
    flash = g.fract(col.x + f * 1.3 + col.y); hue = g.ramp(flash, [(0, (.95, .10, .22)), (.2, (1.0, .52, .08)), (.4, (.20, .90, .30)), (.6, (.05, .62, .95)), (.8, (.30, .20, 1.0)), (1, (.95, .10, .22))]); on = g.step(.25, .8, g.sin(col.z * 40.0 + f * 9.0) * .5 + .5)
    p = g.surface("ShaderNodeBsdfPrincipled", Base_Color=g.mix((.78, .80, .82), hue, on * .85), Metallic=on * .35, Roughness=.12, Coat_Weight=1.0, Coat_Roughness=.02, Subsurface_Weight=.35, Subsurface_Scale=.002); finish(g, g.add(p, g.surface("ShaderNodeEmission", Color=light * hue * (on * .10) + light * (a * 4.0), Strength=1.0))); m.cycles.emission_sampling = "NONE"; return m


# close ones: degrees right, degrees up, metres from the eyes, radius in mm
NEAR = [(9, 8.5, .50, 7.5), (-3, 13, .40, 4.8), (17, 1.5, .50, 5.0), (24, 11, .30, 5.0), (1, 1, .70, 5.0), (-11, 5, .30, 4.4), (-19, 14, .52, 6.0), (-30, 6, .26, 4.6), (13, 17, .80, 5.5), (-24, -2, .60, 5.0), (32, 5, .55, 6.0), (-38, 13, .48, 5.0), (5, 20, .60, 4.0), (-14, 21, .75, 5.0), (20, -6, .42, 4.0), (-7, -4, .62, 4.2),
        (4, -26, .60, 5.0), (-15, -20, .46, 5.0), (12, -14, .38, 4.2), (-22, -12, .70, 6.0), (26, -9, .52, 5.0), (2, -11, .85, 6.0), (-5, 4, .95, 6.5), (16, 6, 1.1, 7.0), (-17, 9, 1.05, 6.0), (28, 16, .90, 6.0), (-27, 17, .85, 5.5), (7, 3.5, .34, 3.4)]


def build(n=1700):
    lib = bpy.data.collections.new("air stones"); mats = {k: stone_material(k, *v) for k, v in STONES.items()}; k = 0
    for name, shape in (("garnet", brilliant()), ("citrine", brilliant(1.35)), ("emerald", step_cut()), ("sapphire", brilliant()), ("garnet", rose()), ("citrine", step_cut()), ("sapphire", step_cut()), ("emerald", brilliant(.8))):
        lib.objects.link(hull(f"air stone {k:02d} {name}", shape, mats[name])); k += 1
    dome = [(math.cos(a) * math.cos(e), .74 * math.sin(a) * math.cos(e), .52 * math.sin(e) if e > 0 else .16 * math.sin(e)) for e in np.linspace(-1.5, 1.5, 13) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)]; op = opal_material()
    for q in range(2):
        lib.objects.link(hull(f"air stone {k:02d} opal", [(x * (1, .8)[q], y, z) for x, y, z in dome], op, True)); k += 1
    c, r = dust.homes(n, 190, 31); s = r.random((n, 3)); size = .0008 + .0052 * r.random(n) ** 3.6; d = np.linalg.norm(c - (0, .05, .82), axis=1); size *= np.clip(d / .5, .45, 1.6)
    q = np.array([(math.sin(math.radians(a)) * math.cos(math.radians(e)) * l, .05 + math.cos(math.radians(a)) * math.cos(math.radians(e)) * l, .82 + math.sin(math.radians(e)) * l) for a, e, l, _ in NEAR]); c = np.concatenate([q, c]); s = np.concatenate([np.random.default_rng(4).random((len(q), 3)), s]); size = np.concatenate([[x[3] / 1000 * 1.45 for x in NEAR], size]); near = np.r_[np.ones(len(q)), np.zeros(n)]
    m = bpy.data.meshes.new("air jewels"); m.from_pydata(c.tolist(), [], []); attr(m, "home", "FLOAT_VECTOR", c); attr(m, "seed3", "FLOAT_VECTOR", s); attr(m, "size", "FLOAT", size); attr(m, "near", "FLOAT", near); o = bpy.data.objects.new("air jewels", m)
    t, g, geo, out = tree("air jewels"); T, show = g.val("time"), g.val("jewels", 1.0); home, seed, sz, nr = named(g, "home"), named(g, "seed3"), named(g, "size", "FLOAT"), named(g, "near", "FLOAT")
    song = g.val("beat"); p = home + (dust.path(g, home, seed, T) - home) * g.mix(1.3, .14, nr) + g.vec(g.sin(song * 1.5708 + seed.x * 6.3), g.cos(song * 1.5708 + seed.y * 6.3) * .6, g.sin(song * 3.1416 + home.y * 1.6)) * g.mix(.020, .0035, nr); far = 1.0 - nr
    late = g.step(18.0, 27.0, T) * (T < 45.0); p = p + g.vec(home.x * -.35 * late, home.y * -.35 * late, late * (1.0 + 4.2 * seed.y)) * far            # they rise to the roof like the first stars
    grow = g.step(0.0, .55, T - 9.35 - seed.x * 2.1 - far * seed.z * .9); gone = g.mix(1.0 - g.step(0.0, .9, T - 13.7 - seed.y * 2.6) * (seed.x > .16), 1.0 - g.step(0.0, .8, T - 14.0 - seed.y * 1.4), nr); back = (T > 45.0) * (1.0 - g.step(0.0, .7, T - 62.9 - seed.x * .9)) * g.mix(1.0, .8, nr)
    size_ = sz * g.mix(grow * gone, back, T > 45.0) * show; turn = seed * 6.2832 + (seed - (.5, .5, .5)) * (T * 1.5) + g.vec(0, 0, T * .35)
    sp = g.new("GeometryNodeSetPosition"); g.l.new(geo, sp.inputs["Geometry"]); g.put(sp.inputs["Position"], p); info = g.new("GeometryNodeCollectionInfo"); info.inputs["Collection"].default_value = lib; info.inputs["Separate Children"].default_value = True; info.inputs["Reset Children"].default_value = True
    ins = g.new("GeometryNodeInstanceOnPoints"); mp = g.new("GeometryNodeMeshToPoints"); g.l.new(sp.outputs[0], mp.inputs["Mesh"]); g.l.new(mp.outputs[0], ins.inputs["Points"]); g.l.new(info.outputs[0], ins.inputs["Instance"]); ins.inputs["Pick Instance"].default_value = True
    ix = g.new("FunctionNodeRandomValue", data_type="INT"); [s_ for s_ in ix.inputs if s_.name == "Max" and s_.enabled][0].default_value = k - 1; g.l.new([o_ for o_ in ix.outputs if o_.enabled][0], ins.inputs["Instance Index"]); g.put(ins.inputs["Rotation"], turn); g.put(ins.inputs["Scale"], g.vec(size_, size_, size_)); g.l.new(ins.outputs[0], out)
    o.modifiers.new("air jewels", "NODES").node_group = t; return o, list(mats.values()) + [op]
