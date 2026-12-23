"""Who the happy people are and how they move. Numbers only, no Blender.
WHO[name] = body numbers. pose(who, kind, ph) = pose for fbody.solve at phase ph (0 to 1 = two beats, .876 s). In a jump the feet are off the ground from ph 0 to about .5.
Everybody faces +y, right hand at +x, floor z = 0, metres."""
import math
import numpy as np
from fbody import Person, solve, matrices, BONES, IX

LOOP = 2 * 60 / 137.0                                       # seconds
G = 9.81


def P(**k):
    return k


WHO = {
    "ama": P(age=27, female=1, H=1.71, fat=-.10, muscle=.25, seed=21),                       # young woman, dark skin, a cloud of curls, marigold dress
    "yara": P(age=33, female=1, H=1.66, fat=.0, muscle=.2, seed=22),                         # woman with long straight black hair, light dress
    "rosa": P(age=52, female=1, H=1.62, fat=.95, muscle=.1, seed=23, stoop=0),               # round woman in her fifties, very dark skin, grey in her hair, blouse and long skirt
    "tomas": P(age=37, female=0, H=1.80, fat=.12, muscle=.55, seed=24),                      # father, short beard, loose shirt, wide trousers
    "opa": P(age=71, female=0, H=1.72, fat=.55, muscle=.0, seed=25, stoop=5),                # laughing old man, white hair and beard
    "kito": P(age=23, female=0, H=1.92, fat=-.45, muscle=.55, seed=26),                      # tall dancer, wide trousers, long sash
    "mila": P(age=9, female=1, H=1.34, fat=-.15, seed=27),                                   # girl of 9, long loose hair, dress
    "beni": P(age=5.4, female=0, H=1.13, fat=.05, seed=28),                                  # boy of 5, mop of hair, shirt and shorts
    "lumi": P(age=3.8, female=1, H=1.00, fat=.10, seed=29),                                  # little girl who is held up
    # ourselves, for the part `time`: one person at four ages, dancing through space
    "us6": P(age=6.2, female=.45, H=1.17, fat=-.05, seed=31),
    "us14": P(age=14, female=.45, H=1.60, fat=-.30, seed=31),
    "us30": P(age=30, female=.45, H=1.72, fat=-.05, muscle=.2, seed=31),
    "us75": P(age=75, female=.45, H=1.66, fat=.15, seed=31, stoop=4),
}
US = ("us6", "us14", "us30", "us75")
_p = {}


def person(k):
    if k not in _p:
        a = WHO[k]; _p[k] = Person(**a); c = _p[k].child
        if c > .05:                                           # a child has a big head
            _p[k] = Person(**a, head=_p[k].hs * (1 + .05 * min(1, c * 2)))
    return _p[k]


def bell(x, c, w):
    """1 at phase c, 0 at c + .5, smooth and round the loop; w > 1 = narrower"""
    return (.5 + .5 * math.cos(2 * math.pi * (x - c))) ** w


def ss(a, b, x):
    x = min(1., max(0., (x - a) / (b - a))); return x * x * (3 - 2 * x)


def foot(pf, yb, x, turn, z=0.):
    """ankle place, toe direction and sole of a foot that stands on its ball with the heel raised by pf degrees"""
    a = math.radians(pf); c, s = math.cos(a), math.sin(a); d = math.radians(turn); f = np.array([math.sin(d), math.cos(d), 0]); up = np.array([0, 0, 1.])
    ank = np.array([x, yb, .016 + z]) - f * (.139 * c - .059 * s) + up * (.139 * s + .059 * c); return ank, f * c - up * s, f * s + up * c


# how each one jumps: air = share of the loop off the ground, hops = jumps in the loop, amp = how far the arms go, legs = what the legs do in the air
STYLE = {
    "ama": P(air=.50, hops=1, up=(158, 152), fwd=(12, 6), low=(112, 104), legs="kick", lean=6, twist=9),
    "yara": P(air=.48, hops=1, up=(140, 158), fwd=(16, 8), low=(96, 108), legs="tuck", lean=5, twist=-8),
    "rosa": P(air=.36, hops=1, up=(146, 140), fwd=(18, 22), low=(92, 88), legs="soft", lean=3, twist=6),
    "tomas": P(air=.48, hops=1, up=(156, 162), fwd=(10, 10), low=(100, 108), legs="tuck", lean=5, twist=6),
    "opa": P(air=.30, hops=1, up=(138, 146), fwd=(16, 16), low=(84, 90), legs="soft", lean=3, twist=5),
    "kito": P(air=.54, hops=1, up=(164, 128), fwd=(6, 0), low=(118, 88), legs="split", lean=8, twist=12),
    "mila": P(air=.52, hops=1, up=(150, 156), fwd=(10, 12), low=(98, 92), legs="kick", lean=6, twist=-10),
    "beni": P(air=.58, hops=2, up=(152, 144), fwd=(10, 16), low=(110, 98), legs="tuck", lean=4, twist=8),
    "lumi": P(air=.56, hops=2, up=(150, 144), fwd=(10, 16), low=(110, 98), legs="soft", lean=4, twist=6),
}


def hopping(ph, air, hops, leg):
    """height of the hips above standing on tiptoe (m), how far into the ground contact (0 to 1) or the flight (0 to 1)"""
    x = ph * hops % 1.; T = LOOP / hops; Tf = air * T; Tc = T - Tf; v = G * Tf / 2
    if x < air:
        t = x * T; return v * t - G * t * t / 2, None, x / air
    s = (x - air) / (1 - air); p = 2.5; A = min(v * Tc / (2 * p), .30 * leg); return -A * (1 - abs(2 * s - 1) ** p), s, None


def jump(who, ph):
    p = person(who); S = STYLE[who]; k = p.leg; L = .845; z, s, a = hopping(ph, S["air"], S["hops"], k); hp = S["hops"]; x1 = ph * hp % 1.; q = {}; tip = .160 + L * .982                 # hip joint on tiptoe, in leg units
    n2 = int(ph * hp) % 2; alt = 1 if n2 == 0 else .72; up = bell(x1, .20 * S["air"] / .5, .9); down = bell(x1, S["air"] + (1 - S["air"]) * .52, 1.6); air = math.sin(math.pi * a) if a is not None else 0.
    hip = np.array([0, 0, (tip * k + z) / k]); hip[1] = -.055 * down + .02 * air                                                                                                       # in leg units
    q["hips"] = (0, hip[1] * k / p.u, (hip[2] * k + (p.J["hips"][2] - p.J["thighR"][2])) / p.u); q["tilt"] = (16 * down - 5 * air, S["lean"] * .35 * math.sin(2 * math.pi * ph + .6), S["twist"] * .5 * math.cos(2 * math.pi * ph)); q["spine"] = (13 * down - 13 * up, -S["lean"] * math.sin(2 * math.pi * ph + .6), -S["twist"] * math.cos(2 * math.pi * ph))
    q["look"] = (3 * math.sin(2 * math.pi * ph), 2 + 5 * up - 2 * down,           # a laugh is only read from the front, and we fly a little above them: faces look up by about 5 degrees
                  6 * math.sin(2 * math.pi * ph + 1.1)); q["shrug"] = (20 * up + 7, 20 * up + 7)
    for sd, S_, i in ((1, "R", 0), (-1, "L", 1)):
        w = .098 * (1 + .12 * p.child); tr = 12 * sd
        if s is not None:                                     # on the ground: toes first, heels down, push off over the toes
            pf = 46 * (1 - ss(0, .20, s)) + 48 * ss(.70, 1, s); ank, toe, sole = foot(pf, .139 - .05, sd * w, tr); q["toes" + S_] = pf * .9 * ss(.62, .80, s) * (1 - ss(.90, 1, s) * .8)
        else:
            e0, toe0, sole0 = foot(48, .089, sd * w, tr); e1, toe1, sole1 = foot(46, .089, sd * w, tr); r0 = e0 - np.array([sd * .088, 0, tip]); r1 = e1 - np.array([sd * .088, 0, tip]); m = ss(0, .46, a) * (1 - ss(.54, 1, a)); r = r0 * (1 - a) + r1 * a; lg = S["legs"]; far = (i == (0 if n2 == 0 else 1))
            if lg == "kick":                                  # one heel flies up behind, the other knee comes forward
                r = r + m * (np.array([sd * .03, -.40, .40]) if far else np.array([sd * .02, .12, .17])) * alt; pf = 48 + m * (62 if far else -6)
            elif lg == "tuck":
                r = r + m * np.array([sd * .06, -.24, .27 if far else .20]) * alt; pf = 48 + m * 34
            elif lg == "split":                               # legs flung wide
                r = r + m * (np.array([.24, -.05, .11]) if far else np.array([-.21, .06, .08])); pf = 48 + m * 6
            else:
                r = r + m * np.array([sd * .03, -.10, .10]) * alt; pf = 48 - m * 4
            ank = np.array([sd * .088, 0, 0]) + np.array([0, hip[1], hip[2]]) + r; b = math.radians(pf); f = np.array([math.sin(math.radians(tr)) * (1 + 1.2 * m * (lg == "split")), math.cos(math.radians(tr)), 0]); f /= np.linalg.norm(f); u = np.array([0, 0, 1.]); toe = f * math.cos(b) - u * math.sin(b); sole = f * math.sin(b) + u * math.cos(b); q["toes" + S_] = 0
        q["foot" + S_] = tuple(ank); q["toe" + S_] = tuple(toe); q["sole" + S_] = tuple(sole); q["knee" + S_] = (sd * (.30 + (.30 if S["legs"] == "split" else 0) * air), 1, .05)
        # arms: thrown up as the feet leave, bent and lower in the crouch; the hands follow a little late
        o = .03 * (i - .5); u1 = bell(x1 + o, .17 * S["air"] / .5, .85); e = S["low"][i] + (S["up"][i] - S["low"][i]) * u1; rch = .845 + .145 * u1; q["arm" + S_] = (e, S["fwd"][i] + 14 * (1 - u1), rch); q["elbow" + S_] = (sd * .9, -.10, -.55); late = bell(x1 + o, .30 * S["air"] / .5, .85); lag = late - bell(x1 + o, .12, .85)
        E, F = math.radians(e), math.radians(S["fwd"][i]); d = np.array([sd * math.sin(E) * math.cos(F), math.sin(E) * math.sin(F), -math.cos(E)]); out = np.array([sd * -math.cos(E), 0, -math.sin(E)]); q["fingers" + S_] = tuple(d + out * (-.32 * lag + .16) + np.array([0, .05, .10])); q["palm" + S_] = (-sd * .28, 1, .12 + .2 * lag); q["curl" + S_] = tuple(np.array([.10, .04, .05, .08, .12]) + .14 * (1 - u1) + (.03 if i else 0)); q["spread" + S_] = 1.15
    return q


def stand(who, ph, bob=1., w=.115):
    """on the feet, springing in the knees and rolling the weight from foot to foot"""
    p = person(who); k = p.leg; t = 2 * math.pi * ph; s = math.sin(t); dip = .5 - .5 * math.cos(2 * t); q = {}; heel = 14 * (1 - dip) * bob; hz = .92 - .010 - .055 * dip * bob + .020 * (1 - dip) * bob
    q["hips"] = (.040 * s, -.012 - .02 * dip, (hz * k + (p.J["hips"][2] - p.J["thighR"][2])) / p.u); q["tilt"] = (4 + 3 * dip, -4.5 * s, 7 * s); q["spine"] = (-4 + 4 * dip, 7.5 * s, -9 * s); q["shrug"] = (6 + 3 * dip, 6 + 3 * dip)
    for sd, S in ((1, "R"), (-1, "L")):
        u = (.5 - .5 * s * sd) ** 2.4; ank, toe, sole = foot(heel + 24 * u, .10 + .02 * sd, sd * w, 14 * sd); q["foot" + S] = tuple(ank); q["toe" + S] = tuple(toe); q["sole" + S] = tuple(sole); q["knee" + S] = (sd * .32, 1, 0); q["toes" + S] = (heel + 24 * u) * .9
    q["look"] = (3 * math.sin(t + .5), -3 + 3 * math.sin(2 * t), 7 * math.sin(t + .9)); return q


def wave(who, ph):
    """one arm high, waving wide; the other thrown open"""
    q = stand(who, ph, .9); t = 2 * math.pi * ph; c = math.sin(2 * t); l = math.sin(2 * t - .9); q["shrug"] = (19, 5)
    q["armR"] = (152 - 13 * c, 12, .93); q["elbowR"] = (1, -.05, -.5); q["fingersR"] = (.12 - .55 * l, .10, 1); q["palmR"] = (-.1, 1, .10); q["curlR"] = (.08, .04, .05, .08, .12); q["spreadR"] = 1.1
    e = 74 + 9 * math.sin(t + .7); q["armL"] = (e, 34, .90); q["elbowL"] = (-.6, -.7, -.7); q["fingersL"] = (-.9, .55, .25 + .15 * math.sin(t)); q["palmL"] = (.25, .75, .85); q["curlL"] = (.12, .08, .10, .14, .18); q["spreadL"] = .9; return q


def open_(who, ph):
    """arms wide, as for a hug, from the whole body"""
    q = stand(who, ph, 1.05); t = 2 * math.pi * ph; o = .5 - .5 * math.cos(2 * t + .4); q["shrug"] = (9 + 4 * o, 9 + 4 * o); q["spine"] = tuple(np.array(q["spine"]) + (-7 * o, 0, 0))
    for sd, S, a in ((1, "R", 0.), (-1, "L", .5)):
        e = 92 + 16 * o + 5 * math.sin(t + a); q["arm" + S] = (e, 30 - 12 * o, .95); q["elbow" + S] = (sd * .3, -.8, -.7); q["fingers" + S] = (sd * (.95 - .2 * o), .42, .22 + .30 * math.sin(2 * t - .5 + a)); q["palm" + S] = (-sd * .15, .85, .62); q["curl" + S] = (.10, .05, .07, .10, .15); q["spread" + S] = 1.1
    return q


# ---- a child held up high: the child first (in its own space), then where it is, then the hands of the grown-up on its ribs
CHILD = "lumi"


def held(who, ph):
    p = person(who); t = 2 * math.pi * ph; q = P(hips=(0, 0, .95 * p.leg / p.u), tilt=(6, 3 * math.sin(t), 0), spine=(-14 + 3 * math.sin(2 * t), 0, 0), look=(4 * math.sin(t), 35 + 4 * math.sin(2 * t), 7 * math.sin(t + 1)), shrug=(6, 6)); hz = p.J["thighR"][2] / p.leg
    for sd, S, a in ((1, "R", 0.), (-1, "L", 2.2)):
        c = math.sin(2 * t + a); q["foot" + S] = (sd * .15, -.30 + .15 * c, hz - .66 + .05 * c); q["knee" + S] = (sd * .5, 1, 0); q["ankle" + S] = 34 + 10 * c; q["arm" + S] = (104 + 15 * math.sin(2 * t + .4 * a), 10, .95); q["elbow" + S] = (sd * .3, -.8, -.6); q["fingers" + S] = (sd, .2, .15 + .5 * math.sin(2 * t + .4 * a - .9)); q["palm" + S] = (-sd * .1, 1, .3); q["curl" + S] = (.1, .05, .06, .10, .14); q["spread" + S] = 1.2
    return q


def childplace(who, ph):
    """4x4 from the child's space to the space of the one who lifts: swung up on the beat, a little forward, tipped towards us"""
    p, c = person(who), person(CHILD); t = 2 * math.pi * ph; u = .5 - .5 * math.cos(2 * t); a = math.radians(-38 + 5 * math.sin(2 * t + .5)); R = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); b = math.radians(4 * math.sin(t)); R = R @ np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    rib = np.array([0, -.01, c.Z(1.29)]); top = p.J["armR"][2] + p.al * .97; at = np.array([.012 * math.sin(t), .13 * p.u, top - .070 + .080 * u]); M = np.eye(4); M[:3, :3] = R; M[:3, 3] = at - R @ rib; return M


def lift(who, ph):
    q = stand(who, ph, 0.); p = person(who); c = person(CHILD); t = 2 * math.pi * ph; u = .5 - .5 * math.cos(2 * t); k = p.leg; heel = 10 * u; hz = .92 - .012 - .055 * (1 - u); q["hips"] = (.010 * math.sin(t), -.03, (hz * k + (p.J["hips"][2] - p.J["thighR"][2])) / p.u); q["tilt"] = (2, 0, 0); q["spine"] = (-11 + 3 * u, 2 * math.sin(t), 0); q["shrug"] = (20 + 6 * u,) * 2; q["look"] = (2 * math.sin(t), 13 + 4 * u, 5 * math.sin(t)); M = childplace(who, ph); Mc = matrices(solve(c, held(CHILD, ph)))[IX["chest"]]
    for sd, S in ((1, "R"), (-1, "L")):
        ank, toe, sole = foot(heel, .10 + .05 * sd, sd * .135, 16 * sd); q["foot" + S] = tuple(ank); q["toe" + S] = tuple(toe); q["sole" + S] = tuple(sole); q["toes" + S] = heel * .9; q["knee" + S] = (sd * .35, 1, 0)
        w = np.array([sd * (.150 * c.wx + .004), -.035 * c.wy, c.Z(1.245)]); w = M[:3, :3] @ (Mc[:3, :3] @ w + Mc[:3, 3]) + M[:3, 3]; up = M[:3, 2]; q["at" + S] = tuple(w + np.array([sd * .012, -.030, -.070]) * p.hand); q["fingers" + S] = tuple(np.array([-sd * .10, .42, 1.0])); q["palm" + S] = (-sd, .10, .05); q["curl" + S] = (.10, .22, .24, .26, .28); q["spread" + S] = .8; q["elbow" + S] = (sd * 1, .15, -.2)
    return q


def hang(who, ph):
    """both hands round the lower end of the parachute's seed (it reaches from 1.98 down to 1.39 when we are 1.66 tall and is 15 cm thick above; higher up it would hide the face), legs kicking"""
    p = person(who); t = 2 * math.pi * ph; J = p.J; grip = 1.505; hands = grip * p.H / 1.66 - .085 * p.hand; reach = (np.linalg.norm(J["foreR"] - J["armR"]) + np.linalg.norm(J["handR"] - J["foreR"])) * .955; hz0 = (J["hips"][2] + hands - reach - J["armR"][2] - .105 * p.u) / p.u; q = P(hips=(.03 * math.sin(t), -.03, hz0), tilt=(-7, 5 * math.sin(t), 6 * math.sin(t)), spine=(-6, -6 * math.sin(t), 0), look=(5 * math.sin(t), -6, 8 * math.sin(t + .7)), shrug=(25, 25)); hz = (p.J["thighR"][2] + hz0 * p.u - J["hips"][2]) / p.leg; top = (grip * p.H / 1.66) / p.u
    for sd, S, a in ((1, "R", 0.), (-1, "L", 2.6)):
        c = math.sin(2 * t + a); q["foot" + S] = (sd * .13, .02 + .27 * c, hz - .72 + .06 * abs(c)); q["knee" + S] = (sd * .3, 1, .1); q["ankle" + S] = 30 + 12 * c; q["at" + S] = (sd * (.030 * p.u + (.036 if sd > 0 else .024) * p.H / 1.13), .0136 * p.H / 1.13, (top + (.045 if sd > 0 else -.045)) * p.u - .085 * p.hand); q["fingers" + S] = (-sd * .32, .20, 1); q["palm" + S] = (-sd * 1., .25, .3); q["curl" + S] = (.45, .50, .54, .57, .60); q["spread" + S] = 0; q["elbow" + S] = (sd, .1, -.25)
    return q


# ---- ourselves in space: no floor, everything flows on, arms wide open so that silk can trail from the hands
AGES = {"us6": P(big=1.0, up=1.0, knee=1.15), "us14": P(big=1.0, up=1.0, knee=1.0), "us30": P(big=.95, up=1.0, knee=1.0), "us75": P(big=.62, up=.86, knee=.8)}


def _float(who, ph, hz):
    p = person(who); return p, 2 * math.pi * ph, p.leg, lambda z: (z * p.leg + (p.J["hips"][2] - p.J["thighR"][2])) / p.u


def _leg(q, S, sd, hz, ang, bend, out=.03, side=0., toes=38., turn=.30):
    """ang = how far the leg swings forward (+) or back (-) from straight down, bend = how much shorter than a straight leg, side = degrees out to its own side"""
    a, b = math.radians(ang), math.radians(side); r = .838 * (1 - bend); d = np.array([sd * math.sin(b) * math.cos(a), math.sin(a), -math.cos(a) * math.cos(b)]); q["foot" + S] = (sd * (.088 + out) + r * d[0], r * d[1], hz + r * d[2]); q["knee" + S] = (sd * turn, 1, .12); q["ankle" + S] = toes


def _arm(q, S, sd, e, fwd, late, reach=.955, palm=.55):
    """late = how the hand trails behind the arm, -1 to 1"""
    q["arm" + S] = (e, fwd, reach); q["elbow" + S] = (sd * .25, -.75, -.75); E = math.radians(e); q["fingers" + S] = (sd * math.sin(E), .22 + math.radians(fwd) * .6, -math.cos(E) - .42 * late); q["palm" + S] = (-sd * .15, .9, palm); q["curl" + S] = (.10, .04, .06, .10, .15); q["spread" + S] = 1.05


def leap(who, ph):
    """one great leap after the other: the legs open like scissors, front knee first, the chest leads"""
    g = AGES[who]; big = g["big"]; hz = .97; p, t, k, H = _float(who, ph, hz); c, s = math.cos(t), math.sin(t); w = c * (1.12 - .12 * c * c); a = c * c; hz += .055 * math.cos(2 * t) * big; q = P(hips=(.012 * s, .02 * math.cos(2 * t), H(hz)), tilt=(5, 3 * s, 9 * w * big), spine=(-15 - 5 * a, -4 * s, -15 * w * big), look=(3 * s, -4 + 3 * a, 7 * w), shrug=(9, 9))
    for sd, S in ((1, "R"), (-1, "L")):
        f = w * sd; m = (.5 - .5 * s * sd) ** 2.2; ang = (58 * f + 6 * (a - .5)) * big + 20 * m * big; _leg(q, S, sd, hz, ang, .05 + (.38 * m * g["knee"] + .10 * (.5 - .5 * f) ** 2 + .06 * (1 - a)), .015, 5 + 4 * a, 40 - 10 * m)
        e = 98 + (15 * math.sin(t + (0 if sd > 0 else 2.3)) + 6 * a) * g["up"]; _arm(q, S, sd, e, 8 - 17 * w * sd, math.cos(t + (0 if sd > 0 else 2.3)) * .8)
    return q


def dance(who, ph):
    """from one foot to the other, the free knee swings up and out; a wave runs from hand to hand"""
    g = AGES[who]; big = g["big"]; hz = .93; p, t, k, H = _float(who, ph, hz); s, c = math.sin(t), math.cos(t); hz += .035 * s * s - .02; q = P(hips=(.055 * s, 0, H(hz)), tilt=(2, -7 * s * big, 8 * c), spine=(-13 - 3 * s * s, 13 * s * big, -11 * c), look=(-5 * s, -3 + 2 * s * s, 8 * c), shrug=(8 + 5 * s, 8 - 5 * s))
    for sd, S in ((1, "R"), (-1, "L")):
        m = (.5 - .5 * s * sd) ** 2.4 * (.75 + .25 * big); _leg(q, S, sd, hz, 34 * m, .02 + .40 * m * g["knee"], .01, 4 + 30 * m, 30 + 12 * m, .30 + 1.0 * m)
        e = 101 + 27 * s * sd * g["up"]; _arm(q, S, sd, e, 10 + 7 * c * sd, c * sd * .95)
    return q


def reach(who, ph):
    """one arm high, the other wide, the leg behind lifted in a bow; then over to the other side"""
    g = AGES[who]; big = g["big"]; hz = .95; p, t, k, H = _float(who, ph, hz); c, s = math.cos(t), math.sin(t); w = c * (1.15 - .15 * c * c); a = c * c; hz += .03 * math.cos(2 * t); q = P(hips=(-.03 * w, 0, H(hz)), tilt=(9 * a * big, 6 * w, 10 * w), spine=(-20 * a - 8, -12 * w * big, -17 * w), look=(5 * w, -1, -9 * w), shrug=(10 + 11 * w, 10 - 11 * w))
    for sd, S in ((1, "R"), (-1, "L")):
        b = (.5 - .5 * w * sd) ** 2.2; m = (.5 + .5 * s * sd) ** 3; _leg(q, S, sd, hz, -58 * b * big + 26 * m * big + 5, .02 + .26 * b + .24 * m * g["knee"], .012, 5 + 12 * b, 32 + 14 * b, .30 + .5 * b)
        e = (112 + 43 * w * sd) if g["up"] == 1 else (106 + 34 * w * sd); _arm(q, S, sd, e, 13 - 16 * b, s * sd * .9)
    return q


KIND = dict(jump=jump, wave=wave, open=open_, lift=lift, hang=hang, held=held); KIND_US = dict(jump=leap, open=dance, wave=reach)


HIGH = {("rosa", "jump"): 10, ("mila", "wave"): 11}          # who only stands in worlds 5 and 7, where we fly well above them, looks up further (degrees)


def pose(who, kind, ph):
    q = (KIND_US if who in US else KIND)[kind](who, ph % 1.); up = HIGH.get((who, kind))
    if up:
        a, b, c = q["look"]; q["look"] = (a, b + up, c)
    return q


def hands(who, kind, n=16):
    """middle of the palm and tips of the middle fingers, right then left, for every phase: (n, 4, 3), in the space of the finished object (1.66 tall)"""
    p = person(who); s = 1.66 / p.H; out = np.empty((n, 4, 3))
    for i in range(n):
        W = bones(who, kind, i / n)
        for j, S in enumerate("RL"):
            a, f = p.J["hand" + S], p.J["f2c" + S]; out[i, j] = (W[IX["hand" + S]] @ np.r_[a * .45 + p.J["f2a" + S] * .55, 1])[:3] * s; b = f + (f - p.J["f2b" + S]) * .9; out[i, j + 2] = (W[IX["f2c" + S]] @ np.r_[b, 1])[:3] * s
    return out


def bones(who, kind, ph):
    W = matrices(solve(person(who), pose(who, kind, ph))); return W
