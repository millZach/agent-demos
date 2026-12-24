"""ship(st): everything outside the window for the place `room`: the whole ship, what moves on it, and what must go before it gets too small to be drawn well.
Called by room/place.py after everything else is loaded (and by ship/place.py). st = src/stage.py.
It should be called for every piece that ends after 25.3 s: the cloth above her window, the safety line and the ice move from there on. The ship itself comes in from 28.2 s, before that one only sees the hull."""
from world import *
import numpy as np, path, stage
S = stage.smooth; W2 = 2 * math.pi
def px(st, size, t=None): return size * st.size[0] / st.width(st.t0 if t is None else t)                    # how many pixels wide a thing of this size is
def gone(*names):
    """takes away objects by the beginning of their name, or everything in a collection of that name"""
    for o in {o for c in bpy.data.collections if c.name in names for o in c.all_objects} | {o for o in bpy.data.objects if o.name.startswith(names)}:
        if o.type != "CAMERA": bpy.data.objects.remove(o)                          # the film's camera is called "film"

# ---------------------------------------------------------------- small slow movements: a mesh moves between its drawn shape and others
def co(o): v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); return v.reshape(-1, 3).astype(float)
def poses(st, o, moves):
    """moves: name -> (offset of every vertex, function of time)"""
    v = co(o); o.shape_key_add(name="as drawn", from_mix=False)
    for name, (d, fn) in moves.items():
        if np.abs(d).max() < 1e-5: continue
        k = o.shape_key_add(name=name, from_mix=False); k.slider_min, k.slider_max = -4, 4; k.data.foreach_set("co", (v + d).astype(np.float32).ravel()); st.key(k, "value", fn)
wave = lambda *q: (lambda t: sum(a * math.sin(W2 * t / T + p) for a, T, p in q))
AT, FACE = np.array((-19.6, 16.75, 13.62)), math.radians(50); SPIN = np.array(((math.cos(FACE), -math.sin(FACE), 0), (math.sin(FACE), math.cos(FACE), 0), (0, 0, 1))); HIP = np.array((.12, 0, .80))       # as in hull/crew.py
def turn(p, c, axis, deg): a = math.radians(deg); k = np.array(axis, float); k /= np.linalg.norm(k); q = p - c; return c + q * math.cos(a) + np.cross(k, q) * math.sin(a) + np.outer(q @ k, k) * (1 - math.cos(a))
sm = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
def mechanic(st):
    """he works in the open box: both arms, a slow bow, the head looks to and fro. His hand lamp sways a little"""
    tip = lambda p: turn(np.array([p], float), HIP, (0, 1, 0), -17)[0]; arms = ((tip((.10, -.27, 1.33)), np.array((-.36, -.42, 1.00)), np.array((-.86, -.14, .97))), (tip((.10, .27, 1.33)), np.array((-.36, .46, 1.10)), np.array((-.74, .24, 1.20))))
    def arm(v, k, axis, a, b):
        s, e, h = arms[k]; seg = lambda p, q: (lambda t: (t, np.linalg.norm(v - p - np.clip(t, 0, 1.3)[:, None] * (q - p), axis=1)))(((v - p) @ (q - p)) / ((q - p) @ (q - p))); tu, du = seg(s, e); tf, df = seg(e, h); near = 1 - sm(np.minimum(du, df), .16, .24); wf = near * sm(tf, -.18, .22) * (df < du + .06); wu = near * np.maximum(sm(tu, .02, .5), wf); q = v + wf[:, None] * (turn(v, e, axis, a) - v); return q + wu[:, None] * (turn(q, s, axis, b) - q)
    for n in ("mechanic_suit", "mechanic_hard", "mechanic_dark", "mechanic_visor"):
        o = bpy.data.objects.get(n)
        if not o: continue
        v = (co(o) - AT) @ SPIN; out = lambda q: (q - v) @ SPIN.T; up = sm(v[:, 2], .80, 1.15)[:, None] * (np.linalg.norm(v[:, :2] - (0, 0), axis=1) < .75)[:, None]; head = sm(v[:, 2], 1.38, 1.50)[:, None] * (np.abs(v[:, 0]) < .30)[:, None]
        poses(st, o, {"right arm lifts": (out(arm(v, 0, (0, 1, 0), 24, 9)), wave((.60, 2.3, .4), (.35, 1.45, 1.9))), "right arm reaches": (out(arm(v, 0, (0, 0, 1), 16, 8)), wave((.6, 3.1, 2.), (.3, 1.7, .3))), "left arm": (out(arm(v, 1, (0, 1, 0), 12, 6)), wave((.7, 3.7, 1.1))), "bows": (out(v + up * (turn(v, HIP, (0, 1, 0), -4.) - v)), wave((.8, 5.3, .9))), "looks": (out(v + head * (turn(v, np.array((.06, 0, 1.4)), (0, 0, 1), 16) - v)), wave((.7, 4.1, .2), (.3, 2.6, 1.)))})
    l = bpy.data.objects.get("hand_lamp")
    if l: r = l.rotation_euler.copy(); st.key(l, "rotation_euler", lambda t: (r[0] + .07 * math.sin(W2 * t / 2.7), r[1], r[2] + .09 * math.sin(W2 * t / 3.4 + 1.)))
def line(st):
    """his safety line: nothing pulls it straight, it swings in three slow waves"""
    o = bpy.data.objects.get("tether")
    if not o: return
    n = len(o.data.vertices); s = np.floor(np.arange(n) / 8) / (n / 8 - 1); poses(st, o, {f"wave {k}": (np.sin(k * math.pi * s)[:, None] * np.array(d) * sm(np.minimum(s, 1 - s), 0, .12)[:, None], wave((1., T, p))) for k, d, T, p in ((1, (.02, -.10, .12), 7.3, .4), (2, (.05, -.06, .10), 4.9, 2.), (3, (.06, -.05, -.07), 3.7, 4.1), (5, (.00, -.035, .05), 2.6, 1.))})
def cloth(st):
    """the strip of cloth on the rail above her window: a slow bend that runs to its loose end"""
    o = bpy.data.objects.get("hull_cloth")
    if not o: return
    v = co(o); a = np.array((.16, WALL_OUT - .088, 1.0275)); u = np.clip((np.linalg.norm(v - a, axis=1) - .035) / .40, 0, 1); e = (v - a) / (np.linalg.norm(v - a, axis=1)[:, None] + 1e-9); side = np.stack([-e[:, 2], 0 * u, e[:, 0]], 1); d = side * .030 + np.array((0, -.042, 0))
    poses(st, o, {"a": (d * (u ** 1.5 * np.cos(3.6 * u))[:, None], wave((1., 3.4, 0.), (.35, 2.1, .7))), "b": (d * (u ** 1.5 * np.sin(3.6 * u))[:, None], wave((1., 3.4, -math.pi / 2), (.35, 2.1, .7 - math.pi / 2)))})
def ice(st):
    """flakes of ice and dust in the sunlight outside, three slow drifts. Each one glints now and then as it tumbles"""
    r = np.random.default_rng(12); m, g = material("ice"); T = st.value(g.t, lambda t: t); a = g.add("ShaderNodeAttribute"); a.attribute_name = "rnd"; p = a.outputs["Fac"]; k = g.m("POWER", g.m("MAXIMUM", g.m("SINE", g.m("ADD", g.m("MULTIPLY", T, g.m("MULTIPLY_ADD", p, 1.6, .5)), g.m("MULTIPLY", p, 97.))), 0.), 5.); c = g.m("MULTIPLY_ADD", k, .80, .16); g.out(g.shader("ShaderNodeBsdfDiffuse", Color=g.xyz(c, c, c)))
    e = VIEW.cross(Vector((0, 0, 1))).normalized(); f = VIEW.cross(e)
    for i, v in enumerate(((.045, -.010, .022), (-.030, .012, .030), (.018, .008, -.034))):
        n = 420; D = np.exp(r.uniform(math.log(1.5), math.log(45.), n)); q = r.uniform(-1, 1, (n, 2)) * D[:, None] * (.85, .55); P = np.outer(D, VIEW) + q[:, :1] * np.array(e) + q[:, 1:] * np.array(f); away = np.linalg.norm(q, axis=1) > .16 + .02 * D; ok = away & (P[:, 1] < WALL_OUT - .25); P = P[ok]; R = np.minimum(np.exp(r.normal(-6.75, .5, len(P))), .004)
        c = bpy.data.pointclouds.new("ice"); c.resize(len(P)); c.attributes["position"].data.foreach_set("vector", P.astype(np.float32).ravel()); (c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", R.astype(np.float32)); c.attributes.new("rnd", "FLOAT", "POINT").data.foreach_set("value", r.random(len(P)).astype(np.float32)); c.materials.append(m)
        o = bpy.data.objects.new(f"ice_{i}", c); bpy.context.scene.collection.objects.link(o); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False; st.key(o, "location", lambda t, v=v: tuple(w * (t - 27.) for w in v))

# ---------------------------------------------------------------- her window from far away, and the end as a spark
def glass(st):
    """the hairlines and prints on her window light up round the lamp behind it (hull/skin.py, pane()). The cabin's lamps get brighter while the eye closes for the sunlight (LAMPS in room/place.py), so this light goes with them, and it is gone before one sees the window from far away"""
    for n in ("win_glass_out", "win_glass_in"):
        o = bpy.data.objects.get(n); m = o and o.data.materials[0]
        for name, fn in (("lamp", lambda t: 17. ** S(t, 25.1, 28.3) * (1 - S(t, 26.6, 28.))), ("mirror", lambda t: .08 + .92 * S(t, 26.2, 28.0))):      # mirror: the planet behind us, a grey disc over her hair, comes only when the window is far enough away to look like a window
            v = m and m.node_tree.nodes.get(name)
            if v: g = G(m); k = st.value(g.t, fn); [g.l.new(k, l.to_socket) for l in list(v.outputs[0].links)]
def card(st):
    """her window from far away: a small warm light in front of the outer glass. Close to it one looks through it into the real cabin, which gets brighter from 28.4 s on; from 30.5 s on it stands for the cabin.
    It never gets smaller than about 2.4 pixels, or the grey round it would swallow it. So the last thing we see of the ship is her window: the spark. From orange it pales to the colour of ice, and from 33.5 to 33.9 s it goes while the ring's grain comes in its place"""
    n = 48; a = np.arange(n) * 2 * math.pi / n; me = bpy.data.meshes.new("her_window"); me.from_pydata([(0, 0, 0)] + [(math.cos(q), 0, math.sin(q)) for q in a], [], [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]); m, g = material("her_window"); e = g.add("ShaderNodeEmission"); far = st.value(g.t, lambda t: S(t, 32.4, 33.4)); g.put(e.inputs[0], g.mix(far, (1., .37, .08), (1., .74, .48))); g.put(e.inputs[1], st.value(g.t, lambda t: .75 + 1.15 * S(t, 30.3, 31.2) + 1.9 * S(t, 31.4, 32.7)))
    r = g.v("LENGTH", g.coord()); soft = g.m("SUBTRACT", 1., smooth_node(g, r, st.value(g.t, lambda t: .80 - .65 * S(t, 30.6, 32.4)), 1.)); x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], g.m("MULTIPLY", soft, st.value(g.t, lambda t: S(t, 29.8, 30.5) * (1 - S(t, 33.5, 33.88))))); through = g.shader("ShaderNodeBsdfTransparent"); up = lambda c: st.value(g.t, lambda t: 1 + (3.6 * c - 1) * S(t, 28.4, 29.7) * (1 - S(t, 29.8, 30.3))); g.put(through.node.inputs[0], g.xyz(up(1.), up(.84), up(.62))); g.l.new(through, x.inputs[1]); g.l.new(e.outputs[0], x.inputs[2])                                                  # what one sees through the card gets brighter, three and a half times: the eye is set for sunlight, and her room must not drown. So her head stays dark against the warm wall
    px_, _, pz = g.sep(g.coord()); d2 = g.m("ADD", g.m("POWER", g.m("ADD", px_, -.25), 2.), g.m("POWER", g.m("ADD", pz, -.30), 2.)); glow = g.add("ShaderNodeEmission"); glow.inputs[0].default_value = (1., .46, .15, 1); g.put(glow.inputs[1], g.m("MULTIPLY", g.m("EXPONENT", g.m("MULTIPLY", d2, -1.3)), st.value(g.t, lambda t: .21 * S(t, 28.9, 29.6) * (1 - S(t, 29.8, 30.5)))))      # and a breath of the lamp's light in the dust on the glass
    both = g.add("ShaderNodeAddShader"); g.l.new(x.outputs[0], both.inputs[0]); g.l.new(glow.outputs[0], both.inputs[1]); g.out(both.outputs[0]); m.cycles.emission_sampling = "NONE"
    me.materials.append(m); o = bpy.data.objects.new("her_window", me); bpy.context.scene.collection.objects.link(o); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False; win = Vector((0, WALL_OUT - .055, 0))
    big = lambda t: max(.418, (2.0 - .8 * S(t, 31.2, 32.7)) * st.width(t) / min(max(st.size[0], 1600), 1920));          # radius in pixels of a picture 1920 wide: a spark that gets smaller with the ship, never a disc that lies on it
    to_us = lambda t: (stage.camera_matrix("room", t).translation - win).normalized(); st.key(o, "scale", lambda t: (big(t),) * 3); st.key(o, "location", lambda t: win + to_us(t) * (.9 * (big(t) - .418)))
def smooth_node(g, x, a, b):
    n = g.add("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); g.put(n.inputs[0], x); g.put(n.inputs[1], a); g.put(n.inputs[2], b); return n.outputs[0]
def finer(st):
    """the smaller the ship, the more samples a pixel needs to show its true average: that is how the detail melts without flicker. Only the small field round the ship is drawn, so it costs almost nothing.
    (Adaptive sampling is off there: it stops every 16 samples to look, and with thousands of samples on few pixels that was all the time a frame took)"""
    c, r = st.scene.cycles, st.scene.render; base = c.samples; W, H = st.size
    def f(sc, *a):
        p = px(st, 1010., sc.frame_current / st.fps); k = max(1., 480. / p); c.samples = int(min(8192, base * k ** 1.5)); c.adaptive_threshold = .01 / k; c.use_denoising = k < 6; c.use_adaptive_sampling = k < 6; small = p < .5 * W; r.use_border, r.use_crop_to_border = small, False
        if small: x, y = (.66 * p + 12) / W, (.50 * p + 12) / H; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = max(0, .5 - x), min(1, .5 + x), max(0, .5 - y), min(1, .5 + y)
    f.__name__ = "finer"; bpy.app.handlers.frame_change_post.append(f)

def ship(st):
    t0, t1 = st.t0, st.t1
    for n in ("giant", "ring"):
        if n in bpy.data.objects: bpy.data.objects[n].visible_camera = False      # they are behind us; further out we back away past them. They go on lighting the ship
    if t0 < 30.2: mechanic(st); line(st); cloth(st)
    if t0 < 30.0: ice(st); glass(st)
    if t1 <= 28.2: return
    if t1 > 28.4: card(st)
    if t0 > 30.55: gone("girl", "cabin", "film", "ball", "bubble")                 # her window is less than 4 pixels wide
    st.scene.cycles.sample_clamp_direct = 8                                       # the sun mirrored in a round tank is thousands of times brighter than paint: with few samples it twinkles. Sunlit white is 3
    if px(st, .02) < .12: gone("hull_bolts", "hull_chalk")
    if t1 > 31.2: finer(st)
    return load("ship")
