"""The ship in real metres: the soap film, the girl, the window, the hull, the whole ship. 15.4 to 32.6 s. Belongs to the lead.
Built from what the others deliver: skin/film.py film(st), assets/girl.blend, cabin.blend, window.blend, hull.blend, ship/ship.py ship(st), cabin/life.py life(st), girl/move.py move(st). What is not there yet is replaced by the still version.

  tools/b src/render.py -- room 19 20 fps=30 size=960x540 spp=32 view=jpg every=10 [film=0 girl=0 ship=0]"""
from foam import *
import importlib.util, path, stage
PLACE = "room"; SPP = 128; BOUNCES = 24; S = stage.smooth
def EXPOSURE(t): return 2.8 + 1.4 * S(t, 19.4, 21.9) - 3.05 * S(t, 25.1, 28.3)                # the eye opens for the cabin and closes again in the hard sun
LAMPS = lambda t: 17. ** S(t, 25.1, 28.3)                                                     # the cabin's lamps, seen by an eye set for sunlight, would be black: they get brighter while it closes
LIGHT = lambda t: S(t, 19.5, 21.9)                                                            # how far the planet's light has moved over the girl (0 = dark cabin, 1 = lit)

def part(folder, file, fn):
    """another builder's part, or None"""
    f = f"{ROOT}/{folder}/{file}.py"
    if not os.path.exists(f): print("NOT THERE YET:", f); return None
    sys.path.insert(0, os.path.dirname(f)); s = importlib.util.spec_from_file_location(f"{folder}_{file}", f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return getattr(m, fn, None)

def cut_ring(ring):
    """the ring's far end behind the planet's night side sticks out as a loose splinter: leave it in the shadow"""
    m = ring.data.materials[0]; g = G(m); o = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"); s = o.inputs[0].links[0].from_socket; M = ring.matrix_world.inverted().to_3x3(); far = (M @ PLANET_DIR).normalized(); sh = (M @ SUN_DIR).normalized(); p = g.coord(); k = g.m("MULTIPLY", g.m("GREATER_THAN", g.v("DOT_PRODUCT", p, far), .0), g.m("LESS_THAN", g.v("DOT_PRODUCT", p, sh), -.2)); x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], k); g.l.new(s, x.inputs[1]); g.l.new(g.shader("ShaderNodeBsdfTransparent"), x.inputs[2]); g.l.new(x.outputs[0], o.inputs[0])

def dust(ring):
    """droplets of soapy water and dust in the air of the dark room: they pass for stars. None stands in front of the mirrored planet"""
    at = N_HIT * BUBBLE_R + VIEW * 4.5e-3; rng = np.random.default_rng(5); n = 1500; P = np.stack([rng.uniform(-1.6, .9, n), rng.uniform(.25, 2.6, n), rng.uniform(-.8, 1.1, n)], 1).astype(np.float32); r = (rng.lognormal(-9.05, .62, n)).astype(np.float32); nr = ring.matrix_world.to_3x3().col[2].normalized(); mid = ring.matrix_world.translation
    def on_giant(p):
        d = (Vector(p) - at).normalized(); b = at.dot(d); q = b * b - at.length_squared + BUBBLE_R ** 2
        if q <= 0: return False
        for s, sg in ((-b - q ** .5, 1), (-b + q ** .5, -1)):
            h = at + d * s; w = mirror(d, h.normalized())
            if w.angle(PLANET_DIR) < math.radians(16.1): return True
            den = w.dot(nr); t = (mid - h).dot(nr) / den if abs(den) > 1e-6 else -1
            if t > 0 and 1.2 < ((h + w * t) - mid).length / PLANET_R < 2.35: return True
        return False
    ok = np.array([not on_giant(p) for p in P]); P, r = P[ok], r[ok]; pc = bpy.data.pointclouds.new("dust"); pc.resize(len(P)); pc.attributes["position"].data.foreach_set("vector", P.ravel()); (pc.attributes.get("radius") or pc.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", r)
    m, g = material("dust"); g.out(g.shader("ShaderNodeBsdfDiffuse", Color=(.9, .88, .84))); pc.materials.append(m); o = bpy.data.objects.new("dust", pc); bpy.context.scene.collection.objects.link(o); return o

def shade(st):
    """the shadow that still lies over the cabin while we believe in a planet. A soft edge moves off her face from right to left. Only the camera sees it (straight and through the film), the light in the cabin does not change"""
    m, g = material("shade"); x, _, z = g.sep(g.coord()); n, _ = g.noise(g.coord(), 6., 3, .5); k = st.value(g.t, LIGHT); far = g.m("ADD", g.m("MULTIPLY", x, 4.), g.m("MULTIPLY", g.m("SUBTRACT", n, .5), .8)); w = g.m("MULTIPLY_ADD", g.m("SUBTRACT", g.m("MULTIPLY_ADD", k, 4.6, -2.3), g.m("MULTIPLY", far, -1.)), .4, .5, clamp=True)
    s = g.add("ShaderNodeMixShader"); g.put(s.inputs[0], g.m("SMOOTH_MIN", w, 1., .0)); g.l.new(g.shader("ShaderNodeBsdfDiffuse", Color=(0., 0., 0.)), s.inputs[1]); g.l.new(g.shader("ShaderNodeBsdfTransparent"), s.inputs[2]); g.out(s.outputs[0])
    o = mesh("shade", np.array([(-3., .064, -3.), (3., .064, -3.), (3., .064, 3.), (-3., .064, 3.)]), np.array([[0, 1, 2, 3]]), m, smooth=False); o.visible_diffuse = o.visible_glossy = o.visible_shadow = o.visible_volume_scatter = False; return o

UP = lambda t: S(t, 19.45, 20.9)                                                               # how far the cabin has come up out of the dark
LIT = ("giant", "ring", "bubble", "collar", "dust", "shade", "win_glass", "hull_glass")           # materials that never go dark
KEEP = True                                                              # what stands still stays on the card between two frames (set anew in build())
def come_up(st):
    """everything but the planet, the film and the glass is black at first and comes up together: the window's edge, the wire, the walls, her hair. So the cabin can stand there from the first picture on and nothing appears at once"""
    for m in bpy.data.materials:
        if not m.users or not m.use_nodes or m.name.startswith(LIT): continue
        g = G(m); o = next((n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.inputs[0].links), None)
        if o: s = o.inputs[0].links[0].from_socket; x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], st.value(g.t, UP)); g.l.new(g.shader("ShaderNodeBsdfDiffuse", Color=(.0, .0, .0)), x.inputs[1]); g.l.new(s, x.inputs[2]); g.l.new(x.outputs[0], o.inputs[0])

SOFT = [(0., 58.), (.15, 78.), (.40, 97.), (.62, 112.), (.78, 126.), (.90, 143.), (.97, 160.), (1., 176.)]
def still_film(st):
    """stands in for skin/film.py: the weather of still 2, further out that of still 3"""
    def pattern(g, p):
        a = stormy(g, p, "s2"); b = g.m("ADD", stormy(g, p, "s2", front=1.1, back=1.1, turn=(.1, .05), tones=SOFT), g.m("MULTIPLY", g.v("DOT_PRODUCT", p, (0, 0, 1)), -34.)); k = st.value(g.t, lambda t: S(t, 19.8, 21.6)); return g.m("MAXIMUM", g.m("ADD", g.m("MULTIPLY", a, g.m("SUBTRACT", 1., k)), g.m("MULTIPLY", b, k)), 14.)
    o = ball(pattern=pattern); o.visible_diffuse = o.visible_shadow = False; return o

def suds():
    """the floating ball of soapy water she dips the wire into, with its clump of suds"""
    c = Vector((-.132, .022, -.050)); R = .037; m, g = material("soapy water"); g.out(g.shader("ShaderNodeBsdfPrincipled", Base_Color=(.93, .97, 1.), Roughness=.0, IOR=1.33, Transmission_Weight=1.)); w = sphere(R, "water ball", m, 384); w.location = c
    co = np.empty(len(w.data.vertices) * 3, np.float32); w.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3); q = co / R; k = 1 + .035 * np.sin(2.1 * q[:, 0] + 1.3 * q[:, 2] + .7) + .022 * np.sin(3.3 * q[:, 1] - 2.2 * q[:, 0] + 1.9) + .012 * np.sin(5.2 * q[:, 2] + 2.4 * q[:, 1]); w.data.vertices.foreach_set("co", (co * k[:, None]).astype(np.float32).ravel()); w.data.update()
    f, a, b = soap_foam("cap", 4); T = Matrix.Translation(c) @ Vector((.10, -.72, .68)).normalized().to_track_quat("-Y", "Z").to_matrix().to_4x4() @ Matrix.Scale(R / .042, 4) @ Matrix.Translation((0, -.046, 0))
    for o in (a, b): o.matrix_world = T
    for o in (w, a, b): o.visible_diffuse = o.visible_shadow = False
    return w, a, b

def skin_grain(k):
    """the noise removal leaves her skin as smooth as paint. This puts a share k of the picture before it back (girl/quiet.py: grain), and keeps the layer see-through"""
    import quiet; quiet.grain(k); T = bpy.context.scene.compositing_node_group; out = next(n for n in T.nodes if n.type == "GROUP_OUTPUT"); rl = next(n for n in T.nodes if n.type == "R_LAYERS"); src = out.inputs[0].links[0].from_socket
    a, b = T.nodes.new("CompositorNodeSeparateColor"), T.nodes.new("CompositorNodeCombineColor"); T.links.new(src, a.inputs[0])
    for i in range(3): T.links.new(a.outputs[i], b.inputs[i])
    T.links.new(rl.outputs["Alpha"], b.inputs[3]); T.links.new(b.outputs[0], out.inputs[0])

HAIR = {}
def build(st, **kw):
    global KEEP; KEEP = st.t1 <= 19.3 or st.t0 >= 26.4                       # in between she moves: hair and film are new in every picture
    on = lambda k: kw.get(k, "1") != "0"; num = lambda k, d: float(kw.get(k, d)); sc = st.scene; c = sc.cycles; t0, t1 = st.t0, st.t1; planet, ring, sun = giant()
    if t0 < 25: cut_ring(ring)
    inside = t1 > 19.4                                                      # before that she is all in the dark
    c.glossy_bounces = 24 if t1 > 18.6 and t0 < 27 else (8 if inside else 2); c.max_bounces = c.transmission_bounces = 32 if t1 > 18.6 and t0 < 27 else 16
    f = on("film") and part("skin", "film", "film")
    if t0 < 30: (f or still_film)(st)
    sys.path.append(ROOT); from giant_look import look as light; new = f and light.room(planet, ring, st, f, EXPOSURE)          # the new planet, only in the bubble's two mirror pictures
    if t0 < 21.6: o = dust(ring)
    surroundings(); g_ = inside and on("girl") and load("girl"); on("hull") and load("hull")
    for o in list(bpy.data.objects):
        if o.name.startswith(("star", "stars")): bpy.data.objects.remove(o)               # the sky is a layer of its own (sky/place.py)
    sys.path.insert(0, f"{ROOT}/girl"); import quiet; quiet.planet_lamp()             # the planet's day side shines by itself with exactly the light it sends back anyway: half the grain
    if g_: import hair_mat; quiet.inside("girl", behind=.55); hair_mat.lamp(.45); quiet.on_her(num("her", .22)); quiet.edges(num("edges", .5)); quiet.calm("blanket", num("wool", .6), .45); quiet.calm("pillow ticking", num("tick", .5), .35, (.42, .42, .39))      # her hair gets less than half of the reading lamp behind her, otherwise it is as bright as her face; a little more of the planet's light on her face alone; the room darker towards the sides
    if g_ and num("skin", .3): skin_grain(num("skin", .3)); c.use_animated_seed = on("seed")          # the grain that is put back is new in every picture; with one seed it stands still on the screen, like dirt on a pane (seed=0 = as before)
    if g_ and kw.get("tree") == "off": c.use_light_tree = False              # word tree=off, NOT used: walls and shadows get 3 % darker and the glints on the station go (24 December), so the final is drawn with the tree like the preview and lead/lamps.py looks at every picture. Reason for the word: Blender 5.2.1's light tree loses light-linked lamps by chance (her hair, her face, the sun)
    if inside:
        for folder, file in (("cabin", "life"), ("girl", "move")): p = part(folder, file, file); p and p(st)
    for o in bpy.data.objects:
        if o.type == "LIGHT" and o.name not in ("sun", "hand_lamp", "planet on her face"): e = o.data.energy; st.key(o.data, "energy", lambda t, e=e: e * LAMPS(t) * max(UP(t), .002))
    if t0 < 22.0: shade(st); come_up(st); new and new.clear(UP)          # until the cabin comes up the bubble looks through the window's frame and the scratches of its panes
    if t1 > 25.2 and on("ship"): p = part("ship", "ship", "ship"); p and p(st)
    for n in ("girl_hair", "girl_wisps", "girl_temple"):
        if n in bpy.data.objects: d = bpy.data.objects[n].data; q = np.empty(len(d.points), np.float32); d.points.foreach_get("radius", q); HAIR[n] = (d, q)

def update(st, f):
    t = st.time(f)
    if t > 24.5:                                                            # single hairs are far thinner than a pixel from outside and would fade away
        for d, q in HAIR.values(): d.points.foreach_set("radius", q * (1 + 2 * S(t, 25., 28.))); d.update_tag()
