"""The runner for a Blender scene.

    import sys; sys.path.insert(0, "<project>/runner"); import api as runner
    a = runner.load("forward"); b = runner.load("backward"); s = runner.load("shadow")         # one copy for each moment the light shows
    a.pose(te)                         # exactly as and where it was at its own time te, in film seconds (or runner.pose(a, te))
    a.pose(te, dte=.35/30)             # the same, and it tells Cycles how fast every point moves (dte = how much of its own time goes by in one film frame; negative for the one that runs backwards)
    a.see(t, eye, "forward"); b.see(t, eye, "backward"); s.see(t, eye, "forward", shadow=True)     # or exactly as slow light shows it at film time t, every point at its own moment
    s.only(camera=False)               # what a copy is for: camera, shadow, mirror, bounce
    runner.x(te), runner.steps(t0, t1) # where it is; every footfall as (time, x, y, foot, weight)

A pure function of te: same te, same picture. It faces the way it runs (+x in the film), its feet are planted. Files: assets/runner.blend and assets/runner_motion.npz."""
import math, os, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path.insert(0, str(HERE)); import gait
LIB = pathlib.Path(os.environ.get("RUNNER_LIB") or ROOT / "assets" / "runner.blend").resolve(); last = None
try:
    sys.path.append(str(ROOT / "src")); from plan import RUNNER as _P
except Exception: _P = dict(y=24.0, v=12.0, passes=14.0, x=.3)
FLOOR = -6.0; Y0, X0, PASS = _P["y"], _P["x"], _P["passes"]; assert abs(_P["v"] - gait.V) < 1e-9
PHASE = .205; SPLIT = PASS - .175                                      # the stride is timed so that the first image of it, at the split, is in full flight
def clock(te): return te - SPLIT + PHASE                                # its own time to time in the stride (gait.py)
def x(te): return X0 + gait.V * (te - PASS)                             # the middle of its shoulders along the film's x
def steps(t0, t1):
    """Every footfall between two of its own times: (time of touchdown, x, y, foot, share of the weight, seconds on the ground)."""
    o = []
    for k, g in gait.LEGS.items():
        n0 = math.ceil((clock(t0) - g["on"]) / gait.T)
        for n in range(n0, n0 + int((t1 - t0) / gait.T) + 2):
            t = g["on"] + n * gait.T; te = t - PHASE + SPLIT
            if t0 <= te <= t1: o.append((te, x(te) + g["reach"], Y0 - g["x"], k, g["share"], g["dur"]))
    return sorted(o)
SPINE = ([-1.6, -1.45, -1.28, -1.10, -.92, -.74, -.46, -.29, -.11, .06, .62, .90, 1.18, 1.43, 2.0], [.96, .968, .985, 1.018, 1.061, 1.108, 1.235, 1.295, 1.355, 1.405, 1.315, 1.385, 1.485, 1.585, 1.50])
TRUNK = dict(t5=(-1.56, .10), t4=(-1.365, .09), t3=(-1.19, .09), t2=(-1.01, .09), t1=(-.84, .09), pel=(-.62, .11), l3=(-.375, .09), l2=(-.20, .09), l1=(-.025, .09), chest=(.34, .20), n1=(.76, .12), n2=(1.04, .13), n3=(1.305, .12), head=(1.64, .24)); WITH = dict(cf="chest", scfR="chest", scfL="chest", pf="pel")          # bones of the trunk: middle, half length; and what goes with them
_M = None; TURNS = 416; LAND = True                                      # LAND: feet follow the real ground (assets/runner_floor.npz, made by scar_build.py); False: a flat floor at FLOOR
_L = None
def rise(X, Y, low):
    """How far the ground lies above FLOOR at a place. low: 1 for feet and rod tips, which follow every dip, 0 for the trunk, which floats over them."""
    global _L
    if _L is None: f = LIB.with_name("runner_floor.npz"); _L = {k: v for k, v in np.load(f).items()} if f.exists() else {}
    if not _L: return 0.0
    n = _L["S"].shape[0]; q = np.clip((X - _L["x0"]) / _L["dx"], 0, n - 1.001); i = q.astype(np.int64); f = q - i; r = np.clip((Y - Y0) / _L["dy"] + 1, 0, 1.999); j = r.astype(np.int64); g = r - j; H = _L["H"]; at = lambda j: H[j, i] * (1 - f) + H[j, i + 1] * f; h = at(j) * (1 - g) + at(j + 1) * g; s = _L["S"][i] * (1 - f) + _L["S"][i + 1] * f; return s + low * (h - s) - FLOOR
def _bend(d, trunk):
    """The angles between trunk, thigh, shin and long foot bone, degrees; d: the directions of the three bones (ahead, up), trunk: which way the trunk points."""
    a = [math.degrees(math.atan2(v[0], -v[1])) for v in d]; w = lambda q: (q + 180) % 360 - 180; return [w(a[0] - math.degrees(math.atan2(trunk[1], trunk[0]))), w(a[1] - a[0]), w(a[2] - a[1])]
def _motion():
    global _M
    if _M is None:
        z = np.load(LIB.with_name(LIB.stem + "_motion.npz")); _M = {k: z[k] for k in z.files}; inv = [np.linalg.inv(gait.standing()["M"][str(b)]) for b in _M["bones"]]
        ms = [gait.moment(q * gait.T / TURNS) for q in range(TURNS)]; _M["B"] = np.array([[(m["M"][str(b)] @ i)[:3] for b, i in zip(_M["bones"], inv)] for m in ms], np.float32); tip = {l: np.r_[gait.standing()["J"][l][3][:2] + (0, .30), .02, 1] for l in gait.FEET}; _M["G"] = np.array([[np.vstack([m["J"][l], (m["M"]["tp" + l] @ tip[l])[:3]]) for l in gait.FEET] for m in ms]); names = _M["names"] = [str(b) for b in _M["bones"]]          # G: joints of every leg over the stride, from shoulder or hip to the tip of the toes
        own = np.array([(0, y, np.interp(y, *SPINE)) for y, _ in TRUNK.values()]); half = np.array([d for _, d in TRUNK.values()]); q = np.stack([own, own + half[:, None] * (0, 1, 0), own - half[:, None] * (0, 1, 0)], 1); Bt = _M["B"][:, [names.index(b) for b in TRUNK]]; _M["C"] = np.einsum("tbij,bpj->tbpi", Bt[..., :3], q) + Bt[:, :, None, :, 3]; n = len(_M["D"]); _M["bend"] = np.array([[_bend([d for d in np.diff(m["J"][l], axis=0)[:, 1:]], m["M"]["chest" if l[0] == "f" else "pel"][1:, 1][:2]) for l in gait.FEET] for m in (gait.moment(q * gait.T / n) for q in range(n))]); _M["near"] = [np.flatnonzero(_M["legs"][:, i] > .004) for i in range(4)]; _M["legs"] = _M["legs"].astype(np.float32)          # C: the middle of every bone of the trunk over the stride, and a point ahead of it and one behind. bend: how the joints of every leg are bent at each stored phase
        _M["J"] = _M["J"].astype(np.int64); _M.setdefault("A", _M["R"]); q = np.clip((.95 - _M["R"][:, 2]) / .75, 0, 1); _M["low"] = q * q * (3 - 2 * q)
    return _M
def _swell(t, who):
    """What muscles, skin and wind add to the points `who` at places t (0..1) in the stride, one for all or one for each: a smooth curve through the stored phases."""
    D = _motion()["D"]; n = len(D); q = np.asarray(t) * n; i = np.floor(q).astype(np.int64); f = (q - i).astype(np.float32); s = float(_motion()["step"]); one = np.ndim(t) == 0; P = 0
    for k, a in zip((-1, 0, 1, 2), (-.5 * f + f * f - .5 * f ** 3, 1 - 2.5 * f * f + 1.5 * f ** 3, .5 * f + 2 * f * f - 1.5 * f ** 3, -.5 * f * f + .5 * f ** 3)): P = P + D[(i + k) % n, who].astype(np.float32) * (np.float32(a * s) if one else (a * s).astype(np.float32)[:, None])
    return P
def points(te, at=None, centres=False):
    """Every point of the animal in its own frame (x to its right, y ahead, z up from the floor). te: one time, or one for every point. at: only these points. centres: also the middle of the slice each point belongs to, and both without the rise of the ground."""
    Z = _motion(); R, J, W, low = (Z[k] if at is None else Z[k][at] for k in ("R", "J", "W", "low")); t = np.asarray(clock(te), float) / gait.T % 1.0; N = len(R); one = t.ndim == 0; q = t * TURNS; i = np.floor(q).astype(np.int64); f = (q - i).astype(np.float32); i %= TURNS; j = (i + 1) % TURNS; B = Z["B"]
    if one: M = (B[i] * (1 - f) + B[j] * f)[J]
    else: M = B[i[:, None], J] * (1 - f)[:, None, None, None] + B[j[:, None], J] * f[:, None, None, None]
    A = np.einsum("nk,nkij->nij", W, M); P = np.einsum("nij,nj->ni", A[:, :, :3], R) + A[:, :, 3]; Q = np.einsum("nij,nj->ni", A[:, :, :3], Z["A"] if at is None else Z["A"][at]) + A[:, :, 3] if centres else None; P += _swell(t, slice(None) if at is None else at) if one else _swell(t, np.arange(N) if at is None else at)
    if centres: return P, Q
    if LAND: P[:, 2] += rise(x(np.asarray(te, float)) + P[:, 1], Y0 - P[:, 0], low)
    return P
def world_points(te, at=None): P = points(te, at); return np.stack([x(np.asarray(te, float)) + P[:, 1], Y0 - P[:, 0], FLOOR + P[:, 2]], 1).astype(np.float32)
C = 4.0                                                               # speed of light here
def retard(p, t, eye, shadow=False, to_sun=None, slit_only=False, depth=False):
    """Points that ride along with the body at the places p (its own frame): the two of its own times at which they send the light that reaches the eye at film time t: [the one that runs backwards, the one that runs on], and which can be seen yet.
    shadow: the same for the light they take away from the ground. Points that cannot be seen yet are gathered in the slit where the body comes out of nothing. slit_only: just the moment at which each place passes the slit; it is the same at any t. depth: also how far in front of the slit (above 0) or behind it each place is, and that moment."""
    e = np.asarray(eye, float); p = np.asarray(p, float); up = .08 if LAND else 0; h = p[:, 2]; ox, Y, Zz, late = p[:, 1], Y0 - p[:, 0], FLOOR + up + h, 0.0
    if shadow:
        if to_sun is None: import world; to_sun = world.to_sun()
        s = np.asarray(to_sun, float); L = np.maximum(h, 0) / s[2]; ox, Y, Zz, late = ox - s[0] * L, Y - s[1] * L, np.full(len(h), FLOOR + up), L / C
    v = gait.V; b2 = (Y - e[1]) ** 2 + (Zz - e[2]) ** 2; tt = t - late; X = X0 + ox - e[0] - v * PASS; a = v * v - C * C; B = v * X + C * C * tt; D = B * B - a * (X * X + b2 - C * C * tt * tt); seen = D > 0; slit = (e[0] - np.sqrt(b2 / (v * v / (C * C) - 1)) - (X0 + ox)) / v + PASS
    if slit_only: return slit
    r = np.sqrt(np.maximum(D, 0)); o = [np.where(seen, (-B + q * r) / a, slit) for q in (-1, 1)]; return (o, seen, D, slit) if depth else (o, seen)
def moments(t, eye, shadow=False, to_sun=None, at=None):
    """The own times at which every slice of the body is seen; see retard() and slices.py."""
    A = _motion()["mean"]; return retard(A if at is None else A[at], t, eye, shadow, to_sun)
LEAST = 0.0                                                           # slow light squeezes the image that runs on to a third of its length. This lets no part of the film squeeze it below LEAST of the true length (0: exactly as physics has it), by drawing the moments of its parts closer together. Near the slit nothing changes
BACK = .165                                                            # in the image that runs backwards time runs backwards too. A gallop played backwards is a gallop the other way round, as long as every leg is taken at the moment that mirrors its own footfall; this is the mean of those
def _bones(t, eye, k, shadow, least):
    """The skeleton as slow light shows it. The trunk lies where its own light puts it, squeezed, stretched and, in the image that runs backwards, mirrored; the feet stand exactly on their real prints; and every leg is solved between the two as a leg can really bend.
    (Taking every joint where its own light shows it is exact, but in the mirrored body it turns hips and knees round the wrong way.)
    Returns for every bone: a 3 x 4 matrix from the drawn body to (to its right, along the film's x, up), the 2 x 2 part that turns flesh (ahead, up), its place in the stride in seconds, and how far it is out of the slit (0 to 1); for every leg how it is bent, and how much its flesh is squeezed (below 0: mirrored)."""
    Z = _motion(); C, G, B, names = Z["C"], Z["G"], Z["B"], Z["names"]; nt = C.shape[1]; Cm = C.mean(0); v = gait.V; sign = 1 if k else -1; mid = np.array([(g["x"], g["reach"] - v * g["dur"] / 2, .06) for g in (gait.LEGS[l] for l in gait.FEET)]); hip = G[:, :, 0].mean(0); near = retard(np.concatenate([Cm.reshape(-1, 3), mid, hip, hip + (0, .05, 0), hip - (0, .05, 0)]) * (0, 1, 1), t, eye, shadow)[0]; gap = near[1] - near[0]; T = near[k].copy(); m0, q = 0.0, 1.0; n3 = nt * 3
    lean = np.zeros(nt)
    if shadow: a_, b_ = (retard(Cm[:, 0] * (0, 1, 1) + (0, 0, d_), t, eye, True)[0][k] for d_ in (.25, -.25)); lean = v * (a_ - b_) / .5          # the higher a point, the later the light it takes away reaches the ground, and at 12 m/s that is 6 m further back for every metre: the shadow of the back trails behind that of the belly. Without this it ended in a straight edge, like the shadow of a plank
    if least and k:
        y, u = Cm[:, 0, 1], T[:n3:3]; m0 = u.mean(); f = 1 + v * float(((y - y.mean()) * (u - m0)).sum() / ((y - y.mean()) ** 2).sum()); q = (1 - least) / (1 - f) if gap.min() > .02 and 0 < f < least else 1.0; T[:n3] = m0 + (T[:n3] - m0) * q
    out = np.clip((gap - .05) / .28, 0, 1); out = out * out * (3 - 2 * out); F, S, tb, ob = np.zeros((len(names), 3, 4)), np.zeros((len(names), 2, 2)), np.zeros(len(names)), np.ones(len(names)); unit = lambda d: d / max(float(np.linalg.norm(d)), 1e-6); bend, flip = [], []; phase = lambda u: float(clock(u)) if k else BACK - float(clock(u))
    def at(X, p): w = p / gait.T % 1.0 * TURNS; i = int(w); f = w - i; return X[i % TURNS] * (1 - f) + X[(i + 1) % TURNS] * f
    def put(bone, p, A, o, M): i = names.index(bone); F[i], S[i], tb[i], ob[i] = A, M, p, o
    te = T[:n3].reshape(nt, 3); far = out[:n3].reshape(nt, 3).min(1); par = {}; F0, t0 = np.zeros((len(names), 3, 4)), np.zeros(len(names)); at_slit = [float(clock(q_)) for q_ in retard(Cm[:, 0] * (0, 1, 1), t, eye, shadow, slit_only=True)]          # F0, t0: the body as it passes the slit, every bone as it stood at that moment, in the body's own frame. Both images begin with this same body, so they meet without a seam
    for i, name in enumerate(TRUNK):
        p, pa, pb = (phase(u) for u in te[i]); X = x(te[i]) + Cm[i, :, 1]; now = at(C[:, i], p); sq = (X[1] - X[2]) / (Cm[i, 1, 1] - Cm[i, 2, 1]); d = now[1] - now[2]; M = np.array([[sq, lean[i]], [((at(C[:, i, 1], pa) - at(C[:, i, 2], pb))[2] - d[2]) / d[1], 1]]); c, c1 = now[0, 1:], np.array([X[0] + sq * (now[0, 1] - Cm[i, 0, 1]), now[0, 2]]); par[name] = (p, M, c, c1)
        pu = at_slit[i]
        for b in (name, *(b for b, o in WITH.items() if o == name)): j_ = names.index(b); F0[j_], t0[j_] = at(B[:, j_], pu), pu; A = at(B[:, j_], p); A = np.vstack([A[0], M @ A[1:]]); A[1:, 3] += c1 - M @ c; put(b, p, A, far[i], M)
    tf, th = T[n3:n3 + 4], T[n3 + 8:n3 + 12] - T[n3 + 12:]; far = np.minimum(out[n3:n3 + 4], out[n3 + 4:n3 + 8]); grown = gait.smooth((gap[n3:n3 + 4] - .05) / .50); ry = np.array([sign, 1.0])
    for l, name in enumerate(gait.FEET):                                  # from here on "natural": ahead is the way the image faces
        g = gait.LEGS[name]; front = name[0] == "f"; p0, M, c, c1 = par["chest" if front else "pel"]; own = float(clock(tf[l])); p = own if k else 2 * g["on"] + g["dur"] - own; J = at(G[:, l], p); a2 = (c1 + M @ (at(G[:, l, 0], p0)[1:] - c)) * ry; foot = lambda y: float(x(tf[l])) * sign + y - (0 if k else 2 * (g["reach"] - v * g["dur"] / 2)); a = np.array([J[0, 0], *a2]); c3 = np.array([J[2, 0], foot(J[2, 1]), J[2, 2]]); d3 = np.array([J[3, 0], foot(J[3, 1]), J[3, 2]])
        pu = t0[names.index("chest" if front else "pel")]; Ju = at(G[:, l], pu)
        for bn in ("up", "lo", "mt", "to", "tp"): j_ = names.index(bn + name); F0[j_], t0[j_] = at(B[:, j_], pu), pu
        fa = ((p - g["on"]) / gait.T % 1.0 * gait.T - g["dur"]) / (gait.T - g["dur"]); air = .9 * float(gait.smooth(min(fa, 1 - fa) / .20)) if fa > 0 else 0.0; c3[1:] += air * (a2 + J[2, 1:] - J[0, 1:] - c3[1:]); d3[1:] += air * (a2 + J[3, 1:] - J[0, 1:] - d3[1:])          # off the ground a leg is where the gallop has it, below its hip
        if grown[l] < 1: u_ = retard(Ju[2:4] * (0, 1, 1), t, eye, shadow)[0][k]; c0, d0 = (np.array([q_[0], sign * (float(x(w_)) + q_[1]), q_[2]]) for q_, w_ in zip(Ju[2:4], u_)); c3, d3 = c0 + grown[l] * (c3 - c0), d0 + grown[l] * (d3 - d0)          # a foot that has just come out glides to its print
        l1, l2 = gait.LEN[name[0]][1:3]; w = c3 - a; L = float(np.linalg.norm(w)); u = w / L; long = max(L / (.985 * (l1 + l2)), 1.0); l1, l2 = l1 * long, l2 * long; ka = (l1 * l1 + L * L - l2 * l2) / (2 * l1 * L); h = math.sqrt(max(1 - ka * ka, 0)); pole = unit(np.cross(gait.X, u) * (-1 if front else 1) + gait.X * gait.side(name) * .15); b = a + l1 * (ka * u + h * unit(pole - (pole @ u) * u)); P = (a, b, c3, d3); rest = {j_: np.array(q_, float) * (gait.side(name), 1, 1) for j_, q_ in (gait.FRONT if front else gait.HIND).items()}
        slim = float(np.clip(abs(1 + v * th[l] / .10), .62, 1.12)); bend.append(_bend([(q_[1], q_[2]) for q_ in np.diff(np.array(P), axis=0)], at(B[:, names.index("chest" if front else "pel")], p0)[1:, 1])); flip.append(sign * slim); Sl = np.diag([sign * slim, 1.0])
        for bn, (i, j) in (("up", (0, 1)), ("lo", (1, 2)), ("mt", (2, 3))):
            r0, r1 = rest["abcd"[i]], rest["abcd"[j]]; e = P[j] - P[i]; D = gait.mat(gait.bone(e), P[i]) @ np.diag([1, 1, np.linalg.norm(e) / np.linalg.norm(r1 - r0), 1]) @ np.linalg.inv(gait.mat(gait.bone(r1 - r0), r0)); e2 = unit(e[1:]); n2 = np.array([-e2[1], e2[0]]); K = np.outer(e2, e2) + math.hypot(slim * n2[0], n2[1]) * np.outer(n2, n2); A = np.vstack([D[0], K @ D[1:3]]); A[1:, 3] += P[i][1:] - K @ P[i][1:]; A[1] *= sign; put(bn + name, p0, A, far[l], Sl)
        for bn in ("to", "tp"): A = at(B[:, names.index(bn + name)], p).copy(); K = np.diag([max(slim, .8), 1.0]); A[1:] = K @ A[1:]; A[1:, 3] += d3[1:] - K @ J[3, 1:]; A[1] *= sign; put(bn + name, p0, A, far[l], Sl)
    return F, S, tb, ob, bend, flip, F0, t0
def image(t, eye, kind="forward", shadow=False, least=None, at=None, more=False):
    """Where the eye sees every point at film time t, and which it can see yet.
    Out of the slit the skin hangs on the skeleton as slow light shows it (_bones). At the slit the body is taken as it stands in its own frame, every bone at the moment it is seen, and light draws it out from there, exactly: cut off cleanly along the slit, where the two images meet; in between one passes into the other.
    more: also how far every point is out of the slit, 0 to 1, and what Runner._rim() needs."""
    k = 0 if kind == "backward" else 1; Z = _motion(); pick = (lambda v: v) if at is None else (lambda v: v[at]); J, W, R = (pick(Z[q]) for q in ("J", "W", "R")); F, S, tb, ob, bend, flip, F0, t0 = _bones(t, eye, k, shadow, LEAST if least is None else least); F, S = F.astype(np.float32), S.astype(np.float32); near = (W * ob[J]).sum(1); on = np.ones(len(R), bool); free, rim = np.ones(len(R)), None; I = np.zeros((len(R), 3))
    if ob.max() > 0:
        M = np.einsum("nk,nkij->nij", W, (F - [[0, 0, 0, 0], [0, 0, 0, X0], [0, 0, 0, 0]])[J]); I = np.einsum("nij,nj->ni", M[:, :, :3], R) + M[:, :, 3]; D = _swell((W * tb[J]).sum(1) / gait.T % 1.0, np.arange(len(Z["R"])) if at is None else at); A = np.einsum("nk,nkij->nij", W, S[J]); legs = pick(Z["legs"]); own = 1 - legs.sum(1); V = np.stack([D[:, 0], A[:, 0, 0] * D[:, 1] + A[:, 0, 1] * D[:, 2], A[:, 1, 0] * D[:, 1] + A[:, 1, 1] * D[:, 2]], 1) * own[:, None]
        for l in range(4):                                                # muscles and folds of a leg belong to how it is bent, and in the picture it is bent as at another moment of the stride: the mean of the stored phases, those most like it counting most
            d = ((Z["bend"][:, l] - bend[l] + 180) % 360 - 180) / (12, 20, 40); d = (d * d).sum(1); w = np.exp(-(d - d.min()) / 2); w /= w.sum(); i = Z["near"][l] if at is None else np.flatnonzero(legs[:, l] > .004); on_ = np.flatnonzero(w > .004); w = w[on_] / w[on_].sum(); who = i if at is None else np.asarray(at)[i]; E = sum(Z["D"][q][who].astype(np.float32) * np.float32(v * Z["step"]) for q, v in zip(on_, w)); V[i] += E * np.array([1, flip[l], 1], np.float32) * legs[i, l][:, None]
        I += V; I[:, 1] += X0
    if ob.min() < 1:
        M = np.einsum("nk,nkij->nij", W, F0.astype(np.float32)[J]); P = np.einsum("nij,nj->ni", M[:, :, :3], R) + M[:, :, 3] + _swell((W * t0[J]).sum(1) / gait.T % 1.0, np.arange(len(Z["R"])) if at is None else at); a, on, D, slit = retard(P * (0, 1, 1), t, eye, shadow, depth=True); E = np.stack([x(slit) + P[:, 1], Y0 - P[:, 0], FLOOR + P[:, 2]], 1); LAND and E[:, 2].__iadd__(rise(E[:, 0], E[:, 1], pick(Z["low"]))); rim = (D, E); own = np.stack([P[:, 0], x(a[k]) + P[:, 1], P[:, 2]], 1); near = near * gait.smooth((a[1] - a[0]) / .06); free = gait.smooth((a[1] - a[0]) / .16); I = own + near[:, None] * (I - own); I[~on, 1] -= .3 if k else -.3          # what cannot be seen yet lies on beyond the slit, along the body of the other image. Invisible, but Cycles counts its faces when it works out which way the last visible ones look: standing across the slit they drew a dark line there
    X, Y, H = I[:, 1], Y0 - I[:, 0], FLOOR + I[:, 2]
    if LAND: H = H + rise(X, Y, pick(Z["low"]))
    P = np.stack([X, Y, H], 1).astype(np.float32); return (P, on, free, rim) if more else (P, on)
LAP = .012                                                             # how far the cut ends of the two images reach into each other, metres
_K = None
def _hairs():
    """Every hair of the short coat, as offsets in the frame of the triangle it grows from."""
    global _K
    if _K is None: z = np.load(LIB.with_name(LIB.stem + "_coat.npz")); _K = {k: z[k] for k in z.files}; _K["c"] = _K["c"].astype(np.float32)
    return _K
_image = image
COAT = .5                                                             # how many of the hairs the film gets: at five metres half of them, each thicker, look the same and cost half the memory
PAST = ("tall ",)                                                     # plants (names of their objects begin so) that throw no shade on the runner; their shadows on the ground stay
SHADE, WIDE = (float(v) for v in os.environ.get("RUNNER_SHADE", ".5,6").split(","))      # how much of its sun the giants and we ourselves can take away from it, and how wide the sun is that they stand in, in degrees
OURS = []                                                             # every copy of it in the scene
def _own_sun(objs):
    """Just where the runner comes out of the slit it was crossed by hard black shapes that read as a belt, or as a cut: the shadow of a thick bent stem to our left, and that of the big giant beside us. So it has suns of its own, half as strong each. The first shines past the stems and past everything that moves (giants, we ourselves); the second only past the stems, but it is wide, so that a giant is a soft passing shade and never black. Does nothing until moments.link() has made the suns; looks again at every picture, because link() may run again."""
    import bpy
    its = bpy.data.collections.get("sun seen on"); mine = [o for o in objs if its and o.name in its.objects]
    if not mine: return
    old = bpy.data.objects["sun seen"]; ours = {o.name for r in OURS for o in r.parts.values()} | {o.name for o in mine}; get = lambda n: bpy.data.collections.get(n) or bpy.data.collections.new(n)
    big = [x for x in its.objects if x.name not in ours]; past = [*bpy.data.collections["sun seen not stopped by"].objects, *(x for x in bpy.data.objects if x.name.startswith(PAST))]; on = get("sun runner on")
    for x in mine: its.objects.unlink(x); x.name in on.objects or on.objects.link(x)
    for x in on.collection_objects: x.light_linking.link_state = "INCLUDE"
    for name, part, wide, free in (("sun runner", 1 - SHADE, None, past + big), ("sun runner soft", SHADE, WIDE, past)):
        o = bpy.data.objects.get(name) or bpy.data.objects.new(name, old.data.copy()); o.name in bpy.context.scene.collection.objects or bpy.context.scene.collection.objects.link(o); o.matrix_world = old.matrix_basis.copy(); o.data.energy = old.data.energy * part; off = get(name + " not stopped by")
        if wide: o.data.angle = math.radians(wide)
        for x in free: x.name in off.objects or off.objects.link(x)
        for x in off.collection_objects: x.light_linking.link_state = "EXCLUDE"
        o.light_linking.receiver_collection, o.light_linking.blocker_collection = on, off
class Runner:
    def __init__(s, name, parts, coat=True, at=None):
        s.at = at                                                     # which of the animal's points this copy has (None: all)
        s.pick = None if at is not None or "skin_at" not in _motion() else _motion()["skin_at"]          # which of them the skin in Blender has
        s.name, s.parts, s.te, s.left, s.whole = name, parts, None, False, True; s.skin = parts["skin"]; s.faced = False; at is None and "facing" not in s.skin.data.attributes and s.skin.data.attributes.new("facing", "FLOAT_VECTOR", "POINT"); s.coat, s.locks = parts.get("coat"), parts.get("locks"); s.thin = 1
        if s.coat and not (coat and LIB.with_name(LIB.stem + "_coat.npz").exists()): import bpy; bpy.data.objects.remove(s.parts.pop("coat")); s.coat = None
        if s.coat:
            Z = _hairs(); s.thin = max(1, int(round(1 / coat))) if coat is not True else 1; q = slice(None, None, s.thin); n, k = Z["c"][q].shape[:2]; c = s.coat.data; c.add_curves([k] * n); (c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", (Z["radius"][q].astype(np.float32)[:, None] * .001 * s.thin ** .7 * np.linspace(1, .30, k)[None]).astype(np.float32).ravel())
            for a in [k_ for k_ in Z if k_ not in ("tri", "c", "radius")]: v = Z[a][q].astype(np.float32); c.attributes.new(a, "FLOAT_VECTOR" if v.ndim == 2 else "FLOAT", "CURVE").data.foreach_set("vector" if v.ndim == 2 else "value", np.ascontiguousarray(v).ravel())
    def _comb(s, P, mirror, seen, E=None):
        """Lay the coat on the posed skin."""
        Z = _hairs(); q = slice(None, None, s.thin); t = Z["tri"][q]; a = P[t[:, 0]]; e1, e2 = P[t[:, 1]] - a, P[t[:, 2]] - a; n = np.cross(e1, e2); n *= (-1 if mirror else 1) / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); X = a[:, None] + np.einsum("nki,nij->nkj", Z["c"][q], np.stack([e1, e2, n], 1))
        if E is not None:                                                 # beside the slit the skin is drawn out many times its length, and its hairs with it: none may reach over to the other image
            b_ = np.polyfit(E[::7, 2], E[::7, 0], 1); edge = X[..., 2] * b_[0] + b_[1]; X[..., 0] = np.minimum(X[..., 0], edge) if mirror else np.maximum(X[..., 0], edge)
        if seen is not None: X[~seen[t].all(1)] = (a.mean(0)[0], Y0, FLOOR - 3)                       # hairs of what cannot be seen yet wait under the ground
        c = s.coat.data; c.attributes["position"].data.foreach_set("vector", np.ascontiguousarray(X, np.float32).ravel()); c.update_tag()
    def _shade(s, P, seen):
        """Which way the skin faces, for the frames in which only a part of it can be seen (attribute "facing", read by the materials). The points still to come are gathered in the slit, so the last faces stand across it; counted in, they draw a dark band where the two images meet. seen None: 0, Blender's own directions again."""
        me = s.skin.data; own = me.attributes.get("facing")
        if s.at is not None: return
        if seen is None:
            if s.faced: own.data.foreach_set("vector", np.zeros(len(me.vertices) * 3, np.float32)); s.faced = False
            return
        s.faced = True
        q = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", q); m = len(q) // len(me.polygons); q = q.reshape(-1, m); n = len(me.vertices); on = seen[q]; ok = on.all(1); X = np.asarray(P, np.float32); unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-12); k = q[ok]; f = unit(np.cross(X[k[:, m // 2]] - X[k[:, 0]], X[k[:, m - 1]] - X[k[:, m - 3]])); N = np.zeros((n, 3))
        for i in range(m): a, b, c = X[k[:, i]], X[k[:, (i + 1) % m]], X[k[:, i - 1]]; w = np.arccos(np.clip((unit(b - a) * unit(c - a)).sum(1), -1, 1)); N += np.stack([np.bincount(k[:, i], f[:, j] * w, n) for j in range(3)], 1)
        k = q[on.any(1) & ~ok]; N = unit(N)
        for _ in range(3): gap = np.linalg.norm(N, axis=1) < .5; g = N[k].sum(1); N = np.where(gap[:, None], unit(np.stack([sum(np.bincount(k[:, i], g[:, j], n) for i in range(m)) for j in range(3)], 1)), N)
        N[np.linalg.norm(N, axis=1) < .5] = (0, 0, 1); own.data.foreach_set("vector", N.astype(np.float32).ravel())
    def _rim(s, P, on, D, E):
        """The two images hang together at the slit, and the last faces of both must end there, at the very same points: a point that cannot be seen yet goes where the edges to its neighbours in sight cross the slit. (Left at its own place beyond, faces stand upright in the slit, get no sun and draw a dark line.)"""
        me = s.skin.data; q = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", q); q = q.reshape(len(me.polygons), -1); g = on[q]; q = q[g.any(1) & ~g.all(1)]; m = range(q.shape[1]); a = np.concatenate([q[:, [i, j]] for i in m for j in m if i != j]); a = a[on[a[:, 0]] & ~on[a[:, 1]]]
        if not len(a): return P
        u, w = a.T; f = (D[u] / np.maximum(D[u] - D[w], 1e-9))[:, None]; C_ = E[u] + f * (E[w] - E[u]); n = np.bincount(w, minlength=len(P)); h = n > 0; P = P.copy(); P[h] = np.stack([np.bincount(w, C_[:, i], len(P)) for i in range(3)], 1)[h] / n[h][:, None]; P[h, 0] += LAP if s.left else -LAP; return P
    def _put(s, P, M=None, seen=None, speed=None, rim=None):
        from mathutils import Matrix
        me = s.skin.data; whole = seen is None or bool(seen.all()); n = _motion()["body"] if s.at is None and "body" in _motion() else len(me.vertices); own = slice(0, n) if s.pick is None else s.pick; S, on = P[own], None if whole else seen[own]; S = S if whole or rim is None else s._rim(S, on, rim[0][own], rim[1][own]); (whole and s.whole) or me.attributes["seen"].data.foreach_set("value", np.ones(len(S), np.float32) if whole else on.astype(np.float32)); s.whole = whole; me.vertices.foreach_set("co", np.ascontiguousarray(S, np.float32).ravel()); s._shade(S, on); s.coat and s._comb(P, s.left, None if whole else seen, None if whole or rim is None else rim[1])
        if s.locks:
            c = s.locks.data; X = P[n:].astype(np.float32); k = len(X) // len(c.curves)
            if not whole: X[np.repeat(~seen[n:].reshape(-1, k).all(1), k)] = (float(P[:, 0].mean()), Y0, FLOOR - 3)
            c.attributes["position"].data.foreach_set("vector", X.ravel()); c.update_tag()
        for d in (me, *(q.data for q in (s.coat, s.locks) if q)):
            if "velocity" in d.attributes: d.attributes.remove(d.attributes["velocity"])
        if speed is not None:
            me.attributes.new("velocity", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.ascontiguousarray(speed[own], np.float32).ravel())
            if s.locks: s.locks.data.attributes.new("velocity", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.ascontiguousarray(speed[n:], np.float32).ravel())
            if s.coat: Z = _hairs(); q = slice(None, None, s.thin); s.coat.data.attributes.new("velocity", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.repeat(speed[Z["tri"][q, 0]], Z["c"].shape[1], 0).astype(np.float32).ravel())
        me.update()
        for o in s.parts.values(): o.matrix_world = M or Matrix.Identity(4)
    def _face(s, left):
        if left != s.left: s.skin.data.flip_normals(); s.left = left                      # the image that runs backwards is a mirror image
    def pose(s, te, dte=None):
        """The whole animal at one moment. dte: see the top."""
        from mathutils import Matrix
        s._face(False); s._put(points(te, s.at), Matrix.Translation((x(te), Y0, FLOOR)) @ Matrix.Rotation(-math.pi / 2, 4, "Z")); s.te = te
        if dte: import bpy; h = min(abs(dte) / 2, .004) * (1 if dte > 0 else -1); v = (points(te + h, s.at) - points(te - h, s.at)) * (dte / (2 * h)); v[:, 1] += gait.V * dte; v = v if s.pick is None else v[s.pick]; sc = bpy.context.scene; s.skin.data.attributes.new("velocity", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", (v[:len(s.skin.data.vertices)] * (sc.render.fps / sc.render.fps_base)).astype(np.float32).ravel())
        return s
    def see(s, t, eye, image="forward", shadow=False, way=None, least=None):
        """Exactly what the eye sees at film time t: every point of the body at its own moment, so it comes out of nothing at a slit in the air and is stretched and squeezed as slow light must. image: "forward" or "backward". False if nothing of it can be seen yet.
        way: a function film time -> place of the eye; with it every point also gets its speed (attribute "velocity", metres a second), which is all Cycles needs for motion blur.
        least: see squeeze(); .6 keeps the image that runs on at 60 percent of its true length or more; None takes runner.LEAST."""
        P, seen, free, rim = _image(t, eye, image, shadow, least, s.at, more=True); ok = bool(seen.any()); s.hide(not ok); shadow or _own_sun(s.parts.values())
        if ok:
            v = None
            if way: h = 1 / 120; a, b = (_image(t + d, way(t + d), image, shadow, least, s.at)[0] for d in (-h, h)); v = (b - a) / (2 * h); q = np.linalg.norm(v, axis=1, keepdims=True); v *= 18 / np.maximum(q, 18) * free[:, None]          # at the slit the two images hang together: there the blur must not pull them apart
            s._face(image == "backward"); s._put(P, seen=seen, speed=v, rim=rim)
        return ok
    def here(s, te, at=(0, 0, 0), turn=0.0):
        """For looking at it: the same pose, but standing at a place of your choice, facing +y, turned by degrees."""
        from mathutils import Matrix
        s.pose(te); M = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z")
        for o in s.parts.values(): o.matrix_world = M
        return s
    def only(s, camera=True, shadow=True, mirror=True, bounce=True):
        for o in s.parts.values(): o.visible_camera, o.visible_shadow, o.visible_glossy, o.visible_diffuse, o.visible_transmission = camera, shadow, mirror, bounce, bounce
        return s
    def hide(s, on=True):
        for o in s.parts.values(): o.hide_render = on
        return s
    def objects(s): return list(s.parts.values())
def load(name="runner", collection=None, coat=None):
    """Put a copy into the scene. Copies share nothing but the file. coat: True all hairs, .5 (what you get unless you say) half of them but thicker, False none. A copy whose name holds "shadow" is a light one, only good for throwing shadows."""
    global last
    import bpy; dark = "shadow" in name and "low_at" in _motion()
    with bpy.data.libraries.load(str(LIB), link=False) as (src, dst): dst.objects = [n for n in src.objects if n.startswith("runner_") and (n == "runner_low") == dark]
    col = bpy.data.collections.new(name); (collection or bpy.context.scene.collection).children.link(col); parts = {}
    for o in dst.objects: col.objects.link(o); k = o.name.split("_", 1)[1].split(".")[0].replace("low", "skin"); parts[k] = o; o.name = f"{name}.{k}"
    last = Runner(name, parts, False if "shadow" in name else COAT if coat is None else coat, _motion()["low_at"] if dark else None); OURS.append(last); return last
def pose(who, te, dte=None): return who.pose(te, dte)
if __name__ == "__main__":
    print("footfalls (its own time, x, y, foot):"); [print(f"  {t:.3f}  x {a:+.2f}  y {b:.3f}  {k}") for t, a, b, k, *_ in steps(PASS - 1.3, PASS + 1.3)]
