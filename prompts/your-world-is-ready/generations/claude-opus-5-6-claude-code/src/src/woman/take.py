"""take.py: how she moves, 4.9 s to the end of the kitchen.  numbers(t) -> the same dict as a key of pose.py, at(t) -> joints.  numpy only, depends on t alone.
The four approved poses are passed exactly: type until 5.9, click 6.75, push and the lid 7.36 to 8.5 (track.json, hand on the lid), up 9.45.
Order inside every movement: pelvis, chest, shoulder, elbow, hand, fingers, head. The rise and the fall of the hands are curves measured from motion capture (CMU 56_02, 20.8 s, right hand):
the elbow bends first, the hand is fast early and arrives slowly, the right one leads by a tenth of a second; on the way down the elbows give way first, then everything falls."""
import json, math, os
import numpy as np
from woman import pose, touch
from woman.pose import solved, track, blend, mat, frame, fingers, skel

RISE = np.array([-361, -355, -321, -259, -178, -97, -32, 17, 58, 91, 117, 135, 144, 150, 152, 152.]); RISE = (RISE - RISE[0]) / (RISE[-1] - RISE[0])          # every .1 s
FALL = np.array([77, 71, 45, 2, -53, -111, -159, -204, -250, -296, -331, -351, -363, -370, -377, -377.]); FALL = (FALL[0] - FALL) / (FALL[0] - FALL[-1])
CLICK, SHUT0, SHUT1, TOP = 6.75, 7.45, 8.25, 9.45
ARMS = 9.38                                                              # arms are up; from there they only push on, slowly


def ss(x): x = np.clip(x, 0, 1); return x * x * x * (x * (6 * x - 15) + 10)
def go(t, a, b, p=1.0):
    """0 before a, 1 after b, speed and acceleration start and end at nothing; p < 1: fast early, slow arrival"""
    return float(ss(np.clip((t - a) / (b - a), 0, 1) ** p))
def bell(t, a, m, b): return go(t, a, m) * (1 - go(t, m, b))


def cub(xs, ys, x):
    """smooth curve through points (monotone tangents), constant outside"""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float); y2 = ys if ys.ndim > 1 else ys[:, None]; x = float(np.clip(x, xs[0], xs[-1])); d = np.diff(y2, axis=0) / np.diff(xs)[:, None]; m = np.zeros_like(y2); h = np.diff(xs)
    a, b = d[:-1], d[1:]; w1, w2 = (2 * h[1:] + h[:-1])[:, None], (h[1:] + 2 * h[:-1])[:, None]; m[1:-1] = np.where(a * b > 0, (w1 + w2) / (w1 / np.where(a == 0, 1, a) + w2 / np.where(b == 0, 1, b)), 0); m[0], m[-1] = d[0] * (ys.ndim > 1), d[-1] * (ys.ndim > 1)
    i = int(min(np.searchsorted(xs, x, side="right") - 1, len(xs) - 2)); u = (x - xs[i]) / h[i]; o = (2 * u ** 3 - 3 * u * u + 1) * y2[i] + (u ** 3 - 2 * u * u + u) * h[i] * m[i] + (-2 * u ** 3 + 3 * u * u) * y2[i + 1] + (u ** 3 - u * u) * h[i] * m[i + 1]; return o if ys.ndim > 1 else float(o[0])


def wob(t, seed, amp, base=.23):
    """a slow drift that never repeats inside the film: what a sitting body does when it does nothing"""
    r = np.random.default_rng(seed); f = base * np.array([1, 1.71, 2.93, 4.7]); return float(amp * (np.array([.55, .3, .18, .07]) * np.sin(6.283 * f * t + r.uniform(0, 6.283, 4))).sum())


def breath(t):
    """quiet breath of 3.9 s, in a little faster than out, zero at the click; the deep one of the yawn lies in the poses"""
    x = (t - CLICK) / 3.9 * 6.283; q = math.sin(x + .35 * math.sin(x)); return q * (1 - .8 * go(t, 8.35, 8.9) + .8 * go(t, 10.7, 11.4))


def quake(t):
    """the small shake at the top of the stretch: grows, dies"""
    e = go(t, 9.52, 9.70) * (1 - go(t, 9.78, 10.06)); return e * math.sin(6.283 * 8.3 * (t - 9.5) + .6 * math.sin(6.283 * 3.1 * t)), e * math.sin(6.283 * 7.1 * (t - 9.5) + 1.1)


UPN = None
END = None
STRAIGHT = fingers(i=(4, 9, 16, 9), m=(4, 3, 18, 9), r=(4, -4, 18, 9), p=(4, -12, 16, 9), t=(-8, 10, 0, 6, 8))
OPEN = fingers(i=(8, 6, 26, 14), m=(12, 1, 30, 16), r=(16, -4, 32, 18), p=(20, -11, 32, 16), t=(-4, 6, 0, 8, 10))
LOOSE = fingers(i=(15, 1, 16, 7), m=(20, 0, 21, 9), r=(24, -1, 24, 10), p=(27, -3, 24, 10), t=(4, 0, 0, 10, 12))                # what a hand does when nobody tells it anything: every finger a little more bent than the one before
HOOK = fingers(i=(12, 5, 24, 12), m=(14, 1, 26, 14), r=(18, -4, 30, 16), p=(20, -10, 30, 16), t=(-6, 6, 0, 8, 10))


def M(n, s): return mat(frame(np.array(n["y" + s], float), np.array(n["z" + s], float)), n["w" + s])


def setup():
    """clasped hands of the approved pose, as a frame between the wrists and each hand in it; and how she sits afterwards"""
    global UPN, END
    if UPN is not None: return
    n = solved("up"); c = (np.array(n["wR"]) + np.array(n["wL"])) / 2; C = mat(np.eye(3), c); UPN = dict(n=n, C=C, R=np.linalg.inv(C) @ M(n, "R"), L=np.linalg.inv(C) @ M(n, "L"))
    s = solved("shut"); END = {**s, "hip": (-.055, -.636, .551), "pelvis": (0, 9, 1), "lumbar": (0, 2, 0), "chest": (1, -21, 1), "neck": (2, -25, 0), "head": (-5, -6, 3), "jaw": 2., "shut": 0., "shR": (.004, .016, -.004), "shL": (.004, .016, -.006)}


def lidhand(t):
    q = track(touch.shut(t)); return mat(frame(np.array(q["yR"]), np.array(q["zR"])), q["wR"]), q["fR"]


# the right hand on the lid: how far it is turned on its finger pads (degrees), how far it then moves along the lid and off it (mm)
TURN = ([7.45, 7.6, 7.75, 7.9, 8.0, 8.1, 8.2, 8.3], [0., 3, 10, 21, 27, 25, 19, 16])
ALONG = ([7.45, 7.6, 7.75, 7.9, 8.0, 8.1, 8.2, 8.3], [0., 4, 8, 10, 10, 10, 10, 10])
OFF = ([7.45, 7.6, 7.75, 7.9, 8.0, 8.1, 8.2, 8.3], [0., 1, 3, 5, 4, 3, 2.6, 2.6])


def pads(H, F): return pose.tips({"armR": pose.HR.fingers(F, H)}, "R")[1:]


def turned(t):
    """the hand on the lid, turned on its finger pads: the fingers point more and more to the left so that the wrist stays straight while the elbow keeps out of the table.
    When the lid lands (8.25) the fingers give 3 mm, the wrist sinks 1 cm and comes back. The base joints of the fingers are bent so that every pad keeps its distance to the lid"""
    m, F = lidhand(t); a = cub(*TURN, t); k = touch.shut(t); S, N = touch.lidframe(k); p0 = pads(m, F); c = p0[:3].mean(0); want = (p0 - touch.HINGE) @ N; R = skel.rot(-N, a)[:3, :3]; o = m.copy(); o[:3, :3] = R @ m[:3, :3]
    o[:3, 3] = c + R @ (m[:3, 3] - c) + (S * cub(*ALONG, t) - N * cub(*OFF, t)) * .001; g = press(t)
    if g > 1e-4:
        c = o[:3, 3] + o[:3, :3] @ [.012, .072, -.014]; q = skel.rot(o[:3, 0], -SINK * g)[:3, :3]; o[:3, :3] = q @ o[:3, :3]; o[:3, 3] = c + q @ (o[:3, 3] - c) + np.array([0, 0, -.0025]) * g          # round the ball of the hand, which lies on the edge
    return o, seat(o, F, want, N) if (a > .01 or g > 1e-4) else F


SINK = -6.5


def press(t): return go(t, 8.22, 8.31) * (1 - go(t, 8.30, 8.50, .9))


def seat(H, F, want, N):
    """bend every finger at its base until its pad has the wanted distance along N"""
    F = {k: tuple(v) for k, v in F.items()}; b = np.zeros(4)
    def at_(b): return (pads(H, {**F, **{"pp%d" % (i + 2): (F["pp%d" % (i + 2)][0] + b[i],) + tuple(F["pp%d" % (i + 2)][1:]) for i in range(4)}, **{"mp%d" % (i + 2): (F["mp%d" % (i + 2)][0] + .3 * b[i],) + tuple(F["mp%d" % (i + 2)][1:]) for i in range(4)}}) - touch.HINGE) @ N - want
    e = at_(b)
    for _ in range(4): d = (at_(b + 1.) - e); b = np.clip(b - e / np.where(abs(d) < 2e-5, 2e-5, d), -45, 45); e = at_(b)
    return {**F, **{"pp%d" % (i + 2): (F["pp%d" % (i + 2)][0] + b[i],) + tuple(F["pp%d" % (i + 2)][1:]) for i in range(4)}, **{"mp%d" % (i + 2): (F["mp%d" % (i + 2)][0] + .3 * b[i],) + tuple(F["mp%d" % (i + 2)][1:]) for i in range(4)}}


def rise(t, t0): return float(np.interp(t - t0, np.arange(16) * .1, _soft(RISE)))
def fall(t, t0, k=1.12): return float(np.interp((t - t0) * k, np.arange(16) * .1, _soft(FALL)))


_f = {}
def _soft(a):
    """measured every .1 s: read through a cubic so that no corner is left"""
    return a


def curve(a, x):
    k = id(a)
    if k not in _f:
        xs = np.arange(len(a)) * .1; fine = np.linspace(0, xs[-1], 601); y = np.array([cub(xs, a, q) for q in fine]); w = np.hanning(61); w /= w.sum(); y = np.convolve(np.pad(y, 30, mode="edge"), w, "valid"); y = (y - y[0]) / (y[-1] - y[0]); _f[k] = (fine, y)
    return float(np.interp(x, *_f[k]))


AP = [-.0063, .0366, .0714, .70, .85, 7.2145, 1.0721, 30.007]                           # way of the right hand over the edge of the lid (found by search, e4.py)
MUGTURN = 34.                                                            # the left hand slides round the mug before the lid comes past
KR = 1.0                                                                  # as quick as the man of the recording
RA, RB = 6.93, 7.37                                                       # right hand: leaves the keys, lies on the edge of the lid
T0R, TF = 8.32, 9.95                                                      # the hands begin to rise, begin to fall
_q = None
def risen(t):
    """how far the hands are on their way up: they leave the lid at 8.4, meet before her face at 8.85, are up at 9.38: slower and slower"""
    global _q
    if _q is None:
        x = np.linspace(8.0, 10.6, 1041); y = np.array([cub([8.30, 8.50, 8.66, 8.85, 9.0, 9.14, 9.27, 9.40, 9.52], [0, .055, .19, .42, .635, .82, .935, .988, 1.0], q) for q in x]); w = np.hanning(49); w /= w.sum(); _q = x, np.convolve(np.pad(y, 24, mode="edge"), w, "valid")
    return float(np.interp(t, *_q))


def pushed(t): return go(t, 9.34, 9.90, .85)                                # the hold: arms go on pushing, breath in, shoulders up to the ears
def lean(t): return 8. * go(t, 9.30, 9.93, .9) * (1 - go(t, TF, TF + .50, .9))                       # degrees to her left, slowly


TURNC, TURNE, YAWM, OPENC = [-168, -166, -145, -109, -52, -1, 4.8], 0., 8.76, [50, 38.4, 26.6, 26.4]             # found by search: no wrist over 75 degrees (before: 88 at 9.0)
ROLL, YAW = 4.7, -4.                                                      # tilt and turn of the clasp that keep both wrists under 70 degrees
_c = None
def laced(a):
    """both hands with their fingers between each other when they point down by a degrees (0 = palms flat up): frames from the middle between the wrists, fingers (clasp.json, made by clasp.py on the real hands)"""
    global _c
    if _c is None:
        d = json.load(open(os.path.dirname(os.path.abspath(__file__)) + "/clasp.json")); _c = np.array(d["a"], float), {s: (np.array(d["p" + s]), [np.array(m) for m in d["R" + s]], {k: np.array(v) for k, v in d["f" + s].items()}) for s in "RL"}
    return {s: (mat(quats(_c[0], R, a), cub(_c[0], P, a)), {k: tuple(cub(_c[0], v, a)) for k, v in F.items()}) for s, (P, R, F) in _c[1].items()}


def unfold(F, k):
    """fingers nearly straight, but still spread as in the clasp: like this they go in between each other"""
    q = dict(pp=.35, mp=.42, dp=.5); return {n: (v[0] * (1 - k * (1 - q[n[:2]])) if n[0] != "m" or n[1] == "p" else v[0], v[1], v[2]) if n[2] != "1" else v for n, v in F.items()}


def clasp(t):
    """frame in the middle between the wrists, and how far the hands point down"""
    q, e = risen(t), pushed(t); p = cub([0, .22, .42, .62, .82, 1.0], [(-.070, -.310, .910), (-.075, -.268, 1.000), (-.070, -.272, 1.130), (-.062, -.350, 1.300), (-.058, -.510, 1.415), (-.060, -.675, 1.428)], q) + np.array([.0, -.022, .030]) * e
    turn = cub([0, .22, .42, .62, .82, .96, 1.0], TURNC, q) + TURNE * e; roll = -5 * go(t, 8.5, 8.7) + (5 + ROLL) * go(t, 8.84, 9.26); yaw = YAW * bell(t, 8.52, YAWM, 9.36); a = cub([.35, .55, .8, 1.0], OPENC, q) - 6 * e
    x, b = quake(t); p = p + np.array([.0016 * b, .0012 * x, .0020 * x]); return mat(skel.rot((0, 0, 1), -yaw) @ skel.rot((0, 1, 0), roll + .5 * b) @ skel.rot((1, 0, 0), turn), p), a


def leant(m, t):
    """the clasp goes along when she leans: turned round the small of her back"""
    L = lean(t); c = np.array([-.055, -.70, .78]); R = skel.rot((0, 1, 0), -1.05 * L)[:3, :3]; o = m.copy(); o[:3, :3] = R @ m[:3, :3]; o[:3, 3] = c + R @ (m[:3, 3] - c); return o


# the thumb on the lid: its pad lies on the edge while the hand pushes the lid shut. Degrees that are added to the base joint (bend, spread), the middle and the end joint; found by search over the skin of the hand (gap 0.0 mm, nothing inside)
THUMB = ([7.40, 7.50, 7.60, 7.70, 7.75, 7.80, 7.90, 8.00, 8.07, 8.12, 8.17, 8.22, 8.27, 8.32, 8.37],
         [(-1, 4, 4, 1), (-2, 4, 4, 1), (-2, 6, 5, 2), (-1, 8, 5, 2), (2, 9.5, 5, 2), (4, 8, 5, 2), (10, 5, 3, 1), (10, 1, 2, 1), (10, -1, 1, 1), (8, -1, 1, 1), (6, 0, 1, 1), (5, 1, 1, 3), (4, 2, 2, 3), (4, 3, 2, 3), (5, 1, 3, 3)])


def thumbed(F, t):
    k = go(t, 7.28, 7.41) * (1 - go(t, 8.33, 8.46))
    if k <= 0: return F
    a = np.asarray(cub(*THUMB, t)) * k; F = dict(F); m = F["mc1"]; F["mc1"] = (m[0] + a[0], m[1] + a[1], m[2]); F["pp1"] = (F["pp1"][0] + a[2],) + tuple(F["pp1"][1:]); F["dp1"] = (F["dp1"][0] + a[3],) + tuple(F["dp1"][1:]); return F


def hands(t):
    """world frame and fingers of both hands"""
    setup(); ty, ck, pu = solved("type"), solved("click"), solved("push"); o = {}
    lace = go(t, 8.64, 8.90) * (1 - go(t, TF + .00, TF + .19, .9)); close = go(t, 8.84, 9.03) * (1 - go(t, TF - .10, TF + .05)); C, al = clasp(t); C = leant(C, t); G_ = laced(al)
    for s, d in (("R", 0.0), ("L", .11)):
        sg = 1 if s == "R" else -1; late = 0. if s == "R" else .07
        # 1 keys -> touchpad
        k = go(t, 6.02 + .05 * (s == "L"), 6.46 + .05 * (s == "L"), .85); H = skel.blend(M(ty, s), M(ck, s), k); H[2, 3] += (.011 if s == "R" else .003) * math.sin(math.pi * k) ** 1.3 + (.0016 * bell(t, 6.2, 6.38, 6.5) if s == "R" else 0); F = blend(ty["f" + s], ck["f" + s], go(t, 6.08, 6.52))
        for a, f, dg in ((5.36, "2" if s == "R" else "3", 9), (5.58, "3" if s == "R" else "2", 8), (5.83, "4" if s == "R" else "4", 7)):                       # last letters: a finger only ever lifts, down is the key
            x = bell(t, a - .13, a - .05, a); F = lift(F, f, dg * x)
        if s == "R":
            sl = 1 - go(t, 6.47, 6.63); H[:3, 3] += np.array([-.013, .006, 0]) * sl * go(t, 6.02, 6.4); x = bell(t, 6.655, 6.705, 6.752); F = lift(F, "2", 4.6 * x); F = lift(F, "2", -1.0 * bell(t, 6.745, 6.765, 6.85)); H[2, 3] -= .0004 * bell(t, 6.74, 6.765, 6.86)
        # 2 to the lid: up and over its upper edge with open fingers, then they hook behind it
        if s == "R":
            G, FL = turned(max(t, SHUT0)); k = go(t, RA, RB, AP[6]); A = M(ck, "R"); y = skel.blend(A, lidhand(SHUT0)[0], k); h = math.sin(math.pi * min(1, k) ** AP[3]); y[:3, 3] += np.array(AP[:3]) * max(h, 0) ** AP[4]; y[:3, :3] = y[:3, :3] @ skel.rot((1, 0, 0), AP[7] * h)[:3, :3]
            if t > RA: H = y if t < RB else G; F = blend(blend(F, HOOK, go(t, 7.04, 7.27)), FL, go(t, AP[5], 7.395))
        else:
            k = go(t, 6.955, 7.40); y = skel.blend(M(ck, "L"), M(pu, "L"), k); y[2, 3] += .022 * math.sin(math.pi * k); H = y if t > 6.955 else H; F = blend(F, pu["fL"], go(t, 7.0, 7.44)); H = round_mug(H, go(t, 7.46, 8.06))
        # 3 off, towards each other, laced, up
        if t > 8.3:
            w = go(t, 8.32 if s == "R" else 8.29, 8.84 if s == "R" else 8.80, .95); K = C @ shifted(G_[s][0], sg * .074 * (1 - lace), 0); lift_ = .022 * math.sin(math.pi * w) if s == "R" else .016 * math.sin(math.pi * w); FK = unfold(G_[s][1], 1 - close)
            H2 = skel.blend(H, K, w); H2[2, 3] += lift_; F = blend(F, LOOSE, go(t, 8.34 if s == "R" else 8.30, 8.58)); F = blend(F, FK, go(t, 8.54, 8.76)); H = H2
        # 4 apart, out to the side, down
        if t > TF:
            en = solved("shut") if s == "R" else pu; q = curve(FALL, (t - TF - .035 - .5 * late) * 1.16); U_ = K
            if s == "R": E_, FE = turned(9.0)
            else: E_, FE = round_mug(M(pu, "L"), 1.), pu["fL"]
            y1, z1, p1 = np.array([-.34 * sg, .46, .82]), np.array([-.25 * sg, -.84, .44]), np.array([-.060 + sg * .330, -.560, 1.225]); y2, z2, p2 = np.array([-.28 * sg, .94, .16]), np.array([-.06 * sg, -.16, .98]), np.array([-.060 + sg * .275, -.395, .985])
            P = cub([0, .36, .72, .94, 1], [U_[:3, 3], p1, p2, E_[:3, 3] + ([0, -.004, .022] if s == "R" else [.034, -.020, .026]), E_[:3, 3]], q); R = quats([0, .36, .72, 1], [U_, mat(frame(y1, z1), p1), mat(frame(y2, z2), p2), E_], q); H = mat(R, P)
            Fa = blend(FK, LOOSE, go(t, TF + .10, TF + .40 + late)); F = blend(Fa, FE, ss((q - .70) / .30) if s == "R" else ss((q - .90) / .10))
        o[s] = (H, thumbed(F, t) if s == "R" else F)
    return o


def round_mug(m, k):
    c = np.array([pose.MUG[0], pose.MUG[1], 0.]); R = skel.rot((0, 0, 1), -MUGTURN * k)[:3, :3]; o = m.copy(); o[:3, :3] = R @ m[:3, :3]; o[:3, 3] = c + R @ (m[:3, 3] - c); return o


def shifted(m, dx, dz): m = m.copy(); m[0, 3] += dx; m[1, 3] += 0; m[2, 3] += 0 * dz; return m


def squeeze(f, e):
    """at the very top the fingers press together"""
    g = {k: tuple(v) for k, v in f.items()}
    for i in "2345": a = g["pp" + i]; g["pp" + i] = (a[0] - 1.5 * e, a[1], a[2])
    return g


def lift(F, i, d):
    F = {k: tuple(v) for k, v in F.items()}; a = F["pp" + i]; F["pp" + i] = (a[0] - d, a[1], a[2]); b = F["mp" + i]; F["mp" + i] = (b[0] - .35 * d, b[1], b[2]); return F


def quats(xs, ms, x):
    """turns through several frames without a corner: weights of a soft curve between the two neighbours"""
    x = float(np.clip(x, xs[0], xs[-1])); Q = [skel.quat(m[:3, :3]) for m in ms]
    for i in range(1, len(Q)):
        if Q[i] @ Q[i - 1] < 0: Q[i] = -Q[i]
    q = cub(xs, np.array(Q), x); return skel.unquat(q)


WIDE = .32
# ---- the pot breaks at 10.346: she starts (switch WOMAN_START; without it: the soft turn of the head of version 2)
START = os.environ.get("WOMAN_START", "1") != "0"
S0 = 10.43                                                                # the start begins: 85 ms after the crash
def late(t, s="R"):
    """the clock of everything that was on its way down: stands still when she starts, goes on slowly afterwards"""
    if not START or t <= S0: return t
    x = min(t - S0, .09); return S0 + x - x * x / .18 + (11.34 - S0 - .045) * (go(t, 10.64, 12.30, .85) if s == "R" else go(t, 10.62, 11.90, .85))


def turn_(t):
    """the same clock for the way the hands are turned: later, they keep their turn while they wait in front of the chest (turned with the way down the wrists bend 88 degrees)"""
    if not START or t <= S0: return t
    x = min(t - S0, .09); return S0 + x - x * x / .18 + (11.34 - S0 - .045) * go(t, 11.02, 11.98)


def jerk(t): return go(t, S0 - .01, S0 + .095, .9) * (1 - .5 * go(t, 10.60, 10.95) - .5 * go(t, 10.9, 12.0)) if START else 0.


def pull(t, s="R"): return .92 * go(t, S0 - .01, S0 + .14, .85) * ((1 - .45 * go(t, 10.66, 11.25) - .55 * go(t, 10.95, 12.0)) if s == "R" else (1 - go(t, 10.98, 12.10))) if START else 0.          # hands and elbows, a little later than the shoulders; the left one stays in front of the chest until 10.98 and then sinks straight down (let go earlier the forearm swings out and shows beside her neck)
CHEST = {"R": (.125, -.400, 1.075), "L": (-.185, -.420, 1.085)}; ELBOW = {"R": (.42, -.30, -.86), "L": (.42, -.30, -.86)}; HIDE, IN = (.22, -.30, -.93), (.030, .030, -.080)          # the left elbow goes on down to the ribs, otherwise the left forearm shows beside her neck from 10.83 on
#                   # world metres; which way the elbow points
HY = ([9.86, 10.02, 10.20, 10.36, 10.445, 10.50, 10.56, 10.62, 10.69, 10.80, 11.2, 12.4], [50, 44, 24, 13, 13, 22, 44, 61, 68, 67, 65, 64])            # her head after the stretch: back to the front, then round to the right ...
HP = ([9.86, 10.02, 10.20, 10.36, 10.445, 10.50, 10.56, 10.62, 10.69, 10.80, 11.2, 12.4], [17, 18, 17, 12, 8, 3, -9, -24, -34, -37, -36, -35])          # ... and down to the floor under the window
HR = ([9.86, 10.36, 10.445, 10.56, 10.69, 11.2, 12.4], [0, 2, 2, 5, 9, 8, 8])


def body(t):
    """pelvis, spine, head, shoulders, jaw"""
    ty, ck, pu, up, en = (solved(k) for k in ("type", "click", "push", "up", "push")); setup(); en = END; o = {}
    W = {  # channel: (keys -> click), (click -> push), (shut -> up), (up -> end): seconds; what is nearer to the ground starts first
        "hip": ((5.95, 6.50), (6.84, 7.30), (8.24, 9.42), (9.98, 10.76)), "pelvis": ((5.95, 6.50), (6.84, 7.32), (8.24, 9.42), (9.97, 10.82)), "lumbar": ((5.97, 6.52), (6.87, 7.34), (8.25, 9.40), (9.96, 10.82)), "chest": ((5.99, 6.55), (6.90, 7.36), (8.25, 9.40), (9.95, 10.88)),
        "shR": ((6.0, 6.50), (6.94, 7.37), (8.26, 9.30), (9.94, 10.52)), "shL": ((6.05, 6.55), (6.98, 7.40), (8.28, 9.34), (9.96, 10.58)), "neck": ((6.03, 6.58), (6.97, 7.38), (8.50, TOP), (10.07, 11.01)), "head": ((6.05, 6.60), (7.02, 7.40), (8.58, TOP), (10.11, 11.11)),
        "poleR": ((6, 6.5), (6.94, 7.36), (8.40, 9.24), (9.97, 10.64)), "poleL": ((6, 6.5), (6.98, 7.40), (8.44, 9.30), (10.02, 10.70)), "jaw": ((6, 6.5), (6.9, 7.3), (8.70, TOP), (9.99, 10.51)), "shut": ((6, 6.5), (6.9, 7.3), (8.60, 9.25), (10.04, 10.69))}
    for k, (a, b, c, d) in W.items():
        p3 = .92 if k in ("neck", "head", "jaw") else .84; v = np.asarray(ty[k], float); v = v + (np.asarray(ck[k], float) - v) * go(t, *a, .9); v = v + (np.asarray(pu[k], float) - v) * go(t, *b, .88)
        if k in ("shR", "shL"): v = v + (np.asarray(solved("shut")[k], float) - v) * touch.shut(t)
        v = v + (np.asarray(up[k], float) - v) * go(t, *c, p3); v = v + (np.asarray(en[k], float) - v) * go(late(t, "L" if k == "poleL" else "R"), *d, .88); o[k] = v if v.ndim else float(v)
    low = go(t, 7.42, 7.95) * (1 - go(t, 8.28, 8.64)) + go(late(t), 10.42, 10.95); o["poleR"] = o["poleR"] + np.array([-.62, -.25, .10]) * low; o["poleL"] = o["poleL"] + np.array([-.34, -.42, .16]) * (go(t, 6.98, 7.42) * (1 - go(t, 8.26, 8.60)) + go(late(t, "L"), 10.42, 10.95))
    wide = bell(t, 8.42, 8.84, 9.34); o["poleR"] = o["poleR"] + np.array([.25, .10, .75]) * WIDE * wide; o["poleL"] = o["poleL"] + np.array([.30, .10, .85]) * WIDE * wide
    key_ = 1 - go(t, 6.90, 7.30); o["poleR"] = o["poleR"] + np.array([-.05, -.30, .34]) * key_; o["poleL"] = o["poleL"] + np.array([-.05, -.30, .42]) * key_
    e = pushed(t) * (1 - go(t, TF, TF + .34)); L = lean(t); a, b = quake(t); br = breath(t)
    # she looks at what she has posted: chin up a trifle, head to the side, back again
    lo = bell(t, 6.80, 7.02, 7.36); o["head"] = o["head"] + np.array([1.5 * lo, 2.6 * lo, 2.4 * lo])
    # weight goes into the push: trunk follows the hand down and comes back
    ln = go(t, 7.42, 8.16, 1.15) * (1 - go(t, 8.26, 8.62)); o["hip"] = o["hip"] + np.array([.002, .007, -.002]) * ln; o["pelvis"] = o["pelvis"] + np.array([0, -2.2, .4]) * ln; o["chest"] = o["chest"] + np.array([-1.5, -3.2, .8]) * ln; o["neck"] = o["neck"] + np.array([0, 1.2, 0]) * go(t, 7.55, 8.22) * (1 - go(t, 8.32, 8.7)); o["head"] = o["head"] + np.array([1.5, -3.4, 1.2]) * go(t, 7.60, 8.26) * (1 - go(t, 8.36, 8.76))
    # the hold lives: she goes on pushing, one deep breath makes the ribs wide, the shoulders go up to the ears, slowly she leans to her left. At 9.95 all of it is let go together
    o["chest"] = o["chest"] + np.array([.6 * e + .10 * b, 3.6 * e + .22 * a, -L + .25 * b]); o["lumbar"] = o["lumbar"] + np.array([0, .8 * e, -.75 * L]); o["pelvis"] = o["pelvis"] + np.array([0, -1.2 * e, -.22 * L]); o["neck"] = o["neck"] + np.array([.5 * e, 2.4 * e, .5 * e - .95 * L]); o["head"] = o["head"] + np.array([1.5 * e + .25 * b, 2.6 * e + .3 * a, 1.4 * e - .8 * L + .2 * b])
    o["shR"] = o["shR"] + np.array([.003, -.002, .013]) * e; o["shL"] = o["shL"] + np.array([.003, -.002, .013]) * e
    sl = bell(late(t), 10.34, 10.80, 11.6); o["chest"] = o["chest"] + np.array([0, -2.6, 0]) * sl; o["neck"] = o["neck"] + np.array([0, -1.5, 0]) * sl; o["shR"] = o["shR"] + np.array([0, 0, -.004]) * sl; o["shL"] = o["shL"] + np.array([0, 0, -.004]) * sl
    # the pot breaks behind her on the right (10.346). Her head was just on its way back from the window side: a seventh of a second later it stops, turns there again, looks down to where it fell; ribs and shoulders follow late and little
    if START:
        # a start: shoulders to the ears, back round, hands in; the head whips round to where it fell and stays there
        j, w = jerk(t), go(t, 9.86, 10.02); y, p, q = (cub(*k, t) for k in (HY, HP, HR)); c = go(t, 10.47, 10.72, .85)
        o["head"] = o["head"] * (1 - w) + np.array([y, p, q]) * w; o["neck"] = np.array([o["neck"][0] * (1 - w) + (.34 * y + 3.) * w, o["neck"][1] - 7. * j + 3. * c, o["neck"][2] + 2.5 * c])
        o["chest"] = o["chest"] + np.array([13. * c, -5. * j, 1.5 * c - 5. * j]); o["lumbar"] = o["lumbar"] + np.array([5. * c, -1.5 * j, 0]); o["pelvis"] = o["pelvis"] + np.array([2. * c, 0, 0])
        o["shR"] = o["shR"] + np.array([-.006, .010, .034]) * j; o["shL"] = o["shL"] + np.array([.006, .010, .034]) * j
    else:
        r, d, c = go(t, 10.46, 10.92, .82), go(t, 10.56, 11.10, .85), go(t, 10.60, 11.24, .9)
        o["head"] = o["head"] + np.array([47., 0, 0]) * r + np.array([0, -7., 5.]) * d; o["neck"] = o["neck"] + np.array([15., 0, 1.]) * r + np.array([0, 2., 0]) * d
        o["chest"] = o["chest"] + np.array([8., 1.2, .8]) * c; o["lumbar"] = o["lumbar"] + np.array([2.5, 0, 0]) * c; o["shR"] = o["shR"] + np.array([-.002, -.006, .004]) * c; o["shL"] = o["shL"] + np.array([0, .005, .002]) * c
    # breath and drift
    q = 1 - .7 * bell(t, 8.5, 9.45, 10.3); o["chest"] = o["chest"] + np.array([wob(t, 1, .5), .75 * br + wob(t, 2, .4), wob(t, 3, .45)]) * q * hold(t); o["neck"] = o["neck"] + np.array([0, -.35 * breath(t - .12), 0]); o["head"] = o["head"] + np.array([wob(t, 4, 1.0, .31), wob(t, 5, .8, .27) - .3 * breath(t - .2), wob(t, 6, .7, .21)]) * q * hold(t)
    for s in ("shR", "shL"): o[s] = o[s] + np.array([0, 0, .0026 * breath(t - .06)])
    o["hip"] = o["hip"] + np.array([wob(t, 7, .0012, .17), 0, 0]) * hold(t)
    o["smile"] = .55 * go(t, 6.88, 7.24, .9) * (1 - go(t, 8.42, 8.8)) + (0. if START else .35 * go(t, 10.5, 11.2))
    return o


def hold(t):
    """drift is nothing at the two pictures where the pose itself decides"""
    return 1 - math.exp(-((t - CLICK) / .16) ** 2) - math.exp(-((t - TOP) / .14) ** 2)


SWR = ([4.9, 6.0, 6.35, 6.75, 7.72, 7.9, 8.0, 8.1, 8.2, 8.3, 8.36, 8.48, 8.63, 8.80, 10.64, 10.87, 11.05, 11.3, 11.6], [15., 15, 14, 0, 0, 7, 22, 34, 42, 46, 44, 29, 8, 0, 0, 18, 40, 46, 46])          # degrees; found with e9.py
SWL = ([4.9, 6.0, 6.95, 7.12, 7.4, 7.7, 7.9, 8.1, 8.30, 8.43, 8.60, 11.6], [29., 29, 27, 24, 36, 31, 20, 17, 17, 12, 0, 0])


def swing(n, s, deg):
    if abs(deg) < 1e-6: return
    j = pose.joints(n); a = np.asarray(j["sh" + s]); ax = (np.array(n["w" + s], float) - a) * (1 if s == "R" else [-1, 1, 1]); ax /= np.linalg.norm(ax); p = np.array(n["pole" + s], float); p = p / np.linalg.norm(p); p = p - ax * (p @ ax); n["pole" + s] = skel.rot(ax, -deg)[:3, :3] @ p


def numbers(t):
    t = float(t); n = body(t)
    u, j = late(t), jerk(t)
    h = hands(u)
    if START and t > S0: a, b = hands(late(t, "L"))["L"][0].copy(), hands(turn_(t))["L"]; a[:3, :3] = b[0][:3, :3]; h["L"] = (a, b[1])          # the left hand has its own clocks
    for s, (H, F) in h.items():
        if j > 0:                                                             # the start: hands to the chest, elbows down to the ribs; then the way down goes on from there
            sg = 1 if s == "R" else -1; H = H.copy(); k = pull(t, s); h_ = go(t, 10.52, 10.84) * (1 - go(t, 11.05, 11.42)) if s == "L" else 0.; H[:3, 3] += (np.array(CHEST[s]) + np.array(IN) * h_ - H[:3, 3]) * k; q = np.asarray(n["pole" + s], float); q = q / np.linalg.norm(q); e = np.array(ELBOW[s]); e = e + (np.array(HIDE) - e) * h_; n["pole" + s] = q + (e - q) * min(1., 1.1 * k)
        n["w" + s], n["y" + s], n["z" + s], n["f" + s] = H[:3, 3], H[:3, 1], H[:3, 2], F
    for s, (a, b) in (("R", SWR), ("L", SWL)): swing(n, s, cub(a, b, u))
    return n


def at(t): return pose.joints(numbers(t))


def cuff(t, s):
    """how far below the elbow the lower end of the cuff lies (metres): the sleeve slips down when the arm goes up"""
    d = 0 if s == "R" else .05; return .135 + .037 * go(t, 6.95, 7.4) - .054 * go(t, 8.54 + d, 9.36) + .040 * go(late(t, s), 10.09 + d, 10.88)
