"""Soap suds in motion, 53.4 to 61.6 s (4.0 s of the film). Unit: metre, as if they were real suds. The foam itself: foam/plan.py (what happens when), build.py, sim.py, move.py. Words: water=0 without water, light=1 plain sketch"""
import os, sys; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from look import *
import path
from move import Foam, Looks, PLACE as INTO, CENTRE, STILL
from plan import *
from tunnel import Tunnel, BEAD
from stage import smooth
PLACE = "foam"; SPP = 128; BOUNCES = 24; KEEP = True
EXPOSURE = 4.4; CALM = 59.75                              # from here on single bubbles are too small to be seen moving: the sheet only grows as a whole, so the card keeps it and a frame costs half
WHOLE = __name__ != "foam_place"                         # every picture has ALL of the foam round it, whatever piece it is drawn in: what stands outside the picture gives shade and is mirrored in the walls. web/soap loads this file under the name foam_place and keeps the old way (only what its piece can see) until it says WHOLE = True
BURSTS = [e["t"] for e in POPS] + [e["pinch"] for e in POPS if "pinch" in e]
S = {}; NOW = {}

def pick(f, t0, t1):
    """the faces this piece can see: everything within the view, with some room, and all of the depth. With WHOLE: all faces"""
    if WHOLE: return np.ones(len(f.Q), bool)
    r = max(path.width("foam", t) for t in np.linspace(t0, t1, 9)) * 1e3 * .5; q = f.V0[f.Q].mean(1); c = CENTRE * 1e3; return np.hypot((q[:, 0] - c[0]), (q[:, 2] - c[2])) < r * 1.22 + 7.

def film_mesh(f, use, t):
    """walls as one mesh; every wall has its own points, so its shading stays smooth to its very edge. Walls that are one after a burst are joined"""
    own = f.owner(t); A, B = own[f.A[use]], own[f.B[use]]; k = np.minimum(A, B).astype(np.int64) * 100000 + np.maximum(A, B); same = A == B; k[same] = f.key[use][same]; uk, wall = np.unique(k, return_inverse=True); n = len(uk); Q = f.Q[use]; turn = A > B; Q = np.where(turn[:, None], Q[:, ::-1], Q); fullid = Q.astype(np.int64) * n + wall[:, None]; u, inv = np.unique(fullid, return_inverse=True); return u // n, (u % n).astype(np.int32), inv.reshape(Q.shape).astype(np.int32), uk

def build(st, **kw):
    f = S["f"] = Foam(); S["st"] = st; S["kw"] = kw; sketch = int(kw.get("light", 0)); mid = (st.t0 + st.t1) / 2; sc = bpy.context.scene; sc.cycles.glossy_bounces = 6 if sketch else 24; sc.cycles.max_bounces = sc.cycles.transmission_bounces = 14 if sketch else 24; T = Matrix(INTO); cam = st.cam
    before = set(bpy.data.objects); giant(); surroundings(.35, .25); panes(); sketch and plain_planet(); cam_still = camera(Vector((-5 + .14 * 62, -62, 1.5 - .05 * 62)) * MM, (-.005, .005, .0015), 92., roll=6.); sc.camera = cam; bpy.data.objects.remove(cam_still)
    bpy.context.view_layer.update()
    for o in [o for o in bpy.data.objects if o not in before and o.parent is None]: o.matrix_world = T @ o.matrix_world
    far = st.t1 > 58.4
    for o in [o for o in bpy.data.objects if o not in before and o.type != "LIGHT"]: o.visible_camera = False
    card(st)
    for fr in st.grid: c = cam.data; c.dof.focus_distance = st.dist(fr / st.fps) + 2.7e-3; c.dof.keyframe_insert("focus_distance", frame=fr)              # still 1 was sharp a little behind the front
    S["far"] = far; S["use"] = pick(f, st.t0, st.t1); S["mat"] = film(rim=far, plain=bool(sketch), st=st); S["epoch"] = None; S["T"] = T; S["o"] = None; S["w"] = None; S["z"] = None
    int(kw.get("water", 1)) and water_object(st); S["tun"] = None; S["tunnel"] = Tunnel(f); drops(st)
    if st.t1 > S["tunnel"].t0 and st.t0 < S["tunnel"].t1 + .3: o = S["tun"] = mesh("tunnel", S["tunnel"].points(S["tunnel"].t0), S["tunnel"].Q, bpy.data.materials["tunnel"]); o.matrix_world = T
    print(f"faces {S['use'].sum()} of {len(f.Q)}", flush=True)

def panes():
    """the two sheets of the window stay clear. Since 23 December, 16:40 the glass has a faint glow of its own (hairlines in the lamp's light), and surroundings() in lead/foam.py makes everything dark that glows: then hardly any planet would be left in the bubbles"""
    for m in [m for m in bpy.data.materials if m.name.startswith("win_glass")]:
        x = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.inputs[0].links).inputs[0].links[0].from_node; v = m.node_tree.nodes.get("lamp")
        if x.type == "MIX_SHADER" and not x.inputs[0].links: x.inputs[0].default_value = 1.
        if v: v.outputs[0].default_value = 0.

def card(st):
    """a small black card behind the foam, just larger than what the camera sees: black background, bright wet edges (see lead/foam.py, behind()). It goes with the camera and stays 40 cm behind the foam"""
    m, g = material("card"); x_, y_, _ = g.sep(g.coord()); f = g.m("MAXIMUM", g.m("ABSOLUTE", x_), g.m("ABSOLUTE", y_)); w = g.ramp(f, [(.72, 0.), (1., 1.)], "EASE"); x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], w); g.l.new(g.shader("ShaderNodeBsdfDiffuse", Color=(0., 0., 0.)), x.inputs[1]); g.l.new(g.shader("ShaderNodeBsdfTransparent"), x.inputs[2]); g.out(x.outputs[0])
    o = mesh("card", np.array([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)]), np.array([[0, 1, 2, 3]]), m, smooth=False); o.visible_camera = False; o.parent = st.cam; W, H = st.size
    def far(t): return st.dist(t) + .40
    def wide(t): return far(t) * 18 / path.lens(t) * 1.3
    st.key(o, "location", lambda t: (0, 0, -far(t))); st.key(o, "scale", lambda t: (wide(t), wide(t) * H / W * 1.12, 1.))

JOINT = np.array([-.006, 1.286, 2.465])                    # mm in still 1. Half of this joint's water belongs to the wall that becomes the tunnel (pop_4) and goes with it; the other half stayed behind with a ragged rim and looked like a small square beside the tunnel (58.4 to 58.95 s). So all of it goes
def joint(X, gone):
    """what stays of the water round JOINT (0 to 1). X: millimetres in still 1"""
    u = np.clip((1.15 - np.linalg.norm(X - JOINT, axis=1)) / .4, 0, 1); return (1 - u * u * (3 - 2 * u) * gone).astype(np.float32)

def dry(t):
    """how far the water round each burst wall has gone (0 to 1), one number per wall; entry 0 = nothing"""
    return np.array([0.] + [float(np.clip((t - i[3]) / next(e for e in POPS if e["name"] == n).get("dry", .13), 0, 1) ** .8) for n, i in S["f"].go.items()], np.float32)

def water_object(st):
    """clear water in the seams, carried along"""
    f = S["f"]; z = np.load(f"{ROOT}/out/foam/water_{S['kw'].get('wet', 'm')}.npz"); S["z"] = {k: z[k] for k in ("inw", "ev", "amount", "evn", "an", "tw", "wn", "W")}; W, F = z["W"], z["F"]; r = 1. if WHOLE else max(path.width("foam", t) for t in np.linspace(st.t0, st.t1, 9)) * .5; c = W[F[:, 0]]; F = F[np.hypot(c[:, 0] - CENTRE[0], c[:, 2] - CENTRE[2]) < r * 1.2 + 3e-3]; u, i = np.unique(F, return_inverse=True); S["wu"] = u
    m = water()                                             # still 1's own water, with the exact direction of its surface
    if st.t1 > DRAIN[0]: g = G(m); x = next(n for n in m.node_tree.nodes if n.type == "MIX_SHADER").inputs[0]; g.put(x, g.m("MULTIPLY", x.links[0].from_socket, st.value(g.t, lambda t: 1 - smooth(t, DRAIN[0], DRAIN[0] + DRAIN[1]))))
    o = mesh("water", W[u], i.reshape(F.shape), m); o.matrix_world = S["T"]; floats(o.data, "tw", S["z"]["tw"][u]); S["w"] = o; S["wb"] = f.bind(W[u], K=10); S["dry"] = S["looks"] = None; print("water", len(u), "points", flush=True)

def drops(st):
    """what a bursting film throws off, and the one drop of the tunnel"""
    f = S["f"]; rng = np.random.default_rng(4); m, g = material("drop"); g.out(g.shader("ShaderNodeBsdfPrincipled", Base_Color=(1, 1, 1), Roughness=0., IOR=1.33, Transmission_Weight=1.)); mt, g = material("tunnel"); x = g.add("ShaderNodeMixShader"); x.inputs[0].default_value = .22; g.l.new(g.shader("ShaderNodeBsdfPrincipled", Base_Color=(1, 1, 1), Roughness=0., IOR=1.33, Transmission_Weight=1.), x.inputs[1]); g.l.new(g.shader("ShaderNodeBsdfGlossy", Color=(1, 1, 1), Roughness=.08), x.inputs[2]); g.out(x.outputs[0]); e_ = bpy.data.objects.new("frame", None); bpy.context.scene.collection.objects.link(e_); e_.matrix_world = S["T"]; L = []
    for (nm, (i, d, R, tp, p)), k in zip(f.go.items(), range(99)):
        kind = next(e for e in POPS if nm.startswith(e["name"]))["kind"]; q = f.V0[f.Q[i]].mean(1); n = {"front": 6, "burst": 9, "split": 5, "tunnel": 5}[kind]
        for j in rng.choice(len(q), n): v = (q[j] - q.mean(0)) * rng.uniform(5, 14) + rng.normal(0, 6, 3); v[1] = -abs(v[1]) - rng.uniform(15, 45) if kind != "split" else v[1]; L.append((tp + HOLE * d[j] / R, q[j], v, rng.uniform(.05, .13) * (1.5 if kind == "burst" else 1.), .10 if kind == "split" else .5))
    n = S["tunnel"]; L.append((n.t1, n.bead(), np.array([26., -17., 24.]), BEAD, .9)); L.append((n.t1, n.bead() + (-.45, 0, .4), np.array([-9., -10., 14.]), .10, .4)); L.append((n.t1, n.bead() + (.5, 0, -.45), np.array([18., -12., 2.]), .075, .4))
    for t0, at, v, r, life in L:
        if t0 > st.t1 or t0 + life < st.t0: continue
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1.); o = bpy.context.object; o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons)); o.data.materials.append(mt if r == BEAD else m); o.parent = e_; o.matrix_parent_inverse = Matrix(); o.location = (0, 0, 0)
        def where(t, t0=t0, at=at, v=v): u = max(t - t0, 0); return Vector((at + v * (1 - math.exp(-3. * u)) / 3.) * MM)
        def big(t, t0=t0, r=r, life=life): u = t - t0; k = 0 if u < 0 else (1 if r == BEAD else smooth(u, 0, .03)) * (1 - smooth(u, life * .7, life)); w = .22 * math.exp(-6 * max(u, 0)) * math.sin(60 * u); return (max(k, 1e-4) * r * MM * (1 + w), max(k, 1e-4) * r * MM * (1 - w * .6), max(k, 1e-4) * r * MM * (1 - w * .4))
        st.key(o, "location", where); st.key(o, "scale", big)

def film_object(t):
    f = S["f"]; P, wall, Q, uk = film_mesh(f, S["use"], t); n = len(uk); V = f.V0[P] * MM; lo = np.full(n, 1e9); hi = np.full(n, -1e9); np.minimum.at(lo, wall, V[:, 2]); np.maximum.at(hi, wall, V[:, 2]); h = (V[:, 2] - (lo + hi)[wall] / 2) / np.maximum((hi - lo)[wall], 1.2e-3)
    base, live = colours(uk), np.ones(n); at, *_ = still_eye(); k = cards(V.astype(np.float64), Q, wall, n, at); base = base * (1 - k) + 15. * k; live = 1 - .9 * k
    if S["o"]: old = S["o"].data; bpy.data.objects.remove(S["o"]); bpy.data.meshes.remove(old); S["o"] = None
    S.update(P=P, Q=Q, bound=f.bind(V), mask=None); S["fields"] = dict(base=base[wall], live=live[wall], height=h, inw=S['z']['inw'][P] if S.get('z') else np.full(len(P), -9.)); S["rest"] = V
    S["fields"]["far"] = np.hypot(V[:, 0] - CENTRE[0], V[:, 2] - CENTRE[2]); S["fields"]["there"] = under((f.finish(f.V0[P].copy(), 60.) @ np.asarray(INTO)[:3, :3].T + np.asarray(INTO)[:3, 3]).astype(np.float64))          # my sheet ends exactly where nest's wall begins
    if S["far"]:
        d = np.load(f"{ROOT}/out/foam/line.npz")["d"][P].astype(np.float32); x, y, z = V[:, 0] / MM, V[:, 1] / MM, V[:, 2] / MM; box = np.minimum.reduce([x + 23., 17. - x, z + 12., 14.5 - z, 11. - y]); w = keyed(uk, 1, 10); S["fields"].update(line=np.clip(1 - d / LINE[2], 0, 1) ** 1.5, dry=1 - np.clip(box / 1.5, 0, 1), spark=np.where(uk // 100000 == 0, .08 + .92 * w * w, 0.)[wall], tone=keyed(uk, 1, 11)[wall])          # box: inside it the seams hold real water (foam/wetgeo_few.py)
def still_eye(): from plan import still_camera; return (still_camera()[0] * MM,)

def update(st, fr):
    now = fr / st.fps; f = S["f"]; t = min(now, CALM); still = now > CALM; M = S["T"]          # after CALM the foam stands as it was at exactly CALM, whatever piece it is drawn in, and only grows
    if still: M = S["T"] @ Matrix.Translation(Vector(CENTRE)) @ Matrix.Scale(grown(now) / grown(CALM), 4) @ Matrix.Translation(-Vector(CENTRE))
    if not (still and S.get("calm")): form(f, t)
    S["calm"] = still
    for o in (S["o"], S.get("w")):
        if o: o.matrix_world = M

def form(f, t):
    ep = f.owner(t).tobytes(); clock = time.time(); d = 1 / 480; blur = not int(S["kw"].get("light", 0)) and any(-1 / 30 < t - q < .45 for q in BURSTS)
    def go(me, b):
        """where the points are now, and while something bursts their speed for motion blur (metres in a SECOND: measured with foam/blurtest.py). The rest of the time nothing moves by more than two or three pixels while the shutter is open"""
        X = NOW["X"] = f.carry(b, t); me.vertices.foreach_set("co", X.ravel())
        if blur: vectors(me, "velocity", (f.carry(b, t + d) - f.carry(b, t - d)) / (2 * d))
        elif me.attributes.get("velocity"): me.attributes.remove(me.attributes["velocity"])
    if ep != S["epoch"]: S["epoch"] = ep; film_object(t); S["dry"] = None
    mask = f.alive(t)[S["use"]]
    if S["mask"] is None or (mask != S["mask"]).any():
        if S["o"]: old = S["o"].data; bpy.data.objects.remove(S["o"]); bpy.data.meshes.remove(old)
        o = S["o"] = mesh("film", S["rest"], S["Q"][mask], S["mat"]); o.matrix_world = S["T"]; S["mask"] = mask
        for k, v in S["fields"].items(): floats(o.data, k, v)
        vectors(o.data, "rest", S["rest"])
    if S.get("w"):
        w = S["w"].data; go(w, S["wb"]); k = dry(t); l = S["looks"]
        if l is None or l.n != len(w.vertices): q = np.empty(len(w.loops), np.int32); w.loops.foreach_get("vertex_index", q); l = S["looks"] = Looks(f, q.reshape(-1, 4), S["z"]["W"][S["wu"]], S["z"]["wn"][S["wu"]])
        vectors(w, "wn", l(NOW["X"]))
        if S["dry"] is None or (k != S["dry"]).any():
            z = S["z"]; u = S["wu"]; a = z["tw"][u] * (1 - z["amount"][u] * k[z["ev"][u]]); v = z["inw"][S["P"]] * (1 - z["an"][S["P"]] * k[z["evn"][S["P"]]])
            if k[4] > 0: a, v = a * joint(z["W"][u] * 1e3, k[4]), v * joint(f.V0[S["P"]], k[4])
            floats(w, "tw", a); S["fields"]["inw"] = v; floats(S["o"].data, "inw", v); S["dry"] = k
        w.update()
    if S["tun"]:
        n, o = S["tunnel"], S["tun"]; o.hide_render = not n.alive(t)
        if n.alive(t): X = n.points(t); o.data.vertices.foreach_set("co", X.ravel()); o.data.update()
    go(S["o"].data, S["bound"]); S["o"].data.update(); print(f"moved in {time.time() - clock:.1f} s", flush=True)
