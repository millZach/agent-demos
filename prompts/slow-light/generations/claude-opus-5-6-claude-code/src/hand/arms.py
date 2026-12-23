"""Everything our arms do in the film, as one call for take/path.py. Plain numpy, no Blender. A pure function of time.

    v = arms.film(v, t, at, heading)        v: the body's pose values at its own time t with the arms only hanging and swinging; at, heading: where the body's root stands (metres, degrees)
Gives v back with: loose fingers while the arms hang, the raised hand (gesture.py), a start when the runner passes, and at the pool both hands reaching for the two slabs, landing and staying there (rim.py).
Before HAND start, between the raise and the pool, everything but the fingers is the take's own.   FILES: what the result depends on, for a cache key."""
import importlib.util as _u, math, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; A = lambda *v: np.array(v, float)
FILES = [f"hand/{n}" for n in ("arms.py", "gesture.py", "rim.py", "rim.json", "solver.py", "hold.py", "bones.json")] + ["tex/walk_stones.npz"]
def _own(name):
    n = "hand_" + name
    if n not in sys.modules: q = _u.spec_from_file_location(n, HERE / f"{name}.py"); m = _u.module_from_spec(q); sys.modules[n] = m; q.loader.exec_module(m)
    return sys.modules[n]
GE, RIM = _own("gesture"), _own("rim"); plan = GE.plan; ease = GE.ease
LOOSE = dict(R=dict(f1=(.30, .34, .32), f2=(.42, .42, .36), t1=(.30, .34, .30), t2=(.22, .36, .34)), L=dict(f1=(.40, .38, .34), f2=(.32, .36, .30), t1=(.34, .30, .30), t2=(.28, .38, .34)))
X, Y, Zz = np.eye(3); S = GE.S if hasattr(GE, "S") else _own("solver")
def _face(v):
    """How the head is turned in the body's own space: only the turns of the chain hips to head in alien/pose.py."""
    rot = S.rot; b, nk, cu = v["bend"], v["neck"], v["neck_curl"]; ct = v.get("chest_turn", 0.0); R = rot(X, -v["pelvis"]) @ rot(X, -b * .30) @ rot(X, -b * .36) @ rot(Zz, -ct * .4) @ rot(X, -b * .34) @ rot(Zz, -ct * .6)
    for q, c in zip((.34, .26, .22, .18), (-.6, -.1, .6, 1.1)): R = R @ rot(X, -(nk * q + cu * c)) @ rot(Zz, -v["yaw"] * .14) @ rot(Y, v["roll"] * .10)
    return R @ rot(Zz, -v["yaw"] * .44) @ rot(Y, v["roll"] * .6) @ rot(X, v["pitch"])
def keep_face(old, new):
    """Turns the head of the new pose so that it looks exactly where it looked in the old one: our eyes and our image do not move when the trunk does."""
    G = _face(old); v = dict(new); q = np.array([v["pitch"], v["yaw"], v["roll"]], float)
    def miss(q): R = _face({**v, "pitch": q[0], "yaw": q[1], "roll": q[2]}) @ G.T; return np.degrees(np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / 2)
    for _ in range(4): m = miss(q); J = np.stack([miss(q + e) - m for e in np.eye(3)], 1); q = q - np.clip(np.linalg.solve(J + np.eye(3) * 1e-6, m), -25, 25)
    v["pitch"], v["yaw"], v["roll"] = (float(x) for x in q); return v
CHAIN = ("hips", "spine1", "spine2", "chest", "neck1", "neck2", "neck3", "neck4", "head"); _H = np.array([S.B[n][1][1:] for n in CHAIN]); _L = np.diff(_H, axis=0); _EY = np.asarray(S.EYES, float)[1:] - _H[-1]
def hip_height(eye_z, pelvis, bend, neck, curl, face):
    """How high the hips stand (cm) when the eyes are held at a height and the face looks face degrees down: the chain of alien/pose.py from the side."""
    c = np.cumsum(np.r_[pelvis, bend * A(.30, .36, .34), neck * A(.34, .26, .22, .18) + curl * A(-.6, -.1, .6, 1.1)]); a = np.radians(np.r_[c, face]); d = np.vstack([_L, _EY]); return eye_z - float((-d[:, 0] * np.sin(a) + d[:, 1] * np.cos(a)).sum())
HIPS = ((20.4, 97), (21.0, 92), (21.7, 91), (22.0, 90), (22.4, 81), (22.8, 67), (23.2, 55), (23.6, 44), (23.9, 34), (24.25, 21))      # how high they stand over the ground, seconds and cm: we squat down behind the rim; the legs reach no further
NECK = ((20.4, 1), (21.2, 27), (21.8, 26), (22.3, 12), (23.0, -3), (23.4, 2), (23.8, 14), (24.25, 27))                                               # the neck stays in line with the back until the hands carry, then it goes down to the water
def curve(K, t):
    """Smooth through (time, value): no overshoot, no corner."""
    T, Y = np.array(K, float).T; d = np.diff(Y) / np.diff(T); m = np.r_[0, [0 if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(d[:-1], d[1:])], 0]; t = float(np.clip(t, T[0], T[-1])); i = min(int(np.searchsorted(T, t, side="right")) - 1, len(T) - 2); h = T[i + 1] - T[i]; x = (t - T[i]) / h; return float(Y[i] * (1 + 2 * x) * (1 - x) ** 2 + m[i] * h * x * (1 - x) ** 2 + Y[i + 1] * x * x * (3 - 2 * x) - m[i + 1] * h * x * x * (1 - x))
def heavy(v, t):
    """Something heavy leans down to drink: it squats, the back sinks between the arms and the neck stays flat, so the elbows must bend; the shoulders rise beside the neck, the left one hangs deeper, and the weight goes from side to side. The eyes and the direction of the face stay the take's own."""
    B = plan.BEATS; k = B["lean"] - 21.7; e = lambda a, b: ease(a + k, b + k, t); on = e(20.2, 20.65)
    if on <= 0: return v
    face = v["pelvis"] + v["bend"] + v["neck"] + v["neck_curl"] - v["pitch"]; hz, nk, cu = curve(HIPS, t - k), curve(NECK, t - k), -8.0; lo, hi = 0.0, 125.0
    for _ in range(18): m = (lo + hi) / 2; lo, hi = (m, hi) if hip_height(v["eye_at"][2], .56 * m, .44 * m, nk, cu, face) < hz else (lo, m)
    mix = lambda a, b: float(a) * (1 - on) + float(b) * on; new = dict(v, pelvis=mix(v["pelvis"], .56 * lo), bend=mix(v["bend"], .44 * lo), neck=mix(v["neck"], nk), neck_curl=mix(v["neck_curl"], cu)); new["pitch"] = new["pelvis"] + new["bend"] + new["neck"] + new["neck_curl"] - face
    sway = e(21.2, 22.4); load = e(22.3, 23.7); new["chest_turn"] = v.get("chest_turn", 0.0) + sway * (7.5 + 2.2 * math.sin(t * 1.55 + .4) + 1.2 * math.sin(t * 2.7)); new["shrug_R"], new["shrug_L"] = mix(v["shrug_R"], .55 + .75 * load), mix(v["shrug_L"], .35 + .55 * load); return keep_face(dict(v), new)
def film(v, t, at, heading=0.0, swing=None):
    v = dict(v); t = float(t); B = plan.BEATS; hit = plan.RUNNER["passes"] + .03; jump = ease(hit, hit + .11, t) * (1 - ease(hit + .20, hit + .95, t))
    for i, n in enumerate("RL"):                                                        # hanging hands are never quite still and never quite open
        a = .06 * GE.drift(t, 60 + i, .17); v[f"fingers_{n}"] = {d: tuple(float(x) for x in np.array(q) + a * A(1, .8, .5) + jump * A(.55, .50, .35)) for d, q in LOOSE[n].items()}
        if jump > 0: s = 1 if n == "R" else -1; v[f"hand_{n}"] = tuple(np.asarray(v[f"hand_{n}"], float) + jump * A(1.5 * s, 4.0, 5.5)); v[f"shrug_{n}"] = float(v[f"shrug_{n}"]) + .30 * jump
    v = heavy(GE.raised(v, t), t); load = ease(B["lean"] + .45, B["lean"] + 1.55, t)
    l = B["lean"]; v = RIM.reach(v, at, heading, t, ease(B["rim"] + .15, l + .15, t), sides="R", heavy=load, feel=ease(l - .05, l + .95, t), longer=7 * (1 - ease(l + 1.15, l + 1.9, t)))      # the right hand goes first, opens and feels for the stone
    v = RIM.reach(v, at, heading, t, ease(B["rim"] + .55, l + .60, t), sides="L", heavy=load, feel=ease(l + .45, l + 1.35, t), lift=10 * (1 - ease(l + 1.12, l + 1.62, t)))                   # the left one follows and lands when the right one carries
    return v
