"""Petals lit from inside and small stones that ride the smoke up into the roof hole, 21 to 28 s."""
import bpy
import numpy as np
from nodes import G, V, material, finish
import jewels, petals, thin
from dust import attr, named, tree


def glow_petal(k, col):
    m, g = material(f"air glow petal {k}"); q = g.attr("pt"); vein = g.noise(g.vec(q.y * 9.0 / (q.x + .35), q.x * 1.4, k * 7.0), 1.0, 2, .6); h = g.attr("h", "Fac", "INSTANCER"); lit = .30 + 1.25 * thin.pulses(g, h); c = g.mix(tuple(col), (1.0, .90, .72), g.step(.3, 1.0, q.x) * .55) * (.6 + .8 * vein)
    finish(g, g.add(g.blend(g.surface("ShaderNodeBsdfPrincipled", Base_Color=c, Roughness=.4), g.surface("ShaderNodeBsdfTranslucent", Color=c), .5), g.surface("ShaderNodeEmission", Color=c, Strength=lit * .75))); m.cycles.emission_sampling = "NONE"; return m


def build(n=120, seed=8):
    lib = bpy.data.collections.new("air riders lib"); ms = []
    for k, c in enumerate(((1.0, .42, .12), (1.0, .25, .32), (.98, .66, .22))):
        m = glow_petal(k, c); ms.append(m); lib.objects.link(petals.petal(f"air ride {k:02d}", m, .32, .7, .3))
    for k, (name, shape) in enumerate((("citrine", jewels.brilliant()), ("garnet", jewels.rose()), ("emerald", jewels.step_cut()), ("sapphire", jewels.brilliant()))):
        m = jewels.stone_material(f"ride {name}", *jewels.STONES[name]); ms.append(m); lib.objects.link(jewels.hull(f"air ride {k + 3:02d} {name}", shape, m))
    r = np.random.default_rng(seed); s = r.random((n, 3)); kind = r.choice(7, n, p=(.2, .2, .2, .1, .1, .1, .1)); size = np.where(kind < 3, r.uniform(.050, .090, n), r.uniform(.014, .026, n)); m = bpy.data.meshes.new("air riders"); m.from_pydata(np.zeros((n, 3)).tolist(), [], []); attr(m, "seed3", "FLOAT_VECTOR", s); attr(m, "size", "FLOAT", size); attr(m, "which", "FLOAT", kind); o = bpy.data.objects.new("air riders", m)
    t, g, geo, out = tree("air riders"); T = g.val("time"); seed_, sz, which = named(g, "seed3"), named(g, "size", "FLOAT"), named(g, "which", "FLOAT"); tight = g.val("tight", 0.0)
    h = g.fract(seed_.x + (T - 20.7) * (.050 + .030 * seed_.y) + tight * .32); p = thin.helix(g, h, g.floor(seed_.z * 11.0) / 11.0, .5, T); up = g.val("column up", 1.0); size_ = sz * g.val("column", 0.0) * g.step(.03, .14, h) * g.step(1.0, .93, h) * g.step(up, up - .08, h); turn = seed_ * 6.2832 + g.vec(T * (.9 + seed_.y), T * (seed_.x - .5) * 2.2, T * 1.1)
    from thin import store
    sp = g.new("GeometryNodeSetPosition"); g.l.new(geo, sp.inputs["Geometry"]); g.put(sp.inputs["Position"], p); st = store(g, sp.outputs[0], "h", h, "FLOAT"); info = g.new("GeometryNodeCollectionInfo"); info.inputs["Collection"].default_value = lib; info.inputs["Separate Children"].default_value = True; info.inputs["Reset Children"].default_value = True
    mp = g.new("GeometryNodeMeshToPoints"); g.l.new(st, mp.inputs["Mesh"]); ins = g.new("GeometryNodeInstanceOnPoints"); g.l.new(mp.outputs[0], ins.inputs["Points"]); g.l.new(info.outputs[0], ins.inputs["Instance"]); ins.inputs["Pick Instance"].default_value = True; g.put(ins.inputs["Instance Index"], which); g.put(ins.inputs["Rotation"], turn); g.put(ins.inputs["Scale"], g.vec(size_, size_, size_)); g.l.new(ins.outputs[0], out)
    o.modifiers.new("air riders", "NODES").node_group = t; return o, ms
