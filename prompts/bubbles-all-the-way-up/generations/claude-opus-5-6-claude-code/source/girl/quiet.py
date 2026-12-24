"""No specks in her dark hair: tells Cycles that the lamps outside never reach her.
The hull keeps the sun out, but Cycles does not know that: for nearly every sample on her hair it asks the sun first, finds it hidden, and picks the reading lamp so
rarely that each of those few samples is far too bright. The noise removal draws tiny bright lines from them, and the limit on bright samples throws lamp light away.
  import quiet; quiet.inside("girl")        after everything is loaded, before the picture is drawn
The sun and the hand lamp add exactly nothing to her (same picture to the last digit without them), so nothing is lost. The lamp behind her now has its full strength
on her: lighter hair on the right, a thin rim on her hand. Leave the cabin out of it: with it, the walls got fine scratches at 192 samples."""
import bpy
import numpy as np


def inside(*names, lamps=("sun", "hand_lamp"), behind=1.):
    """behind = how much of the reading lamp behind her (its light only, the lamp itself stays as bright to look at)"""
    for o in bpy.data.objects:
        if o.type == "LIGHT" and o.name.startswith("reading lamp"): o.data.energy *= behind
    c = bpy.data.collections.new("out of reach of the lamps outside")
    for n in names:
        if n in bpy.data.collections: c.children.link(bpy.data.collections[n])
    if not len(c.children): return []                          # an empty list would mean: lights everything
    for q in c.collection_children: q.light_linking.link_state = "EXCLUDE"
    done = [n for n in lamps if n in bpy.data.objects]
    for n in done: bpy.data.objects[n].light_linking.receiver_collection = c
    print("quiet:", done, "leave out", [k.name for k in c.children], flush=True); return done


def bright_ring(k=1., white=.62):
    """Only a proposal, see NOTES: the sun grazes the hull from the right and shines on the left inner side of the window's tunnel, between the two panes. Our ring there is nearly black. Were it
    painted white, this strip would light her from the left like a photographer's reflector. Here the strip shines by itself with exactly the light it would send back (sun x white / pi)."""
    import math
    from world import SUN, SUN_DIR, WALL_OUT, G, material
    r, y0, y1, n = .4232, -.531, -.425, 72; a = np.radians(np.linspace(112, 248, n)); v = [(r * math.cos(t), y, r * math.sin(t)) for y in (y0, y1) for t in a]; f = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]; me = bpy.data.meshes.new("bright ring"); me.from_pydata(v, [], f); o = bpy.data.objects.new("bright ring", me); bpy.context.scene.collection.objects.link(o)
    if sum(p.normal.dot((-p.center.x, 0, -p.center.z)) for p in me.polygons) < 0: me.flip_normals()
    m, g = material("bright ring"); N = g.add("ShaderNodeNewGeometry"); lit = g.m("MAXIMUM", g.v("DOT_PRODUCT", N.outputs["Normal"], tuple(SUN_DIR)), 0.); x, y, z = g.sep(N.outputs["Position"]); edge = g.m("SQRT", g.m("MAXIMUM", g.m("SUBTRACT", .2209, g.m("MULTIPLY", z, z)), 0.)); far = g.m("SUBTRACT", y, g.m("MULTIPLY", g.m("ADD", g.m("ABSOLUTE", x), edge), .17 / .96)); lit = g.m("MULTIPLY", lit, g.m("LESS_THAN", far, -.6285))          # the sun comes in over the outer lip of the ring (radius .47, y -.6285) and reaches only so far
    n_, _ = g.noise(N.outputs["Position"], 60., 4, .6); g.out(g.shader("ShaderNodeEmission", Color=g.mix(n_, (.93, .87, .77), (1., .95, .87)), Strength=g.m("MULTIPLY", lit, k * white * SUN / math.pi))); m.cycles.emission_sampling = "FRONT"; me.materials.append(m); print("quiet: bright ring", k, flush=True); return o


def planet_lamp():
    """The planet gives her nearly all of her light, but it is a plain surface with the sun on it: a ray from her skin finds it only by chance (7 times in 100), so even 400 samples stay
    grainy and the noise removal paints over pores and hairs. This gives the planet the very light it sends back anyway as its own (colour x sun x angle, with the shadow of its ring),
    and Cycles can aim at it. Same picture, far less grain (.90: measured against the old way, whose rough surface sends a little less our way)."""
    import math
    from mathutils import Vector
    from world import SUN, SUN_DIR, G
    o = bpy.data.objects["giant"]; m = o.data.materials[0].copy(); m.name = "giant lamp"; g = G(m); df = next(n for n in m.node_tree.nodes if n.type == "BSDF_DIFFUSE"); out = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"); col = df.inputs["Color"].links[0].from_socket
    s = (o.matrix_world.to_3x3().normalized().inverted() @ SUN_DIR).normalized(); p = g.coord(); x, y, z = g.sep(p); lit = g.m("MAXIMUM", g.v("DOT_PRODUCT", g.add("ShaderNodeNewGeometry").outputs["Normal"], tuple(SUN_DIR)), 0.)
    t = g.m("DIVIDE", z, -s.z); q = g.v("ADD", p, g.v("SCALE", tuple(s), scale=t)); rad = g.v("LENGTH", g.v("MULTIPLY", q, (1, 1, 0))); n1, _ = g.noise(g.xyz(rad, 0, 0), 11., 9, .72); n2, _ = g.noise(g.xyz(rad, 3, 0), 90., 4, .7)          # the ring as in world.giant
    den = g.ramp(g.m("ADD", g.m("MULTIPLY", n1, .75), g.m("MULTIPLY", n2, .25)), [(.36, .03), (.46, .55), (.56, .95), (.66, .70)]); gap = g.ramp(g.m("DIVIDE", rad, 2.6), [(.0, 0.), (.478, 0.), (.484, 1.), (.752, 1.), (.757, .02), (.775, .02), (.780, 1.), (.881, 1.), (.885, 0.)])
    shade = g.m("SUBTRACT", 1., g.m("MULTIPLY", g.m("MULTIPLY", den, gap), g.m("GREATER_THAN", t, 0.))); sun = bpy.data.objects.get("sun"); c = tuple(sun.data.color) if sun else (1, .955, .89)
    e = g.add("ShaderNodeEmission"); g.put(e.inputs["Color"], g.mix(1., col, c, "MULTIPLY")); g.put(e.inputs["Strength"], g.m("MULTIPLY", g.m("MULTIPLY", lit, shade), .90 * (sun.data.energy if sun else SUN) / math.pi)); g.l.new(e.outputs[0], out.inputs[0]); m.cycles.emission_sampling = "FRONT"
    me = o.data; n = len(me.polygons); N = np.empty(n * 3, np.float32); me.polygons.foreach_get("normal", N); day = N.reshape(-1, 3) @ np.array(s) > -.02; me.materials.append(m); me.polygons.foreach_set("material_index", day.astype(np.int32)); me.update(); print(f"quiet: the day side of the planet ({day.sum()} of {n} faces) is a lamp of its own light", flush=True); return m


FACE_ = ("girl_skin", "girl_ball_l", "girl_ball_r", "girl_iris_l", "girl_iris_r", "girl_tears", "girl_brows", "girl_lashes", "girl_down", "girl_baby", "girl_teeth", "girl_tongue")


def on_her(k=.18, names=FACE_):
    """A little more of the planet's light on her face and on nothing else (k = .18: 18 % more), so that it is the brightest place of the picture. A round lamp stands just in front of the lit half of
    the planet, as large as that half, and light linking lets only the parts of her face see it: same direction, same softness, same shadow of the window's frame. The room does not change.
    Call it after everything is loaded. Its energy can be keyed; it is no lamp of the cabin (room/place.py must not multiply it with LAMPS)."""
    import math
    from mathutils import Vector, Matrix
    from world import SUN_DIR
    P, R = bpy.data.objects["giant"].matrix_world.translation, bpy.data.objects["giant"].matrix_world.to_scale().x; eye = Vector((.004, .10, .03)); to = (eye - P).normalized(); s = (SUN_DIR - to * SUN_DIR.dot(to)).normalized(); at = P + to * R * 1.03 + s * R * .42
    l = bpy.data.lights.new("planet on her face", "AREA"); l.shape = "DISK"; l.size = 1.15 * R; l.color = (1., .80, .60); l.energy = k * HER * (at - eye).length_squared; l.cycles.use_multiple_importance_sampling = False
    o = bpy.data.objects.new(l.name, l); bpy.context.scene.collection.objects.link(o); o.matrix_world = Matrix.Translation(at) @ (eye - at).to_track_quat("-Z", "Y").to_matrix().to_4x4(); o.visible_camera = False
    c = bpy.data.collections.new("her face"); [c.objects.link(bpy.data.objects[n]) for n in names if n in bpy.data.objects]
    for q in c.collection_objects: q.light_linking.link_state = "INCLUDE"
    b = bpy.data.collections.new("what shades it"); b.objects.link(bpy.data.objects["girl_skin"])                      # only her own head: her hair does not take this light from cheek, temple and ear
    for q in b.collection_objects: q.light_linking.link_state = "INCLUDE"
    o.light_linking.receiver_collection = c; o.light_linking.blocker_collection = b; print(f"quiet: {k:.2f} more of the planet's light on {len(c.objects)} parts of her face, {l.energy:.3g} W", flush=True); return o


HER = .47                                                   # W per square metre of distance that double the planet's light on her face (measured, see NOTES)


def edges(k=.45, a=.14, b=.52, names=("cabin",), drive=None):
    """The room gets darker towards the left and right edge of the picture, as if there were less light there, so that she stands out of it. Every surface of these collections sends back less
    light the further it lies from the middle of the picture (k less at the very edge, nothing within `a` of the middle). Her face and hair, the bubble and the water are not touched.
    drive(node_tree) -> socket from 0 to 1 lets the film fade it in and out."""
    from world import G
    n = 0
    for m in {q.material for c in names if c in bpy.data.collections for o in bpy.data.collections[c].all_objects for q in o.material_slots if q.material and q.material.use_nodes}:
        g = G(m); o = next((n_ for n_ in m.node_tree.nodes if n_.type == "OUTPUT_MATERIAL" and n_.inputs[0].links), None)
        if not o: continue
        l = o.inputs[0].links[0].from_socket; x = g.sep(g.add("ShaderNodeTexCoord").outputs["Window"])[0]; r = g.add("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); g.put(r.inputs[0], g.m("ABSOLUTE", g.m("SUBTRACT", x, .5)))
        for i, q in ((1, a), (2, b), (3, 0.), (4, k)): r.inputs[i].default_value = q
        f = r.outputs[0] if drive is None else g.m("MULTIPLY", r.outputs[0], drive(m.node_tree)); d = g.add("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (0, 0, 0, 1); w = g.add("ShaderNodeMixShader"); g.put(w.inputs[0], f); g.l.new(l, w.inputs[1]); g.l.new(d.outputs[0], w.inputs[2]); g.l.new(w.outputs[0], o.inputs[0]); n += 1
    print(f"quiet: the room is {k:.2f} darker at the edges of the picture ({n} materials)", flush=True); return n


def calm(name, dark=.6, soft=.45, mean=None):
    """A striped cloth of the room pulls the eye away from her: its colours move towards their mean (soft: what is left of the contrast) and get darker (dark: what is left of the light).
    mean = the cloth's middle colour; without it the stripes of a knitted cloth are taken from its colour ramp."""
    from world import G
    m = bpy.data.materials.get(name)
    if not m: print("quiet: no material", name, flush=True); return 0
    n = 0
    if mean is None:
        for r in (q for q in m.node_tree.nodes if q.type == "VALTORGB" and q.color_ramp.interpolation == "CONSTANT"):
            e = r.color_ramp.elements; at = [x.position for x in e] + [1.]; w = [max(at[i + 1] - at[i], 0) for i in range(len(e))]; C = [tuple(x.color) for x in e]; T = sum(w) or 1; mid = [sum(c[k] * v for c, v in zip(C, w)) / T for k in range(3)]
            for x, c in zip(e, C): x.color = tuple((mid[k] + (c[k] - mid[k]) * soft) * dark for k in range(3)) + (1.,)
            n += len(e)
    else:
        g = G(m)
        for q in [q for q in m.node_tree.nodes if q.type in ("BSDF_PRINCIPLED", "BSDF_TRANSLUCENT")]:
            i = q.inputs["Base Color" if q.type == "BSDF_PRINCIPLED" else "Color"]
            if i.links: c = i.links[0].from_socket; g.put(i, g.mix(1., g.mix(1. - soft, c, tuple(mean)), (dark,) * 3, "MULTIPLY")); n += 1
    print(f"quiet: {name}: {dark:.2f} of the light, {soft:.2f} of the contrast ({n} places)", flush=True); return n


def grain(k=.3, top=.45):
    """The finest detail of skin and cloth lives in the picture before noise removal, and a picture with no grain at all looks painted. This puts a share `k` of it back.
    What a single pixel may differ from its cleaned neighbour is limited to `top` (45 %), so the bright specks of walls and hair stay away. Blender's compositor does it, before the picture curve."""
    sc = bpy.context.scene; bpy.context.view_layer.cycles.denoising_store_passes = True; T = bpy.data.node_groups.new("grain", "CompositorNodeTree"); sc.compositing_node_group = T; sc.render.use_compositing = True; T.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl, out = T.nodes.new("CompositorNodeRLayers"), T.nodes.new("NodeGroupOutput")

    def v(op, *a):
        n = T.nodes.new("ShaderNodeVectorMath"); n.operation = op
        for i, x in enumerate(a):
            if hasattr(x, "links"): T.links.new(x, n.inputs[i])
            else: n.inputs[i].default_value = x
        return n.outputs[0]
    im, raw = rl.outputs["Image"], rl.outputs["Noisy Image"]; q = v("DIVIDE", raw, v("MAXIMUM", im, (1e-5,) * 3)); q = v("MINIMUM", v("MAXIMUM", q, (1 - top,) * 3), (1 + top,) * 3)
    T.links.new(v("MULTIPLY", im, v("ADD", v("MULTIPLY", q, (k,) * 3), (1 - k,) * 3)), out.inputs[0])
