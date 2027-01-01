"""ride.py: where riders, bikes, dog and camera are at step k of the film's clock. 120 steps a second, 45 s = steps 0..5399, film picture n = step 2n.
import ride; a = ride.args("man", k)   or "woman"   (dictionary, see args);  ride.camera(k);  ride.dog(k)  (needs mathutils, so run it inside Blender)
World: metres, z up. Bike frame: origin on the ground between the wheels, +y forward, +x to the rider's right."""
import os, math; os.environ["FPS"] = "120"; os.environ.setdefault("GAPW", "8")
import numpy as np, course10 as C
N = len(C.t); ST = {"man": C.R1, "woman": C.R2}
def level(crank, on, wide):
    """one fixed half turn for every time without pedalling, so the cranks rest level and never jump"""
    co = np.r_[0, (on < .5).astype(int), 0]; a, b = np.where(np.diff(co) == 1)[0], np.where(np.diff(co) == -1)[0]; K = np.zeros(len(on)); k = np.arange(len(on)); D = np.full(len(on), 1e9)
    for i, j in zip(a, b): t = np.round(crank[(i + j) // 2] / np.pi) * np.pi; d = np.maximum(np.maximum(i - k, k - j + 1), 0); m = d < D; K[m] = t; D[m] = d[m]
    lev = np.clip(C.gauss((on < .5).astype(float), wide * C.QF), 0, 1); return crank * (1 - lev) + K * lev
for st, tl in ((C.R1, C.T_LIP - 1.15), (C.R2, C.T_LIP - .58)):
    on = np.clip(C.gauss((C.t < 3.2) | ((C.t > 8.2) & (C.t < 10.2)) | ((C.t > 25.2) & (C.t < 27.2)) | ((C.t > 33) & (C.t < 38.6)), 5 * C.QF), 0, 1); st["ped"] = on
    v = np.gradient(st["s"]); st["crank"] = -np.cumsum(v / 1.9 * on); st["crank"] = level(st["crank"], on, 6)
    near = np.exp(-((C.tau - tl) / .28) ** 2) + np.exp(-((C.tau - tl - .85) / .2) ** 2); st["squat"] = np.clip(near + .25 * np.abs(st["lean"]), 0, 1)
def _R(ax, a):
    c, s = math.cos(a), math.sin(a); return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax], float)
_sm = lambda x: float(C.smooth(x))
_T = None
def surface(x, y, what="T"):
    """height of the finished trail or road (what="T": with standing water, "Z": the mud under it) at world places x, y (numbers or arrays)"""
    global _T
    if _T is None:
        z = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib", "trail30.npz")); _T = {k: {a: z[a + k].astype(float) for a in ("S", "WR", "WL", "Z", "D")} for k in "AB"}
        for q in _T.values(): q["T"] = np.maximum(q["Z"], q["Z"] + q["D"])
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float)); g = np.arange(0, C.S[-1], .5); P = C.at(g); s = np.empty(len(x))
    for i in range(0, len(x), 4000): s[i:i + 4000] = g[((x[i:i + 4000, None] - P[None, :, 0]) ** 2 + (y[i:i + 4000, None] - P[None, :, 1]) ** 2).argmin(1)]
    for _ in range(3): h = C.head(s); b = C.at(s); s = s + (x - b[:, 0]) * -np.sin(h) + (y - b[:, 1]) * np.cos(h)
    h = C.head(s); b = C.at(s); l = (x - b[:, 0]) * np.cos(h) + (y - b[:, 1]) * np.sin(h); out = np.empty(len(s))
    for k, m in (("A", s < 250.0), ("B", s >= 250.0)):
        if not m.any(): continue
        q = _T[k]; a, c = s[m], l[m]; w = np.where(c > 0, np.interp(a, q["S"], q["WR"]), np.interp(a, q["S"], q["WL"])) + .5; z = q[what]; n0, n1 = z.shape; fi = np.clip((a - q["S"][0]) / (q["S"][1] - q["S"][0]), 0, n0 - 1.001); fj = np.clip((c / w + 1) / 2 * (n1 - 1), 0, n1 - 1.001); i, j = fi.astype(int), fj.astype(int); u, v = fi - i, fj - j; out[m] = (z[i, j] * (1 - v) + z[i, j + 1] * v) * (1 - u) + (z[i + 1, j] * (1 - v) + z[i + 1, j + 1] * v) * u
    r = (s > C.S_LIP - C.KICK_L + .02) & (s <= C.S_LIP + .02) & (np.abs(l) < .87); out = np.where(r, np.maximum(out if what == "Z" else out, b[:, 2] + C.kick(np.minimum(s, C.S_LIP)) + .015), out); return out          # on the wooden ramp: top of the planks
_CF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib", "contact.npz"); CT = dict(np.load(_CF)) if os.path.exists(_CF) else None          # contact30.py: both wheels exactly on the ground
_w = np.random.default_rng(77); _WF = _w.uniform(1.2, 9.0, 24); _WP = _w.uniform(0, 6.28, 24); _WA = .010 / np.sqrt(_WF / 1.2) * _w.uniform(.5, 1.2, 24)
def _bump(s): return float((_WA * np.sin(_WF * s + _WP)).sum() / 2.2)          # roughness of the trail under a wheel, metres
RAW = False
K_E, K_D = C.K_E, int(round(6.6 * 120))          # the end of the film: from step K_E on they ride up the road to the truck
def src(k):
    """body, clothes, hair and pedals move at the end as they did K_D steps earlier on the same road; only the way is new"""
    k = min(max(int(k), 0), N - 1); return k - K_D if k >= K_E else k
def rock(who, a):
    """the bike leans a little away from the leg that pushes, more while he stands on the pedals"""
    up = _sm((a["t"] - 32.7) / .5) * (1 - _sm((a["t"] - 35.5) / .5)) if who == "man" else 0.0; return a["ped"] * (.014 + .040 * up) * math.cos(a["crank"] + .3)
def late(who, k):
    """step k of the end: the movements of step k - K_D on the new way; k, n, t and tau in the answer are those of the earlier step, real is the step itself"""
    a = dict(args(who, k - K_D)); st = ST[who]; p, h, pitch = np.array(st["p"][k], float), float(st["h"][k]), float(st["pitch"][k]); lean = float(st["lean"][k]) + rock(who, a)
    if CT is not None and not RAW: p = p + [0, 0, float(CT[who + "_dz"][k])]; pitch = pitch + float(CT[who + "_dp"][k]); a["fork"], a["shock"] = float(CT[who + "_fork"][k]), float(CT[who + "_shock"][k])
    M = np.eye(4); M[:3, :3] = _R("z", h) @ _R("y", -lean) @ _R("x", pitch); M[:3, 3] = p; T = M @ np.linalg.inv(a["M"]); w = lambda q: (T @ np.r_[np.asarray(q, float), 1.0])[:3]
    a.update(M=M, heading=h, pitch=pitch, lean=lean, speed=float(st["v"][k]), roll=-(float(st["s"][k]) - 14) / .365, eye=w(a["eye"]), target=w(a["target"]), real=k); return a
def args(who, k):
    k = min(max(int(k), 0), N - 1); st = ST[who]
    if k >= K_E: return late(who, k)
    t = float(C.t[k]); i24 = k / C.QF; stop = _sm((t - (40.4 if who == "man" else 40.8)) / .7); lk = _sm((t - .15) / .35) * (1 - _sm((t - 1.55) / .45))
    look = lk - .30 * stop if who == "man" else .33 * stop; rc = _sm((t - 42.5) / .8) if who == "man" else 0.0; p = np.array(st["p"][k], float); h = float(st["h"][k]); kk = _sm((i24 - 412) / 14) * (1 - _sm((i24 - 625) / 30)); p = p + np.array([math.cos(h), math.sin(h), 0]) * (-.45 if who == "man" else .25) * kk if "p0" not in st else p
    lean, pitch = float(st["lean"][k]), float(st["pitch"][k]); fk = shk = None
    if CT is not None and not RAW: p = p + [0, 0, float(CT[who + "_dz"][k])]; pitch = pitch + float(CT[who + "_dp"][k]); fk, shk = float(CT[who + "_fork"][k]), float(CT[who + "_shock"][k])
    M = np.eye(4); M[:3, :3] = _R("z", h) @ _R("y", -lean * (1 - stop) - .10 * stop) @ _R("x", pitch); M[:3, 3] = p
    tgt = np.array(C.eye[k]) + [0, 0, .105] + C.FWD(np.array([C.yaw[k]]))[0] * -.03 + np.array([.025 * math.sin((t - 43) * 11) * rc, 0, 0])
    o = dict(k=k, n=k / 2, t=t, tau=float(C.tau[k]), M=M,          # M: bike frame -> world; t: film seconds, tau: real seconds (stands almost still in the slow motion), drive cloth and hair with tau
                roll=-(float(st["s"][k]) - 14) / .365, crank=float(st["crank"][k]), ped=float(st["ped"][k]),          # wheel turn and crank turn about +x (radians); ped 1 = pedalling, 0 = cranks level, standing
                fork=float(np.clip(.030 * (1 - float(st["fly"][k])) + (_bump(float(st["s"][k]) + .62) + .045 * max(0.0, float(st["squat"][k]) - .3)) * (1 - stop) * min(1.0, abs(float(st["v"][k])) / 3), 0, .12)), shock=float(np.clip(.020 * (1 - float(st["fly"][k])) + (.6 * _bump(float(st["s"][k]) - .60) + .025 * max(0.0, float(st["squat"][k]) - .3)) * (1 - stop) * min(1.0, abs(float(st["v"][k])) / 3), 0, .06)),          # metres the fork and the rear shock are pressed in
                squat=float(st["squat"][k]), fly=float(st["fly"][k]), lean=lean, pitch=pitch, speed=float(st["v"][k]), heading=h, rate=float(C.rate(np.array([t]))[0]),          # rate: 1 = real time, .08 in the slow motion
                stop=stop, look=look, reach=rc, target=tgt,          # stop 0..1: he/she has stopped and stands; look: head turn in half radians to the left; reach 0..1: the man's right hand goes to target (world) and pats the dog's head
                eye=np.array(C.eye[k], float))
    if fk is not None: o["fork"], o["shock"] = fk, shk
    return o
def camera(k):
    """film camera: 4x4 matrix (Blender camera axes) and lens in mm on a 36 mm wide sensor"""
    k = min(max(int(k), 0), N - 1); m = np.eye(4); m[:3, :3] = C.cam_rot[k]; m[:3, 3] = C.cam_pos[k]; return m, float(C.lens[k])
_D = None
def dog(k):
    """skeleton of the flying dog: bones (names), rest (joint places at rest), Q (joint places now), R (turn of every bone, 3x3), all in the dog's frame (+y forward), W = 4x4 dog frame -> world"""
    global _D; import dog4
    if _D is None: _D = object.__new__(dog4.Dog3)
    Q, R = _D.air(float(C.PH[k]), float(C.U_AIR[k])); return dict(bones=dog4.BN, rest=dog4.REST, Q=Q, R=R, W=C.leap_frame(k), t=float(C.t[k]), u=float(C.U_AIR[k]))
