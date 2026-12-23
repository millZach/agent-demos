"""How the listener moves: values in, one 4x4 matrix per bone out. Plain numpy, so the same code runs inside Blender (alien/api.py) and outside (alien/preview.py).
The bones come from bones.json, which skeleton.py writes from the sculpt. Centimetres; a matrix carries resting points to posed points."""
import json, math, pathlib
import numpy as np
A = lambda *v: np.array(v, float)
def unit(v): v = np.asarray(v, float); return v / max(np.linalg.norm(v), 1e-12)
def smooth(a, b, x): t = min(max((x - a) / (b - a), 0), 1); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
_T = json.loads((pathlib.Path(__file__).resolve().parent / "bones.json").read_text()); _K = {k: np.array(v, float) if isinstance(v, list) else v for k, v in _T["k"].items()}
B = {n: (p, np.array(h, float), np.array(t, float)) for n, p, h, t in _T["bones"]}; NAMES = list(B); RAY = _T["rays"]
JOINTS = {k: np.array(v, float) for k, v in _T["joints"].items()}; UPS = {k: np.array(v, float) for k, v in _T["ups"].items()}
SHOULDER, ELBOW, WRIST, HIP, KNEE, HOCK, TOE, EYES, EYE, E_AX, D1, X_H, Y_H, Z_H, R_H = (_K[k] for k in "SHOULDER ELBOW WRIST HIP KNEE HOCK TOE EYES EYE E_AX D1 X_H Y_H Z_H R_H".split()); UPPER, FORE = _K["UPPER"], _K["FORE"]
def from_hand(Q): return np.asarray(Q, float) @ R_H + WRIST

def rot(axis, deg):
    a = unit(axis); t = math.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K
def m4(R=None, t=(0, 0, 0)): M = np.eye(4); M[:3, :3] = np.eye(3) if R is None else R; M[:3, 3] = t; return M
def about(p, R, move=(0, 0, 0)): p = np.asarray(p, float); return m4(R, p - R @ p + np.asarray(move, float))
def app(M, p): return M[:3, :3] @ np.asarray(p, float) + M[:3, 3]
def frame3(d, h): d = unit(d); h = unit(np.asarray(h, float) - np.dot(h, d) * d); return np.stack([d, h, np.cross(d, h)], 1)
def twist_of(R, axis):
    """Angle of R about axis, the rest being a swing."""
    a = unit(axis); w = 1 + np.trace(R); v = A(R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1])
    if w < 1e-6: return 0.0
    return math.degrees(2 * math.atan2(np.dot(v, a), w))
def swing(d0, d1):
    d0, d1 = unit(d0), unit(d1); v = np.cross(d0, d1); c = float(np.dot(d0, d1)); K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / max(1 + c, 1e-6)
STAND = dict(x=0., y=0., z=0., heading=0., hip_drop=0., hip_back=0., pelvis=0., bend=0., chest_turn=0., neck=0., neck_curl=0., pitch=0., yaw=0., roll=0., breath=0., throat=0., halo=1., halo_L=0., halo_R=0., blink=0., blink_L=0., blink_R=0., haw=0., eye_yaw=0., eye_pitch=0., cross=0., brow=0., lips=0., sip=0., nostrils=0., eye_at=None,
    hand_R=(38.0, -8.0, 98.0), hand_L=(-36.5, -12.0, 98.0), point_R=(.02, .10, -1.), point_L=(-.02, .06, -1.), back_R=(.62, .78, 0.), back_L=(-.72, .69, 0.), elbow_R=(.9, -1., 0.), elbow_L=(-.9, -1., 0.), shrug_R=0., shrug_L=0., curl_R=.05, curl_L=.12, spread_R=.2, spread_L=.05, fingers_R={}, fingers_L={}, foot_R=(0., 0., 0.), foot_L=(0., 0., 0.))
def pose(**v):
    """Values -> {bone: 4x4}. Angles in degrees, amounts 0..1, hands in centimetres in the body's own space (x right, y ahead, z up from the ground)."""
    p = dict(STAND); bad = set(v) - set(p)
    if bad: raise KeyError(f"no such pose value: {sorted(bad)}")
    p.update(v); M = {}; root = m4(rot((0, 0, 1), -p["heading"]), (p["x"], p["y"], p["z"])); M["root"] = np.eye(4); X, Y, Zz = A(1, 0, 0), A(0, 1, 0), A(0, 0, 1)
    def fk(n, R=None, move=(0, 0, 0), S=None): par, h, _ = B[n]; Q = np.eye(3) if R is None else R; Q = Q if S is None else Q @ np.diag(S); M[n] = M[par] @ about(h, Q, move)
    fk("hips", rot(X, -p["pelvis"]), (0, -p["hip_back"], -p["hip_drop"])); b = p["bend"]; fk("spine1", rot(X, -b * .30)); fk("spine2", rot(X, -b * .36) @ rot(Zz, -p["chest_turn"] * .4)); fk("chest", rot(X, -b * .34) @ rot(Zz, -p["chest_turn"] * .6)); k = p["breath"]; fk("breath", S=(1 + .05 * k, 1 + .075 * k, 1 + .02 * k))
    nk, cu = p["neck"], p["neck_curl"]; sh = A(.34, .26, .22, .18); cs = A(-.6, -.1, .6, 1.1)
    for i in range(4): fk(f"neck{i + 1}", rot(X, -(nk * sh[i] + cu * cs[i])) @ rot(Zz, -p["yaw"] * .14) @ rot(Y, p["roll"] * .10))
    k = p["throat"]; fk("throat", None, (0, .9 * k, 0), (1 + .12 * k, 1 + .14 * k, 1)); fk("head", rot(Zz, -p["yaw"] * .44) @ rot(Y, p["roll"] * .6) @ rot(X, p["pitch"]))
    s, l = p["sip"], p["lips"]; fk("jaw", rot(X, -(7 * l + 2.5 * s))); fk("lip_lo", rot(X, 14 * s), (0, .55 * s, -.05 * l)); c = p["nostrils"]
    for sd, n in ((1, "R"), (-1, "L")):
        F = A(sd, 1, 1); Xe = E_AX * (A(-1, 1, 1) if sd < 0 else 1); out, fwd, up = Xe; E = B[f"eye_{n}"][1]
        bl = min(1.0, p["blink"] + p[f"blink_{n}"]); ax = np.cross(fwd, up); fk(f"lid_up_{n}", rot(ax, -39 * bl + 3 * p["brow"])); fk(f"lid_lo_{n}", rot(ax, 9.5 * bl)); fk(f"haw_{n}", rot(up, sd * 104 * p["haw"])); fk(f"eye_{n}", rot(Zz, -(p["eye_yaw"] - sd * p["cross"])) @ rot(X, p["eye_pitch"])); fk(f"brow_{n}", None, (0, .1 * p["brow"], .55 * p["brow"]))
        fk(f"lip_up_{n}", rot(X, -9 * s + 5 * l), (-.10 * s * sd, .55 * s, -.42 * s + .12 * l)); fk(f"nose_{n}", rot(Zz, sd * 7 * c), (-.12 * c * sd, 0, 0))
        op = np.clip(p["halo"] + p[f"halo_{n}"], -.3, 1.15); shut = 1 - op; ang = RAY[n]; lo, hi = min(ang), max(ang)
        for i, a in enumerate(ang):                                                    # folding: rays gather towards one line behind the head and swing back along the neck
            to = lerp(a, math.radians(-78) + (a - (lo + hi) / 2) * .11, smooth(0, 1, shut)); spin = rot(Y, -sd * math.degrees(to - a)); d = A(math.cos(to) * sd, 0, math.sin(to)); back = swing(d, unit(lerp(d, A(.02 * sd, -.42, -1.0), .92 * smooth(0, 1, shut)))) if shut > 1e-4 else np.eye(3); fk(f"ray{i + 1}a_{n}", back @ spin); ax2 = np.cross(A(math.cos(a) * sd, 0, math.sin(a)), Y); fk(f"ray{i + 1}b_{n}", rot(ax2, 10 * shut)); fk(f"ray{i + 1}c_{n}", rot(ax2, 16 * shut))
        fk(f"clav_{n}", rot(Y, -sd * 14 * p[f"shrug_{n}"]))
    if p["eye_at"] is not None: go = m4(t=np.asarray(p["eye_at"], float) - app(M["head"], EYES)); M = {n: (m if n == "root" else go @ m) for n, m in M.items()}
    for sd, n in ((1, "R"), (-1, "L")): _arm(M, p, sd, n); _leg(M, p, sd, n)
    return {n: root @ m for n, m in M.items()}
def _two(S, T, a, b, pole):
    """Elbow or knee between S and T for bones a, b, bulging towards pole."""
    d = T - S; L = np.linalg.norm(d); u = d / L; L = min(L, (a + b) * .9995); x = (a * a - b * b + L * L) / (2 * L); h = math.sqrt(max(a * a - x * x, 0)); w = np.asarray(pole, float); w = unit(w - np.dot(w, u) * u); return S + u * x + w * h, S + u * L
def _arm(M, p, sd, n):
    F = A(sd, 1, 1); S0, E0, W0, d1, z0 = SHOULDER * F, ELBOW * F, WRIST * F, D1 * F, Z_H * F; S = app(M[f"clav_{n}"], S0); T = np.asarray(p[f"hand_{n}"], float); E, W = _two(S, T, UPPER, FORE, p[f"elbow_{n}"])
    h0 = np.cross(d1, z0); a, b = unit(E - S), unit(W - E); h1 = np.cross(a, b); Ru = frame3(a, h1) @ frame3(d1, h0).T; Rf = frame3(b, h1) @ frame3(z0, h0).T
    z = unit(np.asarray(p[f"point_{n}"], float)); y = np.asarray(p[f"back_{n}"], float); y = unit(y - np.dot(y, z) * z); Rh = np.stack([np.cross(y, z) * sd, y, z], 1) @ (np.stack([X_H * F, Y_H * F, Z_H * F], 1)).T
    C = M[f"clav_{n}"][:3, :3]; loc = C.T @ Ru; tw = twist_of(loc, d1); half = loc @ rot(d1, -tw * .62); M[f"arm1_{n}"] = m4(C @ half, S - C @ half @ S0); M[f"arm2_{n}"] = m4(Ru, S - Ru @ S0)
    t = twist_of(Rf.T @ Rh, z0)
    for k, nm in ((.08, "fore1"), (.48, "fore2"), (.90, "fore3")): R = Rf @ rot(z0, t * k); M[f"{nm}_{n}"] = m4(R, E - R @ E0)
    M[f"hand_{n}"] = m4(Rh, W - Rh @ W0); cu, sp, ex = p[f"curl_{n}"], p[f"spread_{n}"], p[f"fingers_{n}"]
    for d, J in JOINTS.items():
        cv = np.atleast_1d(ex.get(d, cu)).astype(float); cv = np.resize(cv, 3); pt = [from_hand(j) * F for j in J]; up = (np.asarray(UPS[d], float) @ R_H) * F; ang = A(26, 52, 40) * cv if d[0] == "f" else A(18, 34, 34) * cv; side = {"f1": 1, "f2": -1, "t1": 1.6, "t2": -1.6}[d]
        for k in range(3): dr = unit(pt[k + 1] - pt[k]); ax = unit(np.cross(up, dr)); R = rot(ax, ang[k] - (0 if d[0] == "f" else 0)); R = R @ rot(up, side * sd * 9 * sp) if k == 0 else R; par, h, _ = B[f"{d}_{k + 1}_{n}"]; M[f"{d}_{k + 1}_{n}"] = M[par] @ about(h, R)
def _leg(M, p, sd, n):
    """The heel sinks as the hips come down, as in a squat. Where the foot stands deeper than the body's own ground (at the pool, by 46 cm) the leg would then be too short and the foot would hang over the stone: there the heel comes up again, just as far as the leg needs, and the knee with it."""
    F = A(sd, 1, 1); H = app(M["hips"], HIP * F); m0 = (HOCK - TOE) * F; low = np.asarray(p['foot_' + n], float); toe = TOE * F + low; drop = max(0., HIP[2] - H[2]); tilt = min(38, drop * .62); a, b = np.linalg.norm(KNEE - HIP), np.linalg.norm(HOCK - KNEE)
    over = lambda q: np.linalg.norm(toe + rot(A(1, 0, 0), q) @ m0 - H) - .935 * (a + b); least = min(38, max(0., drop + min(0., low[2])) * .62)
    if tilt > least and over(tilt) > 0:
        lo, hi = least, tilt
        for _ in range(24): mid = (lo + hi) / 2; lo, hi = (lo, mid) if over(mid) > 0 else (mid, hi)
        drop *= lo / tilt; tilt = lo
    Rm = rot(A(1, 0, 0), tilt); hock = toe + Rm @ m0; K, hk = _two(H, hock, a, b, A(sd * (.12 + .010 * drop), 1, .1)); ax = A(1, 0, 0)
    f = lambda a, b: frame3(b - a, ax); Rt = f(H, K) @ f(HIP * F, KNEE * F).T; Rs = f(K, hk) @ f(KNEE * F, HOCK * F).T; M[f"thigh_{n}"] = m4(Rt, H - Rt @ (HIP * F)); M[f"shank_{n}"] = m4(Rs, K - Rs @ (KNEE * F)); M[f"meta_{n}"] = m4(Rm, toe - Rm @ (TOE * F)); M[f"toes_{n}"] = m4(t=p['foot_' + n])
def eye_point(M): H = M["head"]; return app(H, EYES), H[:3, :3] @ A(0, 1, 0), H[:3, :3] @ A(0, 0, 1)      # place, looking direction, up


# ---------- named poses ----------
POSES = {
    "stand": {},
    "raise_hand": dict(hand_R=(43., 48.5, 252.), point_R=(-.15, .22, 1.), back_R=(-.50, -1., .12), elbow_R=(.9, -.1, -1.), shrug_R=.6, curl_R=.10, spread_R=.35, halo_R=-.8, fingers_R=dict(f1=(-.05, .10, .10), f2=(.10, .18, .16), t1=(.0, .15, .2), t2=(.05, .2, .2))),
    # crouched at the rim: ground at z = 0, water 50 cm below it, rim at y = 0, eyes 45 cm above the water looking straight down
    "raise_left": dict(hand_L=(-37., 54., 252.), point_L=(.12, .20, 1.), back_L=(.45, -1., .12), elbow_L=(-.9, -.1, -1.), shrug_L=.6, curl_L=.10, spread_L=.35, fingers_L=dict(f1=(-.05, .10, .10), f2=(.10, .18, .16), t1=(.0, .15, .2), t2=(.05, .2, .2)), curl_R=.12, spread_R=.05),
    "lean_pool": dict(eye_at=(0., 36., -5.), pelvis=66., bend=42., neck=26., neck_curl=-10., pitch=34., hand_R=(41., 8., -40.), hand_L=(-40., 4.5, -40.), point_R=(-.16, 1., -.16), point_L=(.20, 1., -.16), back_R=(.12, .16, 1.), back_L=(-.14, .16, 1.), elbow_R=(1., -.7, .5), elbow_L=(-1., -.7, .5), shrug_R=.3, shrug_L=.3, spread_R=.6, spread_L=.5, foot_R=(10., -50., 0.), foot_L=(-10., -58., 0.),
        fingers_R=dict(f1=(.55, .85, .75), f2=(.75, .95, .7), t1=(.15, .4, .4), t2=(-.10, .35, .4)), fingers_L=dict(f1=(.7, .8, .8), f2=(.6, 1.0, .7), t1=(.2, .35, .5), t2=(-.05, .4, .35)))}
POSES["drink"] = {**POSES["lean_pool"], "eye_at": (0., 37., -36.6), "sip": 1., "lips": .35, "neck": 42., "bend": 50., "pitch": 58.}
def mix(a, b, t):
    """Blend two sets of values."""
    A_, B_ = {**STAND, **POSES[a]} if isinstance(a, str) else {**STAND, **a}, {**STAND, **POSES[b]} if isinstance(b, str) else {**STAND, **b}; out = {}
    for k in A_: x, y = A_[k], B_[k]; x, y = (y if x is None else x), (x if y is None else y); out[k] = None if x is None else {d: tuple(lerp(np.resize(np.atleast_1d(x.get(d, A_["curl" + k[-2:]])), 3), np.resize(np.atleast_1d(y.get(d, B_["curl" + k[-2:]])), 3), t)) for d in JOINTS} if isinstance(x, dict) else tuple(lerp(np.asarray(x, float), np.asarray(y, float), t)) if np.ndim(x) else lerp(x, y, t)
    return out
CROSS = 12.0                                                                   # degrees both eyes turn inwards at the pool, so that the image looks at us (alien/_gaze.py measures it); standing they look a little apart
def _slow(a, b, t): x = min(max((t - a) / (b - a), 0.0), 1.0); return x * x * x * (x * (6 * x - 15) + 10)
# ---- ears by their own time (seconds of the film): (time, how far open). Between two rows one even swing of the rays themselves, slow in, slow out, never past its end (the director, 22 December: every movement fluid, nothing that jerks).
# Seen of it: in our shadow up to own 5.5 s and from 12 to 14.7 s, in the water from own 20 s on; the rest nobody sees. The right ear lies back while the hand beside it is up, so that the shadow of the hand stands alone.
EARS = dict(L=[(-.6, .92), (1.4, 1.0), (5.9, 1.0), (8.1, .25), (11.0, .22), (12.65, 1.0), (13.62, 1.0), (14.85, .62), (19.8, .62), (22.05, 1.02)],
            R=[(-.45, .92), (2.25, .28), (6.0, .28), (8.0, .25), (12.0, .22), (13.62, 1.0), (13.70, 1.0), (14.8, .66), (18.0, .60), (20.1, .60), (22.4, 1.02)])
def ears(t):
    out = {}
    for n, K in EARS.items():
        i = next((i for i in range(len(K) - 1, -1, -1) if t >= K[i][0]), 0)
        if t <= K[0][0] or i == len(K) - 1: out[n] = K[0][1] if t <= K[0][0] else K[-1][1]; continue
        (a, p), (b, q) = K[i], K[i + 1]; e = _slow(a, b, t); s = lambda o: min(max(1 - o, 0.), 1.); S = lerp(*(x * x * (3 - 2 * x) for x in (s(p), s(q))), e); out[n] = 1 - (.5 - math.sin(math.asin(min(max(1 - 2 * S, -1.), 1.)) / 3)) + lerp(max(p - 1, 0), max(q - 1, 0), e)      # pose() bends the rays by 3x^2 - 2x^3 of what is shut: taken back here, so that the rays, not the number, swing evenly
    wander = .03 * math.sin(t * .9); return dict(halo=0.0, halo_R=out["R"], halo_L=out["L"] + wander)
def face(t):
    """What our face does, by its own time (seconds of the film). take/path.py lays it over the values of the body: the ears in the whole film (instead of HALO and HALO_R in src/plan.py), the rest only at the pool.
    The lids move once in the whole film: they open a little wider, slowly, when it sees somebody in the water, and stay so. They never close, not even a little, and nothing here may ever make them (alien/_lids.py checks it). blink below 0 = wider than at rest.
    The eyes turn towards us while the image is still small, then look slowly from one of the other's eyes to the other."""
    t = float(t); wide = _slow(22.0, 23.75, t); a = _slow(22.45, 22.80, t) - 2 * _slow(23.40, 23.72, t) + 1.4 * _slow(24.05, 24.35, t) - .4 * _slow(24.5, 24.8, t)
    return dict(blink=-.16 * wide, blink_L=-.02 * wide, blink_R=0.0, brow=.75 * wide, eye_yaw=1.7 * a, eye_pitch=.57 * wide, cross=CROSS * _slow(20.4, 21.6, t), **ears(t))
