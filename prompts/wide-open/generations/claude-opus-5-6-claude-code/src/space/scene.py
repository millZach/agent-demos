"""Space, film time 28.0 to 35.5 s (film frames 1680 to 2130). See NOTES.md.   tools/b light src/render.py -- space 1700-2130:10 --res 960x540 --spp 24"""
import math, os, sys
sys.path[:0] = [p for p in ("/root/work/wideopen/src", "/root/work/wideopen/space") if p not in sys.path]
import bpy, mathutils
import numpy as np
import look, clock, parts, eyes
import spkit as kit
import sppath as P
import spsky, spearth, spcircle, spflower, sppetals, spwing, sphand, spwake
from clock import smooth, smoother, BEAT, BAR

B = P.B; frame_on_river, hand_pose, eye_ground, fingertips, hand_matrix, last_open, last_scale, last_matrix = P.frame_on_river, P.hand_pose, P.eye_ground, P.fingertips, P.hand_matrix, P.last_open, P.last_scale, P.last_matrix
FLIGHT = 2030             # nothing of the flight (hand, butterfly, flowers) is in view before this frame
EARTH_END = 2046          # film frame (34.1 s) from which the land is behind us for good
GLOW_END = 2041           # from here on the soft light on the butterfly has no power left


def place(o, M, frames=None):
    o.rotation_mode = "QUATERNION"; m = mathutils.Matrix(np.asarray(M).tolist()); o.location, o.rotation_quaternion, o.scale = m.decompose()


def key_poses(o, frames, Ms, scale=None):
    """World matrices (or (4x4 rotation+position), with scale apart) as keyframes."""
    o.rotation_mode = "QUATERNION"; L, Q, last = [], [], None
    for M in Ms:
        m = mathutils.Matrix(np.asarray(M).tolist()); q = m.to_quaternion(); q = -q if last and last.dot(q) < 0 else q; last = q; L.append(m.to_translation()[:]); Q.append(q[:])
    look.keys(o, "location", frames[0], L); look.keys(o, "rotation_quaternion", frames[0], Q)
    if scale is not None: look.keys(o, "scale", frames[0], np.repeat(np.asarray(scale, float)[:, None], 3, 1))


# ------------------------------------------------------------------ the butterfly ahead
# Right after the join, at 29.95 s, it comes up over the lower edge: it climbs steeply ahead of us, its back turned to us, so that we see the blue of its wings, and as our gaze sinks to the land it tips forward and leads us. It shows us the way, small: where it is in the picture (x, y down from the top) and how wide (part of the picture). It stays clear of the place where the river turns into stars.
# Since 22 Dec, 21:30 it comes at once: at 29.20 s, on the beat, it rises close and large over the lower edge, out of our own light, passes us with one great calm stroke, is wide open on the beat at 29.78, leans over on 30.36 and takes our gaze down with it. From 31.5 s on nothing has changed.
GUIDE = np.array([(28.4, .625, 2.95, .50), (28.9, .61, 2.05, .56), (29.2, .60, 1.415, .57), (29.5, .585, .86, .52), (29.78, .565, .575, .43), (30.08, .555, .435, .315), (30.36, .55, .395, .235), (30.7, .525, .435, .160), (31.1, .46, .52, .095), (31.5, .36, .56, .074), (32.0, .30, .58, .060), (32.5, .37, .595, .053), (33.0, .52, .615, .055), (33.4, .63, .60, .060), (33.75, .68, .53, .070), (34.05, .66, .44, .095), (34.35, .57, .37, .15), (34.65, .46, .34, .23), (34.9, .39, .34, .30), (35.2, .36, .34, .32)])
_guide = [eyes._pchip(GUIDE[:, 0], GUIDE[:, k]) for k in (1, 2, 3)]; SPAN = 16.0; MORPHO_LIGHT = 4.0          # watts on every square metre of its wings


def _guided(t):
    e = P.eye(t); x, y, w = (float(g(t)) for g in _guide); h = math.tan(math.radians(e["hfov"]) / 2); d = np.asarray(e["m"])[:3, :3] @ np.array([(2 * x - 1) * h, (1 - 2 * y) * h * 9 / 16, -1.0]); return e["pos"] + np.array([0, 0, .9]) * spwing.stroke(t)["bob"] + d * SPAN * float(np.interp(t, [33.4, 34.0], [.62, 1])) / (2 * h * w)


_far = eyes._pchip([33.6, 33.9, 34.6, 35.85, 36.2, 36.5, 36.8, 37.33, 38.5], [70, 60, 29, 28, 38, 70, 120, 190, 270])          # clear behind the last star when that one opens


def _giant(t):
    f, u = P.river_basis(t); go = smooth(36.1, 37.1, t); b = np.cross(f, u); s = spwing.stroke(t); low = spwing.calm(t); dip = 0.0; far = float(_far(t)) * (1 + .40 * low + .30 * dip)          # low: while we look at our hand it flies a little further off, so that it stays whole in the picture
    yaw = math.radians(-3 + 9 * smooth(34.4, 35.2, t) + 2.5 * math.sin(t * 1.7 + .6) - 15 * go); el = math.radians(6.8 + 1.3 * low + 4.0 * dip + (2.4 - 1.3 * low) * s["bob"] + 8 * smooth(36.0, 36.6, t) + 4 * go)          # the stroke down lifts the body, on the way up it sinks
    d = P.unit(f * math.cos(yaw) * math.cos(el) + b * math.sin(yaw) * math.cos(el) + u * math.sin(el)); a = math.radians(46 - 5 * s["vel"]); r = math.radians((11 - 7 * low) * math.sin(t * 1.7 + 1.6)); x = P.unit(np.cross(d, u)); w = np.cross(x, d); w = w * math.cos(r) + x * math.sin(r); x = np.cross(d, w)
    turn = math.radians(s["turn"]); d2 = d * math.cos(turn) + x * math.sin(turn); return P.eye(t)["pos"] + d * far, d2 * math.cos(a) + w * math.sin(a), w * math.cos(a) - d2 * math.sin(a)


def morpho_place(t):
    """The morpho that leads us. First small over the river bends, across under the place where the river lifts, up beside the stream; from 34 s we catch up with it and it stands before us as wide as a third of the picture or more, one wing nearer to us."""
    k = smoother(33.95, 34.85, t); g, G = _guided(t) if k < 1 else None, _giant(max(t, 33.9))
    if k >= 1: return dict(pos=G[0], ahead=G[1], up=G[2], span=SPAN)
    e = P.eye(t)["pos"]; A, C = g - e, (_giant(t)[0] if t > 33.9 else g) - e; la, lc = np.linalg.norm(A), np.linalg.norm(C); pos = e + P.unit(A / la * (1 - k) + C / lc * k) * math.exp(math.log(la) * (1 - k) + math.log(lc) * k)
    up = np.array([0, 0, 1.]); up = up if t < 33.3 else P.unit(up * (1 - smooth(33.3, 34.1, t)) + P.river_basis(t)[1] * smooth(33.3, 34.1, t)); up0 = up; f = -P.eye(t)["m"][:3, 2]; f = P.unit(f - up * (f @ up)); yaw = math.radians(38 * math.tanh(float(_guide[0](t + .12) - _guide[0](t - .12)) / .24 / .30)); v = f * math.cos(yaw) + np.cross(f, up) * math.sin(yaw)          # it heads where we look, turned to the side it drifts to in the picture
    side = P.unit(np.cross(v, up)); up = np.cross(side, v); a = math.radians(32); bank = math.radians(15 * math.sin((t - 31.9) * 2.3)); ah, u = v * math.cos(a) + up * math.sin(a), up * math.cos(a) - v * math.sin(a); u = u * math.cos(bank) + side * math.sin(bank)
    b = 1 - smoother(31.25, 32.15, t) + .55 * smooth(33.0, 33.5, t)                # its body upright, its back to us: while it is over us or level with us we would otherwise see the brown underside
    if b > 0:
        to = -P.unit(pos - e); U = P.unit(np.array([0, 0, 1.]) if t < 33.3 else up0); flat = P.unit(to - U * (to @ U)); D = P.unit(flat + to * .7); H = P.unit(U - D * (D @ U)); X = np.cross(H, D); r = math.radians(-13 * smooth(29.9, 30.8, t) * (1 - smooth(31.3, 31.9, t)) + 9 * math.sin((t - 30.0) * 3.1)); H, X = H * math.cos(r) + X * math.sin(r), X * math.cos(r) - H * math.sin(r); q = math.radians(12 * math.sin((t - 29.7) * 2.3)); D = D * math.cos(q) + X * math.sin(q)
        c = 1 - smoother(30.25, 31.15, t)          # as it passes us we look straight up: there it stands upright in our picture, its head away from us, its blue back to us, and on 30.36 it leans over to one side
        if c > 0:
            E = P.eye(t)["m"]; fw = P.unit(pos - e); up_ = P.unit(E[:3, 1] - fw * (E[:3, 1] @ fw)); p = math.radians(float(np.interp(t, [29.0, 29.8, 30.4], [38, 26, 40]))); H1, D1 = up_ * math.cos(p) + fw * math.sin(p), up_ * math.sin(p) - fw * math.cos(p); X1 = np.cross(H1, D1); r = math.radians(-9 * smooth(28.9, 29.3, t) * (1 - smooth(29.4, 29.8, t)) + 26 * smoother(30.0, 30.6, t)); H1, X1 = H1 * math.cos(r) + X1 * math.sin(r), X1 * math.cos(r) - H1 * math.sin(r)
            H = P.unit(H * (1 - c) + H1 * c); D = D * (1 - c) + D1 * c; D = P.unit(D - H * (D @ H))
        ah, u = ah * (1 - b) + H * b, u * (1 - b) + D * b
    ah = P.unit(ah * (1 - k) + G[1] * k); u = u * (1 - k) + G[2] * k; u = P.unit(u - ah * (u @ ah)); return dict(pos=pos, ahead=ah, up=u, span=SPAN * float(np.interp(t, [33.4, 34.0], [.62, 1])))


def morpho_pose(t):
    p = morpho_place(t); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = np.cross(p["ahead"], p["up"]), p["ahead"], p["up"], p["pos"]; return M


def wing(t): return spwing.stroke(t)["phi"]


class StandInButterfly:
    def __init__(s, c):
        def fn(n):
            p = n("ShaderNodeTexCoord", out="Object"); g = n.noise(p, .16, 8, .62, 1.4); st = n.noise(p, 1.4, 3, .6); e = n.attr("edge"); blue = n.mix(n.ramp(g, .35, .7), (.01, .09, .75), (.10, .55, 1.0)); return n.emit(n.mix(e, blue, (.004, .004, .010)), n.add(.6, n.mul(n.ramp(st, .66, .72), 6.0)))
        m = kit.material("space stand-in wing", fn); s.w = []
        for sg in (-1, 1):
            a = np.linspace(-1.25, 1.35, 60); r = 30 * (1 - .20 * np.exp(-((a + .05) / .16) ** 2)) * (.86 + .14 * np.cos(a * 1.6)); k = np.linspace(.03, 1, 10); A, K = np.meshgrid(a, k); Rr = np.interp(A, a, r) * K; v = np.stack([sg * Rr * np.cos(A), Rr * np.sin(A), 0 * A + .8 * np.sin(K * 3)], -1).reshape(-1, 3); o = kit.mesh("space stand-in wing", v, kit.grid(10, 60), m, c=c, edge=(K ** 6).ravel()); s.w.append(o)

    def animate(s, frames):
        for o, sg in zip(s.w, (-1, 1)):
            Ms = []
            for f in frames: a = math.radians(-wing(f / 60) * sg); M = morpho_pose(f / 60).copy(); c, n = math.cos(a), math.sin(a); M[:3, :3] = M[:3, :3] @ np.array([[c, 0, n], [0, 1, 0], [-n, 0, c]]); Ms.append(M)
            key_poses(o, frames, Ms)


# ------------------------------------------------------------------ our hand, in the frame of our eyes: x right, y up, z back
class StandInHand:
    def __init__(s, c):
        m = kit.material("space stand-in skin", lambda n: n.bsdf(Base__Color=(.42, .22, .14, 1), Roughness=.45)); V, F, k = [], [], 0

        def tube(pts, rad):
            nonlocal k
            pts, rad = np.array(pts, float), np.array(rad, float); u = np.linspace(0, 1, 9); pt = P.spline(np.linspace(0, 1, len(pts)), pts)(u); r = np.interp(u, np.linspace(0, 1, len(rad)), rad); t = P.unit(np.gradient(pt, axis=0)); a = P.unit(np.cross(t, [0, 0, 1.])); b = np.cross(a, t); q = np.linspace(0, 2 * np.pi, 13)[:-1]; V.append((pt[:, None] + r[:, None, None] * (np.cos(q)[None, :, None] * a[:, None] + np.sin(q)[None, :, None] * b[:, None])).reshape(-1, 3)); F.append(kit.grid(9, 12, True) + k); k += 108
        for i, (x, l) in enumerate(((-.033, .078), (-.011, .088), (.011, .082), (.032, .064))): tube([(x * .8, .02, 0), (x * 1.05, .045 + l * .35, .004), (x * 1.15, .045 + l * .75, -.012), (x * 1.18, .045 + l, -.034)], [.0105, .0095, .0085, .005])
        tube([(-.03, -.04, -.005), (-.06, -.005, -.012), (-.072, .03, -.022)], [.013, .011, .006]); tube([(0, -.30, .03), (0, -.10, .01), (0, -.03, .0), (0, .045, .002)], [.040, .030, .040, .036]); s.o = kit.mesh("space stand-in hand", np.concatenate(V), np.concatenate(F), m, c=c)

    def animate(s, frames): key_poses(s.o, frames, [hand_matrix(f / 60) for f in frames])


# ------------------------------------------------------------------ the stars that open
ASIDE = {15: dict(out=-.24, rush=2.0), 16: dict(out=-.32, rush=1.8, slow=1.8)}          # the last two stars open where our wrist passes (2160 to 2174): they glide aside to the left, the big one opens more slowly, else petals grow through the forearm (check_petals.py)


def touched():
    """Stars our fingers touch: time, place in the stream (q, lat, hgt), size, when it opens. On every half beat of the music the next finger dips in and a big one opens there; small ones between."""
    g = np.random.default_rng(31); out = []
    for k in range(60):
        t = P.M_(sphand.FIRST) + k * clock.MUSIC / 8
        if t > 36.10: break
        big = k % 4 == 0; full = k % 8 == 0; t += 0 if big else g.uniform(-.02, .02); s, x, h = sphand.tip(t, sphand.ORDER[(k // 4) % 4] if big else int(g.integers(2, 6))); out.append(dict(t=t, q=s - spsky.flow(t) + (0 if big else g.uniform(-.03, .03)), lat=x + (0 if big else g.uniform(-.02, .02)), hgt=.026 if big else .010 + g.uniform(0, .015), size=(.135 if full else .108) if big else g.uniform(.022, .048), out=0., face=.42, turn=g.uniform(0, 6.28), lean=g.normal(0, .12, 2), seed=k))
    for w in out: w.update(ASIDE.get(w["seed"], {}))
    return out


def answering():
    """Stars all over the river near us that open too, in waves that run out from our hand on the beats."""
    g = np.random.default_rng(77); out = []; q0 = P.along(35.0) - spsky.flow(35.0) + .6; x0 = float(P._x(35.0))
    for k in range(190):
        near = k < 70; r = g.uniform(.5, 7.5) if near else g.uniform(6, 60); a = g.uniform(-.5, 3.3) if near else g.uniform(.9, 2.2); lat = x0 + .35 + r * math.cos(a) * (1 if near else .55); q = q0 + r * math.sin(a) + (g.uniform(0, 1.5) if near else 4)
        if abs(lat) > 15 or (near and -1.1 < lat - x0 < 1.6 and abs(q - q0) < .55): continue
        n = 24 + int(1 + r / 2.0) if near else 26 + int(r / 11); out.append(dict(t=P.M_(n) + g.uniform(0, .10), q=q, lat=lat, hgt=g.uniform(-.01, .05), size=g.uniform(.07, .17) * (1 if near else 2.0), out=0., face=.72, turn=g.uniform(0, 6.28), lean=g.normal(0, .22, 2), seed=100 + k, far=True))
    return out


def opened(t, w):
    a = (t - w["t"]) / (w.get("slow", 1.) if t > w["t"] else 1.); return float(np.clip(1 - math.exp(-max(0, a) * 5.2), 0, 1) * smooth(-.02, .30, a) * 1.04 + .07 * smooth(-.25, 0, a)), smoother(-.20, .55, a)


def wake_pose(w, t):
    """Where one of the opened stars floats, how large it is, how far it is open."""
    a = max(0, t - w["t"]); k, z = opened(t, w); gone = 1 - math.exp(-a * w.get("rush", 1.1)); M = frame_on_river(w["q"] + spsky.flow(t) + w.get("on", 0.) * gone, w["lat"] + w["out"] * gone, w["hgt"] + .05 * (1 - math.exp(-a * 1.5)) * min(1, w["size"] / .1)); c, n = math.cos(w["turn"] + a * .35), math.sin(w["turn"] + a * .35); lx, ly = w["lean"] * (1 - math.exp(-a * 2)); M[:3, :3] = M[:3, :3] @ np.array([[1, 0, ly], [0, 1, -w["face"] + lx], [-ly, w["face"] - lx, 1]]) @ np.array([[c, -n, 0], [n, c, 0], [0, 0, 1]]); u, _, v = np.linalg.svd(M[:3, :3]); M[:3, :3] = u @ v; return M, max(1e-4, w["size"] * 1.5 * z), k


def real(name, get):
    """The real butterfly or hand. A stand-in must never slip into the film: only with SPACE_STANDIN=1 (lite.py) do we go on without it."""
    try: m = parts.get(name); return m, get(m)
    except Exception as e:
        if not os.environ.get("SPACE_STANDIN"): raise
        print("STAND-IN", name, e); return None


def _whole(m, q):
    """The giant with all its scales. butterfly.load gives a run that lies outside its own seconds in the room (look.RANGE) the light version, which has no single wings: so the range is hidden from it for a moment."""
    keep, look.RANGE = look.RANGE, None
    try: return m.giant(q)
    finally: look.RANGE = keep


def wrist(t):
    """Wrist frame for hands.reach: the palm's middle is 7.5 cm ahead of it. Fingers point ahead and a little in and down, so that their tips are in the water."""
    M = hand_matrix(t).copy(); M[:3, 3] = M[:3, 3] - M[:3, 1] * .075; return M


def shoulder(t):
    """Our right shoulder: beside and under our eyes, whatever way we look. While our gaze still turns towards the river (until 34.8 s) and when it turns away to the last star (from 36.1 s) it hangs on our body, not on the river: else the sleeve sweeps past close before the lens (2071 to 2074)."""
    s, x = eye_ground(t); on = frame_on_river(s - .015, x + .20, float(P._h(t)) - .19)[:3, 3]; k = smooth(34.72, 34.95, t) * (1 - smooth(36.05, 36.25, t)); m = P.eye(t)["m"]; low = 1 - hand_pose(t)["k"]
    return on * k + (m[:3, 3] + m[:3, :3] @ np.array([.19 + .06 * low, -.20 - .20 * low, -.045 + .10 * low])) * (1 - k)


# ------------------------------------------------------------------ for src/render.py
class Gate:
    """A picture must not depend on the other frames of its run. What a run loads for some of its frames only (land and house, hand and star flowers) hangs on such a gate: outside its own frames it is shrunk to nothing and its lamps have no power,
    just as if it had not been loaded. Without it the dark land stood in the petals of the last star, and two far lamps changed the grain of the petals. Proof in numbers: pure.sh."""
    def __init__(s, name, here): s.name, s.here, s.old = name, here, set(bpy.context.scene.collection.all_objects)          # before anything of it is loaded

    def close(s):
        """Afterwards: takes everything that is new."""
        new = [o for o in bpy.context.scene.collection.all_objects if o not in s.old]; s.o = bpy.data.objects.new(f"space gate {s.name}", None); bpy.context.scene.collection.objects.link(s.o); s.lamps = [(o.data, o.data.energy) for o in new if o.type == "LIGHT"]
        for o in new:
            if o.parent is None: o.parent = s.o
        return s

    def animate(s, F):
        """First of all in animate(): a lamp that has its own keys gets them later and must be dark by itself outside."""
        on = [float(s.here(f)) for f in F]; hold(s.o, "scale", F[0], [[k or 1e-9] * 3 for k in on])
        for d, full in s.lamps: hold(d, "energy", F[0], [full * k for k in on])
        for o in s.o.children:
            for m in o.modifiers:
                if m.type == "NODES" and m.node_group and "here" in m.node_group.nodes: hold(m.node_group, 'nodes["here"].outputs[0].default_value', F[0], on)


def build(q):
    r = look.RANGE or (1690, 2250); S = dict(q=q); S["cam"] = cam = look.camera(); cam.data.clip_end = 60000; spsky.world(); c = kit.coll("space sky"); S["rail"] = rail = spsky.rail_mesh(c); S["ribbon"] = spsky.ribbon(c); S["sheets"] = spsky.sheets(c); S["stars"] = spsky.stars(c, cam, rail, q); S["clouds"] = spsky.clouds(c, cam, q); S["lamps"] = spsky.lamps(c, None)
    S["gates"] = []
    if r[0] < EARTH_END: g = Gate("land", lambda f: f < EARTH_END); S["earth"], S["house"] = spearth.build(cam, q); S["gates"].append(g.close())
    f = kit.coll("space flight")
    if r[0] < spwake.LAST and not os.environ.get("NOWAKE"): S["lift"] = spwake.load(q)          # what rises with us and the butterfly, 29.0 to 31.5 s
    S["morpho"] = real("butterfly", lambda m: spwing.rimmed(_whole(m, "rough" if q == "rough" else "final"))) or StandInButterfly(f)
    if isinstance(S.get("morpho"), tuple) and r[0] < GLOW_END:                      # a soft light from our side, only for the butterfly, while it shows us its back against the dark
        c2 = bpy.data.collections.new("space morpho lit"); h = S["morpho"][1]
        for o in {o.name: o for o in h.parts.values()}.values(): c2.objects.link(o)
        L = bpy.data.lights.new("space morpho light", "POINT"); L.shadow_soft_size = 6; L.color = (.80, .90, 1.0); L.energy = 0; o = S["glow"] = bpy.data.objects.new("space morpho light", L); kit.put(o, f); o.light_linking.receiver_collection = c2; o.visible_camera = o.visible_glossy = o.visible_transmission = False
    if r[1] > FLIGHT:
        g = Gate("flight", lambda f: f > FLIGHT)
        S["hand"] = real("hands", lambda m: m.load(q, parts=("reach",))) or StandInHand(f); S["wake"] = [(w, spflower.star_flower(0, w["seed"] % 7 if "far" in w else w["seed"], "far" if "far" in w else "near" if w["size"] > .06 else "far", c=f, name=f"space wake {w['seed']:03d}")) for w in touched() + answering()]; S["last"] = spflower.star_flower(0, 5, "hero", c=f, name="space last flower", soft=22.0); S["last"]["rosy"] = 0.0
        S["wakes"] = sphand.wakes(f, rail)
        L = bpy.data.lights.new("space key", "AREA"); L.shape = "DISK"; L.size = 2.2; L.color = (1.0, .88, .82); l = S["key"] = bpy.data.objects.new("space key", L); kit.put(l, f); L2 = bpy.data.lights.new("space rim", "AREA"); L2.shape = "DISK"; L2.size = 1.6; L2.color = (.48, .80, 1.0); l2 = S["rim"] = bpy.data.objects.new("space rim", L2); kit.put(l2, f); L.energy, L2.energy = 24, 22; L3 = bpy.data.lights.new("space touch", "POINT"); L3.shadow_soft_size = .05; L3.color = (1.0, .86, .70); l3 = S["touch"] = bpy.data.objects.new("space touch", L3); kit.put(l3, f); l3.visible_camera = l3.visible_glossy = l3.visible_transmission = False; l.visible_glossy = l2.visible_glossy = l.visible_transmission = l2.visible_transmission = l.visible_camera = l2.visible_camera = False
        S["gates"].append(g.close())
    return S


def hold(owner, path, f0, values):
    """Like look.keys (values: one per whole frame from f0 on), but nothing changes while a shutter is open: the steps lie halfway between two pictures of this run (look.SHOTS, own times, maybe between whole frames), and each picture has the value
    at its own time, between two whole frames on a straight line, just as our eyes move. Without SHOTS every whole frame counts as a picture."""
    v = np.asarray(values, float); v = v.reshape(len(v), -1); F = np.arange(len(v)) + float(f0); u = np.unique(np.round([x for x in look.SHOTS or () if F[0] <= x <= F[-1]], 6)); u = u if len(u) else F
    at = np.concatenate([[F[0] - .5], (u[1:] + u[:-1]) / 2]); a = owner.animation_data_create()
    if not a.action: a.action = bpy.data.actions.new(owner.name)
    for i, col in enumerate(v.T):
        c = a.action.fcurve_ensure_for_datablock(owner, path, index=i); old = np.empty(len(c.keyframe_points) * 2); c.keyframe_points.foreach_get("co", old); old = old.reshape(-1, 2); old = old[(old[:, 0] < F[0] - 1) | (old[:, 0] > F[-1])]
        co = np.vstack([old, np.stack([at, np.interp(u, F, col)], 1)]); co = co[np.argsort(co[:, 0])]; c.keyframe_points.clear(); c.keyframe_points.add(len(co)); c.keyframe_points.foreach_set("co", co.ravel()); c.keyframe_points.foreach_set("interpolation", np.zeros(len(co), int)); c.update()


def animate(S, f0, f1):
    s = bpy.context.scene; s.cycles.transparent_max_bounces = 96; s.cycles.max_bounces = 10; F = list(range(f0 - 1, f1 + 2)); cam = S["cam"]; E = [P.eye(f / 60) for f in F]; key_poses(cam, F, [e["m"] for e in E]); look.keys(cam.data, "lens", F[0], [18 / math.tan(math.radians(e["hfov"]) / 2) for e in E]); cam.data.dof.use_dof = True; look.keys(cam.data, "dof.focus_distance", F[0], [e["focus"] for e in E]); look.keys(cam.data, "dof.aperture_fstop", F[0], [e["fstop"] for e in E]); spsky.set_clock(F)
    for o in S["lamps"]: look.keys(o.data, "energy", F[0], [o["full"] * (1 - smooth(33.7, 34.5, f / 60)) * (1 + (-.35 if "dusk" in o.name else 1.1) * smooth(29.3, 30.3, f / 60) * (1 - smooth(32.4, 33.2, f / 60))) for f in F])      # the look back down: less of the low red light, more of the night sky's
    spsky.dome_sharp(s.render.resolution_x)
    for g in bpy.data.node_groups:                   # stars stay the same size in the picture at any resolution
        if "pixel" in g.nodes and g.name != "space dome": g.nodes["pixel"].outputs[0].default_value = 1.24 * .5 * 2 * math.tan(math.radians(37.5)) / max(1700, s.render.resolution_x)      # small previews keep the star size of a large picture
    for g in bpy.data.node_groups:
        if "run" in g.nodes: look.keys(g, 'nodes["run"].outputs[0].default_value', F[0], [P.R.fly + spsky.flow(f / 60) * 1.0 - P.R.fly for f in F])
        if "run0" in g.nodes: hold(g, 'nodes["run0"].outputs[0].default_value', F[0], [P.R.fly + spsky.flow(f / 60) * 1.0 - P.R.fly for f in F])
    hold(spsky.still_eye(), "location", F[0], [e["m"][:3, 3] for e in E])
    for g in S["gates"]: g.animate(F)
    if "swarm" in S: sppetals.animate(S["swarm"], f0, f1)
    if S.get("house") and f0 < EARTH_END and f0 > 1850 and not S.get("opened"): S["house"][0].animate(S["house"][1], 1850, 1851)          # maloca opens its roof only in a run that begins before 31 s; without this a run that begins later shows it shut
    S["opened"] = True
    if S.get("house") and f0 < EARTH_END: a = min(f1, EARTH_END); S["house"][0].animate(S["house"][1], f0, a); spcircle.bloom(f0, a, S["house"][0].rings); spcircle.animate(S["house"][2], f0, a)
    if "lift" in S: spwake.animate(S["lift"], f0, min(f1, max(f0, spwake.LAST)))          # also in a stretch after its end, if the run skips there: there everything of it is nothing
    if "lift" in S: hold(S["lift"]["top"], "scale", F[0], [[1.0 if f < spwake.BELOW else 1e-9] * 3 for f in F])
    if "morpho" not in S: return
    if isinstance(S["morpho"], tuple): spwing.fly(S["morpho"][1], f0, f1, morpho_place)
    else: S["morpho"].animate(F)
    if "glow" in S:
        at, en = [], []
        for f in F: t = f / 60; e = P.eye(t); w = morpho_place(t); d = w["pos"] - e["pos"]; q = e["pos"] + d * .45 + e["m"][:3, 1] * np.linalg.norm(d) * .22 + e["m"][:3, 0] * np.linalg.norm(d) * .14; at.append(q); en.append(MORPHO_LIGHT * 4 * math.pi * float(np.sum((q - w["pos"]) ** 2)) * (1 - .75 * smooth(31.4, 32.2, t)) * (1 - smooth(33.4, 34.0, t)))
        look.keys(S["glow"], "location", F[0], at); look.keys(S["glow"].data, "energy", F[0], en)
    if "hand" not in S: return
    if isinstance(S["hand"], tuple): sphand.reach(S["hand"][1], S["hand"][0], f0, f1, lambda t: .10 * smooth(34.8, 35.3, t), shoulder)
    else: S["hand"].animate(F)
    for w, o in S["wake"]:
        Ms, sc, op = [], [], []
        for f in F:
            M, size, k = wake_pose(w, f / 60); Ms.append(M); sc.append(size); op.append(k)
        key_poses(o, F, Ms, sc); spflower.key_open(o, F, op)
    look.keys(S["touch"].data, "energy", F[0], [2.0 * P.hand_pose(f / 60)["k"] * (.30 + clock.pulse(f / 60, .375, .14, .8)) for f in F]); look.keys(S["touch"], "location", F[0], [(lambda s, x, h: P.at(s) + P.at(s, "b") * x + P.at(s, "n") * .035)(*fingertips(f / 60)) for f in F])
    o = S["last"]; M = last_matrix(); key_poses(o, F, [M] * len(F), [last_scale(f / 60) for f in F]); spflower.key_open(o, F, [last_open(f / 60) for f in F]); kit.fast_keys(o, '["rosy"]', F, [P.last_rosy(f / 60) for f in F])
    for o, off in ((S["key"], (-1.3, -.2, 1.5)), (S["rim"], (1.7, 1.6, .7))):
        Ms = []
        for f in F: h = hand_matrix(f / 60); s0, x = eye_ground(f / 60); M = frame_on_river(s0 + .55 + off[1], x + .3 + off[0], .1 + off[2]); z = P.unit(M[:3, 3] - h[:3, 3]); a = P.unit(np.cross([.1, .9, .3], z)); M[:3, 0], M[:3, 1], M[:3, 2] = a, np.cross(z, a), z; Ms.append(M)
        key_poses(o, F, Ms)
