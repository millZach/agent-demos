"""The runner's bones and how they move. Plain numpy, no Blender.

A gallop with two flights in every stride: the hind pair lands and throws it into a long stretched flight, the front pair catches it and folds it into a gathered one. The spine bends and opens with every bound, the shoulder blades slide, the neck holds the head still in space, the short deep tail steers.
Up-and-down and pitch are integrated from the forces of the feet, so its weight is real.
Own frame: faces +y, x to its right, z up, metres; the frame itself travels at V, so world y = own y + V t. t = 0 when the left hind foot lands; everything repeats every T.

    m = moment(t)       m["M"] bone -> 4x4 matrix that moves the drawn body to its place, m["J"] joints of the legs (shoulder or hip, elbow or knee, wrist or heel, knuckles), m["p"] the pose in angles
    m = standing()      the pose the skin is made in"""
import math
import numpy as np
V, T = 12.0, .52; S = V * T; G = 9.81
SINK = .030                                                # how deep the toes press into the clay
X = np.array([1., 0, 0]); V3 = lambda *a: np.array(a, float)
def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def smooth(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
def rx(d): a = math.radians(d); c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])       # + lifts what is ahead
def ry(d): a = math.radians(d); c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(d): a = math.radians(d); c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def mat(R, p): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = p; return M
def about(p, R): p = np.asarray(p, float); return mat(R, p - R @ p)
def bone(d): d = unit(d); r = unit(X - (X @ d) * d); return np.stack([r, np.cross(-d, r), -d], 1)
def down(a): a = math.radians(a); return V3(0, math.sin(a), -math.cos(a))                                                     # 0 straight down, + forward
# ------------------------------------------------ bones, standing
PITCH = math.radians(-17); FW, UPW = V3(0, math.cos(PITCH), math.sin(PITCH)), V3(0, -math.sin(PITCH), math.cos(PITCH)); EYES = V3(0, 1.610, 1.622)
def H(x, f, u): return EYES + X * x + FW * f + UPW * u                                                                         # places on the head: right, towards the nose, up
CHEST = V3(0, .30, 1.30); OFF = dict(f=(0, 0, .085), h=(0, 0, -.125))          # the flesh of the legs is drawn on an animal with a level back; its shoulders sit this much higher, its hips lower
PIV = dict(l1=("chest", (0, .06, 1.405)), l2=("l1", (0, -.11, 1.355)), l3=("l2", (0, -.29, 1.295)), pel=("l3", (0, -.46, 1.235)), t1=("pel", (0, -.74, 1.108)), t2=("t1", (0, -.92, 1.061)), t3=("t2", (0, -1.10, 1.018)), t4=("t3", (0, -1.28, .985)), t5=("t4", (0, -1.45, .968)),
           n1=("chest", (0, .62, 1.315)), n2=("n1", (0, .90, 1.385)), n3=("n2", (0, 1.18, 1.485)), head=("n3", (0, 1.430, 1.585)))
CEN = [("t5", -1.54), ("t4", -1.365), ("t3", -1.19), ("t2", -1.01), ("t1", -.84), ("pel", -.62), ("l3", -.375), ("l2", -.20), ("l1", -.025), ("chest", .12), ("chest", .56), ("n1", .76), ("n2", 1.04), ("n3", 1.305), ("head", 1.460)]; CY = np.array([c for _, c in CEN])
FRONT = dict(sc=(.070, .42, 1.38), a=(.150, .60, 1.06), b=(.172, .365, .800), c=(.150, .455, .375), d=(.150, .515, .078))         # where the flesh of the leg is drawn: blade, shoulder, elbow, wrist, knuckles
HIND = dict(a=(.105, -.56, 1.20), b=(.168, -.300, .870), c=(.135, -.790, .490), d=(.135, -.635, .078))                            # hip, knee, heel, knuckles
REAL = dict(f=dict(b=(.178, .400, .905), c=(.150, .500, .470), d=(.150, .560, .078)), h=dict(b=(.165, -.322, .850), c=(.135, -.765, .568), d=(.135, -.640, .078)))          # where those joints really stand: long feet, high wrists and heels. The flesh is stretched along each bone to fit
FEET = ("fR", "fL", "hR", "hL"); BONES = ["chest", *PIV, "cf", "pf"] + [b + l for l in FEET for b in (("sc",) if l[0] == "f" else ()) + ("up", "lo", "mt", "to", "tp")]
KNUCKLE = .142                                             # from the knuckles to the joint in the middle of the toes
def side(l): return 1 if l[1] == "R" else -1
def _len(l): r, a = REAL[l[0]], V3(*(FRONT if l[0] == "f" else HIND)["a"]) + OFF[l[0]]; b, c, d = (V3(*r[k]) for k in "bcd"); return a, np.linalg.norm(b - a), np.linalg.norm(c - b), np.linalg.norm(d - c), c, d
LEN = {l: _len(l) for l in ("f", "h")}
def _rest(l): a, l1, l2, l3, c, d = LEN[l]; v = c - a; return dict(a=math.degrees(math.atan2(v[1], -v[2])), r=np.linalg.norm(v) / (l1 + l2), x=v[0] / math.hypot(v[1], v[2]), m=math.degrees(math.atan2(d[1] - c[1], c[2] - d[2])), toe=0.0, sc=0.0, slide=0.0)
REST = {l: _rest(l) for l in ("f", "h")}                      # the legs of the standing pose in angles
def along_w(y):
    """The same for many points: weights over BONES."""
    y = np.asarray(y, float); i = np.clip(np.searchsorted(CY, y) - 1, 0, len(CY) - 2); w = np.clip((y - CY[i]) / (CY[i + 1] - CY[i]), 0, 1); w = w * w * (3 - 2 * w); o = np.zeros((len(y), len(BONES))); ix = np.array([BONES.index(b) for b, _ in CEN]); np.add.at(o, (np.arange(len(y)), ix[i]), 1 - w); np.add.at(o, (np.arange(len(y)), ix[i + 1]), w); return o
def along(y): i = int(np.clip(np.searchsorted(CY, y) - 1, 0, len(CY) - 2)); w = float(np.clip((y - CY[i]) / (CY[i + 1] - CY[i]), 0, 1)); w = w * w * (3 - 2 * w); return [(CEN[i][0], 1 - w), (CEN[i + 1][0], w)]
def spine(p):
    """Chest, loin, tail, neck and head. p: chest=(ahead, up, degrees), roll, yaw, sway; degrees for l1..pel (+ rounds the back), n1..head (+ lifts), t1..t5 (+ drops), and sideways with a y behind the name."""
    c = p.get("chest", (0, 0, 0)); D = {"chest": mat(np.eye(3), (p.get("sway", 0), c[0], c[1])) @ about(CHEST, rz(p.get("yaw", 0)) @ ry(p.get("roll", 0)) @ rx(c[2]))}
    for b, (par, q) in PIV.items(): y = p.get(b + "y", 0); D[b] = D[par] @ about(q, rz(y) @ rx(p.get(b, 0)) if y else rx(p.get(b, 0)))
    D["cf"], D["pf"] = D["chest"] @ mat(np.eye(3), OFF["f"]), D["pel"] @ mat(np.eye(3), OFF["h"]); return D
def girdle(D, l, g):
    """The blade slides and turns with the leg, the hip sits still in the pelvis. Returns that bone and the shoulder or hip joint."""
    if l[0] == "h": B = D["pf"]
    else: q = V3(*FRONT["sc"]) * (side(l), 1, 1); B = D["cf"] @ mat(np.eye(3), (0, g.get("slide", 0), 0)) @ about(q, rx(g.get("sc", 0)))
    a = V3(*(FRONT if l[0] == "f" else HIND)["a"]) * (side(l), 1, 1); return B, B[:3, :3] @ a + B[:3, 3]
def leg(D, l, g):
    """One leg from its angles: a line from shoulder to wrist or hip to heel, degrees forward of straight down, r how far stretched, x outwards, m the long foot bone, toe degrees curled, sc turn of the blade."""
    q = side(l); n = {k: V3(*v) * (q, 1, 1) for k, v in (FRONT if l[0] == "f" else HIND).items()}; B, a = girdle(D, l, g); _, l1, l2, l3, _, _ = LEN[l[0]]
    if l[0] == "f": D["sc" + l] = B
    u = unit(down(g["a"]) + X * q * g.get("x", 0)); L = min(g["r"], .998) * (l1 + l2); c = a + u * L; k = (l1 * l1 + L * L - l2 * l2) / (2 * l1 * L); h = math.sqrt(max(1 - k * k, 0)); f = np.cross(X, u); pole = unit(f * (-1 if l[0] == "f" else 1) + X * q * .15); b = a + l1 * (k * u + h * unit(pole - (pole @ u) * u)); d = c + l3 * down(g["m"])
    for k, (i, j), (p0, p1) in (("up", "ab", (a, b)), ("lo", "bc", (b, c)), ("mt", "cd", (c, d))): z = np.linalg.norm(p1 - p0) / np.linalg.norm(n[j] - n[i]); D[k + l] = mat(bone(p1 - p0), p0) @ np.diag([1, 1, z, 1]) @ np.linalg.inv(mat(bone(n[j] - n[i]), n[i]))
    D["to" + l] = mat(rx(-g.get("toe", 0)), d) @ mat(np.eye(3), -n["d"]); D["tp" + l] = D["to" + l] @ about(n["d"] * (1, 1, 0) + (0, KNUCKLE, .052), rx(-g.get("tip", 0))); return np.array([a, b, c, d])
def skeleton(p): D = spine(p); J = {l: leg(D, l, {**REST[l[0]], **p.get(l, {})}) for l in FEET}; return D, J
# ------------------------------------------------ curves
def _hermite(t, y, m, x): i = np.clip(np.searchsorted(t, x, "right") - 1, 0, len(t) - 2); h = np.diff(t)[i]; u = (x - t[i]) / h; return (2 * u ** 3 - 3 * u ** 2 + 1) * y[i] + (u ** 3 - 2 * u ** 2 + u) * h * m[i] + (-2 * u ** 3 + 3 * u ** 2) * y[i + 1] + (u ** 3 - u ** 2) * h * m[i + 1]
def _slopes(t, y): h, d = np.diff(t), np.diff(y) / np.diff(t); m = np.zeros(len(t)); m[1:-1] = (d[:-1] * h[1:] + d[1:] * h[:-1]) / (h[1:] + h[:-1]); m[0], m[-1] = d[0], d[-1]; return m
def cyc(keys, period=T):
    """Smooth periodic curve through (time, value) keys. Returns a function."""
    k = np.array(sorted(keys), float); n = len(k); t = np.r_[k[-3:, 0] - period, k[:, 0], k[:3, 0] + period]; y = np.r_[k[-3:, 1], k[:, 1], k[:3, 1]]; m = _slopes(t, y); return lambda x: _hermite(t, y, m, np.mod(x - k[0, 0], period) + k[0, 0])
def spline(keys, s0, s1): k = np.array(keys, float); t, y = k[:, 0], k[:, 1]; m = _slopes(t, y); m[0], m[-1] = s0, s1; return lambda x: _hermite(t, y, m, x)
# ------------------------------------------------ feet: when each lands, how long it stays, where its knuckles land ahead of the frame, track, share of the weight, lever for pitching
LEGS = dict(hL=dict(hip=(-.105, -.56, 1.075), on=.000, dur=.132, reach=.02, x=-.095, share=.25, lever=-.62), hR=dict(hip=(.105, -.56, 1.075), on=.034, dur=.132, reach=.06, x=.095, share=.25, lever=-.62),
            fR=dict(hip=(.150, .60, 1.145), on=.264, dur=.104, reach=1.15, x=.085, share=.26, lever=.62), fL=dict(hip=(-.150, .60, 1.145), on=.314, dur=.104, reach=1.17, x=-.085, share=.24, lever=.62))
# the long foot bone and the toes through one whole step: share of the time on the ground, then share of the swing
FOOT = dict(h=dict(m=[(0, 33), (.25, 25), (.5, 8), (.75, -17), (1, -43)], ms=[(.09, -64), (.20, -82), (.38, -92), (.55, -64), (.71, -4), (.88, 40)], t=[(0, -9), (.12, 0), (.36, 0), (.60, 0), (.80, 13), (1, 45)], ts=[(.09, 72), (.22, 112), (.40, 142), (.56, 112), (.69, 34), (.80, 0), (.91, -14)]),
            f=dict(m=[(0, 25), (.25, 13), (.5, -3), (.75, -21), (1, -46)], ms=[(.12, -84), (.31, -112), (.49, -72), (.65, 8), (.81, 71), (.92, 50)], t=[(0, -9), (.12, 0), (.36, 0), (.60, 0), (.80, 11), (1, 38)], ts=[(.12, 86), (.29, 138), (.47, 130), (.64, 62), (.81, 4), (.92, -11)]))
TOE = .150                                                 # from the knuckles to where the toes push off
def _curves(k): g, F = LEGS[k], FOOT[k[0]]; d, w = g["dur"], T - g["dur"]; mk = lambda a, b: cyc([(g["on"] + q * d, v) for q, v in F[a]] + [(g["on"] + d + q * w, v) for q, v in F[b]]); return mk("m", "ms"), mk("t", "ts")
MT = {k: _curves(k) for k in LEGS}
def _tips(k): g = LEGS[k]; d, w = g["dur"], T - g["dur"]; return cyc([(g["on"] + q * d, v) for q, v in ((0, -4), (.12, 0), (.36, 0), (.60, 0), (.80, -9), (1, -36))] + [(g["on"] + d + q * w, v) for q, v in ((.10, 6), (.26, 34), (.48, 38), (.70, 16), (.90, -6))])
TP = {k: _tips(k) for k in LEGS}                           # how far the front half of the toes is curled: flat on the ground while the rest rolls off, loose in the air
SC = dict(sc=[(0, 15), (.5, 1), (1, -13)], scs=[(.20, -14), (.45, 0), (.66, 18), (.82, 26)])
SCF = {k: cyc([(LEGS[k]["on"] + q * LEGS[k]["dur"], v) for q, v in SC["sc"]] + [(LEGS[k]["on"] + LEGS[k]["dur"] + q * (T - LEGS[k]["dur"]), v) for q, v in SC["scs"]]) for k in ("fR", "fL")}
# ------------------------------------------------ weight
_q = (np.arange(4000) + .5) / 4000; _shape = lambda q: np.sin(math.pi * q ** .85) ** 1.25; PEAK = {k: T / g["dur"] / np.mean(_shape(_q)) for k, g in LEGS.items()}
def push(k, t):
    """Upward force of one foot now, against body weight."""
    g = LEGS[k]; u = np.mod(t - g["on"], T) / g["dur"]; return g["share"] * PEAK[k] * np.where(u < 1, _shape(np.clip(u, 0, 1)), 0)
def _ride(n=2080, inertia=.55):
    t = np.arange(n) * T / n; dt = T / n; f = sum(push(k, t) for k in LEGS); a = (f / f.mean() - 1) * G; v = np.cumsum(a) * dt; v -= v.mean(); z = np.cumsum(v) * dt; z -= z.mean(); tq = sum(push(k, t) * g["lever"] for k, g in LEGS.items()) * G / inertia; tq -= tq.mean(); w = np.cumsum(tq) * dt; w -= w.mean(); p = np.cumsum(w) * dt; p -= p.mean(); return t, z, np.degrees(p), f
_t, _z, _p, _f = _ride(); NOD = .55
per = lambda y: (lambda t: np.interp(np.mod(t, T), np.r_[_t, T], np.r_[y, y[:1]]))
bob, nod, load = per(_z), per(_p * NOD), per(_f)            # metres, degrees (nose up is +), body weights
fold = cyc([(.000, 36), (.060, 20), (.115, -1), (.165, -15), (.215, -19), (.270, -11), (.330, 8), (.390, 30), (.440, 43), (.485, 43)])        # how far the back is rounded from chest to hips, degrees; below 0 it is hollow
LOW, LEVEL = -.070, -8.0                                    # it runs lower than it stands, its back nearly level
LOOK, NECK_UP = 4.0, -.015                                  # the head: degrees against standing, height against standing
def _body(t):
    b = float(fold(t)); w = 2 * math.pi * t / T; p = dict(chest=(.030 * math.sin(w - 1.1), LOW + float(bob(t)) + .010, LEVEL - .24 * (b - 10) + float(nod(t))), roll=1.7 * math.sin(w + .4), yaw=1.2 * math.sin(w - .5), sway=.010 * math.sin(w + .2))
    for k, s in zip(("l1", "l2", "l3", "pel"), (.20, .26, .28, .26)): p[k] = b * s
    return p
def _neck(p, d): return {**p, "n1": -2 + d, "n2": -3 + d, "n3": -1 + d}
def _steady(n=208):
    """The neck gives way so that the head stays where it is."""
    out = []; z0 = PIV["head"][1][2] + NECK_UP
    for i in range(n):
        p = _body(i * T / n); f = lambda d: (spine(_neck(p, d))["head"][:3, :3] @ V3(*PIV["head"][1]) + spine(_neck(p, d))["head"][:3, 3])[2] - z0; a, b = -30.0, 30.0
        for _ in range(18): c = (a + b) / 2; a, b = (c, b) if f(c) < 0 else (a, c)
        out.append((a + b) / 2)
    q = np.array(out); return q * .93 + q.mean() * .07
_nk = None
def _pel(t): p = _body(t); return p["chest"][2] + sum(p[k] for k in ("l1", "l2", "l3", "pel"))
_pm = float(np.mean([_pel(i * T / 52) for i in range(52)]))
def torso(t):
    """Everything but the legs."""
    global _nk
    if _nk is None: _nk = _steady()
    n = len(_nk); u = (t / T % 1.0) * n; i = int(u); d = lerp(_nk[i % n], _nk[(i + 1) % n], u - i); p = _neck(_body(t), d); p["head"] = LOOK - p["chest"][2] - p["n1"] - p["n2"] - p["n3"]; p["heady"] = -.8 * p["yaw"]; w = 2 * math.pi * t / T
    for i in range(5): lag = _pel(t - .012 - .016 * i) - _pm; p[f"t{i + 1}"] = (2, 1, 0, -2, -3)[i] - (.58, .34, .20, .12, .08)[i] * lag; p[f"t{i + 1}y"] = (1.6, 2.2, 2.8, 3.2, 3.4)[i] * math.sin(w - .7 - .42 * i)          # carried on from the back, late, and working like a rudder
    return p
def print_y(k, n=0): g = LEGS[k]; return V * (g["on"] + n * T) + g["reach"]            # where the knuckles of foot k stand, world y, stride n
def _blade(k, t): s = float(SCF[k](t)); return dict(sc=s, slide=.0021 * s)
def _joint(k, t, D=None): D = D or spine(torso(t)); return girdle(D, k, _blade(k, t) if k[0] == "f" else {})[1]
def _stance(k, t):
    """The heel or wrist while the foot stands: the toes lie still on the ground, then roll up over their tips."""
    g = LEGS[k]; u = np.mod(t - g["on"] + 1e-9, T) - 1e-9; n = round((t - u - g["on"]) / T); q = u / g["dur"]; m, th = float(MT[k][0](t)), float(MT[k][1](t)); up = math.radians(max(th, 0)); sink = SINK * smooth(q / .2) * (1 - .5 * smooth((q - .82) / .18)); ball = V3(g["x"], print_y(k, n) - V * t + TOE * (1 - math.cos(up)), .078 - sink + TOE * math.sin(up)); return ball - LEN[k[0]][3] * down(m)
def _polar(k, t, c=None): v = (_stance(k, t) if c is None else c) - _joint(k, t); return math.degrees(math.atan2(v[1], -v[2])), np.linalg.norm(v) / (LEN[k[0]][1] + LEN[k[0]][2]), v[0] * side(k) / math.hypot(v[1], v[2])
def _swing(k):
    g = LEGS[k]; t0, t1 = g["on"] + g["dur"], g["on"] + T; e = 1e-3; A0, A00, A1, A11 = _polar(k, t0), _polar(k, t0 - e), _polar(k, t1), _polar(k, t1 + e); w = t1 - t0; s0, s1 = [(a - b) / e * w for a, b in zip(A0, A00)], [(a - b) / e * w for a, b in zip(A11, A1)]
    if k[0] == "h": a = [(0, A0[0]), (.09, A0[0] - 9), (.22, A0[0] - 4), (.42, lerp(A0[0], A1[0], .44)), (.62, lerp(A0[0], A1[0], .88)), (.82, A1[0] + 9), (1, A1[0])]; r = [(0, A0[1]), (.09, .965), (.24, .70), (.42, .42), (.58, .35), (.71, .36), (.86, lerp(.36, A1[1], .66)), (1, A1[1])]
    else: a = [(0, A0[0]), (.12, A0[0] - 7), (.30, A0[0] + 8), (.48, 20), (.65, 53), (.81, 69), (.92, 58), (1, A1[0])]; r = [(0, A0[1]), (.12, .84), (.30, .60), (.48, .64), (.65, .88), (.81, .972), (.92, .972), (1, A1[1])]
    return t0, w, spline(a, max(s0[0], -160), s1[0] * .7), spline(r, float(np.clip(s0[1], -1.5, 1.0)), float(np.clip(s1[1], -1.0, 1.0))), (A0[2], A1[2])
SW = None
def step(k, t):
    """One leg in angles, whether it carries weight, how far it is through standing or swinging."""
    global SW
    if SW is None: SW = {q: _swing(q) for q in LEGS}
    g = LEGS[k]; u = np.mod(t - g["on"], T); o = dict(m=float(MT[k][0](t)), toe=float(MT[k][1](t)), tip=float(TP[k](t)), **(_blade(k, t) if k[0] == "f" else {}))
    if u < g["dur"]: a, r, x = _polar(k, t); return dict(a=a, r=r, x=x, **o), True, u / g["dur"]
    t0, w, A, R, xx = SW[k]; q = (u - g["dur"]) / w; return dict(a=float(A(q)), r=float(R(q)), x=lerp(*xx, float(smooth(q))) + .10 * math.sin(math.pi * q) ** 2, **o), False, q
def moment(t):
    p = torso(t); on, ld = {}, {}
    for k in LEGS: p[k], st, q = step(k, t); on[k] = (st, q); ld[k] = float(push(k, t))
    D, J = skeleton(p); return dict(M=D, J=J, p=p, stretch={k: p[k]["r"] for k in LEGS}, on=on, load=ld, t=t)
def standing(): D, J = skeleton({}); return dict(M=D, J=J, p={l: dict(REST[l[0]]) for l in FEET}, stretch={}, on={}, load={k: .25 for k in LEGS}, t=None)
def between(p, s):
    """The pose a part s of the way from standing to p."""
    o = {}
    for k, v in p.items():
        if k in FEET: r = REST[k[0]]; o[k] = {q: lerp(r.get(q, 0), x, s) for q, x in v.items()}
        elif k == "chest": o[k] = tuple(x * s for x in v)
        else: o[k] = v * s
    return o
STAND = dict(fL=dict(a=5, r=.905, m=2), hL=dict(a=-39, r=.70, m=30), head=2)
if __name__ == "__main__":
    import cv2, pathlib
    ROOT = pathlib.Path(__file__).resolve().parent.parent; w, h, s = 640, 380, 128; tt = np.linspace(0, T, 208, endpoint=False); ms = [moment(t) for t in tt]
    for k in LEGS:
        st = np.array([m["on"][k][0] for m in ms]); r = np.array([m["stretch"][k] for m in ms]); tip = np.array([(m["M"]["tp" + k] @ np.r_[V3(*(FRONT if k[0] == "f" else HIND)["d"]) * (side(k), 1, 0) + V3(0, .27, .015), 1])[:3] for m in ms]); ball = np.array([m["J"][k][3] for m in ms]); wy = ball[:, 1] + V * tt
        print(k, "stretch standing %.3f..%.3f swinging %.3f..%.3f" % (r[st].min(), r[st].max(), r[~st].min(), r[~st].max()), "| line %.0f..%.0f deg" % (min(m["p"][k]["a"] for m in ms), max(m["p"][k]["a"] for m in ms)), "| toe tips in the air at least %.3f (whole step %.3f), knuckles %.3f" % (tip[(~st) & (np.array([m["on"][k][1] for m in ms]) > .08) & (np.array([m["on"][k][1] for m in ms]) < .94), 2].min(), tip[:, 2].min(), ball[~st, 2].min()), "| lowest toe tip in the air at", round(float(tt[~st][np.argmin(np.where((np.array([m["on"][k][1] for m in ms])[~st] > .08) & (np.array([m["on"][k][1] for m in ms])[~st] < .94), tip[~st, 2], 9))]), 3), "| print at", round(print_y(k), 2))
    hd = np.array([(m["M"]["head"] @ np.r_[EYES, 1])[:3] for m in ms]); print("bob %.1f cm, nod %.1f..%.1f deg, peak load %.2f g; eyes move %.1f cm up and down, %.1f cm along; stride %.2f m" % ((_z.max() - _z.min()) * 100, _p.min() * NOD, _p.max() * NOD, load(tt).max(), np.ptp(hd[:, 2]) * 100, np.ptp(hd[:, 1]) * 100, S))
    P2 = np.stack([np.stack([m["J"][k] for k in FEET]) for m in ms]); P2[..., 1] += 0; acc = np.diff(np.concatenate([P2, P2[:2]]), 2, axis=0) / (T / 208) ** 2; print("largest acceleration of a joint %.0f m/s2, typical %.0f" % (np.linalg.norm(acc, axis=-1).max(), np.median(np.linalg.norm(acc, axis=-1))))
    def draw(m, name):
        im = np.full((h, w, 3), 255, np.uint8); P = lambda p: (int(w * .46 + p[1] * s), int(h - 40 - p[2] * s)); cv2.line(im, (0, h - 40), (w, h - 40), (190, 190, 190), 1); M = m["M"]; q = lambda b, y, z: P((M[b] @ np.array([0, y, z, 1]))[:3])
        for k, c in dict(fL=(230, 190, 150), hL=(150, 210, 150), hR=(20, 120, 20), fR=(200, 90, 20)).items():
            J = m["J"][k]; tip = (M["tp" + k] @ np.r_[V3(*(FRONT if k[0] == "f" else HIND)["d"]) * (side(k), 1, 0) + V3(0, .27, .015), 1])[:3]; [cv2.line(im, P(a), P(b), c, 5, cv2.LINE_AA) for a, b in zip([*J], [*J[1:], tip])]
            if k[0] == "f": cv2.line(im, P((M["sc" + k] @ np.array([.07 * side(k), .335, 1.38, 1]))[:3]), P(J[0]), c, 7, cv2.LINE_AA)
        L = [q("t5", -1.68, .97)] + [q(b, *PIV[b][1][1:]) for b in ("t5", "t4", "t3", "t2", "t1", "pel", "l3", "l2", "l1")] + [q("chest", .40, 1.40)] + [q(b, *PIV[b][1][1:]) for b in ("n1", "n2", "n3", "head")] + [q("head", *EYES[1:]), q("head", *H(0, .45, -.03)[1:])]; [cv2.line(im, a, b, (0, 0, 0), 7, cv2.LINE_AA) for a, b in zip(L[:-1], L[1:])]; cv2.putText(im, name, (8, 20), cv2.FONT_HERSHEY_SIMPLEX, .5, (0, 0, 0), 1, cv2.LINE_AA); return im
    ims = [draw(standing(), "standing")] + [draw(moment(t), f"t={t:.3f} load {float(load(t)):.1f} back {float(fold(t)):.0f}") for t in np.arange(14) * T / 14]; ims += [np.full_like(ims[0], 255)] * (-len(ims) % 3); cv2.imwrite(str(ROOT / "look/runner/sticks.jpg"), np.concatenate([np.concatenate(ims[i:i + 3], 1) for i in range(0, len(ims), 3)], 0)); print("picture look/runner/sticks.jpg")
