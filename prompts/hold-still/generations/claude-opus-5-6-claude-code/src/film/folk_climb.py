"""May 2024: two climbers in ropes on the trunk with two helpers at its foot (group climb -> share/folk_climb.blend), and today's visitors in motion (share/folk_today.blend, built by folk_today.py).
film(t) is called by folk.film(t). Alive = a Goer who can also move a little while he stands: tables P_<move> in his gait file, made by folk_today.bake_life()."""
import math, sys
import numpy as np, film as FM
from folk_today import SHIRT, st
B = dict; pol = FM.polar; VISITORS = True; ss = lambda a, b, x: float((lambda t: t * t * (3 - 2 * t))(min(1., max(0., (x - a) / (b - a)))))
OUTD = .70                                                              # metres from the bark to the hip joints of somebody who hangs
SPOT = {1: (190.5, 14.0), 2: (178.5, 24.0)}                             # climbers: compass, height of the hips
HELP = {3: (192.5, 8.5, 1), 4: (175.5, 8.2, 2)}                         # helpers: compass, metres from the axis, whose rope
HZ = .95                                                                # height of the hips in the climber's own frame
_b = {}


# --- building -----------------------------------------------------------------------------------------------------------------------------
def bark(az, half=13., top=28.):
    """bark of today near a compass (tree in the world; strips of bark included)"""
    if az not in _b:
        from folk_tack import tree
        d = np.load("/root/work/holdstill/folk_c/out/bark.npz"); V, F = d["V"], d["F"]; c = V[F].mean(1); a = np.degrees(np.arctan2(c[:, 0], c[:, 1])) % 360; m = (np.abs(a - az) < half) & ((c[:, 2] < top) | (c[:, 2] > 36)); u, F = np.unique(F[m], return_inverse=True); _b[az] = tree(V[u].astype(float), F.reshape(-1, 3))
    return _b[az]


def radius(az, z, side=(-.3, -.15, 0, .15, .3)):
    """how far the bark reaches out at this compass and height (highest of a few rays)"""
    from folk_tack import cast
    o = pol(az, 9.); d = -o / np.linalg.norm(o); x = np.array([-d[1], d[0]]); R = []
    for s in side:
        p, n = cast(bark(az), (*(o + x * s), z), (*d, 0), 9.)
        if p is not None: R.append(float(np.hypot(p[0], p[1])))
    return max(R) if R else 0.


def spot(k): a, z = SPOT[k]; patch(); return pol(a, max(radius(a, z + x) for x in (-.5, -.3, -.1, .1)) + OUTD)
def attach(k): return np.array([0., -.21, HZ + .06])                     # where the rope meets the harness, own frame


def patch():
    """Person.stand learns two more ways: hang=k (feet on the bark, sitting in the harness) and rope=k (hands on the rope of climber k)"""
    import folk_person as PE
    if hasattr(PE.Person, "_stand0"): return
    PE.Person._stand0 = PE.Person.stand
    def stand(s):
        if s.spec.get("hang"): return hang(s)
        s._stand0(); return holds(s) if s.spec.get("rope") else s
    PE.Person.stand = stand
    import folk_gait, folk_today as TD; b0 = folk_gait.bake
    def bake(W, out, **k): b0(W, out, **k); TD.bake_life(W, out, life(W)) if W.spec.get("hang") or W.spec.get("rope") else None      # small movements behind the steps
    folk_gait.bake = bake


def hang(s, step=0., redo=True):
    from folk_human import unit, axang; from folk_tack import cast
    h, q_, k = s.h, s.spec, s.s; I = h.I; T = bark(SPOT[q_["hang"]][0]); h.L = [np.eye(3)] * len(h.N); h.root = np.zeros(3); a = q_.get("recline", 22.); h.set(pelvis=(-a - 4, 0, 0), spine_01=(4, 0, 0), spine_02=(3, 0, 0), spine_03=(3, 0, 0)); hip = (h.P[I["thigh_l"]] + h.P[I["thigh_r"]]) / 2; h.root = np.array([0, 0, HZ]) - hip; h.fk(); n, hd = q_.get("neck", (0, 0, 0)), q_.get("head", (0, 0, 0)); h.set(neck_01=(6 + n[0], n[1], n[2]), head=(5 + hd[0], hd[1], hd[2])); F0 = {}
    fwd = s.M @ np.array([0, -1., 0]); W0 = s.sho.W; sx = s.sho.v[:, 0]
    for q, sg in (("l", 1), ("r", -1)):
        x, drop = q_["feet"][q]; i, j = I["foot_" + q], I["ball_" + q]; b = h.J[j] - h.J[i]; r0 = unit(b * [1, 1, 0]); f = unit(np.array([sg * .20, -math.cos(math.radians(66)), math.sin(math.radians(66))])); up = unit(np.cross(f, np.cross([0, 0, 1.], f))); G = np.stack([f, np.cross(up, f), up], 1) @ np.stack([r0, np.cross([0, 0, 1.], r0), [0, 0, 1.]], 1).T; m = np.flatnonzero(sx * sg > 0)[::3]
        def place(tg): h.limb("thigh_" + q, "calf_" + q, "foot_" + q, tg - G @ b, np.array([sg * .55, -.15, 1.]), .9995); h.glob("foot_" + q, G)
        def solve(drop):
            z = HZ - drop * k; p, _ = cast(T, s.w([x * k, .1, z]), fwd, 3.); y = s.own(p)[1] if p is not None else -OUTD; tg = np.array([x * k, y + .06, z]); g = 9.
            for _ in range(4):
                place(tg); v = s.w(h.skin(s.sho.v[m], W0[m])); D = [cast(T, p_ - fwd * .4, fwd, 1.2)[0] for p_ in v]; D = [(p_ - o) @ fwd for p_, o in zip(D, v) if p_ is not None]; g = min(D); tg = tg - [0, g - .002, 0]
            return tg, g
        if redo: s.tg = getattr(s, "tg", {}); s.tg[q] = [solve(drop), solve(drop - .20 if q == "r" else drop)]; s.say.append((q, "foot gap %.1f mm" % (s.tg[q][0][1] * 1000), "leg %.2f" % h.reach))
        (t0, _), (t1, _) = s.tg[q]; e = step * step * (3 - 2 * step); place(t0 + (t1 - t0) * e + np.array([0, .09 * math.sin(math.pi * step) if q == "r" else 0., 0]))
    A = attach(0) * [1, k, 1]; up_ = unit(anchor(q_["hang"]) - s.w(A)); s.grip("r", s.w(A) + up_ * .60 * k, up_, (.9, .25, 0)); s.grip("l", s.w(A) + up_ * .20 * k, up_, (-.9, .25, 0)); return s


def anchor(k):
    if ("a", k) not in _b: a = SPOT[k][0]; _b["a", k] = np.array([*pol(a, radius(a, 40.) + .02), 40.])
    return _b["a", k]


def tail(P0, H, n=46, side=None, near=1.):
    """slack rope from the climber (or its free place) to the hands of the helper: down between his feet first, then over to the helper; side = way round his hip (metres, world) while he stands on the ground; near = 1 when the helper holds it"""
    P0, H = np.asarray(P0, float), np.asarray(H, float); dz = P0[2] - H[2]; d = (P0 - H) * [1, 1, 0]; side = np.zeros(3) if side is None else side; P1 = P0 - [0, 0, max(.42 * dz, .95)] + side * 1.15; P2 = H + d * .24 + [0, 0, .36 * dz - 1.1 * near * (1 - ss(1., 4., dz))] + side * .75; u = np.linspace(0, 1, n)[:, None]; return (1 - u) ** 3 * P0 + 3 * u * (1 - u) ** 2 * P1 + 3 * u * u * (1 - u) * P2 + u ** 3 * H


def holds(s, pull=0.):
    """both hands of a helper on the rope that comes down to him"""
    from folk_human import unit
    k = s.s; c = s.spec["rope"]; a, z = SPOT[c]; top = np.array([*(pol(a, radius(a, z) + OUTD - .2)), z + .05]); H1 = s.w(np.array([-.02, -.33, 1.42 - .28 * pull]) * k); P = tail(top, H1); d = unit(P[-3] - P[-1]); H0 = H1 - d * .24 * k; s.H = H1, H0; s.grip("r", H1, d, (.9, .3, 0)); s.grip("l", H0, d, (-.9, .3, 0)); return s


# --- the way up the bark --------------------------------------------------------------------------------------------------------------------
REST = {1: ((0., .56, 1.), (3, 2)), 2: ((0., .22, .50, 1.), (2, 2, 4))}   # where they rest (share of the height) and how often each foot steps in between
def track(col, az, r0, z0, height):
    """(radius of the climber's middle at height Z of his floor, foot of the climb (x, y), its height): follows the bark, a little smoothed"""
    rz, rb = np.array(col["rz"]), np.array(col["rb"]); z = np.arange(rz[0], rz[-1], .1); b = np.max([np.interp(z + x, rz, rb) for x in (-.1, .3, .7, 1.1, 1.5)], 0); g = np.exp(-(np.arange(-8, 9) / 4.) ** 2); b = np.convolve(np.pad(np.maximum(b, np.convolve(np.pad(b, 8, "edge"), g / g.sum(), "valid")), 8, "edge"), g / g.sum(), "valid"); big = lambda q: float(np.interp(q, z, b)); zg = float(height(*pol(az, big(0.) + OUTD + .1)))
    rad = lambda Z: r0 + big(Z) - big(z0) + .10 * (1 - ss(0, 1.5, Z - zg)); F = pol(az, rad(zg)); return rad, F, float(height(*F))


def steps(k, u):
    """share of the height -> turns of the legs since the last rest"""
    S, n = REST[k]; j = min(max(int(np.searchsorted(S, u, "right")) - 1, 0), len(n) - 1); return n[j] * min(1., max(0., (u - S[j]) / (S[j + 1] - S[j])))


def bake_way(k, col, f, out, step=.12):
    """table P_climb[share of the height, bone, 3, 4]: he stands at the rope, puts one foot after the other against the bark and walks up; both soles meet the real bark at every height, both hands hold the rope"""
    import folk_past as PA, folk_person as PE, ground; from folk_human import unit; from folk_tack import cast; from mathutils import Matrix
    class Got(Exception): pass
    keep = PE.Person.dress
    def halt(s, *a, **q): raise Got(s)
    PE.Person.dress = halt
    try: PA.one("climb", k, "/dev/null")
    except Got as e: W = e.args[0]
    PE.Person.dress = keep; h, I, q_, c_ = W.h, W.h.I, W.spec, W.s; at0, z00 = np.array(W.at, float), float(W.z0); T = np.eye(4); T[:3, :3] = W.M; T[:3, 3] = [*at0, z00]; Ti = np.linalg.inv(T); inv = [np.linalg.inv(np.r_[a, [[0, 0, 0, 1.]]]) for a in h.mats()]; fwd = W.M @ np.array([0, -1., 0]); B_ = bark(SPOT[k][0]); W0 = W.sho.W; sx = W.sho.v[:, 0]; az = SPOT[k][0]
    rad, F, zg = track(col, az, float(np.hypot(*at0)), z00, ground.height); n = int(round((z00 - zg) / step)) + 1; U = np.linspace(0, 1, n); a = q_.get("recline", 22.); nk, hd = q_.get("neck", (0, 0, 0)), q_.get("head", (0, 0, 0)); J = {}; far = {"l": np.zeros(n), "r": np.zeros(n)}; P = np.zeros((n, len(h.N), 3, 4), np.float32); say = []
    for q, sg in (("l", 1), ("r", -1)):
        i, j = I["foot_" + q], I["ball_" + q]; b = h.J[j] - h.J[i]; r0 = unit(b * [1, 1, 0]); turn = lambda fw: (lambda f_, up: np.stack([f_, np.cross(up, f_), up], 1) @ np.stack([r0, np.cross([0, 0, 1.], r0), [0, 0, 1.]], 1).T)(fw, unit(np.cross(fw, np.cross([0, 0, 1.], fw))))
        J[q] = sg, b, turn(unit(np.array([sg * .20, -math.cos(math.radians(66)), math.sin(math.radians(66))]))), turn(np.array([sg * math.sin(.16), -math.cos(.16), 0.])), np.flatnonzero(sx * sg > 0)[::3], float(h.J[j][2] + W.sole + .001)
    def drops(m, q): ph = steps(k, U[m]); return min(.52, max(.06, q_["feet"][q][1] + (.34 if q == "l" else -.30) * (1 if k == 1 else -.8) * (1 - math.cos(2 * math.pi * ph)) / 2)), ph
    RR = np.array([rad(zg + (z00 - zg) * u) for u in U]); out_ = pol(az, 1.); side = W.M @ np.array([1., 0, 0]); far_ = np.full(n, 99.); near_ = np.zeros(n)
    def bk(x, Z, R):                                                    # radius of the bark in front of him, x metres to his left
        p, _ = cast(B_, np.array([*(out_ * (R + 2.)), Z]) + side * x, fwd, 6.); return float(p[:2] @ out_) if p is not None else None
    for m in range(n):                                                  # hips never farther from the bark than the legs reach, never so near that knees or chest touch it
        Z = zg + (z00 - zg) * U[m]; v = ss(.3, 1.0, Z - zg)
        for q in "lr":
            b_ = bk(q_["feet"][q][0] * c_, Z + HZ - drops(m, q)[0] * c_, RR[m])
            if b_ is not None: far_[m] = min(far_[m], b_ + math.sqrt((.80 * c_) ** 2 - (drops(m, q)[0] * c_) ** 2) + 9 * (1 - v))
        near_[m] = max([b_ for x in (-.22, 0, .22) for dz in (.75, 1.0, 1.3, 1.6) if (b_ := bk(x, Z + dz, RR[m])) is not None], default=0.) + .34
    lo = np.array([min(RR[max(0, i - 2):i + 3].min(), far_[max(0, i - 2):i + 3].min()) for i in range(n)]); ke = np.exp(-(np.arange(-4, 5) / 2.2) ** 2); R0 = np.maximum(np.convolve(np.pad(lo, 4, "edge"), ke / ke.sum(), "valid"), near_); w_ = np.array([ss(0, .7, (z00 - zg) * (1 - u)) for u in U]); RR = R0 * w_ + RR[-1] * (1 - w_); say.append("hips %.2f to %.2f m from the axis, legs too short by %.0f mm at most, chest nearer than 34 cm by %.0f mm" % (RR.min(), RR.max(), 1000 * max(0, (RR - far_).max()), 1000 * max(0, (near_ - RR).max())))
    def body(m):
        Z = zg + (z00 - zg) * U[m]; W.at = pol(az, RR[m]); W.z0 = Z; e = Z - zg; v = ss(.0, 1.0, e); h.L = [np.eye(3)] * len(h.N); h.root = np.zeros(3); h.set(pelvis=(-(a + 4) * v, 0, 0), spine_01=(4 * v, 0, 0), spine_02=(3 * v, 0, 0), spine_03=(3 * v, 0, 0)); hip = (h.P[I["thigh_l"]] + h.P[I["thigh_r"]]) / 2; h.root = np.array([0, 0, HZ - .045 * (1 - v)]) - hip; h.fk(); h.set(neck_01=(6 + nk[0], nk[1], nk[2]), head=(5 + hd[0], hd[1], hd[2])); return e
    def foot(m, q, e, y=None):
        """y = how far the bark is (own frame, minus = in front); None = find out"""
        sg, b, Gb, Gg, mm, low = J[q]; x, drop = q_["feet"][q]; ph = steps(k, U[m]); w = (1 - math.cos(2 * math.pi * ph)) / 2; o = (.34 if q == "l" else -.30) * (1 if k == 1 else -.8); air = .035 * max(0., math.sin(2 * math.pi * ph) * (1 if o < 0 else -1)) * (.0 if ph == int(ph) else 1.); d = min(.52, max(.06, drop + o * w)); g = ss(.05, .55, e) if q == "r" else ss(.40, .95, e); z = HZ - d * c_; pole = np.array([sg * .22, -1., .1]) * (1 - g) + np.array([sg * .55, -.15, 1.]) * g; Gm = np.array((Matrix(Gg.tolist()).to_quaternion().slerp(Matrix(Gb.tolist()).to_quaternion(), g)).to_matrix()); gx, gy = sg * .115 * c_, -.03; w0 = W.w(np.array([gx, gy, 0.])); gr = np.array([gx, gy, float(ground.height(w0[0], w0[1])) - W.z0 + low])
        def place(yy): tg = gr * (1 - g) + np.array([x * c_, yy + air, z]) * g + np.array([0, .13, .05]) * math.sin(math.pi * g) ** 2; h.limb("thigh_" + q, "calf_" + q, "foot_" + q, tg - Gm @ b, pole, .9995); h.glob("foot_" + q, Gm)
        if y is not None: return place(y)
        p, _ = cast(B_, W.w([x * c_, .1, z]), fwd, 3.); y1 = W.own(p)[1] if p is not None else -OUTD; tg = np.array([x * c_, y1 + .06, z])
        for _ in range(4):                                             # the sole against the bark as if the whole foot were there already
            h.limb("thigh_" + q, "calf_" + q, "foot_" + q, tg - Gb @ b, np.array([sg * .55, -.15, 1.]), .9995); h.glob("foot_" + q, Gb); v = W.w(h.skin(W.sho.v[mm], W0[mm])); D = [cast(B_, p_ - fwd * .4, fwd, 1.2)[0] for p_ in v]; D = [(p_ - o_) @ fwd for p_, o_ in zip(D, v) if p_ is not None]; tg[1] = min(y1 + .22, max(y1 - .01, tg[1] - ((min(D) if D else 0.) - .002)))
        return tg[1]
    for turn_ in range(3):
        kn = np.zeros(n)
        for m in range(n):
            e = body(m)
            for q in "lr": far[q][m] = foot(m, q, e); foot(m, q, e, far[q][m]); p_ = h.P[I["calf_" + q]] - [0, 0, .02]; b_, _ = cast(B_, W.w(p_ + [0, .3, 0]), fwd, 2.); kn[m] = max(kn[m], .140 - (float((b_ - W.w(p_)) @ fwd) if b_ is not None else 9.))
        say.append("knees nearer than 14 cm by %.0f mm" % (1000 * max(0, kn[:-1].max())))
        if turn_ < 2: kn = np.array([max(0, kn[max(0, i - 2):i + 3].max()) for i in range(n)]); RR = RR + np.minimum(np.convolve(np.pad(kn, 4, "edge"), ke / ke.sum(), "valid"), np.maximum(0, far_ + .07 - RR)) * w_
    for q in "lr":                                                      # neighbours share the outermost bark, so that the knees do not jump over every furrow; at the last place exactly as built
        y = far[q]; y0 = y.copy(); y = np.max([np.roll(np.r_[y, np.full(3, y[-1])], i)[:n] if i >= 0 else np.r_[y[-i:], np.full(-i, y[-1])] for i in (-1, 0, 1)], 0); y[0] = y0[0]
        for _ in range(2): y[1:-1] = np.maximum(y0[1:-1], (y[:-2] + 2 * y[1:-1] + y[2:]) / 4)
        y[-1] = y0[-1]; far[q] = y; say.append((q, "sole off the bark: middle %.0f mm, most %.0f mm" % (1000 * np.median(y - y0), 1000 * (y - y0).max())))
    reach = 0.
    for m in range(n):
        e = body(m); [foot(m, q, e, far[q][m]) for q in "lr"]; reach = max(reach, h.reach); pe = I["pelvis"]; A = ((np.r_[h.mats()[pe], [[0, 0, 0, 1.]]] @ inv[pe]) @ np.r_[attach(0) * [1, c_, 1], 1.])[:3]; up_ = unit(anchor(k) - W.w(A)); w = (1 - math.cos(2 * math.pi * steps(k, U[m]))) / 2; W.grip("r", W.w(A) + up_ * (.60 - .16 * w) * c_, up_, (.9, .25, 0)); W.grip("l", W.w(A) + up_ * (.20 + .08 * w) * c_, up_, (-.9, .25, 0))
        for i, x in enumerate(h.mats()): P[m, i] = (T @ np.r_[x, [[0, 0, 0, 1.]]] @ inv[i] @ Ti)[:3]
    q = np.array([*at0, z00 + 1.]); print("CLIMB", k, n, "poses,", say, "legs reach %.2f" % reach, "last pose against the built one %.1f mm" % (1000 * np.abs(P[-1, :, :, :3] @ q + P[-1, :, :, 3] - q).max()), "zg %.2f z0 %.2f" % (zg, z00)); d = dict(np.load(f)); d["P_climb"] = P; d["P_climbr"] = RR; np.savez_compressed(out, **d)


def life(W):
    """small movements: a foot that steps up, a look to the side, hands that take in rope"""
    from folk_today import look
    if W.spec.get("hang"): return dict(step=lambda W, h, u: hang(W, u, False), look=look(30, -6), down=look(-34, 16))
    return dict(pull=lambda W, h, u: (W._stand0(), holds(W, u)), look=look(26, 10))


def extras(W, col, mt, name):
    """harness, device on the rope, and what film() needs to know: anchor of the rope, place where it meets the climber, bark along the way"""
    import bpy, folk_lib as L, folk_mats as MT, folk_dress as DR, folk_tack as TK; from folk_human import unit; import ground
    h, k = W.h, W.s; hs = MT.cloth("folk_climb_harness", (.030, .032, .036), dust=.15, weave=300.); red = MT.plastic("folk_climb_metal", (.22, .20, .18), .35, .3)
    if W.spec.get("hang"):
        c = SPOT[W.spec["hang"]]; (sv, sF), (pv, pF) = h.shirt, h.trousers
        for q in "lr": P, N = DR.limb_ring(h, "thigh_" + q, "calf_" + q, .13, .25, 5, 32, .004, pv, pF); V, F = DR.sleeve_mesh(P, .006); L.mesh(f"{name}_loop{q}", W.w(V), F, [hs], col=col)
        T = TK.tree(np.concatenate([sv, pv]), [list(f) for f in sF] + [[x + len(sv) for x in f] for f in pF]); i = h.I["pelvis"]; G = h.G[i]; ce = G @ (np.array([0, h.J[i][1], h.J[h.I["spine_01"]][2] - .035 * k]) - h.J[i]) + h.P[i]; th = np.arange(56) * 2 * np.pi / 56; R, N = [], []
        for t in th:
            d = G @ np.array([math.sin(t), -math.cos(t), 0]); r = .1
            for dz in (-.03, 0, .03):
                p, _ = TK.cast(T, ce + G @ np.array([0, 0, dz]) + d * .5, -d, .5); r = max(r, (p - ce) @ d) if p is not None else r
            R.append(r); N.append(d)
        R = np.array(R)
        for _ in range(3): R = np.maximum(R, (np.roll(R, 1) + np.roll(R, -1)) / 2)
        N = np.array(N); V, F = TK.ribbon(ce + N * (R + .003)[:, None], N, .085 * k, .010, True); L.mesh(name + "_waist", W.w(V), F, [hs], col=col); A = attach(0) * [1, k, 1]; f = ce + N[0] * (R[0] + .012); V, F = TK.tube(TK.smooth(np.array([f - [.05, 0, .02], (f + A) / 2 - [.03, 0, 0], A, (f + A) / 2 + [.03, 0, 0], f + [.05, 0, -.02]]), 20), .009, 8); L.mesh(name + "_bridge", W.w(V), F, [hs], col=col)
        V, F = TK.tube(np.array([A + [0, 0, z] for z in (-.07, -.05, .05, .12)]), [.012, .022, .022, .012], 10); L.mesh(name + "_device", W.w(V), F, [red], col=col)
        z = np.arange(-1., 27., .25); rb = np.array([radius(c[0], x) for x in z]); rb = np.maximum(rb, 2.); col["attach"], col["anchor"], col["rz"], col["rb"], col["k"] = [float(x) for x in W.w(A)], [float(x) for x in anchor(W.spec["hang"])], [float(x) for x in z], [float(x) for x in rb], float(k); print("BARKLINE", [round(float(x), 2) for x in rb[::8]])
        for n in ("skin", "shirt", "trousers", "shoes"):                # nobody goes through the bark: rays from far outside must meet the person first
            o = bpy.data.objects.get(name + "_" + n); v = np.array([x.co for x in o.data.vertices])[::3]; d = -v * [1, 1, 0]; d /= np.linalg.norm(d, axis=1)[:, None]; g = []
            for p, e in zip(v, d): q, _ = TK.cast(bark(c[0]), p - e * .5, e, 2.5); g.append((q - p) @ e if q is not None else 9.)
            print("BARK", name, n, "nearest %.1f mm" % (1000 * min(g)), "behind", sum(x < -.001 for x in g), "of", len(g))
    else: holds(W); col["h1"], col["h0"] = [float(x) for x in W.H[0]], [float(x) for x in W.H[1]]


BOOT = "mindfront_shoes_biker_boots_male"
def man(**k): return {**B(top=SHIRT, tuck=1, shoes=BOOT, gait="walk", extra=extras, hc=(.05, .03, .016), tan=1.1, folds=1.6), **k}
def climber(k, **q): return man(at=lambda: spot(k), floor=lambda: SPOT[k][1] - HZ, az=(SPOT[k][0] + 180) % 360, gloves="lr", **q)
def helper(k, **q): a, r, c = HELP[k]; return man(at=lambda: (patch(), pol(a, r))[1], az=lambda: float(np.degrees(np.arctan2(*(pol(SPOT[c][0], 3.) - pol(a, r)))) % 360), gloves="lr", **q)
GROUPS = dict(climb={
    1: climber(1, body=B(age=.54, weight=.46, muscle=.66, height=1.78), face="young_caucasian_male", rolled=.55, shirt=(.40, .37, .31), pants=(.095, .10, .085), hat=("hard_hat", 4), helmet=(.60, .59, .55), up=8, pose=B(hang=1, feet=B(l=(.17, .16), r=(-.19, .40)))),
    2: climber(2, body=B(gender=0, age=.53, weight=.46, muscle=.62, height=1.68), face="young_caucasian_female", rolled=.60, shirt=(.24, .32, .35), pants=(.20, .175, .135), hat=("hard_hat", 2), helmet=(.60, .50, .27), long=.20, hc=(.16, .085, .035), up=16, pose=B(hang=2, feet=B(l=(.19, .36), r=(-.16, .30)))),
    3: helper(3, body=B(age=.60, weight=.55, muscle=.6, height=1.80), face="middleage_caucasian_male", rolled=.60, shirt=(.17, .20, .15), pants=(.16, .13, .095), hat=("hard_hat", 0), helmet=(.60, .59, .55), beard=.6, up=44, pose={**st(4, 1.35, .05), **B(rope=1, lean=-6, bend=.02)}),
    4: helper(4, body=B(age=.52, weight=.50, muscle=.58, height=1.74, race=(.4, .1, .5)), race=(.4, .1, .5), face="middleage_asian_male", rolled=.55, shirt=(.33, .17, .095), pants=(.055, .065, .085), hat=("hard_hat", 1), helmet=(.47, .41, .25), up=46, pose={**st(6, 1.3, .06), **B(rope=2, lean=-7, bend=.02)})})


# --- people who move a little while they stand ---------------------------------------------------------------------------------------------
_A = {}
def alive():
    """the class is made late, because folk.py itself loads this module"""
    if "c" in _A: return _A["c"]
    folk = sys.modules.get("folk") or __import__("folk")
    class Alive(folk.Goer):
        def __init__(s, col, group, k):
            super().__init__(col, group, k); d = np.load(folk.SHARE + f"folk_{group}_{k}_gait.npz"); s.P = {n[2:]: d[n] for n in d.files if n.startswith("P_")}; s.key = None; s.home = (*s.at, s.az)
        def pose(s, live, t):
            """tracks [(move, [(second, 0..1), ...]), ...]: the last one that has begun counts -> (move, share)"""
            if not live: return None
            n, K = next((x for x in live[::-1] if x[1][0][0] <= t), live[0]); v = K[0][1]
            for (a, x), (b, y) in zip(K, K[1:]):
                if t >= a: v = x + (y - x) * ss(a, b, t)
            return None if v < 1e-4 or n not in s.P else (n, round(v, 5))
        def table(s, p):
            if p is None: return None
            T = s.P[p[0]]; f = p[1] * (len(T) - 1); i = min(int(f), len(T) - 2); return T[i] * (1 - f + i) + T[i + 1] * (f - i)
        def go(s, t, shows, live=None, place=None):
            H = folk.H; sh = next((x for x in shows if x["a"] <= t <= x["e"]), None); off = sh is None
            if s.col.hide_render != off: s.col.hide_render = s.col.hide_viewport = off
            if off: return None
            U = [min(max(u, sh["a"]), sh["e"]) for u in (t - H, t, t + H)]
            if place is None: W = [(*(w := s.where(u, sh))[:5], -s.up * ss(.1, .5, w[5])) for u in U]
            else: W = [place(u) for u in U]
            if all(w[4] == 0 and abs(w[5]) < 1e-6 and (w[0] - s.at[0]) ** 2 + (w[1] - s.at[1]) ** 2 < 1e-10 for w in W): s.put([None] * 3)
            else: s.put([(w[0], w[1], -math.radians(w[2] - s.az), w[5]) for w in W])
            Lv = [("climb", round(w[6], 6)) if len(w) > 6 and w[6] < 1 else s.pose(live, u) for w, u in zip(W, U)]; key = (Lv[1],) if all(w[4] == 0 for w in W) and Lv[0] == Lv[1] == Lv[2] else None
            if key is not None and key == s.key: return W[1]
            s.key = key; M = []
            for w, l in zip(W, Lv):
                a = s.table(l); f = (w[3] / s.S % 1.) * len(s.A); i = int(f) % len(s.A); g = s.A[i] * (1 - f + int(f)) + s.A[(i + 1) % len(s.A)] * (f - int(f)) if w[4] > 0 else None
                if g is not None and w[4] < 1: a = np.eye(4, dtype=np.float32)[None, :3] if a is None else a; g = a * (1 - w[4]) + g * w[4]
                M.append(a if g is None else g)
            if key is not None:
                for o, p, i, w in s.parts: s.write(o, p if M[1] is None else w @ M[1][i].transpose(0, 2, 1).reshape(-1, 3))
                s.moved = M[1] is not None; return W[1]
            fps = folk.bpy.context.scene.render.fps
            for o, p, i, w in s.parts: Q = [p if m is None else w @ np.asarray(m[i], np.float32).transpose(0, 2, 1).reshape(-1, 3) for m in M]; s.write(o, Q[1], (Q[2] - Q[0]) / 2 * fps)
            s.moved = True; return W[1]
        def now(s, p, w, live, t, bone):
            """a point of the standing person (world) where it is at second t: w = place from go/where"""
            m = s.table(("climb", w[6]) if len(w) > 6 and w[6] < 1 else s.pose(live, t)); p = np.asarray(p, float); I_ = _A["bones"].index(bone)
            if m is not None: q = m[I_]; p = q[:, :3] @ p + q[:, 3]
            return np.array(s.matrix((w[0], w[1], -math.radians(w[2] - s.az), w[5])) @ folk.Vector(p))
    _A["c"] = Alive; return Alive


def bring(name, group, ks, on):
    """collection of a file, shown or hidden, and its people"""
    folk = sys.modules["folk"]; c = folk.show(name, on)
    if c is None or not on: return None
    if group not in _A: _A[group] = {k: alive()(folk.bpy.data.collections[f"{name}_{k}"], group, k) for k in ks if f"{name}_{k}" in folk.bpy.data.collections}
    return _A[group]


# --- May 2024 --------------------------------------------------------------------------------------------------------------------------------
T_ROPE = {1: (39.16, 39.38, 41.17, 41.32), 2: (39.12, 39.36, 41.40, 41.66)}                       # rope falls down, lies; is pulled up, gone
CLIMB = {1: (39.26, 39.46, 40.27, 40.86, 41.16, 41.32), 2: (39.20, 39.40, 40.76, 40.88, 41.24, 41.46)}   # comes round the tree, at the rope, at his place; lets go, on the ground, gone
PULLS = {1: ((39.46, 39.87), (39.97, 40.27)), 2: ((39.66, 39.98), (40.08, 40.35), (40.43, 40.76))}      # up in pulls with a short rest between them (heights: REST); the second one waits at her rope until the first one is well up
HELPS = {3: (39.42, 39.68, 41.18, 41.36), 4: (39.36, 39.62, 41.33, 41.52)}                       # first those who stand nearer to the way out
LIFE = {1: [("step", [(40.38, 0), (40.54, 1), (40.67, 1), (40.84, 0)])], 2: [],
        3: [("pull", [(39.70, 0), (39.86, 1), (40.02, 0)]), ("pull", [(40.10, 0), (40.28, 1), (40.46, 0)]), ("look", [(40.62, 0), (40.85, 1), (41.2, 1), (41.24, 0)])],
        4: [("pull", [(39.64, 0), (39.80, 1), (39.98, 0)]), ("look", [(40.0, 0), (40.2, 1), (40.42, 0)]), ("pull", [(40.5, 0), (40.68, 1), (40.86, 0)])]}
ROUND = [(270., 7.4), (300., 7.0)]; HIDE = (-3.6, 5.6)                   # way round the west side of the foot; there the trunk hides them


def pull(a, b, t):
    """even speed with a soft start and end"""
    u = min(1., max(0., (t - a) / (b - a))); c = .28; return u * u / (2 * c * (1 - c)) if u < c else 1 - (1 - u) ** 2 / (2 * c * (1 - c)) if u > 1 - c else (u - c / 2) / (1 - c)


def climb_way(w, k):
    """second -> (x, y, compass, metres walked, share of the walk, lift, share of the height) for a climber"""
    a, g, u0, d, g1, e = CLIMB[k]; az = SPOT[k][0]; z0 = w.up + w.g0; height = sys.modules["ground"].height; rad, F, zg = track(w.col, az, float(np.hypot(*w.at)), z0, height); R_ = REST[k][0]; rr = w.P["climbr"]; F = pol(az, rr[0]); rad = lambda Z: float(np.interp((Z - zg) / (z0 - zg), np.linspace(0, 1, len(rr)), rr))
    X, D = w.way([F, *([pol(225., 7.7)] if az < 200 else []), *[pol(*p) for p in ROUND], HIDE])
    def at(t):
        if g < t < g1:
            s = sum((R_[i + 1] - R_[i]) * pull(*p, t) for i, p in enumerate(PULLS[k])) if t < d else 1 - pull(d, g1, t)
            if s >= 1 - 1e-9: return (*w.at, w.az, 0., 0., 0., 1.)
            Z = zg + (z0 - zg) * s; x, y = pol(az, rad(Z)); return x, y, w.az, 0., 0., Z - float(height(x, y)) - w.up, s
        s = (t - a) / (g - a) if t <= g else 1 - (t - g1) / (e - g1); q = D[-1] * (1 - min(1, max(0, s))) ** 1.4; sg = -1 if t <= g else 1; f = lambda m: np.array([np.interp(m, D, X[:, 0]), np.interp(m, D, X[:, 1])]); x = f(q); v = (f(min(q + .05, D[-1])) - f(max(q - .05, 0))) * sg; az_ = math.degrees(math.atan2(*v)); return x[0], x[1], w.az + ((az_ - w.az + 180) % 360 - 180) * ss(0, 1, q), sg * q, ss(0, .6, q), -w.up, 0.
    return at


def climbers(t):
    on = 39.10 <= t <= 41.68; G = bring("folk_climb", "climb", (1, 2, 3, 4), on)
    if not G: return
    folk = sys.modules["folk"]; H = folk.H; height = folk.ground.height
    if "bones" not in _A: _A["bones"] = [str(x) for x in np.load(folk.SHARE + "folk_climb_1_gait.npz")["bones"]]
    if "way" not in _A: _A["way"] = {k: climb_way(G[k], k) for k in (1, 2)}
    for k in (1, 2): c = CLIMB[k]; G[k].go(t, [B(a=c[0], e=c[5])], LIFE[k], _A["way"][k])
    show = {k: [B(a=v[0], b=v[1], c=v[2], e=v[3], into=[HIDE, *[pol(*p) for p in ROUND[::-1]], pol(225., 8.6), *([pol(200., 9.0)] if k == 4 else [])], out=[*([pol(200., 9.0)] if k == 4 else []), pol(225., 8.6), *[pol(*p) for p in ROUND], HIDE])] for k, v in HELPS.items()}
    for k in (3, 4): G[k].go(t, show[k], LIFE[k])
    for k in (1, 2):
        h = next(x for x in HELP if HELP[x][2] == k); f0, f1, f2, f3 = T_ROPE[k]; c, w, m = CLIMB[k], G[k], G[h]; A = np.array(w.col["anchor"]) + [*pol(SPOT[k][0], .10), 0.]; foot = _A["way"][k](c[1]); Gd = np.array([*pol(SPOT[k][0], np.hypot(*foot[:2]) - .21), 0.]); Gd[2] = height(*Gd[:2]) + .02; coil = m.at + .46 * np.array([math.sin(math.radians(m.az + 6)), math.cos(math.radians(m.az + 6))]); coil = np.array([*coil, height(*coil) + .02]); Sd = np.array([math.cos(math.radians(SPOT[k][0])), -math.sin(math.radians(SPOT[k][0])), 0.]) * (1 if k == 1 else -1); Gs = Gd + Sd * .48; Gs[2] = height(*Gs[:2]) + .02
        def line(s):
            f = ss(f0, f1, s) if s < 40.4 else 1 - ss(f2, f3, s)
            if c[1] <= s <= c[4]: P0 = w.now(w.col["attach"], _A["way"][k](s), LIFE[k], s, "pelvis")
            else: u = (Gd[2] + 1.0 - A[2]) / (Gd[2] - A[2]); P0 = A + (Gd - A) * u
            x = show[h][0]; near = 1 - ss(0., 2.0, m.where(min(max(s, x["a"]), x["e"]), x)[5]); q = (*m.at, m.az, 0., 0., 0.); H1, H0 = (m.now(m.col[n], q, LIFE[h], s, "hand_" + b) for n, b in (("h1", "r"), ("h0", "l"))); H1, H0, C = (y + (z_ - y) * near for y, z_ in ((Gs + [0, 0, .45], H1), (Gs + [0, 0, .2], H0), (Gs, coil))); th = np.linspace(0, 6 * math.pi, 44); rr = .15 + .07 * np.sin(th * .43 + k); K = C + np.stack([rr * np.cos(th) + .07 * np.sin(th * .29), rr * np.sin(th) * .8 + .05 * np.cos(th * .37 + k), .010 * th / math.pi], 1)
            mid = H0 * [.9, .9, .10] + K[0] * [.1, .1, .90]; u = np.linspace(0, 1, 12)[:, None]; L = np.concatenate([A + (P0 - A) * np.linspace(0, 1, 14)[:-1, None], tail(P0, H1, side=Sd * (.35 + .65 * near) * .70 * (1 - ss(1.15, 1.75, P0[2] - Gd[2])), near=near)[:-1], [H1], (1 - u) ** 2 * H0 + 2 * u * (1 - u) * mid + u * u * K[0], K[1:]]); D = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]; n = len(L); e = np.minimum(D, D[-1] * f + 1e-4 * np.arange(n)); return np.stack([np.interp(e, D, L[:, i]) for i in range(3)], 1)
        X = [line(s) for s in (t - H, t, t + H)]; th = np.arange(6) * math.pi / 3
        def skin_(P): T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; a = np.cross(T, [.31, .95, .05]); a /= np.linalg.norm(a, axis=1)[:, None] + 1e-9; b = np.cross(T, a); return (P[:, None] + .0075 * (np.cos(th)[None, :, None] * a[:, None] + np.sin(th)[None, :, None] * b[:, None])).reshape(-1, 3)
        V = [skin_(x) for x in X]; o = _A.get(("rope", k))
        if o is None:
            import folk_lib as L, folk_mats as MT
            n = len(X[1]); o = _A["rope", k] = L.mesh(f"folk_climb_rope{k}", V[1], [[i * 6 + j, i * 6 + (j + 1) % 6, (i + 1) * 6 + (j + 1) % 6, (i + 1) * 6 + j] for i in range(n - 1) for j in range(6)], [MT.cloth(f"folk_climb_rope{k}", ((.56, .50, .38), (.52, .33, .20))[k - 1], dust=.1, weave=300.)], col=folk._c["folk_climb"])
        folk.set_points(o, V[1], (V[2] - V[0]) / 2 * folk.bpy.context.scene.render.fps); o.hide_render = t < f0 or t > f3


# --- today -----------------------------------------------------------------------------------------------------------------------------------
from folk_today import R, rail_r
EAST, WEST = (12, 11, 9, 7, 8, 6, 10, 5, 4, 3, 2, 1, 20), (13, 14, 15, 16, 17, 18, 19)          # who comes from which side, the one with the longest way first
COME = {**{k: 40.24 + .088 * i for i, k in enumerate(EAST)}, **{k: 40.32 + .155 * i for i, k in enumerate(WEST)}}      # second at which everyone stands


def way_in(k):
    """from outside the picture along the path round the fence, then in to the place"""
    q = R[k]; e = k in EAST; sg = -1 if e else 1; az = q["az"]; ln = lambda a, r=3.3: tuple(pol(a, float(rail_r(a)) + r)); start = (31., -8.) if e else (-31., -9.)
    A = [a for a in ((132., 146., 158., 168.) if e else (232., 214., 201., 193.)) if (az - a) * -sg > 5]; return [start, *[ln(a) for a in A], ln(az + sg * 3., max(q["r"] + .6, min(3.3, q["r"] + 1.5)))]


SHOWS = {k: [B(a=COME[k] - .27, b=COME[k], c=99., e=100., into=way_in(k))] for k in COME}
LIVE = {1: [("look", [(42.0, 0), (42.5, 1), (43.3, 1), (43.8, 0)])], 2: [("low", [(41.55, 1), (42.05, 0)])], 3: [("point", [(41.45, 0), (41.85, 1), (42.7, 1), (43.2, 0)])], 4: [("sway", [(42.3, 0), (43.1, 1)])], 5: [("look", [(41.7, 0), (42.15, 1), (43.5, 1), (44.0, 0)])],
        7: [("sway", [(41.9, 0), (42.6, 1)])], 8: [("point", [(42.1, 0), (42.5, 1), (43.3, 1), (43.7, 0)])], 9: [("look", [(41.2, 0), (41.6, 1), (42.2, 1), (42.6, 0)])], 10: [("low", [(41.0, 1), (41.45, 0)])], 11: [("look", [(41.35, 0), (41.75, 1), (42.5, 1), (43.0, 0)])], 12: [("low", [(41.25, 1), (41.65, 0), (43.0, 0), (43.5, 1)])],
        13: [("look", [(42.4, 0), (43.0, 1)])], 14: [("low", [(41.9, 1), (42.4, 0)])], 15: [("low", [(42.9, 0), (43.4, 1)])], 16: [("sway", [(41.8, 0), (42.5, 1)])], 17: [("look", [(41.5, 0), (42.0, 1), (42.9, 1), (43.4, 0)])], 18: [("look", [(42.0, 0), (42.4, 1), (43.6, 1), (44.0, 0)])], 19: [("point", [(42.35, 0), (42.75, 1), (43.6, 1), (44.1, 0)])], 20: [("look", [(42.7, 0), (43.2, 1)])]}
T_SIGN = 38.95                                                          # the sign stands outside the picture then and slides into it as the camera draws back


def visitors(t):
    folk = sys.modules["folk"]; on = t >= T_SIGN; G = bring("folk_today", "today", sorted(R), on)
    if not G: return
    q = folk.bpy.data.collections.get("folk_today_fence")
    if q and q.hide_render == folk.FENCE: q.hide_render = q.hide_viewport = not folk.FENCE
    for k, w in G.items(): w.go(t, SHOWS[k], LIVE.get(k))


def film(t):
    try: climbers(t)
    finally: visitors(t)
