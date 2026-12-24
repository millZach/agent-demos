"""The material of her hair: roots dark, ends pale and dry, the shine broken into short pieces. dress(o, kind) puts it on a hair object that has the attribute `tone` (one number a hair)."""
import bpy, math
from world import G, material
RAMP = [(0, (.0125, .0046, .0022)), (.40, (.0390, .0142, .0062)), (.70, (.0780, .0305, .0138)), (1, (.1650, .0750, .0370))]


def make(name="girl_hair2", light=.90, root=.42, ends=.20, rough=.11):
    """light: all of it lighter or darker. root: how dark it is where it grows. ends: how much of the pale dry colour the ends take on. rough: how broad the shine is where it is smoothest"""
    m, g = material(name); b = g.add("ShaderNodeBsdfHairPrincipled", model="CHIANG", parametrization="COLOR"); I = g.add("ShaderNodeHairInfo"); s = I.outputs["Intercept"]; ran = I.outputs["Random"]; p = g.add("ShaderNodeNewGeometry").outputs["Position"]
    n, _ = g.noise(p, 95., 3, .6); q, _ = g.noise(g.v("ADD", g.v("SCALE", p, scale=1.), g.xyz(g.m("MULTIPLY", ran, .9), g.m("MULTIPLY", ran, 1.7), 0.)), 210., 2, .5)          # n: patches of a whole lock, q: every hair by itself, a few millimetres long
    c = g.ramp(g.attr("tone"), [(a, tuple(x * light for x in k)) for a, k in RAMP]); c = g.mix(g.ramp(s, [(.0, 1.), (.42, 0.)]), c, g.mix(1., c, (root, root * .94, root * .90), "MULTIPLY")); c = g.mix(g.m("MULTIPLY", g.ramp(s, [(.45, 0.), (1., 1.)]), ends), c, tuple(light * x for x in (.105, .050, .026))); c = g.mix(.75, c, g.mix(1., c, g.ramp(q, [(.30, .60), (.70, 1.48)]), "MULTIPLY")); g.put(b.inputs["Color"], c)
    ro = g.m("ADD", rough, g.m("ADD", g.m("MULTIPLY", g.ramp(s, [(.4, 0.), (1., 1.)]), .09), g.m("MULTIPLY", g.ramp(q, [(.32, 0.), (.68, 1.)]), .12))); g.put(b.inputs["Roughness"], ro); g.put(b.inputs["Radial Roughness"], g.m("ADD", g.m("MULTIPLY", ro, .5), .20)); g.put(b.inputs["Coat"], g.m("MULTIPLY", g.ramp(n, [(.38, 0.), (.62, .30)]), g.ramp(s, [(.3, 1.), (.95, .2)])))
    g.put(b.inputs["Offset"], g.m("MULTIPLY_ADD", q, math.radians(9.), math.radians(-2.))); b.inputs["IOR"].default_value = 1.55; [setattr(b.inputs[k], "default_value", x) for k, x in (("Random Roughness", .35), ("Random Color", .15)) if k in b.inputs]; g.out(b.outputs[0]); return m


def dress(o, **kw): o.data.materials.clear(); o.data.materials.append(make(o.name + "2", **kw))


def lamp(k=.45, names=("girl_hair", "girl_wisps", "girl_temple", "girl_baby")):
    """The reading lamp behind her shines through her hair and makes it as bright as her face (nine tenths of the light on the locks behind her ear come from it). Her hair gets only the share k of it, everything else (wall, sweater, the
    rim on her hand) stays as it was. After everything is loaded, and again whenever a hair object was made new"""
    hair = [bpy.data.objects[n] for n in names if n in bpy.data.objects]; end = " for her hair"
    for o in [o for o in bpy.data.objects if o.type == "LIGHT" and o.name.startswith("reading lamp") and not o.name.endswith(end)]:
        q = bpy.data.objects.get(o.name + end)
        if not q: q = o.copy(); q.data = o.data.copy(); q.name = o.name + end; [c.objects.link(q) for c in o.users_collection]
        q.data.energy = o.data.energy * k
        for l, state in ((o, "EXCLUDE"), (q, "INCLUDE")):
            c = bpy.data.collections.new(f"{l.name}: her hair"); [c.objects.link(h) for h in hair]; l.light_linking.receiver_collection = c
            for x in c.collection_objects: x.light_linking.link_state = state
    print(f"hair: {k:.2f} of the reading lamp reaches it", flush=True)
