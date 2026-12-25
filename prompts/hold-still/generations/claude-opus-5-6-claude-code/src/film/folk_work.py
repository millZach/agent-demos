"""Kaweah colony about 1886 (two men with the long two-man saw) and the planned burn of June 2019 (crew with drip torches): who they are (GROUPS, built by folk_past.py) and how they move (film).
The two sawyers take their place, their direction and their steps from things.saw_at(t) alone: whatever way the saw goes, they go with it, hands on the grips."""
import folk_past as P, math, os, functools, ground, film as FM
from folk_past import *
try: import things as TH; TH.HELD = TH.HELD or os.path.exists("/root/work/holdstill/share/folk_saw.blend")
except Exception as e: TH = None; print("folk_work: no things", repr(e)[:80])
A_, U_ = ({k: dict(v) for k, v in x.items()} for x in (P.SAW, P.BURN)); U_ = {k: U_[k] for k in (1, 2)}; GROUPS = dict(saw=A_, burn=U_)
SHARE = os.environ.get("FOLK_SHARE", "/root/work/holdstill/share/"); STAND = 25.0                                # second at which the sawyers are built
sm = lambda a, b, x: float((lambda q: q * q * (3 - 2 * q))(min(max((x - a) / (b - a), 0.), 1.)))
_rad = math.radians


# --- the saw ---------------------------------------------------------------------------------------------------------------------------------
SIDE = {1: 1, 2: -1}; FACE = {1: 324., 2: 1.}; REACH = {1: (-.01, -.255), 2: (.015, -.325)}            # which end of the blade each man has, compass he looks to while they stand, where the grip is in his own frame then
CARRY = (.255, -.175); BAR = 1.49; HANDS = {1: dict(l=.100, r=.186), 2: dict(l=.045, r=.146)}; TOP = .182      # grip beside him while he walks; metres of the grip from the middle of the blade; height of each hand on it


def saw_m(t): return np.array(TH.saw_at(t), float)
def bar(k, t, z=0.): return (saw_m(t) @ [SIDE[k] * BAR, 0, z, 1.])[:3]
def own2(az): a = _rad(az); return np.array([[-math.cos(a), -math.sin(a)], [math.sin(a), -math.cos(a)]])      # own frame (x = his left, y = behind him) -> world


def home(k): return bar(k, STAND)[:2] - own2(FACE[k]) @ np.array(REACH[k])


def grips(W):
    """after stand(): both hands close round the upright grip of the saw"""
    k = W.spec["sawyer"]
    for q, sg in (("l", 1), ("r", -1)): W.grip(q, bar(k, STAND, HANDS[k][q]), (0, 0, 1), (-sg * .86, .50, 0), curl=(.70, .74, .78, .80), pole=(sg * .75, .35, -.8))


def keep(W, col, mt, name, k=0):
    """what film(t) needs to know of the standing person: joints in the world"""
    col["names"] = ",".join(W.h.N); col["joints"] = [float(x) for x in W.w(W.h.P).ravel()]; W.say.append("grip %s" % [round(float(np.linalg.norm(W.w(W.h.P[W.h.I["middle_01_" + q]]) - bar(k, STAND, HANDS[k][q]))), 3) for q in "lr"] if k else "")
    if k: lift_braces(W, col); trim_beard(W, col, mt, name)


def lift_braces(W, col, clear=.0055):
    """the straps lie on the ridges of the shirt and span its folds instead of sinking into them"""
    from folk_tack import tree
    from mathutils import Vector
    sh = next(p for p in W.P if p[0] == "shirt"); T = tree(sh[1], [[f[0], f[i], f[i + 1]] for f in sh[2] for i in range(1, len(f) - 1)])
    for o in [o for o in col.all_objects if "_braces" in o.name]:
        V = W.own(np.array([x.co for x in o.data.vertices])).reshape(-1, 6, 3); N = V[:, 1:3].mean(1) - V[:, 4:6].mean(1); N /= np.linalg.norm(N, axis=1)[:, None]; up = np.zeros(len(V)); S = V[:, 5] - V[:, 4]
        for i in range(len(V)):
            for u in (-.1, .15, .4, .6, .85, 1.1):
                p = V[i, 4] + S[i] * u; r = T.ray_cast(Vector(p + N[i] * .05), Vector(-N[i]), .10)
                if r[0] is not None and r[3] > .041: up[i] = max(up[i], clear + .05 - r[3])
        m = np.maximum(up, np.maximum(np.r_[up[1:], 0], np.r_[0, up[:-1]]))
        for _ in range(3): m = np.maximum(up, m * .5 + (np.r_[m[1:], m[-1]] + np.r_[m[0], m[:-1]]) * .25)
        V = V + (N * m[:, None])[:, None]; o.data.vertices.foreach_set("co", W.w(V.reshape(-1, 3)).astype(np.float32).ravel()); o.data.update(); W.say.append("braces up to %.0f mm" % (m.max() * 1000))


def trim_beard(W, col, mt, name):
    """no beard hair hangs in the air beside ears and jaw"""
    import bpy, folk_lib as L; from folk_tack import tree, near
    o = bpy.data.objects.get(name + "_man_beard")
    if o is None or "beard" not in W.st: return
    X = W.st["beard"]; h = W.h; T = tree(h.body()[:13380], [[int(i) for i in h.b["F"][j]] for j in h.b["body"]]); i = h.I["head"]; R0 = (X[:, 0] - h.P[i]) @ h.G[i] + h.J[i]; far = np.array([near(T, p)[2] for p in X[:, -1]]); ok = (np.abs(R0[:, 0]) < .062 * W.s) & (far < np.where(np.abs(R0[:, 0]) < .040 * W.s, .042, .013) * W.s); X = X[ok]; bpy.data.objects.remove(o)
    L.curves(name + "_man_beard", W.w(X.reshape(-1, 3)).reshape(X.shape), np.linspace(.00016, .00007, X.shape[1]), mt["hair"], col); W.say.append("beard %d of %d" % (ok.sum(), len(ok)))


for k in (1, 2):
    A_[k].update(at=functools.partial(home, k), az=FACE[k], gait="walk", stride=1.62, hold="", extra=functools.partial(keep, k=k)); A_[k].pop("floor"); po = {x: y for x, y in A_[k]["pose"].items() if x not in ("hand_l", "hand_r")}; A_[k]["pose"] = {**po, "sawyer": k}
A_[1]["pose"].update(st(4, 1.25), lean=3, head=(0, 0, 2)); A_[2]["pose"].update(st(2, 1.15), lean=0, head=(0, 0, -4))
A_[1]["body"] = {**A_[1]["body"], "height": 1.67}; A_[2]["body"] = {**A_[2]["body"], "height": 1.81}
for v in A_.values(): v.pop("rolled", 0); v["pose"].update(belt=0, cutx=dict(hem=.045, grow2=.0, bag=.0)); v["body"]["squint"] = .3
A_[1].update(shirt=(.33, .295, .235), pants=(.046, .038, .030), up=6); A_[2].update(shirt=(.108, .115, .120), pants=(.090, .074, .054), up=6)

try:                                                                               # only while building: spec key "sawyer" closes the hands before he is dressed
    import folk_person as PE
    if not hasattr(PE.Person, "_sawyer"):
        PE.Person._sawyer = _st = PE.Person.stand
        def _stand(s, _st=_st): s.spec["cut"] = {**s.spec.get("cut", {}), **s.spec.get("cutx", {})}; r = _st(s); (grips(s) if s.spec.get("sawyer") else 0); return r
        PE.Person.stand = _stand; _cg = PE.Person.cargo
        def _cargo(s):
            for w in (.155, .130, .112, .095):                             # as wide as the narrow leg allows
                try: _cg(s, w=w, hh=.17); s.say.append("pockets %.3f" % w); return
                except TypeError: pass
            s.say.append("no pockets")
        PE.Person.cargo = _cargo
except Exception as e: print("folk_work: no folk_person", repr(e)[:80])


def quat_mix(a, b, w):
    """turn matrix between two turn matrices"""
    from folk_human import logm, expm
    return expm(logm(b @ a.T) * w) @ a


class Sawyer:
    """one man at his end of the saw"""
    def __init__(s, k, G):
        s.k, s.G = k, G; N = G.col["names"].split(","); s.I = {n: i for i, n in enumerate(N)}; s.P = np.array(list(G.col["joints"])).reshape(-1, 3); s.hand = {q: [i for i, n in enumerate(N) if n.endswith("_" + q) and n.split("_")[0] in ("hand", "thumb", "index", "middle", "ring", "pinky")] for q in "lr"}; s.az0 = float(G.col["az"]); s.at0 = np.array(list(G.col["at"])); s.g0 = float(ground.height(*s.at0)); s.E = np.broadcast_to(np.eye(4, dtype=float)[:3], (len(N), 3, 4))
        a, b, c, e = TH.T_SAW; s.T = np.arange(a - .05, e + .05, 1 / 480.); v = lambda t: (lambda d: math.degrees(math.atan2(d[0], d[1])))((saw_m(t + .02) - saw_m(t - .02))[:2, 3])
        s.way = v(a + .10), None; s.go_ = c; Z = np.array([s.place(t)[:2] for t in s.T]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Z, axis=0), axis=1))]; s.R = d - np.interp(STAND, s.T, d)
    def walks(s, t):
        a, b, c, e = TH.T_SAW; return (1 - sm(b - .16, b - .02, t), 0.) if t < STAND else (sm(c - .07, c + .11, t), 1.)
    def heading(s, t):
        a, b, c, e = TH.T_SAW; u = min(max(t, a + .04), b - .05) if t < STAND else min(max(t, c + .06), e - .06); d = (saw_m(u + .01) - saw_m(u - .01))[:2, 3]; return math.degrees(math.atan2(d[0], d[1]))
    def place(s, t):
        """x, y, compass, share of the walk, side on which he carries (+1 left)"""
        w, _ = s.walks(t); h = s.heading(t); turn = (h - s.az0 + 180) % 360 - 180; sd = 1. if turn > 0 else -1.; az = s.az0 + turn * w; o = np.array(REACH[s.k]) * (1 - w) + np.array([CARRY[0] * sd, CARRY[1]]) * w; x = bar(s.k, t)[:2] - own2(az) @ o; return x[0], x[1], az, w, sd
    def bones(s, t):
        """-> 4x4 of the whole body, 3x4 of every bone (points of the standing man in the world -> posed, still at his standing place)"""
        G, I, P0 = s.G, s.I, s.P; x, y, az, w, sd = s.place(t); z = float(ground.height(x, y)); a = -_rad(az - s.az0); c_, s_ = math.cos(a), math.sin(a); B = np.eye(4); B[:2, :2] = [[c_, -s_], [s_, c_]]; B[:3, 3] = np.array([x, y, z]) - B[:3, :3] @ [*s.at0, s.g0]; Bi = np.linalg.inv(B); r = float(np.interp(t, s.T, s.R)); f = (r / G.S % 1.) * len(G.A); i = int(f) % len(G.A); u = f - int(f); M = (G.A[i] * (1 - u) + G.A[(i + 1) % len(G.A)] * u).astype(float); M = s.E * (1 - w) + M * w; M = M.copy()
        if w < 1:                                                          # life while they stand: weight shifts a few millimetres, the head turns slowly to the camera
            n = _rad(s.nod(t)) * (1 - w); T = P0[I["head"]]; R = np.array([[math.cos(n), -math.sin(n), 0], [math.sin(n), math.cos(n), 0], [0, 0, 1]]); H_ = np.c_[R, T - R @ T]; q = I["head"]; M[q] = np.c_[M[q][:, :3] @ H_[:, :3], M[q][:, :3] @ H_[:, 3] + M[q][:, 3]]; q = I["neck_01"]; n *= .4; T = P0[q]; R = np.array([[math.cos(n), -math.sin(n), 0], [math.sin(n), math.cos(n), 0], [0, 0, 1]]); H_ = np.c_[R, T - R @ T]; M[q] = np.c_[M[q][:, :3] @ H_[:, :3], M[q][:, :3] @ H_[:, 3] + M[q][:, 3]]
        ap = lambda m, p: m[:, :3] @ p + m[:, 3]
        if w > 0:                                                          # feet follow the slope
            for q in "lr":
                h, kn, an = (I[n + "_" + q] for n in ("thigh", "calf", "foot")); p = ap(M[an], P0[an]); wd = (B @ [*p, 1])[:2]; dz = (float(ground.height(*wd)) - z) * w; T = M[an].copy(); T[2, 3] += dz; s.chain(M, h, kn, an, T, [an, *( [I["ball_" + q]] if "ball_" + q in I else [])], np.array([0, 0, 0.]), keep_end=True, dz=dz)
        s.gap = {}
        for q, sg in (("l", 1.), ("r", -1.)):
            hold = 1. if (q == "l") == (sd > 0) else 1 - sm(.12, .55, w)
            zb = HANDS[s.k][q]; b0, b1 = bar(s.k, STAND, zb), bar(s.k, t, zb + (TOP - zb) * sm(.45, 1., w)); th = a + _rad(28. * sg) * w; R = np.array([[math.cos(th), -math.sin(th), 0], [math.sin(th), math.cos(th), 0], [0, 0, 1]]); Hw = np.eye(4); Hw[:3, :3] = R; Hw[:3, 3] = b1 - R @ b0; T = (Bi @ Hw)[:3]; h = I["hand_" + q]
            if hold < 1:
                if hold <= 0: continue
                R2 = quat_mix(orth(M[h][:, :3]), T[:, :3], hold); p = ap(M[h], P0[h]) * (1 - hold) + ap(T, P0[h]) * hold; T = np.c_[R2, p - R2 @ P0[h]]
            g = s.chain(M, I["upperarm_" + q], I["lowerarm_" + q], h, T, s.hand[q], np.array(own3(s.az0) @ [sg * .55, .55, -.75]) * .10)
            if hold == 1: s.gap[q] = g
        return B, M, (x, y, az)
    def nod(s, t): return s.look[0] + (s.look[1] - s.look[0]) * sm(24.84, 25.22, t)
    look = (0., 0.)
    def chain(s, M, a, b, c, T, tail, pole, keep_end=False, dz=0.):
        """two bones reach so that bone c gets the matrix T; -> metres that are missing"""
        P0 = s.P; ap = lambda m, p: m[:, :3] @ p + m[:, 3]; S, E, C = ap(M[a], P0[a]), ap(M[a], P0[b]), ap(T, P0[c]); l1, l2 = np.linalg.norm(P0[b] - P0[a]), np.linalg.norm(P0[c] - P0[b]); d = C - S; L = np.linalg.norm(d); miss = max(0., L - (l1 + l2) * .999); d = d / L; L = min(L, (l1 + l2) * .999); C1 = S + d * L; h_ = (l1 * l1 - l2 * l2 + L * L) / (2 * L); e = E - S + pole; e = e - d * (e @ d); e /= np.linalg.norm(e) + 1e-9; E1 = S + d * h_ + e * math.sqrt(max(l1 * l1 - h_ * h_, 0)); from folk_human import swing, logm, axang
        for m, p, q0, q1, r0, r1 in ((a, P0[a], S, E1, P0[a], P0[b]), (b, P0[b], E1, C1, P0[b], P0[c])): A = M[m][:, :3]; R = swing(A @ (r1 - r0), q1 - q0) @ A; M[m] = np.c_[R, q0 - R @ p]
        if not keep_end: ax = (C1 - E1) / np.linalg.norm(C1 - E1); tw = float(logm(orth(T[:, :3] @ np.linalg.inv(M[b][:, :3]))) @ ax) * .5; R = axang(ax, tw) @ M[b][:, :3]; M[b] = np.c_[R, E1 - R @ P0[b]]
        T = T.copy(); T[:, 3] += C1 - C
        for i in tail: M[i] = T if not keep_end else np.c_[M[i][:, :3], M[i][:, 3] + [0, 0, dz] + C1 - C]
        return miss
    def go(s, t):
        import folk, bpy
        from mathutils import Matrix
        G = s.G; h = 1 / 240.; X = [s.bones(u) for u in (t - h, t, t + h)]; fps = bpy.context.scene.render.fps; k = folk.H / h; G.still = False; e = G.e; e.rotation_mode = "XYZ"; e.animation_data_clear(); m0 = X[1][0]
        for f in (0, 1, 2):
            m = X[f][0]; an = lambda q: math.atan2(q[1, 0], q[0, 0]); da = (an(m) - an(m0) + math.pi) % (2 * math.pi) - math.pi; at = np.array([*X[1][2][:2], 0]) + (np.array([*X[f][2][:2], 0]) - [*X[1][2][:2], 0]) * k; at[2] = (m0[:3, :3] @ [*s.at0, s.g0] + m0[:3, 3])[2] + ((m[:3, :3] @ [*s.at0, s.g0] + m[:3, 3])[2] - (m0[:3, :3] @ [*s.at0, s.g0] + m0[:3, 3])[2]) * k; r = an(m0) + da * k; R = np.array([[math.cos(r), -math.sin(r), 0], [math.sin(r), math.cos(r), 0], [0, 0, 1]]); e.location = at - R @ [*s.at0, s.g0]; e.rotation_euler = (0, 0, r); e.keyframe_insert("location", frame=f); e.keyframe_insert("rotation_euler", frame=f)
        for c in folk.curves_of(e):
            for q in c.keyframe_points: q.interpolation = "LINEAR"
        for o, p, i, w in G.parts: Q = [w @ x[1][i].astype(np.float32).transpose(0, 2, 1).reshape(-1, 3) for x in X]; G.write(o, Q[1], (Q[2] - Q[0]) / 2 * k * fps)
        G.moved = True


def own3(az): m = np.eye(3); m[:2, :2] = own2(az); return m
def orth(m): u, _, v = np.linalg.svd(m); return u @ np.diag([1, 1, np.linalg.det(u @ v)]) @ v


_c = {}


def saw(t):
    import folk, bpy
    if TH is None or not os.path.exists(SHARE + "folk_saw.blend"): return
    on = TH.T_SAW[0] <= t <= TH.T_SAW[3]; c = folk.show("folk_saw", on)
    if c is None or not on: return
    if "saw" not in _c:
        _c["saw"] = {k: Sawyer(k, folk.Goer(bpy.data.collections[f"folk_saw_{k}"], "saw", k)) for k in (1, 2)}; _c["saw"][1].look = (-16., 8.); _c["saw"][2].look = (10., 4.)
    for w in _c["saw"].values(): w.go(t)


# --- the planned burn ----------------------------------------------------------------------------------------------------------------------------
def torchman(W, col, mt, name):
    keep(W, col, mt, name); soot(col, name)


def soot(col, name):
    """after hours at the fire: shirt with soot and dust, scuffed helmet, worn dark red can"""
    import folk_mats as MT
    k = int(name[-1]); c = U_[k]["shirt"]; sh = MT.cloth(f"folk_burn_{k}_soot", c, dirt=(.085, .062, .042), dust=.62, fade=.22, folds=.003); can = MT.plastic("folk_torch_worn", (.15, .020, .014), .52, .75)
    for o in col.all_objects:
        n = o.name.split("_")[-1]
        if n in ("shirt", "button"): o.data.materials[0] = sh
        elif n == "can": o.data.materials[0] = can


U_[1]["shirt"] = (.36, .222, .046); U_[2]["shirt"] = (.33, .205, .052); U_[1]["helmet"] = U_[2]["helmet"] = (.50, .275, .018);
for k, v in U_.items(): v.update(gait="walk", stride=1.55, hold="r", extra=torchman); v["pose"] = {**v["pose"], "cutx": dict(hem=.022, bag=.0, grow2=.03, folds=1.9)}
T_BURN = (35.00, 36.95)
# second, x, y: they run in through the gap that the fallen limb has torn into the rail (compass 226), walk behind the line of flames in the burnt ground and leave on the left
WAY = {1: [(35.00, -9.6, -7.3), (35.14, -7.1, -6.4), (35.27, -5.25, -6.1), (35.42, -3.55, -6.65), (35.66, -1.70, -7.2), (35.98, -1.22, -8.4), (36.35, -1.62, -9.60), (36.70, -3.39, -11.46)],
       2: [(35.12, -9.6, -7.3), (35.25, -7.1, -6.4), (35.42, -5.35, -6.1), (35.70, -4.15, -6.45), (36.00, -3.0, -6.6), (36.28, -2.2, -7.2), (36.58, -1.95, -8.25), (36.90, -3.0, -10.4)]}


def _way(k):
    """place on the line by the second: smooth curve through the knots -> function(second) = x, y; before and after it goes on in a straight line"""
    W = np.array(WAY[k], float); K, W = W[:, 0], W[:, 1:]; V = np.gradient(W, K, axis=0)
    def at(t):
        if t <= K[0]: return W[0] + V[0] * (t - K[0])
        if t >= K[-1]: return W[-1] + V[-1] * (t - K[-1])
        i = int(np.searchsorted(K, t, "right") - 1); h = K[i + 1] - K[i]; u = (t - K[i]) / h; return (2 * u ** 3 - 3 * u * u + 1) * W[i] + (u ** 3 - 2 * u * u + u) * h * V[i] + (3 * u * u - 2 * u ** 3) * W[i + 1] + (u ** 3 - u * u) * h * V[i + 1]
    return at


class Walker:
    """a firefighter who walks his line: where() for folk.Goer, steps by the metres he has walked"""
    def __init__(s, k, az0): s.at = _way(k); s.T = np.arange(T_BURN[0] - .1, T_BURN[1] + .1, 1 / 240.); X = np.array([s.at(t) for t in s.T]); s.R = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))] + .6 * k; s.az0 = az0
    def where(s, t, sh=None): x = s.at(t); d = s.at(t + .015) - s.at(t - .015); return x[0], x[1], math.degrees(math.atan2(*d)), float(np.interp(t, s.T, s.R)), 1., 9.


def _burners():
    import folk, bpy
    if "burn" not in _c:
        _c["burn"] = {}
        for k in WAY:
            c = bpy.data.collections.get(f"folk_burn_{k}")
            if c: g = folk.Goer(c, "burn", k); g.walk = Walker(k, g.az); g.where = g.walk.where; _c["burn"][k] = g
    return _c["burn"]


def burn(t):
    import folk
    on = T_BURN[0] <= t <= T_BURN[1]; c = folk.show("folk_burn", on)
    if c is None or not on: return
    for g in _burners().values(): g.go(t, [dict(a=T_BURN[0], e=T_BURN[1], home=(0, 0, 0))])


def wicks(t):
    """burning spouts at second t as world points (x, y, z); empty when nobody is there. Needs share/folk_burn.blend: works after film(t) or before it"""
    if not T_BURN[0] <= t <= T_BURN[1]: return []
    import folk
    from mathutils import Vector
    if folk.load("folk_burn") is None: return []
    out = []
    for k, w in _burners().items(): x, y, az, r, *_ = w.where(t); f = (r / w.S % 1.) * len(w.A); i = int(f) % len(w.A); u = f - int(f); A = w.A[i] * (1 - u) + w.A[(i + 1) % len(w.A)] * u; p = A[w.col["names"].split(",").index("hand_r")] @ np.r_[np.array(list(w.col["wick"])).ravel()[:3], 1.]; out.append(tuple(float(c) for c in w.matrix((x, y, -_rad(az - w.az), -w.up)) @ Vector([float(c) for c in p])))
    return out


def film(t):
    if TH is not None:
        there = os.path.exists(SHARE + "folk_saw.blend"); first = there and not TH.HELD; TH.HELD = there
        if first and TH.T_SAW[0] <= t <= TH.T_SAW[3]: TH.saw(t)         # the things of this picture were placed before anybody held the saw
    saw(t); burn(t)
