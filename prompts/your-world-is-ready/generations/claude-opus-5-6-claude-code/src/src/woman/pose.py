"""Her skeleton and how she sits at every second. numpy only (works in Blender too).
World metres: +y is where she looks (the laptop), +x is her right, +z up.  at(t) -> dict with every joint and bone frame.
A key pose is a dict of plain numbers; between two keys the numbers go over softly, so the same skeleton can move later.
Limits a person has: elbow 0..145 degrees, wrist -70..75, neck turn 70, shoulder blade up 60 mm."""
import json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/handkit")
import skel
from skel import unit, frame, mat, rot, MIR

SIZE = .945                                   # her hands against the kit
HR, HL = skel.Hand(SIZE, 1.0), skel.Hand(SIZE, 1.0)
LID_A = np.radians(18)
S_ = np.array([0, math.sin(LID_A), math.cos(LID_A)]); N_ = np.array([0, -math.cos(LID_A), math.sin(LID_A)]); HINGE = np.array([0, -.036, .762])
LIDLEN, LIDTH = .2292, .0056                  # hinge to the upper edge, thickness behind the plane of the screen
TABLE = .74; KEYTOP = .7665; MUG = np.array([-.27, -.12, .74])


def lid(x, down, behind=0.0):
    """a point on the lid: x, metres below the upper edge, metres behind the screen plane"""
    return HINGE + S_ * (LIDLEN - down) - N_ * behind + np.array([x, 0, 0])


F0 = {k: tuple(v) for k, v in skel.REST.items()}


def fingers(**k):
    """mcp, spread, pip, dip for index middle ring little: i m r p ; thumb t=(mc flex, mc spread, mc twist, pp, dp)"""
    p = dict(F0)
    for q, n in zip("imrp", "2345"):
        if q in k:
            a, s, b, c = k[q]; p["pp" + n], p["mp" + n], p["dp" + n] = (a, s, 0), (b, 0, 0), (c, 0, 0)
    if "t" in k:
        a, s, w, b, c = k["t"]; p["mc1"], p["pp1"], p["dp1"] = (a, s, w), (b, 0, 0), (c, 0, 0)
    return p


def turn(yaw=0, pitch=0, roll=0):
    """yaw: to her right, pitch: face / chest up, roll: towards her right shoulder"""
    return rot((0, 0, 1), -yaw) @ rot((1, 0, 0), pitch) @ rot((0, 1, 0), roll)


# ---------------------------------------------------------------- key poses. hip = middle between the hip joints; angles of pelvis, chest, neck, head as (yaw, pitch, roll)
SIT = dict(hip=(-.055, -.632, .550), pelvis=(0, 23, 1), lumbar=(0, 6, 0), chest=(0, -26, 0), neck=(0, -36, 0), head=(-2, -7, 1), jaw=2., shut=0.,
           shR=(.004, .012, .006), shL=(.004, .012, .004), poleR=(.75, -.30, -.62), poleL=(.75, -.30, -.62))
KEYS = {}
KEYS["type"] = dict(SIT, head=(-1, -10, 1),
    wR=(.082, -.232, .789), yR=(-.17, .97, .06), zR=(-.10, -.06, .99), wL=(-.090, -.236, .789), yL=(.15, .97, .05), zL=(.10, -.05, .99),
    fR=fingers(i=(26, 4, 44, 24), m=(20, 0, 46, 26), r=(27, -4, 46, 24), p=(24, -10, 40, 20), t=(6, -4, 0, 10, 12)),
    fL=fingers(i=(30, 4, 40, 22), m=(28, 0, 48, 26), r=(22, -4, 48, 26), p=(26, -10, 38, 20), t=(4, -4, 0, 12, 14)))
KEYS["click"] = dict(SIT, head=(4, -12, 0), chest=(2, -19, 1),
    wR=(.074, -.333, .790), yR=(-.24, .965, -.02), zR=(-.08, .0, .995), wL=(-.088, -.246, .784), yL=(.12, .985, .03), zL=(.12, -.03, .99),
    fR=fingers(i=(22, 5, 22, 12), m=(16, 0, 30, 16), r=(20, -4, 34, 18), p=(18, -10, 32, 16), t=(4, -8, 0, 10, 14)),
    fL=fingers(i=(24, 4, 34, 20), m=(24, 0, 38, 22), r=(24, -4, 38, 22), p=(22, -10, 34, 18), t=(4, -4, 0, 12, 14)))
KEYS["push"] = dict(SIT, pelvis=(0, 16, 1), lumbar=(0, 2, 0), chest=(-7, -29, -1), neck=(-3, -35, 0), head=(-10, -9, -2), shR=(-.002, .034, .012), shL=(.004, .030, -.002),
    wR=(.112, -.066, 1.030), yR=(-.34, .93, .02), zR=(.05, .0, 1), wL=(-.226, -.262, .822), yL=(-.10, .985, -.12), zL=(-.62, -.10, .77),
    fR=fingers(i=(44, 3, 40, 22), m=(46, -1, 40, 22), r=(50, -5, 62, 32), p=(46, -12, 60, 30), t=(14, -2, 0, 16, 18)),
    fL=fingers(i=(16, 6, 24, 14), m=(20, 1, 26, 16), r=(24, -4, 30, 18), p=(26, -10, 32, 18), t=(-10, 14, 0, 4, 8)))
KEYS["up"] = dict(SIT, hip=(-.055, -.640, .553), pelvis=(0, -7, 1), lumbar=(0, 7, 0), chest=(5, 15, -2), neck=(15, 2, 3), head=(49, 14, 5), jaw=33., shut=1.,
    shR=(-.012, -.006, .046), shL=(-.012, -.006, .044), poleR=(.80, .55, .12), poleL=(.86, .30, .12),
    wR=(.036, -.690, 1.384), yR=(-.93, .10, .16), zR=(-.10, -.28, -.95), wL=(-.156, -.690, 1.384), yL=(.93, .10, .16), zL=(.10, -.28, -.95),
    fR=fingers(i=(6, 10, 30, 14), m=(6, 2, 34, 16), r=(8, -5, 34, 16), p=(8, -14, 32, 14), t=(8, 4, 0, 14, 12)),
    fL=fingers(i=(6, 10, 30, 14), m=(6, 2, 34, 16), r=(8, -5, 34, 16), p=(8, -14, 32, 14), t=(8, 4, 0, 14, 12)))
KEYS["rest"] = dict(SIT, hip=(-.055, -.640, .553), pelvis=(0, 0, 0), lumbar=(0, 0, 0), chest=(0, 0, 0), neck=(0, -14, 0), head=(0, 0, 0),          # the pose the cloth is put on in: upright, arms out and a little down
    shR=(0, 0, 0), shL=(0, 0, 0), wR=(.485, -.62, .648), yR=(.74, .10, -.66), zR=(.66, .0, .75), wL=(-.595, -.62, .648), yL=(-.74, .10, -.66), zL=(-.66, .0, .75), fR=F0, fL=F0, poleR=(.1, -.9, .3), poleL=(.1, -.9, .3))
TIMES = [(5.6, "type"), (6.35, "click"), (6.95, "click"), (7.30, "push"), (8.30, "shut"), (9.05, "up"), (10.4, "up")]


KEYS["shut"] = dict(KEYS["push"], shR=(.002, .022, .004))          # the lid is down, her hand rests on it
LIDTIME = (7.30, 8.30)                                               # in between the right hand follows the lid (track.json, made by solve.py follow)
_S = _T = None


def track(k):
    """her right hand when the lid is shut by the part k"""
    global _T
    if _T is None: p = os.path.dirname(os.path.abspath(__file__)) + "/track.json"; _T = json.load(open(p)) if os.path.exists(p) else []
    if not _T: return {}
    u = min(max(k, 0), 1) * (len(_T) - 1); i = min(int(u), len(_T) - 2); return {q: blend(_T[i][q], _T[i + 1][q], u - i) for q in ("wR", "yR", "zR", "fR")}


def solved(k):
    """the key with the hands as solve.py has laid them on what they touch"""
    global _S
    if _S is None:
        p = os.path.dirname(os.path.abspath(__file__)) + "/solved.json"; _S = json.load(open(p)) if os.path.exists(p) else {}
    if k in ("push", "shut"): l = {q: v for q, v in _S.get("push", {}).items() if q[-1] == "L"}; return {**KEYS[k], **_S.get("push", {}), **l, **track(float(k == "shut"))}
    return {**KEYS[k], **_S.get(k, {})}


def blend(a, b, k):
    if isinstance(a, dict):
        return {q: tuple(np.array(a.get(q, F0.get(q)), float) * (1 - k) + np.array(b.get(q, F0.get(q)), float) * k) for q in a}
    return np.asarray(a, float) * (1 - k) + np.asarray(b, float) * k


def numbers(t):
    if isinstance(t, str):
        return solved(t)
    if isinstance(t, tuple):                                   # ("rest", "up", .3): on the way from one key to another
        a, b, k = t; A, B = solved(a) if isinstance(a, str) else a, solved(b); return {q: blend(A[q], B[q], k) for q in A}
    if t <= TIMES[0][0]:
        return solved(TIMES[0][1])
    if LIDTIME[0] <= t <= LIDTIME[1]:
        from woman.touch import shut
        k = shut(t); A, B = solved("push"), solved("shut"); return {**{q: blend(A[q], B[q], k) for q in A}, **track(k)}
    for (a, p), (b, q) in zip(TIMES, TIMES[1:]):
        if a <= t <= b:
            x = (t - a) / (b - a); k = x * x * x * (x * (6 * x - 15) + 10); return {n: blend(solved(p)[n], solved(q)[n], k) for n in KEYS[p]}
    return solved(TIMES[-1][1])


def joints(n):
    """all joints and frames (world, metres). Frames: columns = her right, forward, up"""
    J = {}; hip = np.array(n["hip"], float); Rp = turn(*n["pelvis"]); Rl = turn(*n["lumbar"]); Rc = turn(*n["chest"]); Rn = turn(*n["neck"]); Rh = turn(*n["head"])
    J["hip"] = hip; J["Rp"], J["Rc"], J["Rn"], J["Rh"] = Rp, Rc, Rn, Rh
    J["L5"] = hip + Rp @ [0, -.040, .085]; J["T12"] = J["L5"] + Rl @ [0, -.004, .140]; J["T6"] = J["T12"] + Rc @ [0, -.022, .150]; J["C7"] = J["T12"] + Rc @ [0, .000, .288]
    J["C1"] = J["C7"] + Rn @ [0, .008, .102]; J["head"] = J["C1"] + Rh @ [0, .079, .046]                          # head: the middle between the eyeballs
    J["notch"] = J["T12"] + Rc @ [0, .083, .238]
    for s, k in (("R", 1), ("L", -1)):
        o = np.array(n["sh" + s], float); J["sh" + s] = J["T12"] + Rc @ [k * (.156 - o[0]), .030 + o[1], .232 + o[2]]
        J["acr" + s] = J["sh" + s] + Rc @ [k * .012, -.012, .030]; J["cla" + s] = J["notch"] + Rc @ [k * .018, 0, .004]; J["thigh" + s] = hip + Rp @ [k * .086, 0, 0]
    # arms: the kit thinks in right hands, the left one is solved in a mirrored world
    for s, H in (("R", HR), ("L", HL)):
        y, z = np.array(n["y" + s], float), np.array(n["z" + s], float); h = mat(frame(y, z), n["w" + s]); sh = J["sh" + s]; pole = np.array(n["pole" + s], float)
        if s == "L":
            h = MIR @ mat(frame(y, z), n["wL"]) @ MIR; sh = sh * [-1, 1, 1]
        a, tw = H.arm(h, sh, pole); b = H.fingers(n["f" + s], h); b.update(a)
        if s == "L":
            b = {q: MIR @ m @ MIR for q, m in b.items()}
        J["arm" + s] = b; J["el" + s], J["wr" + s] = b["fore"][:3, 3], b["hand"][:3, 3]; J["twist" + s] = tw; J["slip" + s] = float(np.linalg.norm(b["upper"][:3, 3] - J["sh" + s])); J["sh" + s] = b["upper"][:3, 3]
    # legs: right foot on the floor under the table, left foot tucked under her
    J["kneeR"], J["ankR"], J["toeR"] = np.array([.075, -.245, .505]), np.array([.070, -.150, .085]), np.array([.085, -.010, .028]); J["kneeL"], J["ankL"], J["toeL"] = np.array([-.330, -.335, .512]), np.array([-.045, -.600, .478]), np.array([.115, -.690, .474])
    return J


def at(t):
    return joints(numbers(t))


def tips(J, s):
    """end of every finger (middle of the pad, a little inside the skin)"""
    H = HR if s == "R" else HL; out = []
    for i in range(1, 6):
        m = J["arm" + s]["dp%d" % i]; L = H.length["dp%d" % i]; out.append(m[:3, 3] + m[:3, 1] * (L - .0068 * SIZE) - m[:3, 2] * .0015)
    return np.array(out)


if __name__ == "__main__":
    for k in ("type", "click", "push", "up", "rest"):
        J = at(k); bend = {s: 180 - math.degrees(math.acos(np.clip(unit(J["sh" + s] - J["el" + s]) @ unit(J["wr" + s] - J["el" + s]), -1, 1))) for s in "RL"}
        print(k, {q: np.round(J[q], 3).tolist() for q in ("T12", "C7", "C1", "head", "shR", "shL", "elR", "elL", "wrR", "wrL")}, "elbow", {s: round(v) for s, v in bend.items()}, "slip", round(J["slipR"], 3), round(J["slipL"], 3), "twist", round(J["twistR"]), round(J["twistL"]))
        print("   tips R", np.round(tips(J, "R"), 3).tolist(), "\n   tips L", np.round(tips(J, "L"), 3).tolist())
    print("lid edge", lid(0, 0), "back 14 mm down", lid(0, .014, LIDTH))
