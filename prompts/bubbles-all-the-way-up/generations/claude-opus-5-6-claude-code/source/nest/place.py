"""nest, round 2: the large foam. Every wall is one layer of little bubbles that one can see through, only the seams are thick rolls of froth. Lit like still 1: the lead's cabin and window stand round it (nest/sky.py), a dark card is behind it, the light comes past its edge.
  tools/b src/render.py -- nest 60.7 60.701 fps=30 size=1920x1080 spp=64 view=jpg       Needs out/nest/ from bash nest/all.sh"""
from world import *
import json, sys
import numpy as np
from events import WHEN
PLACE = "nest"; SPP = 96; BOUNCES = 8; KEEP = True; SAMPLES = lambda t: 48 if 61. <= t < 61.2 or t >= 61.9 else 32          # 32 look like 64 and 80 (nest/noise.py); the word spp= goes before this
JOIN, POP = WHEN["nest_join"] + 57.6, WHEN["nest_pop"] + 57.6
CELL = .0034                                                               # a small bubble (4.2 mm in the place foam)
ease = lambda u: (lambda c: c * c * (3 - 2 * c))(min(max(u, 0.), 1.))
amber = lambda t: ease((t - 60.95) / .70)                                 # the light of the honey comes up ...
cabin = lambda t: 1 - ease((t - 61.35) / .75)                             # ... and the light of the cabin goes a little later: so the froth never gets dull
corner = lambda t: ease((t - 60.72) / .22) * (1 - ease((t - K["until"] + K["away"]) / K["away"]))          # froth fills the corners of the walls, so that every clear window is round (nest/round.py): comes from 3.12 to 3.34 s of the film, stays until 4.3 s, is gone softly by 4.9 s
left = lambda t: 1 - ease((t - 62.85) / .85)                                # the whole clump dissolves in the honey
EXPOSURE = lambda t: 4.4                                                   # the same as foam
D = {}; K = dict(planet=1., spark=1., milk=1., deep=.17, wet=.8, foamy=.11, core=.32, round=.95, honey=1., corner=1., fill=.30, dome=.62, crumbs=.45, until=62.50, away=.60)                            # strength of the parts (for looks: planet=0 ...); deep = so many widths of the picture behind the sharp plane the light has fallen to a half
LAMP = ((-.43, -.87, -.24), 1.), ((-.357, .19, -.914), .5)                 # towards the planet's lit half and the light strip of the cabin (nest/planet.py), and how strong

def attrs(me, **kw):
    for k, (v, dom) in kw.items():
        v = np.asarray(v, np.float32); vec = v.ndim == 2; me.attributes.new(k, "FLOAT_VECTOR" if vec else "FLOAT", dom).data.foreach_set("vector" if vec else "value", v.ravel())
def mesh(name, V, F, mat):
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32)); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
THICKER = .30                                                               # where no single little bubbles lie on a roll, its core is so much thicker
HONEY = 1.3 / 17                                                           # brightness of the honey light
def step(g, x, a, b, lo=0., hi=1.):
    n = g.add("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); g.put(n.inputs[0], x)
    for i, v in enumerate((a, b, lo, hi)): g.put(n.inputs[i + 1], v)
    return n.outputs[0]
def over(g, k, a, b): x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], k); g.l.new(a, x.inputs[1]); g.l.new(b, x.inputs[2]); return x.outputs[0]
def fresnel(g, c, lo=.02): f = g.m("ADD", lo, g.m("MULTIPLY", g.m("POWER", g.m("SUBTRACT", 1., g.m("ABSOLUTE", c), clamp=True), 5.), 1 - lo)); return g.m("DIVIDE", g.m("MULTIPLY", f, 2.), g.m("ADD", f, 1.))       # a film has two faces
def milk(g, col, n=None, through=.5):
    a, b = g.shader("ShaderNodeBsdfDiffuse", Color=col), g.shader("ShaderNodeBsdfTranslucent", Color=col)
    for s in (a, b): g.put(s.node.inputs["Normal"], n)
    return over(g, through, a, b)
FILM = [(0., (.62, .76, 1.)), (.28, (1., .97, .90)), (.50, (1., .95, .86)), (.60, (1., .66, .26)), (.70, (1., .80, .55)), (.80, (.80, .74, .98)), (.90, (.56, .78, 1.)), (1., (.95, .97, 1.))]

def sky(st, frame):
    """the lead's surroundings as one all-round picture; straight behind the foam it is dark, as if a black card stood there. From 61 s on the honey takes over: warm light from everywhere, most from the two glowing balls"""
    from stage import camera_matrix
    sc = bpy.context.scene; t = sc.world.node_tree; t.nodes.clear(); g = G(t); d = g.v("NORMALIZE", g.coord("Generated")); e = g.add("ShaderNodeTexEnvironment", image=bpy.data.images.load(f"{ROOT}/out/nest/sky.exr")); g.put(e.inputs[0], d); B = Matrix(frame); am = st.value(t, amber); p = g.add("ShaderNodeLightPath")
    look = lambda x: camera_matrix("nest", x).to_quaternion() @ Vector((0, 0, -1)); c = g.v("DOT_PRODUCT", d, joined(g, *[st.value(t, lambda x, i=i: look(x)[i]) for i in range(3)])); card = step(g, c, math.cos(math.radians(26)), math.cos(math.radians(15))); rim = g.m("MULTIPLY", step(g, c, math.cos(math.radians(92)), math.cos(math.radians(52))), 4.2)          # and round the card the cabin is lit: that makes the rims and the rolls shine
    room = g.v("SCALE", e.outputs[0], scale=g.m("MULTIPLY", g.m("ADD", 1., rim), g.m("SUBTRACT", 1., card)))
    lamp = lambda v, k, col: g.v("SCALE", col, scale=g.m("MULTIPLY", g.m("POWER", g.m("MAXIMUM", g.v("DOT_PRODUCT", d, tuple((B @ Vector(v)).normalized())), 0.), k), HONEY)); honey = g.v("SCALE", (.30, .115, .030), scale=HONEY)
    for q in (lamp((.9, .10, .35), 5., (4.6, 2.2, .60)), lamp((-.85, .15, .35), 6., (4.0, 1.75, .42)), lamp((-.1, .2, -1.), 7., (3.0, 1.2, .26)), lamp((0, 1., .15), 5., (1.6, .62, .13)), lamp((-.5, -.8, .4), 4., (.16, .20, .26))): honey = g.v("ADD", honey, q)
    b = g.shader("ShaderNodeBackground", Color=g.v("ADD", g.v("SCALE", room, scale=g.m("MULTIPLY", st.value(t, cabin), g.m("SUBTRACT", 1., g.m("MULTIPLY", p.outputs["Is Glossy Ray"], .45)))), g.v("SCALE", honey, scale=g.m("MULTIPLY", am, st.value(t, lambda t: K["honey"] * (1 - .25 * ease((t - 61.7) / .8))))))); g.put(b.node.inputs["Strength"], g.m("SUBTRACT", 1., p.outputs["Is Camera Ray"])); o = g.add("ShaderNodeOutputWorld"); g.l.new(b, o.inputs[0]); sc.world.cycles.sampling_method = "MANUAL"; sc.world.cycles.sample_map_resolution = 1024

def told(st, t): return ease((CELL * st.size[0] / st.width(t) - 1.6) / 2.4)          # can the little bubbles in the sharp plane be told apart at this moment (0 no, 1 yes)
def eye(st, m, g):
    """-> can the little bubbles be told apart here (0 melted, 1 yes), how much light comes here (1 in the sharp plane, less behind and before it), is it sharp here"""
    z = g.add("ShaderNodeCameraData").outputs["View Z Depth"]; D, W = st.value(m.node_tree, st.dist), st.value(m.node_tree, st.width); rel = g.m("DIVIDE", g.m("SUBTRACT", z, D), W); q = g.m("DIVIDE", g.m("SUBTRACT", z, D), st.value(m.node_tree, lambda t: min(K["deep"] * st.width(t), K["round"])))
    px = g.m("DIVIDE", g.m("MULTIPLY", W, z), g.m("MULTIPLY", D, float(st.size[0]))); return step(g, g.m("DIVIDE", CELL, g.m("MAXIMUM", px, 1e-7)), 1.6, 4.0), g.m("DIVIDE", 1., g.m("ADD", 1., g.m("MULTIPLY", q, q))), step(g, g.m("ABSOLUTE", rel), .22, .03)
def sparks(g, n, I, wide=1.):
    """the lamps as a skin with the direction n mirrors them: worked out, not found by chance, so they never flicker"""
    s = 0.
    for L, k in LAMP: s = g.m("ADD", s, g.m("MULTIPLY", step(g, g.v("DOT_PRODUCT", n, g.v("NORMALIZE", g.v("ADD", I, L))), math.cos(.42 * wide), math.cos(.15 * wide)), k))
    return s
def plus(g, a, col, strength): x = g.add("ShaderNodeAddShader"); g.l.new(a, x.inputs[0]); e = g.shader("ShaderNodeEmission", Color=col); g.put(e.node.inputs["Strength"], g.m("MULTIPLY", strength, g.add("ShaderNodeLightPath").outputs["Is Camera Ray"])); g.l.new(e, x.inputs[1]); return x.outputs[0]
def cells(g, p, N, near, size=CELL):
    """little bubbles side by side -> the direction of each one's skin here, distance to its edge, three random numbers"""
    _, w = g.noise(p, 150., 2, .5); p = g.v("ADD", p, g.v("SCALE", g.v("SUBTRACT", w, (.5, .5, .5)), scale=.0035)); k = 1.24 / size; v = g.add("ShaderNodeTexVoronoi", feature="F1"); g.put(v.inputs["Vector"], p); v.inputs["Scale"].default_value = k; e = g.add("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE"); g.put(e.inputs["Vector"], p); e.inputs["Scale"].default_value = k
    o = g.v("SCALE", g.v("SUBTRACT", p, v.outputs["Position"]), scale=1 / (.60 * size)); o = g.v("SUBTRACT", o, g.v("SCALE", N, scale=g.v("DOT_PRODUCT", o, N))); l2 = g.m("MINIMUM", g.v("DOT_PRODUCT", o, o), .90); n = g.v("NORMALIZE", g.v("ADD", g.v("SCALE", o, scale=near), g.v("SCALE", N, scale=g.m("SQRT", g.m("SUBTRACT", 1., l2))))); return n, e.outputs["Distance"], g.sep(v.outputs["Color"])
def warm(st, m, g, col): am = st.value(m.node_tree, lambda t: 1 - cabin(t)); x = g.add("ShaderNodeMix", data_type="RGBA"); g.put(x.inputs["Factor"], am); x.inputs[6].default_value = (1, 1, 1, 1); x.inputs[7].default_value = (1., .55, .20, 1); return g.v("MULTIPLY", col, x.outputs[2])          # sparks: later they are the honey's
def close(st, m, g, cheap, full):
    """the eye gets the full material, all other light a simple one (nobody sees the difference, and most of the work is there). At the end everything fades"""
    x = over(g, g.add("ShaderNodeLightPath").outputs["Is Camera Ray"], cheap, full); g.out(over(g, st.value(m.node_tree, left), g.shader("ShaderNodeBsdfTransparent", Color=(1, 1, 1)), x) if st.t1 > 62.8 else x)
def joined(g, a, b, c):
    x = g.add("ShaderNodeCombineXYZ"); [g.put(x.inputs[i], v) for i, v in enumerate((a, b, c))]; return x.outputs[0]
def rnd(g, x, k): return g.m("FRACT", g.m("MULTIPLY", x, k))

def skin(st):
    """one layer of little bubbles side by side: clear in the middle, whiter near the seams, where they lie over each other. The whole wall mirrors window and planet softly"""
    m, g = material("wall"); m.cycles.emission_sampling = "NONE"; geo = g.add("ShaderNodeNewGeometry"); N, I = geo.outputs["Normal"], geo.outputs["Incoming"]; p, ds, dice = g.attr("rest", "Vector"), g.attr("ds"), g.attr("dice"); near, lit, sharp = eye(st, m, g); tiny = D["tiny"]
    if not tiny: n, e, (r1, r2, r3) = cells(g, p, N, near)
    s = g.shader("ShaderNodeBsdfTransparent", Color=(.83, .855, .87))          # the eye sees through a wall with 85 %, so that it gets darker with every layer
    patch, _ = g.noise(p, 42., 4, .62); full = None
    if D["corner"]: go = st.value(m.node_tree, lambda t: K["corner"] * corner(t)); lean = g.v("SCALE", g.attr("dome", "Vector"), scale=g.m("MULTIPLY", go, K["dome"])); ds0 = ds; ds = g.m("ADD", g.m("MULTIPLY", ds, g.m("SUBTRACT", 1., go)), g.m("MULTIPLY", g.attr("rd"), go)); full = g.m("MULTIPLY", step(g, g.m("ADD", ds, g.m("MULTIPLY", g.m("SUBTRACT", patch, .5), .024)), .030, .008), go)
    pile = step(g, g.m("ADD", ds, g.m("MULTIPLY", g.m("SUBTRACT", patch, .5), .055)), .062, .002); pile = g.m("MULTIPLY", g.m("MULTIPLY", pile, pile), g.m("SQRT", lit)); crumb = 1. if tiny else g.m("ADD", 1., g.m("MULTIPLY", near, g.m("SUBTRACT", step(g, e, .34, .03, .25, 1.35), 1.))); pile = pile if tiny else g.m("MULTIPLY", pile, crumb)
    veil = g.m("MULTIPLY", patch, .034)
    if not tiny: rims = g.m("MULTIPLY", g.m("MULTIPLY", step(g, e, .085, .012), near), g.m("ADD", .05, g.m("MULTIPLY", g.m("MULTIPLY", r2, r2), .40))); veil = g.m("ADD", rims, g.m("MULTIPLY", g.m("SUBTRACT", 1., near), veil))
    k = g.m("ADD", g.m("MULTIPLY", veil, lit), g.m("MULTIPLY", pile, .50)); froth = (.70, .79, .88)
    if full:
        fine, _ = g.noise(p, 190., 3, .7); fine = step(g, fine, .30, .70, 1 - K["crumbs"], 1 + K["crumbs"]); heap = fine if tiny else g.m("ADD", g.m("MULTIPLY", fine, g.m("SUBTRACT", 1., near)), g.m("MULTIPLY", step(g, e, .02, .16, .15, 1.9), near))          # near by the froth in the corners is a heap of the same little bubbles, each with its own round light
        k = g.m("ADD", k, g.m("MULTIPLY", g.m("MULTIPLY", full, heap), K["fill"])); froth = g.v("SCALE", froth, scale=g.m("ADD", 1., g.m("MULTIPLY", full, g.m("MULTIPLY", heap, .8))))
    gone = None
    if D.get("opens"): gone = g.m("SUBTRACT", g.attr("gone"), st.value(m.node_tree, lambda t: t)); k = g.m("ADD", k, step(g, gone, .035, .005, 0., .75))          # froth gathers at the edge of the opening hole
    s = over(g, g.m("MULTIPLY", k, K["milk"], clamp=True), s, milk(g, froth, g.v("NORMALIZE", g.v("ADD", N, g.v("SCALE", g.v("SUBTRACT", n, N), scale=go))) if full and not tiny else None))
    # planet and window: every wall a little tilted and uneven, some warm, some cool, every third one so rough that nothing can be recognised
    a, b, c = rnd(g, dice, 7.13), rnd(g, dice, 31.7), rnd(g, dice, 113.1); _, w = g.noise(p, 9., 2, .5); w = g.v("ADD", g.v("SCALE", g.v("SUBTRACT", w, (.5, .5, .5)), scale=.18), g.v("SCALE", g.v("SUBTRACT", joined(g, a, b, c), (.5, .5, .5)), scale=.34)); q = g.v("NORMALIZE", g.v("ADD", g.v("ADD", N, w), lean) if full else g.v("ADD", N, w)); dull = step(g, a, .30, .36, 1., 0.)
    f = g.shader("ShaderNodeBsdfAnisotropic", Color=g.ramp(dice, FILM)); g.put(f.node.inputs["Normal"], q); g.put(f.node.inputs["Roughness"], g.m("ADD", g.m("ADD", .03, g.m("MULTIPLY", b, .07)), g.m("MULTIPLY", dull, .34))); grain = 1. if tiny else g.m("ADD", .45, g.m("MULTIPLY", r3, 1.1)); s = over(g, g.m("MULTIPLY", g.m("MULTIPLY", g.m("MULTIPLY", fresnel(g, g.v("DOT_PRODUCT", N, I), .02), g.m("ADD", .42, g.m("MULTIPLY", c, .70))), grain), K["planet"], clamp=True), s, f)
    if not tiny: s = plus(g, s, warm(st, m, g, g.ramp(r1, FILM)), g.m("MULTIPLY", g.m("MULTIPLY", sparks(g, n, I), g.m("MULTIPLY", near, sharp)), g.m("MULTIPLY", g.m("ADD", .08, g.m("MULTIPLY", g.m("MULTIPLY", r3, r3), .92)), g.m("MULTIPLY", g.m("ADD", 1., g.m("MULTIPLY", full, 1.3)), .024 * K["spark"]) if full else .024 * K["spark"])))
    if full: ds = ds0
    cheap = over(g, step(g, ds, .024, .004, .015, .30), g.shader("ShaderNodeBsdfTransparent", Color=(.965, .97, .972)), g.shader("ShaderNodeBsdfDiffuse", Color=(.70, .79, .88)))
    under = g.m("MULTIPLY", g.attr("under"), st.value(m.node_tree, lambda t: 1 - ease((t - 60.35) / .70)))          # where the sheet of the place foam lies, my wall is left away until the sheet goes: otherwise it would show double through clear bubbles
    if True: off = under if gone is None else g.m("MAXIMUM", under, g.m("LESS_THAN", gone, 0.)); none = g.shader("ShaderNodeBsdfTransparent", Color=(1, 1, 1)); s, cheap = over(g, off, s, none), over(g, off, cheap, none)
    close(st, m, g, cheap, s); return m

def roll(st):
    """the inside of the froth in the seams: whitish, uneven; deeper in the foam bluish and darker, because hardly any light gets there. c = 1 where no single little bubbles lie on it: there it is itself the froth"""
    m, g = material("roll"); m.cycles.emission_sampling = "NONE"; geo = g.add("ShaderNodeNewGeometry"); N, I = geo.outputs["Normal"], geo.outputs["Incoming"]; p = g.coord(); near, lit, sharp = eye(st, m, g); tiny = D["tiny"]; n, e, (r1, r2, r3) = (N, None, (None,) * 3) if tiny else cells(g, p, N, near); bare = lit if tiny else g.m("MULTIPLY", g.m("MAXIMUM", g.attr("c"), g.m("SUBTRACT", 1., near)), lit); clump, cv = g.noise(p, 130., 3, .65); n = g.v("NORMALIZE", g.v("ADD", n, g.v("SCALE", g.v("SUBTRACT", cv, (.5, .5, .5)), scale=g.m("MULTIPLY", bare, 2.2)))); soft = step(g, g.m("ADD", g.m("ABSOLUTE", g.v("DOT_PRODUCT", N, I)), g.m("MULTIPLY", g.m("SUBTRACT", clump, .5), 1.3)), .02, .62)
    k = g.m("MULTIPLY", g.m("ADD", g.m("ADD", .34, g.m("MULTIPLY", lit, .46)), g.m("MULTIPLY", bare, .30)), g.m("MULTIPLY", step(g, clump, .30, .62, .62, 1.05), g.m("ADD", 1., g.m("MULTIPLY", bare, g.m("SUBTRACT", soft, 1.)))), clamp=True); c = g.add("ShaderNodeMix", data_type="RGBA"); g.put(c.inputs["Factor"], lit); c.inputs[6].default_value = (.42, .52, .62, 1); c.inputs[7].default_value = (.80, .86, .91, 1); bright = g.m("ADD", K["core"], g.m("MULTIPLY", bare, 1 - K["core"])); bright = g.m("ADD", bright, g.m("MULTIPLY", bare, st.value(m.node_tree, lambda t: 1.1 - .55 * amber(t)))); w = milk(g, g.v("SCALE", c.outputs[2], scale=bright), n); s = over(g, g.m("MULTIPLY", k, K["milk"]), g.shader("ShaderNodeBsdfTransparent", Color=(.90, .92, .93)), w)
    wet = g.shader("ShaderNodeBsdfAnisotropic", Color=(1., .98, .95), Roughness=.10); g.put(wet.node.inputs["Normal"], g.v("NORMALIZE", g.v("ADD", N, g.v("SCALE", g.v("SUBTRACT", cv, (.5, .5, .5)), scale=1.1)))); s = over(g, g.m("MULTIPLY", g.m("MULTIPLY", fresnel(g, g.v("DOT_PRODUCT", N, I), .06), 2.2), g.m("MULTIPLY", bare, soft), clamp=True), s, wet)          # wet: the lamps run along it as thin broken lines
    if not tiny: s = plus(g, s, warm(st, m, g, g.ramp(r1, FILM)), g.m("MULTIPLY", g.m("MULTIPLY", sparks(g, n, I), g.m("MULTIPLY", near, lit)), g.m("MULTIPLY", r3, .022 * K["spark"])))
    close(st, m, g, over(g, .5, g.shader("ShaderNodeBsdfTransparent", Color=(.92, .94, .95)), g.shader("ShaderNodeBsdfDiffuse", Color=(.74, .81, .87))), s); return m

def ball(st):
    """one little bubble in a roll: clear, wet, the lamps once in its front and once upside down in its back. k = 0 where the little bubbles end: there they fade into the roll"""
    m, g = material("ball"); m.cycles.emission_sampling = "NONE"; s = g.attr("s"); near, lit, sharp = eye(st, m, g); k = g.m("MULTIPLY", g.attr("k"), near); e = g.add("ShaderNodeNewGeometry"); N, I = e.outputs["Normal"], e.outputs["Incoming"]; c = g.v("DOT_PRODUCT", N, I); back = g.v("SUBTRACT", g.v("SCALE", I, scale=g.m("MULTIPLY", c, 2.)), N); F = g.m("MULTIPLY", fresnel(g, c, .07), g.m("MULTIPLY", k, K["wet"]), clamp=True); a = g.add("ShaderNodeAddShader"); tint = g.ramp(s, FILM)
    for i, n in enumerate((N, back)): x = g.shader("ShaderNodeBsdfAnisotropic", Color=tint, Roughness=.03); g.put(x.node.inputs["Normal"], n); g.l.new(x, a.inputs[i])
    y = over(g, g.m("MULTIPLY", step(g, c, .50, .08, .02, K["foamy"]), k), g.shader("ShaderNodeBsdfTransparent", Color=(.95, .96, .955)), milk(g, (.74, .82, .90))); y = over(g, F, y, a.outputs[0]); y = plus(g, y, warm(st, m, g, tint), g.m("MULTIPLY", g.m("ADD", sparks(g, N, I), g.m("MULTIPLY", sparks(g, back, I, .8), .5)), g.m("MULTIPLY", k, .055 * K["spark"])))
    dim = over(g, g.m("MULTIPLY", g.attr("k"), .11), g.shader("ShaderNodeBsdfTransparent", Color=(.97, .975, .973)), g.shader("ShaderNodeBsdfDiffuse", Color=(.74, .82, .90)))          # the shadows of the little bubbles go together with them: otherwise the light would jump where a piece leaves them out
    close(st, m, g, over(g, st.value(m.node_tree, lambda t: told(st, t)), g.shader("ShaderNodeBsdfTransparent", Color=(1, 1, 1)), dim), y); return m

def tubes(st, V, seam, r, cover, mat, name="rolls", core=.62, fine=.007, sides=10):
    """the inside of the rolls: seam edges -> smooth uneven tubes"""
    u, inv = np.unique(seam, return_inverse=True); me = bpy.data.meshes.new(name); me.vertices.add(len(u)); me.vertices.foreach_set("co", V[u].astype(np.float32).ravel()); me.edges.add(len(seam)); me.edges.foreach_set("vertices", inv.reshape(seam.shape).astype(np.int32).ravel()); me.attributes.new("r", "FLOAT", "POINT").data.foreach_set("value", (r[u] * core).astype(np.float32)); me.attributes.new("c", "FLOAT", "POINT").data.foreach_set("value", cover[u].astype(np.float32)); me.update(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree"); ng.interface.new_socket("g", in_out="INPUT", socket_type="NodeSocketGeometry"); ng.interface.new_socket("g", in_out="OUTPUT", socket_type="NodeSocketGeometry"); N, L = ng.nodes, ng.links; new = lambda t, **k: (lambda n: [setattr(n, a, b) for a, b in k.items()] and n or n)(N.new(t))
    i, out, m2c, sp, res, c2m, circ, sm, at, ss = new("NodeGroupInput"), new("NodeGroupOutput"), new("GeometryNodeMeshToCurve"), new("GeometryNodeCurveSplineType", spline_type="CATMULL_ROM"), new("GeometryNodeResampleCurve"), new("GeometryNodeCurveToMesh"), new("GeometryNodeCurvePrimitiveCircle"), new("GeometryNodeSetMaterial"), new("GeometryNodeInputNamedAttribute", data_type="FLOAT"), new("GeometryNodeSetShadeSmooth")
    at.inputs[0].default_value = "r"; circ.inputs["Resolution"].default_value = sides; circ.inputs["Radius"].default_value = 1.; sm.inputs["Material"].default_value = mat; nz = new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 36.; nz.inputs["Detail"].default_value = 1.; mp = new("ShaderNodeMapRange"); [mp.inputs[a].__setattr__("default_value", b) for a, b in ((1, .3), (2, .7), (3, .72), (4, 1.35))]; mu = new("ShaderNodeMath", operation="MULTIPLY")
    for s in res.inputs:
        if s.name == "Mode": s.default_value = "Length"
        if s.name == "Length": s.default_value = fine
    L.new(i.outputs[0], m2c.inputs[0]); L.new(m2c.outputs[0], sp.inputs[0]); L.new(sp.outputs[0], res.inputs[0]); L.new(res.outputs[0], c2m.inputs["Curve"]); L.new(circ.outputs[0], c2m.inputs["Profile Curve"]); L.new(nz.outputs[0], mp.inputs[0]); L.new(at.outputs[0], mu.inputs[0]); L.new(mp.outputs[0], mu.inputs[1]); L.new(mu.outputs[0], c2m.inputs["Scale"]); c2m.inputs["Fill Caps"].default_value = True; L.new(c2m.outputs[0], ss.inputs[0]); L.new(ss.outputs[0], sm.inputs[0]); L.new(sm.outputs[0], out.inputs[0]); o.modifiers.new("t", "NODES").node_group = ng; return o, u, V[u].astype(np.float32), (r[u] * core).astype(np.float32)

def build(st, crop="", only="", **kw):
    K.update({k: float(v) for k, v in kw.items() if k in K}); D.clear(); f = f"{ROOT}/out/nest"
    if crop: r = st.scene.render; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = map(float, crop.split(","))          # only a part of the picture, for looks at full size
    z = np.load(f"{f}/foam.npz"); B = z["frame"]; sky(st, B); cy = st.scene.cycles; cy.transparent_max_bounces = 64; cy.glossy_bounces = 2; cy.diffuse_bounces = 2; cy.max_bounces = 5; X, F, wall, vi, seam = z["X"], z["F"], z["wall"], z["vi"], z["seam"]
    fade = lambda x, lo, hi: (lambda u: u * u * (3 - 2 * u))(((hi - x) / (hi - lo)).clip(0, 1))
    M = np.load(f"{f}/move.npz") if st.t1 > 60.2 else None; D["opens"] = M is not None; mv = np.zeros(len(X), bool)
    if M is not None: mv[M["ids"]] = True; mv[M["off_ids"]] = True
    D["corner"] = K["corner"] > 0 and st.t1 > 60.72 and st.t0 < K["until"]; bulge = np.load(f"{f}/round.npz") if D["corner"] else None
    # everything is built twice: what stands still (goes to the card once) and what moves or changes (small, goes there for every picture)
    # always all of the foam, also what lies outside the picture: it shades the light, and every piece must look the same as its neighbour
    dice = np.random.default_rng(3).random(len(z["WA"])); mid = np.nonzero((z["WA"] == 0) & (z["WB"] == 1))[0]; k = np.load(f"{f}/rolls.npz"); lim = k["box"]; Y = X.copy(); Y[k["ids"]] = k["S"]; there = lambda P: (lambda y: fade(y[:, 0], .8 * lim[0], lim[0]) * fade(y[:, 1], .05, .97 * lim[1]) * fade(y[:, 2], .8 * lim[2], lim[2]))(np.abs(P @ B)); count = dict(walls=0, seams=0, balls=0); few = min(st.width(t) for t in (st.t0, st.t1)) / st.size[0]; D["tiny"] = CELL / few < 1.2          # even in front, nearer to the camera, no little bubble can be told apart any more (at 2560x1440 from 61.55 s on): their pattern is left out, which saves time
    if only not in ("rolls", "tubes"):
        mat = skin(st); live = mv[vi[F]].any(1)
        for name, G_ in (("walls", F[~live]), ("walls_live", F[live])):
            if not len(G_): continue
            u, i = np.unique(G_, return_inverse=True); x = X[vi[u]]; o = mesh(name, x, i.reshape(G_.shape), mat); w = x @ B; w = np.hypot(w[:, 0], w[:, 2]) + .004 * np.sin(150 * w[:, 0] + 2) * np.sin(170 * w[:, 2]) + .003 * np.sin(370 * w[:, 0] + 1) * np.sin(330 * w[:, 2] + 2); attrs(o.data, rest=(x, "POINT"), ds=(z["ds"][vi[u]], "POINT"), dice=(dice[wall[u]], "POINT"), under=(np.isin(wall[u], mid) * fade(w, .080, .098), "POINT"), gone=(M["gone"][u] if M is not None else np.full(len(u), 1e6), "POINT")); count["walls"] += len(G_)
            if bulge: attrs(o.data, rd=(bulge["rd"][u], "POINT"), dome=(bulge["dome"][u], "POINT"))
            if name == "walls_live": D["walls"] = (o, vi[u], x.astype(np.float32))
    if only != "walls":
        mat = roll(st); q = np.abs(Y @ B); D["bare"] = bare = (1 - fade(q[:, 0], .8 * lim[0], lim[0]) * fade(q[:, 2], .8 * lim[2], lim[2])) * fade(q[:, 1], .1, .5); live = (mv[seam] | (bare[seam] < 1)).any(1) if M is not None else np.zeros(len(seam), bool)
        for name, e in (("rolls", seam[~live]), ("rolls_live", seam[live])):
            if len(e): x = tubes(st, Y, e, k["thick"] * (1 + THICKER * bare), 1 - there(Y), mat, name, fine=min(max(2 * few, .007), .02), sides=10 if few < .004 else 7); count["seams"] += len(e); D["tubes"] = x if name == "rolls_live" else D.get("tubes")
    if only not in ("walls", "tubes") and CELL / few > 1.6:
        mat = ball(st); e = z["seam"][k["e"]]; live = mv[e].any(1); s = ~live
        for name, w in (("balls", s), ("balls_live", live)):
            n = int(w.sum()); count["balls"] += n
            if not n: continue
            c = bpy.data.pointclouds.new(name); c.resize(n); c.attributes["position"].data.foreach_set("vector", k["P"][w].ravel()); (c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", k["r"][w]); c.attributes.new("s", "FLOAT", "POINT").data.foreach_set("value", k["s"][w]); c.attributes.new("k", "FLOAT", "POINT").data.foreach_set("value", there(k["P"][w]).astype(np.float32)); c.materials.append(mat); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o)
            if name == "balls_live": D["balls"] = (o, k["r"][w], e[w], k["u"][w], k["a"][w], k["b"][w])
    for o in bpy.data.objects:                                              # the wall at the origin stands .010 behind it, so that all of it belongs to the layer "back" and the suds of foam lie on it
        if o.type in ("MESH", "POINTCLOUD"): o.location = Vector(B @ [0, .010, 0])
    if M is not None: off = np.full(len(X), 1e6, np.float32); off[M["off_ids"]] = M["off"]; D.update(ids=M["ids"], t=M["t"], M=M["D"], scale=float(M["scale"]), off=off, zero=np.zeros((len(X), 3), np.float32), X=Y, last=None)
    print(count, "moving", M is not None, flush=True)

def update(st, f):
    """walls, rolls and little bubbles where they are at this moment"""
    if not any(a.startswith("spp=") for a in sys.argv): st.scene.cycles.samples = int(SAMPLES(f / st.fps))
    if "M" not in D: return
    t = f / st.fps; T, M = D["t"], D["M"]; x = min(max((t - T[0]) / (T[1] - T[0]), 0.), len(T) - 1.); q = 1 - told(st, t)
    if D["last"] == (x, q): return
    D["last"] = x, q; i = min(int(x), len(T) - 2); a = x - i; w = (-.5 * a + a * a - .5 * a ** 3, 1 - 2.5 * a * a + 1.5 * a ** 3, .5 * a + 2 * a * a - 1.5 * a ** 3, -.5 * a * a + .5 * a ** 3); go = D["zero"]; go[D["ids"]] = sum(M[j].astype(np.float32) * np.float32(v * D["scale"]) for j, v in zip((max(i - 1, 0), i, i + 1, min(i + 2, len(T) - 1)), w)); melt = lambda k: 1 - (lambda c: c * c * (3 - 2 * c))(((t - D["off"][k]) / .28).clip(0, 1))
    if D.get("walls"): o, k, X = D["walls"]; o.data.vertices.foreach_set("co", (X + go[k]).ravel()); o.data.update()
    if D.get("tubes"): o, k, X, r = D["tubes"]; b = D["bare"][k]; r = r / (1 + THICKER * b) * (1 + THICKER * np.maximum(b, q)); o.data.vertices.foreach_set("co", (X + go[k]).ravel()); o.data.attributes["r"].data.foreach_set("value", (r * melt(k)).astype(np.float32)); o.data.update(); o.update_tag()
    if D.get("balls"):
        o, r, e, u, ca, cb = D["balls"]; u = u[:, None]; A, B = D["X"][e[:, 0]], D["X"][e[:, 1]]; a, b = A + go[e[:, 0]], B + go[e[:, 1]]; d0 = B - A; d0 = d0 / (np.linalg.norm(d0, axis=1)[:, None] + 1e-12); side = np.where(np.abs(d0[:, :1]) < .8, [[1., 0, 0]], [[0, 1., 0]])
        d = b - a; d = d / (np.linalg.norm(d, axis=1)[:, None] + 1e-12); g0 = np.cross(d, side); g0 /= np.linalg.norm(g0, axis=1)[:, None] + 1e-12; h0 = np.cross(d, g0); m = np.minimum(melt(e[:, 0]), melt(e[:, 1])); P = a * (1 - u) + b * u + (g0 * ca[:, None] + h0 * cb[:, None]) * (.4 + .6 * m)[:, None]; o.data.attributes["position"].data.foreach_set("vector", P.astype(np.float32).ravel()); o.data.attributes["radius"].data.foreach_set("value", (r * m).astype(np.float32)); o.data.update_tag()
