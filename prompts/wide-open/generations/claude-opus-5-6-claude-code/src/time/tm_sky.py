"""The river of stars behind everything, and the lights. The band runs up from below ahead and climbs over us."""
import math
import numpy as np
import bpy
import look, clock
from tm_nodes import *

POLE = np.array([.80, -.30, .52]); POLE = POLE / np.linalg.norm(POLE)      # the river runs round this axis


FOLDS = .85
PAINTED = "assets/time/sky.exr"          # made by bake_sky.py: the river, the dust and the clouds of gas, without stars


def world(paint=False):
    """Deep blue-black, with the river of stars across it: pale unresolved light, brown and warm grey lanes of dust, a little rose and teal.
    In the film it is one painted picture (eleven layers of noise cost a second a frame for every bounce of light), and only the stars, which only our eyes see, are worked out on the spot. paint=True: the noise itself, for bake_sky.py."""
    import os
    w = bpy.data.worlds.new("time_sky"); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree; t.nodes.clear(); g = G(t); d = g.vec("NORMALIZE", g.out(g.node("ShaderNodeTexCoord"), "Generated")); o = t.nodes.new("ShaderNodeOutputWorld"); w.cycles.sampling_method = "NONE"; f = f"{look.HERE}/{PAINTED}"
    if paint or not os.path.exists(f): b = g.node("ShaderNodeBackground", smooth_sky(g, d), 1.0); t.links.new(b.outputs[0], o.inputs[0]); return w
    c = far(g, d); eyes_ = g.node("ShaderNodeBackground", c, 1.0); rest = g.node("ShaderNodeBackground", (.050, .034, .072), 1.0); m = g.node("ShaderNodeMixShader", g.out(g.node("ShaderNodeLightPath"), "Is Camera Ray"), g.out(rest), g.out(eyes_)); t.links.new(m.outputs[0], o.inputs[0]); return w


def far(g, d):
    """Colour of the night sky in direction d. Also for `worlds`, which sees the same sky behind the flower. Its values (near.., deep.., clouds, folds, points) are nodes of the tree g.t, keyed in animate."""
    t = g.t; f = f"{look.HERE}/{PAINTED}"
    # in front the bright clouds, the small galaxies and the stars of `space`, standing exactly as in their last picture; behind them our own deep folds of violet, teal, rose and gold, which come in while the wings are all round us. The two drift at different speeds
    import parts; sp = parts.get("space", "spsky"); val = {}
    def value(name, x): v = t.nodes.new("ShaderNodeValue"); v.name = name; v.outputs[0].default_value = x; val[name] = v; return S(g, v.outputs[0])
    def turned(pre): return g.xyz(*(g.vec("DOT_PRODUCT", d, g.xyz(*(value(f"{pre}{r}{c}", float(r == c)) for c in range(3)))) for r in range(3)))
    q = t.nodes.new("ShaderNodeGroup"); q.node_tree = sp.dome(); g.put(q.inputs[0], turned("near")); im = t.nodes.new("ShaderNodeTexEnvironment"); im.image = bpy.data.images.load(f, check_existing=True); im.interpolation = "Cubic"; g.put(im.inputs[0], turned("deep"))
    c = g.vec("ADD", g.vec("ADD", g.vec("SCALE", S(g, q.outputs["Gas"]), scale=value("clouds", 1.0)), g.vec("SCALE", S(g, q.outputs["Stars"]), scale=value("points", 1.0))), g.vec("SCALE", S(g, im.outputs[0]), scale=value("folds", 0.0))); return c


def smooth_sky(g, d):
    """Violet, teal, rose and gold gas in folds, with dark deeps between. Only used by bake_sky.py."""
    w = g.noise(d, 1.15, 4, .5, 0, 1); q = g.vec("ADD", d, g.vec("SCALE", g.vec("SUBTRACT", w, (.5, .5, .5)), scale=.95)); w2 = g.noise(q, 3.2, 5, .55, 0, 1); q2 = g.vec("ADD", q, g.vec("SCALE", g.vec("SUBTRACT", w2, (.5, .5, .5)), scale=.30)); h = g.vec("DOT_PRODUCT", d, tuple(POLE)) + (g.noise(d, 1.9, 4, .55) - .5) * .30; band = g.math("EXPONENT", h * h * -7.0)
    at = lambda o, k, n_=11, r=.60: g.noise(g.vec("ADD", q2, o), k, n_, r); fold = lambda o, k: 1.0 - g.abs(at(o, k) - .5) * 2.0
    deep = g.step(.30, .66, g.noise(q, 1.5, 6, .55)); c = g.mix(deep, (.0050, .0045, .020), (.022, .012, .062)); mist = at((0, 0, 0), 2.1)
    for o, k, lo, hi, col, how in (((3, 1, 2), 1.7, .44, .74, (.120, .030, .240), .55), ((7, 5, 1), 1.9, .47, .76, (.010, .120, .165), .45), ((1, 9, 4), 2.2, .48, .76, (.300, .045, .120), .60), ((5, 2, 8), 2.6, .50, .78, (.360, .150, .045), .75)):
        n = at(o, k); f = fold((k, 2, 1), 2.4 * k) ** 7.0; amount = g.step(lo, hi, n) * (.30 + f * 1.5) * ((1.0 - how) + band * how * 1.7) * (.35 + mist * 1.1); c = g.vec("ADD", c, g.vec("SCALE", col, scale=amount))
    c = g.vec("ADD", c, g.vec("SCALE", g.mix(g.step(.35, .7, at((2, 2, 9), 3.0)), (.150, .060, .170), (.330, .190, .110)), scale=g.math("EXPONENT", h * h * -42.0) * g.step(.25, .75, mist) * 1.15))
    lane = g.step(.90, .985, fold((4, 4, 4), 1.9)) * band; return g.mix(lane * .82, c, (.010, .004, .022))


def points_of_light(g, d):
    h = g.vec("DOT_PRODUCT", d, tuple(POLE)); band = g.math("EXPONENT", h * h * -11.0); c = (0, 0, 0)
    # Stars as points on the sphere itself, sizes in pixels of the finished film (1 pixel = .0006): about thirty bright ones in a view, some hundred middle ones, thousands of faint ones that thicken along the river
    for sc, rad, keep, lo, hi, rv in ((6.5, .95, .55, 5.0, 26.0, 0.0), (24.0, .70, .80, .7, 4.2, .15), (58.0, .58, .62, .16, .75, .55), (150.0, .55, .60, .05, .24, .92)):
        v = g.t.nodes.new("ShaderNodeTexVoronoi"); g.put(v.inputs["Vector"], d); v.inputs["Scale"].default_value = sc; r1, r2, r3 = g.sep(S(g, v.outputs["Color"])); p = g.vec("NORMALIZE", S(g, v.outputs["Position"])); u = g.vec("DISTANCE", d, p) / (rad * .0006); dens = keep * (1.0 - rv + rv * g.clamp(band * 1.25))
        a = g.math("EXPONENT", u * u * -1.0) * g.math("LESS_THAN", r1, dens) * (r3 ** 5.0 * (hi - lo) + lo)
        c = g.vec("ADD", c, g.vec("SCALE", g.ramp(r2, [(0, (1, .66, .42)), (.16, (1, .86, .68)), (.45, (1, .97, .93)), (.75, (.86, .92, 1)), (1, (.62, .76, 1))]), scale=a))
    return c


TINT = [(1.0, .94, .90), (1.05, .72, 1.25), (.62, 1.05, 1.25), (1.30, .78, .92), (1.35, 1.0, .62)]


def gas(n=150, seed=7):
    """The painted clouds of gas of `space` (their pictures, their material) in five tints, small ones before big ones, most of them along the river of stars. Only used by bake_sky.py."""
    import parts, os
    try: sp = parts.get("space", "spsky"); names = sorted(f[:-4] for f in os.listdir(f"{look.HERE}/space/tex") if f.endswith(".png")); g_, h_ = [x for x in names if x.startswith("gas")], [x for x in names if x.startswith("haze")]; mats = [sp.cloud_material("time " + x, sp.picture(x), 1.0, .75 if x in g_ else .5) for x in g_ + h_]
    except Exception as e: print("no gas:", e); return
    from mathutils import Vector, Quaternion
    r = np.random.default_rng(seed); sq = np.array([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], float); me = []
    for m in mats: q = mesh(m.name, sq, np.array([[0, 1, 2, 3]]), m, smooth=False); uv = q.uv_layers.new(name="UV"); uv.data.foreach_set("uv", np.array([0, 0, 1, 0, 1, 1, 0, 1], np.float32)); me.append(q)
    a = np.cross(POLE, [0, 0, 1.0]); a /= np.linalg.norm(a); b = np.cross(POLE, a)
    def put(o, d, D, s, roll): o.location = np.array([0, -20, 20]) + d * D; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector(tuple(-d)).to_track_quat("Z", "Y") @ Quaternion((0, 0, 1), roll); o.scale = (s, s, s); o.visible_shadow = False; o.visible_diffuse = False
    for i in range(n):
        th = i * 2.399 + r.uniform(-.3, .3); d = a * math.cos(th) + b * math.sin(th) + POLE * r.normal(0, .42 if i % 3 else 1.1); d /= np.linalg.norm(d); near = i / n; D = 1500 - 1000 * near; haze = r.random() < .22 and len(h_); k = (len(g_) + r.integers(len(h_))) if haze else r.integers(len(g_)); s = D * r.uniform(.45, 1.0) * (1 - .6 * near); o = obj(f"time_gas{i:03d}", me[k]); put(o, d, D, s, r.uniform(0, 6.28)); t = TINT[r.choice(5, p=[.2, .24, .2, .2, .16])]; o["tint"] = [float(x) for x in t]; o["amount"] = float(r.uniform(.14, .55)); o["size"] = float(s); o["far"] = .02
    # small spiral galaxies, far behind everything
    def spiral(g):
        uv = g.vec("SUBTRACT", g.vec("SCALE", g.out(g.node("ShaderNodeTexCoord"), "UV"), scale=2.0), (1, 1, 0)); x, y, z = g.sep(uv); rnd = g.attr("rnd", "OBJECT"); rr = g.math("SQRT", x * x + y * y + 1e-6); an = g.math("ARCTAN2", y, x); n = g.noise(g.vec("ADD", uv, g.xyz(rnd * 40.0, 0, 0)), 5.0, 7, .65); arm = g.sin(an * 2.0 + g.math("LOGARITHM", rr + .05, 2.718) * 5.6 + (n - .5) * 2.6) * .5 + .5; disc = g.math("EXPONENT", rr * -5.0) * g.step(1.0, .62, rr); knots = g.step(.60, .78, g.noise(g.vec("ADD", uv, g.xyz(0, rnd * 30.0, 2)), 16.0, 3)); core = g.math("EXPONENT", rr * rr * -140.0)
        c = g.mix(g.step(.04, .34, rr), (1.0, .70, .36), g.mix(rnd, (.42, .56, 1.0), (.86, .55, 1.0))); c = g.mix(knots * .6, c, (1.0, .32, .52)); return add(g, transp(g), emit(g, c, (disc * (.12 + arm ** 2.2 * (.5 + n) * 1.7 + knots * arm * .9) + core * 1.5) * 1.25))
    m = material("time_spiral", spiral); q = mesh("time_spiral", sq, np.array([[0, 1, 2, 3]]), m, smooth=False); uv = q.uv_layers.new(name="UV"); uv.data.foreach_set("uv", np.array([0, 0, 1, 0, 1, 1, 0, 1], np.float32))
    for i in range(34):
        z = 1 - 2 * (i + .5) / 34; th = i * 2.39996 + r.uniform(-.4, .4); d = np.array([math.sqrt(1 - z * z) * math.cos(th), math.sqrt(1 - z * z) * math.sin(th), z]) + r.normal(0, .12, 3); d /= np.linalg.norm(d); s = 1800 * (.016 + .050 * r.random() ** 2.5); o = obj(f"time_galaxy{i:02d}", q); put(o, d, 1800, s, r.uniform(0, 6.28)); o.rotation_quaternion = o.rotation_quaternion @ Quaternion((1, 0, 0), math.radians(r.uniform(15, 68))); o["rnd"] = float(r.random())


def stars(n=700, seed=3):
    """Stars near our path, that slide past, and the brightest far ones."""
    r = np.random.default_rng(seed); near = np.stack([r.normal(0, 70, n), r.uniform(-130, 230, n), r.uniform(-90, 230, n)], 1); mid = np.array([[0, -130, 0], [0, -84, 0], [2, -40, 9], [0, 0, 21], [10, -10, 28], [17, -5, 42], [13, 25, 57]]); line = np.concatenate([a + (b - a) * np.linspace(0, 1, 30)[:, None] for a, b in zip(mid, mid[1:])]); far = np.min(np.linalg.norm(near[:, None] - line[None], axis=2), 1); near = near[far > 26]; far = far[far > 26]
    rad = np.clip(r.pareto(2.2, len(near)) * .005 + .009, 0, .03) * np.clip(far / 30, .8, 2.2); m = len(near); O = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float); T = np.array([[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]]); v = (near[:, None] + O[None] * rad[:, None, None]).reshape(-1, 3); f = (T[None] + 6 * np.arange(m)[:, None, None]).reshape(-1, 3)
    pal = np.array([[1, .92, .82], [1, .82, .66], [.88, .94, 1], [1, .98, .95], [.82, .90, 1]]); c = pal[r.choice(5, m, p=[.34, .18, .18, .22, .08])] * r.uniform(.4, 1.5, m)[:, None]; c = np.repeat(np.concatenate([c, np.ones((m, 1))], 1), 6, 0)
    def b(g): return emit(g, g.attr("tint", out="Color"), 2.6)
    o = obj("time_stars", mesh("time_stars", v, f, material("time_star", b), {"tint": c})); o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False; return o


def lamp(kind, name, pos, to, power, color, size=1.0):
    from mathutils import Vector
    d = bpy.data.lights.new(name, kind); d.color = color; d.energy = power
    if kind == "SUN": d.angle = size
    elif kind == "AREA": d.shape = "DISK"; d.size = size
    else: d.shadow_soft_size = size
    o = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(o); o.location = pos; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = (Vector(to) - Vector(pos)).to_track_quat("-Z", "Y"); return o


def lights():
    """A warm sun that starts behind our right shoulder (the blue of the wings needs light from our side) and swings round ahead of us by the time we meet ourselves, so that skin and cloth glow at the edges."""
    return dict(key=lamp("SUN", "time_key", (0, 0, 0), (0, 1, 0), 6.2, (1, .84, .62), .035), fill=lamp("SUN", "time_fill", (-50, -60, 10), (0, 0, 0), 1.7, (.94, .84, .94), 1.4), low=lamp("SUN", "time_low", (-20, 30, -50), (0, 0, 0), 1.2, (1, .60, .44), 1.4))


SUN = [(34.3, 34, 40), (36.2, 40, 44), (37.4, 62, 40), (38.3, 78, 32), (39.6, 78, 30), (41.0, 55, 32), (42.7, 35, 34)]      # t, degrees to the right of straight behind us, height


def animate(h, f0, f1):
    from mathutils import Euler, Vector
    k = np.array(SUN, float); Q = []
    for f in range(f0 - 1, f1 + 2):
        t = f / 60; w = [np.interp(np.clip(t + d, 34, 43), k[:, 0], k[:, j]) for j in (1, 2) for d in np.linspace(-.25, .25, 9)]; a, b = np.radians(np.mean(w[:9])), np.radians(np.mean(w[9:])); q = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))).to_track_quat("Z", "Y")
        Q.append(-q if Q and Q[-1].dot(q) < 0 else q)
    look.keys(h["key"], "rotation_quaternion", f0 - 1, [tuple(q) for q in Q])
    w = bpy.context.scene.world.node_tree
    if "clouds" in w.nodes:
        import tm_turn, parts; T = [f / 60 for f in range(f0 - 1, f1 + 2)]; put = lambda n, v: look.keys(w, f'nodes["{n}"].outputs[0].default_value', f0 - 1, v); parts.get("space", "spsky").dome_sharp(bpy.context.scene.render.resolution_x, 75)
        for pre in ("near", "deep"):
            M = [tm_turn.matrix(pre, t) for t in T]
            for r in range(3):
                for c in range(3): put(f"{pre}{r}{c}", [float(m[r, c]) for m in M])
        s = [clock.smooth(35.04, 35.17, t) for t in T]; put("clouds", [1 + .9 * x for x in s]); put("folds", [FOLDS * x for x in s]); put("points", [1 - .45 * x for x in s])       # done when the hole in the heart of the flower is still small (tm_flower.HOLE): before that no sky is seen
    import tm_path; late = lambda t: tm_path.bloom.light(t)["suns"]      # the flower that opens brings its own two suns, the same as in `worlds`
    T = np.arange(f0 - 1, f1 + 2) / 60; dawn = lambda t: clock.smooth(35.05, 35.75, t)      # at the join only the lamps of `space` shine on the flower
    look.keys(h["key"].data, "energy", f0 - 1, [6.2 * dawn(t) * late(t) for t in T])
    for k, full in (("fill", 1.7), ("low", 1.5)):      # among ourselves the light comes from behind: hardly any from our side
        look.keys(h[k].data, "energy", f0 - 1, [full * dawn(t) * late(t) * (1 - .25 * clock.smooth(37.8, 38.3, t) * (1 - clock.smooth(39.9, 40.5, t))) for t in T])
