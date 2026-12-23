"""Our own movement, as pure functions of time: where the eyes are, where they look, how the body stands.
Plain numpy, runs in Blender and outside. Metres, seconds, degrees. Works from -12 s (the light of old moments still arrives) to 26 s.

    import path
    p, yaw, tilt, roll = path.eye(t)       the eyes: place, turn to the right, tilt down, head leaning to the right
    path.matrix(t)                         the same as a 4x4 camera matrix (looks along -Z, +Y up)
    path.body(t)                           values for alien/pose.py plus "at" (place of the body's root in the world, metres) and "heading"
    path.focus(t)                          metres the eye is focused at
    path.ev(t)                             exposure for finish/finish.py, in stops: one slow rise at the pool
    python take/path.py                    prints the take; draws take/look of the curves into look/take/path.jpg

How it is made: a speed along the way gives footfalls; footfalls give rise and fall, sway and small shocks; the gaze goes from one thing to the next as slowly in as out, and the head carries it as evenly as a calm walker does,
so the picture is steady while the near ground moves a little with the steps. Everything is worked out once on a fine time grid and then read off, so any frame can be made on its own."""
import json, math, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent
sys.path[:0] = [p for p in (str(ROOT / "src"),) if p not in sys.path]
import plan
rad, deg = math.radians, math.degrees
def smooth(x): x = np.clip(x, 0, 1); return x * x * x * (x * (6 * x - 15) + 10)                 # starts and stops without a jerk
def ramp(t, a, b): return smooth((np.asarray(t, float) - a) / (b - a))
def lerp(a, b, k): return a + (b - a) * k
def knots(K, t):
    """Smooth curve through rows (time, value[, speed]); without a speed the curve picks one that never overshoots."""
    K = [tuple(k) for k in K]; T = np.array([k[0] for k in K], float); Y = np.array([k[1] for k in K], float); n = len(T); d = np.diff(Y) / np.diff(T); V = np.zeros(n)
    for i in range(1, n - 1): V[i] = 0 if d[i - 1] * d[i] <= 0 else 2 * d[i - 1] * d[i] / (d[i - 1] + d[i])
    for i, k in enumerate(K): V[i] = k[2] if len(k) > 2 else V[i]
    t = np.asarray(t, float); i = np.clip(np.searchsorted(T, t, side="right") - 1, 0, n - 2); h = T[i + 1] - T[i]; x = np.clip((t - T[i]) / h, 0, 1); a, b, u, w = Y[i], Y[i + 1], V[i] * h, V[i + 1] * h; D = b - a
    return a + u * x + (10 * D - 6 * u - 4 * w) * x ** 3 + (-15 * D + 8 * u + 7 * w) * x ** 4 + (6 * D - 3 * u - 3 * w) * x ** 5
def spline(K, t):
    """The evenest curve through rows (time, value): speed and bend run on through every row. The first and the last row also carry their speed."""
    x, y = np.array([k[:2] for k in K], float).T; h = np.diff(x); n = len(x); A = np.eye(n); b = np.zeros(n); b[0], b[-1] = K[0][2], K[-1][2]
    for i in range(1, n - 1): A[i, i - 1:i + 2] = h[i], 2 * (h[i - 1] + h[i]), h[i - 1]; b[i] = 3 * (h[i] / h[i - 1] * (y[i] - y[i - 1]) + h[i - 1] / h[i] * (y[i + 1] - y[i]))
    v = np.linalg.solve(A, b); t = np.asarray(t, float); i = np.clip(np.searchsorted(x, t, side="right") - 1, 0, n - 2); u = np.clip((t - x[i]) / h[i], 0, 1); return y[i] * (1 + 2 * u) * (1 - u) ** 2 + h[i] * v[i] * u * (1 - u) ** 2 + y[i + 1] * u * u * (3 - 2 * u) + h[i] * v[i + 1] * u * u * (u - 1)
HZ = 240; T = np.arange(-12 * HZ, 26 * HZ + 1) / HZ; N = len(T)
at = lambda A, t: np.interp(t, T, A)

# ------------------------------------------------------------------ the way
W = plan.WAY; _p = np.array(W, float); _p = np.vstack([2 * _p[0] - _p[1], _p, 2 * _p[-1] - _p[-2]]); _o = []
for i in range(1, len(_p) - 2):
    for u in np.arange(60) / 60: _o.append(.5 * (2 * _p[i] + (_p[i + 1] - _p[i - 1]) * u + (2 * _p[i - 1] - 5 * _p[i] + 4 * _p[i + 1] - _p[i + 2]) * u * u + (3 * _p[i] - _p[i - 1] - 3 * _p[i + 1] + _p[i + 2]) * u ** 3))
LINE = np.array(_o + [_p[-2]]); LEN = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(LINE, axis=0).T))]); far = lambda x, y: float(LEN[np.argmin(np.hypot(LINE[:, 0] - x, LINE[:, 1] - y))])
def on_line(s): return np.stack([np.interp(s, LEN, LINE[:, 0]), np.interp(s, LEN, LINE[:, 1])], -1)
_z = HERE / "ground.npz"; _g = dict(np.load(_z)) if _z.exists() else None                       # heights of the real ground on our way, from take/ground.py
def ground(x, y):
    """Height of the ground where we walk. From the land itself once take/ground.py has read it, else the plan's rough steps."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    if _g is not None:
        x0, y0, dx = _g["at"]; Z = _g["z"]; i, j = np.clip((x - x0) / dx, 0, Z.shape[1] - 1.001), np.clip((y - y0) / dx, 0, Z.shape[0] - 1.001); a, b = i.astype(int), j.astype(int); u, v = i - a, j - b; return (Z[b, a] * (1 - u) + Z[b, a + 1] * u) * (1 - v) + (Z[b + 1, a] * (1 - u) + Z[b + 1, a + 1] * u) * v
    return np.interp(y, [p[1] for p in plan.GAP], [p[2] for p in plan.GAP])
_s = np.arange(-200, int(LEN[-1] * 100) + 200) / 100; _q = on_line(np.clip(_s, 0, LEN[-1])); _f = HERE / "under.npy"      # heights every cm of the way, from -2 m. The gap, its slab and the beards were built round the way of the eye that belongs to this line, so it stays as it was when they were made (22 December, 15:05), whatever the ground does; the feet stand on the real ground
_h = np.interp(_s, np.arange(len(np.load(_f))) / 100 - 2, np.load(_f)) if _f.exists() else ground(_q[:, 0], _q[:, 1])
def _soft(a, sig, dx): k = np.arange(-int(4 * sig / dx), int(4 * sig / dx) + 1) * dx; w = np.exp(-(k / sig) ** 2 / 2); return np.convolve(np.pad(a, len(k) // 2, mode="edge"), w / w.sum(), "valid")
UNDER = _soft(_h, .85, .01) * ramp(_s, 1.0, 4.5); UNDER = lerp(UNDER, -6.0, ramp(_s, LEN[-1] - 5.0, LEN[-1] - 2.0))      # what the legs make of the steps: a slope. Eye heights count from 0 on the ledge and from -6 at the pool

# ------------------------------------------------------------------ walking
B = plan.BEATS; S_GAP, S_FOOT, S_STAND, S_RIM = (far(*p[:2]) for p in (plan.GAP[0], plan.GAP[-1], plan.STAND, W[-1]))
_SLOPE = np.concatenate([[0], np.cumsum(np.hypot(np.diff(_s), np.diff(UNDER)))]); _SLOPE -= np.interp(0.0, _s, _SLOPE)      # way really covered by the head, downhill too, for every metre over the ground
def travel(K, s0, s1):
    """Distance over the ground, from a curve of the head's own speed, so that it glides down the broken steps as evenly as it walks on the flat; scaled a little so that it ends exactly where it should."""
    v = np.clip(knots(K, T), 0, None); d = np.concatenate([[0], np.cumsum((v[1:] + v[:-1]) / 2 / HZ)]); a, b = np.interp([s0, s1], _s, _SLOPE); return np.interp(a + d * (b - a) / d[-1], _SLOPE, _s) - s0, (b - a) / d[-1]
_a, STRETCH_A = travel(plan.PACE_A, 0.0, S_STAND); _b, STRETCH_B = travel(plan.PACE_B, S_STAND, S_RIM); S = _a + _b
XY = on_line(S); V = np.gradient(S, T); GZ = np.interp(S, _s, UNDER); VZ = np.gradient(GZ, T); PACE = np.hypot(V, VZ); STEEP = np.clip(-VZ / np.maximum(PACE, .4), 0, 1)
STEP = .62 + .27 * PACE - .42 * STEEP * np.clip(PACE / 3, 0, 1)                                 # length of one step; shorter and quicker going down
FEET = np.array(plan.FEET, float); _n = int((FEET[:, 0] < S_STAND + .01).sum())                    # steps up to the standing place, steps after it
_e = [(0, 0)] + [(q - (.10 if k + 1 in (_n, len(FEET)) else 0), k + 1) for k, q in enumerate(FEET[:, 0])]; _e.insert(_n + 1, (S_STAND + .02, _n))      # the last foot is down a hand's breadth before the body stands still
PH = np.interp(S, *np.array(sorted(_e), float).T); PH = _soft(PH, .04, 1 / HZ)                  # counts steps by the way we have come, so the feet stand where they always stood; a foot lands at every whole number
LAND = [float(np.interp(k - .002, PH, T)) for k in range(1, len(FEET) + 1)]                      # times the feet come down
K_GO2 = _n
go = np.clip(PACE / 3.1, 0, 1.15); p = PH % 1.0; tau = 2 * math.pi
bob = -(.022 * go ** 1.2 + .010 * STEEP * go) * np.cos(tau * (PH - .13)) - .004 * go * np.cos(2 * tau * (PH - .10)); sway = .020 * go * np.sin(math.pi * PH + .15) * -1; surge = .008 * go * np.sin(tau * (PH - .20))
def ring(t0, f=4.4, damp=.34, rise=.012):
    """What a knock does to a head on a neck: down, back, and still again. Peak about 1."""
    x = np.maximum(T - t0, 0); w = tau * f; return np.exp(-damp * w * x) * np.sin(w * math.sqrt(1 - damp ** 2) * x) * 1.55 * np.clip(x / rise, 0, 1)
KNOCK = np.zeros(N); SIDE = np.zeros(N)
for k, t0 in enumerate(LAND): a = float(at(go, t0)) * (1 + 2.0 * float(at(STEEP, t0))); KNOCK += a * ring(t0, 2.0, .80, .10); SIDE += a * (1 if k % 2 else -1) * ring(t0, 1.6, .85, .12)      # one soft give of the neck, no ringing: what trembles after a step reads as a shaken camera

# ------------------------------------------------------------------ the runner goes by: every footfall of it reaches us through the ground at once
R = plan.RUNNER; JOLT = np.zeros(N)
for i, x in enumerate(np.arange(-60, 60, 1.35)): t0 = R["passes"] + (x - R["x"]) / R["v"]; d = math.hypot(x - R["x"], R["y"] - plan.STAND[1]); JOLT += (.55 + .45 * math.sin(i * 2.4)) * min(1, (5.4 / d) ** 1.25) * 2.0 * ring(t0, 3.0 + .5 * math.sin(i * 1.7), .60, .13)          # soft swells of about a quarter of a second. Quick knocks were a saw-toothed tremble in the picture, one jolt inside a single picture at 60 a second (take/kicks.py)
hit = R["passes"] + .03; FLINCH = .67 * ramp(T, hit, hit + .26) * (1 - ramp(T, hit + .34, hit + 1.45)); JOLT = .67 * JOLT; BRACE = ramp(T, B["stop"] - .5, R["passes"]) * (1 - ramp(T, R["passes"] + .5, R["passes"] + 1.6))

# ------------------------------------------------------------------ breath, weight and small unrest
def drift(seed, f=(.11, .19, .31, .47), g=(1, .7, .45, .25)): r = np.random.default_rng(seed); return sum(a * np.sin(tau * f_ * T * r.uniform(.93, 1.07) + r.uniform(0, tau)) for f_, a in zip(f, g)) / 1.5
work = ramp(T, 6.5, 13.5) * (1 - .55 * ramp(T, 15.5, 21)); rate = .24 + .26 * work; BREATH_PH = np.concatenate([[0], np.cumsum(rate[:-1] / HZ)]); b_ = BREATH_PH % 1.0; BREATH = np.where(b_ < .42, .5 - .5 * np.cos(math.pi * b_ / .42), .5 + .5 * np.cos(math.pi * np.clip((b_ - .42) / .46, 0, 1))); BREATH = _soft(BREATH, .05, 1 / HZ); hold = ramp(T, R["passes"] - .7, R["passes"] - .4) * (1 - ramp(T, 15.2, 15.7)); BREATH = BREATH * (1 - hold) + .72 * hold
still = 1 - np.clip(go * 1.4, 0, 1); near_water = ramp(T, 20.3, 21.3)
X = XY[:, 0].copy(); Y = XY[:, 1].copy(); D2 = np.gradient(LINE, axis=0); _hd = np.degrees(np.arctan2(D2[:, 0], D2[:, 1])); HEAD0 = np.interp(S, LEN, _hd); HEAD0 = _soft(HEAD0, .35, 1 / HZ)
hx, hy = np.sin(np.radians(HEAD0)), np.cos(np.radians(HEAD0))                                     # ahead; right is (hy, -hx)
side = sway + still * (1 - .6 * near_water) * .022 * drift(3, (.09, .16, .27, .41)); fore = surge + still * (1 - .6 * near_water) * .012 * drift(4, (.10, .17, .23, .39))
RISE = knots(plan.HEIGHT, T); RISE = np.where(T < plan.LAST_LEAN[0][0], RISE, spline(plan.LAST_LEAN, T)); OUT = knots(plan.LEAN, T)                                          # eyes above the ground; how far they lean out over the water
fore = fore + OUT; X += hx * fore + hy * side; Y += hy * fore - hx * side
Z = GZ + RISE + bob + .0085 * (BREATH - .5) * (1 + .5 * work) * (1 - .5 * near_water) - .0065 * KNOCK - .011 * JOLT - .085 * FLINCH - .10 * BRACE
D_ = plan.DODGE; DODGE = ramp(T, D_[0], D_[1]) * (1 - ramp(T, D_[2], D_[3])); X += (hy * D_[4] + hx * D_[5]) * DODGE; Y += (hy * D_[5] - hx * D_[4]) * DODGE      # away from the corner of the slab, and back; the gaze stays as it is
EYE0 = np.stack([X, Y, Z], 1); CALM = np.stack([XY[:, 0] + hx * OUT, XY[:, 1] + hy * OUT, GZ + RISE], 1)      # where the eyes would be without steps and blows: the gaze is aimed from there, so that the far land stands still while we walk

# ------------------------------------------------------------------ where we look: (start, how long the turn takes, target). Targets: ("a", yaw, tilt), ("p", x, y, z) a place in the world, or ("r", off, tilt) the image of the runner that runs on
def aim(P): d = P - CALM; return np.degrees(np.unwrap(np.arctan2(d[:, 0], d[:, 1]))), np.degrees(np.arctan2(-d[:, 2], np.hypot(d[:, 0], d[:, 1])))
def turn(x):
    """As slow in as out, and no further than it should: a look, not a glance."""
    return smooth(x)
AHEAD = np.stack([_soft(knots([(q[0], q[i]) for q in plan.AHEAD], T), .30, 1 / HZ) for i in (1, 2, 3)], 1)
def runner_ahead(off, down):
    """The eyes go with the image of the runner that runs on, at its own speed, so that it stays sharp while the land slides by; it stands off degrees to the right of the middle."""
    L = [(t, r[1]) for t in np.arange(15.3, 19.0, 1 / 60) if len(r := plan.runner_images(t, CALM[int(np.searchsorted(T, t))])) > 1]; t, te = np.array(L).T; x = plan.RUNNER["x"] + plan.RUNNER["v"] * (np.interp(T, t, te) - plan.RUNNER["passes"]); return aim(np.stack([x, np.full(N, plan.RUNNER["y"]), np.full(N, -5.0)], 1))[0] - off, np.full(N, float(down))
yaw = tilt = None
for g in plan.GAZE:
    t0, dur, k = g[0], g[1], g[2]
    if k == "a": a, b = np.full(N, float(g[3])), np.full(N, float(g[4]))
    elif k == "p": a, b = aim(np.broadcast_to(np.array(g[3:6], float), (N, 3)))
    elif k == "r": a, b = runner_ahead(g[3], g[4])
    elif k == "w": a, b = aim(AHEAD)
    if yaw is None: yaw, tilt = a.copy(), b.copy(); continue
    w = turn((T - t0) / dur); yaw, tilt = yaw + (a - yaw) * w, tilt + (b - tilt) * w
curve = _soft(np.gradient(HEAD0, T), .12, 1 / HZ) * np.clip(V / 3, 0, 1)
roll = knots(plan.ROLL, T) + .22 * go * np.sin(math.pi * PH + .5) * -1 + np.clip(curve * .10, -1.6, 1.6) + .22 * drift(7) * still + 1.5 * FLINCH + .06 * SIDE + .30 * JOLT + D_[6] * DODGE
yaw = yaw + .10 * drift(5, (.23, .41, .67, 1.1)) + .08 * go * np.sin(math.pi * PH - .4) - 2.0 * FLINCH + .05 * SIDE; tilt = tilt + .09 * drift(6, (.21, .37, .59, .97)) + .20 * (BREATH - .5) * still * (1 - .7 * near_water) + .08 * KNOCK + .34 * JOLT + 2.3 * FLINCH + .04 * go * np.cos(tau * (PH - .1))
HEADING = HEAD0 + (_soft(yaw, .45, 1 / HZ) - HEAD0) * .35 * (1 - go.clip(0, 1) * .5)            # the trunk follows the gaze a little and late
SEEN = dict(x=X, y=Y, z=Z, yaw=yaw, tilt=tilt, roll=roll)
def eye(t): return np.array([at(X, t), at(Y, t), at(Z, t)]), float(at(yaw, t)), float(at(tilt, t)), float(at(roll, t))
def matrix(t):
    e, y, a, r = eye(t); y, a, r = rad(y), rad(a), rad(r); f = np.array([math.sin(y) * math.cos(a), math.cos(y) * math.cos(a), -math.sin(a)]); s = np.array([math.cos(y), -math.sin(y), 0]); u = np.cross(s, f); s, u = s * math.cos(r) - u * math.sin(r), u * math.cos(r) + s * math.sin(r); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = s, u, -f, e; return M
def focus(t):
    """Distance the eye is focused at, metres. It moves evenly in 1 / distance, as a lens does. At the pool: as far as the light goes down to the water and back up, so our own image is sharp."""
    a = float(knots([(q[0], 1 / q[1]) for q in plan.FOCUS], min(t, plan.FOCUS[-1][0]))); h = max(2 * (float(at(Z, t)) - plan.WATER), .16); return 1 / lerp(a, 1 / h, float(ramp(t, 20.3, 21.4)))
def ev(t):
    """Exposure for the finishing step, in stops: out on the land -.05; one slow rise while we look down into the dark water, as an eye gets used to it."""
    return -.05 + 1.95 * float(ramp(t, *plan.DARK))

# ------------------------------------------------------------------ the body under the eyes
FOOT0 = {"R": np.array([.134, -.125]), "L": np.array([-.134, -.125])}                            # toes at rest, from alien/bones.json
def _world(t, v): h = rad(float(at(HEADING, t))); c, s = math.cos(h), math.sin(h); return np.array([v[0] * c + v[1] * s, -v[0] * s + v[1] * c])
def _plants():
    """Where and when each foot stands: side -> list of (from, to, place). The last one stays."""
    o = {"R": [], "L": []}; P = {s: [(-99.0, on_line(0.0) + _world(-5, FOOT0[s]))] for s in "RL"}
    for k, t0 in enumerate(LAND): P["RL"[k % 2]].append((t0, FEET[k, 1:]))
    for s in "RL":
        q = P[s]
        for i, (a, w) in enumerate(q):
            if i + 1 < len(q): k = LAND.index(q[i + 1][0]); prev = LAND[k - 1] if k and k != K_GO2 else q[i + 1][0] - .62; off = prev + .16 * (q[i + 1][0] - prev); o[s].append((a, max(off, a + .05), w))
            else: o[s].append((a, 99.0, w))
    return o
PLANT = _plants()
def _high(w): return next((z for x, y, z in plan.TREADS if abs(x - w[0]) + abs(y - w[1]) < .01), None) or float(ground(*w))      # the height grid is too soft for the edges of the treads
def foot(s, t):
    """Place of the toes in the world and how high they are lifted over the ground. Down a high step the foot first goes out over the edge, then down. soft: the height grid is too soft at the edges of the treads, by so much it is wrong where the foot starts and lands."""
    q = PLANT[s]
    for i, (a, b, w) in enumerate(q):
        if t <= b or i + 1 == len(q): return np.array([*w, _high(w)]), 0.0
        a2, _, w2 = q[i + 1]
        if t < a2: u = (t - b) / (a2 - b); m = float(smooth(np.array(u))); g0, g1 = _high(w), _high(w2); xy = lerp(w, w2, m); lift = .30 * math.sin(math.pi * min(u * 1.06, 1)) ** 1.1 * min(1.0, np.hypot(*(w2 - w)) / 1.4 + .15); wait = .2 * float(np.clip((g0 - g1) / 2.5, 0, 1)); z = lerp(g0, g1, float(smooth(np.array(np.clip((u - wait) / (1 - wait), 0, 1))))) + lift; soft = lerp(float(ground(*w)) - g0, float(ground(*w2)) - g1, m); return np.array([*xy, max(z, float(ground(*xy)) - soft + .02 * math.sin(math.pi * u))]), lift
def _arms():
    """hand/arms.py: everything our arms do, as one function of time. Without it my own simpler arms are used."""
    import importlib.util as U, sys
    f = HERE.parent / "hand" / "arms.py"
    try: q = U.spec_from_file_location("hand_arms", f); m = U.module_from_spec(q); sys.modules["hand_arms"] = m; q.loader.exec_module(m); return m
    except Exception as e: print(f"path: no hand/arms.py ({type(e).__name__}: {e}), my own arms instead", flush=True); return None
ARMS = _arms()
def mixed(a, b, k): return {n: lerp(a[n], b[n], k) if not isinstance(a[n], dict) else a[n] for n in a}
def body(t):
    """How the body stands at time t: values for alien/pose.py (centimetres and degrees in the body's own space) and where its root is in the world (metres)."""
    t = float(t); e, y, a, r = eye(t); go_, ph, br = float(at(go, t)), float(at(PH, t)), float(at(BREATH, t)); h = float(at(HEADING, t)); x0 = np.array([at(XY[:, 0], t), at(XY[:, 1], t)]); lean = float(at(OUT, t)); g = float(at(GZ, t)); c, s = math.cos(rad(h)), math.sin(rad(h)); own = lambda w: np.array([(w[0] - x0[0]) * c - (w[1] - x0[1]) * s, (w[0] - x0[0]) * s + (w[1] - x0[1]) * c, w[2] - g]) * 100
    down = float(ramp(t, B["rim"] - .5, B["lean"])); low = float(ramp(t, B["lean"], B["touch"])); climb = float(ramp(t, B["edge"] - .5, B["edge"] + .3) * (1 - ramp(t, B["foot"], B["foot"] + .8))); br_, fl = float(at(BRACE, t)), float(at(FLINCH, t)); wk = go_ * (1 - climb)
    v = dict(eye_at=tuple(own(e)), breath=br, throat=.3 * (1 - br)); trunk = 7 * wk + 10 * climb + 9 * br_ + 6 * fl; look = a                                                          # how far down the gaze points
    v.update(pelvis=trunk * .45 + 62 * down, bend=trunk * .55 + 40 * down + 8 * low, neck=26 * down + 14 * low, neck_curl=-10 * down); v["pitch"] = float(np.clip(v["pelvis"] + v["bend"] + v["neck"] + v["neck_curl"] - look, -28, 60)); v["yaw"] = float(np.clip(y - h, -60, 60)); v["roll"] = r
    swing = math.sin(math.pi * ph + .35)                                                          # arms go against the legs
    for sd, n in ((1, "R"), (-1, "L")):
        f, lift = foot(n, t); q = own(f); v["foot_" + n] = tuple(q - np.array([FOOT0[n][0] * 100, FOOT0[n][1] * 100, 0]))
        rest = np.array([38. if sd > 0 else -36.5, -8. if sd > 0 else -12., 98.]); arm = dict(hand=rest + np.array([2.5 * sd, 0, 0]) * wk + np.array([0, sd * swing * 30 * wk + 12 * wk, 16 * wk + 7 * abs(swing) * wk]), point=np.array([.02 * sd, .10 + .55 * wk, -1.]), back=np.array([.62 * sd, .78, 0.]) if sd > 0 else np.array([-.72, .69, 0.]), elbow=np.array([.9 * sd, -1., 0.]), shrug=0.0, curl=.05 if sd > 0 else .12, spread=.2 if sd > 0 else .05)
        out = dict(hand=np.array([66. * sd, 34. + 10 * sd * swing, 168.]), point=np.array([.55 * sd, .7, .05]), back=np.array([.15 * sd, 0., 1.]), elbow=np.array([.9 * sd, -.8, -.4]), shrug=.35, curl=.10, spread=.6); arm = mixed(arm, out, max(climb, .55 * br_))
        up = float(knots(plan.HAND_UP, t)) if sd > 0 and not ARMS else 0.0
        if up > 0: tw = float(knots(plan.HAND_TURN, t)); arm = mixed(arm, dict(hand=np.array(plan.HAND_AT) * 100 + np.array([1.2 * math.sin(t * 1.9), 1.0 * math.sin(t * 1.3 + 1), 1.3 * math.sin(t * 1.6 + 2)]), point=np.array([.10 - .10 * tw, .30, 1.]), back=np.array([-.45 + 1.25 * tw, -1. + .75 * tw, .12]), elbow=np.array([.9, -.1, -1.]), shrug=.75, curl=float(knots(plan.HAND_CURL, t)), spread=.62 - .3 * float(knots(plan.HAND_CURL, t))), up)
        if down > 0 and not ARMS:
            place = own(np.array([*(np.array(plan.RIM_HANDS[n][:2])), plan.RIM_HANDS[n][2]])); arm = mixed(arm, dict(hand=place + np.array([0, 0, 26. * (1 - down)]), point=np.array([-.16 * sd, 1., -.16]), back=np.array([.12 * sd, .16, 1.]), elbow=np.array([1. * sd, -.7, .5]), shrug=.3, curl=.75, spread=.55), down)
        for k in ("hand", "point", "back", "elbow"): v[f"{k}_{n}"] = tuple(float(q_) for q_ in arm[k])
        for k in ("shrug", "curl", "spread"): v[f"{k}_{n}"] = float(arm[k])
    v["halo"] = float(knots(plan.HALO, t)) - .55 * fl; v["halo_R"] = float(knots(plan.HALO_R, t)); v["halo_L"] = .03 * math.sin(t * .9); v["sip"] = float(ramp(t, B["touch"] - .15, B["touch"] + .1)); v["lips"] = .35 * v["sip"]; v["nostrils"] = max(fl, .4 * (1 - br) * float(at(work, t)), v["sip"])
    if hasattr(SKEL, "face"): v.update(SKEL.face(t))                                              # what our face does at the pool: the lids open a little wider, once, and never close (alien/pose.py)
    at_ = (float(x0[0]), float(x0[1]), g); return dict(at=at_, heading=h, values=reach(ARMS.film(v, t, at_, h) if ARMS else v))
def _skeleton():
    """alien/pose.py: numbers only, no Blender. Its bones say how far a leg reaches."""
    import importlib.util as U
    try: q = U.spec_from_file_location("alien_pose_for_path", ROOT / "alien" / "pose.py"); m = U.module_from_spec(q); sys.modules[q.name] = m; q.loader.exec_module(m); return m
    except Exception as e: print(f"path: no alien/pose.py ({type(e).__name__}: {e}), feet may be out of reach", flush=True); return None
SKEL = _skeleton()
def reach(v, slack=.94, most=.995):
    """Keeps the feet within the length of the legs, as walking does: a foot far behind has already left the ground, one far ahead has not come down yet. Without it shank and foot come apart in every long step.
    The leg never quite straightens (slack: from this part of its length on it gives way softly), so no knee snaps."""
    if not SKEL: return v
    P, B = SKEL, SKEL.B; M = P.pose(**{k: x for k, x in v.items() if k in P.STAND}); v = dict(v)
    for n in "RL":
        H = P.app(M["thigh_" + n], B["thigh_" + n][1]); A_ = P.app(M["meta_" + n], B["meta_" + n][1]); L = float(np.linalg.norm(np.subtract(B["thigh_" + n][2], B["thigh_" + n][1])) + np.linalg.norm(np.subtract(B["shank_" + n][2], B["shank_" + n][1]))); d = A_ - H; l = float(np.linalg.norm(d)); a, b = slack * L, most * L
        if l > a: v["foot_" + n] = tuple(np.asarray(v["foot_" + n], float) - d / l * (l - (a + (b - a) * (1 - math.exp(-(l - a) / (b - a))))))      # straight towards the hip: smooth at any speed
    return v

if __name__ == "__main__":
    print(f"way {LEN[-1]:.1f} m; gap at {S_GAP:.1f}, foot of it {S_FOOT:.1f}, stand {S_STAND:.1f}, rim {S_RIM:.1f}; fastest {V.max():.2f} m/s along the ground, {PACE.max():.2f} in all; {len(LAND)} steps, landing at", [round(t, 2) for t in LAND])
    for t in np.arange(0, 25.01, .5): e, y, a, r = eye(t); print(f"{t:5.1f}  eye {e[0]:5.2f} {e[1]:6.2f} {e[2]:6.2f}   yaw {y:6.1f}  tilt {a:5.1f}  roll {r:5.1f}   pace {at(PACE, t):4.2f}  step {at(STEP, t):4.2f}")
