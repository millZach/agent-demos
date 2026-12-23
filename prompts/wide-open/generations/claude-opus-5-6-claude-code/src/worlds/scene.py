"""Dimensions, 41.5 to 53.7 s of our own clock (frames 2522 to 3222). See NOTES.md. Contract: src/render.py."""
import math, os, sys, traceback
sys.path[:0] = [p for p in ("/root/work/wideopen/src", "/root/work/wideopen/worlds") if p not in sys.path]
import numpy as np
import bpy
from mathutils import Matrix, Vector
import look, clock, eyes, way, wkit, bloom, flower, flight
from clock import smooth, smoother, lerp

GOLD = 8
wkit.PLACE[GOLD] = (-500, -500, -500)
CROSS = way.ENTER[1] / 60                                   # the moment we go through the petal
GATE_RING, GATE_DIR = 6, 84                                 # which petal we fly through: its ring and its angle at that moment
FLOW = 7.0                                                  # the window of that petal shows world 1 seven times as large as itself: we glide through the flower at 1.4 m/s and are in world 1 at 10 m/s, with no jump (wkit.portal: s)
BEGIN, THERE = 1.16, .14                                    # seconds before the crossing: the glide towards the petal begins, we are on its axis
# film seconds: glance to the side, up, tilt of the head (degrees), added to the way ahead
GLANCE = [(41.0, 0, 0, 0), (43.3, 0, 0, 0), (43.75, 0, 1, 0), (44.45, 4, 6, -1), (45.1, -6, 2, 1.5), (45.75, 0, 0, 0), (46.45, 7, -2, -1.5), (47.2, 0, 0, 0), (48.0, -7, -1, 1.5), (48.8, 0, 0, 0), (54, 0, 0, 0)]


class S_:
    pass


def gate_petal(S):
    c = [p for p in S.F.petals if p["ring"] == GATE_RING]; dif = lambda p: abs((math.degrees(2 * math.pi * (p["i"] + .5 * (GATE_RING % 2)) / flower.N + flower.turn(CROSS) + p["jit"][0]) - GATE_DIR + 180) % 360 - 180); return min(c, key=dif)


def free(t):
    """In front of the flower while it opens: the same way as in `time` (bloom.py), so that the join lies in the middle of one movement."""
    return Matrix(bloom.here(t).tolist())


def gate_turn(S):
    """Which way we fly through the petal: a little outwards, upright."""
    c = flower.centre(S.gate, CROSS); return math.degrees(math.atan2(.12 * c.x, 1)), math.degrees(math.atan2(.14 * c.z, 1)), 0


def gate_X(S, t):
    """The jump from the flower to world 1 when the petal stands where it does at t."""
    return wkit.jump(wkit.pose(flower.centre(S.gate, t), *gate_turn(S)), wkit.at(1, wkit.pose((0, 0, 0))))


def world_way(S, n):
    H = S.W.get(n); return (H["path"], H["exit"]) if H else ([(0, 0, 0), (0, way.length(n), 0)], (0, 0, 0))


def base(S, t, f):
    """Camera pose (x right, y ahead, z up) for time t in the place that film frame f belongs to."""
    n = place(f)
    if n == 0:
        tau = CROSS - t; v = way.SPEED[1] / FLOW; D = v * tau + .83 * tau ** 2
        g = wkit.pose(flower.centre(S.gate, t), *gate_turn(S)) @ Matrix.Translation((0, -D, 0)); k = smoother(CROSS - BEGIN, CROSS - THERE, t)
        if k <= 0:
            return free(t)
        if k >= 1:
            return g
        a_ = free(t); return Matrix.LocRotScale(a_.to_translation().lerp(g.to_translation(), k), a_.to_quaternion().slerp(g.to_quaternion(), k), None)
    if n == GOLD:
        return wkit.at(GOLD, wkit.pose((0, (t - way.ENTER[8] / 60) * way.SPEED[8], 0)))
    p, e = world_way(S, n); return wkit.at(n, Matrix(flight.along(p, e, way.gone(n, t * 60) / way.length(n), n < 4).tolist()))


def place(f):
    return max([0] + [n for n, x in way.ENTER.items() if f > x])


_g = np.array(GLANCE, float); _gl = [eyes._pchip(_g[:, 0], _g[:, j]) for j in (1, 2, 3)]


def camera_at(S, t, f):
    m = base(S, t, f); L = eyes.life(t); y, p, r = [float(g(t)) for g in _gl]; k = lerp(1.5, 1.0, smooth(43.0, 43.9, t))
    return m @ Matrix.Translation([float(v) for v in L["pos"]]) @ wkit.pose((0, 0, 0), y + k * L["yaw"], p + k * L["pitch"], r + L["roll"]) @ Matrix.Rotation(math.pi / 2, 4, "X")


def hfov(t):
    return 74 + 6 * smooth(43.2, 44.9, t)


def load_world(n, q):
    if n <= 3:
        import importlib
        W = importlib.import_module(f"world{n}"); H = W.build(q); H["animate"] = lambda f0, f1, W=W, H=H: W.animate(H, f0, f1)
    else:
        import parts
        P = parts.get("worlds2"); H = P.build(n, q); H["animate"] = lambda f0, f1, P=P, H=H, n=n: P.animate(H, n, f0, f1)
    return H


def simple_world(n):
    """Stands in for a world that is not there yet."""
    c = wkit.collection(f"worlds_simple{n}"); a, b = {1: ((.05, .55, .75), (.85, .95, 1)), 2: ((.95, .45, .40), (1, .85, .7)), 3: ((.10, .06, .35), (.55, .35, .85)), 4: ((.7, .12, .03), (1, .72, .25)), 5: ((.2, .6, .12), (.92, 1, .8)), 6: ((.95, .5, .1), (1, .85, .5)), 7: ((.6, .35, .8), (1, .75, .85)), 8: (0, 0)}[n]
    wkit.sky(n, c, [(-1, a), (-.02, b), (.05, b), (1, a)], 1.0); wkit.sun(n, c, 30, 35); r = np.random.default_rng(n); bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 0, -2.5)); o = bpy.context.object
    for x in o.users_collection:
        x.objects.unlink(o)
    c.objects.link(o); o.data.materials.append(wkit.surface("worlds_s", a)[0]); g = bpy.data.objects.new("g", o.data.copy()); c.objects.link(g); g.data.materials.clear(); g.data.materials.append(wkit.window_material("worlds_sg")); L = way.length(n); g.location = (0, L, 0); g.rotation_euler = (math.pi / 2, 0, 0); g.scale = (.011,) * 3
    return dict(col=c, path=[(0, 0, 0), (0, L, 0)], exit=(0, 0, 0), gates=[g], views=[wkit.pose((r.uniform(-9, 9), r.uniform(0, 9), 0), r.uniform(-30, 30)) for _ in range(8)], animate=lambda a, b: None)


def gold_place():
    try:                                                    # the living gold made by worlds2; a plain deep gold if it is not there
        import parts
        return parts.get("worlds2").gold()
    except Exception as e:
        print(f"GOLD stays plain: {type(e).__name__} {e}")
    c = wkit.collection("worlds_gold"); o, m, nt, col, em = wkit.sky(GOLD, c, [(-1, (1.0, .36, 0)), (-.2, (1.0, .42, 0)), (.15, (1.0, .46, .01)), (1, (1.0, .40, 0))], .7); return dict(col=c, gates=[], views=[], animate=lambda a, b: None)


def build(q="final"):
    S = S_(); S.q = q; f0, f1 = getattr(look, "RANGE", None) or (2490, 3250); bpy.context.scene.world = bpy.data.worlds.new("worlds_none"); bpy.context.scene.world.color = (0, 0, 0)
    a, b = place(f0), place(f1); S.has_flower = a == 0; need = range(1, 8) if S.has_flower else [n for n in range(max(a, 1), min(b + 4, 7) + 1)]; S.W = {}          # (until 23 Dec, 08:58 only to b + 2: the small window in the gate of the gate then stayed dark until the first run that crosses the next gate, and jumped to the real view there)
    only = os.environ.get("WORLDS_ONLY")                    # for quick tests: "1,2" builds these, the others stay simple
    for n in need:
        try:
            if only is not None and str(n) not in only.split(","):
                raise ImportError("left simple")
            S.W[n] = load_world(n, q)
        except Exception as e:
            print(f"WORLD {n} stays simple: {type(e).__name__} {e}")
            if not isinstance(e, ImportError):
                traceback.print_exc()
            S.W[n] = simple_world(n)
    small = [o for n, H in S.W.items() if ((n > 2 or os.environ.get("WORLDS_SMALL")) if S.has_flower else n > b + 2) for o in H["col"].all_objects]
    if small and not os.environ.get("WORLDS_FULL"):         # worlds this run only shows through the petals: light copies of their people (far.py)
        import far
        far.lighten(small)
    if b >= 4 or S.has_flower:                              # (the gate of world 7 is seen in the petals too)
        S.W[GOLD] = gold_place()
    if S.has_flower:
        S.F = flower.build(q); S.gate = gate_petal(S); aim_petals(S); night(S)
        k = np.linspace(0, 2 * math.pi, 33)[:-1]; me = bpy.data.meshes.new("worlds_last"); me.from_pydata([(.20 * math.sin(a), .04, .20 * math.cos(a)) for a in k], [], [list(range(32))]); me.materials.append(wkit.window_material("worlds_last")); o = S.behind = bpy.data.objects.new("worlds_last0", me); bpy.context.scene.collection.objects.link(o)      # the same help as last_window(): 4 cm behind the petal, there only for the last three frames
        o.visible_shadow = o.visible_diffuse = False; o.rotation_euler = wkit.pose((0, 0, 0), *gate_turn(S)).to_euler(); e = way.ENTER[1]; wkit.aim_window(o, gate_X(S, CROSS), flower.centre(S.gate, CROSS), k=1, s=FLOW); wkit.keys(o, "scale", [e - 3.1, e - 2.9, e + 1.9, e + 2.1], np.array([.0001, 1, 1, .0001])[:, None] * np.ones(3))
    else:
        S.F = flower.Flower(); S.F.petals = flower.petal_list(); S.gate = gate_petal(S)
    one_of_each()
    for n, H in S.W.items():
        wkit.put(n, H["col"])
    for n, H in S.W.items():
        if n < 8:
            X = wkit.jump(wkit.at(n, wkit.pose(H["path"][-1], *H["exit"])), wkit.at(n + 1, wkit.pose((0, 0, 0)))); c = wkit.at(n, wkit.pose(H["path"][-1])).to_translation()
            for g in H["gates"]:
                wkit.aim_window(g, X, c)
            last_window(n, wkit.at(n, wkit.pose(H["path"][-1], *H["exit"])), X, c)
    own_light(S); S.cam = look.camera("Eyes"); return S


def own_light(S):
    """Every lamp lights its own world only. (The balls of sky throw no shadow, their suns stand inside them: without this each sun also shone into every other world that happened to be loaded, so a picture looked different from run to run.)"""
    import json
    for n, L in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "borrowed.json"))).items():      # worlds 2 and 5 looked best with the second sun that fell in from next door: they keep a copy of it as their own (numbers from lamps.py)
        for q in L if int(n) in S.W else []:
            l = bpy.data.lights.new(f"worlds{n}_{q['name']}", "POINT"); l.energy, l.color, l.shadow_soft_size, l.use_shadow = q["energy"], q["color"], q["size"], q["shadow"]; o = bpy.data.objects.new(l.name, l); S.W[int(n)]["col"].objects.link(o); o.location = Vector(q["at"]) + Vector(wkit.PLACE[int(n)]); o.visible_camera = False
    for c in [H["col"] for H in S.W.values()] + ([S.F.col] if S.has_flower else []):
        for o in c.all_objects:
            if o.type == "LIGHT" and o.light_linking.receiver_collection is None:
                o.light_linking.receiver_collection = c


def night(S):
    """Behind the flower our eyes see the night sky of `time`, exactly as it stands there (tm_sky.far, by direction only), until the petals cover it; then the small gaps between their feet get warm. It is painted on the flower's own ball of sky; for the light on the petals that ball stays warm air."""
    try:
        import parts
        nt = S.F.air; ts = parts.get("time", "tm_sky"); g = ts._m.G(nt); N_, L = nt.nodes.new, nt.links.new; ge, inv = N_("ShaderNodeNewGeometry"), N_("ShaderNodeVectorMath"); inv.operation = "SCALE"; inv.inputs["Scale"].default_value = -1; L(ge.outputs["Incoming"], inv.inputs[0]); c = ts.far(g, ts._m.S(g, inv.outputs[0]))
        m = N_("ShaderNodeMix"); m.data_type = "RGBA"; m.name = "warm"; m.inputs[7].default_value = (.42, .085, .05, 1); L(c.k, m.inputs[6]); e = N_("ShaderNodeEmission"); L(m.outputs[2], e.inputs[0]); lp, mx = N_("ShaderNodeLightPath"), N_("ShaderNodeMixShader"); o = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"][0]; air = o.inputs[0].links[0].from_socket; L(lp.outputs["Is Camera Ray"], mx.inputs[0]); L(air, mx.inputs[1]); L(e.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0]); S.night = nt
    except Exception as e:
        print(f"MISSING the night sky of time: {type(e).__name__} {e}"); traceback.print_exc(); S.night = None


def night_keys(S, fr, T):
    import parts; tm_turn, tm_sky = parts.get("time", "tm_turn"), parts.get("time", "tm_sky"); nt = S.night; put = lambda n, v: wkit.keys(nt, f'nodes["{n}"].outputs[0].default_value', fr, np.array(v)); T = [min(t, 43.9) for t in T]
    if "clouds" in nt.nodes:
        parts.get("space", "spsky").dome_sharp(bpy.context.scene.render.resolution_x, 75)
        for pre in ("near", "deep"):
            Q = [tm_turn.matrix(pre, t) @ bloom.frame(t)[0] for t in T]
            for r in range(3):
                for c in range(3):
                    put(f"{pre}{r}{c}", [float(m[r, c]) for m in Q])
        put("clouds", [1.9 for _ in T]); put("folds", [tm_sky.FOLDS for _ in T]); put("points", [.55 for _ in T])
    wkit.keys(nt, 'nodes["warm"].inputs[0].default_value', fr, np.array([smooth(2590 / 60, 2612 / 60, t) for t in T]))


def last_window(n, m, X, c):
    """A second, plain window 15 cm behind the gate of world n, there only for the last two frames before we pass: by then the eye may already be through the curved skin of the gate itself."""
    k = np.linspace(0, 2 * math.pi, 49)[:-1]; me = bpy.data.meshes.new("worlds_last"); me.from_pydata([(1.6 * math.sin(a), 0, 1.6 * math.cos(a)) for a in k], [], [list(range(48))]); me.materials.append(wkit.window_material("worlds_last")); o = bpy.data.objects.new(f"worlds_last{n}", me); bpy.context.scene.collection.objects.link(o)
    o.matrix_world = m @ Matrix.Translation((0, .15, 0)); o.visible_shadow = o.visible_diffuse = False; e = way.ENTER[n + 1]; wkit.aim_window(o, X, c); wkit.keys(o, "scale", [e - 2.1, e - 1.9, e + 1.9, e + 2.1], np.array([.0001, 1, 1, .0001])[:, None] * np.ones(3))


def one_of_each():
    """The same person comes out of several files and brings the same pictures again: keep one of each (some 100 MB)."""
    import hashlib, re
    seen, n = {}, 0
    for im in list(bpy.data.images):
        if im.packed_file and im.size[0]:
            k = (re.sub(r"\.\d\d\d$", "", im.name), im.colorspace_settings.name, im.packed_file.size, hashlib.md5(im.packed_file.data).hexdigest())
            if k in seen:
                im.user_remap(seen[k]); bpy.data.images.remove(im); n += 1
            else:
                seen[k] = im
    print(f"pictures: {n} doubles let go, {len(seen)} kept")


# which two worlds each ring shows (one after the other round the ring), from the first ring to the last, so that every window stands out from its own rim
RINGS = [(5, 2), (1, 3), (5, 1), (4, 3), (2, 1), (7, 5), (1, 6), (3, 1), (2, 4), (1, 3), (4, 1), (2, 3), (1, 6), (4, 3)]
SKIP = {1: (2, 4, 6, 7), 2: (2, 4, 6), 3: (1, 4, 5, 7), 4: (3, 5, 7), 5: (2, 4, 6), 6: (2, 3, 6, 7), 7: (1, 4, 7)}                    # views that are not worth a petal
WIDE = .74                                                  # half width of the piece of world a petal shows (tangent)


SEEN = {0: 2500 / 60, 1: 2535 / 60, 2: 2565 / 60}            # moment at which the outer rings are looked at most: their windows are aimed for it


LIFT = {(0, 9): 22}                                         # ring, petal -> degrees its window looks further up (else it shows nothing but flat water)


def aim_of(p):
    """How the window of a petal is looked at, at the moment it is seen most (as the petal would stand without EASE and BUMP, so that these never turn a window away from what `time` shows in it): its middle, our eye, half its width as seen from there (tangent), and the pose of that look."""
    born = 42.04 + (flower.order(p["ring"]) - flower.G0) / flower.G1; t = SEEN.get(p["ring"], min(43.55, max(born + .8, 43.4))); c = flower.centre(p, t, plain=True); eye = Vector(bloom.here(t)[:3, 3].tolist()) if p["ring"] in SEEN else Vector((0, -2.35, 0)); a = (c - eye).normalized(); an = math.degrees(math.atan2(c.x, c.z)); roll = an if abs(an) <= 90 else an - math.copysign(180, an)
    return c, eye, .25 * flower.reach(flower.age(p["ring"], t)) / (c - eye).length, wkit.pose(c, math.degrees(math.atan2(a.x, a.y)), math.degrees(math.asin(a.z)), roll * .5)


def lens(half):
    return min(8.5, max(1.5, WIDE / half))


def aim_petals(S):
    used = {n: 0 for n in range(1, 8)}
    for p in S.F.petals:
        n = RINGS[p["ring"]][p["i"] % 2]; p["ob"]["w_q"] = [float(n - 1), 7.0, 0.0]; V = [v for i, v in enumerate(S.W[n]["views"]) if i not in SKIP.get(n, ())]; k = used[n]; used[n] += 1; v = V[k % len(V)]
        c, eye, half, P = aim_of(p); r = np.random.default_rng(k * 7 + n); v = v @ wkit.pose((r.uniform(-.5, .5), 0, r.uniform(-.2, .2)), r.uniform(-5, 5), r.uniform(-2, 2)) @ Matrix.Rotation(math.radians(LIFT.get((p["ring"], p["i"]), 0)), 4, "X")
        wkit.aim_window(p["ob"], wkit.jump(P, wkit.at(n, v)), c, eye, k=lens(half), s=1.0)
    g = S.gate; o = g["ob"]; X = gate_X(S, CROSS); c = flower.centre(g, CROSS); wkit.aim_window(o, X, c, c - (wkit.pose((0, 0, 0), *gate_turn(S)) @ Vector((0, 1, 0))), k=1)


EVEN = lambda t: lerp(1.0, 1.0, smoother(bloom.JOIN / 60, 2542 / 60, t))      # the real worlds behind the windows send a little more light onto the petals than their pictures do in `time`: at the join we begin that much dimmer


def animate(S, f0, f1):
    fr = np.arange(f0 - 1, f1 + 2); T = fr / 60
    for n, H in S.W.items():
        H["animate"](f0, f1)
    if S.has_flower and f0 < way.ENTER[1]:
        flower.animate(S.F, f0, f1, gain=EVEN); S.night and night_keys(S, fr, T); d = wkit.pose((0, 0, 0), *gate_turn(S)) @ Vector((0, 1, 0)); o = S.gate["ob"]
        cc = np.array([flower.centre(S.gate, min(t, 43.9)) for t in T]); wkit.keys(S.behind, "location", fr, cc); wkit.keys(S.behind, '["w_c"]', fr, cc)
        wkit.keys(o, '["w_r"]', fr, np.array([flower.centre(S.gate, min(t, 43.9)) - d for t in T])); k = np.array([1 + 1.6 * (1 - smoother(CROSS - .80, CROSS - .08, t)) for t in T]); wkit.keys(o, '["w_k"]', fr, np.stack([k, FLOW * k ** 0, 0 * k], 1)); o["p_near"] = 0.0; wkit.keys(o, '["p_near"]', fr, np.array([[smoother(CROSS - .55, CROSS - .12, t)] for t in T]))
    # two keys a frame, both in the place the frame belongs to: the blur never runs across a jump
    F, P, Q = [], [], []; jumps = [e for e in way.ENTER.values() if f0 - 1 < e < f1 + 1]          # and two keys a hair beside every jump: the film also takes pictures between our frames (src/film.py), always with the shutter shut at the jump itself
    for x, f in sorted([(f + d, f) for f in range(f0 - 1, f1 + 2) for d in (-.3, .3)] + [(e + d, e + d) for e in jumps for d in (-.02, .02)]):
        m = camera_at(S, x / 60, f); q = m.to_quaternion()
        if Q and Q[-1].dot(q) < 0:
            q.negate()
        F.append(x); P.append(m.to_translation()); Q.append(q)
    wkit.keys(S.cam, "location", F, np.array(P)); wkit.keys(S.cam, "rotation_quaternion", F, np.array([tuple(q) for q in Q])); D = S.cam.data; wkit.keys(D, "lens", fr, np.array([18 / math.tan(math.radians(hfov(t)) / 2) for t in T]))
    D.dof.use_dof = True; D.dof.aperture_fstop = 22; wkit.keys(D, "dof.aperture_fstop", fr, np.array([bloom.fstop(t) for t in T]))      # (the worlds behind the petals must stay sharp)
    wkit.keys(D, "dof.focus_distance", fr, np.array([focus(t) for t in T]))
    if S.has_flower:                                          # a ray from a rose petal finds the sun of another world through a window by chance and leaves a white point, others in every picture (measured with speck.py). Capped while rose petals and windows stand side by side; far above everything at the join
        wkit.keys(bpy.context.scene, "cycles.sample_clamp_direct", fr, np.array([300 * .04 ** smooth(2508 / 60, 2516 / 60, t) * 10 ** smooth(2562 / 60, 2596 / 60, t) for t in T]))


def focus(t):
    return bloom.focus(min(t, 2560 / 60)) + 5 * smooth(43.45, 43.9, t)
