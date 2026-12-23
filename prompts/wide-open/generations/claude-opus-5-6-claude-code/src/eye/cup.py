"""Inside the cup, 52.4 to 56.94 s. Real room coordinates: the middle of the brew is path.CUP, +z is up, the top of the picture is +y (where the crown of our head is).
The camera and the cup stand still against each other; when the cup is tipped, the face, the roof and the surface move instead."""
import json, math, os
import bpy, mathutils
import numpy as np
import clock, look, parts, pinch
from lib import *
from path import CUP, RB, JUMP1, JUMP2, OP, cup as in_cup

LOC = tuple(CUP)
INTO = 3145 / 60                                                                     # the first picture inside the cup, s
BOIL = os.environ.get("BOIL") == "1"                                                 # 1 = as in the rough films


def run(t, scale, was, now, at=0.):
    """The fourth coordinate of a moving pattern. Blender multiplies it by the scale too: with w = t * 1.1 and scale 62 the ripples were a new pattern in every picture and our face trembled by 2 to 16 points at 60 pictures a second (lead, 23 December 10:50). Now it moves on by `now` fields a second. At the moment `at` it is the pattern it always was."""
    return t * was if BOIL else (t - at) * (now / scale) + at * was




# ------------------------------------------------------------------ how things move
def ripple(t):
    """Height of the ripples: wild when we arrive, calm by 54.0, a small shiver when the laugh comes, then the tipping."""
    return .10 * (1 - float(ss(52.3, 53.9, t))) ** 1.4 + .055 + .06 * float(ss(55.5, 55.8, t)) * (1 - float(ss(56.0, 56.5, t))) + .30 * float(ss(56.5, 56.95, t))


# the melody seen in the drink (lead, 21:40): on beats 146, 148 and 150 a drop of light touches the brew and one round wave runs outwards. When (s), where on the brew (m), how strong, how long (s: begins to fade, gone)
DROPS = ((3165.3 / 60, (.000, .013), 1.00, .42, 1.00), (3235.4 / 60, (.015, .017), .80, .40, 1.00), (3305.5 / 60, (-.012, .019), .66, .26, .57))


def wave(i, t):
    """Of drop i: radius of its wave (m; .8 s from the middle to the rim), its strength, the glow where it touched, its height above the brew and its size while it falls. Only time decides, also between two pictures."""
    T, _, k, a, b = DROPS[i]; q = t - T; u = min(1., max(0., (q + .34) / .34))
    return .066 * max(0., q), k * float(ss(0, .18, q)) * (1 - float(ss(a, b, q))), k * float(ss(-.02, .07, q)) * (1 - float(ss(.09, .46, q))), .080 * (1 - u * u) - .0015 * float(ss(0, .08, q)), float(ss(-.34, -.10, q)) * (1 - float(ss(.0, .07, q)))


def on_brew(t):
    """Where our face stands on the skin of the brew, seen from the lens: middle (x, y) and half its height, m. There the waves are lower and carry less gold, so that eyes and mouth stay easy to read."""
    C = in_cup(t)["m"][:3, 3] - CUP; M = np.array(head(t)); out = []
    for z in (.045, -.115):
        e = M[:3, 3] + M[:3, 2] * z - CUP; S = C[:2] * .75 + e[:2] * .25
        for _ in range(30):
            a, b = 1.33 / math.hypot(np.linalg.norm(S - C[:2]), C[2]), 1 / math.hypot(np.linalg.norm(S - e[:2]), e[2]); S = (a * C[:2] + b * e[:2]) / (a + b)
        out.append(S)
    return float(out[0][0] + out[1][0]) / 2, float(out[0][1] + out[1][1]) / 2, max(.005, float(np.linalg.norm(out[0] - out[1])) / 2)


def soft(t):
    """How blurred the world above the brew is. Sharp from the first sight on (lead, 17:14); only the tipping softens it."""
    return .04 * float(ss(56.62, 56.90, t))


def quiet_smile(t, v):
    """She is already smiling a little when we first see her in the pupil (lead, 17:03). From 54.6 s on it is the acting of the face builder, untouched."""
    k = 1 - float(ss(54.1, 54.6, t))
    if k > 0:
        up = lambda a, b: a + k * (.5 * (a + b + math.sqrt((a - b) ** 2 + .004)) - a)
        v["smile_r"], v["smile_l"], v["squint"] = up(v.get("smile_r", 0), .72), up(v.get("smile_l", 0), .67), up(v.get("squint", 0), .20); v["brow_r"], v["brow_l"] = up(v.get("brow_r", 0), .24), up(v.get("brow_l", 0), .22); v["seal"] = v.get("close", 0) * .5 * (v["smile_r"] + v["smile_l"])
    return v


# ---- she looks into the lens while she laughs (face builder, 21:00). Nothing before 55.32 s (3319.2) changes
def meets(t):
    """0 as before, 1: eyes and lids follow the lens"""
    return float(ss(55.32, 55.72, t))


def lens(t, e):
    """The place where the lens seems to be, seen from e (room): the tilted surface of the brew bends the view."""
    C = in_cup(t)["m"][:3, 3]; k = .15 * drink(t); u, v = np.array([1., 0, 0]), np.array([0, math.cos(k), -math.sin(k)]); n = np.cross(u, v); O = CUP - np.array([0, 0, RB * 1.035 * math.sin(k)]); c, m = C - O, e - O; ct, mt = np.array([c @ u, c @ v]), np.array([m @ u, m @ v]); S = mt * 0
    for _ in range(30):
        a, b = 1.33 / math.hypot(np.linalg.norm(S - ct), c @ n), 1 / math.hypot(np.linalg.norm(S - mt), m @ n); S = (a * ct + b * mt) / (a + b)
    P = O + u * S[0] + v * S[1]; d = P - e; return P + d / np.linalg.norm(d) * np.linalg.norm(C - P) / 1.33


def seen(t, tip):
    """that place in the space of the head as it really stands (tip = the small tilt with which the head laughs)"""
    H = np.array(head(t)) @ tip; return (np.linalg.inv(H) @ np.append(lens(t, H[:3, 3]), 1))[:3]


def goal(t, tip):
    """what the eyes aim at, room"""
    old = CUP + np.array([0, .002, -.060]); k = meets(t); return old if k == 0 else old * (1 - k) + (np.array(head(t)) @ np.append(seen(t, tip), 1))[:3] * k


UPPER, LOWER = 4.4, 2.65           # how far above and below the middle of the iris (radius 5.9 mm) the lids stand in the laugh, mm


def lids(t, v, tip):
    """The lids go with the eyes: the camera sinks towards the chin, the eyes turn down up to 28 degrees. Without this the upper lids stayed up (a wild look) and the lower ones cut through the pupils.
    Three muscles (down, wide, squint) are changed as little as possible so that both lids stand where they should; the numbers in B are what each does to the upper and the lower lid, mm."""
    k = meets(t)
    if k == 0:
        return v
    p = seen(t, tip); c = 12.4 * p[2] / math.hypot(p[1], p[2]); m, b = .5 * (v.get("smile_r", 0) + v.get("smile_l", 0)), .5 * (v.get("brow_r", 0) + v.get("brow_l", 0)); x = np.array([v.get("down", 0), v.get("wide", 0), v.get("squint", 0)])
    B = np.array([[-3.59, 2.36, -.69], [-.99, -.68, 2.58]]); W = np.diag([1., .5, 1.]); now = np.array([3.60 - .13 * m + .68 * b, -5.65 + 2.53 * m]) + B @ x; y = x + k * (W @ B.T @ np.linalg.solve(B @ W @ B.T, np.array([c + UPPER, max(c - LOWER, -8.6)]) - now)); v["down"], v["wide"], v["squint"] = (float(q) for q in y)
    v["blinkmid"] = max(v.get("blinkmid", 0), .5 * k * float(ss(.8, 1.7, y[0]))); return v                    # far down the upper lid arches over the cornea, which came through it at 3404


def drink(t):
    """How far the cup is tipped. The first sign comes at 55.73 s (3344), clear to see at 56.26 s (beat 152), from 56.8 s on as before."""
    o = float(ss(56.42, 57.0, t)); u = min(1., max(0., (t - 55.73) / 1.25)); return o + .40 * u ** 3 * (6 * u * u - 15 * u + 10) * (1 - o) ** 2.5          # it only ever gets faster until 3404, no pause between the first sign and the tipping


EYE_H, EYE_Y = .266, .017          # our eyes above the brew and towards the crown from its middle, m


def head(t):
    """Where the head is: origin between the eyes, x = the person's right (+x), y = where the face looks (down), z = to its crown (+y)."""
    a = float(ss(52.2, 53.7, t)); d = drink(t); near = float(ss(54.4, 56.2, t)); z = EYE_H + .075 * (1 - a) - .022 * near - .165 * d + .0025 * math.sin(t * 1.9); x = .010 * math.sin(t * 1.3 + 1) * (1 - d); y = EYE_Y - .085 * (1 - a) + .004 * math.sin(t * 1.1) + .030 * d
    pitch = -90 + 4 - 9 * (1 - a) - 1.5 * near + 16 * d + 1.2 * math.sin(t * 1.1); tilt = 3.0 * math.sin(t * .9 + .4) + 4.5 * float(ss(54.3, 55.2, t)) * (1 - float(ss(55.6, 56.3, t)))
    return mathutils.Matrix.Translation(CUP + np.array([x, y, z])) @ mathutils.Matrix.Rotation(math.radians(tilt), 4, "Z") @ mathutils.Matrix.Rotation(math.radians(pitch), 4, "X")


def grip(side):
    """How a hand holds the cup: hand, pose, shoulder and pole in the cup's own frame (worked out by peer.py; the left one is solved as a right one and mirrored here)."""
    def fun(t):
        mv, sk = HANDS["moves"], HANDS["skel"]; s = 1 if side == "R" else -1; m = np.array(PEER[side]["hand"]); p = {k: tuple(v) for k, v in PEER[side]["pose"].items()}
        return dict(hand=m if s > 0 else sk.mirror(m), pose=mv.living(p, t, 11 if s > 0 else 57, .5), shoulder=np.array([s * .178, -.165, .02]), pole=np.array([s * .60, -.25, -.70]))
    return fun


HANDS = {}; THUMBS = False         # True brings back the two thumb tips on the rim (look/eye/keep_thumbs_55.90.jpg)
PEER = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "peer.json")))


# ------------------------------------------------------------------ materials
AMBER, FOG = (1.0, .89, .70), (.60, .215, .028)


def web(g, p, t, scale):
    """The net of light that ripples throw on whatever is under them."""
    a = g.noise(p, scale * .6, 2, .5, w=t * .5, color=True); q = p + (a - (.5, .5, .5)) * (.35 / scale); v1 = g.voronoi(q, scale, "SMOOTH_F1", w=t * .55); v2 = g.voronoi(q * 1.31 + g.xyz(.3, .1, .7), scale, "SMOOTH_F1", w=t * .7 + 5); return (g.min(v1, v2) * 1.55) ** 4.5


def net(g, p, t, scale):
    """Thin bright threads of light, as calm water throws them: fine lines, a faint glow round them, brighter where two cross."""
    a = g.noise(p, scale * .5, 3, .55, w=run(t, scale * .5, .30, 1.2), color=True) - .5; q = p + a * (.75 / scale); e1 = g.voronoi(q, scale, "DISTANCE_TO_EDGE", w=run(t, scale, .30, 1.5)); e2 = g.voronoi(q * 1.43 + g.xyz(.3, .1, .7), scale, "DISTANCE_TO_EDGE", w=run(t, scale, .38, 1.9) + 5)
    l1 = g.map(e1, .0, .050, 1, 0) ** 1.6; l2 = g.map(e2, .0, .060, 1, 0) ** 1.6; soft = g.map(e1, .0, .20, 1, 0) ** 2; return l1 * .8 + l2 * .4 + l1 * l2 * 1.2 + soft * .16


def fogged(g, shader, near=0., k=5.5, size=1., lines=None):
    """Clear honey between us and the thing. honey = 1: full of light, gold to amber with a breath of rose and green, drifting (52 to 55 s). honey = 0: the dark calm brew of the laugh."""
    p = g.obj(); d = g.depth() / size; ho = g.value("honey", 1.); t = g.value("drift", 0.); f = 1 - g.math("EXPONENT", (d - near) * -(ho * 15. + k)); up = g.map(p.z, -.17, 0., 0., 1.) ** 1.6; n = g.noise(p, 17, 3, .5, .6, w=t * .16); n2 = g.noise(p + g.xyz(.3, .1, .2), 13, 2, .5, .4, w=t * .12)
    gold = g.ramp(up * .55 + (n - .5) * 1.1 + .22, [(0, (.80, .200, .014)), (.35, (1., .310, .022)), (.65, (1., .430, .042)), (1, (1., .62, .15))]); gold = g.mixc(g.map(n2, .55, .74, 0, .62), gold, (.93, .27, .19)); gold = g.mixc(g.map(n2, .40, .26, 0, .50), gold, (.66, .52, .060)); gold = gold if lines is None else g.mixc(g.clamp(lines * ho * .55), gold, (1., .82, .36)); return g.mix(g.clamp(f), shader, g.emission(g.mixc(ho, FOG, gold), .016 + up * .15 + ho * (up * .38 + .35)))


def m_wall(size=1., name="eye_cupwall"):
    g = G(name); p = g.obj(); t = g.value("time", 0.); ring = g.sin(p.z * 5200) * .5 + .5; r2 = g.noise(g.xyz(0, 0, p.z * 900), 1., 3, .7); grain = g.noise(g.xyz(p.x * 26, p.y * 26, p.z * 3.2), 9, 6, .66, .5); fine = g.noise(g.xyz(p.x * 90, p.y * 90, p.z * 14), 12, 4, .7)
    c = g.ramp(grain, [(.25, (.075, .024, .008)), (.48, (.21, .080, .024)), (.62, (.33, .145, .045)), (.8, (.48, .24, .085))]); c = g.hsv(c, .5, 1, g.map(fine, .3, .7, .65, 1.25)); b = g.bump(ring * .5 + r2 * 1.2 + fine * .5, .00022, .9)
    fall = g.map(p.z, -.125, -.004, 0., 1.) ** 1.3 * g.map(p.z, -.004, 0, 1, .3); near = g.map(p.z, -.095, -.022, 0., 1.) ** 1.2; lit = net(g, p * g.xyz(1, 1, .55), t, 175) * near * fall * g.map(g.noise(p, 21, 2, .5, w=t * .16), .34, .62) * .55; lit = lit * (g.value("shimmer", 1.) * 1.35 + .42); return g.out(fogged(g, g.add(g.bsdf(c, .30, coat=.8, coat_r=.12, coat_ior=1.2, normal=b), g.emission(g.mixc(.65, c, (1., .53, .09)), g.min(lit, .8))), size=size, lines=lit), show_only=True)


def m_rim():
    g = G("eye_cuprim"); p = g.obj(); grain = g.noise(g.xyz(p.x * 26, p.y * 26, p.z * 3.2), 9, 6, .66, .5); c = g.ramp(grain, [(.25, (.085, .028, .010)), (.5, (.26, .10, .034)), (.8, (.50, .24, .09))]); return g.out(g.bsdf(c, .32, coat=.6, coat_r=.15, normal=g.bump(grain, .0003, .5)))


def m_surface():
    """The skin of the brew seen from below: real refraction, moving rings. It stays lively near the wood when the middle has come to rest."""
    g = G("eye_surface"); p = g.obj(); t = g.value("time", 0.); amp0 = g.value("amp", .1); h = None; r0 = g.length(p * g.xyz(1, 1, 0)); amp = amp0 + g.map(r0, RB * .60, RB * .98, 0., .11)
    w1 = g.noise(p, 62, 2, .5, w=run(t, 62, 1.1, 2.2, INTO - 52)) - .5; w2 = g.noise(p + g.xyz(.3, .2, .1), 135, 2, .5, w=run(t, 135, 1.9, 3.0, INTO - 52)) - .5; warp = g.xyz(w1 * .010, w2 * .010, 0)
    for i, (cx, cy, k, om, a) in enumerate(((.004, .003, 430, 21, .55), (-.034, .030, 300, 15, .40), (.041, -.012, 360, 17, .34), (-.012, -.043, 250, 12, .36))):
        r = g.length((p + warp - g.xyz(cx, cy, 0)) * g.xyz(1, 1, 0)); q = g.sin(r * k - t * om + i * 1.7) * a / (1 + r * 28); h = q if h is None else h + q
    h = (h * .00042 + w1 * .0026) * amp + w2 * .0005 * amp0 * g.map(amp0, .05, .5); gold = None; fr = g.value("face_r", .02); m = (p - g.xyz(g.value("face_x", 0.), g.value("face_y", 0.), 0)) / fr; face = g.map(g.length(m * g.xyz(1.20, 1., 0)), .80, 1.35, 0., 1.)
    for i, (_, (cx, cy), *_) in enumerate(DROPS):                                    # one round wave each: a crest with a weak follower on both sides, gold riding on the crest
        R, A, T = (g.value(f"{n}{i}", 0.) for n in ("ring", "high", "touch")); q = p - g.xyz(cx, cy, 0); r2 = q.x * q.x + q.y * q.y; x = g.math("SQRT", r2 + .003 ** 2) - .003 - R + warp.x * .10; env = g.math("EXPONENT", -(x * x) / .0085 ** 2); c = g.cos(x * (TAU / .017)); h = h + env * c * A * WAVE * (.46 + face * .54)
        d = q / (g.math("SQRT", r2) + .002); lit = g.map(g.noise(g.xyz(d.x * .9 + i * 3.1, d.y * .9, t * .25), 1.1, 1, .5), .28, .68, .42, 1.); f = env * ((g.max(c, 0.) ** 5.) * .42 + (g.max(c, 0.) ** 1.5) * .08) * A * lit * (.36 + face * .64) + g.math("EXPONENT", -r2 / .0052 ** 2) * T * .42; gold = f if gold is None else gold + f
    b = g.bump(h, 1., 1.); an = g.math("ARCTAN2", p.y, p.x); jag = g.noise(g.xyz(g.cos(an), g.sin(an), t * .08), 5.5, 4, .6); edge = g.map(r0, RB * (.925 + jag * .07), RB * (.985 + jag * .02)); glint = g.noise(g.xyz(g.cos(g.math("ARCTAN2", p.y, p.x)) * 2, g.sin(g.math("ARCTAN2", p.y, p.x)) * 2, t * .4), 3., 3)
    glass = g.glass(g.mixc(edge * .85, AMBER, (.95, .40, .06)), g.value("blur", 0.), 1.33, b); glass = g.add(glass, g.emission(g.mixc(g.clamp(gold), (1., .36, .035), (1., .56, .13)), gold)); return g.out(g.mix(g.max(edge * .8, g.map(r0, RB * .978, RB * .992)), glass, g.emission(g.mixc(glint, (1., .30, .02), (1., .52, .09)), g.map(glint * .6 + jag * .5, .36, .75, .04, 1.05))), show_only=True)


WAVE = .00014                                                                        # height of a wave, m: it bends the face by a few degrees and never folds it


def m_drop():
    g = G("eye_drop"); f = g.facing(.4); return g.out(g.mix(g.map(f, .25, .95), g.emission((1., .40, .045), .80), g.transparent()), show_only=True)


def m_speck():
    g = G("eye_speck"); c = g.attr("col", True); return g.out(g.emission(c, g.attr("lum")), show_only=True)


def m_bubble():
    g = G("eye_bubble"); f = g.facing(.35); n = g.geo("Normal"); up = g.map(n.z, .2, .95); return g.out(g.mix(g.clamp(g.map(f, .55, 1., 0, .85) + up * .35), g.transparent(), g.emission(g.mixc(up, (1., .50, .10), (1, .68, .24)), .50 + up * .50)), show_only=True)


def m_opal():
    """A bubble like an opal: clear in the middle, thin rainbow rings towards its edge, a small window of light."""
    g = G("eye_opal"); f = g.facing(.42); n = g.geo("Normal"); p = g.obj(); film = g.frac(f * 1.15 + n.z * .22 + n.x * .12 + g.noise(p * 300, .9, 2) * .35); c = g.ramp(film, [(0, (1., .42, .12)), (.18, (1., .75, .22)), (.36, (.42, .86, .34)), (.54, (.18, .72, .86)), (.70, (.46, .38, .95)), (.86, (.95, .34, .58)), (1, (1., .42, .12))]); c = g.mixc(.08, c, (1., .70, .30))
    lamp = g.map(g.length(g.xyz(n.x + .32, n.y - .36, 0)), .06, .13, 1, 0) * g.map(n.z, -.2, 0, 1, 0) * (1. - g.geo("Backfacing")); return g.out(g.mix(g.clamp(g.map(f, .20, .90, .06, .86) + lamp), g.transparent((1, .95, .86)), g.emission(g.mixc(lamp, c, (1., .80, .46)), g.map(f, .2, 1., .45, .95) + lamp * .5)), show_only=True)


def m_thread():
    g = G("eye_thread"); al, sd = g.attr("al"), g.attr("seed"); t = g.value("time", 0.); a = g.map(al, 0, .35) * g.map(al, .60, 1., 1, 0) * g.map(g.sin(al * 11 - t * 1.5 + sd * 6.28), -1, 1, .25, 1.); return g.out(g.mix(a * .60, g.transparent(), g.emission(g.mixc(sd, (1., .46, .050), (1., .66, .17)), .95)), show_only=True)


def m_petal(name="eye_petal"):
    """Petals as in the ring of the great eye: rose to coral with a golden root, lit through."""
    g = G(name); u, v, sd = g.attr("u"), g.attr("v"), g.attr("seed"); vein = g.noise(g.xyz(u * 9, v * .8, sd * 9), 2.2, 3, .5); c = g.ramp(v + (vein - .5) * .22, [(0, (1., .62, .14)), (.30, (1., .36, .16)), (.7, (.93, .20, .22)), (1, (.98, .44, .40))]); c = g.hsv(c, g.map(sd, 0, 1, .485, .53), 1., g.map(vein, .3, .7, .82, 1.08))
    return g.out(g.add(g.mix(.55, g.bsdf(c, .42, coat=.5, coat_r=.15), g.translucent(c)), g.emission(c, g.map(g.abs(u), 0, 1, .34, .22) + g.value("lift", 0.))), show_only=True)


def drifting(col, name):
    """What floats in the honey on our way up: golden threads, opal bubbles, a few petals. All of it lies deeper than we are at 55.3 s, so the picture of the laugh stays clear."""
    Q = np.random.default_rng(23); O = []; nb = 9; n, k = nb * 7, 140; s = np.linspace(0, 1, k); b = np.arange(n) // 7; a0 = np.linspace(0, TAU, nb, endpoint=False) + Q.normal(0, .12, nb); a = a0[b] + Q.normal(0, .055, n); zb = -Q.uniform(.150, .172, nb); z0 = zb[b] + Q.normal(0, .0015, n); z1 = -Q.uniform(.088, .097, n); r0 = Q.uniform(.034, .046, nb)[b] + Q.normal(0, .0010, n)
    z = z0[:, None] + (z1 - z0)[:, None] * s; an = a[:, None] + (1.9 + .25 * Q.normal(0, 1, nb)[b])[:, None] * s ** 1.15; r = r0[:, None] * (1 - .07 * np.sin(s * 3.1 + b[:, None])); w = np.sin(np.pi * np.clip(s, .01, .99)) ** .8
    v, f, idx, al, ar = tubes(np.stack([np.cos(an) * r, np.sin(an) * r, z], -1), Q.uniform(.000025, .000065, (n, 1)) * w, 6); O.append(mesh(name + "_threads", v, f, bpy.data.materials.get("eye_thread") or m_thread(), attrs=dict(al=al, seed=Q.random(n)[idx]), col=col, loc=LOC))
    n = 34; a = Q.uniform(0, TAU, n); z = -Q.uniform(.092, .160, n); sz = np.clip(np.exp(Q.normal(math.log(.00095), .55, n)), .0003, .0026); r = np.clip(.318 * (z + .166) + .006 + Q.random(n) * .03, .010, .045); vs, fs = ico(4); v, f, i = scatter(vs, fs, np.eye(3)[None] * sz[:, None, None], np.stack([np.cos(a) * r, np.sin(a) * r, z], 1)); O.append(mesh(name + "_opals", v, f, bpy.data.materials.get("eye_opal") or m_opal(), col=col, loc=LOC))
    n = 9; nu, nv = 25, 33; u, w = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv), indexing="ij"); V, F, U, W, SD = [], [], [], [], []
    for i in range(n):
        L = Q.uniform(.0045, .0082); half = L * .40 * np.sin(np.pi * np.clip(w, .02, 1) ** .72) ** .62 * (1 - .10 * np.exp(-(u / .16) ** 2) * ss(.8, 1, w)); x = u * half; y = (w - .45) * L * (1 - .05 * np.exp(-(u / .2) ** 2) * ss(.85, 1, w)); zz = (.30 * (u * half) ** 2 / (L * .3) + .16 * L * (w - .4) ** 2 * 2.2) + L * .02 * np.sin(u * 5 + i) * w; a_ = i * 2.4 + .4 * Q.random(); z_ = -.096 - .055 * ((i * .618) % 1); r_ = min(.318 * (z_ + .166) + .0095 + .016 * Q.random(), .042)
        M = rot(Q.normal(0, 1, (1, 3)), np.array([Q.uniform(.4, 2.6)]))[0]; V.append(np.stack([x, y, zz], -1).reshape(-1, 3) @ M.T + [math.cos(a_) * r_, math.sin(a_) * r_, z_]); F.append(grid_faces(nu, nv) + i * nu * nv); U.append(u.ravel()); W.append(w.ravel()); SD.append(np.full(nu * nv, Q.random()))
    O.append(mesh(name + "_petals", np.concatenate(V), np.concatenate(F), bpy.data.materials.get("eye_petal" + name[-4:]) or m_petal("eye_petal" + name[-4:]), attrs=dict(u=np.concatenate(U), v=np.concatenate(W), seed=np.concatenate(SD)), col=col, loc=LOC)); return O


def honey(t):
    """1 while we float up through the light, 0 when we look at our own laugh."""
    return 1 - float(ss(54.3, 55.6, t))


def m_shaft():
    g = G("eye_shaft"); u, v = g.attr("u"), g.attr("v"); t = g.value("time", 0.); n = g.noise(g.xyz(u * 2 + g.attr("seed") * 30, v * .6, t * .25), 2.2, 3); a = g.map(g.abs(u), 0, 1, 1, 0) * g.map(v, 0, .06) * g.map(v, .35, 1., 1, 0) * g.map(n, .35, .75) ; return g.out(g.add(g.transparent(), g.emission((1., .60, .20), a * g.attr("lum") * .055)), show_only=True)


def m_glow():
    """The sky in the opened roof: deep blue with stars, a rosy band and low golden light close to our curls."""
    g = G("eye_halo"); p = g.obj(); r = g.length(p * g.xyz(1, 1, 0)); n = g.noise(p, .55, 6, .6); n2 = g.noise(p + g.xyz(2, 7, 0), 1.1, 6, .66); fine = g.noise(p, 5.5, 5, .7); rr = r + (n - .5) * 1.3
    deep = g.mixc(g.map(n, .32, .70), (.0065, .0095, .050), (.030, .024, .105)); deep = g.mixc(g.map(p.y, -4., 4.), deep, g.mixc(g.map(n2, .3, .7), (.020, .036, .120), (.052, .030, .118)))
    across = p.x * .80 - p.y * .60 + (n2 - .5) * 1.7 + 2.35; milk = g.map(g.abs(across), .0, 1.25, 1, 0) ** 1.6 * g.map(n2 * .6 + fine * .5, .36, .72); dust = g.map(g.abs(across + (fine - .5) * .9 - .12), .0, .34, 1, 0) * g.map(fine, .42, .60)          # the milky way and its dark lanes
    sky = g.mixc(milk * (dust * -.75 + 1.) * .85, deep, (.36, .285, .33)); near = g.map(rr, .7, 3.05, 1, 0, smooth=False); dusk = g.ramp(near, [(0., (.030, .022, .085)), (.30, (.105, .050, .120)), (.52, (.42, .155, .125)), (.74, (.95, .42, .14)), (1., (1., .70, .30))])
    col = g.mixc(g.map(near, .0, .62), sky, dusk); lum = g.map(near, .30, 1., .95, 1.75)
    st = 0.
    for sc, at, wd, br, th in ((3.1, 0, .062, 9., .50), (6.4, 3, .078, 4.0, .44), (13., 6, .105, 1.5, .34)):
        q = p + g.xyz(at, at * .7, 0); st = st + g.map(g.voronoi(q, sc), .0, wd, 1, 0) ** 1.5 * g.map(g.noise(q, sc * .43, 2), th, th + .16) * br
    st = st * (milk * 1.2 + .8) * g.map(near, .15, .55, 1, 0); hue = g.mixc(g.map(g.noise(p, 2.7, 2), .35, .65), (.62, .74, 1.), (1., .84, .62))
    return g.out(g.add(g.emission(col, lum), g.emission(hue, st)), show_only=True)


ROOF_K, SKY_Z, HOLE_T = 1.9, 12.4, 28.02                    # how much wider the roof is than in the room; height of the sky; the moment of the maloca's own opening whose shape we borrow


def woven(ma, above):
    """The maloca's own roof with its opening pose and the woven rings of 25 to 27 s, standing still behind our head."""
    m = ma._m; ma.rest(); w = bpy.data.objects["maloca_wheel"]
    for k in range(m.N):
        o = bpy.data.objects[f"maloca_blade_{k:02d}"]; o.rotation_quaternion = m._quat(k, HOLE_T); v = int(o["kind"])
        for me, own in ((o.data, 1), (bpy.data.objects[f"maloca_slice_{k:02d}"].data, 0)):
            X = np.add(m.flex(v, HOLE_T), m.climb(k, HOLE_T)[1]) if own else m.flex(v, HOLE_T)
            for n, x in zip(m.KEYS, X):
                me.shape_keys.key_blocks[n].value = float(x)
    for i in range(m.BITS):
        o = bpy.data.objects.get(f"maloca_bit_{i:03d}")
        if o:
            o.hide_render = True
    m.rings.wire(); above.scale = (ROOF_K, ROOF_K, 1); return w


def rings_at(ma, f0, T):
    """Dye: the rings go on running outward, slowly; the wheel turns a little."""
    R = ma._m.rings; t = 26.35 + .16 * (T - 55.9); v = R.values(t); v["count"] = R.count(26.35) + .55 * (T - 55.9) + .05 * np.sin(T * TAU / (2 * clock.MUSIC)); v["ring"] = 1.12 + 0 * T; v["rose"] = 5.0 + 0 * T; v["violet"] = 5.8 + 0 * T; v["wide"] = .60 + 0 * T; v["tone"] = .55 + 0 * T; v["teal"] = 0 * T
    for k, x in v.items():
        look.keys(R.group(), f'nodes["{k}"].outputs[0].default_value', f0, np.broadcast_to(x, T.shape).astype(float))
    look.keys(bpy.data.objects["maloca_wheel"], "rotation_euler", f0, [(0, 0, -.045 * (t_ - 55.9)) for t_ in T])


# ------------------------------------------------------------------ the shapes
def uneven(a):
    """Turned by hand and used for years: not round, not level."""
    return 1 + .0085 * np.sin(2 * a + .6) + .0045 * np.sin(3 * a + 2.1) + .0022 * np.sin(7 * a + 1) + .0012 * np.sin(17 * a + 3)


def lathe(prof, n=360, wrap=True):
    a = np.linspace(0, TAU, n, endpoint=False); pr = np.asarray(prof, float); r, z = pr[:, 0], pr[:, 1]; v = np.stack([np.cos(a)[:, None] * r, np.sin(a)[:, None] * r, np.broadcast_to(z, (n, len(z)))], -1).reshape(-1, 3); return v, grid_faces(n, len(z), wrap_u=True)


def interior(col, name="eye", scale=1., loc=LOC, flip=1.):
    """The wooden inside of the cup, deeper than the real one, because we are very small."""
    z = np.concatenate([np.linspace(.0024, 0, 10), np.linspace(-.002, -.205, 230)]); r = np.where(z > 0, RB * 1.012 + z * .12, RB * 1.012 * (1 - .10 * (np.clip(-z, 0, .2) / .2) ** 1.2) * np.sqrt(np.clip(1 - (np.clip(-z - .125, 0, 1) / .0805) ** 2, 1e-4, 1)))
    r = r + .00016 * np.sin(z * 2100) + .00010 * np.sin(z * 5077); v, f = lathe(np.stack([r, z], 1)); az = np.arctan2(v[:, 1], v[:, 0]); v = v * np.stack([uneven(az), uneven(az), 1 + 0 * az], 1); w = mesh(name + "_cup_inside", v * scale * [1, 1, flip], f if flip < 0 else f[:, ::-1], m_wall(), col=col, loc=loc); return w


WIN, WZ = 1.05, .0045            # half the width of the baked view in radii of the brew; how far before the surface it hangs in the copy, m: there it covers the rim too, which the copy does not have


def window_picture(size):
    """Only for the copy inside the great pupil: the real view out of the cup at the jump (bake_window.py), trembling a little."""
    g = G("eye_window"); p = g.obj(); t = g.value("time", 0.); half = RB * WIN; w = g.noise(p, 70, 2, .5, w=run(t, 70, 1.2, 2.2), color=True) - .5; D = float(CUP[2] - in_cup(JUMP1)["m"][2, 3]); q = p * (D / (D - WZ)) + w * g.value("shake", .0022); n = g.t.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(f"{look.HERE}/assets/eye_window.exr", check_existing=True); n.extension = "EXTEND"
    g.set(n, "Vector", g.xyz(q.x * (-.5 / half) + .5, q.y * (.5 / half) + .5, 0.)); c = S(g, n.outputs[0], True); far = g.math("EXPONENT", g.max(g.depth() / size - .166, 0.) * -1.5); return g.out(g.emission(g.mixc(far, FOG, c), .30 + far * .70), show_only=True)


def well_copy(col, at, size):
    """The inside of the cup once more, bigger and turned, as the depth of the great pupil."""
    z = np.linspace(.0, -.170, 200); r = RB * 1.012 * (1 - .10 * (-z / .2) ** 1.2) * np.sqrt(np.clip(1 - (np.clip(-z - .125, 0, 1) / .0805) ** 2, 1e-4, 1)); r = np.where(z < -.118, .0466 + .0105 * ss(-.118, -.170, z), r); r = r + .00016 * np.sin(z * 2100) + .00010 * np.sin(z * 5077); v, f = lathe(np.stack([r, z], 1)); O = [mesh("eye_well", v, f[:, ::-1], m_wall(size, "eye_wellwall"), col=col)]
    v, f = lathe([(1e-5, -WZ), (RB * .5, -WZ), (RB * 1.013, -WZ)], 120); v3, f3 = lathe([(.0570, -.170), (.0560, -.1735), (.075, -.1735)], 160); O.append(mesh("eye_well_skirt", v3, f3, m_wall(size, "eye_wellskirt"), col=col)); O.append(mesh("eye_well_window", v, f, window_picture(size), col=col)); O += floaters(col, "eye_well"); O += drifting(col, "eye_well")
    for o in O:
        o.location = at; o.rotation_euler = (0, math.pi, 0); o.scale = (size,) * 3
    e = np.array(at, float); area("eye_well_light", e + [0, 0, .05], e + [0, 0, 1], .085 * size, .30 * size ** 2, (1, .62, .26), col).visible_glossy = False


def collar(face, col):
    """Opens the shirt that comes with our face into a soft V: the front is cut away in its material (so the edge stays smooth), and a folded, stitched hem is laid along the cut.
    Head's space: x right, y where we look, z crown. The picture shows z from about -.12 (behind the chin) to -.18."""
    from mathutils.bvhtree import BVHTree
    o = face["o"].get("shirt")
    if o is None:
        return
    pinch.mend(o)                                                             # dark specks in the seams of the sleeves (3183 to 3354)
    mat = o.data.materials[0].copy(); mat.name = "eye_shirt_open"; o.data.materials[0] = mat; nt = mat.node_tree; out = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial" and n.is_active_output); src = out.inputs["Surface"].links[0].from_socket
    zz, ww = V_Z, V_W; bs = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"); bc = bs.inputs["Base Color"]; mu = nt.nodes.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs[0].default_value = 1.; mu.inputs[7].default_value = (*SHIRT, 1)
    if bc.links:
        nt.links.new(bc.links[0].from_socket, mu.inputs[6])
    else:
        mu.inputs[6].default_value = bc.default_value
    nt.links.new(mu.outputs[2], bc); new, lk = nt.nodes.new, nt.links.new; tc = new("ShaderNodeTexCoord"); sp = new("ShaderNodeSeparateXYZ"); lk(tc.outputs["Object"], sp.inputs[0])
    def math_(op, a_, b_=None):
        n = new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a_, b_)):
            if v is not None:
                lk(v, n.inputs[i]) if hasattr(v, "links") else setattr(n.inputs[i], "default_value", v)
        return n.outputs[0]
    mr = new("ShaderNodeMapRange"); lk(sp.outputs[2], mr.inputs[0]); mr.inputs[1].default_value, mr.inputs[2].default_value = zz[0], zz[-1]; cv = new("ShaderNodeFloatCurve"); lk(mr.outputs[0], cv.inputs["Value"]); c = cv.mapping.curves[0]; k = (zz - zz[0]) / (zz[-1] - zz[0]); wm = .15
    while len(c.points) < len(k):
        c.points.new(.5, .5)
    for q, x_, y_ in zip(c.points, k, ww / wm):
        q.location = (x_, y_)
    cv.mapping.update(); half = math_("MULTIPLY", cv.outputs[0], wm); inside = math_("LESS_THAN", math_("ABSOLUTE", math_("SUBTRACT", sp.outputs[0], V_X)), half); front = math_("GREATER_THAN", sp.outputs[1], -.075); low = math_("GREATER_THAN", sp.outputs[2], float(zz[0])); cut = math_("MULTIPLY", math_("MULTIPLY", inside, front), low)
    mx = new("ShaderNodeMixShader"); tr = new("ShaderNodeBsdfTransparent"); lk(cut, mx.inputs[0]); lk(src, mx.inputs[1]); lk(tr.outputs[0], mx.inputs[2]); lk(mx.outputs[0], out.inputs["Surface"])
    # the hem: up one side, round the point, down the other
    n = 420; s_ = np.linspace(-1, 1, n); z = np.interp(np.abs(s_), [0, 1], [zz[0], zz[-2]]); w = np.interp(z, zz, ww) * np.sign(s_ + 1e-9); x = V_X + w; tree = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get()); Y = []
    for a_, b_ in zip(x, z):
        r = tree.ray_cast((a_ + math.copysign(.004, a_ - V_X), .4, b_), (0, -1, 0)); Y.append(r[0].y if r[0] is not None else np.nan)
    Y = np.array(Y); ok = np.isfinite(Y); print("collar: hem points found", int(ok.sum()), "of", n)
    if ok.sum() < 40:
        return
    Y = np.interp(np.arange(n), np.nonzero(ok)[0], Y[ok]); ker = np.hanning(41); ker /= ker.sum(); Y = np.convolve(np.pad(Y, 20, mode="edge"), ker, "valid"); C = np.stack([x, Y, z], 1); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.cross(T, np.array([0, 1., 0])); N = np.cross(N, T); N /= np.linalg.norm(N, axis=1, keepdims=True); N *= np.sign(N[:, 1:2]); O_ = np.cross(T, N); O_ *= np.sign((O_ * np.stack([x - V_X, 0 * x, z - zz[0] - .02], 1)).sum(1))[:, None]
    prof = np.array([(-.0006, -.0060), (-.0016, -.0030), (-.0018, -.0006), (-.0012, .0012), (.0004, .0021), (.0024, .0021), (.0050, .0018), (.0078, .0017), (.0100, .0016), (.0113, .0011), (.0117, .0002), (.0114, -.0014)]); u = np.linspace(0, 1, len(prof)); uu = np.linspace(0, 1, 44); prof = np.stack([np.interp(uu, u, prof[:, i]) for i in (0, 1)], 1)
    wob = look.noise(C * 60, 5); flat = ss(-.139, -.166, z); wide = (1 + .10 * wob) * (.12 + .88 * flat); puck = .00035 * np.sin(np.arange(n) * .9 + 3 * wob); P = C[:, None] + O_[:, None] * (prof[None, :, :1] * wide[:, None, None]) + N[:, None] * (prof[None, :, 1:] * flat[:, None, None] - .0022 * (1 - flat)[:, None, None] + (puck[:, None] * np.exp(-((prof[None, :, 0] - .0092) / .0016) ** 2))[..., None] + .0006 * wob[:, None, None])
    m = m_linen(); mesh("eye_hem", P.reshape(-1, 3), grid_faces(n, len(prof)), m, col=col).parent = face["root"]; S_ = C + O_ * (.0092 * wide)[:, None] + N * .0019; idx = [np.arange(i, i + 5) for i in range(6, n - 8, 8) if flat[i:i + 5].min() > .9]; v, f_, *_ = tubes(np.array([S_[i] for i in idx]), np.full((len(idx), 5), .00028), 5); mesh("eye_hem_stitch", v, f_, m, col=col).parent = face["root"]


SHIRT = (1.22, 1.23, 1.26); V_X = .0004; V_Z = np.array([-.206, -.200, -.185, -.165, -.147, -.133, -.123, -.090]); V_W = np.array([.0, .0080, .0170, .0275, .0400, .0540, .0800, .1300])        # the V's half width at each height; the hem ends at the last height but one


def m_linen():
    g = G("eye_linen"); q = g.obj(); wv = g.sin(q.x * 5200 + g.noise(q, 90, 2) * 9) * .5 + g.sin(q.z * 5200 + g.noise(q, 80, 2) * 9) * .5; th = g.noise(q * g.xyz(1, 1, 9), 60, 3, .6); c = g.mixc(g.map(th, .3, .7), (.52, .47, .39), (.66, .60, .51)); return g.out(g.mix(.20, g.bsdf(c, .78, sheen=.25, normal=g.bump(wv * .5 + th, .0006, .8)), g.translucent((.72, .55, .34))))


def catch(face, col):
    """The bright round window of the brew, mirrored in both corneas: one bright golden light and a smaller one from the river. Real mirror light behind the brew's surface is cut off by the renderer, so it is laid on the cornea."""
    g = G("eye_catch"); lu = g.attr("lum"); m = g.out(g.mix(g.map(lu, 0, .8), g.transparent(), g.emission((1., .68, .24), lu)), show_only=True)
    for s in "rl":
        e, b = face["o"]["eye_" + s], face["o"]["ball_" + s]; n = len(b.data.vertices); v = np.empty(n * 3, np.float32); b.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
        M = np.array(e.matrix_world.inverted() @ b.matrix_world); v = v @ M[:3, :3].T + M[:3, 3]; top = float(v[:, 1].max()); near = v[(np.hypot(v[:, 0], v[:, 2]) < .0040) & (v[:, 1] > 0)]; R = float(np.median((np.hypot(near[:, 0], near[:, 2]) ** 2 + (top - near[:, 1]) ** 2) / (2 * np.maximum(top - near[:, 1], 1e-6)))); R = min(max(R, .006), .013)
        na, V, F, L, off = 72, [], [], [], 0; a = np.linspace(0, TAU, na, endpoint=False)
        for cx, cz, r1, lum in ((-.0013, .0019, .00078, 2.3), (.0016, -.0012, .00050, 1.7)):
            q = np.linspace(0, r1, 7); X = cx + np.cos(a)[:, None] * q; Z = cz + np.sin(a)[:, None] * q; Y = top - (X ** 2 + Z ** 2) / (2 * R) + .00006; V.append(np.stack([X, Y, Z], -1).reshape(-1, 3)); F.append(grid_faces(na, 7, wrap_u=True) + off); off += na * 7; L.append(np.broadcast_to((1 - (q / r1) ** 3)[None], (na, 7)).ravel() * lum)
        o = mesh("eye_catch_" + s, np.concatenate(V), np.concatenate(F), m, attrs=dict(lum=np.concatenate(L)), col=col); o.parent = e; o.visible_shadow = o.visible_diffuse = o.visible_glossy = False; print(f"catch light {s}: cornea top {top * 1e3:.2f} mm, radius {R * 1e3:.1f} mm")


def pores(face):
    """Our skin a hand's breadth away: more relief, a little less light running about under it, a drier shine on nose, lip and forehead. Changes only the copy in this scene."""
    nt = face["skin"].data.materials[0].node_tree; b = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    for n in nt.nodes:
        if n.bl_idname == "ShaderNodeBump":
            n.inputs["Distance"].default_value *= 1.7
    def times(sock, k, add=0.):
        if sock.links:
            m = nt.nodes.new("ShaderNodeMath"); m.operation = "MULTIPLY_ADD"; nt.links.new(sock.links[0].from_socket, m.inputs[0]); m.inputs[1].default_value = k; m.inputs[2].default_value = add; nt.links.new(m.outputs[0], sock)
        else:
            sock.default_value = sock.default_value * k + add
    times(b.inputs["Subsurface Scale"], .62); times(b.inputs["Roughness"], .84); times(b.inputs["Coat Weight"], 1., .10)


def stray(face, col):
    """Loose single hairs round the outline of the curls: they catch the light from the opening behind."""
    H_ = [o for o in face["col"].all_objects if o.type == "CURVES" and "hair" in o.name]; print("hair objects:", [(o.name, len(o.data.curves)) for o in face["col"].all_objects if o.type == "CURVES"])
    if not H_:
        return
    o = max(H_, key=lambda k: len(k.data.curves)); n = len(o.data.points); p = np.empty(n * 3, np.float32); o.data.position_data.foreach_get("vector", p); p = p.reshape(-1, 3); Q = np.random.default_rng(21); c = np.array([0, 0, .045]); d = (p - c) * [1, 0, 1]; r = np.linalg.norm(d, axis=1); a = np.arctan2(d[:, 2], d[:, 0]); bins = ((a + math.pi) / TAU * 60).astype(int) % 60; lim = np.array([np.quantile(r[bins == b], .93) if (bins == b).any() else 9 for b in range(60)]); idx = np.nonzero(r > lim[bins])[0]; idx = Q.choice(idx, min(900, len(idx)), replace=False)
    k = 26; s = np.linspace(0, 1, k)[None]; out = d[idx] / r[idx][:, None]; out = out + Q.normal(0, .45, out.shape) + [0, .25, 0]; out /= np.linalg.norm(out, axis=1, keepdims=True); e1 = np.cross(out, [0, 1, 0]); e1 /= np.linalg.norm(e1, axis=1, keepdims=True); e2 = np.cross(out, e1); ln = Q.uniform(.018, .070, (len(idx), 1)); w = Q.uniform(.003, .010, (len(idx), 1)); tn = Q.uniform(1.2, 3.6, (len(idx), 1)) * TAU; ph = Q.uniform(0, TAU, (len(idx), 1))
    P = p[idx][:, None] + out[:, None] * (ln * s)[..., None] + e1[:, None] * (w * (np.cos(tn * s + ph) - np.cos(ph)))[..., None] + e2[:, None] * (w * (np.sin(tn * s + ph) - np.sin(ph)))[..., None] + np.array([0, 1., 0]) * (.018 * s ** 2)[..., None]
    x = hairs("eye_stray", P, .000042 * (1 - .75 * s[0]), o.data.materials[0], None, col); x.parent = o.parent or face["root"]; x.matrix_local = o.matrix_local


def stand_in_face(col):
    """Only until the real face is there."""
    e = bpy.data.objects.new("eye_face", None); link(e, col); vs, fs = ico(4)
    def ball(n, c, s, color, rough=.5, em=None):
        g = G("eye_s_" + n); m = g.out(g.bsdf(color, rough)); o = mesh("eye_s_" + n, vs * s + c, fs, m, col=col); o.parent = e; return o
    ball("skull", (0, 0, -.01), (.073, .108, .095), (.55, .30, .18)); ball("hair", (0, .022, -.05), (.115, .125, .10), (.03, .018, .012)); ball("nose", (0, -.008, .092), (.013, .022, .016), (.55, .29, .17))
    for s in (-1, 1):
        ball(f"eye{s}", (s * .031, .022, .074), (.0125, .0125, .0125), (.9, .88, .84), .1); ball(f"iris{s}", (s * .031, .022, .0815), (.0062, .0062, .0056), (.03, .015, .008), .08); a = np.linspace(-1, 1, 12); v, f, *_ = tubes(np.stack([s * .031 + a * .02, .043 - a * a * .006, .083 - np.abs(a) * .004], 1)[None], np.full((1, 12), .0028), 6); g = bpy.data.materials["eye_s_hair"]; mesh(f"eye_s_brow{s}", v, f, g, col=col).parent = e
    a = np.linspace(-1, 1, 20); g = G("eye_s_lip"); m = g.out(g.bsdf((.5, .16, .13), .35)); v, f, *_ = tubes(np.stack([a * .03, -.052 + a * a * .012, .083 - a * a * .012], 1)[None], (.0055 * (1.05 - a * a))[None], 8); mesh("eye_s_mouth", v, f, m, col=col).parent = e; return e


def stand_in_hands(col):
    g = G("eye_s_skin"); m = g.out(g.bsdf((.50, .27, .16), .5, sss=.2, sss_r=(1, .3, .15), sss_s=.01)); g = G("eye_s_thread"); red = g.out(g.bsdf((.5, .015, .01), .7)); P, R = [], []
    for s in (-1, 1):
        for i, a in enumerate((-38, -14, 8, 28)):
            b = math.radians(a) if s < 0 else math.radians(180 - a); d = np.array([math.cos(b), math.sin(b)]) * -1; q = np.linspace(0, 1, 12); rr = .046 + .030 * np.sin(q * np.pi * .62) + .03 * q ** 2; z = .004 + .022 * np.sin(q * np.pi * .9) - .012 * q; P.append(np.stack([d[0] * rr, d[1] * rr, z], 1)); R.append(np.full(12, .0078) * (.75 + .3 * q))
        q = np.linspace(0, 1, 12); P.append(np.stack([s * (.085 + .10 * q), -.02 - .10 * q, .030 + .0 * q], 1)); R.append(np.linspace(.024, .028, 12))
    v, f, *_ = tubes(np.array(P), np.array(R), 14); mesh("eye_s_hands", v, f, m, col=col, loc=LOC); a = np.linspace(0, TAU, 40)
    for k in range(3):
        c = np.array([.125 + k * .003, -.062 - k * .003, .030]); u = np.array([.707, .707, 0.]); w = np.array([0, 0, 1.]); p = c + .0285 * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w); v, f, *_ = tubes(p[None], np.full((1, 40), .0013), 6); mesh(f"eye_s_thread{k}", v, f, red, col=col, loc=LOC)


def stand_in_roof(col, up):
    g = G("eye_s_wood"); w = g.out(g.bsdf((.16, .075, .03), .6)); g = G("eye_s_thatch"); p = g.obj(); a = g.math("ARCTAN2", p.y, p.x); th = g.out(g.bsdf(g.ramp(g.noise(g.xyz(a * 60, p.z * 3, 0), 1.5, 4), [(.3, (.05, .028, .012)), (.7, (.30, .19, .08))]), .8)); a = np.arange(28) * TAU / 28; zz = lambda r: 8.4 - .832 * (r - .75)
    P = np.stack([np.stack([np.cos(b) * np.array([.75, 8.2]), np.sin(b) * np.array([.75, 8.2]), zz(np.array([.75, 8.2]))], 1) for b in a]); v, f, *_ = tubes(P, np.full((28, 2), .075), 8); mesh("eye_s_rafters", v, f, w, col=col).parent = up
    a = np.linspace(0, TAU, 120); rr = np.linspace(1.2, 8, 13); P = np.stack([np.stack([np.cos(a) * r, np.sin(a) * r, 0 * a + zz(r) + .09], 1) for r in rr]); v, f, *_ = tubes(P, np.full((13, 120), .03), 6); mesh("eye_s_purlins", v, f, w, col=col).parent = up
    v, f = lathe([(.75, 8.55), (8.4, 2.2)], 200); mesh("eye_s_cover", v, f, th, col=col).parent = up


# ------------------------------------------------------------------ build
def floaters(col, name):
    """Specks and slanting shafts of light, always the same ones."""
    Q = np.random.default_rng(6)
    n = 900; rr = np.sqrt(Q.random(n)) * RB * .93; a = Q.uniform(0, TAU, n); z = -Q.uniform(.004, .17, n); near = (z < -.045) & (z > -.10); rr = np.where(near, RB * .93 * np.sqrt(.28 + .72 * (rr / RB / .93) ** 2), rr); rr = np.maximum(rr, np.where(z > -.105, .29 * (z + .105) + .003, 0) * (1 + .25 * Q.random(n))); sz = np.exp(Q.normal(math.log(.000085), .55, n)); c = np.array([(1, .55, .14), (1, .62, .17), (.95, .40, .06)])[Q.integers(0, 3, n)]; m1 = bpy.data.materials.get("eye_speck") or m_speck(); m2 = bpy.data.materials.get("eye_shaft") or m_shaft()
    keep = (Q.random(n) < .55) * ~((z > -.105) & (np.abs((np.degrees(a) + 22 + 90 + 180) % 360 - 180) < 78)) * 1.; sp = points(name + "_specks", np.stack([np.cos(a) * rr, np.sin(a) * rr, z], 1), np.minimum(sz, .00024) * np.maximum(keep, .001), m1, dict(col=c, lum=Q.uniform(.25, .95, n) * keep), col, LOC)
    # shafts of light slanting down from the window (low sun ahead of the face: they lean away from +y)
    V, F, U, W, SD, LU, off = [], [], [], [], [], [], 0
    for i in range(26):
        a = Q.uniform(0, TAU); rad = RB * .85 * math.sqrt(Q.random()); s = np.array([math.cos(a) * rad, math.sin(a) * rad, -.0006]); d = np.array([Q.normal(-.05, .10), -.38 + Q.normal(0, .10), -1]); L = Q.uniform(.07, .15); wd = Q.uniform(.0018, .007); sd = np.cross(d, [math.cos(a * 3), math.sin(a * 3), 0]); sd /= np.linalg.norm(sd); g_ = np.stack([np.stack([s + d * L * v_ + sd * wd * u_ * (1 + v_) for v_ in np.linspace(0, 1, 9)]) for u_ in np.linspace(-1, 1, 7)])
        V.append(g_.reshape(-1, 3)); F.append(grid_faces(7, 9) + off); off += 63; uu, vv = np.meshgrid(np.linspace(-1, 1, 7), np.linspace(0, 1, 9), indexing="ij"); U.append(uu.ravel()); W.append(vv.ravel()); SD.append(np.full(63, Q.random())); LU.append(np.full(63, Q.uniform(.4, 1.6)))
    sf = mesh(name + "_shafts", np.concatenate(V), np.concatenate(F), m2, attrs=dict(u=np.concatenate(U), v=np.concatenate(W), seed=np.concatenate(SD), lum=np.concatenate(LU)), col=col, loc=LOC)
    return sp, sf


def plain():
    """For tests in the light slot: with PLAIN=1 LOOSE=1 the roof and the real face are left out (stand-ins, under 2 GB). Without LOOSE=1 it stops the run, so it can never get into the film."""
    if os.environ.get("PLAIN") == "1":
        raise RuntimeError("PLAIN")


def build(q="final"):
    col = collection("eye_cup"); Q = np.random.default_rng(5); h = dict(col=col, q=q); up = bpy.data.objects.new("eye_above", None); link(up, col); h["up"] = up
    interior(col); v, f = lathe([(RB * 1.013, -.0030), (RB * 1.013, .0004), (RB * 1.012, .0024), (.0533, .0034), (.0550, .0038), (.0570, .0030), (.058, .0005), (.0575, -.012), (.054, -.03)], 480); az = np.arctan2(v[:, 1], v[:, 0]); v = v * np.stack([uneven(az), uneven(az), 1 + 0 * az], 1); v[:, 2] += (.0005 * np.sin(3 * az + 1) + .0003 * np.sin(8 * az) + .0003 * look.noise(np.stack([np.cos(az) * 14, np.sin(az) * 14, 0 * az], 1), 5)); mesh("eye_cup_rim", v, f, m_rim(), col=col, loc=LOC)
    n, k = 256, 60; r = np.linspace(0, 1, k) ** .8 * RB * 1.035; a = np.linspace(0, TAU, n, endpoint=False); A, R = np.meshgrid(a, r, indexing="ij"); z = .0024 * np.exp(-np.maximum(RB * 1.012 - R, 0) / .0032); R = R * uneven(A); mesh("eye_cup_surface", np.stack([np.cos(A) * R, np.sin(A) * R, z], -1).reshape(-1, 3), grid_faces(n, k, wrap_u=True, flip=True), m_surface(), col=col, loc=LOC)
    h["specks"], h["shafts"] = floaters(col, "eye"); vs, fs = ico(4); dm = m_drop(); h["drops"] = [mesh(f"eye_drop_{i}", vs * .0019, fs, dm, col=col, loc=LOC) for i in range(len(DROPS))]
    for o in h["drops"]:
        o.visible_diffuse = o.visible_glossy = o.visible_shadow = False
    vs, fs = ico(3); bm = m_bubble(); me = mesh("eye_bubble", vs, fs, bm, data=True); h["bub"] = []; h["drift"] = drifting(col, "eye_cup")
    for i in range(46):
        o = bpy.data.objects.new(f"eye_bubble_{i}", me); link(o, col); a = Q.uniform(0, TAU); rad = RB * math.sqrt(.42 + .46 * Q.random()); h["bub"].append((o, math.cos(a) * rad, math.sin(a) * rad, Q.uniform(-.17, 0), float(np.exp(Q.normal(math.log(.00055), .5))), Q.uniform(.012, .03), Q.uniform(0, 6)))
    n = 84; a = Q.uniform(0, TAU, n); a = a + .33 * np.sin(a * 3 + 1); cl = Q.random(n) < .86; sz = np.minimum(np.exp(Q.normal(math.log(.00062), .5, n)), .0022); rr = np.where(cl, RB * 1.008 - sz - np.abs(Q.normal(0, .0011, n)) * (Q.random(n) < .5), RB * np.sqrt(.45 + .4 * Q.random(n))); sz = np.where(cl, sz, sz * .55); M = np.eye(3)[None] * sz[:, None, None]; v2, f2 = ico(2); v, f, _ = scatter(v2, f2, M, np.stack([np.cos(a) * rr, np.sin(a) * rr, -sz * .55], 1)); h["foam"] = mesh("eye_foamring", v, f, bm, col=col, loc=LOC)
    # light in the brew: only the wall and the grooves get it, the surface keeps the room's light out
    for nme, loc, to, size, w, c in (("eye_in_a", (0, 0, -.004), (0, -.03, -.1), .085, .10, (1, .58, .22)), ("eye_in_b", (.0, .035, -.01), (0, -.06, -.07), .02, .10, (1, .66, .30)), ("eye_in_c", (0, .004, .0045), (0, .004, .2), .05, .16, (1, .70, .30))):
        o = area(nme, CUP + np.array(loc), CUP + np.array(to), size, w, c, col); o.visible_camera = False; o.visible_glossy = False; o.visible_transmission = False
    # above: roof, halo, light, face, hands
    try:
        river = parts.get("river"); river.light(None, 0, 1); print("light: river")
    except Exception:
        loose("light"); area("eye_s_sky", (0, 3, 1), (0, .2, .8), 2, 60, (1, .7, .4), col)
    try:
        plain(); ma = parts.get("maloca"); h["roof"] = ma.load("final" if q == "final" else "rough", parts=("roof",)); above = bpy.data.objects.new("eye_roof_shift", None); link(above, col); above.location = (0, 1.0, 0)
        for c in h["roof"]["collections"].values():
            for o in c.all_objects:
                if o.parent is None and o.library is None:
                    o.parent = above
        woven(ma, above); h["maloca"] = ma; print("roof: maloca")
    except Exception:
        loose("roof"); stand_in_roof(col, up)
    n, k = 160, 24; r = np.linspace(.0, 4.6, k); a = np.linspace(0, TAU, n, endpoint=False); A, R = np.meshgrid(a, r, indexing="ij"); o = mesh("eye_halo", np.stack([np.cos(A) * R, np.sin(A) * R, 0 * R], -1).reshape(-1, 3), grid_faces(n, k, wrap_u=True), m_glow(), col=col, loc=(CUP[0], CUP[1] + .72, SKY_Z)); o.scale = ((SKY_Z - .48) / 5.42,) * 2 + (1,); o.parent = up
    try:
        plain()
        fa = parts.get("face"); hd = fa.load(q, who="us"); hd["matrix"] = lambda t: np.array(head(t)); tip = fa._m.acting.tip; hd["face"] = lambda t: lids(t, quiet_smile(t, fa._m.acting.face("us", t)), tip(t)); hd["target"] = lambda t: goal(t, tip(t)); hd["reach"] = lambda t: 1 + meets(t); hd["steady"] = lambda t: 1 - .7 * meets(t); h["face"] = (fa, hd); collar(hd, col); stray(hd, col); catch(hd, col); pores(hd); print("face: real")
    except Exception:
        loose("face"); h["face"] = None; h["dummy"] = stand_in_face(col); h["dummy"].rotation_mode = "QUATERNION"
    h["hands"] = None
    try:
        if not THUMBS:
            raise LookupError
        ha = parts.get("hands"); hh = ha.load("final", parts=("rim",)); ha.around_rim(hh, mathutils.Matrix.Translation(CUP), 54.); h["hands"] = (ha, hh); HANDS.update(moves=ha._m.moves, skel=ha._m.skel); print("hands: real")
    except LookupError:
        print("hands: none in this view (THUMBS = False), only their shadow in the wall")
    except Exception:
        loose("hands"); h["hands"] = None; stand_in_hands(col)
    for i in range(6):                                                        # evening light thrown up from the water onto the underside of the roof
        a = math.radians(30 + 60 * i); o = area(f"eye_uplight_{i}", (4.4 * math.cos(a), 4.4 * math.sin(a) + .9, 2.2), (5.0 * math.cos(a + .3), 5.0 * math.sin(a + .3) + .9, 7.6), 1.6, 100, (1, .78, .48), col); o.visible_camera = o.visible_transmission = o.visible_glossy = False
    for sd in (-1, 1):                                                        # cool light of the sky from above and behind, both sides: cheekbones, curls, shoulders
        o = area(f"eye_cool_{sd}", CUP + np.array([sd * .46, -.10, .345]), CUP + np.array([sd * .06, -.03, .25]), .22, 13, (.36, .56, 1.), col); o.visible_camera = o.visible_transmission = o.visible_glossy = False
    n_, w_ = 160, .017; a = np.linspace(0, TAU, n_, endpoint=False); V = np.concatenate([np.stack([np.cos(a) * q, np.sin(a) * q, 0 * a], 1) for q in (.100, .100 + w_)]); g = G("eye_ring"); o = mesh("eye_ring", V, np.stack([np.arange(n_), (np.arange(n_) + 1) % n_, (np.arange(n_) + 1) % n_ + n_, np.arange(n_) + n_], 1), g.out(g.emission((1., .74, .36), 30.)), col=col, loc=CUP + np.array([0, .012, .016]))    # the glowing brew as our eyes see it: a golden ring in both, and warm light into the face from below
    o.visible_camera = o.visible_transmission = o.visible_glossy = o.visible_shadow = False
    eye = CUP + np.array([0, .02, .20])
    for n_, at, to, sz, w, c in (("eye_key", (.42, .95, -.34), (0, 0, 0), .42, 66, (1, .84, .55)),          # the bright river ahead of us, low: it reaches the face from the crown side
                                 ("eye_fill", (-.45, .30, -.42), (0, -.02, 0), .5, 3.5, (1, .74, .40)),      # floor and brew throw light back up
                                 ("eye_back", (-.25, .35, .95), (0, -.02, .05), .55, 80, (1, .70, .32)),       # sunlit smoke above and behind the head: a rim on every curl
                                 ("eye_back2", (.40, -.10, .70), (0, 0, .03), .35, 30, (1, .70, .38))):
        o = area(n_, eye + np.array(at), eye + np.array(to), sz, w, c, col); o.visible_camera = o.visible_transmission = False; o.visible_glossy = n_ == "eye_key"
    return h


def animate(h, f0, f1):
    fr = range(f0 - 1, f1 + 2); T = [f / 60 for f in fr]; s = bpy.data.materials["eye_surface"].node_tree
    look.keys(s, 'nodes["time"].outputs[0].default_value', f0 - 1, [t - 52 for t in T]); look.keys(s, 'nodes["amp"].outputs[0].default_value', f0 - 1, [ripple(t) for t in T]); look.keys(s, 'nodes["blur"].outputs[0].default_value', f0 - 1, [soft(t) for t in T])
    for i, (_, (cx, cy), *_) in enumerate(DROPS):
        W = [wave(i, t) for t in T]
        for n_, j in (("ring", 0), ("high", 1), ("touch", 2)):
            look.keys(s, f'nodes["{n_}{i}"].outputs[0].default_value', f0 - 1, [v[j] for v in W])
        look.keys(h["drops"][i], "location", f0 - 1, [CUP + np.array([cx, cy, v[3]]) for v in W]); look.keys(h["drops"][i], "scale", f0 - 1, [[max(v[4], .0001)] * 3 for v in W])
    F = [on_brew(t) for t in T]
    for j, n_ in enumerate(("face_x", "face_y", "face_r")):
        look.keys(s, f'nodes["{n_}"].outputs[0].default_value', f0 - 1, [v[j] for v in F])
    look.keys(bpy.data.materials["eye_petal_cup"].node_tree, 'nodes["lift"].outputs[0].default_value', f0 - 1, [.32 * (1 - float(ss(JUMP1, JUMP1 + 1.1, t))) for t in T])          # in the great pupil the petals stand in more light: they lose it slowly, not at the jump
    for m_, a in (("eye_shaft", 0.), ("eye_cupwall", 0. if BOIL else INTO)):              # the net of light goes on from the pattern it has in the great pupil (time 0)
        look.keys(bpy.data.materials[m_].node_tree, 'nodes["time"].outputs[0].default_value', f0 - 1, [t - a for t in T])
    d = [drink(t) for t in T]; su = bpy.data.objects["eye_cup_surface"]; look.keys(su, "rotation_euler", f0 - 1, [(-.15 * k, 0, 0) for k in d]); look.keys(su, "location", f0 - 1, [CUP + np.array([0, 0, -RB * 1.035 * math.sin(.15 * k)]) for k in d])          # at our lips it stays at the rim, on the far side it sinks
    w = bpy.data.materials["eye_cupwall"].node_tree
    for n_, fn in (("honey", honey), ("drift", lambda t: t - 52.41), ("shimmer", honey)):
        look.keys(w, f'nodes["{n_}"].outputs[0].default_value', f0 - 1, [fn(t) for t in T])
    look.keys(bpy.data.materials["eye_thread"].node_tree, 'nodes["time"].outputs[0].default_value', f0 - 1, [max(0., t - 52.41) for t in T])
    for o, sp, rise in zip(h["drift"], (.10, .055, -.075), (.0012, .0036, .0010)):                # each kind drifts at its own pace; all start from the place they have in the great pupil
        x = [t - 52.41 for t in T]; look.keys(o, "rotation_euler", f0 - 1, [(.02 * math.sin(q * .9), .02 * math.sin(q * .7), sp * q) for q in x]); look.keys(o, "location", f0 - 1, [CUP + np.array([0, 0, rise * min(q, 3.) - .02 * max(0, q - 2.6)]) for q in x])
    look.keys(h["specks"], "rotation_euler", f0 - 1, [(0, 0, .10 * (t - 52)) for t in T]); look.keys(h["specks"], "location", f0 - 1, [CUP + np.array([0, 0, .0016 * math.sin(t * .8)]) for t in T])
    for o, x, y, z0, r, v, ph in h["bub"]:
        P, K = [], []
        for t in T:
            z = -.17 + (z0 + .17 + v * (t - 50)) % .17; w = .0012 * math.sin(t * 5 + ph); P.append(CUP + np.array([x + w, y + .0012 * math.cos(t * 4.3 + ph), z - r])); K.append([r * float(ss(-.17, -.16, z)) * (1 - float(ss(-.004, -.0006, z)))] * 3)
        look.keys(o, "location", f0 - 1, P); look.keys(o, "scale", f0 - 1, K)
    if h.get("maloca"):
        rings_at(h["maloca"], f0 - 1, np.array(T))
    if h["face"]:
        fa, hd = h["face"]; fa.place_keys(hd, f0 - 1, [np.array(head(t)) for t in T]); fa.animate(hd, f0, f1)
    else:
        M = [head(t) @ mathutils.Matrix.Translation((0, -.075, -.02)) @ mathutils.Matrix.Rotation(-math.pi / 2, 4, "X") @ mathutils.Matrix.Rotation(math.pi, 4, "Y") for t in T]; look.keys(h["dummy"], "location", f0 - 1, [m.to_translation() for m in M]); look.keys(h["dummy"], "rotation_quaternion", f0 - 1, [tuple(m.to_quaternion()) for m in M])
    if h.get("hands"):
        ha, hh = h["hands"]
        for w in ("R", "L"):
            ha.key_hand(hh, w, grip(w), f0, f1)
