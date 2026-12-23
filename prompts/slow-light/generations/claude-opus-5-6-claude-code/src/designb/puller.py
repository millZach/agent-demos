"""Design B, the standing puller: a heavy plant eater that walks on its knuckles and stands up on two legs and a prop tail to pull sails down.

    A = Puller(pose("fours"))      or pose("feed")
    meshes = A.meshes(voxel=.05)   [(V, F, grey), ...] for quick.picture: body, head, fans, eyes, whiskers (these cast no shadow)

Metres, faces +Y, ground at z = 0, its right side is +X. All bones are in the two tables below, laid out on all fours (the neutral pose).
Everything on the body hangs on a bone: P.at(bone, neutral point) says where a point is now, so any pose sculpts the same animal."""
import math, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from sculpt import Sculpt, V3, average, unit, rot, smooth, spline, normals
from rig import Rig, Pose

# ---------------------------------------------------------------- the skeleton: name: (parent, head, tail)
MID = {
    "pelvis": (None, (0, -2.45, 3.75), (0, -1.55, 4.12)),
    "loin": ("pelvis", (0, -1.55, 4.12), (0, -.55, 4.42)),
    "ribs": ("loin", (0, -.55, 4.42), (0, .60, 4.50)),
    "chest": ("ribs", (0, .60, 4.50), (0, 1.75, 4.16)),
    "neck1": ("chest", (0, 1.75, 4.16), (0, 2.42, 4.02)),
    "neck2": ("neck1", (0, 2.42, 4.02), (0, 3.05, 4.22)),
    "skull": ("neck2", (0, 3.05, 4.22), (0, 4.95, 3.42)),           # back of the skull to the nose
    "jaw": ("skull", (0, 3.48, 3.83), (0, 4.60, 3.18)),             # hinge below and behind the eye to the chin
    "tail1": ("pelvis", (0, -2.45, 3.75), (0, -3.08, 3.12)),
    "tail2": ("tail1", (0, -3.08, 3.12), (0, -3.50, 2.36)),
    "tail3": ("tail2", (0, -3.50, 2.36), (0, -3.80, 1.60)),
    "tail4": ("tail3", (0, -3.82, 1.56), (0, -4.55, .76)),          # runs out to a point; its last third lies on the ground when it stands
}
SIDE = {                                                            # right side; the left one is the mirror image. Names get .R and .L
    "blade": ("chest", (.46, .55, 4.66), (1.12, 1.62, 3.72)),       # shoulder blade
    "uparm": ("blade", (1.12, 1.62, 3.72), (1.44, .78, 2.42)),      # shoulder to elbow (points back)
    "forearm": ("uparm", (1.44, .78, 2.42), (1.30, 1.46, 1.16)),    # elbow to wrist
    "hand": ("forearm", (1.30, 1.46, 1.16), (1.30, 1.615, .559)),   # wrist to the knuckle line
    "thigh": ("pelvis", (.70, -2.15, 3.30), (1.02, -1.50, 1.85)),   # hip to knee (points forward)
    "shin": ("thigh", (1.02, -1.50, 1.85), (1.00, -2.00, .55)),     # knee to heel joint
    "foot": ("shin", (1.00, -2.00, .55), (1.07, -1.28, .22)),       # heel joint to the ball of the foot
    "fan": ("skull", (.45, 3.45, 4.22), (1.05, 3.10, 4.75)),        # ear fan, turns about its hub
}
# fingers and toes, one plan for both: place across the hand (-1 to 1), lengths of the two bones and the claw, thickness. Two long ones in the middle, a shorter one on each side
FINGERS = [(-1, .36, .30, .28, .112), (-.35, .46, .46, .38, .130), (.35, .46, .46, .38, .130), (1, .36, .30, .28, .112)]
TOES = [(-1, .20, .12, .17, .13), (-.36, .30, .17, .20, .155), (.36, .30, .17, .20, .155), (1, .20, .12, .17, .13)]
FAN_R, RIBS, HS = .97, 10, 1.20                                                # radius of an ear fan, number of its ribs, size of the head

def skeleton():
    r = Rig(); [r.bone(n, *b) for n, b in MID.items()]
    for sg, q in ((1, ".R"), (-1, ".L")):
        for n, (p, h, t) in SIDE.items(): r.bone(n + q, p + q if p in SIDE else p, (sg * h[0], *h[1:]), (sg * t[0], *t[1:]))
    return r
RIG = skeleton(); HAND0 = unit(np.array([[0, .25, -.97], [0, .97, .25], [1, 0, 0]])).T                # the hand's neutral frame: along it, its back, across it

# ---------------------------------------------------------------- poses
def pitch(P, n, deg):
    """Turn a middle bone until it climbs at `deg` above level (90 straight up), whatever its parent does."""
    b = RIG.b[n]; d = b["tail"] - b["head"]; R = rot((1, 0, 0), deg - math.degrees(math.atan2(d[2], d[1]))); par = P.D[b["parent"]][:3, :3] if b["parent"] else np.eye(3); return par.T @ R
def stalk(n=60):
    """The sail stalk in the feeding pose, bent towards the animal by its pull."""
    return spline([(-.42, 5.0, 0), (-.42, 4.85, 1.8), (-.40, 4.10, 4.4), (-.36, 3.28, 6.3), (-.38, 2.86, 7.5), (-.48, 2.50, 8.7), (-.70, 1.85, 10.0), (-.95, 1.0, 11.1)], n)
def on_stalk(z): S = stalk(400); i = int(np.argmin(np.abs(S[:, 2] - z))); return S[i], unit(S[i + 1] - S[i - 1])
def pose(kind="fours"):
    P = Pose(RIG); P.kind = kind; leg = lambda q, x, y, z, turn=0: P.leg("thigh" + q, "shin" + q, "foot" + q, (x, y, z), (.25 if q == ".R" else -.25, 1, 0), rot((0, 0, 1), turn))
    if kind == "fours":
        P.turn("pelvis"); [P.turn(n) for n in ("loin", "ribs", "chest", "blade.R", "blade.L", "neck1", "neck2")]; P.turn("skull", rot((0, 0, 1), -7)); P.turn("jaw", rot((1, 0, 0), 2))
        leg(".R", .95, -1.80, .55, -7); leg(".L", -.95, -2.35, .55, 7)
        for q, x, y in ((".R", 1.32, 1.28), (".L", -1.32, 1.85)): P.leg("uparm" + q, "forearm" + q, "hand" + q, (x, y, 1.16), (.3 if q == ".R" else -.3, -1, 0))
        P.curl = {".R": (-10, 105, 113), ".L": (-10, 105, 113)}
    else:
        R = pitch(P, "pelvis", 72); hip, to = V3(0, -2.15, 3.30), V3(0, -.72, 2.88); h = RIG.head("pelvis"); P.turn("pelvis", R, to - (h + R @ (hip - h)))
        for n, a in (("loin", 78), ("ribs", 75), ("chest", 56), ("neck1", 52), ("neck2", 58)): P.turn(n, pitch(P, n, a))
        for lift in np.arange(-30, 40, .5):                         # the tail goes down until its pad lies on the ground
            for n, a in (("tail1", 236), ("tail2", 238), ("tail3", 230), ("tail4", 196)): P.turn(n, pitch(P, n, a - lift * (n != "tail4")))
            if P.at("tail4", RIG.tail("tail4"))[2] > .13: break
        P.turn("skull", rot((0, 0, 1), -4) @ pitch(P, "skull", 7)); P.turn("jaw", rot((1, 0, 0), -7))
        for q, sg in ((".R", 1), (".L", -1)): P.turn("blade" + q, rot((1, 0, 0), 16) @ rot((0, 1, 0), 0))
        leg(".R", 1.02, -.70, .55, -10); leg(".L", -1.02, -.95, .55, 12); P.curl = {}
        for q, sg, z in ((".R", 1, 5.65), (".L", -1, 8.55)):       # the palm lies against the stalk, the fingers close round it
            c, t = on_stalk(z); d = unit(V3(-.30 * sg, 1, -.12)); d = unit(d - (d @ t) * t); w = t; n = np.cross(w, d); n = n if n[0] * sg > 0 else -n; w = np.cross(d, n); F = np.stack([d, n, w], 1); palm = c + n * .30 - d * .02; P.leg("uparm" + q, "forearm" + q, "hand" + q, palm - d * .50, (.55 * sg, -.10, -1) if sg > 0 else (-1, -.2, -.6), F @ HAND0.T); P.curl[q] = (38, 112, 172)
    return P.rest()

# ---------------------------------------------------------------- the animal
class Puller:
    def __init__(self, P): self.P, self.horn = P, []; self.s = self.sculpt()
    # the head has its own measure: x to the side, f forward along the muzzle, u up, from the back of the skull
    H0, HF = RIG.head("skull"), unit(RIG.tail("skull") - RIG.head("skull")); HU = np.cross(V3(1, 0, 0), HF)
    def hn(self, x, f, u): return self.H0 + (V3(1, 0, 0) * x + self.HF * f + self.HU * u) * HS
    def hd(self, x, f, u, b="skull"): return self.P.at(b, self.hn(x, f, u))
    def hv(self, x, f, u): return self.P.vec("skull", V3(1, 0, 0) * x + self.HF * f + self.HU * u)
    def sculpt(self):
        s, P = Sculpt(), self.P; A = P.at; X = V3(1, 0, 0); up = P.kind == "feed"
        # trunk: one deep barrel, rump to neck, then the belly that hangs from it
        T = [("pelvis", -2.72, 3.44, .64, .68), ("pelvis", -2.10, 3.50, 1.00, .98), ("loin", -1.20, 3.62, 1.08, 1.12), ("ribs", -.20, 3.70, 1.22, 1.22), ("chest", .75, 3.74, 1.20, 1.18), ("chest", 1.50, 3.72, .98, 1.00), ("chest", 2.05, 3.76, .70, .76)]
        s.tube([A(b, (0, y, z)) for b, y, z, _, _ in T], [t[3] for t in T], [t[4] for t in T], X, k=.1, n=20)
        g = V3(0, -.12, -.30) if up else V3(0, 0, 0); s.ball(A("loin", (0, -.62, 2.78)) + g, (1.18, 1.62 if up else 1.50, 1.00 if up else 1.14), P.D["loin"][:3, :3], k=.5)
        s.ball(A("chest", (0, 1.52, 3.34)), (.92, .66, .80), P.D["chest"][:3, :3], k=.35)                                      # one chest
        # tail: as thick as a leg where it starts, then it runs out to a point
        t = [("pelvis", -2.35, 3.58, .80), ("tail1", -2.98, 3.06, .60), ("tail2", -3.40, 2.36, .43), ("tail3", -3.72, 1.66, .29), ("tail4", -4.12, 1.20, .20), ("tail4", -4.53, .78, .09)]
        s.tube([A(b, (0, y, z)) for b, y, z, _ in t], [r * 1.06 for *_, r in t], [r for *_, r in t], X, k=.3, n=16, cap=1.2)
        # neck: thick, low between the shoulders, with a throat that hangs
        n = [("chest", 1.45, 3.84, .84, .88), ("neck1", 2.15, 3.82, .62, .72), ("neck2", 2.72, 3.92, .50, .60), ("skull", 3.22, 4.04, .40, .47)]
        s.tube([A(b, (0, y, z)) for b, y, z, _, _ in n], [q[3] for q in n], [q[4] for q in n], X, k=.25, n=14)
        s.tube([A("skull", (0, 3.62, 3.54)), A("neck2", (0, 2.98, 3.36)), A("neck1", (0, 2.40, 3.18)), A("chest", (0, 1.80, 3.06))], [.12, .20, .34, .56], [.15, .28, .42, .56], X, k=.3, n=12)       # throat, running into the chest
        for sg, q in ((1, ".R"), (-1, ".L")):
            m = lambda b, x, y, z: A(b + q if b in SIDE else b, (sg * x, y, z)); out = P.vec("chest", sg, 0, 0)
            s.muscle([m("skull", .32, 3.42, 3.98), m("neck1", .56, 2.50, 3.62), m("chest", .32, 1.95, 3.10)], .16, .08, k=.08)                                    # side of the neck, ear to breastbone
            s.muscle([m("skull", .20, 3.26, 4.40), m("neck1", .50, 2.35, 4.16), m("blade", .84, 1.38, 4.08)], .40, (.22, .30), flat=1.5, side=P.vec("neck1", .5, 0, -.8 * sg) * sg, k=.28)      # hood muscle, back of the skull to the shoulder blade
            s.muscle([m("ribs", .12, -.40, 4.80), m("chest", .46, .30, 4.66), m("blade", .80, .98, 4.28)], .22, .10, k=.18)                                       # and back to shoulder blade
            with s.group(k=.3):                                     # shoulder and arm
                s.tube([m("blade", .56, .66, 4.36), m("blade", .88, 1.12, 4.10), m("blade", 1.08, 1.54, 3.78)], [.44, .42, .36], [.18, .22, .30], P.vec("blade" + q, 0, .75, .66), k=.15, n=8)     # shoulder blade, under muscle
                s.muscle([m("blade", .80, .80, 4.40), m("blade", 1.06, 1.16, 4.12), m("blade", 1.28, 1.52, 3.80)], .075, .05, k=.14)                              # its crest, only a ridge under the skin
                s.ball(P.at([("blade" + q, 1), ("uparm" + q, 1)], (sg * 1.16, 1.24, 3.50)), .50, k=.28); s.muscle([m("blade", .84, .40, 3.74), m("uparm", 1.18, .72, 3.30), m("uparm", 1.36, .74, 2.86)], .34, .22, k=.28)
                s.ball(m("blade", 1.10, 1.46, 3.68), (.46, .48, .50), k=.25)                                                                                     # shoulder joint under its muscle
                s.muscle([m("blade", 1.10, 1.12, 4.10), m("uparm", 1.42, 1.40, 3.60), m("uparm", 1.55, 1.10, 2.90)], .33, .16, k=.20)                              # deltoid
                s.muscle([m("blade", .96, .56, 3.92), m("uparm", 1.30, .64, 3.28), m("uparm", 1.46, .58, 2.56)], .37, .18, k=.24)                                  # triceps, blade to elbow tip
                s.muscle([m("uparm", 1.20, 1.78, 3.50), m("uparm", 1.36, 1.54, 2.92), m("forearm", 1.38, 1.14, 2.14)], .29, .14, k=.10)                             # biceps
                s.tube([m("uparm", 1.12, 1.62, 3.72), m("uparm", 1.44, .80, 2.42)], [.44, .32], k=.08)
                s.ball(m("forearm", 1.46, .55, 2.46), (.17, .19, .22), k=.09)                                                                                  # elbow tip
                s.tube([m("forearm", 1.44, .80, 2.38), m("forearm", 1.40, 1.08, 1.86), m("forearm", 1.30, 1.50, 1.08)], [.36, .33, .235], k=.09, n=8)
                s.muscle([m("forearm", 1.60, .92, 2.56), m("forearm", 1.62, 1.22, 1.92), m("forearm", 1.38, 1.62, 1.24)], .29, .10, k=.07)                         # the two bellies of the forearm: this animal lives by pulling
                s.muscle([m("forearm", 1.24, .70, 2.36), m("forearm", 1.20, .90, 1.82), m("forearm", 1.25, 1.36, 1.20)], .28, .10, k=.07)
                s.ball(m("forearm", 1.54, 1.50, 1.15), .125, k=.07); s.ball(m("forearm", 1.06, 1.50, 1.15), .115, k=.07)                                       # wrist bones
                self.hand(s, q, sg)
            s.muscle([m("chest", .22, 1.72, 2.92), m("chest", .74, 1.68, 3.06), m("uparm", 1.26, 1.42, 3.10)], .26, .20, k=.28)                                   # breast muscle
            s.muscle([m("loin", .66, -.85, 4.30), m("ribs", 1.12, .10, 3.80), m("uparm", 1.26, .98, 3.22)], .28, .16, flat=2.0, side=P.vec("ribs", 0, .3, 1), k=.16)     # the broad back muscle that does the pulling
            with s.group(k=.2):                                     # hip and leg
                s.muscle([m("pelvis", .40, -2.20, 4.26), m("pelvis", .92, -2.32, 3.58), m("thigh", 1.10, -2.04, 2.60)], .44, .24, k=.24)                          # buttock
                s.tube([m("thigh", .68, -2.15, 3.30), m("thigh", .98, -1.52, 1.90)], [.58, .36], k=.12)
                s.muscle([m("pelvis", .74, -1.72, 3.62), m("thigh", 1.08, -1.40, 2.72), m("thigh", 1.00, -1.32, 1.96)], .40, .15, k=.1)                           # front of the thigh
                s.muscle([m("pelvis", .55, -2.82, 3.45), m("thigh", .98, -2.42, 2.62), m("shin", 1.02, -1.92, 1.62)], .36, .14, k=.1)                             # back of the thigh
                s.ball(m("shin", 1.00, -1.29, 1.88), (.17, .13, .20), k=.08)                                                                                  # kneecap
                s.tube([m("shin", .98, -1.52, 1.80), m("shin", .96, -1.76, 1.15), m("shin", .95, -2.00, .55)], [.35, .29, .25], k=.1, n=8)
                s.muscle([m("shin", .98, -1.78, 1.86), m("shin", 1.00, -2.10, 1.32), m("foot", .95, -2.36, .42)], .27, .10, k=.08)                                 # calf and heel tendon
                s.ball(m("shin", 1.20, -1.98, .60), .11, k=.07); s.ball(m("shin", .72, -1.98, .64), .11, k=.07)                                                # ankle bones
                self.foot(s, q, sg)
        self.head(s); self.skin(s); return s
    def digits(self, s, c, d, n, w, plan, half, bend, k):
        """Fingers or toes from the knuckle line c. bend: how far each bone has turned towards the palm, counted from the hand's own direction."""
        for j, (o, a, b, claw, r) in enumerate(plan):
            p = c + w * o * half - d * (.10 if abs(o) == 1 else 0); at = lambda deg: unit(d * math.cos(math.radians(deg)) - n * math.sin(math.radians(deg)) + w * o * .10); J = [p - d * .12, p, p + at(bend[0]) * a]; J += [J[-1] + at(bend[1]) * b]
            s.tube(J, [r * .92, r * 1.08, r, r * .88], side=w, k=.045); s.ball(J[1], r * 1.18, k=.05); s.ball(J[2], r * 1.14, k=.05)
            tip = [J[-1] - at(bend[1]) * r * .3, J[-1] + at((bend[1] + bend[2]) / 2) * claw * .55, J[-1] + at((bend[1] + bend[2]) / 2) * claw * .55 + at(bend[2] + 12) * claw * .55]; s.tube(tip, [r * .80, r * .62, r * .30], side=w, k=.02, n=7); self.horn.append((spline(tip, 8), r * 1.0))
    def hand(self, s, q, sg):
        M = self.P.D["hand" + q][:3, :3]; d, n, w = (M @ HAND0).T; a, c = self.P.at("hand" + q, RIG.head("hand" + q)), self.P.at("hand" + q, RIG.tail("hand" + q))
        s.tube([a - d * .06, a + d * .22, c + d * .02], [.25, .34, .41], [.22, .20, .17], w, k=.08, n=8); self.digits(s, c, d, n, w, FINGERS, .345, self.P.curl[q], .045)
        for o in (-.36, .36): s.muscle([a + n * .20 + w * o * .3, a + d * .28 + n * .205 + w * o * .25, c + n * .155 + w * o * .34], .036, .030, k=.05)                  # tendons on its back
    def foot(self, s, q, sg):
        A = lambda x, y, z: self.P.at("foot" + q, (sg * x, y, z)); d, w = self.P.vec("foot" + q, 0, 1, 0), self.P.vec("foot" + q, 1, 0, 0); n = V3(0, 0, 1)
        s.ball(A(.95, -2.28, .25), (.27, .27, .25), k=.12); s.tube([A(.95, -2.12, .40), A(.97, -1.72, .37), A(1.00, -1.25, .22)], [.27, .34, .42], [.30, .27, .19], w, k=.12, n=8)
        self.digits(s, A(1.00, -1.16, .175), d, n, w, TOES, .34, (6, 14, 30), .05)
    def head(self, s):
        h, v = self.hd, self.hv; R = np.stack([v(1, 0, 0), v(0, 1, 0), v(0, 0, 1)], 1); side = v(1, 0, 0); S = lambda *r: np.array(r) * HS; jaw = lambda x, f, u: h(x, f, u, "jaw")
        with s.group(k=.14):
            s.ball(h(0, .40, .20), S(.345, .45, .42), R, k=.1)                                                           # brain case, a high forehead like ours
            s.tube([h(0, .50, .06), h(0, .86, .04), h(0, 1.22, -.01), h(0, 1.54, -.055), h(0, 1.78, -.095)], S(.32, .255, .175, .142, .128), S(.36, .315, .235, .185, .150), side, k=.14, n=14, cap=.75)     # the long muzzle: narrow from the front, deeper from the side
            s.tube([jaw(0, .50, -.20), jaw(0, .90, -.25), jaw(0, 1.22, -.275)], S(.23, .185, .13), S(.19, .15, .11), side, k=.12, n=8)                                                                     # lower jaw, grown into the cheek at the back
            for sg in (1, -1):
                s.muscle([h(sg * .13, 1.02, .25), h(sg * .305, .84, .295), h(sg * .375, .58, .23)], .060 * HS, .035, k=.12)      # brow
                s.muscle([h(sg * .20, 1.16, -.06), h(sg * .325, .84, -.085), h(sg * .38, .46, .00)], .066 * HS, .025, k=.16)    # cheekbone, muzzle to ear
                s.muscle([h(sg * .32, .54, .00), h(sg * .31, .60, -.20), h(sg * .20, .70, -.40, "jaw")], .18 * HS, .09, k=.09)  # jaw muscle
                s.ball(h(sg * .36, .34, .12), S(.11, .15, .15), R, k=.13)                                                 # ear root
                s.ball(h(sg * .215, .81, .11), S(.10, .17, .15), R, k=.14)                                             # the eye lies in a full orbit
            s.tube([jaw(0, 1.12, -.285), jaw(0, 1.38, -.305), jaw(0, 1.64, -.310)], S(.135, .112, .088), S(.105, .088, .068), side, k=.05, n=8)                                                            # chin and lower lip
            for sg in (1, -1): s.muscle([h(sg * .085, 1.86, -.190), h(sg * .140, 1.58, -.205), h(sg * .180, 1.24, -.175)], .046 * HS, .035, k=.06)                                                      # soft upper lip that strips leaves
            s.ball(h(0, 1.845, -.03), S(.118, .09, .105), R, k=.05)                                                       # nose pad
            for sg in (1, -1): s.tube([h(sg * .050, 1.96, -.03), h(sg * .100, 1.89, .000), h(sg * .132, 1.78, .012)], S(.040, .046, .014), side=v(0, 0, 1), k=.015, op="cut")      # nostrils
        for sg in (1, -1):                                                                                              # lids round the eye
            c, o = self.eye(sg); a = unit(np.cross(o, v(0, 0, 1))); b = np.cross(a, o); E = c - o * .05 * HS
            s.ball(E, .158 * HS, k=.10); s.muscle([E + (a * .185 - b * .01 + o * .03) * HS, E + (b * .115 + o * .135) * HS, E + (-a * .185 - b * .01 + o * .03) * HS], .046 * HS, .02, k=.04)      # lid over the eyeball, a fold above it
            s.ball(E + (o * .170 - b * .020) * HS, np.array((.112, .050, .105)) * HS, np.stack([a, b, o], 1), k=.018, op="cut")                                                         # and the almond opening
    def eye(self, sg): return self.hd(sg * .285, .82, .125), self.hv(sg * .86, .48, .10)
    def skin(self, s):
        """What the skin shows of the bones below, and where it folds."""
        P, A = self.P, self.P.at; up = P.kind == "feed"
        V = [("neck2", 2.80, 4.60), ("neck1", 2.45, 4.60), ("neck1", 2.10, 4.66), ("chest", 1.78, 4.72)] + [("chest", 1.46 - .3 * i, 4.86 + .04 * i) for i in range(4)] + [("ribs", .26 - .29 * i, 5.0) for i in range(4)] + [("loin", -.90 - .29 * i, 4.95 - .06 * i) for i in range(3)] + [("pelvis", -1.78 - .28 * i, 4.72 - .12 * i) for i in range(3)] + [("tail1", -2.80, 4.1), ("tail2", -3.40, 3.3), ("tail3", -3.95, 2.3)]
        L = s.project([A(b, (0, y, z)) for b, y, z in V]); s.tube(L, [.05] + [.10] * (len(L) - 4) + [.07, .05, .03], k=.2, n=40)                       # the spine: one line under the skin from skull to tail
        for sg, q in ((1, ".R"), (-1, ".L")):
            m = lambda b, x, y, z: A(b + q if b in SIDE else b, (sg * x, y, z))
            for i in range(6):                            # ribs, from the spine down and back
                y = .34 - .29 * i; b = "ribs" if i < 4 else "loin"; s.ridge([m(b, .80, y + .06, 4.40), m(b, 1.16, y - .05, 3.90), m(b, 1.28, y - .14, 3.35), m(b, 1.24, y - .10, 2.90)], [.06, .12, .12, .05], [.0, .036 - .003 * i, .028 - .003 * i, .0], n=12)
            s.ridge([m("pelvis", .30, -1.72, 4.32), m("pelvis", .74, -1.86, 4.12), m("pelvis", .98, -2.05, 3.78)], .11, [.01, .07, .0], n=8)                        # hip bone
            s.ridge([m("loin", 1.02, -1.12, 2.62), m("loin", 1.12, -1.32, 2.40), m("thigh", 1.16, -1.36, 2.20)], .10, [.0, .06, .02], n=8)                        # skin between belly and knee
            for dz in (-.10, .02, .14): s.ridge([m("uparm", 1.20, 1.20, 2.42 + dz), m("uparm", 1.44, 1.20, 2.44 + dz), m("uparm", 1.70, .98, 2.50 + dz)], .045, [0, -.035, 0], n=8, sharp=True)      # folds inside the elbow
            for i in range(4): f = i / 3; s.ridge([m("neck1", .03, 2.35 + .55 * f, 2.80 + .28 * f), m("neck1", .34, 2.30 + .55 * f, 2.98 + .26 * f), m("neck1", .52 - .10 * f, 2.24 + .55 * f, 3.36 + .24 * f)], .07, [-.02, -.035, 0], n=10)      # folds round the throat
            for i in range(3): s.ridge([m("shin", .72, -2.22, .98 + .13 * i), m("shin", .95, -1.55, .92 + .13 * i), m("shin", 1.24, -2.0, 1.0 + .13 * i)], .04, [0, -.022, 0], n=10, sharp=True)      # above the foot
            s.ridge([self.hd(sg * .175, 1.34, -.215), self.hd(sg * .205, 1.16, -.195), self.hd(sg * .235, 1.00, -.140)], .055, [-.012, -.030, 0], n=10)      # the corner of the mouth runs into the cheek
            s.ridge([m("uparm", 1.02, 1.04, 3.02), m("ribs", 1.22, .52, 2.94), m("ribs", 1.24, .0, 3.02)], .10, [.02, .05, 0], n=8)                                # loose skin behind the armpit
        s.ridge([A("chest", (0, 2.02, 3.25)), A("chest", (0, 1.95, 2.95)), A("chest", (0, 1.60, 2.62)), A("chest", (0, 1.0, 2.42))], .10, [.0, .045, .045, .0], n=12)      # breastbone
        for i in range(4): y = -1.5 + .5 * i; s.ridge([A("loin", (-.9, y, 2.45)), A("loin", (0, y + .06, 1.70)), A("loin", (.9, y, 2.45))], .06, [0, -.03, 0], n=12, sharp=True)      # belly folds
    # ------------------------------------------------------------ parts of their own: fans, eyes, whiskers
    def fan(self, sg, nr=26, na=150):
        """A ribbed ear: thin skin on stiff ribs, scalloped rim, cupped forwards. Opens forward and out, so it shows from the side and from the front."""
        q = ".R" if sg > 0 else ".L"; o = self.hd(sg * .42, .32, .13); n = self.hv(sg * .74, .66, .12); e = self.hv(0, 0, 1); e = unit(e - (e @ n) * n); a = unit(np.cross(n, e)); a = a if a @ self.hv(sg, -1, 0) > 0 else -a       # a: out and back, e: up
        th = np.radians(np.linspace(-128, 118, na)); rib = np.radians(np.linspace(-124, 114, RIBS)); gap = rib[1] - rib[0]; k = (th - rib[0]) / gap; web = np.abs(np.sin(np.pi * k)); R = FAN_R * (1 - .13 * web ** 1.4) * (1 + .05 * np.sin(3.1 * th + 1)) * np.interp(np.degrees(th), [-128, -80, 30, 90, 118], [.66, .86, 1.04, 1.0, .86]); R = R * (1 - .30 * np.exp(-((k - 6.5) / .10) ** 2))         # one old tear
        r = np.linspace(.06, 1, nr)[:, None]; near = np.min(np.abs(th[:, None] - rib[None]), 1)[None]; bump = np.exp(-(near * r * R / .020) ** 2) * (.024 - .012 * r); cup = .20 * r ** 2 - .05 * web * r + .018 * np.sin(9 * th) * r ** 3; S = o + (r * R * np.cos(th))[..., None] * a + (r * R * np.sin(th))[..., None] * e + cup[..., None] * n; t = (.012 + bump)[..., None] * n
        V = np.concatenate([(S + t).reshape(-1, 3), (S - t).reshape(-1, 3)]); g = np.arange(nr * na).reshape(nr, na); f = np.stack([g[:-1, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1]], -1).reshape(-1, 4); m = nr * na; F = np.concatenate([f, f[:, ::-1] + m]); rim = np.r_[g[0, :], g[1:, -1], g[-1, ::-1][1:], g[::-1, 0][1:]]; F = np.concatenate([F, np.stack([rim[1:], rim[:-1], rim[:-1] + m, rim[1:] + m], 1)])
        N = normals(V, F); F = F if (N[:m] @ n).mean() > 0 else F[:, ::-1]; dark = np.tile((.25 - .10 * np.exp(-(near * r * R / .016) ** 2) - .12 * np.exp(-((r - .06) / .13) ** 2)).ravel(), 2); return V, F, dark
    def eyes(self):
        out = []
        for sg in (1, -1):
            c, o = self.eye(sg); r = .135 * HS; u, v = np.meshgrid(np.linspace(0, 2 * np.pi, 129), np.linspace(.001, np.pi - .001, 97)); a = unit(np.cross(o, self.hv(0, 0, 1))); b = np.cross(a, o); D = (np.sin(v) * np.cos(u))[..., None] * a + (np.sin(v) * np.sin(u))[..., None] * b + np.cos(v)[..., None] * o; V = (c - o * .05 * HS + D * r).reshape(-1, 3); g = np.arange(97 * 129).reshape(97, 129); F = np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4)
            x, y = (D @ a).ravel(), (D @ b).ravel(); rr = np.hypot(x, y); ray = .85 + .15 * np.sin(np.arctan2(y, x) * 34); bar = smooth((.115 - np.maximum(np.abs(y), np.hypot(np.maximum(np.abs(x) - .30, 0), y))) / .03 + .5); col = np.where(rr < .86, 1.0, .12)[:, None] * ray[:, None] * V3(.62, .27, .035); col = col * (1 - bar)[:, None] + .008 * bar[:, None]; N = normals(V, F); F = F if ((V - c) * N).sum() > 0 else F[:, ::-1]; out.append((V, F, col))
        return out
    def whiskers(self):
        g = np.random.default_rng(4); Vs, Fs, n = [], [], 0
        for sg in (1, -1):
            for i in range(14):
                low = i > 10; f = g.uniform(1.25, 1.78); u = g.uniform(-.20, -.06) if not low else -.37; p = self.hd(sg * np.interp(f, [1.2, 1.8], [.205, .15]) * (.6 if low else 1), f, u, "jaw" if low else "skull"); d = self.hv(sg * g.uniform(.8, 1.1), g.uniform(-.25, .55), g.uniform(-.5, .25) - (.7 if low else 0)); L = g.uniform(.38, .72); t = np.linspace(0, 1, 8)[:, None]; C = p + d * L * t + V3(0, 0, -.16) * L * t ** 2; a = unit(np.cross(d, V3(.1, .2, 1))); b = np.cross(d, a); w = .0058 * (1 - .75 * t)
                ring = np.stack([C + a * w, C + b * w, C - a * w, C - b * w], 1); Vs.append(ring.reshape(-1, 3)); q = np.arange(32).reshape(8, 4); k = np.roll(q, -1, 1); Fs.append(np.stack([q[:-1], k[:-1], k[1:], q[1:]], -1).reshape(-1, 4) + n); n += 32
        return np.concatenate(Vs), np.concatenate(Fs), .62, False
    def paint(self, V):
        """Clay grey, darker only where the family is: the bare stripe from brow to nose, the nose itself, and horn."""
        M = self.P.D["skull"]; Q = ((V - M[:3, 3]) @ M[:3, :3] - self.H0) / HS; x, f, u = Q[:, 0], Q @ self.HF, Q @ self.HU; col = np.full(len(V), .25); line = np.interp(f, [.4, 1.0, 1.8], [.090, .078, .088]); on = smooth((line - np.abs(x)) / .02 + .5) * smooth((f - .40) / .05) * smooth((1.99 - f) / .05) * (u > np.interp(f, [.4, 1.2, 1.7, 1.9], [.1, .0, -.07, -.17])); col = col + (np.interp(f, [1.70, 1.86], [.045, .085]) - col) * on
        for sg in (1, -1): e = np.linalg.norm((np.stack([x - sg * .30, f - .82, (u - .11) * 1.25], 1)), axis=1); col = col - .17 * smooth((.235 - e) / .10) * (x * sg > 0)
        for sg in (1, -1): e = np.linalg.norm(np.stack([x - sg * .42, f - .33, u - .13], 1), axis=1); col = col - .15 * smooth((.215 - e) / .07) * (x * sg > 0)
        nose = np.minimum.reduce([np.linalg.norm(np.stack([x - sg * a, f - b, u - c], 1), axis=1) for sg in (1, -1) for a, b, c in ((.060, 1.95, -.02), (.100, 1.89, .0), (.125, 1.81, .01))]); col = col + (.008 - col) * smooth((.066 - nose) / .02)
        for c, r in self.horn: d = np.min(np.linalg.norm(V[:, None] - c[None, 2:], axis=2), 1) if len(V) < 2e5 else np.min(np.stack([np.linalg.norm(V - p, axis=1) for p in c[2:]]), 0); col = np.where(d < r * .85, .13, col)
        return col
    def solid(self, voxel, box=None):
        """The body as quads. One careful step onto the surface instead of the sculptor's three: those tear where two parts almost touch."""
        V, F = self.s.mesh(voxel, relax=0, project=0, box=box, say=True); V = average(V, F, .6, 5); g = self.s.grad(V, voxel * .4); return average(V - np.clip(g[:, 3:4] / np.maximum((g[:, :3] ** 2).sum(1, keepdims=True), .3), -.3 * voxel, .3 * voxel) * g[:, :3], F, .3), F
    def meshes(self, voxel=.05, box=None, face=.026):
        """Everything as (V, F, grey). The head is meshed finer than the body, because that is where people look."""
        V, F = self.solid(voxel, box); out = []
        if face and box is None: c, r = self.hd(0, .95, -.02), 1.32; v, f = self.solid(face, (c, r)); out = [(v, f, self.paint(v))]; F = F[(np.abs(V[F] - c).max(2) > r - 2 * voxel).any(1)]
        return [(V, F, self.paint(V)), *out, self.fan(1), self.fan(-1), *self.eyes(), self.whiskers()]
