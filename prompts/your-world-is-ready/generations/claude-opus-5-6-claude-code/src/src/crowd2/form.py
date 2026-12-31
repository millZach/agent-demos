"""Bodies under the clothes of the new crowd. The size of everybody comes from real people: ANSUR II (2012, 4082 men, 1986 women, public file of Penn State),
regression of every measure on height, body mass index and age. The form is a list of elliptic capsules on the bones of people.body.skeleton(p).
    form.body(p, ease=0)      -> people.body.Prims (what the cloth runs against)
    form.mesh(p, h=.012)      -> V, Q, W (only where skin is seen, or to look at)
    form.measures(p)          -> what the tape should read, cm;   form.tape(p) -> what it reads on the finished form
    ./W -p -m 1 -t 2 src/crowd2/form.py              prints the table for everybody in cast2
"""
import functools
import json
import math
import os
import sys

sys.path.insert(0, "/root/worlds/src")
import numpy as np

from people import body as B0
from people.mocap import J, JN, PARENT

# cm = a + b * height (cm) + c * BMI + d * age;  last number: how much real people differ from that (standard deviation)      (men), (women)
ANSUR = {
    "acromialheight": ((-16.7571, 0.893, 0.11, 0.0318, 1.51), (-11.397, 0.8771, 0.0688, 0.011, 1.34)),
    "biacromialbreadth": ((10.6317, 0.1482, 0.1907, -0.0124, 1.44), (8.4757, 0.1583, 0.1083, -0.0167, 1.46)),
    "bideltoidbreadth": ((6.552, 0.1476, 0.6716, -0.0005, 1.48), (5.4608, 0.1411, 0.6585, -0.007, 1.4)),
    "neckcircumference": ((12.4809, 0.0732, 0.4911, 0.0276, 1.46), (10.156, 0.0766, 0.3834, 0.0197, 1.2)),
    "neckcircumferencebase": ((12.3076, 0.1036, 0.4474, 0.019, 1.62), (9.4646, 0.1157, 0.338, 0.0067, 1.34)),
    "chestcircumference": ((-4.6545, 0.3149, 1.8789, 0.1063, 3.06), (-1.6626, 0.2773, 1.8676, 0.1235, 4.11)),
    "waistcircumference": ((-36.6946, 0.3389, 2.3633, 0.1927, 4.06), (-23.7034, 0.2855, 2.3558, 0.1118, 4.73)),
    "waistbreadth": ((-10.0763, 0.1257, 0.7214, 0.0223, 1.57), (-8.8274, 0.1193, 0.7282, 0.0284, 1.8)),
    "waistdepth": ((-11.9497, 0.0798, 0.6964, 0.0806, 1.5), (-7.1281, 0.0539, 0.7282, 0.0376, 1.63)),
    "buttockcircumference": ((-9.6585, 0.377, 1.6964, -0.0519, 2.56), (-8.855, 0.3939, 1.8316, 0.0046, 2.9)),
    "hipbreadth": ((-1.4913, 0.1345, 0.4592, -0.0087, 1.27), (-2.5666, 0.1443, 0.5589, 0.0071, 1.48)),
    "buttockdepth": ((-5.95, 0.0822, 0.575, 0.0059, 1.1), (-4.051, 0.074, 0.5883, 0.0101, 1.13)),
    "thighcircumference": ((-9.4621, 0.2146, 1.3375, -0.0911, 2.12), (-11.312, 0.2348, 1.3869, -0.023, 2.25)),
    "lowerthighcircumference": ((-1.1771, 0.1383, 0.6751, -0.0292, 1.46), (-4.52, 0.1538, 0.8005, -0.0301, 1.89)),
    "calfcircumference": ((3.3304, 0.114, 0.6057, -0.0299, 1.58), (0.7832, 0.1347, 0.6203, -0.0415, 1.66)),
    "anklecircumference": ((3.4659, 0.0779, 0.2498, -0.0376, 0.95), (3.8944, 0.0792, 0.2342, -0.0413, 1.13)),
    "bicepscircumferenceflexed": ((-0.3148, 0.0958, 0.706, -0.0082, 1.88), (-4.6898, 0.0965, 0.745, 0.0187, 1.38)),
    "forearmcircumferenceflexed": ((2.6946, 0.0962, 0.4071, 0.0049, 1.29), (1.5967, 0.0913, 0.3999, -0.009, 1.05)),
    "wristcircumference": ((2.8663, 0.0639, 0.1218, 0.0043, 0.6), (2.4672, 0.0629, 0.1164, -0.007, 0.53)),
    "shoulderlength": ((4.0563, 0.0626, 0.0042, -0.0065, 0.96), (2.9842, 0.0629, 0.0168, -0.0039, 0.94)),
    "shoulderelbowlength": ((-1.8763, 0.2171, -0.0085, 0.0119, 1.04), (-2.8475, 0.2199, 0.0136, 0.0041, 0.98)),
    "radialestylionlength": ((-1.5668, 0.1607, 0.0061, -0.0013, 1.08), (-3.0017, 0.1623, 0.0345, -0.0061, 1.1)),
    "crotchheight": ((-14.197, 0.5821, -0.1175, -0.0063, 2.34), (-15.7936, 0.5929, -0.0737, -0.0226, 2.33)),
    "waistheightomphalion": ((-10.5554, 0.6909, -0.1538, -0.029, 2.05), (-13.4995, 0.713, -0.1492, -0.0275, 1.99)),
    "trochanterionheight": ((-15.5781, 0.6104, -0.089, 0.0313, 2.56), (-13.2312, 0.5965, 0.0135, 0.01, 2.29)),
    "cervicaleheight": ((-10.3281, 0.9086, 0.0705, 0.0176, 1.06), (-9.4634, 0.912, 0.0174, 0.0023, 1.05)),
    "suprasternaleheight": ((-13.5329, 0.8771, 0.1011, 0.0185, 1.07), (-11.2931, 0.8713, 0.0884, 0.004, 1.05)),
    "axillaheight": ((-14.3353, 0.8416, -0.0365, 0.0151, 1.46), (-12.1822, 0.8421, -0.0358, -0.0046, 1.4)),
    "chestheight": ((-9.0847, 0.7873, 0.0156, -0.0167, 1.81), (-8.5211, 0.7949, -0.0947, -0.0465, 2.16)),
    "tenthribheight": ((-16.5565, 0.7236, 0.0536, 0.002, 2.02), (-14.1449, 0.7304, 0.0329, -0.0005, 1.72)),
    "iliocristaleheight": ((-14.2438, 0.6907, -0.0647, 0.03, 2.14), (-16.3478, 0.7078, 0.0169, 0.0077, 2.0)),
    "interscyei": ((11.4084, 0.0942, 0.5283, 0.0166, 2.69), (8.2886, 0.1009, 0.4793, 0.0134, 2.33)),
    "waistbacklength": ((1.5696, 0.2169, 0.2436, 0.0452, 2.04), (2.7238, 0.1992, 0.2424, 0.0413, 2.05)),
    "shouldercircumference": ((22.0099, 0.3577, 1.2242, -0.0285, 3.24), (17.4348, 0.3674, 1.0561, -0.0473, 2.92)),
    "buttockheight": ((-15.9353, 0.602, -0.0669, 0.0282, 2.8), (-15.7665, 0.5964, 0.0644, 0.0132, 2.46)),
    "kneeheightmidpatella": ((-11.2323, 0.3421, -0.008, 0.0073, 1.55), (-11.1346, 0.3409, 0.0162, 0.004, 1.39)),
    "tibialheight": ((-11.8554, 0.3347, -0.0174, 0.0127, 1.35), (-10.5652, 0.3322, 0.0097, 0.0001, 1.31)),
    "footlength": ((1.6064, 0.1371, 0.0579, -0.0056, 0.88), (0.5779, 0.138, 0.0654, -0.0032, 0.83)),
    "footbreadthhorizontal": ((2.8045, 0.0342, 0.0553, -0.0053, 0.41), (3.2828, 0.0292, 0.0501, -0.0017, 0.4)),
    "chestdepth": ((-5.2546, 0.0842, 0.5347, 0.0349, 1.2), (-4.6216, 0.0795, 0.6077, 0.0319, 1.49)),
}


def kid(p):
    return float(np.clip((1.5 - p["H"]) / .5, 0, 1))


def bmi(p):
    """w: -1 thin, 0 usual, 1 heavy, 2 very heavy"""
    w, s = p["w"], p["sex"]
    return p.get("bmi") or (24.2 + 5.2 * w) * (1 - s) + (21.5 + 5.0 * w) * s


def measures(p):
    """what a tape reads on real people of this height, weight and age (cm)"""
    s, H, a = p["sex"], p["H"] * 100, min(p["age"], 58)
    k = kid(p)
    if k:                                                    # a child: proportions of a slim adult on its own height, a little rounder in the middle
        H, a = H, 20
    m = {}
    for n, (x, y) in ANSUR.items():
        v = [c[0] + c[1] * H + c[2] * bmi(p) + c[3] * a for c in (x, y)]
        m[n] = v[0] * (1 - s) + v[1] * s
    return m


def _hull(P):
    P = P[np.lexsort(P.T[::-1])]
    def half(Q):
        o = []
        for q in Q:
            while len(o) > 1 and (o[-1][0] - o[-2][0]) * (q[1] - o[-2][1]) - (o[-1][1] - o[-2][1]) * (q[0] - o[-2][0]) <= 0:
                o.pop()
            o.append(q)
        return o[:-1]
    o = np.array(half(P) + half(P[::-1]))
    return float(np.linalg.norm(o - np.roll(o, 1, 0), axis=1).sum())


def ring(f, c, u, v, r=.42, n=96):
    """outline of f = 0 round c in the plane u, v"""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    d = np.cos(a)[:, None] * u + np.sin(a)[:, None] * v
    t = np.linspace(.004, r, 90)
    F = f((c + d[:, None] * t[None, :, None]).reshape(-1, 3)).reshape(n, -1)
    out = F > 0
    k = np.where(out.any(1), out.argmax(1), 89)
    k = np.maximum(k, 1)
    i = np.arange(n)
    a_, b_ = F[i, k - 1], F[i, k]
    w = np.clip(a_ / np.where(np.abs(a_ - b_) < 1e-9, 1e-9, a_ - b_), 0, 1)
    return c + d * (t[k - 1] + (t[k] - t[k - 1]) * w)[:, None]


# trunk: height (part of the body height), half breadth, back, front (m at 1.81 / 1.68 m), how square, girth that is reached (name or cm)
MAN = [(.552, .168, -.118, .110, .32, None), (.607, .162, -.092, .138, .30, "waistcircumference"), (.640, .158, -.092, .133, .30, .985),
       (.690, .165, -.112, .124, .32, .94), (.733, .175, -.126, .118, .34, "chestcircumference"), (.762, .172, -.129, .106, .34, None), (.788, .158, -.121, .078, .36, None), (.812, .122, -.104, .044, .40, None), (.836, .078, -.082, .030, .30, None)]
WOMAN = [(.558, .158, -.110, .090, .32, None), (.611, .135, -.081, .101, .28, "waistcircumference"), (.642, .124, -.079, .091, .28, .915),
         (.690, .131, -.098, .084, .30, .865), (.726, .137, -.111, .080, .32, "chestcircumference"), (.765, .136, -.112, .062, .34, None), (.790, .124, -.104, .042, .36, None), (.812, .098, -.090, .026, .40, None), (.836, .062, -.072, .020, .30, None)]


SEAT = (.508, .514)                                          # height of the widest place of the seat


@functools.lru_cache(maxsize=64)
def _fit(key):
    p = json.loads(key)
    S, H, s, m, k = B0.skeleton(p), p["H"], p["sex"], measures(p), kid(p)
    T = np.array([r[:5] for r in MAN]) * (1 - s) + np.array([r[:5] for r in WOMAN]) * s
    scale = H / (1.81 * (1 - s) + 1.68 * s)
    T[:, 1:4] *= scale
    goal = []
    for i, r in enumerate(MAN if s < .5 else WOMAN):
        g = r[5]
        if isinstance(g, str):
            goal.append(m[g])
        elif g is None:
            goal.append(None)
        else:
            goal.append(g * m["buttockcircumference" if r[0] < .57 else "waistcircumference" if r[0] < .66 else "chestcircumference"])
    if s > .5:
        goal[2] = .915 * m["waistcircumference"]
    if k:                                                    # a child has no waist yet
        goal[1] = goal[2] = max(goal[1], .94 * goal[4])
    ref = _ref(round(s))
    fat = np.ones(len(T))
    for i in range(len(T)):                                  # stations without a number of their own go with their neighbours
        if goal[i] is None:
            fat[i] = (m["buttockcircumference"] / ref["buttockcircumference"] if T[i, 0] < .6 else m["chestcircumference"] / ref["chestcircumference"]) / scale
    if p.get("round"):                                       # old: round back
        T[:, 2:4] += -p["round"] * np.exp(-((T[:, 0] - .765) / .06) ** 2)[:, None]
    kk = np.r_[np.ones(len(T)) * fat, 1.0]                    # the last one: seat and hips
    seat = SEAT[round(s)] * H
    for it in range(8):
        P = _build(p, S, T, kk, m)
        g = B0.fld(B0.Prims([r for r in P.rows if r[8] in (0, 3, 4)]), 0)
        kk[-1] *= (m["buttockcircumference"] / 100 / _hull(ring(g, np.array([0, -.010, seat]), np.array([1., 0, 0]), np.array([0, 1., 0]))[:, :2])) ** 1.1
        f = B0.fld(B0.Prims([r for r in P.rows if r[8] == 0]), 0)
        for i, g in enumerate(goal):
            if g:
                c = np.array([0, (T[i, 2] + T[i, 3]) / 2, T[i, 0] * H])
                kk[i] *= (g / 100 / _hull(ring(f, c, np.array([1., 0, 0]), np.array([0, 1., 0]))[:, :2])) ** .9
    return T, kk


def _ref(s):
    return measures(dict(H=(1.81, 1.68)[s], sex=float(s), w=(.15, -.10)[s], age=(45, 28)[s]))


def _build(p, S, T, kk, m, ease=0.0):
    H, s, k = p["H"], p["sex"], kid(p)
    e = ease if isinstance(ease, dict) else dict(torso=ease, legs=ease, arms=ease)
    P = B0.Prims()
    z = T[:, 0] * H
    ks, kk = kk[-1], kk[:-1]
    A, C, D = T[:, 1] * kk, (T[:, 2] + T[:, 3]) / 2, (T[:, 3] - T[:, 2]) / 2 * kk
    C = C + (D - (T[:, 3] - T[:, 2]) / 2) * np.interp(T[:, 0], [.5, .56, .61, .68, .74, .8], [-.3, .1, .75, .45, .1, 0])      # who gets heavier grows to the front at the belly, to the back at the seat
    sq = T[:, 4]
    et = np.interp(T[:, 0], *e["torso"]) if isinstance(e["torso"], tuple) else np.full(len(z), float(e["torso"]))
    for i in range(len(z) - 1):
        h = (T[i, 0] + T[i + 1, 0]) / 2
        b = "Hips" if h < .58 else "LowerBack" if h < .62 else "Spine" if h < .69 else "Spine1"
        for q in (-1, 1):
            a, c = np.array([q * sq[i] * A[i], C[i], z[i]]), np.array([q * sq[i + 1] * A[i + 1], C[i + 1], z[i + 1]])
            P.add(b, a, c, (A[i] * (1 - sq[i]) + et[i], D[i] + et[i]), (A[i + 1] * (1 - sq[i + 1]) + et[i + 1], D[i + 1] + et[i + 1]), g=0)
    ch = kk[4]
    et_ = float(np.interp(.8, T[:, 0], et))
    if s > .5 and not k:                                     # breasts
        for q in (-1, 1):
            r = .050 * H / 1.68 * (m["chestcircumference"] / 87.0) ** 1.4
            P.add("Spine1", (q * .080 * ch, .047 * ch, .724 * H), (q * .070 * ch, .022 * ch, .758 * H), (r + .004 + et_, r + et_), (r * .70 + et_, r * .55 + et_), g=0)
    zs = (.503 + .006 * s) * H                               # seat
    eh = float(et[0])
    yb = (-.130 * (1 - s) - .124 * s) * H / (1.81 * (1 - s) + 1.68 * s)
    for q in (-1, 1):
        r = (.080 * (1 - s) + .078 * s) * H / 1.76 * ks
        P.add("Hips", (q * (.076 + .002 * s) * H / 1.76 * ks, yb * ks ** 1.6 + r, zs - .006), (q * .070 * H / 1.76 * ks, yb * ks ** 1.4 + r + .010, zs + .062 * H / 1.76), (r + eh, r + eh), (r * .98 + eh, r + eh), g=0)
    # shoulder girdle: collar bone, trapezius, the bone at the end (acromion) and the muscle over the joint
    bi, zac = m["biacromialbreadth"] / 200, S[J["LeftArm"]][2] + .0125 * H
    if k:
        bi = abs(S[J["LeftArm"]][0]) * 1.10
    nk = m["neckcircumference"] / 200 / math.pi * .965 * (1 - .1 * k)
    y0 = S[J["LeftArm"]][1]
    for q, n in ((-1, "Left"), (1, "Right")):
        a = S[J[n + "Arm"]]
        top = zac - .016
        P.add("Spine1", (q * .030, y0 + .004, .8305 * H), (q * (bi - .018), y0 - .002, top), (.024 * H / 1.8 + et_, .026 * H / 1.8 + et_), (.017 + et_, .017 + et_), u=(0, 1, 0), g=0)                    # collar bone
        P.add("Spine1", (q * nk * .55, y0 - .012, .852 * H), (q * (bi * .55), y0 - .016, .8325 * H), (.030 * H / 1.8 + et_, .026 * H / 1.8 + et_), (.026 * H / 1.8 + et_, .020 * H / 1.8 + et_), u=(0, 1, 0), g=0)     # trapezius
        P.add("Spine1", (q * (bi * .55), y0 - .016, .8325 * H), (q * (bi - .022), y0 - .014, top), (.026 * H / 1.8 + et_, .020 * H / 1.8 + et_), (.020 + et_, .017 + et_), u=(0, 1, 0), g=0)
        P.add("Spine1", (q * .070 * ch, T[5, 2] * .60, .800 * H), (q * .085 * ch, T[4, 2] * .66, .735 * H), (.045 + et_, .052 * ch + et_), (.045 + et_, .046 * ch + et_), g=0)                                          # shoulder blade
    # arms
    ea = np.interp([0, .5, 1, 1.25, 2], *e["arms"]) if isinstance(e["arms"], tuple) else np.full(5, float(e["arms"]))
    up, fo, wr = m["bicepscircumferenceflexed"] * .925 / 200 / math.pi, m["forearmcircumferenceflexed"] * .955 / 200 / math.pi, m["wristcircumference"] / 200 / math.pi
    el = np.interp([1, .8, .45, .12, 0, -.3, -.7, -1], *e["legs"]) if isinstance(e["legs"], tuple) else np.full(8, float(e["legs"]))
    th, lt, ca, an = [m[n + "circumference"] / 200 / math.pi for n in ("thigh", "lowerthigh", "calf", "ankle")]
    kn = lt * .955
    for q, n, ga, gl in ((-1, "Left", 1, 3), (1, "Right", 2, 4)):
        a, b, h = S[J[n + "Arm"]], S[J[n + "ForeArm"]], S[J[n + "Hand"]]
        d = (b - a) / np.linalg.norm(b - a)
        out = np.array([q * math.sin(B0.ARM), 0, math.cos(B0.ARM)])          # away from the trunk, across the arm
        de = m["bideltoidbreadth"] / 200                                     # half breadth over the muscles with hanging arms
        rd = np.clip(de - abs(a[0]), .035, .085)
        P.add(n + "Arm", a + d * .012, a + d * .085 * H / 1.8, (rd * .96 + ea[0], rd * .90 + ea[0]), (up * 1.03 + ea[0], up * 1.06 + ea[0]), u=(0, 1, 0), g=ga)
        P.add(n + "Arm", a + d * .085 * H / 1.8, a + (b - a) * .62, (up * 1.03 + ea[0], up * 1.06 + ea[0]), (up * .96 + ea[1], up * .96 + ea[1]), u=(0, 1, 0), g=ga)
        P.add(n + "Arm", a + (b - a) * .62, b, (up * .96 + ea[1], up * .96 + ea[1]), (up * .82 + ea[2], up * .86 + ea[2]), u=(0, 1, 0), g=ga)
        c = b + (h - b) * .24
        P.add(n + "ForeArm", b, c, (up * .82 + ea[2], up * .86 + ea[2]), (fo * 1.0 + ea[3], fo * 1.0 + ea[3]), u=(0, 1, 0), g=ga)
        P.add(n + "ForeArm", c, b + (h - b) * .66, (fo + ea[3], fo + ea[3]), ((fo * .45 + wr * .62) + ea[3], (fo * .45 + wr * .50) + ea[3]), u=(0, 1, 0), g=ga)
        P.add(n + "ForeArm", b + (h - b) * .66, h, ((fo * .45 + wr * .62) + ea[3], (fo * .45 + wr * .50) + ea[3]), (wr * 1.12 + ea[4], wr * .87 + ea[4]), u=(0, 1, 0), g=ga)
        # legs
        a, b, f = S[J[n + "UpLeg"]], S[J[n + "Leg"]], S[J[n + "Foot"]]
        Y = np.array([0, 1.0, 0])
        L = lambda t: a + (b - a) * t
        K = lambda t: b + (f - b) * t
        In = np.array([-q * .0045 * H / 1.8, 0, 0])            # high up the two thighs lie against each other: narrow and deep
        w2 = (th * .915, th * 1.085)
        tx = ks ** .8
        P.add(n + "UpLeg", L(.03) + In * .4 + Y * .004, L(.24) + In + Y * .002, (th * .885 * tx + el[0], th * 1.03 + el[0]), (w2[0] * tx ** .5 + el[0], w2[1] + el[0]), g=gl)
        P.add(n + "UpLeg", L(.24) + In + Y * .002, L(.52) + Y * .008, (w2[0] * tx ** .5 + el[0], w2[1] + el[0]), (th * .47 + lt * .47 + el[1], th * .48 + lt * .49 + el[1]), g=gl)
        P.add(n + "UpLeg", L(.52) + Y * .008, L(.86) + Y * .004, (th * .47 + lt * .47 + el[1], th * .48 + lt * .49 + el[1]), (lt * .98 + el[2], lt * 1.02 + el[2]), g=gl)
        P.add(n + "UpLeg", L(.86) + Y * .004, b, (lt * .98 + el[2], lt * 1.02 + el[2]), (kn * .97 + el[4], kn * 1.02 + el[4]), g=gl)
        P.add(n + "Leg", b, K(.30) - Y * .014, (kn * .97 + el[4], kn * 1.02 + el[4]), (ca * .97 + el[5], ca * 1.02 + el[5]), g=gl)
        P.add(n + "Leg", K(.30) - Y * .014, K(.62) - Y * .010, (ca * .97 + el[5], ca * 1.02 + el[5]), (ca * .40 + an * .47 + el[6], ca * .43 + an * .50 + el[6]), g=gl)
        P.add(n + "Leg", K(.62) - Y * .010, K(.96) - Y * .004, (ca * .40 + an * .47 + el[6], ca * .43 + an * .50 + el[6]), (an * .90 + el[7], an * 1.12 + el[7]), g=gl)
    # neck
    ht = S[J["Head"]] + (0, .002 * H, .010 * H)
    P.add("Neck", S[J["Neck"]] + (0, -.004, -.010), ht, (nk * 1.02, nk * 1.06), (nk * .96, nk * 1.03), g=5)
    hs = B0.head_size(p)
    c = S[J["Head"]] + np.array([0, .008, .052]) * hs / .225
    P.add("Head", c, c + (0, 0, .01), (.074 * hs / .225, .096 * hs / .225), g=5)
    return P


def key(p):
    return json.dumps({k: float(p[k]) for k in ("H", "sex", "w", "age", "bmi", "round") if p.get(k) is not None}, sort_keys=True)


def body(p, ease=0.0, parts=None):
    """the capsules. group 0 trunk, 1 left arm, 2 right arm, 3 left leg, 4 right leg, 5 neck and head. ease in metres, or dict(torso=(heights, eases), legs=..., arms=...)"""
    T, kk = _fit(key(p))
    return _build(p, B0.skeleton(p), T, kk, measures(p), ease)


def mesh(p, h=.012, ease=0.0, k=.006, head=False):
    P = body(p, ease)
    P = P if head else B0.Prims([r for r in P.rows if JN[r[0]] != "Head"])
    H = p["H"]
    V, Q = B0.nets(B0.fld(P, k), (-.60 * H / 1.75, -.24, .03), (.60 * H / 1.75, .26, 1.02 * H), h)
    return V, Q, B0.weights(P, V)


# ------------------------------------------------------------------ how somebody stands while the clothes settle
def fromto(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), a @ b
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)


def stance(id):
    """matrices of the recording at film second 0 for one of cast2 (standing people), kept in cache/crowd2/stance_<seed>.npy"""
    from crowd2 import cast2
    from people import anim, person
    c = cast2.old_style(cast2.BY[id])
    clip, looped = person.motion(c)
    if looped:
        return None
    h = c.get("hold")
    if callable(h):
        h = h(len(clip["R"]))
    M, _ = anim.solve(c["p"], clip, looped, h, c.get("lean", 0), None, c.get("head"))
    M = M[min(240, len(M) - 1), :23].copy()
    q = M[0, :, :3] @ B0.skeleton(c["p"])[0] + M[0, :, 3]                    # over the origin
    M[:, :2, 3] -= q[:2]
    np.save(f"/root/worlds/cache/crowd2/stance_{cast2.BY[id]['p']['seed']}.npy", M)
    return M


_st = {}


def recorded(p):
    s = p.get("seed")
    if s not in _st:
        f = f"/root/worlds/cache/crowd2/stance_{s}.npy"
        _st[s] = np.load(f) if s is not None and os.path.exists(f) else None
    return _st[s]


def stand(p, t=1.0, out=13.0, fore=8.0, elbow=16.0):
    """matrices (23, 3, 4) rest pose -> the way this person stands in the recording; for the others arms hanging `out` degrees off the trunk. t = 0 rest .. 1"""
    S = B0.skeleton(p)
    Z = recorded(p)
    if Z is not None:
        from people.mocap import mix
        n = len(JN)
        def fk(T, r):
            P = np.zeros((n, 3)); P[0] = r
            for j in range(1, n):
                P[j] = P[PARENT[j]] + T[PARENT[j]] @ (S[j] - S[PARENT[j]])
            return P
        P1 = np.einsum("jab,jb->ja", Z[..., :3], S) + Z[..., 3]
        T = mix(np.repeat(np.eye(3)[None], n, 0), Z[..., :3], np.full(n, float(t))) if t < 1 else Z[..., :3]
        P = fk(T, S[0] * (1 - t) + P1[0] * t) + (P1 - fk(Z[..., :3], P1[0])) * t
        return np.concatenate([T, (P - np.einsum("jab,jb->ja", T, S))[..., None]], -1)
    T = np.repeat(np.eye(3)[None], len(JN), 0)
    for q, n in ((-1, "Left"), (1, "Right")):
        ou = np.radians(42 + (out - 42) * t)
        fo, el = np.radians(-4 * t), np.radians(elbow * t)
        d0 = np.array([q * math.cos(B0.ARM), 0, -math.sin(B0.ARM)])
        d1 = np.array([q * math.sin(ou), math.sin(fo), -math.cos(ou)])
        inn = np.radians(ou * 180 / math.pi - fore * t * .6)
        d2 = np.array([q * math.sin(inn), math.sin(el), -math.cos(inn)])
        T[J[n + "Arm"]] = fromto(d0, d1)
        T[J[n + "ForeArm"]] = T[J[n + "Hand"]] = fromto(d0, d2)
    P = np.zeros((len(JN), 3))
    P[0] = S[0]
    for j in range(1, len(JN)):
        q = PARENT[j]
        P[j] = P[q] + T[q] @ (S[j] - S[q])
    return np.concatenate([T, (P - np.einsum("jab,jb->ja", T, S))[..., None]], -1)


def pose(M, V, W):
    A = np.einsum("nj,jab->nab", W, M)
    return np.einsum("nab,nb->na", A[..., :3], V) + A[..., 3]


def unpose(M, V, W):
    A = np.einsum("nj,jab->nab", W, M)
    return np.linalg.solve(A[..., :3], (V - A[..., 3])[..., None])[..., 0]


def tape(p):
    """measures the finished form like a tailor (cm)"""
    P, S, H, m = body(p), B0.skeleton(p), p["H"], measures(p)
    X, Y, Z = np.eye(3)
    f = lambda *g: B0.fld(B0.Prims([r for r in P.rows if r[8] in g]), 0)
    tr = f(0)
    r = {}
    T, _ = _fit(key(p))
    at = lambda i: np.array([0, (T[i, 2] + T[i, 3]) / 2, T[i, 0] * H])
    for n, i in (("chestcircumference", 4), ("waistcircumference", 1), ("natural waist", 2), ("buttockcircumference", -1)):
        g = ring(tr, at(i), X, Y) if i > 0 else ring(f(0, 3, 4), np.array([0, -.010, SEAT[round(p["sex"])] * H]), X, Y)
        r[n] = _hull(g[:, :2]) * 100
        if n[:4] in ("wais", "butt"):
            r[{"wais": "waist", "butt": "hip"}[n[:4]] + "breadth"] = np.ptp(g[:, 0]) * 100
            r[{"wais": "waist", "butt": "buttock"}[n[:4]] + "depth"] = np.ptp(g[:, 1]) * 100
    nb = S[J["Neck"]] * .45 + S[J["Head"]] * .55
    r["neckcircumference"] = _hull(ring(f(5), nb, X, Y, .12)[:, :2]) * 100
    def limb(g, a, b, t):
        d = (b - a) / np.linalg.norm(b - a)
        v = np.cross(d, X if abs(d[0]) < .8 else Z); v /= np.linalg.norm(v)
        u = np.cross(v, d)
        o = ring(f(g), a + (b - a) * t, u, v, .16) - a
        return _hull(np.stack([o @ u, o @ v], 1)) * 100
    a, k, h = [S[J["Right" + n]] for n in ("Arm", "ForeArm", "Hand")]
    r["upper arm (relaxed)"], r["forearm"], r["wristcircumference"] = limb(2, a, k, .5), limb(2, k, h, .24), limb(2, k, h, .97)
    a, k, h = [S[J["Right" + n]] for n in ("UpLeg", "Leg", "Foot")]
    r["thighcircumference"], r["lowerthighcircumference"], r["calfcircumference"], r["anklecircumference"] = limb(4, a, k, .24), limb(4, a, k, .86), limb(4, k, h, .30), limb(4, k, h, .94)
    M = stand({k: v for k, v in p.items() if k != "seed"}, 1, out=6)
    Pp = [B0.Prims([]).add(q[0], M[q[0], :, :3] @ q[1] + M[q[0], :, 3], M[q[0], :, :3] @ q[2] + M[q[0], :, 3], q[4:6], q[6:8], u=M[q[0], :, :3] @ q[3], g=q[8]).rows[0] for q in P.rows]
    arm = B0.fld(B0.Prims([q for q in Pp if q[8] in (0, 1, 2)]), 0)
    xs = np.arange(.10, .36, .001)
    zz = np.arange(.70, .85, .004) * H
    G = np.stack(np.meshgrid(xs, np.linspace(-.08, .06, 15), zz, indexing="ij"), -1).reshape(-1, 3)
    r["bideltoidbreadth"] = 200 * G[arm(G) < 0][:, 0].max()
    gz = np.arange(.78, .88, .001) * H
    bi = m["biacromialbreadth"] / 200
    top = arm(np.stack([np.full(len(gz), bi - .004), np.full(len(gz), S[J["RightArm"]][1]), gz], 1))
    r["acromialheight"] = gz[top < 0].max() * 100
    c7 = arm(np.stack([np.full(len(gz), .070), np.full(len(gz), S[J["RightArm"]][1] - .01), gz], 1))
    r["shoulder slope (deg)"] = math.degrees(math.atan2(gz[c7 < 0].max() - r["acromialheight"] / 100, bi - .074))
    r["biacromialbreadth"] = 200 * bi
    r["shoulder joint to wrist"] = 100 * (np.linalg.norm(S[J["RightForeArm"]] - S[J["RightArm"]]) + np.linalg.norm(S[J["RightHand"]] - S[J["RightForeArm"]]))
    r["kneeheightmidpatella"] = 100 * S[J["RightLeg"]][2]
    gy = np.arange(.40, .53, .001) * H
    leg = f(0)(np.stack([0 * gy, 0 * gy + .005, gy], 1))
    r["crotchheight"] = 100 * gy[leg < 0].min() if (leg < 0).any() else 0
    return r


def table(ps, names):
    rows = {}
    for p in ps:
        m, t = measures(p), tape(p)
        m = dict(m, **{"natural waist": np.nan, "upper arm (relaxed)": m["bicepscircumferenceflexed"] * .925, "forearm": m["forearmcircumferenceflexed"] * .955, "shoulder slope (deg)": 21.0,
                       "shoulder joint to wrist": m["shoulderelbowlength"] + m["radialestylionlength"] - 5.0})
        for k, v in t.items():
            rows.setdefault(k, []).append((m.get(k, np.nan), v, (ANSUR[k][int(p["sex"] > .5)][4] if k in ANSUR else np.nan)))
    print(f"{'cm':28s}" + "".join(f"| {n:^26s} " for n in names))
    print(f"{'':28s}" + "| real   form   diff  (sd)  " * len(names))
    for k, r in rows.items():
        print(f"{k:28s}" + "".join(f"| {a:5.1f}  {b:5.1f}  {b - a:+5.1f}  ({s:3.1f}) " for a, b, s in r))


if __name__ == "__main__":
    from crowd2 import cast2
    C = cast2.CAST
    a = sys.argv[1:]
    ids = [i for i in a if i in C] or ["n01", "n02"]
    table([C[i] for i in ids], [f"{i} {C[i]['H'] * 100:.0f} cm bmi {bmi(C[i]):.1f} age {C[i]['age']}" for i in ids])
    for i in ids:
        V, Q, W = mesh(C[i], .012)
        print(i, "mesh", len(V), "points,", len(body(C[i]).rows), "capsules")
        np.savez(f"/root/worlds/cache/crowd2/form_{i}.npz", V=V, Q=Q, W=W)
