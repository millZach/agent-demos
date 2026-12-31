"""Heads with necks for the crowd: who they are (WHO: measures per person), and head_mesh(p) for people/person.py. Works in Blender and in plain Python (only numpy).
headform.py builds them once from distance fields -> cache/crowd2/head_<id>_<face>_<lid>.npz; here they are loaded, coloured, given eyes that look somewhere, lashes and weights.
  p["head"] = "m01".., p["face"] = calm | smile | word (talk) | up, p["gaze"] = direction (x right, y ahead, z up) or a word: ahead, phone, friend, sign"""
import math, os
import numpy as np
from people import body
from people.mocap import J, JN
DIR = "/root/worlds/cache/crowd2"; EX, EYE = 31.0, 12.0
FACES, LIDS = ("calm", "smile", "word", "up"), ("mid", "down", "high")
GAZE = dict(ahead=(0, 1, 0), phone=(0, 1, -.50), friend=(.35, 1, 0), sign=(0, 1, .30))

# measures that go straight into the field, in this order
FIELD = ["neck", "larynx", "subm", "earX", "ear", "templeD", "hollow", "angle", "brow", "fold", "mario", "lines", "glab", "noseL", "noseW", "noseB", "hump", "droop", "tip", "chin", "chinD2", "deep", "tilt", "ou", "ol", "lidf", "lidd", "hood", "bag", "corn", "crow", "bridge", "rootB", "foldX"]
# the usual adult; "man" and "woman" lie on top, then the person. mm where nothing else is said; earX, foldX are worked out
USUAL = dict(neck=.79, larynx=0., subm=0., earX=0., ear=1.0, templeD=3.0, hollow=1.6, angle=1.4, brow=1.3, fold=.7, mario=.0, lines=.0, glab=.0, noseL=0., noseW=1.0, noseB=0., hump=0., droop=0., tip=1.0, chin=1.4, chinD2=1.3, deep=0., tilt=.45, ou=4.7, ol=4.5, lidf=3.4, lidd=.9, hood=.4, bag=.2, corn=.8, crow=0., bridge=1.0, rootB=0., foldX=0.,
             jawW=0., chinW=0., taper=0., gonion=0., chinF=0., chinD=0., malar=0., zygo=1.5, fat=0., jowl=0., temple=0., slope=0., frontal=0., vault=0., occ=0., mid=0., lower=0., prog=0., lipU=1.0, lipL=1.0, mouthW=1.0, corner=0., jaw0=0., wide=1.0, long=1.0, size=1.0,
             brows=1.0, browUp=0., browX=1.0, hairZ=0., recede=0., iris=(.055, .030, .014), melanin=.2, blood=1.0, freckles=0., stubble=0., lash=1.0)
MAN = dict(neck=.94, larynx=4.5, ear=1.07, brow=2.3, noseL=2.0, noseW=1.10, noseB=1.2, tip=1.08, chin=1.9, lipU=.80, lipL=.86, mouthW=1.06, jawW=.005, chinW=.13, gonion=1.2, chinF=2.0, chinD=3.0, slope=4.5, malar=.6, ou=4.1, ol=4.3, lidf=2.7, hood=.7, brows=1.35, browUp=-1.6, wide=1.035, lash=.45, hairZ=1.0)
WOMAN = dict(zygo=2.6, malar=.9, wide=1.02)
WHO = dict(
    # ten men
    m01=dict(sex=0, age=45, melanin=.24, hump=1.3, noseL=2.6, droop=.8, fold=1.65, mario=.95, bag=1.15, hood=1.3, lines=.50, glab=.5, crow=.60, jowl=1.8, subm=2.6, temple=1.6, brows=1.5, recede=.35, stubble=.55, iris=(.045, .026, .013), mid=1.5, lower=1.0, wide=1.03, templeD=3.6),
    m02=dict(hairZ=-1.0, sex=0, age=27, melanin=.86, noseW=1.34, noseB=-2.0, noseL=.5, bridge=1.25, rootB=-1.5, tip=1.18, prog=3.6, lipU=1.28, lipL=1.25, mouthW=1.12, fold=.6, bag=.1, brow=1.7, malar=1.6, slope=2.5, hump=-.5, iris=(.022, .012, .007), wide=1.03, chinF=.5),
    m03=dict(sex=0, age=68, melanin=.15, neck=.99, noseL=4.5, droop=2.8, tip=1.22, noseW=1.16, fold=2.1, mario=1.7, bag=1.7, hood=2.1, lines=.8, glab=.8, crow=.7, jowl=6.5, fat=2.5, subm=7., ear=1.20, lipU=.62, lipL=.70, temple=2.0, recede=.9, brows=1.2, iris=(.16, .20, .24), ou=3.6, corner=-1.4),
    m04=dict(sex=0, age=36, melanin=.36, noseW=1.18, fat=2.6, jawW=.075, subm=3.5, neck=0.97, brows=1.75, browUp=-2.2, hood=.9, stubble=.8, lipL=1.02, fold=1.0, bag=.5, malar=1.2, iris=(.030, .017, .009), wide=1.055),
    m05=dict(sex=0, age=35, melanin=.13, noseB=2.6, hump=.6, noseL=3.6, noseW=.98, jawW=.02, taper=.05, chinF=4.0, chinD=4.5, malar=1.8, hollow=2.6, deep=1.6, brow=2.9, fold=.9, bag=.35, iris=(.13, .19, .22), wide=1.045, long=1.03, stubble=.6),
    m06=dict(hairZ=2.0, sex=0, age=41, melanin=.60, noseW=1.24, noseB=-.6, bridge=1.15, tip=1.12, prog=2.0, lipU=1.10, lipL=1.12, malar=1.5, jawW=.06, gonion=5.0, chinD=4.0, fold=1.05, bag=.45, slope=5.0, iris=(.025, .014, .008), vault=2.0, wide=1.04),
    m07=dict(hairZ=-0.5, sex=0, age=22, melanin=.90, noseW=1.26, noseB=-1.4, bridge=1.18, prog=3.0, lipU=1.22, lipL=1.18, malar=1.0, hollow=2.4, taper=.03, jawW=.01, neck=.86, fold=.4, bag=.05, hood=.3, ou=4.7, iris=(.022, .012, .007), long=1.02, wide=1.03),
    m08=dict(sex=0, age=54, melanin=.40, noseL=3.6, hump=2.0, noseW=1.18, fat=3.8, jowl=4.2, subm=6.5, neck=.97, bag=1.5, fold=1.6, mario=1.0, hood=1.5, lines=.6, recede=1.0, brows=1.7, brow=2.6, iris=(.035, .020, .010), wide=1.045, stubble=.6),
    m09=dict(sex=0, age=48, melanin=.17, fat=4.2, jowl=4.5, subm=8.0, neck=.94, jawW=.085, noseW=1.14, tip=1.2, bag=1.1, fold=1.3, hood=1.2, blood=1.35, stubble=1.0, iris=(.10, .13, .12), wide=1.045, size=1.008),
    m10=dict(hairZ=-1.5, sex=0, age=31, melanin=.28, noseB=-2.4, bridge=1.22, rootB=-2.2, noseW=1.12, noseL=0., tip=1.05, malar=3.0, zygo=3.6, brow=1.1, hood=2.1, lidf=1.7, tilt=.85, ou=3.5, ol=3.9, corn=.1, fold=.6, bag=.35, fat=1.6, chinF=.5, brows=1.35, browUp=0., slope=2.5, iris=(.022, .012, .007), wide=1.045, stubble=.35, lash=.3),
    # eight women
    w01=dict(sex=1, age=28, melanin=.13, noseL=.6, noseW=.98, droop=-1.2, malar=1.4, fat=.6, lipU=.90, lipL=.92, chinW=-.05, taper=.03, ou=5.1, tilt=.6, brows=1.1, iris=(.060, .034, .016), wide=1.03),
    w02=dict(hairZ=-2.5, sex=1, age=38, melanin=.30, noseL=1.6, hump=.9, noseW=1.05, malar=1.8, zygo=2.6, fold=.95, bag=.5, hood=.8, lipL=1.05, jawW=.02, brows=1.35, iris=(.035, .019, .010), long=1.02, wide=1.05),
    w03=dict(hairZ=1.5, sex=1, age=57, melanin=.48, noseW=1.26, noseB=-1.4, bridge=1.15, tip=1.15, prog=1.8, lipU=1.0, lipL=1.10, fat=3.0, jowl=4.0, subm=5.0, neck=.89, bag=1.2, fold=1.5, mario=.8, hood=1.4, lines=.35, crow=.45, iris=(.025, .014, .008), wide=1.045),
    w04=dict(hairZ=3.0, sex=1, age=19, melanin=.74, noseW=1.24, noseB=-2.0, bridge=1.15, droop=-1.0, prog=2.6, lipU=1.26, lipL=1.22, malar=1.5, frontal=2.0, ou=5.3, bag=0., fold=.3, iris=(.022, .012, .007), taper=.03, neck=.77, lash=1.2, wide=1.03),
    w05=dict(hairZ=-1.0, sex=1, age=33, melanin=.10, noseB=1.6, noseW=.92, noseL=1.6, jawW=.03, gonion=2.0, chinF=1.8, malar=1.6, hollow=2.2, lipU=.86, lipL=.95, deep=.8, brows=.7, blood=1.2, iris=(.12, .19, .24), long=1.03, wide=1.06, fold=.7),
    w06=dict(hairZ=2.0, sex=1, age=36, melanin=.27, noseB=-1.8, bridge=1.15, rootB=-1.8, noseW=1.06, malar=2.6, zygo=3.0, hood=1.8, lidf=1.9, tilt=.8, ou=4.0, ol=4.1, corn=.1, fat=1.4, lipU=1.0, lipL=1.08, brow=.7, iris=(.022, .012, .007), wide=1.045, fold=.6),
    w07=dict(hairZ=-3.0, sex=1, age=24, melanin=.33, noseB=.8, noseW=1.04, hump=.5, lipU=1.12, lipL=1.10, ou=5.5, ol=4.8, brows=1.55, browUp=-.8, malar=1.0, fold=.4, iris=(.030, .016, .008), lash=1.4, wide=1.05),
    w08=dict(hairZ=5.0, sex=1, age=74, melanin=.12, noseL=3.2, droop=2.4, hump=1.0, tip=1.12, fold=2.0, mario=1.7, bag=1.5, hood=2.0, lines=.8, glab=.5, crow=.8, jowl=5.0, subm=4.0, temple=2.4, hollow=3.4, lipU=.62, lipL=.70, corner=-1.2, neck=.81, ear=1.12, ou=3.8, brows=.45, iris=(.13, .18, .20), wide=1.05),
    # two children
    k01=dict(sex=.4, age=6, melanin=.20, noseL=-7.0, noseW=.88, noseB=-3.0, droop=-4.5, tip=.86, brow=.2, fold=.1, hollow=-.6, templeD=1.6, fat=4.2, jawW=-.05, chinF=-3.5, chinD=-3.0, lower=-7.0, mid=-5.0, malar=.4, zygo=0., frontal=3.5, slope=-2.5, vault=3.0, lipU=.95, lipL=.95, mouthW=.90, neck=.62, ear=.98, ou=5.6, ol=4.9, hood=.1, bag=.1, brows=.6, wide=1.0, size=.90, angle=.3),
    k02=dict(sex=1, age=10, melanin=.45, noseL=-4.0, noseW=1.02, noseB=-2.6, droop=-3.0, tip=.95, brow=.3, fold=.2, hollow=.2, templeD=2.0, fat=2.6, jawW=-.03, chinF=-2.0, chinD=-2.0, lower=-4.0, mid=-3.0, frontal=2.5, slope=-1.5, lipU=1.08, lipL=1.05, mouthW=.94, neck=.68, ou=5.4, hood=.1, bag=.05, brows=.9, iris=(.024, .013, .007), wide=1.0, size=.96, angle=.5),
)


def measures(i):
    w = WHO[i]; m = dict(USUAL); m.update(MAN if w["sex"] < .3 else WOMAN); m.update(w); m["earX"] = m["zygo"] * .25; return m


def height(m):
    """chin to crown in canonical mm (before the person's own size)"""
    return 118.0 + m["vault"] + 108.0 + m["chinD"] + m["mid"] * .4 + m["lower"] + .3


def scale(p, m):
    """metres per canonical millimetre: a grown-up's head is .13 of the body height, a child's more"""
    H = p["H"]; f = .1305 if H > 1.5 else np.interp(H, [1.0, 1.15, 1.35, 1.5], [.176, .161, .144, .134]); return f * H / (height(m) * m["long"]) * m["size"] / (1 if H > 1.5 else m["size"])


def place(p, m=None):
    """where the middle between the eyes is in the rest pose, and the three scales (metres per mm in x, y, z)"""
    m = m or measures(p["head"]); s = scale(p, m); S = body.skeleton(p); h = S[J["Head"]]; k = np.array([s * m["wide"], s, s * m["long"]]); top = p["H"] - .009; o = np.array([0., h[1] + .083 * s * 1e3, top - (118.0 + m["vault"]) * k[2]]); return o, k


def neckjoints(i, m):
    """places of neck and collar for the field, from the skeleton of the crowd, in this head's mm"""
    H = {"k01": 1.10, "k02": 1.38}.get(i, 1.77 if m["sex"] < .5 else 1.68); p = body.person(H=H, sex=m["sex"], w=0., age=m["age"], head=i); o, k = place(p, m); S = body.skeleton(p); c = lambda q: (np.asarray(q, float) - o) / k; N = S[J["Neck"]]; u = H / 1.75
    B = c(N + np.array([0, .008, .0]) * u); A = np.array([0, -63., -50.]); acr = lambda n: c(S[J[n]] + np.array([0, .0, .010]) * u)
    return dict(B=B, notch=c([0, N[1] + .056 * u, S[J["LeftShoulder"]][2] + .006 * u]), M=B + (A - B) * .52 + [0, -6, 0], acrR=acr("RightArm"), acrL=acr("LeftArm"), chest=c([0, N[1] + .010 * u, N[2] - .118 * u]))


# ------------------------------------------------------------------ colour by place
HTH = [0, 16, 30, 44, 56, 66, 78, 88, 98, 110, 122, 136, 155, 180]
HZ_W = [60, 59, 53.5, 43, 27, 7, -14, 3, 13, 6, -20, -48, -62, -66]; HZ_M = [66, 65, 63, 56, 40, 14, -16, 2, 13, 4, -24, -50, -62, -64]


def hairline(P, m):
    """> 0 inside the hair, in mm of height. recede 0 full .. 1 only the ring is left"""
    x, y, z = P.T; th = np.degrees(np.arctan2(np.abs(x), y + 60)); r = m["recede"]; h = np.interp(th, HTH, HZ_M if m["sex"] < .3 else HZ_W) + m["hairZ"] + 1.5 * np.sin(th * .23 + np.sign(x)) + 1.0 * np.sin(th * .61 + 2)
    h = h + r * (15 * np.exp(-(th / 60) ** 4) + 26 * np.exp(-((th - 32) / 14) ** 2)); d = z - h
    if r > .8: top = np.clip((r - .8) / .2, 0, 1) * 60; d = np.minimum(d, 60 - top * .55 - z + 25 * (y < -110))
    return d


def tone(mel, blood=1.0):
    """colour of skin from melanin 0..1 (linear). Anchors looked at on the pictures of the woman"""
    k = np.array([0., .12, .25, .40, .55, .70, .85, 1.0]); c = np.array([(.62, .425, .345), (.545, .355, .272), (.475, .292, .208), (.375, .214, .140), (.262, .130, .074), (.176, .087, .052), (.122, .060, .038), (.080, .040, .027)]); t = np.array([np.interp(mel, k, c[:, i]) for i in range(3)]); return t * np.array([1.0, 1 - .05 * (blood - 1) * 2, 1 - .05 * (blood - 1) * 2])


def paint(i, P, p, ring, f, face, stick):
    """points of the skin -> colour factor (1 = own skin colour) and zones: (blood, lips, oil, hair on it)"""
    m = measures(i); x, y, z = P.T; ax = np.abs(x); g = lambda c, r: np.exp(-(((ax - c[0]) / r[0]) ** 2 + ((y - c[1]) / r[1]) ** 2 + ((z - c[2]) / r[2]) ** 2)); rng = np.random.default_rng(sum(map(ord, i))); mz = p[23] + 66.4; dark = m["melanin"]
    nl = m["noseL"]; ear_ = np.clip((stick - .8) / 1.6, 0, 1) * (ax > 56) * (y < -50) * (y > -118) * (z < 34) * (z > -50); red = .85 * g((0, 33 + nl, -34), (12, 13, 11)) + .50 * g((42, 6, -24), (16, 20, 14)) + .75 * ear_ + .25 * g((0, 8, -98), (14, 16, 10)) + .35 * g((31, 10, -9), (15, 9, 4)) + .20 * g((14, 18, -44), (6, 9, 6)); red = np.clip(red * m["blood"], 0, 1.2)
    d = np.full(len(P), 99.)
    for q in ring[::2]: d = np.minimum(d, np.linalg.norm(P - q[:3], axis=1) - q[3])
    lip = np.clip(1 - (d - .15) / 1.3, 0, 1) * (ax < p[24] + 2) * (y > ring[:, 1].min() - 5); inn = np.clip((ring[:, 1].max() - 11 - y) / 4, 0, 1) * (ax < p[24]) * (np.abs(z - p[23]) < 14) * (y > -35) * (p[27] > 3); lip = lip * (1 - inn)
    oil = np.clip(g((0, 30 + nl, -28), (13, 14, 22)) + .7 * g((0, 22, 45), (34, 18, 20)) + .4 * g((0, 12, -95), (14, 15, 10)), 0, 1); ringd = .8 * g((30, 9, -13), (13, 9, 6)) + .4 * g((17, 12, 2), (6, 9, 8)); hl = hairline(P, m); sc = np.clip((hl + 1) / 9, 0, 1) * (z > -92) * (ax < 90); sc = sc * (1 - ear_)
    c = np.ones((len(P), 3)); c *= 1 + (red * (1 - .55 * dark))[:, None] * np.array([.07, -.17, -.15]); c *= 1 - (ringd * (.16 + .13 * f["bag"]))[:, None] * np.array([.85, 1., .9])
    # the face is never one colour: beard area cooler, forehead yellower, neck paler, soft clouds
    c *= 1 + (.05 * np.exp(-((z - 45) / 25) ** 2) * (y > -20))[:, None] * np.array([1., .6, -.4]); k = rng.normal(0, 1, (9, 3)); w = sum(np.sin(P @ (k[j] / np.linalg.norm(k[j])) / (9 + 4 * j) + 3 * j) for j in range(9)) / 9; c *= 1 + .10 * w[:, None]
    lc = np.array([.86, .66, .66]) * (1 - .25 * dark) + (0 if m["sex"] < .3 else 1) * np.array([-.02, -.09, -.06]); c = c * (1 - lip[:, None]) + lc * lip[:, None]; c = c * (1 - inn[:, None]) + np.array([.22, .07, .06]) * inn[:, None]
    # hair as a shadow on the skin: scalp, brows, stubble. The strands lie on top of it
    X = ax - EX; e0 = 16.5 + m["browUp"]; bz = e0 + 4.6 * np.sin(np.clip((X + 20) / 34, 0, 1) * 2.5) * m["browX"] - .10 * np.maximum(X - 8, 0) - 1.2; br = np.exp(-((z - bz) / (2.7 + .8 * (m["sex"] < .3))) ** 2) * np.clip((X + 21) / 5, 0, 1) * np.clip((19 - X) / 7, 0, 1) * (y > -8) * min(1.0, .62 * m["brows"])
    be = np.clip((-34 + .4 * mz - z) / 9, 0, 1) * np.clip((y + 88) / 12, 0, 1) * np.clip((z + 121) / 22, 0, 1) * (1 - lip) * (1 - .85 * g((0, 17, -50 + .5 * mz), (5, 9, 5))) * np.clip(1 - g((34, 8, -40), (17, 14, 15)) * 1.15, 0, 1); side = np.clip((ax - 52) / 7, 0, 1) * np.clip((16 - z) / 10, 0, 1) * np.clip((y + 66) / 8, 0, 1) * np.clip((-26 - y) / 8, 0, 1); be = np.maximum(be * np.where(z < -72, np.clip((60 - ax) / 10, 0, 1), 1), side * .9) * (m["sex"] < .3) * (m["age"] > 17) * (1 - ear_)
    # shadow line of the lids and lashes
    mid = f["tilt"] * X * .1 - .6; up = mid + f["ou"] * np.maximum(1 - np.abs((X + 1.0) / 15.4) ** 2.2, -.3); lo = mid - f["ol"] * np.maximum(1 - np.abs((X - 1.6) / 15.4) ** 2.2, -.3); near = (np.abs(X) < 17) * (y > -6); la = np.exp(-((z - up - .3) / 1.25) ** 2) * near * (.45 + .45 * m["lash"]) + .38 * np.exp(-((z - lo + .2) / 1.0) ** 2) * near; c *= 1 - np.clip(la, 0, .92)[:, None] * np.array([.93, .97, 1.])
    c *= 1 - (.30 * np.exp(-((ax - 6.8) / 3.0) ** 2 - ((z + 43 + f["droop"] - .35 * mz) / 3.0) ** 2) * (y > 14))[:, None]
    if m["freckles"]: s = rng.uniform(0, 1, len(P)); c *= 1 - (.35 * (s > .80) * g((22, 14, -18), (30, 22, 18)))[:, None] * np.array([.6, 1., 1.])
    return c, np.stack([np.clip(red, 0, 1), lip, oil, np.clip(sc, 0, 1), np.clip(br, 0, 1), be, inn], 1)


# ------------------------------------------------------------------ eyes and lashes
def eyeball(g, side, m, f):
    """rings round the direction of the look: pupil, iris, white. Canonical mm"""
    a = np.radians([0, 7, 9.5, 12, 19, 26, 28, 31, 40, 52, 66, 82, 100]); n = 18; g = g / np.linalg.norm(g); u = np.cross(g, [0, 0, 1.]); u /= np.linalg.norm(u); v = np.cross(u, g); t = np.arange(n) * 2 * np.pi / n; P = [g * EYE * 1.055]; ir = np.array(m["iris"]); C = [np.array([.004, .004, .004])]; Q = []; white = np.array([.50, .455, .42]) * (1 - .10 * m["melanin"])
    for j, b in enumerate(a[1:]):
        r = EYE * (1 + .055 * max(0., 1 - (b / math.radians(30)) ** 2)); P += list(r * (math.cos(b) * g + math.sin(b) * (np.cos(t)[:, None] * u + np.sin(t)[:, None] * v))); d = math.degrees(b); c = np.array([.004, .004, .004]) if d < 8 else ir * (.55 if d < 11 else 1.25 if d < 22 else .55) if d < 27 else white * (.45 if d < 29 else .92) + np.array([.03, 0, 0]) * (d > 45); C += [c] * n
        for k in range(n):
            if j == 0: Q.append((0, 1 + k, 1 + (k + 1) % n, 1 + (k + 1) % n))
            else: o = 1 + (j - 1) * n; Q.append((o + k, o + n + k, o + n + (k + 1) % n, o + (k + 1) % n))
    P = np.array(P); Q = np.array(Q); nr = np.cross(P[Q[:, 1]] - P[Q[:, 0]], P[Q[:, 2]] - P[Q[:, 0]]); flip = (nr * P[Q].mean(1)).sum(1) < 0; Q[flip] = np.stack([Q[flip][:, 0], Q[flip][:, 2], Q[flip][:, 1], Q[flip][:, 1]], 1) if len(Q[flip]) and (Q[flip][:, 2] == Q[flip][:, 3]).all() else Q[flip][:, ::-1]
    # shadow of the upper lid on the ball: without it eyes stare
    x_, z_ = P[:, 0] * side, P[:, 2]; up = f["tilt"] * x_ * .1 - .6 + f["ou"] * np.maximum(1 - np.abs((x_ + 1.0) / 15.4) ** 2.2, -.3); C = np.array(C) * (1 - .62 * np.clip(1 - (up - z_) / 3.2, 0, 1))[:, None]
    return P + [side * EX, -f["deep"], 0], Q, C


def lashes(side, f, m):
    """dark band along the edge of the upper lid, 2 to 5 mm, and a hint of one below"""
    out = []; n = 15
    for upper in (True, False):
        X = np.linspace(-13.5, 15.2, n); mid = f["tilt"] * X * .1 - .6; e = np.clip(1 - np.abs((X + (1.0 if upper else -1.6)) / 15.4) ** 2.2, 0, 1); z = mid + (f["ou"] if upper else -f["ol"]) * e; y = np.sqrt(np.maximum(13.35 ** 2 - X ** 2 - z ** 2, 4.0)); ln = (2.2 + 3.0 * np.clip((X + 12) / 24, 0, 1)) * (.55 + .45 * m["lash"]) if upper else 1.3 + 0 * X; low = f["ou"] < 2; ln = ln * (.62 if low and upper else 1.); th = np.maximum((.36 if low else .55) * np.clip(e * 3, .25, 1), .12) if upper else .3; dz = (.10 if upper else -.35) - (.55 if f["ou"] < 2 else 0)
        a = np.stack([X, y - .8, z + th], 1); b = np.stack([X + .16 * X * ln * .12, y + ln * .85, z + dz * ln + th * .3], 1); c = np.stack([X, y - .8, z - th], 1); P = np.concatenate([a, b, c]); Q = [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)] + [(n + k, n + k + 1, 2 * n + k + 1, 2 * n + k) for k in range(n - 1)]; P[:, 0] *= side; P += [side * EX, -f["deep"], 0]; out.append((P, np.array(Q)))
    return out


def look_dir(p):
    g = p.get("gaze", (0, 1, 0)); g = np.array(GAZE.get(g, g) if isinstance(g, str) else g, float); return g / np.linalg.norm(g)


def lid_of(p, g): e = math.degrees(math.asin(g[2])); return "down" if e < -11 else "high" if e > 11 and p.get("face") != "up" else "mid"


def load(p):
    face = {"talk": "word"}.get(p.get("face", "calm"), p.get("face", "calm")); g = look_dir(p); lid = lid_of(p, g); q = f"{DIR}/head_{p['head']}_{face}_{lid}.npz"; q = q if os.path.exists(q) else f"{DIR}/head_{p['head']}_calm_mid.npz"; d = np.load(q); return {k: d[k] for k in d.files}, g


def weights(V):
    """canonical mm -> weights: chin and skull go with the head, the nape with Neck1 and Neck, collar with Spine1"""
    u = V[:, 2] + .55 * (V[:, 1] + 70); k = np.array([-222, -172, -130, -92.]); W = np.zeros((len(V), len(JN)))
    for j, n in enumerate(("Spine1", "Neck", "Neck1", "Head")): W[:, J[n]] = np.interp(u, k, np.eye(4)[j])
    return W


def head_mesh(p):
    """-> pieces: skin with neck, eyes, lashes. `eye` = middle between the eyes, for whoever wants to measure"""
    m = measures(p["head"]); m.update({k: p[k] for k in ("melanin", "freckles") if k in p}); d, g = load(p); f = dict(m); f.update({n: float(v) for n, v in zip(FIELD, d["q"])}); o, k = place(p, m); hc = np.array(p.get("hairc", (.03, .017, .010))); own = tone(m["melanin"], m["blood"]); wo = lambda P: P * k + o
    z = d["zone"]; col = d["col"] * own; bare = 1 - np.clip(z[:, 3] * .88 * (p.get("hair") not in ("bald", None)) + .25 * z[:, 3] * (p.get("hair") == "bald"), 0, 1); col = col * bare[:, None] + hc * .55 * (1 - bare[:, None]); b = z[:, 4] * .75; col = col * (1 - b[:, None]) + np.minimum(hc, .10) * .6 * b[:, None]; b = np.clip(z[:, 5] * (.42 * p.get("beard", m["stubble"]) + .06), 0, .8); col = col * (1 - b[:, None]) + hc * .7 * b[:, None]
    out = [dict(V=wo(d["v"].astype(float)), Q=d["f"], mat="heads_skin", col=np.c_[np.clip(col, .002, 1), np.clip(.5 * z[:, 2] + .35 * z[:, 1], 0, 1)], W=weights(d["v"]), tint="skin")]; H = np.zeros(len(JN)); H[J["Head"]] = 1
    for s in (-1, 1):
        P, Q, C = eyeball(np.array([g[0], g[1], g[2]]), s, m, f); out.append(dict(V=wo(P), Q=Q, mat="heads_eye", col=np.c_[C, np.ones(len(C))], W=np.tile(H, (len(P), 1)), tint=None))
        for P, Q in lashes(s, f, m): out.append(dict(V=wo(P), Q=Q, mat="heads_lash", col=np.tile([*(np.minimum(hc, .02) * .5 + .002), 1.], (len(P), 1)), W=np.tile(H, (len(P), 1)), tint=None))
    return out


# ------------------------------------------------------------------ materials
def _skin():
    import bpy, sys
    sys.path.insert(0, "/root/worlds/src/woman/handkit")
    from kitmats import G
    g = G("heads_skin"); a = g.node("ShaderNodeAttribute", attribute_name="col"); c, k = a.outputs["Color"], a.outputs["Alpha"]; mm = g.v("SCALE", g.node("ShaderNodeAttribute", attribute_name="rest").outputs["Vector"], scale=1000.0); mid, fine = g.noise(mm, .11, 3), g.noise(mm, .6, 2)
    c = g.mix(g.ramp(mid, .30, .70, .22, 0), c, (.80, .52, .44), "MULTIPLY"); n = g.bump(g.add(g.mul(mid, .00022), g.mul(fine, .00006)), strength=.7); b = g.principled(Base_Color=c, Roughness=g.add(.50, g.mul(k, -.16), g.mul(g.sub(fine, .5), .14)), Normal=n, IOR=1.42, Subsurface_Weight=1.0, Subsurface_Radius=(2.9, 1.05, .52), Subsurface_Scale=.0013, Subsurface_Anisotropy=.75, Coat_Weight=g.mul(k, .22), Coat_Roughness=.26, Coat_IOR=1.38); b.subsurface_method = "RANDOM_WALK_SKIN"; return g.done(b.outputs[0])


def _eye():
    from kitmats import G
    g = G("heads_eye"); c = g.node("ShaderNodeAttribute", attribute_name="col").outputs["Color"]; b = g.principled(Base_Color=c, Roughness=.35, Coat_Weight=1.0, Coat_Roughness=.03, Coat_IOR=1.45, IOR=1.40); return g.done(b.outputs[0])


def _lash():
    from kitmats import G
    g = G("heads_lash"); c = g.node("ShaderNodeAttribute", attribute_name="col").outputs["Color"]; b = g.principled(Base_Color=c, Roughness=.6); return g.done(b.outputs[0])


def _both(f):
    def w():
        import sys; sys.path.insert(0, "/root/worlds/src/woman/handkit"); return f()
    return w


MATS = {"heads_skin": _both(_skin), "heads_eye": _both(_eye), "heads_lash": _both(_lash)}


# ------------------------------------------------------------------ the numbers of the order
def girth(P, z0, nl):
    """round the neck across its own axis, a tape measure: hull of a thin slice"""
    c = np.array([0, -85., z0]); n = np.array([0, .30, .95]); s = np.abs((P - c) @ n) < 5.0; q = P[s & (np.abs(P[:, 0]) < 80)]; u = q[:, :1] * 1.0; v = (q - c) @ np.array([0, .95, -.30]); X = np.c_[u[:, 0], v]; a = np.linspace(0, 2 * np.pi, 73); h = np.array([(X @ [math.cos(t), math.sin(t)]).max() for t in a[:-1]]); return h.mean() * 2 * np.pi


def table_of(ids):
    """head height / body height, eyes in it, pupils, cheekbones, neck: for the usual body of this head"""
    print(f"{'head':5}{'age':>4}{'H m':>6}{'head mm':>9}{'/H':>7}{'eyes at':>9}{'pupils':>8}{'cheekb.':>9}{'jaw':>6}{'nose w':>8}{'neck cm':>9}{'visible':>9}{'points':>8}"); bad = []
    for i in ids:
        m = measures(i); H = {"k01": 1.10, "k02": 1.38}.get(i, 1.77 if m["sex"] < .5 else 1.68); p = body.person(H=H, sex=m["sex"], w=0., age=m["age"], head=i); o, k = place(p, m); d = np.load(f"{DIR}/head_{i}_calm_mid.npz"); P = d["v"].astype(float); mm = k * 1e3; q = d["p"]
        top, chin = P[:, 2].max() * mm[2], P[(P[:, 1] > -20) & (np.abs(P[:, 0]) < 14) & (P[:, 2] > q[31] - 12), 2].min() * mm[2]; w = lambda c: np.ptp(P[c][:, 0]) * mm[0]; zy = w((np.abs(P[:, 2] + 12) < 7) & (P[:, 1] > -48) & (P[:, 1] < 0)); ja = w((np.abs(P[:, 2] - q[31] - 26) < 5) & (P[:, 1] > -60)); no = w((np.abs(P[:, 2] + 39 + m["droop"]) < 3) & (P[:, 1] > 17.5) & (np.abs(P[:, 0]) < 27)); nk = girth(P * [m["wide"], 1, m["long"]], q[31] - 26., 0) * mm[1] / 10; vis = chin - q[8] * mm[2]; hh = top - chin; ey = -chin / hh; pu = 2 * EX * mm[0]
        ok = (.127 < hh / 1e3 / H < .136, .46 < ey < .53, 60 <= pu <= 66, 130 <= zy <= 142, 70 <= vis <= 100, 32 <= nk <= 42) if H > 1.5 else (True,); mark = "" if all(ok) else "  <- " + ", ".join(n for n, v in zip(("height", "eyes", "pupils", "cheekbones", "visible neck", "neck"), ok) if not v); bad += [i] if mark else []
        print(f"{i:5}{m['age']:4d}{H:6.2f}{hh:9.0f}{hh / 1e3 / H:7.3f}{ey:9.2f}{pu:8.1f}{zy:9.0f}{ja:6.0f}{no:8.0f}{nk:9.1f}{vis:9.0f}{len(P):8d}{mark}")
    print("all inside the limits" if not bad else f"outside: {bad}")
