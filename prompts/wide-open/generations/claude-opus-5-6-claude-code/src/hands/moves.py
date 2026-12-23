"""Where cup and hands are at any moment of the film, numpy only. Everything is a pure function of film time.
right(t), left(t), stranger(t) -> dict(hand = 4x4 of the wrist in the world, pose, shoulder, pole); cup(t) -> 4x4 of the brew's middle."""
import json, math, os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")]
import numpy as np
import clock, cupshape, eyes, skel
from clock import smooth, smoother

G = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "grips.json")))
FLOP = {j: (a[0] * .72 + (2 if j[:2] in ("mp", "dp") else 0), a[1] * 1.1, 0) for j, a in skel.REST.items()}                    # hanging loose
SPREAD = {j: ((5, a[1] * 1.9, 0) if j[:2] == "pp" else (11, 0, 0) if j[:2] == "mp" else (7, 0, 0) if j[:2] == "dp" else a) for j, a in skel.REST.items()}
SPREAD.update(mc1=(-2, 3, 0), pp1=(6, 0, 0), dp1=(4, 0, 0), pp3=(2, .5, 0), pp4=(5, -10, 0), pp5=(9, -21, 0), mp5=(15, 0, 0), pp2=(3, 13, 0))
RESTM = skel.mat(skel.frame((.30, .92, -.22), (-.12, -.22, -.96)), (.205, .165, .262))                                       # open on the knees, palms up


END = 4340 / 60          # the film begins again here
_was = eyes._pchip([0, .50, .70, .93, 1.32, 1.85, 2.35, 2.72, 3.0, 3.6, 5.0], [0, 1.1, 1.3, 1.5, 1.7, 1.9, 2.1, 2.6, 2.9, 3.4, 5.0])


def was(t):
    """The drink was first made for a faster head. was(t) = the moment in that first version that stands at film time t now; everything about the drink is written in those times."""
    return float(_was(t)) if t < 5.0 else t


def wander(t, seed, rate=.5):
    """Slow sway, -1 to 1. In the last second it runs over into the sway of the first picture, so that the film can begin again without a step."""
    w = eyes._wander(t, 100 + seed, rate)
    if t > 70.7:
        k = smooth(70.7, 71.9, t); w = w * (1 - k) + k * eyes._wander(t - END, 100 + seed, rate)
    return w


def cup(t):
    c = eyes.cup(t); c["pos"][2] -= .029 * smooth(16.7, 17.65, t) if t < 45 else 0; w = 1 if c["held"] else 0; r = skel.rot((0, 0, 1), w * 1.6 * wander(t, 1, .25)) @ skel.rot((0, 1, 0), w * .7 * wander(t, 2, .3) * (1 - c["tip"] / 80)) @ skel.rot((1, 0, 0), c["tip"] + w * .6 * wander(t, 3, .3)); return skel.mat(r, c["pos"])


def living(p, t, seed, k=1.0):
    """Hands are never quite still: every joint drifts a degree or so, fingers settle now and then."""
    out = {}
    for i, (j, a) in enumerate(p.items()):
        a = np.array(a, float); a[0] += k * (1.1 if j[:2] in ("pp", "mp") else .7) * wander(t, seed + 7 * i, .35); a[1] += k * .4 * wander(t, seed + 7 * i + 3, .25); out[j] = tuple(a)
    return out


def tap(p, t, at, finger, up=9.0, every=.22):
    """A finger lifts off the wood and comes down again."""
    k = smoother(at, at + every * .5, t) * (1 - smoother(at + every * .5, at + every, t))
    if k > 0:
        p = dict(p); a = p[f"pp{finger}"]; p[f"pp{finger}"] = (a[0] - up * k, a[1], a[2]); a = p[f"dp{finger}"]; p[f"dp{finger}"] = (a[0] - up * .4 * k, a[1], a[2])
    return p


def grip(side, kind="rim"):
    """How a hand lies on the cup, in the cup's frame. kind "cup": fingers under the rim, for our own view. "rim": fingertips a little over the rim, for the view from inside the cup."""
    g = G[(("right" if "right" in G else "cup") if side == "R" else "left") if kind == "cup" or "rim" not in G else ("rim" if side == "R" else "rim_left")]; m = np.array(g["hand"]); return m, {k: tuple(v) for k, v in g["pose"].items()}


HIGH = skel.mix(SPREAD, SPREAD, 0); HIGH.update(pp2=(1, 10, 0), mp2=(6, 0, 0), dp2=(4, 0, 0), pp3=(7, 1, 0), mp3=(14, 0, 0), dp3=(8, 0, 0), pp4=(15, -7, 0), mp4=(22, 0, 0), dp4=(11, 0, 0), pp5=(13, -17, 0), mp5=(25, 0, 0), dp5=(12, 0, 0), mc1=(1, -2, 0), pp1=(14, 0, 0), dp1=(16, 0, 0))
LOW = skel.mix(SPREAD, SPREAD, 0); LOW.update(pp2=(14, 8, 0), mp2=(24, 0, 0), dp2=(12, 0, 0), pp3=(9, 0, 0), mp3=(19, 0, 0), dp3=(10, 0, 0), pp4=(6, -6, 0), mp4=(13, 0, 0), dp4=(8, 0, 0), pp5=(3, -19, 0), mp5=(10, 0, 0), dp5=(6, 0, 0), mc1=(3, 4, 0), pp1=(5, 0, 0), dp1=(7, 0, 0))


def raised(t, side):
    """Both hands in front of our eyes, backs to us, then slowly turning over to the palms (right hand; the left one is mirrored)."""
    r = side == "R"; turn = (168 * smoother(18.38, 19.62, t) - 4) if r else (158 * smoother(18.60, 19.86, t) - 14); up = skel.unit((.11 + .13 * smooth(18.4, 19.6, t), .27 + .05 * wander(t, 34, .5), 1) if r else (.27 + .06 * smooth(18.6, 19.8, t), .33 + .05 * wander(t, 35, .5), 1)); late = 0 if r else .04; base = skel.frame(up, (0, -1, 0)); m = skel.rot(up, turn) @ base
    lift = smooth(17.9, 18.8, t); at = (.112, .378, .617) if r else (.146, .432, .585); return skel.mat(m, (at[0] - .010 * smooth(18.7, 19.6, t) + .006 * wander(t, 31 + int(late * 50), .4), at[1] + .005 * wander(t, 32 + int(late * 50), .4), at[2] + .012 * lift + .010 * smooth(18.6, 19.4, t) + .007 * wander(t, 33 + int(late * 50), .35)))


def own(t, side):
    """Our right or left hand, worked out for a right hand; the caller mirrors the left."""
    late = 0.0 if side == "R" else .075; seed = 11 if side == "R" else 57; g, p = grip(side, "cup"); c = cup(t); c = c if side == "R" else skel.mirror(c); low = smooth(16.3, 17.55, t) if t < 45 else 0; piv = skel.mat(np.eye(3), (0, 0, -.018)); hand = c @ piv @ skel.mat(skel.rot((1, 0, 0), -52 * low), (0, 0, 0)) @ np.linalg.inv(piv) @ g; pose = living(p, t, seed, .55)
    for at, f in (((4.25, 2), (5.62, 3), (9.1, 2), (12.4, 4)) if side == "R" else ((4.9, 3), (8.05, 2), (11.2, 2), (59.9, 3))):
        pose = tap(pose, t, at, f)
    s = t - late
    if 17.70 < s < 45:                                                     # let go of the cup, up before our eyes, turn over, sink to the knees
        off = skel.mat(np.eye(3), (.030 * smooth(17.70, 17.95, s), -.012 * smooth(17.70, 17.95, s), .012 * smooth(17.7, 18.0, s))) @ hand; k = smoother(17.74, 18.76, s); a = skel.blend(off, raised(s, side), k); a[2, 3] += .035 * math.sin(math.pi * k); loose = skel.mix(p, FLOP, smooth(17.68, 17.95, s)); q = skel.mix(loose, HIGH if side == "R" else LOW, smoother(17.95, 18.75, s))
        play = smooth(18.5, 18.9, s) * (1 - smooth(19.7, 20.1, s)); q = {j: ((v[0] + play * 5.5 * math.sin(2 * math.pi * (s / 1.752 - .13 * (int(j[2]) - 1)) + (0 if side == "R" else .8)) * (1 if j[:2] != "mc" else .2), v[1], v[2])) for j, v in q.items()}
        k = smoother(19.72, 20.65, s); r = RESTM.copy(); a = skel.blend(a, r, k); a[0, 3] += .085 * math.sin(math.pi * k); a[1, 3] += .02 * math.sin(math.pi * k); hand, pose = a, living(skel.mix(q, FLOP, smoother(19.8, 20.5, s)), t, seed, 1.0)
    if side == "R" and 64.70 < t < 70.7:                                   # our hand is grabbed and shaken
        held, hp = grabbed(t); k = smoother(64.78, 65.30, t) * (1 - smoother(69.05, 70.25, t)); free = smooth(64.70, 64.95, t) * (1 - smooth(69.95, 70.45, t)); out = skel.mat(np.eye(3), (.026 * free, -.006 * free, .010 * free)) @ hand; a = skel.blend(out, held, k); a[2, 3] += .020 * math.sin(math.pi * k)
        q = skel.mix(pose, FLOP, free); hand, pose = a, living(skel.mix(q, hp, smooth(65.1, 65.42, t) * (1 - smooth(68.80, 69.6, t))), t, seed, .5)
    e = eyes.eye(t); lean = e["pos"]; launch = max(0.0, lean[2] - .86); sh = np.array([.178, -.025 + .55 * (lean[1] - .045), .585 + .55 * (lean[2] - launch - .82)]); g_ = smooth(64.75, 65.3, t) * (1 - smooth(69.0, 70.3, t)) if side == "R" else 0.0; d = smooth(1.1, 1.6, was(t)) * (1 - smooth(2.9, 3.5, was(t))) if t < 45 else 0.0      # drinking: shoulders back, elbows out
    return dict(hand=hand, pose=pose, shoulder=sh + np.array([.02, -.07, -.02]) * d, pole=np.array([.26 + .21 * d, -.20, -.95 + .07 * d]) * (1 - g_) + (np.array([.80, -.45, -.38]) * (1 - beside(t)) + np.array([.45, -.38, -.80]) * beside(t)) * g_)


def beside(t):
    """1 while both hands lie beside our cup (the last squeeze)."""
    return smoother(66.75, 67.85, t) * (1 - smoother(69.05, 70.25, t))


def squeeze(t):
    """The last gentle squeeze, while we look down at both hands and the butterfly: 0 to 1 and back."""
    return smoother(67.72, 68.04, t) * (1 - smoother(68.16, 68.56, t))


def grabbed(t):
    """Our right hand while the stranger holds it: palm down, fingers ahead, pulled a little towards him, one soft swing. Then both hands sink to the side of our cup, where we see them together with the butterfly."""
    sq = smooth(65.36, 65.50, t); env = smooth(65.45, 65.8, t) * (1 - smooth(66.3, 67.1, t)); swing = .5 * math.sin(2 * math.pi * (t - 65.45) / 1.168) * env; by = smoother(66.75, 67.85, t); s2 = squeeze(t)
    y = skel.unit(np.array([.42, .88, .10 + .10 * swing]) * (1 - by) + np.array([.04, .985, .13 - .03 * s2]) * by); m = skel.frame(y, np.array([-.22, -.18, 1]) * (1 - by) + np.array([-.20, -.22, 1]) * by)
    a = np.array([.392 + .018 * sq + .006 * swing, .315 + .004 * wander(t, 71), .548 - .014 * sq * (1 - smooth(65.5, 65.8, t)) + .021 * swing]); b = np.array([.236 + .003 * wander(t, 72, .3), .350 + .003 * wander(t, 71, .3), .512 - .006 * s2]); mid = a * (1 - by) + b * by; mid[2] += .012 * math.sin(math.pi * by)
    p = dict(G["grab"]["ours"]) if "grab" in G else FLOP; p = {k: tuple(v) for k, v in p.items()}; p["pp1"] = (p["pp1"][0] + 5 * s2, *p["pp1"][1:]); p["dp1"] = (p["dp1"][0] + 6 * s2, *p["dp1"][1:]); return skel.mat(m, mid - y * .085), p


def right(t):
    return own(t, "R")


def left(t):
    o = own(t, "L"); return dict(hand=skel.mirror(o["hand"]), pose=o["pose"], shoulder=o["shoulder"] * [-1, 1, 1], pole=o["pole"] * [-1, 1, 1])


S_POLE = np.array([.10, -.85, -.32])          # where his elbow points: back and a little down (face/man.py must use the same)


def stranger(t):
    """His left hand (he sits on our right), coming in from the right, closing over ours, letting go."""
    held, _ = grabbed(t); g = G.get("grab"); rel = np.array(g["hand"]) if g else skel.mat(skel.frame((-1, -.05, -.10), (0, 0, 1)), (.075, .085, .030)); fist = {k: tuple(v) for k, v in g["pose"].items()} if g else skel.REST
    on = held @ rel; far = skel.mat(skel.frame((-.60, .78, -.08), (.1, 0, 1)), (.80, .40, .47)); k = smoother(64.95, 65.40, t) * (1 - smoother(68.74, 69.75, t)); a = skel.blend(far, on, k); a[2, 3] += .05 * math.sin(math.pi * k) * (k < 1); a[0, 3] += .02 * math.sin(math.pi * k) * (k < 1)
    shut = smooth(65.30, 65.47, t) * (1 - smooth(68.66, 68.98, t)) * (1 - .13 * smooth(66.9, 67.6, t) * (1 - squeeze(t))); lean = smoother(66.95, 67.95, t) * (1 - smoother(68.7, 69.4, t))
    return dict(hand=a, pose=living(skel.mix(skel.mix(FLOP, SPREAD, .45), fist, shut), t, 91, .4), shoulder=np.array([.93, .26, .63]) + np.array([-.10, .02, -.03]) * lean, pole=S_POLE)          # he leans over a little when both hands go to our cup


def bounce(t):
    """Light that the low sun throws back from our own cream shirt onto hands and cup (watts)."""
    return float(np.interp(t, [0, 7, 13, 18, 21, 28, 58, 63, 66, 71], [1, 1, .6, .35, .2, .1, .35, .5, .9, 1.0])) * .55


def mirror(t):
    """How strongly the brew mirrors: more while it is the eye."""
    return .40 + max(1.9 * dish(t), 1.7 * smooth(1.35, 1.6, was(t)) * (1 - smooth(2.05, 2.4, was(t))))


# ---------------------------------------------------------------- the brew
def tipped(t):
    return float(eyes.cup(t)["tip"])


REST = 3.72          # the cup comes to rest in our hands


def slosh(t):
    """Lean of the surface in degrees that comes from the cup's own movement, on top of the tip."""
    if t < .45 or 5.6 < t < 57:
        return 0.0
    if t > 57:
        return 0.0
    def p(x):
        x = max(0.0, x); return eyes.cup(x)["pos"][1]
    a = np.mean([(p(t + d + .05) - 2 * p(t + d) + p(t + d - .05)) / .0025 for d in (-.09, -.045, 0, .045, .09)]); a *= smooth(.45, .80, t); ring = 3.2 * math.exp(-(t - REST) / .55) * math.sin(2 * math.pi * 2.6 * (t - REST)) if t > REST else 0.0
    return float(np.clip(math.degrees(math.atan2(a, 9.81)), -9, 9)) * (1 - smooth(REST, REST + .15, t)) + ring


def brew(t):
    """Shape of the surface in the cup's own frame: (tip, share)."""
    a = tipped(t) - slosh(t); return a, min(cupshape.filling(t, tipped), max(.04, cupshape.spill(a) * .97))


def kick(t):
    """How strongly the brew answers the beat: fully while it is the eye, a little while the cup rests in our hands."""
    if t < 45:
        return smooth(-.001, .03, t) * (1 - smooth(1.05, 1.35, was(t))) + .45 * smooth(4.0, 5.0, t) * (1 - smooth(15.6, 16.6, t))
    return .45 * smooth(57.5, 58.5, t) + .55 * smooth(70.25, 70.85, t)


def swell(t):
    """The pupil opens a little on each beat (0 to 1)."""
    x = clock.beats(t) % 1.0; return smoother(0, .22, x) * (1 - smooth(.22, .95, x)) * dish(t)


def near(t):
    """0 while the brew is an eye, 1 when our face in it is close enough to know."""
    return smooth(1.0, 1.42, was(t)) if t < 45 else 1 - smooth(71.1, 71.6, t)


def face(t):
    """How bright our mirrored face is: only a hint while the brew is an eye, clear when we come close."""
    return 1.95 + .85 * near(t)


def stir(t):
    """How restless the surface is. Calm while we drink and late in the film: strong ripples bend the rafters in it into grimaces."""
    if t < 45:
        return .75 - .42 * smooth(1.2, 1.5, was(t)) * (1 - smooth(3.6, 6.0, was(t))) - .40 * smooth(6.0, 8.0, t)
    return .30 - .16 * smooth(64.8, 65.6, t) + .61 * smooth(70.85, 71.4, t)


def laugh(t):
    """0 the soft closed smile of the first picture, 1 the open one after the trip. It melts back before the film begins again."""
    return 0.0 if t < 45 else 1 - smooth(71.5, 72.1, t)


def glint(t):
    """Two extra lights in its eyes: off. The photograph has one small round catch light in each eye; more would glow like an animal's."""
    return 0.0


def mote(t):
    """A speck of dust high over the cup; its mirror image wanders through the iris."""
    u = t if t < 45 else t - END; r = .70 - .13 * u + .02 * math.sin(u * 3.1); a = math.radians(38 + 30 * u + 5 * math.sin(u * 2.3)); c = cup(t)[:3, 3]; k = math.tan(min(1.3, 1.2 * max(r, .1) ** 1.3)) * .5; return c + np.array([math.cos(a) * k, math.sin(a) * k, .5])


def dish(t):
    """How far the brew's mirror is bent: fully when it is the eye."""
    return 1 - smoother(1.28, 1.80, was(t)) if t < 45 else smoother(70.3, 71.1, t)
