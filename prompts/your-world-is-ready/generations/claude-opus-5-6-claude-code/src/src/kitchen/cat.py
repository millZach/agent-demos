"""The cat: brown tabby, 4.5 kg, short hair. Skeleton of joints -> muscles as round cones and ellipsoids -> one smooth skin (distance field) -> hair strands.
Cat space: f forward, s to its left, z up, origin on the windowsill under its middle. In the room it looks along -X, its left side is towards the camera.
Roots of the hairs are kept in the space of their muscle, so the same hair stays in the same place in every pose."""
import math

import numpy as np

from common import move
from kitchen import motion
from kitchen.kit import *

ORIGIN = np.array([.515, .442, .930])
EDGE = .442 - .372                                                     # s of the front edge of the sill
STAND = .0155                                                          # height of the middle of a standing paw
A = np.array

HS = 1.25                                                              # size of the head: everything of the head is written for 1 and multiplied by this

# ---------------------------------------------------------------- key poses. f, s, z in metres. Paws and trunk are given, elbows, wrists, knees and heels are worked out (solve)
# sc = joint of the shoulder seen from the withers (forward, up), feet: L is the side towards the camera
BONE = dict(hum=.082, rad=.084, carp=.028, fem=.098, tib=.102, meta=.070)
CROUCH = dict(
    pel=(-.094, 0, .116), lum=(-.040, 0, .130), tho=(.024, 0, .118), wit=(.070, 0, .117), nec=(.086, 0, .136), head=(.116, -.002, .172), pitch=28, yaw=13, roll=5, sc=(.026, -.040),
    pawL=(.128, .040, STAND), pawR=(.112, -.042, STAND), pd=(1, .0, -.05), el=(-1, .35, -.25), blade=.049, tuck=0,
    toeL=(-.060, .050, STAND), toeR=(-.052, -.048, STAND), td=(1, .0, -.02), heel=2, kn=(1, .32, .64),
    tail=[(-.140, .004, .124), (-.166, .018, .112), (-.186, .046, .082), (-.196, .080, .040), (-.200, .107, -.008), (-.198, .114, -.070), (-.186, .113, -.122), (-.162, .114, -.146)])


def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-9)


def bent(base, a0, da, L=(.0, .034, .036, .046, .052, .058, .054, .038)):
    """a tail that leaves the body in direction a0 (degrees, in the plane of the cat), bends by da per piece and swings out into the room: there is a wall behind it"""
    P, a, p = [], a0, A(base, float)
    for i, q in enumerate(L):
        r = math.radians(a)
        p = p + unit([math.cos(r), (1.9, 1.9, 1.5, .9, .35, .1, 0, 0)[i], math.sin(r)]) * q
        P.append(tuple(p))
        a += da
    return P


AIR = dict(blade=.033, pd=(.42, 0, .88), el=(-.3, .35, -1), roll=0)
KEYS = [
    (9.50, CROUCH),
    # weight back and down, eyes follow the light
    (9.555, dict(CROUCH, pel=(-.100, 0, .1158), lum=(-.046, 0, .133), tho=(.014, 0, .124), wit=(.060, 0, .122), nec=(.076, 0, .140), head=(.100, 0, .178), pitch=42, yaw=6, roll=2, el=(-.7, .32, -.75), blade=.038)),
    # the chest comes up first, the paws are thrown forwards and up in front of it
    (9.605, dict(CROUCH, pel=(-.101, .004, .138), lum=(-.055, .004, .176), tho=(-.002, .004, .200), wit=(.041, .004, .222), nec=(.057, .004, .244), head=(.081, .005, .284), pitch=48, yaw=4, roll=1, tuck=.3, blade=.035,
                 sc=(.032, -.036), pawL=(.160, .048, .165), pawR=(.150, -.034, .205), pd=(.85, 0, .5), el=(-.6, .34, -.9), heel=26, kn=(1, .3, .5),
                 tail=bent((-.141, .004, .134), 220, 8))),
    # the front lifts, the hind legs push
    (9.655, dict(CROUCH, **AIR, pel=(-.102, .010, .168), lum=(-.064, .009, .226), tho=(-.018, .008, .280), wit=(.022, .008, .322), nec=(.038, .009, .346), head=(.062, .010, .388), pitch=54, yaw=2, tuck=.6,
                sc=(.034, -.034), pawL=(.112, .050, .388), pawR=(.100, -.026, .452), toeL=(-.060, .050, STAND), toeR=(-.052, -.048, STAND), heel=52, kn=(1, .26, .34),
                tail=bent((-.142, .004, .142), 226, 6))),
    # stretched, the left hind foot kicks against the pot
    (9.705, dict(CROUCH, **AIR, pel=(-.104, .010, .226), lum=(-.076, .010, .293), tho=(-.042, .011, .359), wit=(-.010, .012, .412), nec=(.004, .012, .440), head=(.026, .013, .480), pitch=44, yaw=0, tuck=1,
                sc=(.044, -.022), pawL=(.066, .046, .556), pawR=(.090, -.014, .514), toeL=(-.232, .046, .070), toeR=(-.040, -.046, .0335), td=(-.35, 0, -.93), heel=74, kn=(1, .26, .1),
                tail=bent((-.142, .006, .188), 236, 3))),
    # in the air, just misses the light
    (9.76, dict(CROUCH, **dict(AIR, pd=(.60, 0, .70), roll=-4), pel=(-.158, .018, .204), lum=(-.124, .018, .268), tho=(-.084, .018, .329), wit=(-.044, .018, .378), nec=(-.027, .018, .403), head=(-.001, .018, .437), pitch=26, yaw=0, tuck=1,
                sc=(.046, -.018), pawL=(.110, .066, .520), pawR=(.128, -.014, .470), toeL=(-.268, .046, .070), toeR=(-.206, .002, .036), td=(-.50, 0, -.86), heel=60, kn=(1, .28, -.1),
                tail=bent((-.190, .012, .168), 226, -1))),
    # highest point: both paws clap together around the light; the hind legs are drawn up under the belly, the back is round (stretched all the way she looked hung up)
    (9.86, dict(CROUCH, **dict(AIR, pd=(.95, 0, -.1), el=(-.2, .85, -.8), roll=-6), pel=(-.148, .040, .290), lum=(-.110, .036, .350), tho=(-.052, .032, .380), wit=(-.002, .028, .384), nec=(.018, .028, .402), head=(.052, .027, .430), pitch=-10, yaw=4, tuck=.5,
                sc=(.044, -.026), pawL=(.118, .050, .366), pawR=(.112, .004, .354), toeL=(-.142, .078, .172), toeR=(-.128, .030, .156), td=(.10, 0, -.95), heel=54, kn=(1, .34, .15),
                tail=bent((-.186, .028, .270), 190, -7))),
    # over the top: she bends like a bow, one paw still reaches for the glass, the hind legs stay drawn up
    (9.925, dict(CROUCH, **dict(AIR, pd=(.75, 0, -.35), el=(-.1, .60, -1), roll=4), pel=(-.146, .040, .292), lum=(-.098, .037, .344), tho=(-.036, .032, .340), wit=(.014, .028, .312), nec=(.036, .028, .322), head=(.070, .028, .346), pitch=8, yaw=4, tuck=.5,
                sc=(.042, -.030), pawL=(.150, .050, .345), pawR=(.128, -.014, .235), toeL=(-.122, .080, .166), toeR=(-.108, .030, .150), td=(.35, 0, -.92), heel=52, kn=(1, .34, .2),
                tail=bent((-.186, .026, .284), 174, -4))),
    # tucks in: the back is round, the hind legs come forward under her, the front legs feel for the wood
    (9.99, dict(CROUCH, **dict(AIR, pd=(.7, 0, -.7), el=(-.4, .45, -1), roll=2), pel=(-.140, .030, .272), lum=(-.088, .027, .308), tho=(-.022, .021, .286), wit=(.030, .020, .250), nec=(.053, .020, .260), head=(.088, .020, .284), pitch=8, yaw=4, tuck=.5,
                sc=(.034, -.036), pawL=(.140, .044, .120), pawR=(.120, -.036, .078), toeL=(-.118, .074, .122), toeR=(-.110, -.006, .106), td=(.55, 0, -.80), heel=52, kn=(1, .32, .2),
                tail=bent((-.186, .020, .268), 164, 0))),
    # the front paws are there first, the hind legs still swing forward under her
    (10.05, dict(CROUCH, pel=(-.128, .014, .232), lum=(-.074, .014, .252), tho=(-.008, .014, .228), wit=(.044, .014, .196), nec=(.068, .014, .206), head=(.102, .014, .228), pitch=8, yaw=4, roll=0,
                 pawL=(.128, .040, STAND), pawR=(.112, -.042, STAND), toeL=(-.092, .054, .042), toeR=(-.094, -.040, .034), td=(.9, 0, -.4), heel=48, blade=.044,
                 tail=bent((-.176, .014, .234), 160, 3))),
    (10.11, dict(CROUCH, pel=(-.112, .010, .170), lum=(-.058, .010, .200), tho=(.006, .010, .190), wit=(.056, .010, .172), nec=(.078, .010, .186), head=(.110, .010, .214), pitch=14, yaw=4, roll=0,
                 pawL=(.128, .040, STAND), pawR=(.112, -.042, STAND), toeL=(-.060, .050, STAND), toeR=(-.052, -.048, STAND), heel=36,
                 tail=bent((-.158, .010, .176), 166, 8))),
    (10.36, dict(CROUCH, pitch=46, yaw=4)),
]


def two_bones(a, c, l1, l2, pole):
    """joint between a and c. When c is too far or too near, c gives way: bones keep their length"""
    d = c - a
    L = np.linalg.norm(d)
    u = d / max(L, 1e-9)
    L = float(np.clip(L, abs(l1 - l2) * 1.02 + .012, (l1 + l2) * .992))
    c = a + u * L
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    p = A(pole, float)
    p = p - u * (p @ u)
    return a + u * x + p / np.linalg.norm(p) * math.sqrt(max(l1 * l1 - x * x, 0)), c


def solve(k):
    """all joints of a key pose, left and right"""
    j = {n: (A(v, float) if not isinstance(v, (int, float)) else float(v)) for n, v in k.items()}
    for w, n in (("sc", 2), ("pd", 3), ("td", 3)):
        assert len(j[w]) == n
    fr, bk = side_frame(j["wit"] - j["tho"]), side_frame(j["lum"] - j["pel"])
    for s, q in ((1, "L"), (-1, "R")):
        m = A([1, s, 1])
        for w, d, x, a, b, x1, a1, b1 in (("toe", "td", .0224, .0096, .0072, .003, .0200, .0110), ("paw", "pd", .0174, .0098, .0074, -.005, .0180, .0115)):
            f = side_frame(unit(j[d]) * m)                             # toes touch the wood at whatever angle the foot stands, they never go in
            c, e = f[2, 0], f[2, 2]
            low = min(c * x - .0058 * e - math.hypot(a * c, b * e), c * x1 - math.hypot(a1 * c, b1 * e))
            j[w + q] = j[w + q] * A([1, 1, 0]) + A([0, 0, max(j[w + q][2], .0015 - low)])
        j["sho" + q] = j["wit"] + fr @ A([j["sc"][0], s * .044, j["sc"][1]])
        pd = unit(j["pd"])
        w = j["paw" + q] - A([pd[0], 0, pd[2]]) * BONE["carp"] + A([0, 0, .0095 if j["paw" + q][2] < .03 else 0])
        e, w1 = two_bones(j["sho" + q], w, BONE["hum"], BONE["rad"], j["el"] * A([1, 1 if s > 0 else -.5, 1]))
        if e[2] < .0205:                      # an elbow that would go into the wood is pushed outwards
            a, b = 0.0, 1.0
            for _ in range(18):
                c = (a + b) / 2
                e, w1 = two_bones(j["sho" + q], w, BONE["hum"], BONE["rad"], (unit(j["el"]) * (1 - c) + A([-.75, .50 if s > 0 else .25, .80]) * c) * A([1, 1 if s > 0 else -.5, 1]))
                a, b = (c, b) if e[2] < .0205 else (a, c)
        j["elb" + q], j["wri" + q], j["paw" + q] = e, w1, j["paw" + q] + w1 - w
        j["pdir" + q] = pd * m
        j["hip" + q] = j["pel"] + bk @ A([.002, s * .037, -.012 + s * .037 * j.get("sway", 0.0)])
        td, h = unit(j["td"]), math.radians(j["heel"])
        b = float(ss(-.36, .20, j["td"][0]))                             # foot flat or hanging: from the one to the other without a jump
        up = unit([-math.cos(h), 0, math.sin(h)]) * b + unit(-td * .85 + A([.25, 0, .30])) * (1 - b)
        hoc = j["toe" + q] + unit(up) * BONE["meta"]
        kn, h1 = two_bones(j["hip" + q], hoc, BONE["fem"], BONE["tib"], j["kn"] * A([1, 1 if s > 0 else -.45, 1]))      # the far knee keeps away from the window
        j["kne" + q], j["hoc" + q], j["toe" + q] = kn, h1, j["toe" + q] + h1 - hoc
        j["tdir" + q] = td * m
    # pieces of the tail keep their length
    T, C = j["tail"].copy(), A(CROUCH["tail"], float)
    for i in range(1, len(T)):
        T[i] = T[i - 1] + unit(j["tail"][i] - j["tail"][i - 1]) * np.linalg.norm(C[i] - C[i - 1])
    j["tail"] = T
    return j


BLADE = .024                                                           # shoulder blades: higher than this they stand up like two lumps behind the neck
OFF, DOWN = 9.71, 10.05                                                 # the last foot leaves the wood, the first paw is back
MASS = dict(pel=.27, lum=.20, tho=.25, wit=.14, head=.14)
_air = []


def raw(t):
    """key poses, smooth in between"""
    K = KEYS
    n = len(K)
    i = int(np.clip(np.searchsorted([k[0] for k in K], t, "right") - 1, 0, n - 2))
    t0, t1 = K[i][0], K[i + 1][0]
    x = float(np.clip((t - t0) / (t1 - t0), 0, 1))
    G = lambda q, w: A(K[int(np.clip(q, 0, n - 1))][1][w], float)
    T = lambda q: K[int(np.clip(q, 0, n - 1))][0]
    j = {}
    for w in CROUCH:
        a, b = G(i, w), G(i + 1, w)
        ma = (b - G(i - 1, w)) / (T(i + 1) - T(i - 1)) * (t1 - t0) if i else 0 * a
        mb = (G(i + 2, w) - a) / (T(i + 2) - T(i)) * (t1 - t0) if i < n - 2 else 0 * a
        v = (2 * x ** 3 - 3 * x * x + 1) * a + (x ** 3 - 2 * x * x + x) * ma + (3 * x * x - 2 * x ** 3) * b + (x ** 3 - x * x) * mb
        if w.startswith(("toe", "paw")):                                # a foot that stands does not slide, one that leaves or comes starts and ends at rest against the wood
            sa, sb = a[2] < .02, b[2] < .02
            if sa and sb:
                v = a
            elif sa != sb:
                v = (2 * x ** 3 - 3 * x * x + 1) * a + (x ** 3 - 2 * x * x + x) * (0 * a if sa else ma) + (3 * x * x - 2 * x ** 3) * b + (x ** 3 - x * x) * (0 * a if sb else mb)
            v = v * A([1, 1, 0]) + A([0, 0, max(v[2], STAND)])
        j[w] = float(v) if v.ndim == 0 else v
    return j


def middle(j):
    return sum(A(j[k], float) * m for k, m in MASS.items())


def heavy(t):
    """how far the whole body has to be moved so that its middle moves like something that weighs 4.5 kg: pushed, thrown, caught (forward, up)"""
    if not _air:
        a, b, c, e = (middle(raw(x)) for x in (9.50, OFF, DOWN, 12.0))
        T = DOWN - OFF
        v = A([(c[0] - b[0]) / T, 0, (c[2] - b[2]) / T + 9.81 * T / 2])
        _air.extend([a, b, c, e, v])
    a, b, c, e, v = _air
    if t <= 9.50 or t > 11.6:
        return np.zeros(3)
    g = A([0, 0, -9.81])
    if t < OFF:                                                        # push: from rest to the speed of the throw, force zero in the moment she leaves
        T = OFF - 9.50
        x = (t - 9.50) / T
        d, w, q = b - a, v * T, g * T * T
        m = a + d * (10 * x ** 3 - 15 * x ** 4 + 6 * x ** 5) + w * (-4 * x ** 3 + 7 * x ** 4 - 3 * x ** 5) + q * (.5 * x ** 3 - x ** 4 + .5 * x ** 5)
        m[2] -= .004 * math.sin(math.pi * min(x / .42, 1)) ** 2          # first a little deeper
    elif t < DOWN:
        x = t - OFF
        m = b + v * x + g * x * x / 2
    else:                                                              # caught by the legs like by a soft spring: goes a little too deep and comes back
        x, w = t - DOWN, 12.5
        m = e + ((c - e) + (v + g * (DOWN - OFF) + w * (c - e)) * x) * math.exp(-w * x)
    m = m - middle(raw(t))
    m[1] = 0
    return m


def pose(t):
    """joints at second t: crouch, wiggle from 9.05, push from 9.50, in the air 9.71 to 10.05; breath, head, ears, eyes and tail come from motion.py"""
    j = raw(t)
    D = heavy(t)
    air = float(OFF < t < DOWN)
    for w in ("pel", "lum", "tho", "wit", "nec", "head", "tail"):
        j[w] = j[w] + D
    for w in ("toeL", "toeR"):                                         # the front paws follow the light, not the body: their keys are places in the room
        j[w] = j[w] + D * air
    # small shifts, breath
    pd, fd, fw, fr = motion.body(t)
    b = motion.breath(t)
    for w, d in (("pel", pd), ("lum", (pd + fd) / 2 - .0004 * b), ("tho", fd - .0004 * b), ("wit", fd), ("nec", fd), ("head", fd * 1.4)):
        j[w] = j[w] + A([fw * (.4 if w == "pel" else 1), 0, -d - fr * (1.0 if w in ("tho", "wit", "nec", "head") else .25)])
    j["breath"] = b
    j["blade"] = BLADE + (j["blade"] - BLADE) * .2 if j["blade"] > BLADE else j["blade"]
    j["el"] = j["el"] + A([0, .30, .62]) * motion.sink(t)              # the elbows go outwards and up when the chest goes down between them
    # the wiggle: to the side, a little round (so that it is seen from the camera, which looks almost along the side), the hip of the loaded leg high, the other foot off the wood for a moment
    s, w = motion.wiggle(t)
    if w > 0:
        d = A([.015 * s, .021 * s + .003, .006 * (1 - s * s)]) * w
        j["pel"], j["lum"], j["tho"] = j["pel"] + d, j["lum"] + d * A([.6, .55, .4]), j["tho"] + d * A([.2, .10, 0])
        j["tail"] = j["tail"] + d * np.linspace(1, -.6, 8)[:, None]
        j["sway"] = .20 * s * w
        for q, k in (("toeL", -s), ("toeR", s)):
            j[q] = j[q] + A([0, 0, .009 * w * max(k, 0) ** 2])
    u = np.linspace(0, 1, 8)
    j["tail"] = j["tail"] + motion.tail(t, u) - A([0, 0, pd + fr * .25]) * (1 - u[:, None])
    # head: turns round the joint behind the skull, the neck goes along
    p, y, r = motion.head(t)
    if abs(p) + abs(y) + abs(r) > 1e-6:
        c = A([-.028, 0, -.006]) * HS
        at = j["head"] + head_frame(j) @ c
        a = math.radians(.30 * y)
        Z = A([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        for w in ("nec",):
            j[w] = j["wit"] + Z @ (j[w] - j["wit"])
        at = j["wit"] + Z @ (at - j["wit"]) + A([0, 0, .00022 * min(p, 0)])
        j["pitch"], j["yaw"], j["roll"] = j["pitch"] + p, j["yaw"] + y, j["roll"] + r
        j["head"] = at - head_frame(j) @ c
    return solve(j), np.zeros(3), 0.0


# ---------------------------------------------------------------- muscles
def frame_of(x, up=(0, 0, 1)):
    """columns: x, side, up"""
    x = unit(x)
    u = A(up, float)
    if abs(u @ x) > .96:
        u = A([1.0, 0, 0])
    y = unit(np.cross(u, x))
    return np.stack([x, y, np.cross(x, y)], 1)


def side_frame(x):
    """columns: x, side, up; the side stays the left side of the cat even when x passes straight up or down"""
    x = unit(x)
    y = A([0, 1.0, 0]) - x * x[1]
    y = y / np.linalg.norm(y)
    return np.stack([x, y, np.cross(x, y)], 1)


def head_frame(j):
    p, y, r = np.radians([j["pitch"], j["yaw"], j["roll"]])
    f = A([math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p)])
    M = frame_of(f)
    c, s = math.cos(r), math.sin(r)
    return M @ A([[1, 0, 0], [0, c, -s], [0, s, c]])


def muscles(j):
    """[(group, region, kind, data)], cone: a, b, ra, rb; ell: centre, frame, radii"""
    P = []
    cone = lambda g, r, a, b, ra, rb: P.append((g, r, "cone", (A(a, float), A(b, float), ra, rb)))
    ell = lambda g, r, c, M, rad: P.append((g, r, "ell", (A(c, float), M, A(rad, float))))
    pel, lum, tho, wit, nec, hd = (A(j[k]) for k in ("pel", "lum", "tho", "wit", "nec", "head"))
    T = lambda a, b: side_frame(b - a)
    br = j.get("breath", 0.0)                                           # flanks go out about 2 mm, the belly a little down
    dn = A([0, 0, 1.0])
    M = T(tho, wit)
    ell("trunk", "chest", tho * .62 + wit * .38 - M[:, 2] * .037, M, (.074, .049 + .0012 * br, .062 + .0005 * br))
    ell("trunk", "chest", wit + M[:, 0] * .002 - M[:, 2] * .036, M, (.042, .040, .050))
    M = T(lum, tho)
    k = 1 - .20 * j["tuck"]                                             # stretched out she is slim behind the ribs
    ell("trunk", "belly", (lum + tho) / 2 - M[:, 2] * .042 * k, M, (.084, .056 * (k + 1) / 2 + .0021 * br, .064 * k + .0009 * br))
    M = T(pel, lum)
    ell("trunk", "belly", lum * .7 + pel * .3 - M[:, 2] * .038 * k ** 2, M, (.070, .056 * k + .0016 * br, .062 * k ** 1.5 + .0007 * br))
    ell("trunk", "rump", pel - M[:, 2] * .006, M, (.056, .052, .054))
    for a, b, ra, rb in ((pel, lum, .034, .032), (lum, tho, .032, .030), (tho, wit, .030, .030)):
        cone("trunk", "back", a, b, ra, rb)
    R = head_frame(j)
    H = lambda x, y, z: hd + R @ A([x, y, z]) * HS
    rr = lambda *q: tuple(v * HS for v in q)
    cone("neck", "neck", wit * .80 + nec * .20 - M[:, 2] * .006, H(-.018, 0, -.002), .0385, .0325)
    # nape: one line from the skull to the back, without it there was a notch behind the ears
    cone("neck", "neck", tho * .55 + wit * .45 + T(tho, wit)[:, 2] * .004, H(-.019, 0, .008), .0320, .0270)
    cone("neck", "throat", wit + T(tho, wit) @ A([.008, 0, -.042]), H(-.006, 0, -.012), .0350, .0260)
    # head
    ell("head", "skull", H(-.003, 0, .004), R, rr(.0360, .0350, .0325))
    ell("head", "skull", H(.012, 0, .011), R, rr(.0235, .0265, .0220))
    for s in (-1, 1):
        ell("head", "cheek", H(.003, s * .0205, -.0095), R, rr(.0245, .0190, .0205))
        ell("head", "brow", H(.0225, s * .0125, .0130), R, rr(.0125, .0105, .0085))
        ell("head", "pad", H(.0355, s * .0080, -.0120), R, rr(.0098, .0098, .0080))
    cone("head", "bridge", H(.018, 0, .0085), H(.0385, 0, -.0030), .0150 * HS, .0075 * HS)
    ell("head", "pad", H(.0285, 0, -.0095), R, rr(.0155, .0160, .0115))
    cone("head", "jaw", H(.004, 0, -.0170), H(.0300, 0, -.0205), .0165 * HS, .0076 * HS)
    ell("head", "nose", H(.0440, 0, -.0040), R, rr(.0046, .0058, .0044))
    # legs
    B = T(tho, wit)
    for s in (-1, 1):
        q = "LR"[s < 0]
        sho, elb, wri, paw, hip, kne, hoc, toe = (A(j[k + q], float) for k in ("sho", "elb", "wri", "paw", "hip", "kne", "hoc", "toe"))
        g = "fore" + q
        swing = j["sc"][0] - .026                                       # the blade turns with the reaching arm
        cone(g, "shoulder", wit + B @ A([-.022 - swing * .5, s * .022, j["blade"] - swing * .5]), sho, .0120, .0235)
        cone(g, "shoulder", sho, elb, .0235, .0175)
        cone(g, "foreleg", elb, wri, .0170, .0112)
        cone(g, "paw", wri, paw - unit(j["pdir" + q]) * .004, .0110, .0112)
        ell(g, "elbowpoint", elb + unit(elb - wri) * .008, np.eye(3), (.0130, .0120, .0120))
        F = side_frame(A(j["pdir" + q], float))
        ell(g, "paw", paw - F[:, 0] * .005, F, (.0180, .0150, .0115))
        for x, y in TOES:
            ell(g + "t", "toe", paw + F @ A([x, y, -.0058]), F, (.0098, .0049, .0074))
        g = "hind" + q
        M = T(hip, kne)
        cone(g, "thigh", hip + A([0, 0, -.002]), kne, .0420, .0230)
        back = unit(hoc - (hip + kne) / 2)
        back = back - M[:, 0] * (back @ M[:, 0])
        ell(g, "thigh", hip * .54 + kne * .46 + back * .018 + A([0, s * .003, 0]), frame_of(M[:, 0], -unit(back)), (.054, .0250, .040))
        cone(g, "shank", kne, hoc, .0215, .0105)
        cone(g, "hock", hoc + unit(hoc - kne) * .005, toe, .0100, .0102)
        F = side_frame(A(j["tdir" + q], float))
        ell(g, "paw", toe + F[:, 0] * .003, F, (.0200, .0140, .0110))
        for x, y in TOES:
            ell(g + "t", "toe", toe + F @ A([x + .005, y * .95, -.0058]), F, (.0096, .0047, .0072))
    tl = smoothpath(j["tail"], 2)
    n = len(tl) - 1
    for k in range(n):
        ra, rb = .0135 * (1 - k / n) ** .6 + .0048, .0135 * (1 - (k + 1) / n) ** .6 + .0048
        cone("tail", "tail", tl[k], tl[k + 1], ra, rb)
    return P


TOES = ((.0110, -.0130), (.0174, -.0045), (.0174, .0045), (.0110, .0130))      # four round toes side by side, the two in the middle in front
KIN = dict(trunk=.030, neck=.022, head=.0080, foreL=.012, foreR=.012, hindL=.014, hindR=.014, foreLt=.0008, foreRt=.0008, hindLt=.0008, hindRt=.0008, tail=.0015)
KTO = dict(trunk=0, neck=.026, head=.014, foreL=.018, foreR=.018, hindL=.045, hindR=.045, foreLt=.005, foreRt=.005, hindLt=.005, hindRt=.005, tail=.014)


def sd(kind, d, X):
    if kind == "ell":
        c, M, r = d
        q = (X - c.astype(np.float32)) @ M.astype(np.float32)
        k0 = np.sqrt(((q / r) ** 2).sum(-1))
        k1 = np.sqrt(((q / (r * r)) ** 2).sum(-1)) + 1e-9
        return k0 * (k0 - 1) / k1
    a, b, ra, rb = d                                                  # exact round cone: no crease where the round end begins
    ab, rr = b - a, ra - rb
    l = np.linalg.norm(ab)
    q = X - a
    y = (q @ ab) / l
    x = np.sqrt(np.maximum((q * q).sum(-1) - y * y, 0))
    if l <= abs(rr) * 1.02:
        return np.minimum(np.hypot(x, y) - ra, np.hypot(x, y - l) - rb)
    si = rr / l
    co = math.sqrt(1 - si * si)
    k = y * co - x * si
    return np.where(k < 0, np.hypot(x, y) - ra, np.where(k > l * co, np.hypot(x, y - l) - rb, x * co + y * si - ra))


def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * .25


class Field:
    def __init__(s, P, vox=.0022, cuts=()):
        lo = np.min([np.minimum(d[0], d[1]) - max(d[2], d[3]) if k == "cone" else d[0] - d[2].max() for _, _, k, d in P], 0) - .012
        hi = np.max([np.maximum(d[0], d[1]) + max(d[2], d[3]) if k == "cone" else d[0] + d[2].max() for _, _, k, d in P], 0) + A([.012, .012, .055])
        lo = np.floor(lo / vox) * vox                                 # always the same grid: what stands still stays exactly the same
        s.lo, s.v = lo, vox
        n = np.ceil((hi - lo) / vox).astype(int) + 1
        s.n = n
        ax = [(lo[i] + np.arange(n[i]) * vox).astype(np.float32) for i in range(3)]
        F = np.full(n, .05, np.float32)
        for g in KIN:
            G = np.full(n, .05, np.float32)
            for gg, _, k, d in P:
                if gg != g:
                    continue
                a = (np.minimum(d[0], d[1]) - max(d[2], d[3]) if k == "cone" else d[0] - d[2].max()) - .036
                b = (np.maximum(d[0], d[1]) + max(d[2], d[3]) if k == "cone" else d[0] + d[2].max()) + .036
                i0, i1 = np.clip(((a - lo) / vox).astype(int), 0, n), np.clip(np.ceil((b - lo) / vox).astype(int) + 1, 0, n)
                w = tuple(slice(p, q) for p, q in zip(i0, i1))
                X = np.stack(np.meshgrid(*[ax[i][w[i]] for i in range(3)], indexing="ij"), -1)
                G[w] = smin(G[w], sd(k, d, X).astype(np.float32), KIN[g])
            F = smin(F, G, KTO[g])
        for c, r, k in cuts:                                          # sockets of the eyes
            i0, i1 = np.clip(((c - r - .012 - lo) / vox).astype(int), 0, n), np.clip(np.ceil((c + r + .012 - lo) / vox).astype(int) + 1, 0, n)
            w = tuple(slice(p, q) for p, q in zip(i0, i1))
            X = np.stack(np.meshgrid(*[ax[i][w[i]] for i in range(3)], indexing="ij"), -1)
            F[w] = -smin(-F[w], np.linalg.norm(X - c, axis=-1).astype(np.float32) - r, k)
        s.F = F

    def at(s, X):
        q = np.clip((X - s.lo) / s.v, 0, s.n - 1.001)
        i = q.astype(int)
        f = q - i
        o = 0
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    w = (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2])
                    o = o + w * s.F[i[:, 0] + a, i[:, 1] + b, i[:, 2] + c]
        return o

    def grad(s, X, e=.0022):
        g = np.stack([s.at(X + d) - s.at(X - d) for d in np.eye(3) * e], -1)
        return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)

    def mesh(s):
        import openvdb
        g = openvdb.FloatGrid(.05)
        g.copyFromArray(s.F)
        g.transform = openvdb.createLinearTransform(s.v)
        p, t, q = g.convertToPolygons(0.0, 0.0)
        F = np.vstack([np.c_[q[:, 0], q[:, 1], q[:, 2]], np.c_[q[:, 0], q[:, 2], q[:, 3]]] + ([t] if len(t) else []))
        V = p + s.lo
        a, b, c = V[F[:300, 0]], V[F[:300, 1]], V[F[:300, 2]]
        nn = np.cross(b - a, c - a)
        if (nn * s.grad((a + b + c) / 3)).sum() < 0:
            F = F[:, ::-1]
        return V, F


# ---------------------------------------------------------------- where hairs grow
def local_roots(P, dens, rs):
    """roots on every muscle, in its own space"""
    out = []
    for i, (g, reg, k, d) in enumerate(P):
        if k == "ell":
            r = d[2]
            area = 4 * math.pi * (((r[0] * r[1]) ** 1.6 + (r[0] * r[2]) ** 1.6 + (r[1] * r[2]) ** 1.6) / 3) ** (1 / 1.6)
            n = int(area * dens)
            u = rs.normal(0, 1, (n, 3))
            u /= np.linalg.norm(u, axis=1, keepdims=True)
            out.append((np.full(n, i), np.c_[u, np.zeros(n)]))
        else:
            L = np.linalg.norm(d[1] - d[0])
            n = int(2 * math.pi * (d[2] + d[3]) / 2 * L * dens)
            h, a = rs.uniform(-.02, 1.02, n), rs.uniform(0, 2 * math.pi, n)
            loc = np.stack([h, np.cos(a), np.sin(a), np.zeros(n)], 1)
            for end, r in ((0, d[2]), (1, d[3])):                      # the round ends too, otherwise the shoulder blade is bald at its tip
                m = int(2 * math.pi * r * r * dens)
                a, e = rs.uniform(0, 2 * math.pi, m), rs.uniform(0, 1, m)
                loc = np.vstack([loc, np.stack([np.full(m, float(end)), np.cos(a), np.sin(a), e if end else -e], 1)])
            out.append((np.full(len(loc), i), loc))
    return np.concatenate([o[0] for o in out]), np.vstack([o[1] for o in out])


def placed(P, idx, loc):
    X = np.zeros((len(idx), 3))
    for i, (g, reg, k, d) in enumerate(P):
        m = idx == i
        if not m.any():
            continue
        q = loc[m]
        if k == "ell":
            X[m] = d[0] + (q[:, :3] * d[2]) @ d[1].T
        else:
            F = frame_of(d[1] - d[0])
            r = d[2] + (d[3] - d[2]) * np.clip(q[:, :1], 0, 1)
            e = q[:, 3:4]
            X[m] = d[0] + q[:, :1] * (d[1] - d[0]) + r * (np.sqrt(1 - e * e) * (q[:, 1:2] * F[:, 1] + q[:, 2:3] * F[:, 2]) + e * F[:, 0])
    return X


LENG = dict(chest=.013, belly=.019, rump=.018, back=.015, neck=.013, throat=.012, skull=.0085, cheek=.0125, brow=.006, pad=.0040, bridge=.0042, jaw=.0075, nose=.0022, shoulder=.014,
            foreleg=.0088, elbowpoint=.011, paw=.0048, toe=.0026, thigh=.0155, shank=.0105, hock=.0062, tail=.0165)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def coat(P, idx, X, j):
    """colour and darkness of the tips, worked out once in the crouching pose"""
    n = len(X)
    reg = np.array([p[1] for p in P])[idx]
    warm, pale, dark = A([.270, .165, .080]), A([.520, .430, .310]), A([.0165, .0125, .0100])
    nz, nz2 = fbm(X * 22, 3, 1), fbm(X * 60, 3, 5)
    c = np.tile(warm * 1.15, (n, 1)) * (1 + .14 * nz[:, None])
    c = c * (1 - .35 * ss(.0, .9, nz2)[:, None]) + A([.20, .165, .125]) * .35 * ss(.0, .9, nz2)[:, None]
    k = np.zeros(n)
    trunk = np.isin(reg, ["chest", "belly", "rump", "back", "shoulder", "thigh", "neck"])
    f, s, z = X.T
    ph = (f + .0065 * nz - .16 * (z - .1) * np.clip((f + .02) * 14, -1, 1)) * 2 * math.pi / .0262
    st = ss(-.05, .45, np.sin(ph) + .26 * nz2)
    broken = .25 + .75 * ss(-.75, -.1, nz + .9 * (z - .055) / .06)
    k = np.where(trunk, st * broken * ss(.02, .07, z + .015 * nz), k)
    dor = ss(.012, .006, np.abs(s) + .002 * nz2) * ss(.0, .5, (z - .12) / .05 + .4) * np.isin(reg, ["back", "rump", "chest", "neck"])
    k = np.maximum(k, dor)
    under = np.isin(reg, ["chest", "belly", "throat"]) * ss(.066, .036, z + .008 * nz)
    h = np.zeros(n)
    for i in np.unique(idx):
        if P[i][2] == "cone":
            m = idx == i
            d = P[i][3]
            h[m] = ((X[m] - d[0]) @ (d[1] - d[0])) / np.linalg.norm(d[1] - d[0])
    leg = np.isin(reg, ["foreleg", "shank", "hock"])
    k = np.where(leg, ss(.25, .75, np.sin(h * 2 * math.pi / .0215 + 1.5 * nz) + .4 * nz2) * .85, k)
    tl = reg == "tail"
    if tl.any():
        ti = np.where(tl)[0]
        first = min(i for i, p in enumerate(P) if p[1] == "tail")
        last = max(i for i, p in enumerate(P) if p[1] == "tail")
        u = np.zeros(n)
        acc = 0
        for i in range(first, last + 1):
            m = idx == i
            u[m] = acc + h[m]
            acc += np.linalg.norm(P[i][3][1] - P[i][3][0])
        k = np.where(tl, np.maximum(ss(-.1, .5, np.sin(u * 2 * math.pi / .036) + .4 * nz2), ss(acc - .05, acc - .035, u)), k)
    c = c * (1 - .75 * under[:, None]) + pale * .75 * under[:, None]
    paw = reg == "paw"
    c[paw] = c[paw] * .6 + pale * .4
    first = [i for i, p in enumerate(P) if p[1] == "toe"]
    for o, i in enumerate(first):                                     # light toes, dark in the furrows between them (not on the outside of the paw)
        m = idx == i
        d = P[i][3]
        y = (X[m] - d[0]) @ d[1][:, 1] / d[2][1]
        y = np.where((o % 4 == 0) & (y < 0) | (o % 4 == 3) & (y > 0), 0, np.abs(y))
        c[m] = c[m] * .45 + pale * .55
        k[m] = .82 * ss(.62, .92, y)
    # face, in the space of the head
    R = head_frame(j)
    q = (X - A(j["head"])) @ R / HS
    face = np.isin(reg, ["skull", "cheek", "brow", "pad", "bridge", "jaw", "nose"])
    x, y, zz = q.T
    a = np.abs(y)
    m_ = ss(.0024, .0012, np.abs(a - .0040 - .10 * np.maximum(x, -.02) * .0)) + ss(.0026, .0013, np.abs(a - .0125 - .06 * (.02 - x)))
    M = m_ * ss(.012, .018, zz) * ss(.032, .024, x)
    ch1 = ss(.0024, .0010, np.abs(zz - (.002 - .25 * (.022 - x)))) * ss(.020, .014, x) * ss(.018, .022, a)
    ch2 = ss(.0026, .0010, np.abs(zz - (-.0085 - .30 * (.022 - x)))) * ss(.018, .012, x) * ss(.014, .020, a)
    k = np.where(face, np.clip(np.maximum(M, np.maximum(ch1, ch2)) * (1 + .4 * nz2), 0, 1), k)
    lite = np.where(face, np.clip(ss(.031, .037, x) * ss(.000, -.006, zz) + (reg == "jaw") * .9 + (reg == "pad") * .55, 0, 1), 0)
    rim = np.zeros(n)
    for sg in (-1, 1):
        e = np.linalg.norm(q - A(EYE) * A([1, sg, 1]), axis=1)
        rim = np.maximum(rim, ss(.0165, .0135, e))
    lite = np.maximum(lite, .75 * rim * face)
    c = c * (1 - lite[:, None]) + pale * lite[:, None]
    br = (reg == "bridge") * ss(.028, .036, x)
    c = c * (1 - .5 * br[:, None]) + A([.33, .15, .065]) * .5 * br[:, None]
    ow = (reg == "nose")
    c[ow] = (.17, .10, .062)
    ml = mouth(q)
    k = np.where(face, np.maximum(k, ss(.0021, .0009, ml)), k)
    k = np.clip(k, 0, 1) * .94
    c = c * (1 - k[:, None]) + dark * k[:, None]
    tip = np.where(reg == "toe", .1, np.where(trunk | leg | tl, .75, .4)) * (1 - .7 * under) * (1 - lite)
    return np.clip(c, .004, 1), np.clip(tip, 0, 1), reg, under


_line = []


def mouth_line(P, j):
    """the dark line from the nose down to the mouth and along the mouth to both sides, laid on the skin (space of the head, left half). The head is rigid: once is enough"""
    if not _line:
        G = Field([p for p in P if p[0] == "head"], .0014)
        L = A([(.046, 0, -.0082), (.046, 0, -.0120), (.045, 0, -.0162), (.0435, .0030, -.0186), (.0405, .0070, -.0197), (.0365, .0108, -.0192), (.0315, .0138, -.0176), (.0265, .0158, -.0158)])
        L = np.vstack([a + (b - a) * k / 4 for a, b in zip(L[:-1], L[1:]) for k in range(4)] + [L[-1:]])
        R, h = head_frame(j), A(j["head"])
        X = h + L @ R.T * HS
        for _ in range(12):
            X = X - G.grad(X, .002) * np.clip(G.at(X), -.004, .004)[:, None]
        X = (X - h) @ R / HS
        X[:9, 1] = 0
        _line.append(X)
    return _line[0]


def mouth(q):
    """distance to that line, in space, both halves"""
    L = _line[0]
    q = q * A([1, 0, 1]) + np.abs(q) * A([0, 1, 0])
    d = np.full(len(q), 1.0)
    n = np.where((q[:, 0] > .015) & (q[:, 2] < .004))[0]
    for b, e in zip(L[:-1], L[1:]):
        u = np.clip(((q[n] - b) @ (e - b)) / max((e - b) @ (e - b), 1e-12), 0, 1)
        d[n] = np.minimum(d[n], np.linalg.norm(q[n] - b - u[:, None] * (e - b), axis=1))
    return d


EYE = (.0243, .0152, .0050)
EAX = (.86, .47, .14)                                                  # where the opening of the lids looks
LOOK = (.93, .27, .34)                                                 # where the eye looks: more to the front than its lids, up at the dot
RE = .0104


def flow(P, idx, X, reg, j):
    """direction in which the hair lies"""
    T = np.zeros_like(X)
    R = head_frame(j)
    nose = A(j["head"]) + R @ A([.055, 0, -.002]) * HS
    sp = unit(A(j["pel"]) - A(j["wit"]))
    for i in np.unique(idx):
        m = idx == i
        r, k, d = P[i][1], P[i][2], P[i][3]
        if r in ("chest", "belly", "rump", "back", "shoulder", "thigh"):
            v = sp * 1.0 + A([0, 0, -.38])
            if r == "thigh":
                v = sp * .8 + A([0, 0, -.75])
            T[m] = v
        elif r in ("neck", "throat"):
            T[m] = unit(A(j["wit"]) - A(j["head"])) + A([0, 0, -.2])
        elif k == "cone" and r in ("foreleg", "shank", "hock", "tail"):
            T[m] = unit(d[1] - d[0]) + (A([-.25, 0, -.1]) if r != "tail" else 0)
        elif r in ("paw", "toe", "elbowpoint"):
            T[m] = (unit(d[1] - d[0]) if k == "cone" else d[1][:, 0]) if r != "elbowpoint" else (-.6, 0, -.8)
        else:
            v = X[m] - nose
            T[m] = v / np.linalg.norm(v, axis=1, keepdims=True) + (R @ A([0, 0, -.25]) if r in ("cheek", "jaw") else 0)
    return T / np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)


def blur(X, T, cell=.009):
    """neighbours agree on the direction: average over small cells, three shifted grids"""
    S = np.zeros_like(T)
    for o in (0, .33, .66):
        k = np.floor(X / cell + o).astype(np.int64)
        k = k[:, 0] * 73856093 ^ k[:, 1] * 19349663 ^ k[:, 2] * 83492791
        _, inv = np.unique(k, return_inverse=True)
        for a in range(3):
            S[:, a] += (np.bincount(inv, T[:, a]) / np.bincount(inv))[inv]
    return S / np.maximum(np.linalg.norm(S, axis=1, keepdims=True), 1e-9)


def hair_mat(name="CAT_FUR"):
    n = NT(name)
    hi = n.new("HairInfo")
    s, r = hi.outputs["Intercept"], hi.outputs["Random"]
    col = n.new("Attribute", None, attribute_name="col")
    tip = n.new("Attribute", None, attribute_name="tip").outputs["Fac"]
    c = n.mix(n.rng(s, 0, .38), n.mix(1, col.outputs[0], (.45, .42, .40), "MULTIPLY"), col.outputs[0])
    c = n.mix(n.mul(n.rng(s, .60, .92), tip), c, (.020, .015, .012))
    c = n.mix(.6, c, n.mix(1, c, n.ramp(r, [(0, .55), (1, 1.5)]), "MULTIPLY"))
    b = n.new("BsdfHairPrincipled", None, model="CHIANG", parametrization="COLOR")
    n.set(b.inputs["Color"], c)
    n.set(b.inputs["Roughness"], .30)
    n.set(b.inputs["Radial Roughness"], .45)
    n.set(b.inputs["Coat"], 0.0)
    n.set(b.inputs["IOR"], 1.55)
    if "Random Roughness" in b.inputs:
        n.set(b.inputs["Random Roughness"], .3)
    return n.surf(b)


def strands(name, Q, r0, r1, mat, parent, col=None, tip=None):
    n, k = Q.shape[:2]
    c = bpy.data.hair_curves.new(name)
    c.add_curves([k] * n)
    c.points.foreach_set("position", Q.astype(np.float32).ravel())
    u = np.linspace(0, 1, k)[None]
    r = (np.reshape(r0, (-1, 1)) * (1 - u ** 1.5) + np.reshape(r1, (-1, 1)) * u ** 1.5) * np.ones((n, k))
    c.points.foreach_set("radius", r.astype(np.float32).ravel())
    if col is not None:
        c.attributes.new("col", "FLOAT_COLOR", "CURVE").data.foreach_set("color", np.c_[col, np.ones(n)].astype(np.float32).ravel())
    if tip is not None:
        c.attributes.new("tip", "FLOAT", "CURVE").data.foreach_set("value", np.asarray(tip, np.float32))
    c.materials.append(mat)
    o = bpy.data.objects.new(name, c)
    link(o, parent)
    return o


def grow(X, N, T, L, lift, rs, k=6, curl=.0, clump=.35):
    """strands: leave the skin steeply, then lie down along the flow"""
    n = len(X)
    W = np.stack([fbm(X * 95, 2, 3 + a) for a in range(3)], -1)      # locks
    W2 = np.stack([fbm(X * 260, 1, 13 + a) for a in range(3)], -1)
    T = T - N * (T * N).sum(1, keepdims=True)
    T = T / np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
    T = T + clump * W + clump * .5 * W2 + rs.normal(0, .13, (n, 3))
    T = T - N * (T * N).sum(1, keepdims=True)
    T = T / np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
    li = np.clip(lift * (1 + .35 * W[:, 0] + rs.normal(0, .16, n)), .04, 1.4)
    Q = np.zeros((n, k, 3))
    p = X - N * np.minimum(.0006, np.asarray(L) * .06)[:, None]          # short hair must not start deeper than it rises
    Q[:, 0] = p
    for i in range(1, k):
        u = (i - .5) / (k - 1)
        a = li * (1.35 - .85 * u)
        d = T * np.cos(a)[:, None] + N * np.sin(a)[:, None] + A([0, 0, -.10 * u])
        p = p + d * (L / (k - 1))[:, None]
        Q[:, i] = p
    return Q


# ---------------------------------------------------------------- ears and eyes
def ear(j, s, n=26, m=22):
    R = head_frame(j)
    hd = A(j["head"])
    B = hd + R @ A([-.0070, s * .0215, .0205]) * HS
    ax = R @ unit([.10, s * .25, .96])                                # upwards, a little outwards, turned forwards: she listens
    op = unit(R @ A([.66, s * .75, .02]))
    op = unit(op - ax * (op @ ax))
    wd = np.cross(ax, op)
    v, p = np.meshgrid(np.linspace(0, 1, n), np.linspace(-1, 1, m), indexing="ij")
    w = .0255 * (1 - v ** 1.75) ** .72 + .0007
    an = 1.50 - .55 * v
    x, d = w * np.sin(p * an) / np.sin(an.clip(0, 1.5)), w * .92 * (np.cos(p * an) - np.cos(an))
    H = .061 * v
    X = B + ax * H[..., None] + wd * x[..., None] - op * (d - .005 + .013 * v * v * -1)[..., None] - ax * ((np.abs(p) ** 3 * .006) * (1 - v))[..., None]
    a, b = np.gradient(X, axis=0), np.gradient(X, axis=1)
    N = np.cross(a, b)
    N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)
    if (N * -op).sum() < 0:
        N = -N                                                        # N looks to the back of the ear
    return X, N, v, p, ax, op, wd


NZ = (.0014, -.0086)                                                    # upper and lower end of the mirror of the nose


def nose_w(v):
    """half its width, from the upper edge (0) to the point below (1)"""
    v = np.clip(v, 0, 1)
    return .0008 + .0047 * (1 - v ** 2.4) ** .75 * (.70 + .30 * np.sqrt(np.clip(v / .22, 0, 1)))


def nose(F, R, hd, n=45, m=41):
    """the mirror of the nose: a soft triangle with two comma-shaped slits, laid on the skin. Points, faces, colours"""
    v, u = np.meshgrid(np.linspace(0, 1, n), np.linspace(-1, 1, m), indexing="ij")
    z, y = NZ[0] + (NZ[1] - NZ[0]) * v, u * nose_w(v)
    G = lambda x: F.at((hd + np.stack([x, y, z], -1).reshape(-1, 3) @ R.T * HS)).reshape(n, m)
    x, on = np.full((n, m), .060), np.ones((n, m), bool)
    for _ in range(120):                                              # from the front until it meets the skin
        on &= G(x) > 0
        x = np.where(on, x - .0003, x)
    for _ in range(3):                                                # soft, the skin has a coarse grid
        w = np.pad(x, 1, mode="edge")
        x = (w[1:-1, 1:-1] * 2 + w[:-2, 1:-1] + w[2:, 1:-1] + w[1:-1, :-2] + w[1:-1, 2:]) / 6
    ed = np.minimum(1 - np.abs(u), np.minimum(v * 2.2, (1 - v) * 2.2))
    a = np.abs(y)
    d = np.full((n, m), 1.0)
    L = A([(.0017, -.0050), (.0027, -.0053), (.0038, -.0043), (.0045, -.0026)])
    for b, e in zip(L[:-1], L[1:]):
        t = np.clip(((a - b[0]) * (e - b)[0] + (z - b[1]) * (e - b)[1]) / ((e - b) @ (e - b)), 0, 1)
        d = np.minimum(d, np.hypot(a - b[0] - t * (e - b)[0], z - b[1] - t * (e - b)[1]))
    mid = np.exp(-(a / .00035) ** 2) * ss(-.0035, -.0060, z)
    x = x + .0019 * ss(0, .40, ed) - .0003 + .0003 * np.exp(-((d - .0011) / .0005) ** 2) - .0014 * np.exp(-(d / .00060) ** 2) - .0005 * mid
    c = A([.165, .108, .098]) * (1 + .10 * vnoise(np.stack([y, z, y * 0], -1).reshape(-1, 3) * 900, 3).reshape(n, m, 1))
    k = np.clip(ss(.00095, .00045, d) + .7 * mid + .55 * ss(.22, .02, ed), 0, 1)[..., None]
    c = c * (1 - k) + A([.010, .006, .005]) * k
    i, j = (q.ravel() for q in np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij"))
    return hd + np.stack([x, y, z], -1).reshape(-1, 3) @ R.T * HS, np.stack([i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j], -1), c.reshape(-1, 3)


def lids(R, hd, s, n=96, m=22, o=1.0):
    """upper and lower lid as one ring on a shell round the ball. The opening is a slanted almond that covers a little of the iris above and below.
    Points, faces, colours, and for the short hairs: normals, direction away from the opening, distance from the edge in metres"""
    ax = R @ unit(A(EAX) * A([1, s, 1]) * .65 + A(LOOK) * A([1, s, 1]) * .35)             # half way between the head and the look: lids follow the eye
    M = frame_of(ax, R[:, 2])
    ou, up = s * M[:, 1], M[:, 2]
    if ou @ (R[:, 1] * s) < 0:
        ou = -ou
    a = math.radians(11)
    ou, up = ou * math.cos(a) + up * math.sin(a), up * math.cos(a) - ou * math.sin(a)      # the outer corner is higher
    p = np.linspace(0, 2 * math.pi, n + 1)[:-1]
    lo, hi = np.zeros(n), np.full(n, 1.2)
    for _ in range(40):
        r = (lo + hi) / 2
        x, y = r * np.cos(p), r * np.sin(p)
        inside = np.abs(y) < np.where(y > 0, .55, .62) * o * np.clip(1 - (np.abs(x) / np.where(x > 0, .86, .84)) ** 1.9, 0, 1) ** .84
        lo, hi = np.where(inside, r, lo), np.where(inside, hi, r)
    t0 = np.arcsin(np.clip(lo, 0, .985))
    w = np.linspace(0, 1, m) ** 1.6
    th = t0[:, None] + (math.radians(104) - t0[:, None]) * w
    arc = (th - t0[:, None]) * RE * HS
    rad = RE * HS * (1.002 + .045 * np.sqrt(np.clip(1 - (1 - np.clip(arc / .0009, 0, 1)) ** 2, 0, 1)))
    c0 = hd + R @ (A(EYE) * A([1, s, 1])) * HS
    di = ou * np.cos(p)[:, None] + up * np.sin(p)[:, None]
    N = ax * np.cos(th)[..., None] + di[:, None] * np.sin(th)[..., None]
    T = -ax * np.sin(th)[..., None] + di[:, None] * np.cos(th)[..., None]
    k = ss(.0021, .0012, arc)[..., None]
    c = A([.085, .060, .044]) * (1 - k) + A([.012, .008, .007]) * k
    i, j = (q.ravel() for q in np.meshgrid(np.arange(n), np.arange(m - 1), indexing="ij"))
    f = np.stack([i * m + j, i * m + j + 1, (i + 1) % n * m + j + 1, (i + 1) % n * m + j], -1)
    return (c0 + N * rad[..., None]).reshape(-1, 3), f, c.reshape(-1, 3), N.reshape(-1, 3), T.reshape(-1, 3), arc.ravel()


def eye_mat():
    n = NT("CAT_EYE")
    wx, wy = n.new("Value"), n.new("Value")
    for k, o in enumerate((wx, wy)):
        move.num(o.outputs[0], "default_value", lambda t, k=k: motion.pupil(t)[k])
    x, y, z = n.sep(n.obj())
    x, y, z = (n.m1("DIVIDE", q, RE * HS) for q in (x, y, z))
    pu = n.m1("SQRT", n.add(n.m1("POWER", n.m1("DIVIDE", x, wx.outputs[0]), 2), n.m1("POWER", n.m1("DIVIDE", y, wy.outputs[0]), 2)))
    ri = n.m1("SQRT", n.add(n.mul(x, x), n.mul(y, y)))
    a = n.m1("ARCTAN2", y, x)
    fib = n.noise(1, 3, .6, v=n.comb(n.mul(a, 9), n.mul(ri, 2.5), 0))
    c = n.mix(n.rng(ri, .60, .90), (.42, .30, .055), (.20, .235, .070))
    c = n.mix(n.rng(fib, .35, .65), n.mix(1, c, (.6, .6, .6), "MULTIPLY"), c)
    c = n.mix(n.rng(pu, .97, 1.03, 1, 0), c, (.0015, .0015, .0015))
    c = n.mix(n.rng(ri, .90, .95), c, (.012, .010, .009))
    b = n.bsdf(Base_Color=c, Roughness=.35, Coat_Weight=1.0, Coat_Roughness=.01, Coat_IOR=1.45)
    return n.surf(b)


def build(sc, t, q="draft"):
    rs = np.random.RandomState(77)
    J0 = solve(CROUCH)
    P0 = muscles(J0)
    mouth_line(P0, J0)
    j, off, up = pose(t)
    P = muscles(j)
    R = head_frame(j)
    hd = A(j["head"])
    root = empty("CAT", ORIGIN)
    root.matrix_world = Matrix.Translation(Vector(ORIGIN + off)) @ Matrix(((-1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
    cuts = [(hd + R @ (A(EYE) * A([1, s, 1]) + unit(A(EAX) * A([1, s, 1])) * .0090) * HS, .0096 * HS, .0020) for s in (-1, 1)]
    F = Field(P, .0017 if q == "still" else .0024, cuts)
    V, Fa = F.mesh()
    sk = NT("CAT_SKIN")
    c = sk.new("Attribute", None, attribute_name="skin").outputs[0]
    sm = sk.surf(sk.bsdf(Base_Color=c, Roughness=.55))
    qh = (V - hd) @ R / HS
    col = np.tile(A([.050, .036, .028]), (len(V), 1))
    e = np.min([np.linalg.norm(qh - A(EYE) * A([1, s, 1]), axis=1) for s in (-1, 1)], 0)
    col[e < .0135] = (.006, .005, .005)
    col[mouth(qh) < .0014] = (.010, .007, .006)
    mesh("cat_skin", V, Fa, sm, True, root, attrs={"skin": col})
    # hair
    dens = 1.25e6 if q == "still" else .8e6
    idx, loc = local_roots(P0, dens, rs)
    X0 = placed(P0, idx, loc)
    F0 = F if t < 9.05 else Field(P0, .003)
    keep = F0.at(X0) > np.where(np.isin(np.array([p[0] for p in P0])[idx], ["trunk", "neck", "foreL", "foreR", "hindL", "hindR"]), -.0185, -.0095)      # roots deep inside another muscle never see light
    idx, loc, X0 = idx[keep], loc[keep], X0[keep]
    Y = X0.copy()                                                     # the same number of hairs everywhere: thin out where muscles overlap
    for _ in range(6):
        Y = Y - F0.grad(Y) * np.clip(F0.at(Y), -.005, .005)[:, None]
    lot = rs.rand(len(Y))
    dn = np.zeros(len(Y))
    for o in (0, .5):
        k = np.floor(Y / .006 + o).astype(np.int64)
        k = k[:, 0] * 73856093 ^ k[:, 1] * 19349663 ^ k[:, 2] * 83492791
        _, inv, cnt = np.unique(k, return_inverse=True, return_counts=True)
        dn += cnt[inv] / 2
    want = np.median(dn) * .8
    keep = lot < want / np.maximum(dn, 1)
    idx, loc, X0 = idx[keep], loc[keep], X0[keep]
    col, tip, reg, under = coat(P0, idx, X0, J0)
    X = placed(P, idx, loc)
    for _ in range(5):
        X = X - F.grad(X) * np.clip(F.at(X), -.004, .004)[:, None]
    ok = np.abs(F.at(X)) < .0012
    qh = (X - hd) @ R / HS
    eyew, away = np.full(len(X), 1.0), np.zeros_like(X)               # distance from the axis of the nearer eye, and the way out of it
    for s in (-1, 1):                                                 # no hair on the eye, the lids, the mirror of the nose
        a = unit(A(EAX) * A([1, s, 1]))
        d = qh - A(EYE) * A([1, s, 1])
        h = d @ a
        w = d - h[:, None] * a
        ok &= ~((np.linalg.norm(w * A([1, 1, 1.12]), axis=1) < .0089) & (h > 0))
        l = np.where(h > -.002, np.linalg.norm(w, axis=1), 1.0)
        n_ = l < eyew
        eyew[n_], away[n_] = l[n_], (w[n_] / np.maximum(l[n_], 1e-6)[:, None]) @ R.T
    v = (qh[:, 2] - NZ[0]) / (NZ[1] - NZ[0])
    ok &= ~((qh[:, 0] > .034) & (v > .02) & (v < 1) & (np.abs(qh[:, 1]) < nose_w(v) - .0002))
    ml = mouth(qh)
    ok &= ml > .0005
    X, idx, col, tip, reg, ml, eyew, away = X[ok], idx[ok], col[ok], tip[ok], reg[ok], ml[ok], eyew[ok], away[ok]
    eyew = np.where(np.isin(reg, ["skull", "cheek", "brow", "pad", "bridge", "nose"]), eyew, 1.0)
    N = F.grad(X, .003)
    T = flow(P, idx, X, reg, j)
    T = T + away * (2.2 * ss(.0175, .0100, eyew))[:, None]            # round the eye the hair leaves it
    T = blur(X, T, .006)
    L = np.array([LENG[r] for r in reg]) * (1 + .18 * fbm(X * 40, 2, 9)) * rs.uniform(.62, 1.12, len(X)) * (.35 + .65 * ss(.0005, .0045, ml)) * (.42 + .58 * ss(.0090, .0200, eyew))
    lf = np.where(np.isin(reg, ["tail"]), .62, np.where(np.isin(reg, ["belly", "chest", "throat", "neck"]), .52, .40))
    lf = np.where(np.isin(reg, ["paw", "hock", "pad", "bridge", "skull", "brow", "nose"]), .36, lf)
    lf = np.where(np.isin(reg, ["toe", "pad", "bridge", "nose"]), .46, lf)
    Q = grow(X, N, T, L, lf, rs)
    if True:                                                          # nothing goes through the windowsill
        on = Q[..., 1] < EDGE - .002
        Q[..., 2] = np.where(on & (Q[..., 2] < .0010), .0010 + .0006 * rs.rand(*Q.shape[:2]), Q[..., 2])
        Q[..., 1] = np.where(~on & (Q[..., 2] < .004) & (Q[..., 1] < EDGE + .0025), EDGE + .0025, Q[..., 1])
    fm = hair_mat()
    strands("cat_fur", Q, .000055, .000012, fm, root, col, tip)
    print("cat: hairs", len(Q), flush=True)
    # nose
    nm = NT("CAT_NOSE")
    c = nm.new("Attribute", None, attribute_name="skin").outputs[0]
    nm = nm.surf(nm.bsdf(Base_Color=c, Roughness=.62, Normal=nm.bump(nm.noise(1500, 2), .00018)))
    v_, f_, c_ = nose(F, R, hd)
    mesh("cat_nose", v_, f_, nm, True, root, attrs={"skin": c_})
    # ears
    em = NT("CAT_EAR")
    ec = (.17, .075, .052)
    es = em.surf(em.mixs(.62, em.sh("BsdfDiffuse", Color=ec), em.sh("BsdfTranslucent", Color=(.62, .22, .13))))
    for s in (-1, 1):
        E, EN, v, p, ax, op, wd = ear(j, s)
        n, m = E.shape[:2]
        i, k = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij")
        i, k = i.ravel(), k.ravel()
        o = mesh("cat_ear", E.reshape(-1, 3), np.stack([i * m + k, i * m + k + 1, (i + 1) * m + k + 1, (i + 1) * m + k], -1), es, True, root)
        def on(vv, pp):
            a, b = vv * (n - 1), (pp + 1) / 2 * (m - 1)
            i0, k0 = np.clip(a.astype(int), 0, n - 2), np.clip(b.astype(int), 0, m - 2)
            fa, fb = (a - i0)[:, None], (b - k0)[:, None]
            f_ = lambda Z: (Z[i0, k0] * (1 - fa) + Z[i0 + 1, k0] * fa) * (1 - fb) + (Z[i0, k0 + 1] * (1 - fa) + Z[i0 + 1, k0 + 1] * fa) * fb
            return f_(E), f_(EN)
        k_ = 8500 if q == "still" else 5000                          # short and sparse: light from behind comes through
        vv, pp = 1 - np.sqrt(rs.rand(k_)), rs.uniform(-1, 1, k_)
        X_, N_ = on(vv, pp)
        thumb = ss(.55, .25, np.hypot((vv - .38) / .55, pp / .8))
        c_ = A([.045, .032, .024]) * (1 - thumb[:, None]) + A([.30, .21, .13]) * thumb[:, None]
        Q_ = grow(X_, N_, np.tile(ax, (k_, 1)), rs.uniform(.0028, .0052, k_), np.full(k_, .30), rs, clump=.2)
        strands("cat_ear_back", Q_, .00005, .000012, fm, root, c_, np.full(k_, .4))
        k_ = 1900                                                     # pale long hairs across the opening, from the front edge
        vv, pp = rs.uniform(.02, .72, k_) ** 1.2, -s * (1 - .55 * rs.rand(k_) ** 1.6)
        pp = np.where(rs.rand(k_) < .25, -pp, pp)
        X_, N_ = on(vv, pp)
        D = ax * .75 + op * .55 - wd * np.sign(pp)[:, None] * .75
        Q_ = grow(X_, -N_, D, rs.uniform(.007, .015, k_), np.full(k_, .55), rs, clump=.25)
        strands("cat_ear_in", Q_, .00005, .000012, fm, root, np.tile(A([.52, .43, .31]), (k_, 1)), np.zeros(k_))
        k_ = 1400                                                     # rim
        vv, pp = rs.uniform(0, 1, k_), np.sign(rs.rand(k_) - .5) * .985
        X_, N_ = on(vv, pp)
        Q_ = grow(X_, N_, np.tile(ax, (k_, 1)) * .8 + wd * np.sign(pp)[:, None] * .5, rs.uniform(.0022, .0042, k_), np.full(k_, .15), rs, clump=.2)
        strands("cat_ear_rim", Q_, .00005, .000012, fm, root, np.tile(A([.16, .115, .08]), (k_, 1)), np.full(k_, .3))
        # lids with short pale hair, their edge is bare and dark
        v_, f_, c_, N_, T_, arc = lids(R, hd, s)
        mesh("cat_lid", v_, f_, sm, True, root, attrs={"skin": c_})
        k_ = 2600
        i, a, b = rs.randint(0, len(f_), k_), rs.rand(k_, 1), rs.rand(k_, 1)
        mix = lambda Z: (Z[f_[i, 0]] * (1 - a) + Z[f_[i, 1]] * a) * (1 - b) + (Z[f_[i, 3]] * (1 - a) + Z[f_[i, 2]] * a) * b
        ar = mix(arc[:, None])[:, 0]
        g_ = (ar > .0013) & (ar < .0115)
        X_, N_, T_, ar = mix(v_)[g_], mix(N_)[g_], mix(T_)[g_], ar[g_]
        pal = (.35 + .65 * ss(.0012, .0045, ar))[:, None]
        Q_ = grow(X_, N_, T_, rs.uniform(.0020, .0034, len(X_)) * (.55 + .45 * pal[:, 0]), np.full(len(X_), .50), rs, clump=.2)
        strands("cat_lid_fur", Q_, .00005, .000012, fm, root, (A([.27, .195, .125]) * pal + A([.035, .026, .020]) * (1 - pal)), np.full(len(X_), .2))
        # eye
        ec_ = hd + R @ (A(EYE) * A([1, s, 1])) * HS
        axe = R @ unit(A(LOOK) * A([1, s, 1]))
        M = frame_of(axe, R[:, 2])
        prof = [(math.sin(a) * RE * HS, math.cos(a) * RE * HS + .0020 * math.exp(-(a / .45) ** 2)) for a in np.linspace(0, math.pi * .62, 26)]
        ob = lathe("cat_eye", prof, eye_mat() if s == -1 else bpy.data.materials["CAT_EYE"], 48, root)
        ob.matrix_local = Matrix.Translation(Vector(ec_)) @ Matrix(np.stack([M[:, 1], M[:, 2], M[:, 0]], 1).tolist()).to_4x4()
    # whiskers
    W = []
    for s in (-1, 1):
        for i in range(11):
            r_, c_ = i % 4, i // 4
            a = hd + R @ A([.0400 - .0042 * r_, s * (.0130 + .0008 * r_), -.0085 - .0034 * c_]) * HS
            d = R @ unit([1.05 - .26 * r_ + rs.normal(0, .05), s * 1.0, .20 - .17 * c_ + rs.normal(0, .05)])      # forward: she hunts
            L_ = rs.uniform(.050, .074)
            u = np.linspace(0, 1, 9)[:, None]
            W.append(a + d * L_ * u + (R @ A([-.35, 0, -.35])) * L_ * .26 * u ** 2)
        for i in range(4):
            a = hd + R @ A([.026 - .003 * i, s * (.0105 + .002 * i), .0205]) * HS
            d = R @ unit([.35, s * .35, 1])
            u = np.linspace(0, 1, 9)[:, None]
            W.append(a + d * .032 * u + (R @ A([-.6, s * .3, -.2])) * .012 * u ** 2)
    wm = NT("WHISKER")
    wb = wm.new("BsdfHairPrincipled", None, model="CHIANG", parametrization="COLOR")
    wm.set(wb.inputs["Color"], (.86, .83, .78))
    wm.set(wb.inputs["Roughness"], .2)
    strands("cat_whisker", np.array(W), .00016, .00003, wm.surf(wb), root)
    return root
