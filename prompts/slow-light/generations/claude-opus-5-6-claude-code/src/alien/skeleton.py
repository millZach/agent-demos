"""Bones and skin weights of the listener, worked out from the sculpt. Centimetres in the resting (bind) pose. Writes bones.json, which pose.py reads."""
import json
from kit import *
from body import SHOULDER, ELBOW, WRIST, HIP, KNEE, HOCK, TOE, NECK, EYES, D1, UPPER, X_H, Y_H, Z_H, R_H, to_hand, from_hand
from arm import JOINTS, FORE, UPS
from head import HUB, EYE, E_AX, Halo
B = {}                                                                         # name: (parent, head, tail)
def add(n, par, h, t): B[n] = (par, np.asarray(h, float), np.asarray(t, float))
add("root", None, (0, 0, 0), (0, 25, 0)); add("hips", "root", (0, -18, 143), (0, -18, 153)); add("spine1", "hips", (0, -17.8, 153), (0, -17, 169)); add("spine2", "spine1", (0, -17, 169), (0, -16.6, 187)); add("chest", "spine2", (0, -16.6, 187), (0, -17.6, 218))
add("breath", "chest", (0, -16, 196), (0, -2, 196)); NK = [(0, -17.8, 219), (0, -16.6, 233), (0, -14.2, 246), (0, -11.6, 259), (0, -9.6, 270)]
for i in range(4): add(f"neck{i + 1}", f"neck{i}" if i else "chest", NK[i], NK[i + 1])
add("throat", "neck3", (0, -9.5, 250), (0, -3, 250)); HEAD0 = A(0, -9.6, 270); add("head", "neck4", HEAD0, HEAD0 + A(0, 6, 27))
add("jaw", "head", EYES + A(0, -2, -12), EYES + A(0, 10, -18.4)); add("lip_lo", "jaw", EYES + A(0, 8.5, -17), EYES + A(0, 11.8, -17.8))
for sd, n in ((1, "R"), (-1, "L")):
    F = A(sd, 1, 1); add(f"clav_{n}", "chest", A(3, -14, 217) * F, SHOULDER * F); add(f"arm1_{n}", f"clav_{n}", SHOULDER * F, lerp(SHOULDER, ELBOW, .5) * F); add(f"arm2_{n}", f"arm1_{n}", SHOULDER * F, ELBOW * F); W = lambda q: from_hand(np.asarray(q, float)) * F
    add(f"fore1_{n}", f"arm2_{n}", ELBOW * F, W((0, 0, -40))); add(f"fore2_{n}", f"fore1_{n}", W((0, 0, -40)), W((0, 0, -19))); add(f"fore3_{n}", f"fore2_{n}", W((0, 0, -19)), W((0, 0, 0))); add(f"hand_{n}", f"fore3_{n}", WRIST * F, W((0, 0, 12)))
    for d, J in JOINTS.items():
        for k in range(3): add(f"{d}_{k + 1}_{n}", f"{d}_{k}_{n}" if k else f"hand_{n}", W(J[k]), W(J[k + 1]))
    add(f"thigh_{n}", "hips", HIP * F, KNEE * F); add(f"shank_{n}", f"thigh_{n}", KNEE * F, HOCK * F); add(f"meta_{n}", f"shank_{n}", HOCK * F, TOE * F); add(f"toes_{n}", f"meta_{n}", TOE * F, TOE * F + A(0, 14, -4))
    E = EYES + EYE * F; X = E_AX * (A(-1, 1, 1) if sd < 0 else 1); add(f"eye_{n}", "head", E, E + X[1] * 5); add(f"lid_up_{n}", "head", E, E + X[1] * 4 + X[2] * 2); add(f"lid_lo_{n}", "head", E, E + X[1] * 4 - X[2] * 2); add(f"haw_{n}", "head", E, E + X[1] * 3 - X[0] * 2); add(f"brow_{n}", "head", EYES + A(4, 2, 6) * F, EYES + A(8, 1, 5) * F)
    add(f"lip_up_{n}", "head", EYES + A(1.2, 9, -14) * F, EYES + A(1.3, 13, -16) * F); add(f"nose_{n}", "head", EYES + A(1.6, 11, -12) * F, EYES + A(2.2, 13, -12) * F)
    H = Halo(sd); H.root = EYES + H.hub
    for i, (a, R) in enumerate(zip(H.ang, H.R)):
        q = A(.0, .33, .68, 1.0) * R; x, z = q * math.cos(a), q * math.sin(a); y = H.dish(x, z, np.maximum(q, 1e-3), np.full(4, a)); pts = H.root + np.stack([x * sd, y, z], 1); pts[0] = H.root
        for k in range(3): add(f"ray{i + 1}{'abc'[k]}_{n}", f"ray{i + 1}{'abc'[k - 1]}_{n}" if k else "head", pts[k], pts[k + 1])
NAMES = list(B); IDX = {n: i for i, n in enumerate(NAMES)}
_K = dict(SHOULDER=SHOULDER, ELBOW=ELBOW, WRIST=WRIST, HIP=HIP, KNEE=KNEE, HOCK=HOCK, TOE=TOE, EYES=EYES, EYE=EYE, E_AX=E_AX, D1=D1, X_H=X_H, Y_H=Y_H, Z_H=Z_H, R_H=R_H, UPPER=UPPER, FORE=FORE); _l = lambda v: np.round(v, 7).tolist() if isinstance(v, np.ndarray) else v
_t = json.dumps(dict(k={k: _l(v) for k, v in _K.items()}, bones=[(n, p, _l(h), _l(t)) for n, (p, h, t) in B.items()], rays={"R": _l(Halo(1).ang), "L": _l(Halo(-1).ang)}, joints={k: _l(v) for k, v in JOINTS.items()}, ups={k: _l(np.asarray(v, float)) for k, v in UPS.items()}))
if not (HERE / "bones.json").exists() or (HERE / "bones.json").read_text() != _t: (HERE / "bones.json").write_text(_t)
from pose import POSES, STAND, app, eye_point, m4, mix, pose, rot                 # after the table is written

# ---------- skin weights ----------
class Weights:
    """Collects up to a few bones for each point; what is left over goes to `rest`."""
    def __init__(s, n): s.n = n; s.w = {}
    def put(s, bone, w): s.w[bone] = s.w.get(bone, 0) + w
    def table(s, keep=6):
        names = list(s.w); W = np.stack([np.clip(s.w[k], 0, None) for k in names], 1).astype(np.float32); o = np.argsort(-W, 1)[:, :keep]; w = np.take_along_axis(W, o, 1); w /= np.maximum(w.sum(1, keepdims=True), 1e-9); return np.array([IDX[k] for k in names], np.int32)[o], w
def _beyond(P, J, n, half): return smooth(-half, half, (P - J) @ unit(n))
def hats(x, c):
    """Smooth shares of neighbouring stations c (rising)."""
    c = np.asarray(c, float); out = []
    for i in range(len(c)): up = smooth(c[i - 1], c[i], x) if i else np.ones_like(x); dn = 1 - smooth(c[i], c[i + 1], x) if i + 1 < len(c) else np.ones_like(x); out.append(np.minimum(up, dn))
    return out
def body_weights(P, arm):
    n = len(P); W = Weights(n); sd = np.where(P[:, 0] >= 0, 1, -1); R = P.copy(); R[:, 0] = np.abs(R[:, 0]); isR = P[:, 0] >= 0
    def put(b, w): W.put(b + "_R", np.where(isR, w, 0)); W.put(b + "_L", np.where(isR, 0, w))
    t = (R - SHOULDER) @ D1; r = np.linalg.norm(R - SHOULDER - t[:, None] * D1, axis=1); q = to_hand(R); top = smooth(-1.5, 4.5, (R - SHOULDER) @ Y_H); armw = lerp(smooth(-6, 8, t), smooth(-15.5, 15, t), top) * smooth(lerp(11.5, 13.5, top), lerp(6.4, 8.0, top), r);          # over the shoulder the bend spreads up into the neck's muscle and down the cap, or a raised arm leaves a notch there
    armw = np.where((q[:, 2] > -50) & (np.abs(q[:, 0]) < 17) & (np.abs(q[:, 1]) < 15), 1.0, armw)          # further down: between the thighs the skin stays with the hips, or it tears wide open in the squat at the pool
    fore = _beyond(R, ELBOW, D1 + Z_H, 5.0) * armw; up = armw - fore; tw = smooth(6, 50, t); put("arm1", up * (1 - tw)); put("arm2", up * tw); z = q[:, 2]; hand = smooth(-3.4, 2.0, z) * fore; f = fore - hand; a, b, c = hats(z, (-50, -28, -7)); put("fore1", f * a); put("fore2", f * b); put("fore3", f * c)
    m = hand > 0; H = q[m]; hw = hand[m]; D = {k: arm.dig[k](H) for k in arm.dig}; pal = arm.palm(H); left = hw.copy(); out = {}
    def digit(k, share, half0):
        J = arm.J[k]; g = smooth(-half0, half0, (H - J[0]) @ unit(J[1] - J[0])) * share; b1 = smooth(-1.15, 1.15, (H - J[1]) @ unit(unit(J[1] - J[0]) + unit(J[2] - J[1]))); b2 = smooth(-.95, .95, (H - J[2]) @ unit(unit(J[2] - J[1]) + unit(J[3] - J[2]))); return g * (1 - b1), g * b1 * (1 - b2), g * b1 * b2
    s1 = smooth(-1.3, 1.3, D["f2"] - D["f1"]); reach = lambda k, o: smooth(-1.0, 1.4, np.minimum(pal, np.minimum(D["f1"], D["f2"])) - D[k] + o)
    out["t1"] = digit("t1", reach("t1", 0), 1.8); out["t2"] = digit("t2", reach("t2", 0), 1.8); th = sum(out["t1"]) + sum(out["t2"]); th = np.clip(th, 0, 1); out["f1"] = digit("f1", s1 * (1 - th), 1.7); out["f2"] = digit("f2", (1 - s1) * (1 - th), 1.7)
    for k, ws in out.items():
        for i, w in enumerate(ws): e = np.zeros(n); e[m] = w * hw; left -= w * hw; put(f"{k}_{i + 1}", e)
    e = np.zeros(n); e[m] = np.clip(left, 0, None); put("hand", e)
    leg = smooth(152, 128, R[:, 2] + .35 * R[:, 0]) * (1 - armw); leg = leg * (1 - .96 * np.exp(-(R[:, 0] / 5.2) ** 2) * smooth(106, 116, R[:, 2])); k = _beyond(R, KNEE, KNEE - HIP + HOCK - KNEE, 5.5); h = _beyond(R, HOCK, unit(HOCK - KNEE) + unit(TOE - HOCK), 3.4); o = _beyond(R, TOE + A(0, 1.5, 0), (0, 1, -.4), 3.0); side = smooth(-2.5, 2.5, P[:, 0])
    k = np.where(R[:, 2] > 115, 0, k); h = np.where(R[:, 2] > 60, 0, h); o = np.where(R[:, 2] > 20, 0, o); L = {"thigh": leg * (1 - k), "shank": leg * k * (1 - h), "meta": leg * k * h * (1 - o), "toes": leg * k * h * o}
    for b, w in L.items(): W.put(b + "_R", w * side); W.put(b + "_L", w * (1 - side))
    tr = np.clip(1 - armw - leg, 0, 1); cl = smooth(3, 16, R[:, 0]) * smooth(196, 212, R[:, 2]) * smooth(236, 222, R[:, 2]) * tr; put("clav", cl * .75); tr = tr - cl * .75
    st = hats(P[:, 2], (147, 161, 178, 202, 226, 239.5, 252.5, 264.5, 273)); br = np.exp(-(((P - A(0, -8, 194)) / A(17, 14, 17)) ** 2).sum(1)) * .55; tb = np.exp(-((P[:, 2] - 250) / 9) ** 2) * smooth(-9, -5.5, P[:, 1]) * smooth(5, 2, R[:, 0]) * .5
    for b, w in zip(("hips", "spine1", "spine2", "chest", "neck1", "neck2", "neck3", "neck4", "head"), st):
        v = w * tr
        if b == "chest": W.put("breath", v * br); v = v * (1 - br)
        if b in ("neck2", "neck3", "neck4"): W.put("throat", v * tb); v = v * (1 - tb)
        W.put(b, v)
    return W.table()
def halo_weights(H, uv):
    """The halo sheet: bends near its root, slides over the skull further out."""
    W = Weights(len(uv)); nm = "R" if H.side > 0 else "L"; u, _, _, r = uv.T; on = smooth(4.5, 9.5, r); q = r / np.interp(u, np.arange(H.n), H.R[H.aP]); a, b = smooth(.25, .41, q), smooth(.60, .76, q); i0 = np.clip(np.floor(u).astype(int), 0, H.n - 2); f = smooth(0, 1, u - i0)
    for j in range(H.n):
        w = (np.where(i0 == j, 1 - f, 0) + np.where(i0 + 1 == j, f, 0)) * on
        for k, s in zip("abc", (1 - a, a * (1 - b), a * b)): W.put(f"ray{H.aP[j] + 1}{k}_{nm}", w * s)
    W.put("head", 1 - on); return W.table()
def head_weights(P, head):
    """P in the head's own frame (eyes at the origin)."""
    n = len(P); W = Weights(n); left = np.ones(n); put = lambda b, w: (W.put(b, w * left), left.__imul__(1 - w))
    for H in head.halo:
        nm = "R" if H.side > 0 else "L"; x, z, r, th = H.polar(P); y = P[:, 1] - H.hub[1]; far = np.abs(y - H.dish(x, z, r, th)); on = smooth(2.4, 1.2, far) * smooth(4.5, 9.5, r) * (P[:, 0] * H.side > -.25) * (bs2(x, z, H.sd, H.g0[0], H.g0[1], H.gh) < 1.0) * smooth(.25, -.35, head.base0(P) * 0 + (.9 - head.form(P)))     # only skin that has left the head
        q = r / 36; seg = [1 - smooth(.26, .42, q), smooth(.26, .42, q) * (1 - smooth(.60, .76, q)), smooth(.60, .76, q)]; u = H.ray_u(th); i0 = np.clip(np.floor(u).astype(int), 0, H.n - 2); f = smooth(0, 1, u - i0)
        for j in range(H.n):
            ray = H.aP[j]; w = np.where(i0 == j, 1 - f, 0) + np.where(i0 + 1 == j, f, 0)
            for k in range(3): W.put(f"ray{ray + 1}{'abc'[k]}_{nm}", w * seg[k] * on * left)
        left *= 1 - on
    for sd, nm in ((1, "R"), (-1, "L")):
        l, r, az, el = head.eye_frame(P, sd); t, up, lo = head.lid_edges(az); fr = smooth(-.6, .6, l[:, 1]) * smooth(4.2, 2.9, r) * smooth(-86, -62, az) * smooth(84, 60, az); mid = (up + lo) / 2; W.put(f"lid_up_{nm}", fr * smooth(44, 4, el - up) * (el > mid) * left); W.put(f"lid_lo_{nm}", fr * smooth(34, 3, lo - el) * (el <= mid) * left); left = left * (1 - fr * np.where(el > mid, smooth(44, 4, el - up), smooth(34, 3, lo - el)))
        F = A(sd, 1, 1); g = lambda c, s_: np.exp(-(((P - A(*c) * F) / A(*s_)) ** 2).sum(1)); w = .8 * g((6.2, 1.5, 6.0), (3.2, 3.5, 1.9)); W.put(f"brow_{nm}", w * left); left = left * (1 - w); w = np.minimum(.95, 1.15 * g((1.15, 12.0, -15.3), (1.2, 2.4, 1.7))) * smooth(-17.0, -16.5, P[:, 2]) * smooth(-.35, .35, P[:, 0] * sd); W.put(f"lip_up_{nm}", w * left); left = left * (1 - w); w = .9 * g((1.45, 11.7, -11.7), (.6, 1.6, 1.4)); W.put(f"nose_{nm}", w * left); left = left * (1 - w)
    ax = np.abs(P[:, 0]); zm = np.interp(ax, [0, .8, 2.0, 3.2, 4], [-16.5, -16.7, -16.62, -15.9, -15.2]); z = P[:, 2] + EYES[2]; nk = smooth(-.5, 2.0, head.base0(P) - head.stub(P)); up4 = 1 - smooth(264.5, 273, z); n3 = 1 - smooth(252.5, 264.5, z); W.put("neck3", nk * n3 * left); W.put("neck4", nk * np.clip(up4 - n3, 0, 1) * left); left = left * (1 - nk * up4); low = smooth(.12, -.12, P[:, 2] - zm) * smooth(4.5, 8.6, P[:, 1]); lp = low * smooth(7.6, 10.2, P[:, 1]) * smooth(-19.4, -17.6, P[:, 2]); W.put("lip_lo", .8 * lp * left); W.put("jaw", (low - .8 * lp) * left); left = left * (1 - low); W.put("head", left); return W.table()
def skin(P, table, M):
    I, w = table; T = np.stack([M[n] for n in NAMES]); out = np.zeros_like(P)
    for k in range(I.shape[1]): m = T[I[:, k]]; out += w[:, k:k + 1] * (np.einsum("nij,nj->ni", m[:, :3, :3], P) + m[:, :3, 3])
    return out
