"""What the lace turns into from 14.015 s on: small thin petals that let go of the threads, float up a little, then fall and flutter to the floor."""
import math
import bpy
import numpy as np
from nodes import G, V, material, finish
import lace
from dust import attr, named, tree


def petal(name, mat, w, curl, twist):
    u, v = np.meshgrid(np.linspace(0, 1, 9), np.linspace(-1, 1, 7), indexing="ij"); half = w * np.sin(np.pi * np.clip(u, 0, 1) ** .62) ** .75 + .02
    x = v * half; y = u - .5; z = curl * (u - .35) ** 2 + .22 * x * x / (w * w) * w + twist * x * (u - .5) + .015 * np.sin(v * 9 + u * 4) * u
    p = np.stack([x, y, z], -1).reshape(-1, 3); f = [(i * 7 + j, i * 7 + j + 1, i * 7 + j + 8, i * 7 + j + 7) for i in range(8) for j in range(6)]; m = bpy.data.meshes.new(name); m.from_pydata(p.tolist(), [], f); attr(m, "pt", "FLOAT_VECTOR", np.stack([u, v, u * 0], -1).reshape(-1, 3)); m.polygons.foreach_set("use_smooth", [True] * len(f)); m.materials.append(mat); return bpy.data.objects.new(name, m)


def petal_material(k, base, tip):
    m, g = material(f"air petal {k}"); q = g.attr("pt"); u, v = q.x, q.y; r = V(g, g.new("ShaderNodeObjectInfo").outputs["Random"], "f"); vein = g.noise(g.vec(v * 9.0 / (u + .35), u * 1.4, r * 40.0), 1.0, 2, .6); c = g.mix(tuple(base), tuple(tip), g.step(.05, .9, u + (vein - .5) * .3)) * (.86 + .28 * vein) * (.85 + .3 * r)
    n = g.bump(vein, .0004, .6); front = g.surface("ShaderNodeBsdfPrincipled", Base_Color=c, Roughness=.42, Sheen_Weight=.25, Normal=n); back = g.surface("ShaderNodeBsdfTranslucent", Color=c * 1.05, Normal=n); finish(g, g.blend(front, back, .48)); return m


def build(n=420, seed=3):
    lib = bpy.data.collections.new("air petals lib"); cols = [((.95, .72, .60), (.98, .86, .84)), ((.98, .60, .14), (1.0, .82, .46)), ((.90, .30, .42), (.98, .70, .74)), ((.62, .66, .98), (.88, .90, 1.0))]; k = 0
    for i, c in enumerate(cols):
        m = petal_material(i, *c)
        for w, curl, tw in ((.34, .55, .3), (.26, .85, -.4)):
            lib.objects.link(petal(f"air petal {k:02d}", m, w, curl, tw)); k += 1
    L = lace.ribbons(); r = np.random.default_rng(seed); i = r.choice(len(L["was"]), n, replace=False); c = L["was"][i]; s = r.random((n, 3)); d = np.linalg.norm(c - lace.EYE, axis=1); size = (.007 + .010 * r.random(n) ** 1.6) * np.clip(d / 1.2, .45, 1.0); on = 14.05 + .95 * r.random(n) ** 1.2; out_ = c - L["was_mid"][i]; out_ /= np.linalg.norm(out_, axis=1, keepdims=True) + 1e-3
    m = bpy.data.meshes.new("air petals"); m.from_pydata(c.tolist(), [], []); attr(m, "home", "FLOAT_VECTOR", c); attr(m, "seed3", "FLOAT_VECTOR", s); attr(m, "out", "FLOAT_VECTOR", out_); attr(m, "size", "FLOAT", size); attr(m, "on", "FLOAT", on); o = bpy.data.objects.new("air petals", m)
    t, g, geo, out = tree("air petals"); T = g.val("time"); home, seed_, sz, on_, way = named(g, "home"), named(g, "seed3"), named(g, "size", "FLOAT"), named(g, "on", "FLOAT"), named(g, "out"); a = g.max(T - on_, 0.0)
    fall = g.max(a - .55, 0.0); drop = .40 * (fall - (1.0 - g.exp(fall * -1.8)) / 1.8) * (.75 + .5 * seed_.x); wob = a * (3.2 + 1.8 * seed_.y) + seed_.z * 40.0; amp = g.step(.4, 1.6, a)
    p = home + way * (.22 * (1.0 - g.exp(a * -1.4))) + g.vec(g.sin(wob) * .055 * amp + (seed_.x - .5) * .10 * a, g.cos(wob * .8) * .040 * amp - .03 * a, .15 * (1.0 - g.exp(a * -2.2)) + g.sin(wob * 2.0) * .010 * amp - drop)
    low = p.z < .012; p = g.vec(p.x, p.y, g.max(p.z, .012)); size_ = sz * g.step(0.0, .45, T - on_) * (1.0 - g.step(0.0, .8, a - 3.6 - seed_.y * .9))
    still = 1.0 - g.step(.14, .015, p.z); turn = g.vec((g.sin(wob) * .9 + seed_.x * 5.0) * still, (g.cos(wob * .8) * .8 + seed_.y * 4.0) * still, seed_.z * 6.28 + a * (seed_.x - .5) * 3.0 * still)
    sp = g.new("GeometryNodeSetPosition"); g.l.new(geo, sp.inputs["Geometry"]); g.put(sp.inputs["Position"], p); info = g.new("GeometryNodeCollectionInfo"); info.inputs["Collection"].default_value = lib; info.inputs["Separate Children"].default_value = True; info.inputs["Reset Children"].default_value = True
    mp = g.new("GeometryNodeMeshToPoints"); g.l.new(sp.outputs[0], mp.inputs["Mesh"]); ins = g.new("GeometryNodeInstanceOnPoints"); g.l.new(mp.outputs[0], ins.inputs["Points"]); g.l.new(info.outputs[0], ins.inputs["Instance"]); ins.inputs["Pick Instance"].default_value = True
    ix = g.new("FunctionNodeRandomValue", data_type="INT"); [q for q in ix.inputs if q.name == "Max" and q.enabled][0].default_value = k - 1; g.l.new([q for q in ix.outputs if q.enabled][0], ins.inputs["Instance Index"]); g.put(ins.inputs["Rotation"], turn); g.put(ins.inputs["Scale"], g.vec(size_, size_, size_) * 2.0); g.l.new(ins.outputs[0], out)
    o.modifiers.new("air petals", "NODES").node_group = t; return o
