"""The giant planet and its ring: ONE light for every place. Sun, slow fall-off, warm twilight, relief of the cloud tops, haze, the ring's shadow on the globe and the globe's shadow on the ring are all computed in the shader: one sample, no lamps, no grain.

    import look; g = look.Giant(M, sun, ...); g.globe(); g.air(); g.ring()
    q = look.room(planet, ring, st, film, eye); ...; q.clear(up)      the ship: this planet in the two mirror pictures of the soap film, everything else there keeps the old one and its light

M     4x4: the planet's own axes -> world. x = the meridian in the middle of the map, z = its north; lengths in radii of the planet
sun   direction to the sun, in the world
How it works and all numbers: giant_look/NOTES.md"""
import bpy, importlib.util, json, math, os, numpy as np
from mathutils import Matrix, Vector
from kit import G, material
ROOT = os.environ.get("PLANCK", "."); SUN, SUNC = 14., (1., .955, .89); RIN, ROUT = 1.22, 2.34          # as in src/world.py; what the picture of the ring's profile covers
GAIN = .40                                                     # brightness of the globe against a white ball in the same sun
ICE, K_RING, PHASE = .46, .816, .86                            # the ring, as measured on its blocks (ring/NOTES.md)
OLD = dict(files=[f"out/ring/giant_{k}.png" for k in range(6)], wide=6144, height=None)
NEW = dict(files=["out/giant/all.png"] + [f"out/giant/all_{k}.png" for k in range(1, 6)], wide=16384, height=["out/giant/height_1.png", "out/giant/height_2.png"])
STORM = (math.cos(math.radians(5.263)) * math.cos(math.radians(32.075)), math.cos(math.radians(5.263)) * math.sin(math.radians(32.075)), math.sin(math.radians(5.263)))          # the great storm in the axes of the map (giant/FROM_SKIN.md)
TEST = dict(files=["out/ring/test/all.png"] + [f"out/ring/test/all_{k}.png" for k in range(1, 6)], wide=8192, height=["out/ring/test/height_1.png"])          # giant_look/borrow.py

def _s(x, a, b): u = np.clip((x - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
# ---------------------------------------------------------------- small helpers for shaders
def sm(g, x, a, b, lo=0., hi=1.):
    n = g.add("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); g.put(n.inputs["Value"], x)
    for k, v in (("From Min", a), ("From Max", b), ("To Min", lo), ("To Max", hi)): g.put(n.inputs[k], v)
    return n.outputs["Result"]
def many(g, op, *v):
    r = v[0]
    for x in v[1:]: r = g.m(op, r, x)
    return r
def add3(g, *v):
    r = v[0]
    for x in v[1:]: r = g.v("ADD", r, x)
    return r
def tex(g, file, uv, how="Linear", srgb=False, ext="REPEAT"):
    i = bpy.data.images.load(file if os.path.isabs(file) else f"{ROOT}/{file}", check_existing=True); i.colorspace_settings.name = "sRGB" if srgb else "Non-Color"; t = g.add("ShaderNodeTexImage", image=i, interpolation=how, extension=ext); g.put(t.inputs[0], uv); return t.outputs[0]
def grid(name, V, F, mat, M):
    V = np.asarray(V, np.float32); F = np.asarray(F, np.int32); me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32)); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.matrix_world = M; o.visible_shadow = False; return o
def ball(n, r=1.):
    k = n // 2; th = np.linspace(0, np.pi, k + 1)[:, None]; ph = np.linspace(0, 2 * np.pi, n, endpoint=False)[None]; V = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th) * np.ones_like(ph)], -1).reshape(-1, 3); i = np.arange(k)[:, None] * n; j = np.arange(n)[None]; j2 = (j + 1) % n; return V * r, np.stack([i + j, i + n + j, i + n + j2, i + j2], -1).reshape(-1, 4)

def near():
    """the two close-ups of the great storm (made by giant, read by skin/near.py)"""
    f = f"{ROOT}/skin/near.py"
    if not os.path.exists(f): return None
    q = importlib.util.spec_from_file_location("skin_near", f); m = importlib.util.module_from_spec(q); q.loader.exec_module(m); return m if m.maps() else None
def wind():
    """largest speed of the clouds in radians per second of film, or None"""
    f = f"{ROOT}/out/giant/wind.json"; return json.load(open(f))["vmax"] if os.path.exists(f) and os.path.exists(f"{ROOT}/out/giant/wind.png") else None

class Giant:
    def __init__(s, M, sun, px=36 / 35 / 2560, foot=None, st=None, mirror=False, maps=None, turn=0., gain=GAIN, relief=.0055, drift=None, film=None, punch=None):
        """px = angle of a pixel (for a direct look). foot = width of a pixel in radii of the planet, a number or a function of time (when it is seen in a mirror). turn = how far the clouds have moved round, in turns, number or function of time
        mirror = the map runs the other way round (as the real planet, whose mirror picture the map shows). relief = height of the cloud tops in radii
        drift = seconds for which the wind has carried the clouds since the painted moment, number or function of time (None: they stand still). film = (middle, radius, foot of the second planet, its colour) of the bubble, the first three functions of time: then only its two mirror pictures show this planet, for all other rays it is not there"""
        s.M, s.px, s.foot, s.st, s.mirror, s.turn, s.gain, s.relief, s.drift, s.film, s.punch = M, px, foot, st, mirror, turn, gain, relief, drift, film, punch; s.new = maps is None and os.path.exists(f"{ROOT}/{NEW['files'][0]}") or maps is NEW; s.size = M.col[0].to_3d().length; s.ax = [tuple(M.col[i].to_3d() / s.size) for i in range(3)]; q = Vector(sun).normalized(); s.S = tuple(Vector(a).dot(q) for a in s.ax); s.maps = maps or (NEW if os.path.exists(f"{ROOT}/{NEW['files'][0]}") else OLD); s.objects, s.seen, s.rays = {}, {}, None
    # ------------------------------------------------ what every shader needs
    def num(s, g, v):
        """a number, or the output of a node that follows a function of time (only if it really changes in this piece of film)"""
        if not callable(v): return v
        if v not in s.seen: s.seen[v] = {f: float(v(f / s.st.fps)) for f in s.st.grid}
        w = s.seen[v]; return s.st.value(g.t, lambda t: w[round(2 * t * s.st.fps) / 2]) if max(w.values()) - min(w.values()) > 1e-9 else next(iter(w.values()))
    def own(s, g, out="own"):
        """1 for the lens's own ray after ONE mirror in the bubble: from the near wall (nothing passed on the way), or through it, back from the far wall and out again (passed twice); 0 for every other ray. Where the ray comes from, we know to a centimetre: that keeps out her eyes, the wet wire and the ball of water.
        out="through": the same, but going to 0 while the window comes (clear()). One node group for all materials"""
        if not s.rays:
            t = s.rays = bpy.data.node_groups.new("the bubble's own rays", "ShaderNodeTree"); [t.interface.new_socket(n, in_out="OUTPUT", socket_type="NodeSocketFloat") for n in ("own", "through")]; h = G(t)
            p = h.add("ShaderNodeLightPath").outputs; e = h.add("ShaderNodeNewGeometry").outputs; T = np.linspace(s.st.t0, s.st.t1, 9); mid = np.mean([np.array(s.film[0](t_), float) for t_ in T], 0); r = float(np.mean([s.film[1](t_) for t_ in T])); q = h.v("SUBTRACT", h.v("ADD", e["Position"], h.v("SCALE", e["Incoming"], scale=p["Ray Length"])), tuple(mid))          # it moves by 2 cm in all: its middle place in this piece of film is good enough
            k = many(h, "MULTIPLY", p["Is Singular Ray"], h.m("GREATER_THAN", p["Glossy Depth"], .5), h.m("LESS_THAN", p["Glossy Depth"], 1.5), h.m("LESS_THAN", p["Transmission Depth"], 2.5), h.m("LESS_THAN", h.v("LENGTH", q), 1.4 * r), h.m("LESS_THAN", h.sep(q)[1], .45 * r)); o = h.add("NodeGroupOutput"); h.put(o.inputs[0], k); h.put(o.inputs[1], h.m("MULTIPLY", k, s.num(h, s.window)))
        return g.add("ShaderNodeGroup", node_tree=s.rays).outputs[out]
    @staticmethod
    def window(t): return float(1 - _s(t, 19.7, 21.6))
    def only(s, g, shader):
        """for a planet in the bubble: every other ray passes through it as if it were not there"""
        if not s.film: return shader
        x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], s.own(g)); g.l.new(g.shader("ShaderNodeBsdfTransparent"), x.inputs[1]); g.l.new(shader, x.inputs[2]); return x.outputs[0]
    def eye(s, g):
        """direction to the lens (or to the mirror) in the planet's own axes, width of a pixel there in radii"""
        I = g.add("ShaderNodeNewGeometry").outputs["Incoming"]; V = g.xyz(*(g.v("DOT_PRODUCT", I, a) for a in s.ax)); return V, (s.wall(g) if s.film else s.num(g, s.foot) if s.foot is not None else g.m("MULTIPLY", g.add("ShaderNodeCameraData").outputs["View Distance"], s.px / s.size))
    def wall(s, g):
        """width of a pixel on the planet of the near wall, or on the smaller one of the far wall"""
        k = g.m("GREATER_THAN", g.add("ShaderNodeLightPath").outputs["Transmission Depth"], .5); a, b = s.num(g, s.foot), s.num(g, s.film[2]); return g.m("ADD", g.m("MULTIPLY", k, b), g.m("MULTIPLY", g.m("SUBTRACT", 1., k), a))
    def behind(s, r):
        """black night behind the planet in the bubble, for the lens's own rays only: hides the old globe and the old ring (skin)"""
        m, g = material("giant_behind"); g.out(s.only(g, g.shader("ShaderNodeEmission", Color=(0., 0., 0.), Strength=0.))); m.cycles.emission_sampling = "NONE"; s.objects["behind"] = grid("giant_behind", *ball(64, r), m, Matrix())
    def uv(s, g, q):
        """place in the map, 0 to 1. q in the planet's own axes"""
        x, y, z = g.sep(q); a = g.m("MULTIPLY", g.m("ARCTAN2", y, x), (-.5 if s.mirror else .5) / math.pi); return g.xyz(g.m("ADD", g.m("ADD", a, .5), s.num(g, s.turn)) if s.turn else g.m("ADD", a, .5), g.m("MULTIPLY_ADD", g.m("ARCSINE", z), 1 / math.pi, .5), 0.)
    def blown(s, g, uv, steps=4):
        """where the cloud that is now at uv was painted: back along the wind"""
        v = wind()
        if s.drift is None or v is None: return uv
        k = g.m("MULTIPLY", s.num(g, s.drift), -1. / steps)
        for _ in range(steps): c = g.m("COSINE", g.m("MULTIPLY", g.m("SUBTRACT", g.sep(uv)[1], .5), math.pi)); w = g.v("MULTIPLY", g.v("SUBTRACT", tex(g, "out/giant/wind.png", uv), (.5, .5, 0.)), (2 * v / (2 * math.pi), 2 * v / math.pi, 0.)); wx, wy, _ = g.sep(w); uv = g.v("ADD", uv, g.v("SCALE", g.xyz(g.m("DIVIDE", wx, g.m("MAXIMUM", c, .15)), wy, 0.), scale=k))
        return uv
    def round_(s, g, uv):
        """place in the map -> unit vector there (axes of the map: x = middle, y = to the right, z = up)"""
        u, v, _ = g.sep(uv); L, B = g.m("MULTIPLY", g.m("SUBTRACT", u, .5), 2 * math.pi), g.m("MULTIPLY", g.m("SUBTRACT", v, .5), math.pi); c = g.m("COSINE", B); return g.xyz(g.m("MULTIPLY", c, g.m("COSINE", L)), g.m("MULTIPLY", c, g.m("SINE", L)), g.m("SINE", B))
    STAY = os.environ.get("STORM", "fade") == "new"             # STORM=new in front of a command: the torn clearing stays all the way (final). Otherwise it goes over into the old map between 18.45 and 19.25 s (preview of 23 December: her pictures from 579 on were drawn with the old one)
    @classmethod
    def fresh(c, t): return 1. if c.STAY else float(1 - _s(t, 18.45, 19.25))
    @staticmethod
    def narrow(t): return float(_s(t, 17.85, 18.45))
    def late(s, g, n_):
        """how much of the new storm there is, and how far its picture has shrunk to the storm itself; None: nothing of it in this piece of film"""
        return (s.num(g, s.fresh), s.num(g, s.narrow)) if s.st and any(k in n_.LATE for k, _, _ in n_.maps()) and max(s.fresh(f / s.st.fps) for f in s.st.grid) > 0 else None
    def finest(s):
        """width of the finest pixel this piece of film will ask for"""
        return s.px if s.foot is None else min(s.foot(f / s.st.fps) for f in s.st.grid) if callable(s.foot) else s.foot
    def cloud(s, g, uv, lod):
        """the map, as sharp as the pixel allows. Pictures finer than this piece of film can show are not loaded"""
        c = None; F = s.maps["files"]; top = 0 if s.foot is None else min(max(int(math.log(max(s.finest(), 1e-9) / (1.7 * 2 * math.pi / s.maps["wide"]), 4)), 0), len(F) - 1)
        for k in range(top, len(F)):
            w = g.m("MAXIMUM", g.m("SUBTRACT", 1., g.m("ABSOLUTE", g.m("SUBTRACT", lod, float(k)))), 0.); x = g.v("SCALE", tex(g, F[k], uv, "Cubic", True), scale=w); c = x if c is None else g.v("ADD", c, x)
        return c
    def tall(s, g, n_, uv, w, h, late=None):
        """height of the cloud tops out of the storm's close-ups, where the pixel is finer than the big map (w = how much, as in close() of skin/near.py)"""
        p = s.round_(g, uv); k = g.m("DIVIDE", 2., g.m("ADD", 1.0001, g.v("DOT_PRODUCT", p, n_.C))); a, b = g.m("MULTIPLY", g.v("DOT_PRODUCT", p, n_.E), k), g.m("MULTIPLY", g.v("DOT_PRODUCT", p, n_.N), k); r = g.m("MAXIMUM", g.m("ABSOLUTE", a), g.m("ABSOLUTE", b)); front = g.m("GREATER_THAN", g.v("DOT_PRODUCT", p, n_.C), 0.)
        for name, wide, on in w: f = many(g, "MULTIPLY", front, on, n_.within(g, r, name, wide, late)); h = g.m("ADD", h, g.m("MULTIPLY", f, g.m("SUBTRACT", g.sep(tex(g, f"out/giant/height_{name}.png", g.xyz(g.m("MULTIPLY_ADD", a, 1 / wide, .5), g.m("MULTIPLY_ADD", b, 1 / wide, .5), 0.), "Cubic", ext="EXTEND"))[0], h)))
        return h
    def depth(s, g, r, width):
        """optical depth of the ring at distance r seen through a pixel `width` wide, and its two shades"""
        k = g.m("MINIMUM", g.m("LOGARITHM", g.m("MAXIMUM", g.m("DIVIDE", width, .0022), 1.), 2.), 8.); a, b, d = g.sep(tex(g, "out/ring/profile.png", g.xyz(g.m("DIVIDE", g.m("SUBTRACT", r, RIN), ROUT - RIN), g.m("DIVIDE", g.m("ADD", k, .5), 9.), 0.), ext="EXTEND")); return g.m("MULTIPLY", a, 2.5), b, d
    def glow(s, g, color, strength=1.):
        """light without a lamp: against a white ball in the same sun the planet has the brightness `gain`"""
        if s.film: k = g.m("GREATER_THAN", g.add("ShaderNodeLightPath").outputs["Transmission Depth"], .5); color = g.mix(1., color, g.xyz(*(g.m("MULTIPLY_ADD", k, float(c) - 1., 1.) for c in s.film[3])), "MULTIPLY")          # far wall
        return g.shader("ShaderNodeEmission", Color=color, Strength=g.m("MULTIPLY", g.m("MULTIPLY", s.num(g, s.gain), SUN / math.pi), strength))
    def day(s, g, m0, wide, end):
        """how much sun arrives where it stands m0 (sine) above the horizon: slow fall-off, then a broad twilight that ends at `end`"""
        off = .5 * (end + math.hypot(end, wide)); return g.m("POWER", g.m("MAXIMUM", g.m("MULTIPLY", g.m("SUBTRACT", g.m("MULTIPLY", .5, g.m("ADD", m0, g.m("SQRT", g.m("MULTIPLY_ADD", m0, m0, wide * wide)))), off), 1 / (1 - off)), 0.), s.FALL)
    def warm(s, g, L, t=(.012, .034, .072), lo=.07):
        """the lower the sun, the more air its light has come through: blue goes first"""
        k = g.m("SUBTRACT", g.m("DIVIDE", 1., g.m("ADD", L, lo)), 1 / (1 + lo)); return g.xyz(*(g.m("EXPONENT", g.m("MULTIPLY", k, -x)) for x in t))
    STEPS = (.002, .004, .007, .010, .014, .020, .027, .037, .052)          # how far towards the sun it looks for a cloud that stands in the way
    DEEP = (.27, .38, .52)                                     # colour of the clear air in the eye of the great storm
    BRIGHT = .62                                               # the brightness of cloud that `punch` leaves as it is
    PIT = .011                                                 # depth of the clear eye of the great storm, in radii
    SHADE = .45                                                # how dark the shadow of a cloud tower is
    RINGLIGHT = .05
    def shine(s, g, p, m0):
        """what the ring throws on the night side: its sunlit face on one half of the globe, less through the ring on the other; the ring behind the night side lies in the shadow and gives nothing"""
        z = g.sep(p)[2]; n = g.m("MULTIPLY", g.m("MULTIPLY", z, 2. if s.S[2] > 0 else -2.), g.m("SQRT", g.m("MAXIMUM", g.m("SUBTRACT", 1., g.m("MULTIPLY", z, z)), 0.))); return g.m("MULTIPLY", g.m("ADD", g.m("MAXIMUM", n, g.m("MULTIPLY", n, -.35)), .06), sm(g, m0, -1.05, .10, s.RINGLIGHT * .15, s.RINGLIGHT))
    FALL = 1.05                                                # 1 = as on a ball of chalk (real photographs of half-lit Saturn: the same)
    HAZE, HAZE_T, HAZE_M, HAZE_W, AIR = (.56, .56, .56), .065, .10, .17, .36          # haze: colour, depth seen from above, how slowly it grows towards the edge, breadth of its twilight; what is left of it just outside the edge
    def clear(s, up):
        """The window's frame would cut off the end of the ring in the bubble, and scratches of its panes would lie over it as dark cracks. The bubble's own mirror pictures look through both and see them come softly between 19.7 and 21.6 s, a little later than the cabin itself (up)"""
        if s.st.t0 > 21.6: return
        bpy.context.scene.cycles.min_transparent_bounces = 24          # or most rays end by chance at the first surface they should look through: grain
        near_ = [o for o in bpy.data.objects if o.type == "MESH" and o not in s.objects.values() and o.name not in ("giant", "ring", "dust", "shade", "bubble", "collar") and min((o.matrix_world @ Vector(c)).y for c in o.bound_box) < -.2]; M_ = {q.material for o in near_ for q in o.material_slots if q.material and q.material.node_tree}
        for m in M_:
            g = G(m); o = next((n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.inputs[0].links), None)
            if o: a = o.inputs[0].links[0].from_socket; x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], s.own(g, "through")); g.l.new(a, x.inputs[1]); g.l.new(g.shader("ShaderNodeBsdfTransparent"), x.inputs[2]); g.l.new(x.outputs[0], o.inputs[0])
        print(f"giant_look: {len(M_)} materials of window and hull do not stand in the way of the planet until the cabin comes up", flush=True)
    # ------------------------------------------------ the globe
    def globe(s, name="giant", seg=512):
        m, g = material(name); M_ = g.m; q = g.coord(); V, foot = s.eye(g); b = g.v("DOT_PRODUCT", q, V); p = g.v("NORMALIZE", g.v("ADD", q, g.v("SCALE", V, scale=M_("SUBTRACT", M_("SQRT", M_("MAXIMUM", M_("ADD", M_("MULTIPLY", b, b), M_("SUBTRACT", 1., g.v("DOT_PRODUCT", q, q))), 0.)), b))))          # where the ray meets the true ball, not the flat faces of the mesh
        S = s.S; one = lambda a: M_("SUBTRACT", 1., a); mu = M_("MAXIMUM", g.v("DOT_PRODUCT", p, V), 0.); m0 = g.v("DOT_PRODUCT", p, S); texel = 2 * math.pi / s.maps["wide"]
        lod = M_("MINIMUM", M_("MAXIMUM", M_("LOGARITHM", M_("DIVIDE", foot, M_("MULTIPLY", M_("SQRT", M_("MAXIMUM", mu, .04)), 1.7 * texel)), 4.), 0.), float(len(s.maps["files"]) - 1)); uv0 = s.uv(g, p); uv1 = s.blown(g, uv0); moved = uv1 is not uv0 and g.v("SUBTRACT", uv1, uv0); col = s.cloud(g, uv1, lod); n_ = near() if s.new and s.foot is not None else None; sharp = n_ and s.finest() * n_.pixels() < 2 * math.pi / 16384 * max(1.25, *n_.SHARP.values()); late = s.late(g, n_) if n_ else None; n_ = n_ if sharp or late else None
        if n_ and not sharp: n_.only = tuple(n_.LATE)          # too far away for the other close-ups
        if n_: col = n_.close(g, s.round_(g, uv1), M_("DIVIDE", foot, M_("SQRT", M_("MAXIMUM", mu, .04))), col, still=s.round_(g, uv0) if moved else None, late=late)
        place = lambda q: g.v("ADD", s.uv(g, q), moved) if moved else s.uv(g, q)
        # relief: the slope towards the sun, and what stands in the sun's way. Only where the sun is low
        fine, last, lg = [], 2 * math.pi / 16384, g.m("LOGARITHM", M_("MULTIPLY", M_("DIVIDE", foot, M_("SQRT", M_("MAXIMUM", mu, .04))), n_.pixels()), 10.) if n_ else None
        for k, wide, _ in n_.maps() if n_ else ():
            if k in n_.LATE: late and fine.append((k, wide, late[0])); continue
            if os.path.exists(f"{ROOT}/out/giant/height_{k}.png"): pixel = wide / bpy.data.images.load(f"{ROOT}/out/giant/height_{k}.png", check_existing=True).size[0]; k_ = n_.SHARP.get(k, 1.25); fine.append((k, wide, sm(g, lg, math.log10(last * k_), math.log10(max(pixel * k_, last * k_ / 3.2))))); last = pixel
        first = next((f[2] for f in fine if f[0] not in n_.LATE), None)
        def h_(q, k=0): uv = place(q); h = g.sep(tex(g, s.maps["height"][k], uv, "Cubic"))[0]; return s.tall(g, n_, uv, fine, h, late) if fine and k == 0 else h
        def H(q):
            """height of the cloud tops in radii. Below .25 lies only the clear eye of the great storm: a hole with steep walls"""
            if s.maps["height"]: h = h_(q); return M_("SUBTRACT", M_("MULTIPLY", h, s.relief), sm(g, h, .245, .05, 0., s.PIT))
            return M_("MULTIPLY", M_("POWER", g.v("DOT_PRODUCT", tex(g, s.maps["files"][1], place(q), "Cubic", True), (.30, .55, .15)), .6), s.relief)
        pit = sm(g, h_(p, -1), .55, .10) if s.maps["height"] else 0.; soft = lambda x: M_("DIVIDE", x, M_("MULTIPLY_ADD", M_("ABSOLUTE", x), 1 / .30, 1.)); T = g.v("NORMALIZE", g.v("SUBTRACT", S, g.v("SCALE", p, scale=m0))); at = lambda d: H(g.v("NORMALIZE", g.v("ADD", p, g.v("SCALE", T, scale=d)))); h0 = H(p); low = M_("MAXIMUM", sm(g, m0, .75, .12, .40, 1.), M_("MULTIPLY", pit, .9))
        e = M_("MAXIMUM", M_("MULTIPLY", foot, 1.6), M_("MULTIPLY_ADD", first, .0007 - .0028, .0028) if first is not None else .0028); slope = M_("MULTIPLY", M_("DIVIDE", M_("SUBTRACT", at(M_("MULTIPLY", e, -1.)), at(e)), e), .5); wide = M_("MULTIPLY", M_("SUBTRACT", at(-.014), at(.014)), .5 / .014 * 1.6)
        most = 0.; el = M_("MAXIMUM", m0, .015)
        for d in s.STEPS: most = M_("MAXIMUM", most, M_("MULTIPLY", M_("SUBTRACT", M_("SUBTRACT", at(d), h0), M_("MULTIPLY", el, d)), 1 / (.0014 + .30 * d)))          # the further away the edge that throws it, the softer the shadow (skin)
        dark = many(g, "MULTIPLY", sm(g, most, 0., 1.), low, s.SHADE); m1 = M_("ADD", m0, M_("MULTIPLY", soft(M_("ADD", slope, wide)), low))
        if s.punch is not None: col = g.v("SCALE", col, scale=M_("POWER", M_("MAXIMUM", M_("DIVIDE", g.v("DOT_PRODUCT", col, (.2126, .7152, .0722)), s.BRIGHT), .001), M_("MULTIPLY", M_("SUBTRACT", s.num(g, s.punch), 1.), M_("MULTIPLY_ADD", pit, -.8, 1.))))
        # the ring's shadow: follow the sunlight back to the ring
        t = M_("DIVIDE", g.sep(p)[2], -S[2]); q = g.v("ADD", p, g.v("SCALE", S, scale=t)); rr = g.v("LENGTH", q); d, _, _ = s.depth(g, rr, M_("MULTIPLY", foot, 5.)); inside = many(g, "MULTIPLY", M_("GREATER_THAN", t, 0.), sm(g, rr, RIN, RIN + .02), sm(g, rr, ROUT, ROUT - .02)); shade = M_("MULTIPLY_ADD", M_("EXPONENT", many(g, "MULTIPLY", d, -.55 / abs(S[2]), inside)), .955, .045)
        L = many(g, "MULTIPLY", s.day(g, m1, .11, -.30), one(dark), shade, M_("MULTIPLY_ADD", pit, -.25, 1.)); limb = M_("MULTIPLY_ADD", M_("SQRT", mu), .36, .64); a = g.mix(1., g.v("SCALE", col, scale=M_("MULTIPLY", L, limb)), s.warm(g, s.day(g, m0, .11, -.30)), "MULTIPLY")
        # haze over it, the thicker the more slantingly one looks through
        ah = one(M_("EXPONENT", M_("DIVIDE", -s.HAZE_T, M_("ADD", mu, s.HAZE_M)))); Lh = s.day(g, m0, s.HAZE_W, -.34); hz = g.v("SCALE", g.mix(1., s.warm(g, Lh, (.010, .030, .066), .09), g.mix(pit, s.HAZE, s.DEEP), "MULTIPLY"), scale=M_("MULTIPLY", Lh, M_("POWER", shade, .7))); a = add3(g, g.v("SCALE", a, scale=one(ah)), g.v("SCALE", hz, scale=ah), g.v("SCALE", g.mix(1., col, (.86, .93, 1.), "MULTIPLY"), scale=s.shine(g, p, m0)))
        g.out(s.only(g, s.glow(g, g.mix(1., a, SUNC, "MULTIPLY")))); m.cycles.emission_sampling = "NONE"; o = grid(name, *ball(seg), m, s.M); s.objects["globe"] = o; return o
    def air(s, name="giant_air", high=.0026, seg=256):
        """the haze beyond the edge: as bright as at the edge itself, then it fades within a few thousandths of the radius"""
        m, g = material(name); M_ = g.m; V, _ = s.eye(g); q = g.coord(); b_ = g.v("DOT_PRODUCT", q, V); T = g.v("SUBTRACT", q, g.v("SCALE", V, scale=b_)); b = g.v("LENGTH", T); mt = M_("DIVIDE", g.v("DOT_PRODUCT", T, s.S), b); Lh = s.day(g, mt, s.HAZE_W, -.34); al = many(g, "MULTIPLY", M_("EXPONENT", M_("DIVIDE", M_("MAXIMUM", M_("SUBTRACT", b, 1.), -.001), -high)), M_("GREATER_THAN", b, .9992), M_("GREATER_THAN", b_, 0.), s.AIR)
        e = s.glow(g, g.mix(1., g.mix(1., s.warm(g, Lh, (.010, .030, .066), .09), s.HAZE, "MULTIPLY"), SUNC, "MULTIPLY"), Lh); x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], M_("MINIMUM", al, 1.)); g.l.new(g.shader("ShaderNodeBsdfTransparent"), x.inputs[1]); g.l.new(e, x.inputs[2]); g.out(s.only(g, x.outputs[0])); m.cycles.emission_sampling = "NONE"; o = grid(name, *ball(seg, 1.03), m, s.M); s.objects["air"] = o; return o
    # ------------------------------------------------ the ring, seen from far away (from near by: ring/place.py, the same numbers)
    def ring(s, name="ring", grain=1., cut=True):
        """thousands of ringlets. Every pixel takes the average of what it covers. cut: seen from the meridian in the middle of the map, the ring's far end behind the night side stays dark (it would stick out as a loose splinter)"""
        m, g = material(name); M_ = g.m; one = lambda a: M_("SUBTRACT", 1., a); P = g.coord(); x, y, _ = g.sep(P); V, foot = s.eye(g); vx, vy, vz = g.sep(V); S = s.S; MU0 = abs(S[2]); mu = M_("MAXIMUM", M_("ABSOLUTE", vz), .004); r = M_("SQRT", M_("MULTIPLY_ADD", x, x, M_("MULTIPLY", y, y)))
        h2 = M_("MAXIMUM", M_("ADD", M_("MULTIPLY", vx, vx), M_("MULTIPLY", vy, vy)), 1e-6); c2 = M_("DIVIDE", M_("POWER", M_("DIVIDE", M_("ADD", M_("MULTIPLY", vx, x), M_("MULTIPLY", vy, y)), r), 2.), h2); im2 = M_("DIVIDE", 1., M_("MULTIPLY", mu, mu)); fr = M_("MULTIPLY", foot, M_("SQRT", M_("ADD", M_("MULTIPLY", c2, im2), one(c2)))); fs = M_("MULTIPLY", foot, M_("SQRT", M_("ADD", M_("MULTIPLY", one(c2), im2), c2)))
        t0, c1, c3 = s.depth(g, r, fr); L = 0.; arc = M_("ARCTAN2", y, M_("ABSOLUTE", x))
        for l, q, k, o1, o2 in ((2.6e-3, 14., .42, .83, .11), (5.8e-3, 45., .32, .07, .91), (1.3e-2, 140., .22, .47, .63)):          # streaks, as in ring/ringnum.py
            on = M_("MULTIPLY", sm(g, M_("DIVIDE", l, fr), 1.7, 4.5), sm(g, M_("DIVIDE", l * q, fs), 1.7, 4.5)); z = M_("MULTIPLY", M_("SUBTRACT", tex(g, "out/ring/noise.png", g.xyz(M_("MULTIPLY_ADD", r, 1 / (256 * l), o1), M_("MULTIPLY_ADD", arc, 2.05 / (256 * l * q), o2), 0.)), .5), 7 * k * grain); L = M_("ADD", L, M_("MULTIPLY", on, M_("SUBTRACT", z, k * k / 2)))
        tau = M_("MULTIPLY", t0, M_("EXPONENT", L)); im = M_("DIVIDE", 1., mu); sun_in = one(M_("EXPONENT", M_("MULTIPLY", tau, M_("MULTIPLY", -1., M_("ADD", im, 1 / MU0))))); full = M_("ADD", one(M_("EXPONENT", M_("MULTIPLY", tau, M_("MULTIPLY", im, -1.)))), 1e-6)
        # the globe's round shadow, its edge a little soft and warm: light that has come through the globe's air
        a = g.v("DOT_PRODUCT", P, S); b = M_("SQRT", M_("MAXIMUM", M_("SUBTRACT", g.v("DOT_PRODUCT", P, P), M_("MULTIPLY", a, a)), 0.)); front = M_("GREATER_THAN", a, 0.); edge = [M_("MAXIMUM", front, sm(g, b, 1 - w_, 1.004 + w_)) for w_ in (.016, .011, .007)]
        B = M_("MULTIPLY", M_("DIVIDE", MU0, M_("ADD", mu, MU0)), M_("DIVIDE", sun_in, full)); B = M_("MULTIPLY", B, M_("EXPONENT", many(g, "ADD", M_("MULTIPLY", L, .45), M_("MULTIPLY", M_("SUBTRACT", c1, .5), 1.5), M_("MULTIPLY", M_("SUBTRACT", c3, .5), 1.7))))
        if grain:          # clumps of ice near the lens: finer than a pixel, so only the rest is left that does not average out. Never drawn finer than about three pixels, or it crawls
            l0 = 1.5e-3; kr, ks = (M_("MAXIMUM", M_("LOGARITHM", M_("MULTIPLY", f_, w_ / l0), 2.), 0.) for f_, w_ in ((fr, 5.), (fs, 7.))); z = 0.
            for i in (0, 1):
                for j in (0, 1): a_, b_ = M_("FLOOR", kr), M_("FLOOR", ks); wt = M_("MULTIPLY", *(M_("SUBTRACT", k_, f_) if n_ else one(M_("SUBTRACT", k_, f_)) for k_, f_, n_ in ((kr, a_, i), (ks, b_, j)))); u_, v_ = (M_("MULTIPLY", M_("POWER", 2., M_("SUBTRACT", -float(n_), f_)), 1 / (256 * l0)) for f_, n_ in ((a_, i), (b_, j))); z = M_("ADD", z, M_("MULTIPLY", wt, M_("SUBTRACT", tex(g, "out/ring/noise.png", g.xyz(M_("MULTIPLY_ADD", r, u_, .37 + .21 * i), M_("MULTIPLY_ADD", M_("MULTIPLY", arc, 2.05), v_, .59 + .33 * j), 0.), "Cubic"), .5)))
            B = M_("MULTIPLY", B, M_("EXPONENT", many(g, "MULTIPLY", z, 7. * .17 * grain, M_("MINIMUM", M_("MULTIPLY", l0, M_("POWER", M_("MULTIPLY", fr, fs), -.5)), 1.))))
        ca = M_("MINIMUM", M_("MAXIMUM", g.v("DOT_PRODUCT", V, S), -.9999), .9999); B = M_("MULTIPLY", B, M_("POWER", M_("DIVIDE", M_("ADD", M_("SQRT", one(M_("MULTIPLY", ca, ca))), M_("MULTIPLY", M_("SUBTRACT", math.pi, M_("ARCCOSINE", ca)), ca)), math.pi), PHASE))
        sh = np.array(S[:2]) / np.hypot(*S[:2]); c_ = 1. if sh[1] > 0 else -1.; away, side = g.v("DOT_PRODUCT", P, (-sh[0], -sh[1], 0.)), g.v("DOT_PRODUCT", P, (-sh[1] * c_, sh[0] * c_, 0.))          # side: -1 = the edge of the shadow on the near side, 1 = on the far side
        if cut: B = M_("MULTIPLY", B, one(many(g, "MULTIPLY", M_("GREATER_THAN", away, 0.), M_("GREATER_THAN", side, 0.), sm(g, M_("SUBTRACT", side, M_("MULTIPLY_ADD", M_("MAXIMUM", M_("SUBTRACT", r, 1.78), 0.), 1.25, 1.)), -.03, .03, 1., 0.))))
        ghost = many(g, "MULTIPLY", .009, M_("EXPONENT", M_("MULTIPLY", M_("MAXIMUM", M_("ADD", side, 1.), 0.), -1.1)), sm(g, r, ROUT, 2.02)); lit = g.v("ADD", g.v("SCALE", g.xyz(*edge), scale=B), g.xyz(ghost, ghost, ghost));          # in the shadow: what the lit ring beside it throws there
        col = g.mix(sm(g, c1, .30, .70), (.80, .66, .50), (.98, .90, .77)); col = g.mix(sm(g, c3, .45, .85, 0., .6), col, (.72, .73, .76)); al = one(M_("EXPONENT", many(g, "MULTIPLY", tau, im, -1.))); T = one(M_("MINIMUM", M_("MAXIMUM", M_("MULTIPLY_ADD", al, 1.6, -.12), 0.), 1.))          # the ice lies in clumps: dense ringlets hide the globe completely, thin ones let it through sharply
        e = s.glow(g, g.mix(1., g.mix(1., col, lit, "MULTIPLY"), SUNC, "MULTIPLY"), M_("MULTIPLY", al, ICE * K_RING / GAIN)); X = g.add("ShaderNodeAddShader"); g.l.new(g.shader("ShaderNodeBsdfTransparent", Color=g.xyz(T, T, T)), X.inputs[0]); g.l.new(e, X.inputs[1]); g.out(s.only(g, X.outputs[0])); m.cycles.emission_sampling = "NONE"
        n = 2048; f = np.arange(n) * 2 * np.pi / n; c, s_ = np.cos(f), np.sin(f); V_ = [np.stack([q * c, q * s_, 0 * c], 1) for q in (1.2, 1.75, 2.36)]; i = np.arange(n); j = (i + 1) % n; o = grid(name, np.concatenate(V_), np.concatenate([np.stack([a_ * n + i, (a_ + 1) * n + i, (a_ + 1) * n + j, a_ * n + j], 1) for a_ in range(2)]), m, s.M); s.objects["ring"] = o; return o

# ---------------------------------------------------------------- the ship: the real planet out there, seen in the soap film
THIN, FOLLOW = 1.95, .69                                       # at 19.2 s the film mirrors 7 % and the lens is open by 2.8 stops: without this factor the planet would be so much too dark; how far it goes down again while the lens opens for the cabin (1 = it stays as bright in the picture)
CLOSE = .01                                                    # the planet in the bubble stands at a hundredth of the distance and is a hundredth of the size: the same picture. At 74 km a coordinate is only exact to 8 mm and own() asks for 20 mm: it failed in stripes, and there the old ring showed (skin)
def PUNCH(t):
    """in the close-up the clouds get back the contrast that the film's soft curve takes from bright things (1 = as painted)"""
    return 1 + float(os.environ.get("PUNCH", .9)) * float(_s(t, 16., 16.6) * (1 - _s(t, 17.3, 18.9)))
def room(planet, ring, st=None, film=None, eye=None, foot=.006, gain=None, maps=None, drift=None):
    """planet, ring = what giant() of src/world.py has built, film = the function film() of skin/film.py (its file knows where the bubble is and how fine the picture on it), eye = the function EXPOSURE of room/place.py.
    The two mirror pictures in the bubble show the new planet. For every other ray nothing changes: light in the cabin, shine on wire, lips and foam, glints in her eyes stay as they are.
    Without `film` (places where there is nothing but the film, such as skin/place.py): every mirror shows the new planet, the old two only throw their light. foot = then the width of a pixel on it, in radii"""
    from world import PLANET_DIR as P, SUN_DIR
    W = planet.matrix_world; R = W.col[0].to_3d().length; z = W.col[2].to_3d().normalized(); x = (-P - z * -P.dot(z)).normalized(); M = Matrix.Translation(W.translation) @ Matrix((x, z.cross(x), z)).transposed().to_4x4() @ Matrix.Scale(R, 4)
    if gain is None: gain = GAIN if not eye else lambda t: GAIN * THIN * 2 ** (-FOLLOW * (eye(min(t, 25.)) - eye(19.2)))
    if not film:
        for o in (planet, ring): o.visible_camera = o.visible_glossy = o.visible_transmission = False
        g = Giant(M, SUN_DIR, foot=foot, st=st, mirror=True, maps=maps, gain=gain, drift=drift); g.globe("giant_seen"); g.air("giant_seen_air"); g.ring("ring_seen")
        for o in g.objects.values(): o.visible_camera = o.visible_diffuse = o.visible_shadow = o.visible_volume_scatter = False
        return g
    k = film.__globals__; pix = st.size[0]; A = np.load(f"{ROOT}/out/skin/mirror.npy")[0]; near_, far_ = (A[int(round(d))] / (A[int(round(d))] @ np.array([.2126, .7152, .0722])) for d in (k["EVEN"], k["EVEN"] * k["FAR"]))          # the far wall is 52 nm thick: it mirrors half as much as the near one and turns everything violet. The second planet keeps the colours of the first
    at, d = k["ray"](15.2); c = Vector([float(x) for x in np.asarray(k["middle"](15.2)) + k["radius"](15.2) * np.asarray(k["meet"](at, d, 15.2)[0]).ravel()])          # made smaller towards the place on the film that mirrors the storm, so the storm stays where it is
    M = Matrix.Translation(c) @ Matrix.Scale(CLOSE, 4) @ Matrix.Translation(-c) @ M; g = Giant(M, SUN_DIR, foot=lambda t: k["foot"](t, False, pix), st=st, mirror=True, maps=maps, gain=gain, drift=k.get("drift") if drift is None else drift, film=(k["middle"], k["radius"], lambda t: k["foot"](t, True, pix), near_ / far_), punch=PUNCH if st.t0 < 18.9 else None)
    g.globe("giant_seen"); g.air("giant_seen_air"); g.ring("ring_seen"); g.behind((W.translation.length + 2.6 * R) * CLOSE)
    for o in g.objects.values(): o.visible_camera = o.visible_diffuse = o.visible_shadow = o.visible_volume_scatter = False
    return g
