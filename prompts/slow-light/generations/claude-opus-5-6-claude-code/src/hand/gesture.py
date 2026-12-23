"""The right hand comes up, feels the light, shuts and opens, and sinks. Plain numpy, no Blender. A pure function of the arm's own time te (seconds).

    import gesture; v = gesture.raised(v, te)        v = the body's values for alien/pose.py at te with the arm as it would hang without the gesture (take/path.py body); gives them back with the right arm lifted
    gesture.raised(v, te, at=(76, 72, 246))          another place for the wrist, centimetres in the body's own space; without it plan.HAND_AT

Times come from src/plan.py: HAND (start, up, down, gone), HAND_TURN (the slow turn), HAND_CURL (when it shuts and opens). Before start and after gone the values come back untouched.
What makes it a creature and not a wave: the wrist leads and the hand hangs from it; then the hand flicks up a little too far and settles; the fingers open one after another; nothing moves at the same moment as its neighbour."""
import math, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; A = lambda *v: np.array(v, float)
if str(ROOT / "src") not in sys.path: sys.path.append(str(ROOT / "src"))
import plan
def ease(a, b, t): x = min(max((t - a) / (b - a), 0.0), 1.0); return x * x * x * (x * (6 * x - 15) + 10)               # starts and stops softly
def unit(v): v = np.asarray(v, float); return v / max(np.linalg.norm(v), 1e-12)
def rot(ax, deg): a = unit(ax); t = math.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K
def part(R, k):
    """k of the turn R."""
    c = min(max((np.trace(R) - 1) / 2, -1), 1); a = math.degrees(math.acos(c)); v = A(R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]); return rot(v, a * k) if a > 1e-4 and np.linalg.norm(v) > 1e-9 else np.eye(3)
def curve(K, t):
    """Smooth way through (time, value) rows that never overshoots its keys."""
    T = [k[0] for k in K]; V = [float(k[1]) for k in K]; n = len(K)
    if t <= T[0]: return V[0]
    if t >= T[-1]: return V[-1]
    i = max(j for j in range(n) if T[j] <= t); h = [T[j + 1] - T[j] for j in range(n - 1)]; d = [(V[j + 1] - V[j]) / h[j] for j in range(n - 1)]; m = [0.0] * n
    for j in range(1, n - 1): m[j] = 0.0 if d[j - 1] * d[j] <= 0 else 3 * (h[j - 1] + h[j]) / ((2 * h[j] + h[j - 1]) / d[j - 1] + (h[j] + 2 * h[j - 1]) / d[j])
    x = (t - T[i]) / h[i]; a, b, u, w = V[i], V[i + 1], m[i] * h[i], m[i + 1] * h[i]; D = b - a; return a + u * x + (10 * D - 6 * u - 4 * w) * x ** 3 + (-15 * D + 8 * u + 7 * w) * x ** 4 + (6 * D - 3 * u - 3 * w) * x ** 5
def drift(t, seed, f=.31): return math.sin(2 * math.pi * f * t + seed * 1.7) * .6 + math.sin(2 * math.pi * f * 1.73 * t + seed * 2.9 + 1) * .4      # slow living unrest, about -1..1
def bump(t, c, w): x = (t - c) / w; return math.exp(-2 * x * x) if abs(x) < 3 else 0.0
def spring(t, t0, dur, over=.10):
    """0 before t0, then 1: a touch too far and back."""
    x = (t - t0) / dur; return 0.0 if x <= 0 else ease(0, 1, x) + over * (math.sin(math.pi * min(max(x - .62, 0) / 1.1, 1)) ** 2)
# bends of the three joints, degrees (bent back is minus)
DIGITS = ("f1", "f2", "t1", "t2"); FULL = dict(f=A(26, 52, 40), t=A(18, 34, 34))                                      # degrees at amount 1 in alien/pose.py
LIMP = dict(f1=(26, 38, 24), f2=(34, 46, 28), t1=(16, 26, 18), t2=(14, 28, 20))
OPEN = dict(f1=(-4, 16, 11), f2=(-12, 8, 6), t1=(10, 24, 16), t2=(-10, 12, 9))
FIST = dict(f1=(60, 94, 60), f2=(63, 98, 62), t1=(38, 50, 46), t2=(36, 54, 48))
EASY = dict(f1=(10, 20, 13), f2=(16, 28, 18), t1=(9, 19, 13), t2=(5, 21, 15))                                         # after the fist: open again, tired
UNFOLD = dict(t2=(-.10, .44), f2=(-.02, .48), f1=(.10, .50), t1=(.24, .52)); SHUT = dict(f2=(0, .26), f1=(.05, .27), t2=(.11, .25), t1=(.15, .25)); UNSHUT = dict(t1=(0, .34), f1=(.05, .40), t2=(.09, .36), f2=(.13, .46))      # later than the beat, how long it takes
TURN, SIDE, BACK = 6.0, 7.0, -11.0                                                                                    # how the open hand stands to us: turned on its own length (0 = its back straight to the rear), leaning over to the left, leaning back
SHOW = -30.0                                                                                                          # the slow turn, degrees: its back goes flat to the sun, so that the late shadow is widest while the hand itself shuts
def beats():
    """Times of the gesture from the plan."""
    C = plan.HAND_CURL; top = max(k[1] for k in C); i = [j for j, k in enumerate(C) if k[1] == top]; W = plan.HAND_TURN; j = max(range(len(W)), key=lambda q: W[q][1])
    return dict(plan.HAND, shut=C[i[0] - 1][0], fist=C[i[0]][0], open=C[i[-1]][0], opened=C[i[-1] + 1][0], turn=W[j - 1][0], turned=W[j][0], back=W[j + 1][0])
def raised(v, te, at=None):
    b = beats(); te = float(te)
    if te <= b["start"] or te >= b["gone"]: return dict(v)
    v = dict(v); u, d, g = b["up"], b["down"], b["gone"]; s0 = b["start"]; place = np.asarray(plan.HAND_AT, float) * 100 if at is None else np.asarray(at, float)
    up = ease(0, 1, 1 - (1 - min(max((te - s0) / (u + .24 - s0), 0), 1)) ** 1.55); dn = ease(d, g, te); live = up * (1 - dn)
    P0 = np.asarray(v["hand_R"], float); P3 = place + live * A(.7 * drift(te, 3), .6 * drift(te, 4), 1.0 * drift(te, 5, .22))
    way = lambda k, a, c: (1 - k) ** 3 * P0 + 3 * k * (1 - k) ** 2 * (P0 + a) + 3 * k * k * (1 - k) * (P3 + c) + k ** 3 * P3
    W = way(up, A(14, 44, 20), A(2, 8, -64)) if te < (u + d) / 2 else way(1 - dn, A(12, 40, 26), A(1, 2, -58))                                              # up in front of us, down the same way
    # the hand: th = -90 hanging, 0 pointing ahead, 90 upright. It hangs from the leading wrist, flicks up, settles; going down it trails behind
    pb, bb = unit(v["point_R"]), np.asarray(v["back_R"], float); bb = unit(bb - (bb @ pb) * pb); th0 = math.degrees(math.asin(max(-1, min(1, pb[2])))) * 1.0; F = lambda a: np.stack([A(-1, 0, 0), A(0, -math.sin(math.radians(a)), math.cos(math.radians(a))), A(0, math.cos(math.radians(a)), math.sin(math.radians(a)))], 1)
    Rb = np.stack([np.cross(bb, pb), bb, pb], 1); own = Rb @ F(th0).T
    if te < (u + d) / 2: th = curve([(s0, th0), (s0 + .30, -62), (u - .30, -22), (u + .02, 66 + BACK), (u + .22, 97 + BACK), (u + .60, 88 + BACK), (u + 9, 88 + BACK)], te); hold = ease(s0, u, te)
    else: th = curve([(d - 9, 88 + BACK), (d + .02, 88 + BACK), (d + .20, 80 + BACK), (d + .38, 12), (d + .54, -52), (g, th0)], te); hold = 1 - ease(d + .10, g, te)
    slow = ease(b["turn"], b["turned"], te) * (1 - ease(b["turned"] + .10, b["back"] + .30, te)); shut = ease(b["shut"], b["fist"], te) * (1 - ease(b["open"], b["opened"], te))
    tight = ease(b["fist"] - .05, b["open"] + .25, te) * (1 - ease(b["opened"], b["opened"] + .5, te)); turn = TURN + SHOW * slow - 20 * shut - 7 * tight + 2.0 * drift(te, 7, .19); lean = SIDE - 5 * slow - 5 * shut + 1.2 * drift(te, 8, .24); nod = -5 * slow - 9 * shut - 7 * tight + 1.5 * drift(te, 9, .27)
    R = part(own, 1 - hold) @ rot((0, 0, 1), turn * hold) @ rot((0, 1, 0), -lean * hold) @ F(th + nod * hold); v["hand_R"] = tuple(W); v["point_R"] = tuple(R[:, 2]); v["back_R"] = tuple(R[:, 1])
    v["elbow_R"] = tuple(np.asarray(v["elbow_R"], float) * (1 - live) + A(.75, -.20, -1.0) * live); v["shrug_R"] = float(v["shrug_R"]) * (1 - live) + .68 * live
    # the fingers, each in its own time
    base = np.asarray((v.get("fingers_R") or {}).get("f1", v["curl_R"]), float); fing = {}; sp0 = float(v["spread_R"]); lag = []
    for i, n in enumerate(DIGITS):
        full = FULL[n[0]]; q = np.resize(np.atleast_1d(np.asarray((v.get("fingers_R") or {}).get(n, v["curl_R"]), float)), 3) * full; a = A(*LIMP[n]); limp = ease(s0, s0 + .5, te); q = q * (1 - limp) + a * limp
        t0, w = UNFOLD[n]; k = [spring(te, u + t0 - .03 * j, w) for j in (2, 1, 0)]; k = A(k[2], k[1], k[0]); q = q * (1 - k) + A(*OPEN[n]) * k                              # each finger from its root to its tip
        feel = {"f1": 15 * bump(te, b["turned"] - .12, .30) - 4 * bump(te, b["back"] + .16, .22), "f2": 13 * bump(te, b["turned"] + .22, .30), "t1": 9 * bump(te, b["turned"] + .42, .34), "t2": 7 * bump(te, b["turned"] + .02, .30)}[n]; q = q + feel * A(1, .9, .5) + live * A(1.8 * drift(te, 11 + i, .27), 1.8 * drift(te, 21 + i, .33), 1.2 * drift(te, 31 + i, .41))
        t0, w = SHUT[n]; k = A(*[ease(b["shut"] + t0 + .025 * j, b["shut"] + t0 + w + .025 * j, te) for j in (1, 0, 2)]); q = q * (1 - k) + A(*FIST[n]) * k
        t0, w = UNSHUT[n]; k = A(*[spring(te, b["open"] + t0 + .03 * j, w, .05) for j in (0, 1, 2)]); q = q * (1 - k) + A(*EASY[n]) * k
        x = ease(d + .05, g, te); q0 = np.resize(np.atleast_1d(np.asarray((v.get("fingers_R") or {}).get(n, v["curl_R"]), float)), 3) * full; q = q * (1 - x) + q0 * x; fing[n] = tuple(q / full)
    sp = curve([(s0, sp0), (s0 + .5, -.10), (u - .05, -.10), (u + .55, .36), (b["turn"] + .25, .35), (b["turned"], .55), (b["back"], .36), (b["shut"], .34), (b["fist"], -.75), (b["open"], -.75), (b["opened"] + .05, .10), (d + .1, .10), (g, sp0)], te)
    v["fingers_R"] = fing; v["spread_R"] = float(sp); return v
