"""Design A, the reacher: two pairs of legs, high shoulders, a back that slopes to a short tail, a long neck out of the front of the shoulders, a narrow deep head with a split upper lip, ribbed ear fans.
Faces +Y, stands on z = 0, metres. Its parts hang on a skeleton (rig.py), so every shape below is given once, in the standing pose.
  python giant/reacher.py [w=1600] [voxel=.045] [views=side,front,head,feed] [out=look/design/A.jpg]        clay sheet from the processor previewer"""
import math, pathlib, sys, time
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path[:0] = [str(HERE), str(ROOT)]
from sculpt import Sculpt, V3, unit, rot, smooth, lerp, spline
from rig import Rig, Pose, line_of
X = V3(1, 0, 0); NN = 8                                   # bones in the neck
NECK = np.array([(0, 1.30, 4.15), (0, 2.05, 4.80), (0, 2.72, 5.72), (0, 3.06, 6.70), (0, 3.20, 7.58), (0, 3.34, 8.08)], float)
LAT, DEP = ([0, .14, .34, .6, .85, 1], [.56, .52, .375, .285, .235, .225]), ([0, .14, .34, .6, .85, 1], [.68, .64, .45, .335, .275, .265]); EYE = .112; PITCH = math.radians(-27); FH, UH = V3(0, math.cos(PITCH), math.sin(PITCH)), V3(0, -math.sin(PITCH), math.cos(PITCH)); POLL = NECK[-1]
H = lambda x, f, u: POLL + X * x + FH * f + UH * u         # places on the head: across, forwards along the muzzle from the back of the skull, up
LEGS = {"F": dict(parent="chest", hip=(.84, 1.92, 3.50), knee=(.87, 1.16, 2.52), ankle=(.80, 1.44, 1.00), ball=(.80, 1.66, .20), toe=(.80, 2.11, .13), pole=(0, -1, 0)), "H": dict(parent="loin", hip=(.60, -1.80, 3.48), knee=(.78, -1.34, 2.16), ankle=(.76, -1.86, .86), ball=(.76, -1.64, .18), toe=(.76, -1.22, .12), pole=(0, 1, 0))}
DEEP = .016; LOBE = ((.050, 1.28, -.045), (.074, 1.450, -.050), (.083, 1.548, -.105), (.079, 1.558, -.212)); GRIP = (0, 1.57, -.12)      # the two halves of the upper lip, at rest over the front of the lower jaw; where they hold a stalk (head places x, f, u)
CLEFT = np.array([(0, -.02), (.40, -.085), (.78, -.120), (.98, -.134), (1.30, -.137), (1.43, -.138), (1.497, -.160), (1.520, -.210), (1.528, -.45)])      # where upper and lower lip meet, in the head's own plane (f, u); from f = .98 on it is a real gap
def eye(sd):
    """Centre of the eye, where it looks, the line through its corners, up. sd: -1 left, 1 right."""
    n = unit(X * sd * .86 + FH * .50 + UH * .06); c = H(.150 * sd, .555, .085) - n * DEEP; w = FH * .96 + UH * .26; w = unit(w - n * (n @ w)); u = np.cross(w, n); return c, n, w, u if u @ UH > 0 else -u
def almond(a, e):
    """The opening between the lids, seen from the middle of the ball. a: degrees along the line through the corners (forwards), e: degrees above it. How deep a direction lies inside, in degrees, less than 0 outside. Pointed in front and behind, the upper lid hangs over the top of the iris."""
    A0, A1 = -71.0, 67.0; q = np.clip((a - A0) / (A1 - A0), 0, 1); mid = 5 - 14 * q; k = math.pi / (A1 - A0); su, sl = np.sin(np.pi * q ** .90), np.sin(np.pi * q ** 1.06); up, lo = mid + 33 * su ** 1.10, mid - 47 * sl ** 1.04
    f = lambda h: 1 / np.sqrt(1 + (h * k * np.cos(np.pi * q)) ** 2); i = np.minimum((up - e) * f(33), (e - lo) * f(47)); out = np.where(a < A0, A0 - a, np.where(a > A1, a - A1, 0)); return np.where(out > 0, -np.hypot(e - mid, out), i)
def lids(V, h):
    """Presses the opening into the closed lids: a lid has an edge as thick as a finger that comes down on the ball. h: metres between the points there."""
    V = V.copy(); W = max(.0135, 1.7 * h)
    for sd in (-1, 1):
        c, n, w, u = eye(sd); q = V - c; r = np.linalg.norm(q, axis=1); k = np.flatnonzero((r < EYE + .085) & (q @ n > -.03)); q, r = q[k], r[k]; x, y, z = q @ w, q @ u, q @ n; t = np.radians(almond(np.degrees(np.arctan2(x, z)), np.degrees(np.arctan2(y, np.hypot(x, z))))) * (EYE + .012) + .6 * (W - .0135)
        g = smooth(t / W); low = smooth((-3 - np.degrees(np.arctan2(y, np.hypot(x, z)))) / 14); e_ = lambda m, b: np.exp(-((t + m) / b) ** 2); r1 = lerp(r, EYE - .010, g) + ((.0030 * (1 - low) * e_(.006, .006) + low * (.0065 * e_(.009, .009) - .0060 * e_(.031, .008) + .0040 * e_(.047, .010) - .0035 * e_(.064, .009))) if h < .012 else 0); V[k] = c + q * (r1 / r)[:, None]
    return V
# the trunk: place along the body, height of the back and of the belly, half width
TRUNK = np.array([(2.12, 4.30, 3.10, .44), (1.65, 4.72, 2.62, .74), (1.05, 4.86, 2.30, .95), (.45, 4.60, 2.24, 1.05), (-.15, 4.33, 2.25, 1.05), (-.70, 4.23, 2.38, .97), (-1.20, 4.28, 2.62, .87), (-1.65, 4.20, 2.94, .74), (-2.12, 3.90, 3.22, .48)])

TAIL = [(0, -2.10, 3.78), (0, -2.56, 3.44), (0, -2.86, 2.94), (0, -3.00, 2.38), (0, -3.00, 1.84)]
class Reacher:
    def __init__(s):
        s.rig = r = Rig(); r.bone("root", None, (0, -.4, 3.8), (0, .4, 4.0)); r.bone("loin", "root", (0, -.6, 4.0), (0, -2.0, 3.6)); r.bone("chest", "root", (0, .1, 4.0), (0, 1.6, 4.1)); C = spline(NECK, NN + 1); par = "chest"; s.neck = []
        for i in range(NN): par = r.bone(f"neck{i + 1}", par, C[i], C[i + 1]); s.neck.append(par)
        r.bone("head", par, POLL, POLL + FH); r.bone("jaw", "head", H(0, .30, -.17), H(0, 1.4, -.22)); s.eyes = []
        for sd, n in ((-1, "L"), (1, "R")):
            m = V3(sd, 1, 1); r.bone("blade" + n, "chest", V3(.42, 1.02, 4.95) * m, V3(*LEGS["F"]["hip"]) * m)
            for i in range(3): r.bone(f"lip{n}{i + 1}", "head" if i == 0 else f"lip{n}{i}", H(LOBE[i][0] * sd, *LOBE[i][1:]), H(LOBE[i + 1][0] * sd, *LOBE[i + 1][1:]))
            c, d, w, u = eye(sd); r.bone("ear" + n, "head", H(.27 * sd, .10, .055), H(.27 * sd, .10, .055) + (X * sd * .83 - FH * .56) * .9); r.bone("eye" + n, "head", c, c + d * .3); r.bone("lid" + n, "head", c, c + w * .15); s.eyes.append((c, d))
        for k, g in LEGS.items():
            for sd, n in ((-1, "L"), (1, "R")):
                m = V3(sd, 1, 1); q = k + n; r.bone("up" + q, "blade" + n if k == "F" else g["parent"], V3(*g["hip"]) * m, V3(*g["knee"]) * m); r.bone("lo" + q, "up" + q, V3(*g["knee"]) * m, V3(*g["ankle"]) * m); r.bone("foot" + q, "lo" + q, V3(*g["ankle"]) * m, V3(*g["ball"]) * m); r.bone("toes" + q, "foot" + q, V3(*g["ball"]) * m, V3(*g["toe"]) * m)
        T = TAIL; par = "loin"
        for i in range(4): par = r.bone(f"tail{i + 1}", par, T[i], T[i + 1])
        s.names = list(r.b)
    def stand(s, feet=None, body=(0, 0, 0), pitch=0.0):
        """feet: leg -> shift of its foot, e.g. dict(FR=(0, .5, 0))."""
        P = Pose(s.rig); P.turn("root", rot((1, 0, 0), pitch), body); P.turn("loin"); P.turn("chest"); P.turn("bladeL"); P.turn("bladeR"); feet = feet or {}
        for k, g in LEGS.items():
            for sd, n in ((-1, "L"), (1, "R")): P.leg("up" + k + n, "lo" + k + n, "foot" + k + n, V3(*g["ankle"]) * V3(sd, 1, 1) + V3(*feet.get(k + n, (0, 0, 0))), g["pole"])
        return P
    def reach(s, P, poll, look, up=None):
        """Bend the neck so that the back of the skull comes to poll, and turn the head so that the muzzle points along look."""
        look = unit(look); P.chain(s.neck, poll, unit(unit(look) * .25 + unit(V3(*poll) - s.rig.head("neck3")) + V3(0, 0, .3)), stretch=float(np.clip(1.01 * np.linalg.norm(V3(*poll) - P.at("chest", NECK[0])) / np.linalg.norm(np.diff(spline(NECK, 9), axis=0), axis=1).sum() + .03, .94, 1.08)))
        x = unit(np.cross(look, V3(0, 0, 1) if up is None else up)); u = np.cross(x, look); Q = np.stack([x, look, u], 1) @ np.stack([X, FH, UH], 1).T; M = np.eye(4); M[:3, :3] = Q; M[:3, 3] = V3(*poll) - Q @ POLL; P.D["head"] = M; return P
    # ------------------------------------------------------------ the body
    def sculpt(s, P, grip=False):
        """grip: the two halves of the upper lip closed round a stalk (at H(0, 1.80, -.25)), instead of hanging."""
        P.rest(); S = Sculpt(); S.nails = []; tr = lambda y: [("loin", float(smooth((.1 - y) / 1.3)) + 1e-6), ("chest", float(smooth((y + .1) / 1.3)) + 1e-6)]; b = lambda x, y, z: P.at(tr(y), V3(x, y, z)); B = lambda *q: np.array([b(*p) for p in q]); at = lambda n, *q: np.array([P.at(n, V3(*p)) for p in q])
        y, t, u, w = TRUNK.T; S.tube([b(0, a, (c + d) / 2) for a, c, d in zip(y, t, u)], w, (t - u) / 2, X, k=.15, n=22, p=2.12)
        top = lambda a: float(np.interp(-a, -y, t))
        S.tube(B((0, 1.75, 4.62), (0, 1.15, 4.94), (0, .5, 4.64), (0, -.2, 4.29), (0, -.8, 4.18), (0, -1.35, 4.24), (0, -1.85, 4.06), (0, -2.2, 3.80)), [.26, .30, .28, .26, .27, .32, .34, .32], [.20, .24, .16, .13, .14, .17, .22, .26], X, k=.22, n=22)
        S.ball(b(0, 1.70, 3.60), (.62, .54, .86), k=.32); S.ball(b(0, 1.66, 2.98), (.58, .50, .54), k=.30); S.ball(b(0, .98, 4.80), (.44, .58, .27), k=.22); [(S.ball(b(.22 * sd, 1.36, 4.92), (.27, .50, .28), k=.26), S.ball(b(.20 * sd, 1.72, 5.05), (.24, .42, .30), k=.26)) for sd in (-1, 1)]; S.tube(B((0, 2.20, 3.92), (0, 2.27, 3.40), (0, 2.02, 2.80), (0, 1.40, 2.36), (0, .4, 2.24), (0, -.8, 2.44)), [.13, .16, .24, .32, .36, .30], [.13, .15, .20, .17, .12, .10], X, k=.28, n=16)                                  # breastbone
        for j, a in enumerate(np.arange(1.45, -1.9, -.235)): S.ball(b(0, a + .03 * math.sin(j * 5.1), top(a) + .085 + .012 * math.sin(j * 2.7) + .09 * math.exp(-((a - 1.1) / .5) ** 2)), (.06, .095, .075), k=.09)               # the spine under the skin
        for sd, n in ((-1, "L"), (1, "R")):
            m = lambda *q: B(*[(x * sd, yy, z) for x, yy, z in q]); up, lo, ft = (lambda *q, nm=k: at(nm + "F" + n, *[(x * sd, yy, z) for x, yy, z in q]) for k in ("up", "lo", "foot"))
            # shoulder blade: a flat leaf of bone with a crest, standing a little above the back
            S.ball(m((.42, 1.62, 4.35))[0], (.38, .52, .62), k=.25); S.tube(m((.34, .98, 5.02), (.64, 1.32, 4.44), (.86, 1.78, 3.72)), [.46, .43, .26], [.11, .14, .16], (0, .87, .49), k=.09, n=10); S.muscle(m((.52, .74, 4.72), (.84, 1.06, 4.18), (.98, 1.66, 3.62)), .17, .07, 1.7, (0, .9, .4), k=.10, seam=.010, seamw=.06); S.muscle(m((.48, 1.30, 4.86), (.80, 1.70, 4.28), (.94, 1.98, 3.66)), .13, .07, 1.6, (0, .9, .4), k=.10, seam=.010, seamw=.06); S.tube(m((.46, 1.02, 4.92), (.80, 1.36, 4.36), (.98, 1.74, 3.80)), [.045, .055, .04], [.05, .06, .05], k=.06, n=8)
            S.ball(m((.88, 1.92, 3.48))[0], (.22, .25, .29), k=.18); S.ball(m((.84, 1.40, 3.16))[0], (.20, .40, .52), k=.20); S.muscle(m((.05, 2.06, 3.16), (.46, 1.96, 3.04), (.88, 1.64, 2.92)), .25, (.14, .16), 1.6, (0, -.35, .94), k=.22, peak=.5)
            S.muscle(np.vstack([m((.70, .62, 4.18)), up((.93, .86, 3.36), (.89, .99, 2.70))]), .33, (.14, .12), 1.0, k=.12, seam=.012, seamw=.07, peak=.5); S.muscle(np.vstack([m((.86, 1.28, 4.0)), up((1.03, 1.52, 3.46), (.99, 1.44, 2.92))]), .15, .06, 1.4, (0, 1, 0), k=.12)
            S.muscle(up((.90, 1.98, 3.42), (.93, 1.62, 2.88), (.88, 1.36, 2.36)), .23, (.20, .15), k=.10); S.ball(lo((.87, .93, 2.62))[0], (.13, .16, .22), k=.08)
            S.tube(lo((.87, 1.16, 2.52), (.86, 1.27, 2.08), (.83, 1.37, 1.56), (.80, 1.43, 1.08)), [.275, .275, .235, .225], [.31, .30, .245, .23], X, k=.10, n=12); S.muscle(lo((.97, 1.36, 2.50), (.98, 1.50, 1.98), (.86, 1.58, 1.30)), .125, (.07, .04), k=.05, seam=.015, seamw=.05); S.muscle(lo((.86, 1.00, 2.42), (.86, 1.07, 1.95), (.80, 1.24, 1.20)), .14, (.07, .05), k=.05, seam=.015, seamw=.05)
            S.ball(ft((.80, 1.46, 1.02))[0], (.270, .262, .20), k=.10); S.ball(ft((.80, 1.22, 1.03))[0], (.095, .10, .13), k=.06); s.foot(S, ft, .80, 1.44, 1.0)
            # hips and hind leg
            up, lo, ft = (lambda *q, nm=k: at(nm + "H" + n, *[(x * sd, yy, z) for x, yy, z in q]) for k in ("up", "lo", "foot"))
            S.ball(m((.60, -1.28, 4.06))[0], (.14, .24, .13), k=.11); S.muscle(m((.42, -1.10, 4.14), (.52, -1.74, 3.98), (.33, -2.30, 3.58)), .31, .15, k=.13); S.ball(m((.33, -2.26, 3.46))[0], (.13, .15, .18), k=.12)
            S.tube(np.vstack([m((.55, -1.78, 3.62)), up((.72, -1.62, 2.85), (.78, -1.40, 2.24))]), [.30, .30, .25], [.55, .46, .30], X, k=.16, n=12); S.muscle(np.vstack([m((.40, -2.28, 3.42)), up((.72, -2.10, 2.70)), lo((.78, -1.74, 1.86))]), .27, (.15, .08), k=.09, seam=.02, seamw=.07); S.muscle(np.vstack([m((.62, -1.30, 3.72)), up((.80, -1.14, 2.92), (.79, -1.14, 2.28))]), .24, (.12, .12), k=.10, seam=.015, seamw=.06)
            S.ball(lo((.79, -1.17, 2.18))[0], (.19, .165, .22), k=.08); S.tube(lo((.78, -1.38, 2.12), (.78, -1.50, 1.70), (.77, -1.72, 1.20), (.76, -1.84, .88)), [.255, .245, .195, .19], [.29, .275, .21, .205], X, k=.10, n=12); S.muscle(lo((.80, -1.64, 2.12), (.80, -1.87, 1.72), (.76, -2.04, 1.02)), .165, (.10, .05), k=.07, seam=.015, seamw=.05); S.tube(np.vstack([lo((.785, -1.90, 1.62), (.765, -2.02, 1.26)), ft((.76, -2.09, 1.00), (.76, -2.07, .84), (.76, -1.98, .68))]), [.085, .062, .085, .098, .08], [.07, .058, .10, .115, .08], X, k=.075, n=14); S.ball(lo((.79, -1.66, 2.28))[0], (.17, .19, .22), k=.16); s.foot(S, ft, .76, -1.84, .92)
            S.ball(m((.66, -.98, 2.72))[0], (.16, .34, .30), k=.28)                                  # loose skin from flank to knee
        S.tube(np.array([P.at("loin" if i < 2 else f"tail{i - 1}", V3(*q)) for i, q in enumerate(((0, -1.50, 4.00), *TAIL))]), [.46, .42, .31, .205, .125, .045], [.26, .36, .28, .195, .12, .045], X, k=.24, n=20)
        s._neck(S, P, b); s._head(S, P, grip)
        for i in range(9):                                # ribs, seen where the skin is tight
            a = .72 - i * .235; q = np.linspace(0, 1, 9)
            for sd in (-1, 1): S.ridge([b(sd * (float(np.interp(-(a - .25 * v), -y, w)) * math.sin(.35 + 1.55 * v) + .02), a - .28 * v, lerp(top(a) - .35, 2.75, v)) for v in q], .085, [0, .030, .034, .030, 0], n=16)
        return S
    TOES = ((-.375, .02, .335, -10, .160, .160), (-.143, .08, .465, -3, .185, .180), (.143, .08, .465, 3, .185, .180), (.375, .02, .335, 10, .160, .160))      # across, root, end of its bone, turned out, half width, half height
    def foot(s, S, ft, cx, cy, k):
        """Four short stout toes close together, a broad worn nail on each, one flat cushion behind them that carries the weight and swells at the sides. What reaches below the ground is flattened later (flat)."""
        g = lambda *q: ft(*[(cx + x * k, cy + y * k, z * k) for x, y, z in q]); r_ = np.random.default_rng(int(abs(cx * 100) + (cx > 0) * 7 + abs(cy * 100)))
        S.tube(g((0, .01, 1.0), (0, .02, .72), (0, .0, .46), (0, -.03, .30)), np.array([.262, .285, .345, .400]) * k, np.array([.255, .275, .330, .385]) * k, X, k=.10, n=10, cap=.25); S.ball(g((0, -.055, .155))[0], np.array([.450, .430, .205]) * k, k=.08, p=3.2); S.tube(g((0, .10, .58), (0, .20, .40), (0, .30, .28)), np.array([.24, .34, .40]) * k, np.array([.12, .13, .12]) * k, X, k=.12, n=8, cap=.5)
        for j, (o, y0, y1, a, w, h_) in enumerate(s.TOES):
            d = V3(math.sin(math.radians(a)), math.cos(math.radians(a)), 0); e = V3(d[1], -d[0], 0); q = V3(o, y0, 0); L = y1 - y0; w = w * (1 + .05 * math.sin(j * 2.3 + cx * 9)); S.tube(g(*[q + d * L * f + V3(0, 0, z) for f, z in ((0, .29), (.42, .275), (.72, .195), (1.0, .125))]), np.array([.88, 1.0, .97, .92]) * w * k, np.array([.86, 1.0, .92, .80]) * h_ * k, X, k=.045, n=9, seam=.022, seamw=.045, p=2.5)
            for f, z, r in ((.40, .275, .085), (.80, .170, .070)): S.ball(g(q + d * L * f + V3(0, 0, z + h_ * (1.0 if f < .5 else .9) - r * .55))[0], np.array([w * .62, .07, r]) * k, k=.07)      # the knuckles
            c = q + d * (L + .078) + V3(0, 0, .098); B = rot((0, 0, 1), -a) @ rot((1, 0, 0), -16); B = np.stack([ft((cx, cy, 0) + B[:, i])[0] - ft((cx, cy, 0))[0] for i in range(3)], 1); S.nails.append((g(c)[0], np.array([.86 * w, .112, .108]) * k)); S.ball(g(c)[0], np.array([.86 * w, .112, .108]) * k, B, k=.008, seam=.018, seamw=.026, p=3.6)
            for i in range(3): u = r_.uniform(-.8, .8); S.ball(g(c + e * u * w * .86 + d * (.105 + r_.uniform(-.012, .012)) + V3(0, 0, r_.uniform(-.10, -.02)))[0], np.array([r_.uniform(.018, .042), .022, r_.uniform(.02, .05)]) * k, B, k=.008, op="cut")      # worn and chipped
    def _neck(s, S, P, b):
        L = line_of(P, s.neck, X); T = np.linspace(0, 1, 15); lat = lambda t: np.interp(t, *LAT); dep = lambda t: np.interp(t, *DEP); s.L = L
        S.tube([L.at(t) for t in T], lat(T), dep(T), X, k=.20, n=20)
        cord = [b(0, .95, 4.98), b(0, 1.42, 5.24)] + [L.at(t, 90, dep(t) + o) for t, o in ((.30, .16), (.42, .07), (.56, .035), (.72, .03), (.88, .02), (1.0, -.01))]; s.cord = cord; S.tube(cord, [.13, .115, .085, .07, .06, .055, .05, .05], [.16, .20, .15, .10, .08, .07, .06, .05], X, k=.10, n=20)                      # the nape tendon, strung from the withers to the skull
        S.tube([L.at(t, -90, dep(t) * .84) for t in np.linspace(.12, 1, 10)], np.linspace(.15, .085, 10), np.linspace(.14, .085, 10), X, k=.10, n=14)                              # windpipe
        t = np.linspace(.06, .97, 22); hang = np.interp(t, [.06, .16, .30, .5, .75, .97], [.16, .46, .40, .24, .16, .07]) * (1 + .10 * np.sin(t * 27)); S.tube([L.at(q, -90, dep(q) + h * .45) for q, h in zip(t, hang)], .050 + .02 * (1 - t), .05 + hang * .60, X, k=.11)                                       # loose throat skin
        for sd in (-1, 1):
            a = lambda q: q if sd > 0 else 180 - q; S.muscle([L.at(.97, a(20), .15), L.at(.70, a(4), lat(.7) * .82), L.at(.40, a(-14), lat(.4) * .92), b(sd * .66, 1.90, 4.18), b(sd * .78, 1.76, 3.70)], .13, (.05, .07), 1.6, k=.16, peak=.66); S.muscle([L.at(.95, a(62), .19), L.at(.66, a(52), dep(.66) * .84), L.at(.36, a(46), dep(.36) * .92), b(sd * .40, 1.40, 4.80), b(sd * .30, .80, 4.45)], .155, (.05, .12), 1.4, k=.14, peak=.60)
            pass
    slot = False; nails = None      # slot: cut the mouth open (only for meshes finer than .012 at the head)
    def _head(s, S, P, grip):
        h = lambda x, f, u, n="head": P.at(n, H(x, f, u)); M = P.D["head"][:3, :3]; Xh = M @ X; R = np.stack([Xh, M @ FH, M @ UH], 1)
        with S.group(k=.07):
            S.ball(h(0, .26, .03), (.205, .32, .225), R, k=.05); S.tube([h(0, .40, .045), h(0, .80, .01), h(0, 1.20, -.03), h(0, 1.50, -.05)], [.178, .142, .112, .108], [.225, .180, .135, .105], Xh, k=.08, n=14, p=2.35)
            S.ball(h(0, 1.42, -.180, "jaw"), (.066, .085, .045), R, k=.03); S.tube([h(0, .30, .215), h(0, .60, .205), h(0, 1.0, .145), h(0, 1.42, .070)], [.075, .070, .060, .055], [.05, .045, .035, .03], Xh, k=.05, n=12)                          # bridge of the nose
            with S.group(k=.030):      # the lower jaw is a part of its own: where it meets the upper one runs the mouth
                S.tube([h(0, .42, -.225, "jaw"), h(0, .95, -.228, "jaw"), h(0, 1.38, -.190, "jaw")], [.120, .092, .066], [.080, .060, .050], Xh, k=.05, n=8); S.ball(h(0, 1.42, -.168, "jaw"), (.070, .085, .046), R, k=.03)
                for sd in (-1, 1): g = lambda *q: [h(x * sd, f, u, "jaw") for x, f, u in q]; S.tube(g((.140, .27, -.20), (.132, .60, -.275), (.090, 1.02, -.245), (.045, 1.38, -.195)), [.050, .055, .046, .042], [.10, .080, .058, .046], Xh, k=.045, n=10); S.tube(g((.034, 1.44, -.165), (.074, 1.32, -.175), (.100, 1.08, -.190), (.128, .82, -.190), (.140, .66, -.175)), [.024, .028, .030, .026, .015], [.028, .034, .036, .030, .018], Xh, k=.05, n=12)
            for sd in (-1, 1):
                g = lambda *q, n="head": [h(x * sd, f, u, n) for x, f, u in q]
                S.tube(g((.118, .50, -.115), (.100, .80, -.130), (.074, 1.10, -.140), (.046, 1.36, -.135)), [.062, .058, .050, .044], [.115, .105, .085, .065], Xh, k=.045, n=10); S.ball(g((.132, .36, -.145))[0], (.088, .225, .205), R, k=.05); S.muscle(g((.140, .92, -.045), (.200, .64, -.055), (.214, .40, -.045), (.205, .16, -.01)), .042, .026, k=.08)
                n_ = unit(M @ (X * sd * .86 + FH * .50 + UH * .06)); c = g((.150, .555, .085))[0] - n_ * DEEP; w_ = unit(M @ (FH * .96 + UH * .26) - n_ * (n_ @ (M @ (FH * .96 + UH * .26)))); U_ = np.cross(w_, n_); U_ = U_ if U_ @ (M @ UH) > 0 else -U_
                S.ball(c, EYE + .023, k=.055); arc = lambda lo, hi, el, rr: [c + rr * (math.cos(math.radians(el(q))) * (math.cos(math.radians(q)) * n_ + math.sin(math.radians(q)) * w_) + math.sin(math.radians(el(q))) * U_) for q in np.linspace(lo, hi, 11)]      # both lids closed; lids() opens them on the finished mesh
                S.tube(arc(-84, 74, lambda q: 63 - .0062 * (q - 4) ** 2 - .05 * q, EYE + .036), [.020, .024, .028, .026, .018], None, n_, k=.020, n=16)      # the heavy fold of the brow: hangs low over the rear corner
                S.ridge(arc(-74, 70, lambda q: 45 - .0058 * (q - 4) ** 2 - .05 * q, EYE + .024), .013, -.010, n=14)      # crease of the upper lid
                S.ridge(arc(64, 94, lambda q: -9 - .35 * (q - 64), EYE + .024), .010, -.011, n=8); S.ridge(arc(-98, -68, lambda q: 6 - .20 * (q + 68), EYE + .026), .009, -.008, n=8); S.ridge(arc(-94, -70, lambda q: 0 + .35 * (q + 70), EYE + .026), .009, -.007, n=8)      # tear groove in front, two creases behind
                S.tube(g((.075, .96, .115), (.150, .76, .185), (.184, .57, .232), (.170, .38, .250), (.120, .18, .215)), [.030, .040, .046, .044, .03], [.030, .036, .038, .036, .03], k=.10, n=12)      # the brow: one soft ridge that runs into the skull
                S.tube(g((.16, .14, .03), (.275, .10, .05)), [.16, .13], [.175, .145], M @ FH, k=.07, cap=.5); S.ball(g((.066, 1.525, .015))[0], (.050, .080, .046), R, k=.03); S.muscle(g((.055, 1.46, .055), (.082, 1.55, .040), (.104, 1.61, -.010)), .021, .007, op="cut", k=.014)
                un = .5 + .5 * sd; Q = g((.053, 1.33, -.050), (.100, 1.46, -.070), (.125, 1.57, -.110), (.090, 1.66, -.150), (.015, 1.69, -.185)) if grip else g((.048, 1.27, -.042), (.068, 1.42, -.040), (.080, 1.525, -.075), (.083 + .006 * un, 1.566, -.145), (.079 + .012 * un, 1.556, -.205 - .022 * un))      # right half a little longer than the left
                S.tube(Q, [.056, .072, .080, .074, .050], [.088, .080, .060, .044, .030], Xh, k=.035, n=16, seam=.010, seamw=.018, p=2.2)
            if s.slot:                                    # upper and lower lip are two surfaces, and so are the two halves of the upper lip
                S.tube([h(0, f, u) for f, u in ((.985, -.134), (1.14, -.1365), (1.30, -.137), (1.43, -.139), (1.497, -.161), (1.521, -.212), (1.529, -.32))], .26, .0115, Xh, k=.010, n=30, op="cut", p=2.0); S.tube([h(0, 1.555, .02), h(0, 1.60, -.08), h(0, 1.60, -.22), h(0, 1.60, -.34)], .0095, [.045, .085, .095, .09], Xh, k=.010, n=12, op="cut")
# ---------------------------------------------------------------- thin and small parts
def sheet(P, th):
    """A leathery sheet with thickness from a grid of points (r, a, 3)."""
    n, m = P.shape[:2]; N = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1))); th = np.broadcast_to(th, (n, m))[..., None] / 2; V = np.concatenate([(P + N * th).reshape(-1, 3), (P - N * th).reshape(-1, 3)]); i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij"); a = (i * m + j).ravel(); F = np.stack([a, a + m, a + m + 1, a + 1], 1); k = n * m; G = F[:, ::-1] + k
    e = np.concatenate([np.arange(m), (np.arange(n) * m + m - 1)[1:], ((n - 1) * m + np.arange(m))[::-1][1:], (np.arange(n) * m)[::-1][1:]]); E = np.stack([e[:-1], e[1:], e[1:] + k, e[:-1] + k], 1); return V, np.concatenate([F, G, E])
def ear(P, sd, size=.98, seed=1, back=34, fold=0.0, bone="head", root=None, step=.02, full=False):
    """Ribbed fan right behind the eye. back: how far it is turned backwards from straight sideways, degrees."""
    r_ = np.random.default_rng(seed + (sd > 0) * 7); M = P.D[bone][:3, :3]; C = P.at(bone, H(.27 * sd, .10, .055)) if root is None else root; b = math.radians(back); o = M @ (X * sd * math.cos(b) - FH * math.sin(b)); u = M @ unit(UH - FH * .10); n = np.cross(o, u) * sd; n = n if n @ (M @ FH) > 0 else -n
    k = 10; a = np.radians(np.linspace(-82, 118, max(int(3.42 * size / step), 34))); ribs = np.radians(np.linspace(-78, 113, k) + r_.uniform(-3, 3, k)); d = np.abs(a[:, None] - ribs[None]); near = d.min(1); gap = np.radians(200 / k) / 2; q = np.clip(near / gap, 0, 1); R = size * (1 - .075 * q ** 1.8) * (1 + .07 * np.sin(a * 2.1 + 1) + .05 * np.sin(a * 5.3 + seed)) * np.interp(np.degrees(a), [-82, -40, 40, 118], [.72, .90, 1.05, .86])
    for c, w, e in ((r_.uniform(-50, -10), 3.2, .30), (r_.uniform(35, 60), 4.2, .42), (r_.uniform(80, 105), 2.4, .22)): R = R * (1 - e * np.exp(-(np.abs(np.degrees(a) - c) / w) ** 1.3))
    t = np.linspace(0, 1, max(int(size / step), 9))[:, None]; rr = .05 + (R[None] - .05) * t; w = np.exp(-(near[None] * rr / .020) ** 2); wave = .055 * (q[None] ** 1.5 - .5) * t ** 1.2 + .035 * np.sin(a * 4 + seed)[None] * t ** 2; cup = .20 * t ** 2 * size - .05 * t; c, s_ = np.cos(a)[None], np.sin(a)[None]
    Q = C + (rr * c)[..., None] * o + (rr * s_)[..., None] * u + (cup + wave)[..., None] * n; V, F = sheet(Q, .020 + .040 * w * (1 - .55 * t))
    if full: o_ = np.argsort(ribs); rib = np.broadcast_to(np.interp(a, ribs[o_], np.arange(k)), Q.shape[:2]).ravel(); pl = np.broadcast_to(t, Q.shape[:2]).ravel(); return V, F, np.r_[rib, rib], np.r_[pl, pl], Q.shape[:2]
    return V, F
def ball(c, r, n=26): th, ph = np.meshgrid(np.linspace(0, np.pi, n), np.linspace(0, 2 * np.pi, 2 * n), indexing="ij"); D = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(n - 1), np.arange(2 * n - 1), indexing="ij"); a = (i * 2 * n + j).ravel(); return c + D * r, np.stack([a, a + 2 * n, a + 2 * n + 1, a + 1], 1), D
def hairs(R, D, L, r=.0034, drop=.10, m=7):
    """Stiff whiskers as thin three-sided spikes."""
    t = np.linspace(0, 1, m); V, F = [], []
    for k, (o, d, l) in enumerate(zip(R, D, L)):
        d = unit(d); a = unit(np.cross(d, (.3, .1, 1))); b = np.cross(d, a); C = o + d * (l * t)[:, None] - V3(0, 0, 1) * (drop * l * t ** 2)[:, None]; w = r * (1 - .85 * t); n = len(V) * 3 * m; V.append((C[:, None] + w[:, None, None] * (a * np.cos(np.arange(3) * 2.094)[:, None] + b * np.sin(np.arange(3) * 2.094)[:, None])[None]).reshape(-1, 3)); i, j = np.meshgrid(np.arange(m - 1), np.arange(3), indexing="ij"); i, j = i.ravel(), j.ravel(); F.append(np.stack([i * 3 + j, i * 3 + (j + 1) % 3, i * 3 + 3 + (j + 1) % 3, i * 3 + 3 + j], 1) + n)
    return np.concatenate(V), np.concatenate(F)
def parts(P, seed=1, back=34):
    """Fans, eyes and whiskers as (points, quads, grey) for pose P."""
    out = []; h = lambda x, f, u: P.at("head", H(x, f, u)); M = P.D["head"][:3, :3]; r_ = np.random.default_rng(seed)
    for sd in (-1, 1):
        out.append((*ear(P, sd, seed=seed, back=back), .085)); n = unit(M @ (X * sd * .86 + FH * .50 + UH * .06)); c = h(.150 * sd, .555, .085) - n * DEEP; V, F, D = ball(c, EYE, 150); w = unit(M @ (FH * .96 + UH * .26)); w = unit(w - n * (n @ w)); f = D @ w; u = D @ np.cross(w, n); g = D @ n; e = smooth((g - .70) / .02)[:, None]; col = e * [[.30, .13, .02]] + (1 - e) * [[.012, .010, .009]]; e = smooth((1 - np.hypot(u / .17, f / .52)) / .06)[:, None] * (g > .6)[:, None]; col = lerp(col, .004, e); out.append((V, F, col))
        rt = [h(sd * (.105 + .02 * math.sin(j)), 1.10 + .045 * j, -.06 - .035 * (j % 3)) for j in range(8)] + [h(sd * .09, 1.34 - .10 * j, -.225) for j in range(2)] + [h(sd * (.10 + .04 * j), .44 + .05 * j, .27 - .01 * j) for j in range(3)]; dr = [M @ (X * sd * (.9 - .02 * j) + FH * (.35 - .1 * (j % 3)) + UH * (.10 - .16 * (j % 3))) for j in range(8)] + [M @ (X * sd * .55 - UH * .8 + FH * .1 * j) for j in range(2)] + [M @ (X * sd * .5 + UH * .8 - FH * .3) for j in range(3)]; out.append((*hairs(rt, dr, r_.uniform(.32, .62, len(rt))), .42))
    return out
def tone(P, V, N):
    """Grey of the skin: the bare dark strip from brow to nose, everything else one clay."""
    M = P.D["head"]; q = (V - M[:3, 3]) @ M[:3, :3] - POLL; x, f, u = q[:, 0], q @ FH, q @ UH; up = N @ (M[:3, :3] @ UH); top = np.interp(f, [.2, .5, 1.0, 1.45, 1.6], [.24, .235, .155, .08, .0]); on = smooth((np.interp(f, [.25, .5, 1.0, 1.5], [.035, .062, .058, .080]) - np.abs(x)) / .014) * smooth((f - .24) / .06) * smooth((1.64 - f) / .05) * smooth((u - top + .10) / .04); near = (np.abs(x) < .4) & (f > .1) & (f < 1.8); c = np.full(len(V), .115); c[near] = lerp(.115, .016, on[near]); return c
def skin(V, F, w, times):
    """Skin is stretched over what lies under it: it bridges the hollows between neighbouring strips and only softens the crests. w: how much, one number per point."""
    from sculpt import average, normals
    for i in range(times): N = normals(V, F) if i % 3 == 0 else N; d = ((average(V, F, 1.0) - V) * N).sum(1); V = V + N * (np.where(d > 0, .85, .22) * d * w)[:, None]
    return V
def name(im, s): import cv2; k = im.shape[1] / 1600; im = im.copy(); cv2.putText(im, s, (int(26 * k), int(52 * k)), cv2.FONT_HERSHEY_SIMPLEX, 1.15 * k, (38, 38, 40), max(1, int(2.4 * k)), cv2.LINE_AA); return im
def folds(R, P, S):
    """Lines along which loose skin creases: crook of elbow and knee, wrists, ankles, throat side of the shoulder. Uneven, no two alike, none all the way round."""
    out = []; thin = []; r_ = np.random.default_rng(5)
    def ring(n, cx, cy, rr, z, a0, a1, tilt=0.0):
        a0, a1 = a0 + r_.uniform(-14, 14), a1 + r_.uniform(-14, 14); t = np.radians(np.linspace(a0, a1, 48)); q, e = r_.uniform(0, 6.3, 2); tilt += r_.uniform(-.03, .03); out.append(S.project(np.array([P.at(n, V3(cx + rr * math.sin(a), cy + rr * math.cos(a), z + tilt * math.cos(a) + .016 * math.sin(a * 2.3 + q) + .008 * math.sin(a * 5.1 + e))) for a in t])))
    for sd, n in ((-1, "L"), (1, "R")):
        for z, a in ((2.52, 58), (2.41, 74), (2.31, 40), (2.20, 62)): ring("loF" + n, .87 * sd, 1.20, .34, z, -a, a, -.05)
        for z, a in ((2.08, 52), (1.97, 72), (1.88, 38), (1.79, 56)): ring("loH" + n, .78 * sd, -1.46, .30, z, 180 - a, 180 + a, -.05)
        for z, a in ((1.19, 70), (1.09, 88), (1.00, 52)): ring("footF" + n, .80 * sd, 1.45, .28, z, -a, a, -.03)
        for z, a in ((.74, 62), (.655, 84), (.575, 48)): ring("footF" + n, .80 * sd, 1.45, .33, z, -a, a, -.07)
        for z, a in ((1.02, 66), (.93, 84), (.85, 46)): ring("footH" + n, .76 * sd, -1.86, .26, z, -a, a, -.03)
        for z, a in ((.66, 60), (.585, 82), (.51, 46)): ring("footH" + n, .76 * sd, -1.85, .31, z, -a, a, -.07)
        for q, cx, cy, k in (("footF", .80, 1.44, 1.0), ("footH", .76, -1.84, .92)):
            for j, (o, y0, y1, a, w, h_) in enumerate(R.TOES):
                d = V3(math.sin(math.radians(a)), math.cos(math.radians(a)), 0); e = V3(d[1], -d[0], 0)
                for f, m in ((.40, 3), (.80, 2)):
                    for i in range(m): v = np.linspace(-1, 1, 24) * r_.uniform(.62, .98); c = V3(o, y0, 0) + d * ((y1 - y0) * f + .040 * (i - (m - 1) / 2) + r_.uniform(-.006, .006)); u = c + e * (v * w)[:, None] + V3(0, 0, 1) * (.46 - .22 * f - .10 * v ** 2)[:, None] + d * (.018 * np.sin(v * 2.2 + r_.uniform(0, 6)) - .02 * v ** 2)[:, None]; thin.append(S.project(np.array([P.at(q + n, V3(cx * sd + p_[0] * k * sd, cy + p_[1] * k, p_[2] * k)) for p_ in u])))
    R.thin = thin; return out
def mouth(P, S, whole=True):
    """The line between the lips, one for each side: whole, or only the crease that runs on behind the corner of a real gap."""
    out = []
    for sd in (-1, 1): q = spline(np.array([(.112, 1.43, -.137), (.128, 1.30, -.137), (.145, 1.06, -.136), (.162, .90, -.128), (.178, .76, -.112), (.185, .68, -.118)] if whole else [(.146, 1.04, -.136), (.155, .96, -.133), (.165, .87, -.124), (.178, .77, -.112), (.186, .70, -.120)]), 200); out.append(S.project(np.array([P.at("head", H(x * sd, f, u)) for x, f, u in q]), limit=.05))
    return out
def flat(V, soft=.02):
    """The soles stand flat on the ground (standing pose)."""
    V = V.copy(); k = V[:, 2] < .16; z = V[k, 2]; V[k, 2] = lerp(.5 * (z + np.sqrt(z * z + soft ** 2)), z, smooth((z - .10) / .06)); return V
def crease(V, F, lines, depth=.019, w=.045, way=None, calm=0):
    """way: push along these directions, one for each line, instead of the skin's own. calm: first smooth the skin beside the line, so that it is drawn on an even cheek."""
    from scipy.spatial import cKDTree
    from sculpt import normals
    N = normals(V, F); T = cKDTree(V); sm = lambda q, k: np.stack([np.convolve(np.pad(q[:, c], k // 2, mode="edge"), np.ones(k) / k, "valid") for c in range(3)], 1)
    lines = [sm(V[T.query(sm(q, 5))[1]], 2 * (len(q) // 14) + 1) for q in lines]
    if calm:
        from sculpt import average
        k = smooth((3.6 * w - T.query(V)[0] * 0 - np.min([cKDTree(q).query(V)[0] for q in lines], 0)) / (1.6 * w)); A = V
        for _ in range(calm): A = average(A, F, .6 * k)
        V = A; N = normals(V, F); T = cKDTree(V); lines = [sm(V[T.query(q)[1]], 2 * (len(q) // 10) + 1) for q in lines]
    for j, q in enumerate(lines): e = np.interp(np.linspace(0, 1, len(q)), [0, .25, .75, 1], [0, 1, 1, 0]); q2 = np.stack([np.interp(np.linspace(0, 1, 240), np.linspace(0, 1, len(q)), q[:, c]) for c in range(3)], 1); e = np.interp(np.linspace(0, 1, 240), np.linspace(0, 1, len(q)), e); d, i = cKDTree(q2).query(V, distance_upper_bound=3 * w); k = np.isfinite(d); x = d[k] / w; V = V.copy(); V[k] += (N[k] if way is None else np.broadcast_to(way[j], (int(k.sum()), 3))) * (e[i[k]] * depth * (-np.exp(-x * x) + .55 * np.exp(-((x - 1.7) / .6) ** 2)))[:, None]
    return V
def solid(R, P, voxel=.045, fine=.016, grip=False):
    """The clay as meshes: the body coarse, the head fine."""
    S = R.sculpt(P, grip); V, F = S.mesh(voxel, say=True); V = flat(V) if not grip else V; c = P.at("head", H(0, .85, -.10)); q = np.linalg.norm(V - c, axis=1); V = skin(V, F, smooth((q - 1.2) / .7) * (.45 + .55 * smooth((V[:, 2] - .45) / .35)), int(14 * (.045 / voxel) ** 2)); V = crease(V, F, folds(R, P, S)); V = crease(V, F, R.thin, .010, .020); far = lambda V, F, r: (np.linalg.norm(V[F] - c, axis=2) > r).any(1); V1, F1 = S.mesh(fine, box=(c, 1.32), say=True); r = 1.18; lip = mouth(P, S); Mh = P.D["head"][:3, :3]; V1 = crease(V1, F1, lip, .020, .019, [unit(Mh @ (X * sd - UH * .15)) for sd in (-1, 1)], 26)
    F = F[far(V, F, r)]; F1 = F1[~far(V1, F1, r + .06)]; from sculpt import normals; from scipy.spatial import cKDTree
    c1 = tone(P, V1, normals(V1, F1)); T1 = cKDTree(V1); lip = [V1[T1.query(q)[1]] for q in lip]; d, i = cKDTree(np.concatenate(lip)).query(V1, distance_upper_bound=.05); c1 = np.where(np.isfinite(d), c1 * (1 - .75 * np.exp(-(np.minimum(d, 1) / .013) ** 2)), c1); return [(V, F, tone(P, V, normals(V, F))), (V1, F1, c1)]
def us(at=(0, 0), turn=0.0, size=1.0):
    """Our own kind, three metres tall, plain, for size."""
    S = Sculpt(); S.tube([(0, 0, 1.42), (0, -.02, 1.75), (0, .02, 2.12)], [.17, .15, .22], [.13, .12, .14], X, k=.1, n=8); S.tube([(0, .02, 2.2), (0, .05, 2.42), (0, .08, 2.62)], [.09, .07, .07], None, X, k=.1, n=6)
    for sd in (-1, 1): m = lambda *q: [(x * sd, y, z) for x, y, z in q]; S.tube(m((.11, 0, 1.45), (.14, .04, .82)), [.115, .075], None, X, k=.08); S.tube(m((.14, .04, .82), (.15, -.06, .16)), [.075, .05], None, X, k=.04); S.tube(m((.15, -.08, .06), (.16, .16, .04)), [.065, .055], [.05, .035], X, k=.04); S.tube(m((.20, 0, 2.15), (.33, -.05, 1.72)), [.075, .05], None, X, k=.08); S.tube(m((.33, -.05, 1.72), (.33, .10, 1.28), (.32, .14, 1.05)), [.05, .038, .045], None, X, k=.04)
    S.ball((0, .10, 2.72), (.105, .14, .13), k=.05); S.tube([(0, .16, 2.70), (0, .42, 2.60)], [.075, .042], [.08, .05], X, k=.05); V, F = S.mesh(.028); out = [(V, F, .115)]
    P = Pose(Rig()); P.D["head"] = np.eye(4)
    for sd in (-1, 1): Ve, Fe = ear(P, sd, .36, 3, 20, root=V3(.11 * sd, .08, 2.72)); out.append((V3(.11 * sd, .08, 2.72) + (Ve - V3(.11 * sd, .08, 2.72)) * V3(1, 1, 1), Fe, .085))
    Z = rot((0, 0, 1), turn); return [(v * size @ Z.T + V3(at[0], at[1], 0), f, c) for v, f, c in out]
def leaf(at, turn=78):
    """The real tall sail from plants/, its foot at `at`."""
    from plants import sail as Q
    m = Q.sail(dict(Q.TALL[0], stalk=8.95, eaten=(0, .04, .80, .10), strips=9), 1.0, Q.HALF); c = np.full(len(m.v), .07); c[m.t.ravel()] = np.repeat(np.where(np.isin(m.mat, (0, 5)), .025, np.where(m.mat == 1, .13, .07)), 3); v = m.v @ rot((0, 0, 1), turn).T; return v + V3(*at), np.column_stack([m.t, m.t[:, 2]]), c
def torn(P, L=1.45):
    """A strip of leaf held between the lips: it leaves them to the side and hangs."""
    t = np.linspace(0, 1, 60); a = P.at("head", H(-.10, 1.50, -.150)); M = P.D["head"][:3, :3]; o = unit(M @ (X * -.95 + FH * .10)); C = np.array([a + o * (.42 * math.sin(min(q * 5, 1.57)) - .10 * q) + V3(0, 0, .10 * math.sin(q * 6) * (q < .5) - 1.0 * max(q - .10, 0) * L) for q in t]); out = []
    for k, (w, dx) in enumerate(((.21, 0), (.09, .22))): wd = unit(V3(o[1], -o[0], .15)); tw = .9 * np.sin(t * 5 + k * 2); wv = np.cos(tw)[:, None] * wd + np.sin(tw)[:, None] * o; ww = w * np.interp(t, [0, .1, .7, 1], [.5, 1, .8, .12]) * (1 + .12 * np.sin(t * 37 + k)); v = np.linspace(-1, 1, 9); G = (C * V3(1, 1, 1) + wd * dx * t[:, None])[:, None] + wv[:, None] * (ww[:, None] * v)[..., None] + o * (.05 * v ** 2)[None, :, None]; out.append((*sheet(G, .012), .028))
    return out
def sun(look):
    """25 degrees left of straight behind the viewer, 30 high."""
    f = unit(V3(look[0], look[1], 0)); r = V3(f[1], -f[0], 0); a, e = math.radians(25), math.radians(30); return unit(-r * math.sin(a) * math.cos(e) - f * math.cos(a) * math.cos(e) + V3(0, 0, math.sin(e)))
if __name__ == "__main__":
    import quick
    a = dict(w="1600", voxel=".045", views="side,front,head,feed", out="look/design/A.jpg", ss="2", sky="40"); a.update(x.split("=", 1) for x in sys.argv[1:]); w = int(a["w"]); hh = w * 5 // 8; t0 = time.time(); R = Reacher(); P0 = R.stand(); Mi = solid(R, P0, float(a["voxel"])) + parts(P0); ims, names = [], []; kw = dict(ss=int(a["ss"]), sky=int(a["sky"]), size=6000, floor=.12, back=(.50, .52, .55)); say = lambda *q: print(f"{time.time() - t0:5.0f} s", *q, flush=True); say("clay")
    for v in a["views"].split(","):
        if v == "side": look = V3(1, 0, 0); im = quick.picture(Mi + us((0, 6.1), 180), quick.ortho((0, 1.5, 4.75), look, 10.4, w, hh), sun=sun(look), **kw); names.append("side")
        if v == "front": e, g = V3(11.6, 15.8, 9.4), V3(-.3, 1.0, 4.35); im = quick.picture(Mi + us((-3.9, 4.3), 30), quick.camera(e, g, 38, w, hh), sun=sun(g - e), **kw); names.append("three-quarter, from the ledge")
        if v == "head": c = P0.at("head", H(0, .72, .02)); e = c + V3(3.0, 3.2, .15); im = quick.picture(Mi, quick.camera(e, c + V3(0, 0, .05), 50, w, hh), sun=sun(c - e), **dict(kw, size=12000)); names.append("head")
        if v == "feed":
            P = R.stand(dict(FL=(0, .55, 0), FR=(0, -.15, 0), HR=(0, .30, 0)), (0, .10, 0), 1.5); R.reach(P, (.10, 3.75, 8.00), (.05, .95, .16)); st = P.at("head", H(0, 1.82, -.25)); Mf = solid(R, P, float(a["voxel"]), grip=True) + parts(P, back=62); lf = leaf((st[0], st[1] - .07, 0)); look = unit(V3(-.93, -.12, .02)); e = V3(-19.0, 6.4, 2.4); g = V3(0, 2.6, 5.45); im = quick.picture(Mf + [lf] + torn(P) + us((-1.2, 7.6), 190), quick.camera(e, g, 34, w, hh), sun=sun(g - e), **kw); names.append("stripping a sail")
        ims.append(im); say(v)
    quick.save(ROOT / a["out"], quick.sheet([name(i, n) for i, n in zip(ims, names)], 2 if len(ims) > 1 else 1), 91)
