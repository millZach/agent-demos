"""Hands on stone: closes every digit until it touches, like a real grip, then presses the skin flat where it lies on the rock. Plain numpy, centimetres in the world.
    st = Stone("R");  which() = the stones and the lay that belong together;  q = lay(touch, I, st, world)  -> how far to lower and tilt the hand so that heel and finger pads all carry;  I = grip(touch, I, st, world, side, start)  -> joint turns that touch
    P = pressed(P, ...)  -> skin that lies on the stone: pushed flat where it presses, sunk on to it where it almost touches, swollen beside it"""
import concurrent.futures, functools, hashlib, importlib.util as _u, json, math, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; A = lambda *v: np.array(v, float)
def _own(name):
    n = "hand_" + name
    if n not in sys.modules: q = _u.spec_from_file_location(n, HERE / f"{name}.py"); m = _u.module_from_spec(q); sys.modules[n] = m; q.loader.exec_module(m)
    return sys.modules[n]
S = _own("solver"); DIG = ("f1", "f2", "t1", "t2")
TEX = HERE.parent / "tex" / "walk_stones.npz"; _seen = {}
def boxes():
    """Outer size of the two stones in this folder (metres): how we tell one version of them from another."""
    z = np.load(TEX); return {s: [round(float(x), 4) for f in (np.min, np.max) for x in f(z[f"stone_hand_{n}/co"], axis=0)] for s, n in (("R", "right"), ("L", "left"))}
def name_of(box): return hashlib.md5(repr([[round(x * 100) for x in box[s]] for s in "RL"]).encode()).hexdigest()[:6]
def which():
    """The lay in rim.json made for the stones that are in this folder, so that hands and stones always belong together, whichever of the two was changed last."""
    t = (HERE / "rim.json").stat().st_mtime_ns, TEX.stat().st_mtime_ns if TEX.exists() else 0
    if t not in _seen:
        lays = json.loads((HERE / "rim.json").read_text()); k = max(lays, key=lambda k: lays[k]["made"])
        if TEX.exists():
            b = boxes(); off = {k: max(abs(x - y) for s in "RL" for x, y in zip(q["box"][s], b[s])) for k, q in lays.items()}; k = min(off, key=off.get)
            if off[k] > .006: print(f"\nHAND: THE STONES AT THE POOL ARE NEW ({off[k] * 100:.1f} cm off), OUR HANDS WERE NEVER LAID ON THEM. Run:  python hand/stones.py && python hand/rim.py\n", flush=True)
        _seen.clear(); _seen[t] = k, lays[k]
    return _seen[t]
@functools.lru_cache(8)
def stone(side, name): return Stone(side, name)
class Stone:
    def __init__(s, side, name=None): z = np.load(HERE.parent / "assets" / f"hand_stones_{name or which()[0]}.npz"); s.D = z[side + "/d"].astype("f4"); o = z[side + "/o"]; s.o, s.h = o[:3] * 100, float(o[3]) * 100
    def about(s, P, far):
        """Which points may lie nearer to the stone than far (cm): one look at the distance field each, to spare the rest the exact way."""
        q = (np.asarray(P, "f8") - s.o)[:, [1, 0, 2]] / s.h; n = np.array(s.D.shape); i = np.where(((q >= 0) & (q < n - 1.001)).all(1))[0]; r = np.rint(q[i]).astype(np.int64); return i[s.D[r[:, 0], r[:, 1], r[:, 2]] < far + 1.8 * s.h]
    def at(s, P, slope=False):
        """Distance to the stone in cm, minus inside; far away 9."""
        q = (np.asarray(P, "f8") - s.o)[:, [1, 0, 2]] / s.h; n = np.array(s.D.shape); ok = ((q >= 0) & (q < n - 1.001)).all(1); d = np.full(len(q), 9.0, "f4"); q = q[ok]; i = q.astype(int); f = (q - i).astype("f4"); c = np.empty((len(q), 2, 2, 2), "f4")
        for a in (0, 1):
            for b in (0, 1):
                for e in (0, 1): c[:, a, b, e] = s.D[i[:, 0] + a, i[:, 1] + b, i[:, 2] + e]
        y, x, z = f[:, 0], f[:, 1], f[:, 2]; c0 = c[:, 0] * (1 - y)[:, None, None] + c[:, 1] * y[:, None, None]; c1 = c0[:, 0] * (1 - x)[:, None] + c0[:, 1] * x[:, None]; d[ok] = c1[:, 0] * (1 - z) + c1[:, 1] * z
        if not slope: return d
        g = np.zeros((len(P), 3), "f4"); cy = c[:, 1] - c[:, 0]; gy = (cy[:, 0] * (1 - x)[:, None] + cy[:, 1] * x[:, None]); gx = c0[:, 1] - c0[:, 0]; w = np.stack([gx[:, 0] * (1 - z) + gx[:, 1] * z, gy[:, 0] * (1 - z) + gy[:, 1] * z, c1[:, 1] - c1[:, 0]], 1); g[ok] = w / np.maximum(np.linalg.norm(w, axis=1, keepdims=True), 1e-6); return d, g
class Touch:
    """The points of the skin that can touch: the palm and the inner side of each bone of each digit."""
    def __init__(s, flesh, who, joint, per=260):
        F = np.sign(flesh.V[:, 0].mean()) * A(1, 0, 0) + A(0, 1, 1); s.F = F; V, N = flesh.V, flesh.N; rng = np.random.default_rng(4); s.seg, s.ease = {}, {}
        for i, d in enumerate(flesh.digits):
            up = (np.asarray(S.UPS[d], float) @ S.R_H) * F; in_ = N @ up.astype("f4") < -.35; w = joint
            root = S.from_hand(S.JOINTS[d][0]) * F
            for k, m in enumerate(((w[:, 0] > .9) & (w[:, 1] < .12), (w[:, 1] > .9) & (w[:, 2] < .12), w[:, 2] > .97)): j = np.where((who == i) & m & in_)[0]; s.seg[d, k] = V[rng.choice(j, min(per, len(j)), replace=False)].astype(float); s.ease[d, k] = .75 * np.clip(1 - np.linalg.norm(s.seg[d, k] - root, axis=1) / 7.5, 0, 1) if k == 0 else 0.0          # next to the palm the skin is pressed anyway, so there a finger may sink in deeper
        q = (V * F - S.WRIST) @ S.R_H.T; j = np.where((who < 0) & (q[:, 2] > -1) & (q[:, 2] < 15) & (N @ ((S.Y_H * F).astype("f4")) < -.4))[0]; s.palm = V[rng.choice(j, 900, replace=False)].astype(float)
        x, z = q[:, 0], q[:, 2]; under = (who < 0) & (N @ ((S.Y_H * F).astype("f4")) < -.35); s.part = {}
        for k, m in dict(heel=(z > .3) & (z < 5.2), inner=(z > 9.3) & (z < 14.6) & (x > .4), outer=(z > 9.3) & (z < 14.6) & (x < -.4)).items(): j = np.where(under & m)[0]; s.part[k] = V[rng.choice(j, min(420, len(j)), replace=False)].astype(float)
    def gap(s, I, stone, world):
        """Centimetres of air under the palm, minus when it presses."""
        Rh, W = frame(I); P = ((s.palm - I["W0"]) @ Rh.T + W) @ world[:3, :3].T + world[:3, 3] * 100; d = np.sort(stone.at(P))[:14]; near = float(d.mean())
        return near if near < 8.9 else 99.0
def frame(I):
    """The hand as one stiff piece: turn and place of the wrist in the creature's space."""
    Rf = I["Rf"]; return Rf @ S.rot(I["z0"], I["t"]) @ I["Rs"], I["E"] + Rf @ (I["W0"] - I["E0"]) + I.get("slip", 0)
def turns(d, side, ang, splay):
    """Bend of the three joints and lean -> (pivot, turn) of each, like the solver."""
    F = A(1 if side == "R" else -1, 1, 1); pt = [S.from_hand(j) * F for j in S.JOINTS[d]]; up = (np.asarray(S.UPS[d], float) @ S.R_H) * F; sg = {"f1": 1, "f2": -1, "t1": 1, "t2": -1}[d] * F[0]; o = []
    for k in range(3): dr = S.unit(pt[k + 1] - pt[k]); R = S.rot(S.unit(np.cross(up, dr)), ang[k]); R = R @ S.rot(up, sg * splay) if k == 0 else R; o.append((pt[k], R))
    return o
LIMIT = dict(f=((-32, 62), (-6, 88), (-14, 70)), t=((-34, 40), (-6, 62), (-16, 60)))
FLOOR = -648.5                                                                           # cm: a finger stops a good centimetre above the water (-650) and never dips in
def close(touch, I, stone, world, side, start, press=(.14, .14, .28)):
    """start: {digit: (bend, bend, bend, lean)}, open enough not to touch. Each joint closes until something beyond it is pressed in far enough."""
    Rh, W = frame(I); Mw = world[:3, :3]; tw = world[:3, 3] * 100; put = lambda P: ((P - I["W0"]) @ Rh.T + W) @ Mw.T + tw; got, ang = {}, {}
    for d in S.JOINTS:
        a = list(start[d][:3]); sp = start[d][3]; lim = LIMIT[d[0]]
        def room(a, first):
            T = turns(d, side, a, sp); worst = 9.0
            for k in range(3):
                P = touch.seg[d, k]
                for j in range(k, -1, -1): c, R = T[j]; P = (P - c) @ R.T + c
                if k >= first: Q = put(P); q = np.sort(np.minimum(stone.at(Q) + touch.ease[d, k], Q[:, 2] - FLOOR)); worst = min(worst, float(q[:6].mean()) + press[k])
            return worst
        for j in range(3):                                                             # close joint j until a part beyond it touches
            lo, hi = lim[j]; x0 = a[j]; r0 = room(a, j)
            if r0 < 0:                                                                 # already inside: open it
                x1 = x0; step = -3.0
                while x1 > lo and room(a[:j] + [x1] + a[j + 1:], j) < 0: x1 += step
                lo_, hi_ = max(x1, lo), min(x1 + 3, hi)
            else:
                x1 = x0
                while x1 < hi and room(a[:j] + [x1] + a[j + 1:], j) >= 0: x1 += 3.0
                lo_, hi_ = max(x1 - 3, lo), min(x1, hi)
            for _ in range(9): m = (lo_ + hi_) / 2; (lo_, hi_) = (m, hi_) if room(a[:j] + [m] + a[j + 1:], j) >= 0 else (lo_, m)
            a[j] = lo_
        got[d] = turns(d, side, a, sp); ang[d] = (*a, sp)
    return {**I, "digits": got, "angles": ang}
def smooth(a, b, x): t = min(max((x - a) / (b - a), 0.0), 1.0); return t * t * (3 - 2 * t)
def grip(touch, I, stone, world, side, start):
    """The fingers of the pose while the hand is in the air; from about 8 cm above the stone they take the shape they will need there; the last 3 cm they close on it."""
    g = touch.gap(I, stone, world)
    if g > 8.8: return {**I, "gap": g}
    k = 1 - smooth(1.0, 8.6, g); w = 1 - smooth(.5, 3.4, g); base = {d: tuple(np.asarray(I["angles"][d], float) * (1 - k) + np.asarray(start[d], float) * k) for d in S.JOINTS}; C = close(touch, I, stone, world, side, base)["angles"]; got, ang = {}, {}
    for d in S.JOINTS: a = [b + (c - b) * w if c > b else c for b, c in zip(base[d][:3], C[d][:3])]; got[d] = turns(d, side, a, base[d][3]); ang[d] = (*a, base[d][3])
    return {**I, "digits": got, "angles": ang, "gap": g}
def lay(touch, I, stone, world, press=dict(heel=.85, inner=.34, outer=.32)):
    """How far the hand must sink (cm) and tilt (degrees: nose down, roll) until heel and both finger pads carry. Returns the new wrist, pointing direction and back direction in the creature's space."""
    Rh, W = frame(I); F = touch.F; X, Y, Z = Rh @ (S.X_H * F), Rh @ (S.Y_H * F), Rh @ (S.Z_H * F); Mw, tw = world[:3, :3], world[:3, 3] * 100; names = list(press)
    def left(q):
        R = S.rot(X, q[1]) @ S.rot(Z, q[2]) @ Rh; o = []
        for k in names: P = ((touch.part[k] - I["W0"]) @ R.T + W - A(0, 0, q[0]) @ Mw) @ Mw.T + tw; o.append(float(np.sort(stone.at(P))[:16].mean()) + press[k])
        return np.array(o)
    q = np.zeros(3); st = np.array([.15, 1.0, 1.0])
    for _ in range(14):
        r = left(q); J = np.stack([(left(q + st * e) - r) / st[i] for i, e in enumerate(np.eye(3))], 1); dq = np.linalg.solve(J.T @ J + np.diag([1e-4, 2e-4, 2e-4]), -J.T @ r); q = q + np.clip(dq, [-1.2, -6, -6], [1.2, 6, 6])
        if np.abs(dq).max() < .01: break
    R = S.rot(X, q[1]) @ S.rot(Z, q[2]); return W - A(0, 0, q[0]) @ Mw, R @ Z, R @ Y, q, left(q)
def settle(touch, I, stone, world, press=.16):
    """How far the hand must sink (cm, + down) until the palm lies on the stone."""
    Rh, W = frame(I); P = ((touch.palm - I["W0"]) @ Rh.T + W) @ world[:3, :3].T + world[:3, 3] * 100; lo, hi = -8.0, 14.0; deep = lambda x: float(np.sort(stone.at(P - A(0, 0, x)))[:14].mean()) + press
    if deep(hi) > 0: return 0.0
    for x in np.arange(-8, 14, .5):
        if deep(x) < 0: lo, hi = x - .5, x; break
    for _ in range(12): m = (lo + hi) / 2; lo, hi = (m, hi) if deep(m) > 0 else (lo, m)
    return lo
def table(a, b, N):
    """From pairs of points that share an edge: every point's neighbours and how often each one counts. For pressed(), once per hand."""
    a, b = np.asarray(a, np.int64), np.asarray(b, np.int64); key, w = np.unique(np.r_[a * N + b, b * N + a], return_counts=True); a, b = key // N, key % N; n = np.bincount(a, minlength=N); at = np.arange(len(a)) - np.repeat(np.r_[0, np.cumsum(n)[:-1]], n); T = np.full((N, n.max()), N, np.int32); W = np.zeros(T.shape, "f4"); T[a, at] = b; W[a, at] = w; return T, W
def pressed(P, near, quads, stone, sign=1, skin=.010, bulge=.95, sag=1.15):
    """Skin points (cm, world) that lie on the stone. near: table() of the skin. What presses is pushed flat; what hangs less than sag above it sinks on to it (a loaded palm has no arch); the flesh pushed out of the way swells beside the contact."""
    low = stone.about(P, 2.2); d, g = stone.at(P[low], True); m = d < 2.2; low, D, G = low[m], d[m].astype(float), g[m].astype(float); push = np.maximum(skin - d[m], 0); n = len(low)
    if not n or not (push > 0).any(): return P
    re = np.full(len(P) + 1, -1, np.int32); re[low] = np.arange(n); t = re[near[0][low]]; w = near[1][low].copy(); out_ = t < 0; w[out_] = 0; t[out_] = n; deg = np.maximum(w.sum(1), 1); t, w = np.asfortranarray(t), np.asfortranarray(w); Q = P[low].astype(float)
    even = lambda x, times, keep=.35: _even(x, t, w, deg, times, keep); q = re[quads]; q = q[(q >= 0).all(1)]
    def normals(Q):
        c = np.cross(Q[q[:, 2]] - Q[q[:, 0]], Q[q[:, 3]] - Q[q[:, 1]]) * sign; N = np.zeros((n, 3))
        for k in range(4):
            for j in range(3): N[:, j] += np.bincount(q[:, k], c[:, j], n)
        return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    N = normals(Q); down = np.clip((-(N * G).sum(1) - .15) / .45, 0, 1); x = np.clip((D - .22) / (sag - .22), 0, 1); fall = np.clip(D, 0, None) * (1 - x * x * (3 - 2 * x)) * down; load = np.clip(even((push > 0) * 1.0, 60, .2) * 3.0, 0, 1); fall = even(fall * load, 10); Q = Q - G * np.minimum(fall, np.clip(D - skin, 0, None))[:, None]      # only next to skin that already carries
    p0 = push; soft = even(p0 + .30 * fall, 40); free = np.clip((D - .02) / .26, 0, 1) * np.clip((2.2 - D) / .9, 0, 1) * np.clip(1 - down * 1.1, 0, 1); Q = Q + G * p0[:, None] + N * (bulge * soft * free)[:, None]; d2, g2 = stone.at(Q, True); Q = Q + g2 * np.maximum(skin - d2, 0)[:, None]; out = P.copy(); out[low] = Q; return out.astype("f4")
_crew = concurrent.futures.ThreadPoolExecutor(4)
def _even(x, t, w, deg, times, keep):
    """Smooths a number over the skin: times over, each point keeps so much of its own and takes the rest from the mean of its neighbours. t, w: neighbours and weights in columns, place n = nobody."""
    n = len(x); y = np.zeros(n + 1, "f4"); y[:n] = x; new = np.empty(n, "f4"); inv = ((1 - keep) / deg).astype("f4"); cut = np.linspace(0, n, 5).astype(int); room = np.empty(n, "f4")
    def part(i, j):
        o, g = new[i:j], room[i:j]; o[:] = 0
        for k in range(t.shape[1]): np.take(y, t[i:j, k], out=g, mode="clip"); np.multiply(g, w[i:j, k], out=g); np.add(o, g, out=o)
        np.multiply(o, inv[i:j], out=o); np.multiply(y[i:j], keep, out=g); np.add(o, g, out=o)
    for _ in range(times): list(_crew.map(part, cut[:-1], cut[1:])); y[:n] = new
    return y[:n].astype(float)
