"""The soap film of the place "room": its faint sheen, its shape, the bubble on the wire. film(st) makes all of it (15.0 to 30 s) and keeps itself up to date: a handler runs at every new frame, nobody has to call anything.

HOW THE PICTURE IS MADE. The film is a true mirror (thin film, no paint) and every direction in it is the true one of the mesh. The planet in it is the giant of world.giant() with its own clouds and colours. Until 19.2 s the camera stands 4.5 mm in front of it and its lens opens (path.lens_of).
THE SHEEN is all one sees of the film itself while it is calm: about 104 nm thick (silver to pale straw) with broad soft waves of thickness that slide slowly. They come in sizes; the size that fits the width of the picture is always the one that counts, so the film
    never looks like a pattern and is never quite even. The far wall is only half as thick: its planet is darker and cooler. Towards the bubble's edge and downwards the film gets thicker and more coloured.
THE SHAPE is a radius over the ball: waves, a peak where the wire still holds it, and after 22.5 s the true swinging of a freed bubble (modes 2 to 24, each with its own pitch and its own end)."""
from soap import *
import os, numpy as np, path, stage
from events import WHEN
S = stage.smooth; V3 = lambda v: np.array(v, float); f4 = np.float32
unit = lambda a: a / np.linalg.norm(a, axis=-1, keepdims=True); dot = lambda a, b: (a * b).sum(-1, keepdims=True); refl = lambda d, n: d - 2 * dot(d, n) * n
GIANT, OUT, NH = V3(PLANET_DIR), V3(VIEW), V3(N_HIT)
EX = unit(np.cross(V3(LAT), NH)); EY = unit(np.cross(NH, EX))                                        # axes on the film, as in soap.stormy: belts along EX
NQ = unit(V3(POLE) - GIANT * (V3(POLE) @ GIANT)); EQ = unit(np.cross(NQ, GIANT))                     # axes round the giant: NQ = its north
FREE, TREMBLE, BIG = WHEN["bubble_free"], WHEN["wobble"], WHEN["wobble_big"]
CLEAR, LOT, MIRROR = 19.95, float(os.environ.get("LOT", .4)), os.environ.get("MIRROR", "1") != "0"                                          # from here one begins to see the cabin behind the planet; MIRROR=0: the real film everywhere
RING_Y, RING_R = LOOP_C.y, LOOP_R
flat = lambda r: np.stack([(r * EQ).sum(-1), (r * NQ).sum(-1)], -1) * 2 / (1 + dot(r, GIANT))
def round_(X): s = (X ** 2).sum(-1, keepdims=True); return (GIANT * (4 - s) + 4 * (X[..., :1] * EQ + X[..., 1:] * NQ)) / (4 + s)

# ---------------------------------------------------------------- the bubble's size, place and shape
def radius(t): return BUBBLE_R + .0007 * S(t, 20.5, 22.35)                                           # she still blows: it grows a little
PUSH, GO = .0108, .0026                                                                              # how far the breath has pushed it (metres) when it comes free, and how far it still glides then
def middle(t):
    r = radius(t); y = RING_Y - math.sqrt(r * r - RING_R ** 2) if r > BUBBLE_R else 0.; u = min(max((t - 21.85) / (FREE - 21.85), 0), 1); y -= PUSH * u ** 2
    if t > FREE: s = t - FREE; y -= GO * (1 - math.exp(-s * PUSH * 2 / (FREE - 21.85) / GO)) + .0024 * (1 - math.exp(-s / .9)) + .0005 * s
    d = -y; return np.array([.10 * d, y, .035 * d]) if d > 0 else np.array([0., y, 0.])
def holds(t):
    """radius of the circle in which the film still clings to the wire's skin: 22 mm = on the wire, 0 = free"""
    u = min(max((t - 21.85) / (FREE - 21.85), 0), 1); return RING_R * (1 - u ** 1.7) ** .66
# waves: direction on the ball (EX, EY, NH), waves per radian, turns a second, height in mm, how much it runs (1) or stands (0), how much of it on the front, on the back. A wave bends the mirrored ring only if it is shorter than
# the planet's picture and runs aslant to it; that picture is small on the front (5 to 10 mm) and large on the back
WAVES = [((1., .25, 0), 13., 2.3, .26, .35, .30, 1.), ((-.3, 1., 0), 17., 3.0, .165, .25, .40, 1.), ((.8, -.7, .2), 23., 3.9, .082, .5, .6, 1.), ((.5, .9, .1), 31., 5.1, .026, .6, .6, 1.), ((.2, -.6, 1.), 7.5, 1.7, .38, .2, .4, 1.),
         ((1., .85, 0), 31., 2.9, .135, .25, 1., 0.), ((-.75, 1., 0), 38., 4.1, .065, .3, 1., 0.), ((1., -.35, 0), 46., 5.3, .022, .5, 1., 0.)]
def kick(u, up, down): return 0. if u <= 0 else (1 - math.exp(-(u / up) ** 2)) * math.exp(-u / down)
def tremble(t):
    """how strong the waves are"""
    return .20 * kick(t - TREMBLE, .10, .55) + 1.0 * kick(t - BIG, .13, .62) + .13 * S(t, 20.2, 20.8) * (1 - S(t, 22.9, 24.2)) + .24 * kick(t - FREE, .06, .40)
MODES = np.arange(2, 25); PITCH = 3.1 * np.sqrt((MODES * (MODES - 1) * (MODES + 1) * (MODES + 2) / (2 * MODES + 1)) / (24 / 5)); LAST = .58 * (2 / MODES) ** 1.25         # turns a second and seconds until a third is left
TIP, WIDE = .0032, .115; PULL, RECOIL = {2: .0016, 3: .0006}, {2: -.0034, 3: -.0017, 4: -.0008, 5: -.0004}                                                 # the peak at the wire when it lets go, its width in radians; how far the bubble is drawn out then
def legendre(c):
    P = [np.ones_like(c), c]
    for n in range(2, 25): P.append(((2 * n - 1) * c * P[-1] - (n - 1) * P[-2]) / n)
    return P
def _tip():
    x = np.linspace(0, np.pi, 6001); c = np.cos(x); f = np.exp(-np.sqrt(x ** 2 + .02 ** 2) / WIDE); P = legendre(c); return np.array([(2 * n + 1) / 2 * np.trapezoid(f * P[n] * np.sin(x), x) for n in range(25)])
_A = _tip()
# ---------------------------------------------------------------- three places made calmer (22:10 on 23 December, orders/wobble.md). CALM=abc in front of a command, any of the letters; without it everything is as before, to the last bit
CALM = os.environ.get("CALM", "abc")
# a: 19.35 to 21.18 s, the planet trembles softly instead of pumping: its size follows the bend of the film (height times waves per radian squared), so the short waves are lower and all of them slower. From 21.18 s on the old waves
WAVES_A = [((1., .25, 0), 13., 1.9, .26, .35, .30, .30), ((-.3, 1., 0), 17., 2.2, .165, .25, .40, .27), ((.8, -.7, .2), 23., 2.6, .082, .5, .5, .25), ((.5, .9, .1), 31., 2.9, .026, .6, .5, .25), ((.2, -.6, 1.), 7.5, 1.5, .38, .2, .4, .4),
           ((1., .85, 0), 31., 2.4, .110, .25, 1., 0.), ((-.75, 1., 0), 38., 2.9, .048, .3, 1., 0.), ((1., -.35, 0), 46., 3.3, .012, .5, 1., 0.)]
FIRST_A, BIG_A, REST_A, BACK_A = (.20, .12, .55), (1.6, .15, .30), .03, (20.93, 21.18)
def tremble_a(t): return FIRST_A[0] * kick(t - TREMBLE, *FIRST_A[1:]) + BIG_A[0] * kick(t - BIG, *BIG_A[1:]) + REST_A * S(t, 20.2, 20.8)
old_a = lambda t: S(t, *BACK_A) if "a" in CALM else 1.                                                # how much of the old waves
# b: 21.85 to 23.5 s, the planet in the far wall, seen through the wire ring: the peak at the wire and the short swings of the freed bubble stood exactly where it is mirrored and bent the film up to thirty times too much. Only within 35 degrees of the wire's middle; from 68 degrees on (the rim we see, the near wall) the bubble swings as before
TIP_B, WIDE_B = .00015, .40; PULL_B, SWING_B, HIGH_B, KICK_B, FAR_B, HOLD_B, EASE_B, END_B = .35, .35, .10, .05, .30, .5, .20, (23.0, 23.5)     # height and width of a round peak; share of the drawing out before (PULL), of the slowest swing (mode 2) and of the others; shiver when it comes free; share of the waves on the far side; seconds in which they reach the place where the wire was; seconds in which the swinging sets in; from when to when the old swinging takes over again
far_b = lambda t: 1 - (1 - FAR_B) * S(t, 21.85, 22.25) * (1 - S(t, *END_B)) if "b" in CALM else 1.
new_b = lambda t: 1 - S(t, *END_B) if "b" in CALM and t > 21.8 else 0.
def _tip_b():
    x = np.linspace(0, np.pi, 6001); c = np.cos(x); f = np.exp(-(x / WIDE_B) ** 2); P = legendre(c); return np.array([(2 * n + 1) / 2 * np.trapezoid(f * P[n] * np.sin(x), x) for n in range(25)])
_B = _tip_b()
# c: 21.6 to 23.85 s, the bubble's rim, far out of focus, no longer lies as a dark band on her face: where her face is behind it the film lets more through (THIN_C of it is not there). Only the rim (RIM_C: cosine of the angle at which the ray meets the film), so the mirrored planets stay as bright as they were, and only from her mouth upwards (CHIN_C, metres), so the window's gleam beside her chin stays too. FACE_C: middle and half size (metres) of her face in the plane of her eyes
THIN_C = .62; FACE_C, EYES_C, RIM_C, CHIN_C = (.005, .040, .060, .076), .0965, (.40, .68), (.002, .022)
less_c = lambda t: THIN_C * S(t, 21.6, 22.05) * (1 - S(t, 23.2, 23.85))
class Skin:
    """the ball's points once and for all; radius(t) -> how far each point is from the middle"""
    def __init__(s, p):
        s.p = p.astype(f4); s.c = p[:, 1].astype(f4); s.th = np.arccos(np.clip(p[:, 1], -1, 1)).astype(f4); th_r = math.asin(RING_R / BUBBLE_R); s.off = 1 - np.exp(-((s.th - th_r) / .16) ** 2); q = np.stack([p @ EX, p @ EY, p @ NH], -1).astype(f4)
        y = np.clip((-p[:, 1] - .2) / .6, 0, 1); y = (y * y * (3 - 2 * y)).astype(f4); set_ = lambda W, far=1.: [(q @ (unit(V3(k)) * n).astype(f4), 2 * math.pi * f, 1e-3 * a * (back * far + (front - back * far) * y), run) for k, n, f, a, run, front, back in W]; s.w = set_(WAVES); s.wa = set_(WAVES_A) if "a" in CALM else None; s.k0 = [1e-3 * a * front * y for k, n, f, a, run, front, back in WAVES] if "b" in CALM else None; s.P = [np.asarray(x, f4) for x in legendre(s.c.astype(float))]; x = np.clip((s.th - .61) / .58, 0, 1); s.far = (1 - x * x * (3 - 2 * x)).astype(f4)
    def __call__(s, t, free):
        r = np.full(len(s.p), radius(t), f4); a, far, b = tremble(t) * old_a(t), far_b(t), new_b(t)
        if s.wa and old_a(t) < 1:
            for i, (x, w, k, run) in enumerate(s.wa): u = w * (t - TREMBLE); r = r + f4(tremble_a(t) * (1 - old_a(t))) * s.off * k * ((1 - run) * np.sin(x + 1.3 * i) * math.sin(u + .5 * i) + run * np.sin(x + 2.1 * i - u))
        top = a
        if b: a = a - f4(b * (.24 - KICK_B) * kick(t - FREE, .06, .40)) * s.far
        if top > 1e-4:
            h = 0.
            for i, (x, w, k, run) in enumerate(s.w):
                if far < 1: k = s.k0[i] + (1 - f4(1 - far) * s.far) * (k - s.k0[i])
                u = w * (t - TREMBLE); h = h + k * ((1 - run) * np.sin(x + 1.3 * i) * math.sin(u + .5 * i) + run * np.sin(x + 2.1 * i - u))
            hold = 0. if free is None else S(t, FREE, FREE + .12) if free else 0.; hold = hold + f4(b * (S(t, FREE, FREE + HOLD_B) - hold)) * s.far if b and free else hold; r = r + a * h * (s.off + (1 - s.off) * hold)
        if not free:
            u = min(max((t - 21.6) / (FREE - 21.6), 0), 1)
            if u > 0:
                for n, k in PULL.items(): r = r + (k if not b else k * (1 - f4((1 - PULL_B) * S(t, 21.85, 22.3)) * s.far)) * u ** 3 * s.P[n]
            v = min(max((t - 21.85) / (FREE - 21.85), 0), 1)
            if v > 0: j = math.asin(min(holds(t) / radius(t), 1)); q = TIP * v ** 1.5 * np.exp(-np.sqrt(np.maximum(s.th - j, 0) ** 2 + .02 ** 2) / WIDE).astype(f4); r = r + (q if not b else q + s.far * (TIP_B * v ** 1.5 * np.exp(-(np.maximum(s.th - j, 0) / WIDE_B) ** 2) - q).astype(f4))      # inside the circle the wall keeps the ball's curve and is only drawn along
        else:
            u = t - FREE
            for n, f, l in zip(MODES, PITCH, LAST):
                k = ((TIP * _A[n] + PULL.get(int(n), 0.)) * math.cos(2 * math.pi * f * u) + RECOIL.get(int(n), 0.) * math.sin(2 * math.pi * f * u)) * math.exp(-max(u, -.01) / l)
                if b: q = (SWING_B if n == 2 else HIGH_B) * (1 - math.exp(-(max(u, 0) / EASE_B) ** 2)); d = b * (((TIP_B * _B[n] + PULL_B * PULL.get(int(n), 0.)) * math.cos(2 * math.pi * f * u) + q * RECOIL.get(int(n), 0.) * math.sin(2 * math.pi * f * u)) * math.exp(-max(u, -.01) / l) - k); r = r + f4(d) * s.far * s.P[n]
                if abs(k) > 1e-7: r = r + f4(k) * s.P[n]
        return r
    def points(s, t, free): return (s.p * s(t, free)[:, None] + middle(t).astype(f4)).astype(f4)
moving = lambda t: t > TREMBLE - .02

# ---------------------------------------------------------------- what the middle of the picture sees; how much larger the giant looks
def ray(t, du=0., dv=0.):
    at, look = stage.room_camera(t); at, d = V3(at), unit(V3(look) - V3(at)); e = unit(np.cross(d, (0, 0, 1.))); return at, unit(d + du * e + dv * np.cross(d, e))
def meet(at, d, t, far=False):
    """where a ray meets the still ball -> point of the unit ball, mirrored ray"""
    c, r = middle(t), radius(t); o = at - c; b = dot(o, d); q = b * b - dot(o, o) + r * r; h = np.sqrt(np.maximum(q, 0)); s = -b + h if far else -b - h; p = (o + d * s) / r; return p, refl(d, p)

# ---------------------------------------------------------------- the sheen
SECOND = lambda t: S(t, 19.3, 20.1)                                                                      # the second planet, mirrored in the far wall: its ring comes in from the right at 19.2 s, its globe at 19.7 s (second.py). Nothing may stand there in still 2, so it comes up out of the dark with the room
TRACE = .5                                                                                            # how much of the sheen's colour one sees before the room appears (the lead, 15:36: "just a trace of silver on the bright side, nothing in the dark")
EVEN, SOFTLY, FAR = 104., 8., .50                                                                     # nanometres; how far the sheen goes up and down from there; how thick the far wall is compared with the near one
SIZES = [.0050 * 3 ** i for i in range(7)]                                                            # mm: length of the waves of thickness, .005 to 3.6 mm on the film
def shares(w):
    """how much each size counts when the picture is w mm wide: most when one or two waves fill it, nothing when they would get small"""
    x = [math.log(w / l) for l in SIZES]; k = np.array([S(v, -.6, .5) * (1 - S(v, 1.05, 2.15)) for v in x]); return k / max(math.sqrt((k ** 2).sum()), .35)

class Film:
    def __init__(s, st, seg=None, colour=True):
        seg = seg or (1024 if st.size[0] > 1300 else 512); s.st, s.last, s.starred, s.dust, s.still = st, None, None, None, False; m, g = material("bubble"); val = lambda fn: st.value(g.t, fn)
        geo = g.add("ShaderNodeNewGeometry"); p = g.attr("rest", "Vector"); N, I = geo.outputs["Normal"], geo.outputs["Incoming"]; thick = s.sheen(g, p, val) if colour else 105.
        lp = g.add("ShaderNodeLightPath"); thick = g.m("MAXIMUM", thick, 14.); real = principled(g, g.m("MULTIPLY", thick, g.m("LESS_THAN", lp.outputs["Glossy Depth"], .5)))      # two planets, front wall and back wall. What is mirrored a third time (a dim veil beside them, all noise) is left out
        if MIRROR: s.plain(g, geo, N, I, thick, lp, real, colour)
        else: g.out(s.lighter(g, geo, lp, real))
        o = s.o = sphere(1., "bubble", m, seg); me = o.data; co = np.empty(len(me.vertices) * 3, f4); me.vertices.foreach_get("co", co); s.skin = Skin(co.reshape(-1, 3).astype(float)); me.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", co)
        o.visible_diffuse = o.visible_shadow = False; s.keys = []; h = st.blur / 2
        if st.t1 > TREMBLE - .1 and h > 0:                                                           # three shapes for each picture: shutter opens, middle, closes
            o.shape_key_add(name="middle", from_mix=False)
            for n, sg in (("opens", -1), ("closes", 1)):
                k = o.shape_key_add(name=n, from_mix=False); s.keys.append((k, sg * h)); k.value = 0.
                for f in st.frames:
                    for a, b_ in ((0, 0.), (h, 1.), (.5 if h < .49 else h + .01, 0.)): k.value = b_; k.keyframe_insert("value", frame=f + sg * a)
        s.skirt() if st.t1 > 21.8 and st.t0 < FREE else None; bpy.app.handlers.frame_change_pre.append(s.new_frame); s.new_frame(st.scene, frame=st.frames[0])
    def sheen(s, g, p, val):
        """thickness in nanometres at the point p of the ball"""
        st = s.st; h = [shares(path.width("room", t) * 1e3) for t in np.linspace(st.t0 - .05, st.t1 + .05, 25)]; d = EVEN
        for i, l in enumerate(SIZES):
            if max(x[i] for x in h) < .01: continue
            k = BUBBLE_R * 1e3 / l; u = (i * 2.4) % 6.28; ax, ay = EX * math.cos(u) + EY * math.sin(u), EY * math.cos(u) - EX * math.sin(u); x, y, z = (g.v("DOT_PRODUCT", p, tuple(q * k * f)) for q, f in ((ax, .55), (ay, 1.), (NH, 1.)))      # drawn out to twice the length in one direction
            n, _ = g.noise(g.xyz(g.m("ADD", x, val(lambda t, i=i: .10 * (t - 19.) + 3.1 * i)), g.m("ADD", y, val(lambda t, i=i: .33 * math.sin(.35 * (t - 17.) + i))), z), 1., 1, .4); d = g.m("ADD", d, g.m("MULTIPLY", g.m("SUBTRACT", n, .5), val(lambda t, i=i: float(shares(path.width("room", t) * 1e3)[i]) * SOFTLY * 3.2)))
        side = g.v("DOT_PRODUCT", p, tuple(NH)); up = g.v("DOT_PRODUCT", p, (0., 0., 1.)); c = g.v("DOT_PRODUCT", p, tuple(OUT)); edge = g.m("SUBTRACT", 1., g.m("MULTIPLY", c, c))                                                    # edge: 0 in the middle of the bubble as the camera sees it, 1 at its rim
        if st.t1 > 19.4:                                                                             # the whole bubble: large soft clouds of colour, thinner at the top, more colour at the rim
            q, _ = g.noise(g.v("ADD", g.v("SCALE", p, scale=2.3), g.xyz(val(lambda t: .05 * t), val(lambda t: .04 * math.sin(.4 * t)), 0.)), 1., 2, .45); whole = g.m("ADD", g.m("MULTIPLY", g.m("SUBTRACT", q, .5), 70.), g.m("ADD", g.m("MULTIPLY", up, -26.), g.m("MULTIPLY", g.m("POWER", edge, 4.), 62.)))
            d = g.m("ADD", d, g.m("MULTIPLY", whole, val(lambda t: S(t, 19.4, 21.4))))
        f = g.ramp(g.m("MULTIPLY_ADD", side, .5, .5), [(.38, FAR), (.62, 1.)], "EASE"); return g.m("MULTIPLY", d, f)
    def plain(s, g, geo, N, I, thick, lp, real, colour):
        """The film mirrors only 4 to 8 % of the light, so 9 of 10 samples find nothing: grain. But we know where the giant and its ring are mirrored. There every sample draws a lot: P of them go to the planet, the others through the film,
        each weighted so that the sum is the true one (P/P). While only black lies behind the film (until 19.55 s) all of them go to the planet. The film's own colour comes from skin/table.py, measured on the real film; the slight green of an even film is taken out,
        as a camera's white balance would do it. Everywhere else it is the real film"""
        val = lambda fn: s.st.value(g.t, fn); R = g.v("SUBTRACT", g.v("SCALE", N, scale=g.m("MULTIPLY", g.v("DOT_PRODUCT", N, I), 2.)), I); k = g.m("DIVIDE", 2., g.m("ADD", 1.0001, g.v("DOT_PRODUCT", R, tuple(GIANT)))); qx, qy = g.m("MULTIPLY", g.v("DOT_PRODUCT", R, tuple(EQ)), k), g.m("MULTIPLY", g.v("DOT_PRODUCT", R, tuple(NQ)), k)
        A = np.load(f"{ROOT}/out/skin/mirror.npy"); W = np.array([.2126, .7152, .0722], f4); e = A[0, int(EVEN)]; A = A * (e @ W) / e if colour else np.repeat((A @ W)[..., None], 3, -1)
        i = bpy.data.images.new("mirror", A.shape[1], A.shape[0], alpha=False, float_buffer=True); i.colorspace_settings.name = "Non-Color"; i.pixels.foreach_set(np.concatenate([A, np.ones((*A.shape[:2], 1), f4)], -1).ravel()); i.update(); i.pack()
        ang = g.m("DEGREES", g.m("ARCCOSINE", g.v("DOT_PRODUCT", N, I))); t = g.add("ShaderNodeTexImage", interpolation="Linear", extension="EXTEND"); t.image = i; g.put(t.inputs[0], g.xyz(g.m("DIVIDE", thick, 300.), g.m("DIVIDE", g.m("ADD", g.m("DIVIDE", ang, 8.), .5), float(len(A))), 0.)); film = t.outputs[0]
        if colour:                                                                                   # while one believes in a planet the sheen is only a trace, on the day side, and silver; then it becomes the film's own
            sx, sy, sg = (float(q @ unit(V3(SUN_DIR))) for q in (EQ, NQ, GIANT)); x, y = g.m("MULTIPLY", qx, 1 / .2757), g.m("MULTIPLY", qy, 1 / .2757); up_ = g.m("SQRT", g.m("MAXIMUM", g.m("SUBTRACT", 1., g.m("ADD", g.m("MULTIPLY", x, x), g.m("MULTIPLY", y, y))), 0.)); day = g.m("MULTIPLY_ADD", x, sx, g.m("MULTIPLY_ADD", y, sy, g.m("MULTIPLY", up_, -sg)))
            k = val(lambda t: S(t, 19.6, 21.0)); day = g.m("MINIMUM", g.m("MAXIMUM", g.m("DIVIDE", g.m("SUBTRACT", day, .05), .45), 0.), 1.); near = g.m("MULTIPLY", lp.outputs["Is Camera Ray"], g.m("SUBTRACT", 1., k)); w = g.m("ADD", g.m("MULTIPLY", near, g.m("MULTIPLY", day, TRACE)), g.m("SUBTRACT", 1., near)); film = g.mix(w, (float(e @ W),) * 3, film)
        if s.st.t0 < 20.1: cam = lp.outputs["Is Camera Ray"]; film = g.v("SCALE", film, scale=g.m("ADD", cam, g.m("MULTIPLY", g.m("SUBTRACT", 1., cam), val(SECOND))))
        n = unit(V3((bpy.context.view_layer.update(), bpy.data.objects["ring"].matrix_world.to_3x3().col[2])[1])); m = g.m("DIVIDE", PLANET_D * float(GIANT @ n), g.v("DOT_PRODUCT", R, tuple(n))); rr = g.v("LENGTH", g.v("SUBTRACT", g.v("SCALE", R, scale=m), tuple(GIANT * PLANET_D))); rr = g.m("DIVIDE", rr, PLANET_R)
        ring = g.m("MULTIPLY", g.m("GREATER_THAN", m, 0.), g.m("MULTIPLY", g.m("GREATER_THAN", rr, 1.18), g.m("LESS_THAN", rr, 2.38))); disc = g.m("LESS_THAN", g.m("ADD", g.m("MULTIPLY", qx, qx), g.m("MULTIPLY", qy, qy)), .285 ** 2); k = g.m("MULTIPLY", g.m("MAXIMUM", ring, disc), s.own(g, geo, lp))
        P = val(lambda t: 1 - (1 - LOT) * S(t, CLEAR - .4, CLEAR)); w = g.add("ShaderNodeTexCoord").outputs["Window"]; dice = g.add("ShaderNodeTexWhiteNoise", noise_dimensions="4D"); g.put(dice.inputs["Vector"], g.v("SCALE", w, scale=977.)); g.put(dice.inputs["W"], val(lambda t: 7.31 * t)); hit = g.m("LESS_THAN", dice.outputs[0], P)
        a = g.add("ShaderNodeBsdfAnisotropic"); a.inputs["Roughness"].default_value = 0.; g.put(a.inputs["Color"], g.v("SCALE", film, scale=g.m("DIVIDE", 1., P))); b = g.add("ShaderNodeBsdfRefraction"); b.inputs["Roughness"].default_value = 0.; b.inputs["IOR"].default_value = 1.; g.put(b.inputs["Color"], g.v("SCALE", g.v("SUBTRACT", (1., 1., 1.), film), scale=g.m("DIVIDE", 1., g.m("MAXIMUM", g.m("SUBTRACT", 1., P), .02))))
        x, y = g.add("ShaderNodeMixShader"), g.add("ShaderNodeMixShader"); g.put(x.inputs[0], hit); g.l.new(b.outputs[0], x.inputs[1]); g.l.new(a.outputs[0], x.inputs[2]); g.put(y.inputs[0], k); g.l.new(real, y.inputs[1]); g.l.new(x.outputs[0], y.inputs[2]); g.out(s.lighter(g, geo, lp, y.outputs[0]))
    def lighter(s, g, geo, lp, shader):
        """part c of CALM: the film is partly not there for the camera's own ray (near wall and far wall) where that ray goes on to her face"""
        if "c" not in CALM or s.st.t1 < 21.6 or s.st.t0 > 23.9: return shader
        px, py, pz = g.sep(geo.outputs["Position"]); ix, iy, iz = g.sep(geo.outputs["Incoming"]); k = g.m("DIVIDE", g.m("SUBTRACT", EYES_C, py), iy); at = lambda p, i, c, h: g.m("DIVIDE", g.m("SUBTRACT", g.m("ADD", p, g.m("MULTIPLY", i, k)), c), h)     # the ray meets the plane of her eyes
        x, z = at(px, ix, FACE_C[0], FACE_C[2]), at(pz, iz, FACE_C[1], FACE_C[3]); r = g.m("SQRT", g.m("ADD", g.m("MULTIPLY", x, x), g.m("MULTIPLY", z, z))); face = g.ramp(r, [(.80, 1.), (1., 0.)], "EASE")
        rim = g.ramp(g.m("ABSOLUTE", g.v("DOT_PRODUCT", geo.outputs["Normal"], geo.outputs["Incoming"])), [(RIM_C[0], 1.), (RIM_C[1], 0.)], "EASE"); up = g.ramp(g.m("ADD", pz, g.m("MULTIPLY", iz, k)), [(CHIN_C[0], 0.), (CHIN_C[1], 1.)], "EASE"); face = g.m("MULTIPLY", face, g.m("MULTIPLY", rim, up))
        m = g.add("ShaderNodeMixShader"); g.put(m.inputs[0], g.m("MULTIPLY", g.m("MULTIPLY", face, s.own(g, geo, lp)), s.st.value(g.t, less_c))); g.l.new(shader, m.inputs[1]); g.l.new(g.shader("ShaderNodeBsdfTransparent"), m.inputs[2]); return m.outputs[0]
    def own(s, g, geo, lp):
        """1 for the camera's own ray on the near wall and for the same ray, once let through, on the far wall"""
        b = geo.outputs["Backfacing"]; near = g.m("MULTIPLY", lp.outputs["Is Camera Ray"], g.m("SUBTRACT", 1., b)); far = g.m("MULTIPLY", b, g.m("MULTIPLY", g.m("LESS_THAN", lp.outputs["Glossy Depth"], .5), g.m("LESS_THAN", lp.outputs["Ray Depth"], 1.5))); return g.m("MAXIMUM", near, far)
    def skirt(s):
        """the little collar of film between the wire and the bubble while it is being pushed off"""
        m, g = material("collar"); g.out(principled(g, 10.))                                         # nearly black film: thicker, it would be a bright flat mirror for the giant
        n, k = 256, 40; a = np.linspace(0, 2 * np.pi, n, endpoint=False); s.ca, s.sa = np.cos(a), np.sin(a); i = np.arange(k - 1)[:, None] * n; j = np.arange(n)[None]; q = (j + 1) % n; F = np.stack([i + j, i + n + j, i + n + q, i + q], -1).reshape(-1, 4)
        me = bpy.data.meshes.new("collar"); me.from_pydata(np.zeros((n * k, 3)).tolist(), [], F.tolist()); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.materials.append(m); o = s.col = bpy.data.objects.new("collar", me); s.st.scene.collection.objects.link(o); o.visible_diffuse = o.visible_shadow = False
    def collar(s, t):
        r1 = holds(t); th = math.asin(min(r1 / radius(t), 1.)); y1 = middle(t)[1] + (radius(t) + TIP * math.exp(-.02 / WIDE) * min(max((t - 21.85) / (FREE - 21.85), 0), 1) ** 1.5) * math.cos(th); u = np.linspace(0, 1, 40); r = RING_R + (r1 - RING_R) * u; y = RING_Y + (y1 - RING_Y) * u ** 2.2; c = middle(t); x0, z0 = c[0] * u, c[2] * u
        if new_b(t):                                                                                 # part b of CALM: its edge lies exactly on the bent wall. It stood up to 2 mm inside the bubble, in front of the wall, and that narrow crescent ran across the mirrored planet from 22.40 to 22.47 s, white and sharp
            q = np.stack([math.sin(th) * s.ca, np.full(len(s.ca), math.cos(th)), math.sin(th) * s.sa], -1); q = q * Skin(q)(t, False).astype(float)[:, None]; w = u[:, None]; r = RING_R + (np.hypot(q[:, 0], q[:, 2]) - RING_R) * w
            return np.stack([(r * s.ca + x0[:, None]).ravel(), (RING_Y + (q[:, 1] + c[1] - RING_Y) * w ** 2.2).ravel(), (r * s.sa + z0[:, None]).ravel()], -1).astype(f4)
        return np.stack([(r[:, None] * s.ca + x0[:, None]).ravel(), np.repeat(y, len(s.ca)), (r[:, None] * s.sa + z0[:, None]).ravel()], -1).astype(f4)
    def new_frame(s, scene, *_, frame=None):
        f = scene.frame_current if frame is None else frame
        if (frame is None and scene.frame_subframe > 1e-4) or f == s.last == s.starred: return
        if f != s.starred and s.stars(f / s.st.fps): s.starred = f                                  # the droplets may have been made after the film: then the first picture finds them here
        if f == s.last: return
        s.last = f; t = f / s.st.fps; free = t >= FREE - 1e-6; me = s.o.data
        if moving(t) or not s.still:                                                                 # before the first tremble the ball is written only once
            s.still = not moving(t); P = s.skin.points(t, free); me.vertices.foreach_set("co", P.ravel())
            if me.shape_keys:
                me.shape_keys.key_blocks[0].data.foreach_set("co", P.ravel())
                for k, h in s.keys: k.data.foreach_set("co", (s.skin.points(t + h / s.st.fps, free) if moving(t) else P).ravel())
            me.update()
        if getattr(s, "col", None):
            show = holds(t) < RING_R * .985 and not free; s.col.hide_render = not show
            if show: s.col.data.vertices.foreach_set("co", s.collar(t).ravel()); s.col.data.update()
    def stars(s, t):
        """droplets in the dark air pass for stars. One that stands behind the mirrored planet or its ring is put out, so none shines through. By 21.5 s all are gone: a piece of film that begins after 21.6 s has none, and no seam may show"""
        o = bpy.data.objects.get("dust")
        if not o: return False
        d = o.data
        if s.dust is None: P = np.empty(len(d.points) * 3, f4); d.attributes["position"].data.foreach_get("vector", P); r = np.empty(len(d.points), f4); d.attributes["radius"].data.foreach_get("value", r); M = bpy.data.objects["ring"].matrix_world; s.dust = P.reshape(-1, 3).astype(float), r, unit(V3(M.to_3x3().col[2]))
        P, r, n = s.dust; at = ray(t)[0]; D = unit(P - at); p, q = meet(at[None], D, t); o_ = at - middle(t); b = dot(o_[None], D)[:, 0]; seen = b * b - o_ @ o_ + radius(t) ** 2 > 0; X = flat(q); d.attributes["radius"].data.foreach_set("value", (r * (1 - S(t, 20.6, 21.5)) * (1 - shadowed(X, n) * seen)).astype(f4)); d.update_tag(); return True

def shadowed(X, n):
    """1 where direction X shows the giant or its ring, 0 beside it, soft over half a degree"""
    w = round_(X); a = np.degrees(np.arccos(np.clip((w * GIANT).sum(-1), -1, 1))); k = np.clip((16.2 - a) / .4, 0, 1); den = w @ n; h = (GIANT @ n) / np.where(np.abs(den) > 1e-6, den, 1e-6); m = PLANET_D * h; rr = np.linalg.norm(w * m[:, None] - GIANT * PLANET_D, axis=-1) / PLANET_R; return np.maximum(k, ((m > 0) & (rr > 1.2) & (rr < 2.36)).astype(float))
def giant_seen(t, far=False):
    """the camera's ray that the near (or the far) wall mirrors into the middle of the giant"""
    at = ray(t)[0]; u = np.zeros(2); e = 1e-5; f0 = unit((GIANT + unit(at - middle(t))) if not far else -(GIANT + unit(at - middle(t)))); d0 = unit(middle(t) + f0 * radius(t) - at); a = unit(np.cross(d0, (0, 0, 1.))); b = np.cross(d0, a); go = lambda u: unit(d0 + u[0] * a + u[1] * b); f = lambda u: flat(meet(at, go(u), t, far)[1])
    for _ in range(20):
        F = f(u); J = np.stack([(f(u + (e, 0)) - F) / e, (f(u + (0, e)) - F) / e], 1); d = np.linalg.solve(J, F); u = u - d * min(1., .15 / max(np.linalg.norm(d), 1e-9))
    return at, go(u), a, b
def foot(t, far=False, pixels=2560):
    """width of one pixel on the mirrored giant, in its radii (for giant_look/look.py: Giant(foot=film.foot)). far: on the second, smaller planet of the far wall"""
    w = path.width("room", t) / path.distance("room", t) / pixels
    if t < 18 and not far: at, d = ray(t); a = unit(np.cross(d, (0, 0, 1.))); b = np.cross(d, a)
    else: at, d, a, b = giant_seen(t, far)
    r = lambda x, y: meet(at, unit(d + x * a + y * b), t, far)[1]; return float(math.sqrt(np.linalg.norm(np.cross(r(w, 0) - r(-w, 0), r(0, w) - r(0, -w))) / 4) * (PLANET_D / PLANET_R - .8))
DRIFT = .35
def drift(t):
    """for giant_look/look.py: seconds for which the wind (out/giant/wind.png) has carried the clouds since the painted moment. Painted as they are at still 2; slowed to about a third, so that one feels them move and does not see it: the quickest belt then goes 23 of 2560 pixels a second there"""
    return DRIFT * (t - 19.2)
def film(st, seg=None, colour=True):
    """colour=False: an even film without any colour of its own, to see the planet alone (COLOUR=0 in front of a command: the same in the room)"""
    return Film(st, seg, colour and os.environ.get("COLOUR", "1") != "0")
