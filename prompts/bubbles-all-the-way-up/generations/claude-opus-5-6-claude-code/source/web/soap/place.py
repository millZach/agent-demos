"""The soap of the web, finished look. It is the scene of foam/place.py itself: same walls, same water, same light, same camera, so where foam takes over (54.6 s) the two pictures are one and the same. What is added here ends before that moment:
  1. dry at first, wet where the front has passed: the skin thickens from nothing (a real film does that: black, silver, gold), then the water grows out of the line of its seam, where the thread of galaxies was
  2. the mirrored planet glides to its place while the front passes, and no wall shows it larger than about a quarter of itself
  3. the camera still backs away from the knot of the web until 54.5 s (web/cam.py)
  4. until 54.0 s the foam stands still (cam.moment), so nothing has to be moved
The grains are added by web/join.py.   tools/b src/render.py -- web/soap 52.2 55 ...      Words: crop=x0,x1,y0,y1 (part of the picture, for looks), wn=0 (water without the exact direction of its surface), whole=0 (only the foam this piece can see: a little cheaper, but the light then depends on the piece)"""
import importlib.util, os, sys, bpy, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(HERE); TOP = os.path.dirname(WEB); sys.path[:0] = [WEB]
import cam, look as mylook; from cam import path
sys.modules.pop("look"); sys.path.insert(0, TOP + "/foam"); _s = importlib.util.spec_from_file_location("foam_place", TOP + "/foam/place.py"); F = importlib.util.module_from_spec(_s); _s.loader.exec_module(F); sys.modules["look"] = mylook        # foam has a look.py, too
from foam import *                                               # lead/foam.py: G, mesh, water ...
from move import PLACE as INTO, CENTRE
from plan import grown
PLACE = "foam"; SPP = F.SPP; BOUNCES = F.BOUNCES; KEEP = True
def EXPOSURE(t): return mylook.exposure(t)
TAU = np.load(f"{TOP}/out/web/tau_net.npz"); SOON = .60                # a wall must be there this long before the front (the skin begins .50 s before it, ragged by .08)
NOW = {}
CLEAR = [((-.27, .25, -1.69), (-.31, -.34, -.03), .45, .75)]          # places on a wall that stay clear until 54.0 s, then come in softly like the flat walls (at 54.55 s everything is as foam has it): a line on the wall (mm, foam at rest), clear up to so far from it, untouched from so far on. The wall of the orange planet mirrors the thin strip of sunlight on the cabin's left wall there, as a yellow scratch across the picture (52.4 to 53.6 s). Its planet begins .81 mm from this line (web/mirror.py)
STILL = [(-8.58, 3.72, 8.33)]          # walls whose mirror has stopped turning before they come in (a point in the middle of each, mm, foam at rest). This one is flat and late: its film came from 54.0 s on while its mirror was still on its way, and between 54.10 and 54.30 s it passed the reading lamp of the cabin, as a large white patch. Blender hides lamps from the camera, but not from mirrors (web/pano.py)


def clock(st, g, at, rag=.16):
    """seconds since the front has reached this point, with a ragged edge"""
    n, _ = g.noise(at, 700., 4, .6); return g.m("ADD", g.m("SUBTRACT", st.value(g.t, lambda t: t), g.attr("tau")), g.m("MULTIPLY", g.m("SUBTRACT", n, .5), rag))
def soft(g, x, a, b): k = g.m("DIVIDE", g.m("SUBTRACT", x, a), b - a, clamp=True); return g.m("MULTIPLY", g.m("MULTIPLY", k, k), g.m("SUBTRACT", 3., g.m("MULTIPLY", k, 2.)))

def skin(st, m, side):
    """film: thickens from nothing; its mirror picture of the planet glides in. Flat walls would show it as a large pale smear on its way: they stay clear until it has arrived"""
    g = G(m); u = clock(st, g, g.attr("rest", "Vector")); k = soft(g, u, -.50, -.08); k = g.m("ADD", g.m("MULTIPLY", k, g.m("SUBTRACT", 1., g.attr("flat"))), g.m("MULTIPLY", soft(g, g.m("SUBTRACT", st.value(g.t, lambda t: t), g.attr("late")), 0., .55), g.attr("flat"))); b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); s = b.inputs["Thin Film Thickness"]; g.put(s, g.m("MULTIPLY", s.links[0].from_socket, k))
    a = g.m("DIVIDE", g.m("SUBTRACT", .28, g.m("SUBTRACT", st.value(g.t, lambda t: t), g.attr("tau"))), .95, clamp=True); a = g.m("MULTIPLY", g.m("MULTIPLY", g.m("MULTIPLY", a, a), .55), g.m("SUBTRACT", 1., g.attr("still"))); n = g.v("ADD", g.add("ShaderNodeNewGeometry").outputs["Normal"], g.v("SCALE", side, scale=a)); n = g.v("ADD", n, g.v("SCALE", g.attr("bow", "Vector"), scale=soft(g, a, .0, .035))); g.put(b.inputs["Normal"], g.v("NORMALIZE", n))
    x = next(n for n in m.node_tree.nodes if n.type == "MIX_SHADER"); s = x.inputs[0]; gone = s.links[0].from_socket; wet = g.m("GREATER_THAN", u, .07); g.put(s, g.m("MAXIMUM", g.m("MULTIPLY", gone, wet), g.m("LESS_THAN", k, .004)))      # the film reaches to the middle of the seam until the water has grown

def seam(st, m):
    """water: begins as a hair in the line of the seam and grows outwards (r = how far it has come, mm). Every part of its surface comes in softly, over .12 s: the surface of a thick seam lies everywhere equally far from its line and stood there from one picture to the next, as a white stick"""
    g = G(m); u = g.m("ADD", clock(st, g, g.coord()), .09); r = lambda v: g.m("ADD", g.m("MULTIPLY", v, 1.2), g.m("MULTIPLY", g.m("MULTIPLY", g.m("MULTIPLY", v, v), v), 40.)); r1, r0 = r(u), r(g.m("SUBTRACT", u, .12)); k = soft(g, g.m("DIVIDE", g.m("SUBTRACT", r1, g.attr("ds")), g.m("SUBTRACT", r1, r0)), 0., 1.)
    o = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"); s = o.inputs[0].links[0].from_socket; x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], k); g.l.new(g.shader("ShaderNodeBsdfTransparent"), x.inputs[1]); g.l.new(s, x.inputs[2]); g.l.new(x.outputs[0], o.inputs[0])

def bows(V, Q, wall, n, eye, least=.52):
    """how each wall must be bent so that the planet in it is never larger than about a quarter of it: a flat mirror shows it huge. V in metres. -> a vector for every point, to be added to its direction
    For every wall the turn of its direction from the middle to the rim is measured in two directions (a small matrix), and what is missing to `least` (radians) is added"""
    q = V[Q]; fn = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); ar = np.linalg.norm(fn, axis=1) / 2; vn = np.zeros((len(V), 3)); va = np.zeros(len(V))
    for i in range(4):
        for j in range(3): vn[:, j] += np.bincount(Q[:, i], fn[:, j], len(V))
        va += np.bincount(Q[:, i], ar / 4, len(V))
    vn /= np.linalg.norm(vn, axis=1)[:, None] + 1e-20; d = V - np.asarray(eye); vn *= -np.sign((d * vn).sum(1))[:, None]; S = lambda x: np.bincount(wall, x * va, n); w = np.maximum(S(np.ones(len(V))), 1e-20); c = np.stack([S(V[:, j]) for j in range(3)], 1) / w[:, None]; m = np.stack([S(vn[:, j]) for j in range(3)], 1); m /= np.linalg.norm(m, axis=1)[:, None] + 1e-20
    h = np.where(np.abs(m[:, 2:]) < .9, np.array([[0, 0, 1.]]), np.array([[1., 0, 0]])); e1 = np.cross(h, m); e1 /= np.linalg.norm(e1, axis=1)[:, None]; e2 = np.cross(m, e1); p = V - c[wall]; r = np.sqrt(np.maximum(S((p * p).sum(1)) / w * 2, 1e-12)); x, y = (p * e1[wall]).sum(1) / r[wall], (p * e2[wall]).sum(1) / r[wall]; a, b = (vn * e1[wall]).sum(1), (vn * e2[wall]).sum(1)
    XX = np.stack([np.stack([S(x * x), S(x * y)], 1), np.stack([S(x * y), S(y * y)], 1)], 1) / w[:, None, None] + np.eye(2) * 1e-3; AX = np.stack([np.stack([S(a * x), S(a * y)], 1), np.stack([S(b * x), S(b * y)], 1)], 1) / w[:, None, None]; M = AX @ np.linalg.inv(XX); M = (M + M.transpose(0, 2, 1)) / 2; l, U = np.linalg.eigh(M); want = np.where(np.abs(l) >= least, l, np.where(l > -.2, least, -least)); K = np.einsum("nij,nj,nkj->nik", U, want - l, U)[wall]
    flat = np.clip((.30 - np.abs(l).min(1)) / .15, 0, 1); flat = (flat * flat * (3 - 2 * flat))[wall]; print("walls bent while the planet glides in:", int((np.abs(want - l).max(1) > .02).sum()), "of", n, "of them flat, so they stay clear until it is there:", int((np.abs(l).min(1) < .225).sum()), flush=True); return ((K[:, 0, 0] * x + K[:, 0, 1] * y)[:, None] * e1[wall] + (K[:, 1, 0] * x + K[:, 1, 1] * y)[:, None] * e2[wall]) @ np.array(INTO)[:3, :3].T, flat.astype(np.float32)

def move_camera(st, wide=1.):
    """the film's camera, backing away from the knot instead of from the middle of the place foam, until 54.5 s (cam.pull)"""
    o = st.cam; c = o.data; R = np.array(INTO)[:3, :3]
    for f in st.grid:
        t = f / st.fps; g = grown(t); k = g / cam.scale(t); q = cam.pull(t); D = path.distance("foam", t); b = np.array(cam.place_camera(t))[:3, 3] / D; o.location = Vector((b * D * k + R @ (cam.HOME - CENTRE) * g * q).tolist()); o.keyframe_insert("location", frame=f)
        E = D * k + (1 - q) * cam.BEHIND; c.dof.focus_distance = E; c.dof.aperture_fstop = max(path.lens(t) * 1e-3 / max(cam.aperture(t) * path.width("foam", t) * k * wide, 1e-12), 1e-6); c.clip_start = E * 1e-3
        for p in ("focus_distance", "aperture_fstop"): c.dof.keyframe_insert(p, frame=f)
        c.keyframe_insert("clip_start", frame=f)

def only_wet(st, exact=True):
    """water that stays dry in this piece is thrown away, it only costs time and memory. The rest looks as in still 1: with the exact direction of its surface, which foam/place.py leaves out"""
    S = F.S; o = S["w"]; me = o.data; n = len(me.polygons); k = len(me.loops) // max(n, 1); q = np.empty(n * k, np.int32); me.loops.foreach_get("vertex_index", q); q = q.reshape(n, k); tau = TAU["W"][S["wu"]]; q = q[tau[q].min(1) < st.t1 + .2]; u, i = np.unique(q, return_inverse=True)
    if not len(q): bpy.data.objects.remove(o); S["w"] = None; return
    co = np.empty(3 * len(me.vertices), np.float32); me.vertices.foreach_get("co", co); w = mesh("water_wet", co.reshape(-1, 3)[u], i.reshape(q.shape), water()); w.matrix_world = o.matrix_world.copy(); bpy.data.objects.remove(o); wu = S["wu"] = S["wu"][u]; S["w"] = w; S["wb"] = tuple(a[u] for a in S["wb"]); me = w.data; z = np.load(f"{TOP}/out/foam/water_m.npz")
    F.floats(me, "tw", S["z"]["tw"][wu]); F.floats(me, "tau", TAU["W"][wu]); F.floats(me, "ds", TAU["ds"][wu]); F.vectors(me, "wn", z["wn"][wu]); exact or w.data.materials[0].node_tree.links.remove(next(n for n in w.data.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Normal"].links[0]); print("water", len(u), "points that turn wet here", flush=True)

def whole(f, k, t):
    """a wall is taken whole or not at all: its bend, its thickness and its height are measured over all of it, so a wall cut off at the edge of this piece would jump where the next piece begins"""
    own = f.owner(t); A, B = own[f.A], own[f.B]; key = np.minimum(A, B).astype(np.int64) * 100000 + np.maximum(A, B); key[A == B] = f.key[A == B]; u, i = np.unique(key, return_inverse=True); return (np.bincount(i, k, len(u)) > 0)[i]

def build(st, **kw):
    pick0, film0, mesh0 = F.pick, F.film_object, F.film_mesh; got = {}
    def pick(f, t0, t1):
        """which walls are measured, and which of them are drawn. What a wall looks like (is it a stick for the giant? lead/foam.py, cards) is measured against the middle of all walls, so all are measured in every piece, or a wall would be white in one piece and gold in the next. Those that stay dry in this piece are left out only when it is drawn"""
        soon = whole(f, TAU["V"][f.Q].min(1) < t1 + SOON, t1); alive = f.alive; f.alive = lambda t: alive(t) & soon; return pick0(f, t0, t1) if F.WHOLE else whole(f, pick0(f, t0, t1) & soon, t1)
    def film_mesh(*a): r = mesh0(*a); got["wall"], got["n"] = r[1], len(r[3]); return r
    def film_object(t):
        film0(t); S = F.S; X = S["fields"]; w, n = got["wall"], got["n"]; X["tau"] = TAU["V"][S["P"]]; X["late"] = np.minimum(X["tau"] + .24, 54.0); NOW["bow"], X["flat"], X["still"] = None, np.zeros(len(S["P"]), np.float32), np.zeros(len(S["P"]), np.float32)
        if st.t0 < cam.JOIN:
            V = S["rest"].astype(np.float64); NOW["bow"], X["flat"] = bows(V, S["Q"], w, n, cam.AT)
            k = np.max([F.cards(V, S["Q"], w, n, cam.foam_camera(x)[0][:3, 3]) for x in (52.8, 53.2, 53.6, 54.0)], 0)[w].astype(np.float32); X["flat"] = np.maximum(X["flat"], k); X["late"] += (54.0 - X["late"]) * k          # walls that show the giant as a long white stick or a pale card from where MY camera is (foam/place.py knows only still 1's): clear until the front is through, then they come in softly
            for p, q, r0, r1 in CLEAR: p, q = np.array(p) * 1e-3, np.array(q) * 1e-3; u = np.clip((V - p) @ (q - p) / ((q - p) @ (q - p)), 0, 1); k = np.clip((r1 - 1e3 * np.linalg.norm(V - p - u[:, None] * (q - p), axis=1)) / (r1 - r0), 0, 1) * (w == w[((V - (p + q) / 2) ** 2).sum(1).argmin()]); X["flat"] = np.maximum(X["flat"], k * k * (3 - 2 * k)).astype(np.float32); X["late"][k > 0] = 54.0
            for p in STILL: X["still"][w == w[((V - np.array(p) * 1e-3) ** 2).sum(1).argmin()]] = 1.
    F.WHOLE = kw.get("whole", os.environ.get("WHOLE", "1")) != "0"          # every picture has all of the foam round it, whatever piece it is drawn in: what stands outside the picture gives shade and is mirrored in the walls (foam/place.py does the same)
    F.pick, F.film_mesh, F.film_object = pick, film_mesh, film_object; F.build(st, **kw); move_camera(st, float(kw.get("open", 1))); F.S["w"] and only_wet(st, kw.get("wn", "1") != "0")
    side = np.array(INTO)[:3, :3] @ mylook.SLIDE; skin(st, F.S["mat"], tuple(float(x) for x in side))
    if F.S["w"]: seam(st, F.S["w"].data.materials[0])
    m = bpy.data.materials["card"]; g = G(m); r = next(n for n in m.node_tree.nodes if n.type == "MIX_SHADER"); s = r.inputs[0].links[0].from_socket; g.put(r.inputs[0], g.m("MULTIPLY", s, st.value(m.node_tree, lambda t: float(mylook.S(t, 52.8, 54.5)))))        # black space behind the foam opens to the dark cabin of still 1
    NOW.update(m=None, st=st, blur=not int(kw.get("light", 0)))
    if "crop" in kw: x0, x1, y0, y1 = map(float, kw["crop"].split(",")); r = bpy.context.scene.render; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0, x1, 1 - y1, 1 - y0

def update(st, f):
    t = f / st.fps; m = cam.moment(t); S = F.S
    if m != NOW["m"]:
        S["kw"]["light"] = int(t < cam.REST or not NOW["blur"]); old = S["o"]; F.update(st, m * st.fps); NOW["m"] = m
        if S["o"] is not old and NOW["bow"] is not None: F.vectors(S["o"].data, "bow", NOW["bow"])
        S["o"].data.update()
    k = grown(t) / grown(m); C = Matrix.Translation(Vector(CENTRE.tolist())); M = S["T"] @ C @ Matrix.Scale(k, 4) @ C.inverted()              # the whole foam grows all the time
    for o in (S["o"], S["w"]):
        if o: o.matrix_world = M
