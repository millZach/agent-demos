"""dg30_body.py: anatomy of the flying border collie. Modelled bone by bone in the standing pose (rest), put together in the middle of the flight (bind, step K0), so that skin bends little.
shared by dg30_build.py.  units metres, dog frame: x right, y forward, z up"""
import numpy as np
from scipy.spatial import cKDTree
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import map_coordinates
B = np.load("/root/collie/cache/dg30_source/work/dg30_bones.npz"); BN = [str(b) for b in B["bones"]]; BI = {b: i for i, b in enumerate(BN)}; REST = B["rest"]; Q0, R0 = B["Q"][int(B["i0"])], B["R"][int(B["i0"])]; JN = [str(b) for b in B["J"]]; RA = {n: B["restall"][i] for i, n in enumerate(JN)}
HX, H0 = B["HX"], B["H"]; NB = len(BN); A = lambda *x: np.array(x, float); nrm = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
sm = lambda x: (lambda q: q * q * (3 - 2 * q))(np.clip(x, 0, 1))
def to_bind(x, w):
    """points x (n,3) in the standing pose with bone shares w (n,NB) -> bind pose"""
    x = np.atleast_2d(x); y = np.einsum("bij,nbj->nbi", R0, x[:, None] - REST[None]) + Q0[None]; return np.einsum("nb,nbi->ni", w, y)
def vec_bind(v, w): v = np.atleast_2d(v); return nrm(np.einsum("nb,nbi->ni", w, np.einsum("bij,nj->nbi", R0, v)))
def bw(**k):
    w = np.zeros(NB)
    for b, x in k.items(): w[BI[b]] = x
    return w
hd = lambda a, b, c: H0 + HX @ A(a, b, c)
class Loft:
    """soft tube through stations: middle points, four radii (side +, side -, up, down), bone shares; everything given in the standing pose"""
    def __init__(s, name, pts, rad, W, up, group="body", k=.008, n=90, tail=None):
        pts, rad, W = np.array(pts, float), np.array(rad, float), np.array(W, float); W = np.broadcast_to(W, (len(pts), NB)) if W.ndim == 1 else W; up = np.broadcast_to(np.array(up, float), (len(pts), 3)); P = to_bind(pts, W); U = vec_bind(up, W)
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; l = l / l[-1]; q = np.linspace(0, 1, n); s.q = q
        f = lambda Y: PchipInterpolator(l, Y, axis=0)(q); s.P, s.R, s.U, s.W = f(P), np.maximum(f(rad), 2e-4), nrm(f(U)), f(W); s.T = nrm(np.gradient(s.P, axis=0)); s.U = nrm(s.U - (s.U * s.T).sum(1, keepdims=True) * s.T); s.S = np.cross(s.T, s.U); s.name, s.group, s.k = name, group, k; s.kd = cKDTree(s.P); s.len = np.linalg.norm(np.diff(s.P, axis=0), axis=1).sum()
        m = s.R.max() + .03; s.lo, s.hi = s.P.min(0) - m, s.P.max(0) + m
    def coords(s, X):
        _, i = s.kd.query(X, workers=2); h = s.len / (len(s.q) - 1); u = i.astype(float)
        for _ in range(4): j = np.minimum(u.astype(int), len(s.q) - 2); f = (u - j)[:, None]; mix = lambda Y: Y[j] * (1 - f) + Y[j + 1] * f; d = X - mix(s.P); u = np.clip(u + np.clip((d * mix(s.T)).sum(1) / h, -.8, .8), 0, len(s.q) - 1)
        j = np.minimum(u.astype(int), len(s.q) - 2); f = (u - j)[:, None]; mix = lambda Y: Y[j] * (1 - f) + Y[j + 1] * f; d = X - mix(s.P); T, U, S, R = mix(s.T), mix(s.U), mix(s.S), mix(s.R); return u / (len(s.q) - 1), (d * T).sum(1), (d * S).sum(1), (d * U).sum(1), R, j, f[:, 0]
    def d(s, X):
        q_, a, x, y, R, _, _ = s.coords(X); s._u = (q_,); rx, ry = np.where(x > 0, R[:, 0], R[:, 1]), np.where(y > 0, R[:, 2], R[:, 3]); u, *_ = s._u; end = (u <= 0) | (u >= 1); ra = np.minimum(rx, ry) * .9; a = np.where(end, a, 0); k0 = np.sqrt((x / rx) ** 2 + (y / ry) ** 2 + (a / ra) ** 2 + 1e-9); k1 = np.sqrt((x / rx ** 2) ** 2 + (y / ry ** 2) ** 2 + (a / ra ** 2) ** 2 + 1e-9); e = np.where(k0 < .35, -np.minimum(rx, ry) * (1 - k0), k0 * (k0 - 1) / k1); return e
class Ell:
    def __init__(s, name, c, r, w, ax=None, group="body", k=.008, sub=False):
        w = np.array(w, float); ax = np.eye(3) if ax is None else np.array(ax, float); s.c = to_bind(c, w[None])[0]; M = np.einsum("b,bij->ij", w, R0); s.ax = nrm((M @ ax).T).T; s.r = np.array(r, float); s.W = w; s.name, s.group, s.k, s.sub = name, group, k, sub; m = s.r.max() + .03; s.lo, s.hi = s.c - m, s.c + m
    def d(s, X): y = (X - s.c) @ s.ax; k0 = np.sqrt(((y / s.r) ** 2).sum(1) + 1e-9); k1 = np.sqrt(((y / s.r ** 2) ** 2).sum(1) + 1e-9); return np.where(k0 < .35, -s.r.min() * (1 - k0), k0 * (k0 - 1) / k1)
C = []
# ------------------------------------------------------------------ trunk, neck
ty = [-.112, -.104, -.086, -.050, .000, .055, .115, .185, .260, .335, .395, .436, .461, .476]; top = [.452, .468, .484, .497, .501, .498, .495, .495, .498, .502, .497, .478, .452, .425]; bot = [.420, .394, .372, .356, .352, .345, .320, .284, .257, .245, .254, .281, .317, .360]; hw = [.012, .027, .039, .0485, .0505, .0480, .0525, .0635, .0710, .0715, .0660, .0560, .0405, .016]
def tw(y): h, m, s1 = 1 - sm((y + .02) / .13), 0, sm((y - .07) / .14); w = np.zeros(NB); w[BI["Hips"]] = h; w[BI["Spine1"]] = s1; w[BI["Spine"]] = max(0, 1 - h - s1); return w / w.sum()
cz = [b + .57 * (t - b) for t, b in zip(top, bot)]
C.append(Loft("trunk", [(0, y, c) for y, c in zip(ty, cz)], [(h, h, t - c, c - b) for h, t, c, b in zip(hw, top, cz, bot)], [tw(y) for y in ty], (0, 0, 1), k=.0065))
nw = [bw(Spine1=1), bw(Spine1=.6, Neck=.4), bw(Neck=1), bw(Neck=.8, Head=.2), bw(Neck=.4, Head=.6)]
C.append(Loft("neck", [(0, .325, .425), (0, .385, .432), (.001, .435, .441), (.002, .490, .458), (.004, .552, .478)], [(.052, .052, .050, .096), (.053, .053, .052, .092), (.0510, .0510, .050, .078), (.0475, .0475, .047, .062), (.042, .042, .040, .044)], nw, (0, -.2, 1), k=.0065))
# ------------------------------------------------------------------ legs
def seg(b, j, e): j, e = np.array(RA[j]), np.array(RA[e]); m = nrm(e - j); f = nrm(A(0, 1, 0) - m * m[1]); return j, m, f, np.linalg.norm(e - j)
def limb(name, bone, j, e, st, group="body", k=.007, W=None):
    """st: (share along, forward offset, side offset outwards, radius out, in, front, back)"""
    o, m, f, L = seg(bone, j, e); x = -1 if bone.startswith("Left") else 1; out = nrm(np.cross(m, f)); out = out * np.sign(out[0] * x); P = [o + m * L * a + f * b + out * c for a, b, c, *_ in st]
    w = [np.eye(NB)[BI[bone]]] * len(st) if W is None else W; lo = Loft(name, P, [(r[3], r[4], r[5], r[6]) for r in st], w, f, group, k); S = lo.S[0] @ vec_bind(out, np.eye(NB)[BI[bone]][None])[0]
    if S < 0: lo.R = lo.R[:, [1, 0, 2, 3]]
    C.append(lo); return lo
TOE = {}; PADS = []; CLAWS = []
for sd, x in (("Left", -1), ("Right", 1)):
    e_ = np.eye(NB); mix = lambda a, b, t: e_[BI[a]] * (1 - t) + e_[BI[b]] * t; S = sd
    # shoulder blade under loose skin, upper arm with the triceps behind it, elbow
    C.append(Loft(S + "blade", [(x * .036, .335, .466), (x * .054, .370, .435), (x * .070, .408, .388), (x * .080, .436, .348)], [(.018, .018, .036, .038), (.020, .020, .042, .048), (.022, .022, .038, .050), (.021, .021, .028, .036)], [bw(Spine1=1) * .5 + e_[BI[S + "Shoulder"]] * .5, e_[BI[S + "Shoulder"]], mix(S + "Shoulder", S + "Arm", .4), mix(S + "Shoulder", S + "Arm", .8)], (0, 1, 0), k=.0065))
    U = S + "Arm"; limb(U, U, U, S + "ForeArm", [(-.10, -.004, -.004, .021, .021, .046, .062), (.12, -.006, -.002, .0210, .0215, .044, .066), (.40, -.006, -.002, .0200, .0205, .036, .058), (.70, -.003, -.001, .0180, .0180, .027, .044), (.92, 0, 0, .0175, .0180, .0205, .030), (1.05, 0, 0, .015, .015, .016, .021)], k=.006, W=[mix(S + "Shoulder", U, .6)] + [e_[BI[U]]] * 5)
    o, m, f, L = seg(U, U, S + "ForeArm"); C.append(Loft(S + "web", [(x * .018, .318, .300), (x * .046, .366, .304), o + m * L * .52 - f * .034 - A(x * .016, 0, 0), o + m * L * .96 - f * .020 - A(x * .010, 0, 0)], [(.010, .010, .026, .026), (.014, .014, .046, .044), (.016, .016, .040, .038), (.013, .013, .024, .022)], [bw(Spine1=1), bw(Spine1=.6) + e_[BI[U]] * .4, e_[BI[U]], e_[BI[U]]], (0, 1, .2), k=.014))
    C.append(Loft(S + "webtop", [(x * .046, .372, .420), (x * .058, .404, .388), (x * .070, .430, .356), o + m * L * .34 + f * .006 - A(x * .006, 0, 0)], [(.018, .018, .030, .036), (.021, .021, .030, .040), (.023, .023, .030, .044), (.021, .021, .026, .038)], [bw(Spine1=1), bw(Spine1=.5) + e_[BI[U]] * .5, bw(Spine1=.12) + e_[BI[U]] * .88, e_[BI[U]]], (0, 1, .2), k=.014))
    F = S + "ForeArm"; limb(F, F, F, S + "Hand", [(-.07, -.006, 0, .013, .013, .012, .016), (.06, -.001, 0, .0170, .0162, .0175, .0205), (.22, .000, 0, .0168, .0152, .0182, .0190), (.45, .0005, 0, .0128, .0120, .0142, .0146), (.70, 0, 0, .0098, .0094, .0110, .0116), (.88, 0, 0, .0116, .0112, .0112, .0118), (1.0, 0, 0, .0138, .0134, .0120, .0130), (1.10, 0, 0, .012, .012, .011, .011)], k=.005)
    o, m, f, L = seg(F, F, S + "Hand"); C.append(Loft(S + "olecranon", [o + f * -.006, o - f * .021 - m * .016], [(.0125,) * 4, (.0085,) * 4], e_[BI[F]] * .5 + e_[BI[U]] * .5, (1, 0, 0), k=.006)); C.append(Loft(S + "tendonF", [o + m * L * .30 - f * .017, o + m * L * .70 - f * .0140, o + m * L * .95 - f * .0145], [(.0050,) * 4, (.0036,) * 4, (.0045,) * 4], e_[BI[F]], (1, 0, 0), k=.0025)); C.append(Loft(S + "tendonE", [o + m * L * .35 + f * .0165, o + m * L * .72 + f * .0118, o + m * L * 1.0 + f * .0110], [(.0045,) * 4, (.0030,) * 4, (.0030,) * 4], e_[BI[F]], (1, 0, 0), k=.0025))
    # thigh: broad flat muscle, hamstrings from the sit bone, knee cap, calf, tendon to the heel
    T = S + "UpLeg"; limb(T, T, T, S + "Leg", [(-.22, -.004, -.012, .016, .017, .032, .038), (.05, -.004, -.002, .0195, .019, .046, .050), (.35, -.006, .001, .0190, .0175, .042, .049), (.65, -.004, .002, .0170, .0155, .033, .036), (.90, .000, 0, .0180, .0165, .0222, .026), (1.05, .000, 0, .0150, .0150, .0150, .0190)], k=.015, W=[bw(Hips=.7) + e_[BI[T]] * .3] + [e_[BI[T]]] * 5)
    o, m, f, L = seg(T, T, S + "Leg"); C.append(Loft(S + "flank", [(x * .022, .085, .392), (x * .040, .048, .366), o + m * L * .66 + f * .026, o + m * L * .92 + f * .014], [(.006, .006, .018, .018), (.009, .009, .026, .024), (.010, .010, .020, .022), (.010, .010, .014, .014)], [bw(Spine=1), bw(Spine=.5) + e_[BI[T]] * .5, e_[BI[T]], e_[BI[T]]], (1, 0, 0), k=.012))
    G = S + "Leg"; o, m, f, L = seg(G, G, S + "Foot"); C.append(Loft(S + "hams", [(x * .030, -.100, .424), (x * .048, -.106, .372), (x * .066, -.072, .300), o + m * L * .30 - f * .020], [(.0145, .0145, .020, .020), (.0165, .0165, .023, .023), (.0125, .0125, .020, .020), (.009,) * 4], [bw(Hips=.8) + e_[BI[T]] * .2, e_[BI[T]], e_[BI[T]], e_[BI[G]]], (0, 1, 0), k=.012))
    limb(G, G, G, S + "Foot", [(-.06, .002, 0, .015, .015, .016, .018), (.06, .002, 0, .0190, .0175, .0220, .0250), (.24, .001, 0, .0165, .0150, .0195, .0245), (.46, 0, 0, .0115, .0108, .0132, .0155), (.70, 0, 0, .0086, .0084, .0104, .0090), (.90, 0, 0, .0105, .0102, .0108, .0110), (1.03, 0, 0, .0120, .0120, .0112, .0120)], k=.006)
    fo, fm, ff, fL = seg(S + "Foot", S + "Foot", S + "Foot_end"); heel = fo - ff * .0205 - fm * .0125; C.append(Loft(S + "achilles", [o + m * L * .34 - f * .022, o + m * L * .68 - f * .0165, heel], [(.0080, .0080, .0085, .0085), (.0040, .0040, .0075, .0075), (.0050,) * 4], [e_[BI[G]], e_[BI[G]], mix(G, S + "Foot", .6)], (1, 0, 0), k=.003)); C.append(Loft(S + "heel", [heel, fo - ff * .006 + fm * .004], [(.0068,) * 4, (.0100,) * 4], e_[BI[S + "Foot"]], (1, 0, 0), k=.004))
    limb(S + "Foot", S + "Foot", S + "Foot", S + "Foot_end", [(-.05, 0, 0, .0095, .0095, .009, .012), (.08, 0, 0, .0118, .0112, .0118, .0135), (.35, 0, 0, .0108, .0104, .0104, .0112), (.65, 0, 0, .0122, .0118, .0100, .0105), (.90, 0, 0, .0160, .0155, .0100, .0110), (1.0, 0, 0, .0150, .0150, .0090, .0100)], k=.004)
    limb(S + "Hand", S + "Hand", S + "Hand", S + "Hand_end", [(-.10, 0, 0, .0118, .0118, .0112, .0122), (.10, 0, 0, .0140, .0135, .0122, .0135), (.40, 0, 0, .0140, .0135, .0112, .0118), (.80, 0, 0, .0182, .0175, .0108, .0118), (1.0, 0, 0, .0175, .0170, .0095, .0105)], k=.004)
    # feet: four loose toes with knuckle, pads and claws; in the air they are half stretched
    for lm, wid, tl, rr in (("Hand", .0098, .0405, .0082), ("Foot", .0088, .0385, .0074)):
        b = S + lm; o, m, f, L = seg(b, b, b + "_end"); out = nrm(np.cross(m, f)); out = out * np.sign(out[0] * x); g = b + "paw"; e = o + m * L
        for i, (q, ln, dr, spread) in enumerate(((-1.5, .80, -.0040, -.20), (-.5, 1.02, .0015, -.055), (.5, 1.0, .0012, .065), (1.5, .78, -.0045, .24))):
            q = -q if False else q; dv = nrm(m * (.74 + .06 * (i % 2)) + f * (.66 - .05 * (i % 2)) + out * spread); up = nrm(f - dv * (f @ dv)); up = up if up @ f > 0 else -up; b0 = e + out * q * wid * .92 - m * .007 + f * dr * .5; t1 = b0 + dv * tl * ln * .46 + up * .0052; t2 = b0 + dv * tl * ln * .86 - up * .0012; t3 = b0 + dv * tl * ln * 1.0 - up * .0045
            C.append(Loft("%stoe%d" % (b, i), [b0, (b0 + t1) / 2 + up * .001, t1, t2, t3], [(rr * .86, rr * .86, rr * .8, rr * .85), (rr * .92, rr * .92, rr * .9, rr * .9), (rr * .98, rr * .98, rr * .92, rr), (rr * .86, rr * .86, rr * .80, rr * .92), (rr * .55, rr * .55, rr * .45, rr * .55)], e_[BI[b]], up, g, k=.0016, n=40))
            pc = b0 + dv * tl * ln * .80 - up * (rr * .98); C.append(Ell("%spad%d" % (b, i), pc, (rr * .78, tl * .20, rr * .52), e_[BI[b]], np.stack([nrm(np.cross(dv, up)), dv, up], 1), g, k=.0010)); PADS.append(C[-1].name)
            c0 = t2 + dv * .003 + up * .0008; cd = nrm(dv * .80 - up * .60); CLAWS.append((b, c0, dv, up, .0108 if lm == "Hand" else .0100)); TOE.setdefault(b, []).append((b0, t1, t3))
        dv = nrm(m * .80 + f * .60); up = nrm(f - dv * (f @ dv))
        for q, h, r_ in ((0, .0085, (.0088, .0092, .0062)), (-.0088, .0030, (.0068, .0078, .0055)), (.0088, .0030, (.0068, .0078, .0055))): C.append(Ell(b + "bigpad%d" % (q * 1e4), e + out * q + dv * h * .9 - up * .0122 - m * .002, r_, e_[BI[b]], np.stack([nrm(np.cross(dv, up)), dv, up], 1), g, k=.0022)); PADS.append(C[-1].name)
        if lm == "Hand": C.append(Ell(b + "carpal", o + m * .014 - f * .0150, (.0058, .0068, .0052), e_[BI[b]], None, "body", k=.002)); PADS.append(C[-1].name)
# ------------------------------------------------------------------ tail
t0, t1, t2 = RA["Tail"], RA["Tail1"], RA["Tail1_end"]; td = nrm(t2 - t1); C.append(Loft("tail", [t0 + A(0, .035, .004), t0, t0 * .5 + t1 * .5 + A(0, -.010, .006), t1, t2, t2 + td * .060 + A(0, -.010, .003), t2 + td * .115 + A(0, -.034, .010), t2 + td * .165 + A(0, -.066, .022), t2 + td * .186 + A(0, -.084, .030)], [(.024, .024, .020, .022), (.0190, .0190, .0170, .0180), (.0145,) * 4, (.0120,) * 4, (.0085,) * 4, (.0070,) * 4, (.0056,) * 4, (.0040,) * 4, (.0016,) * 4], [bw(Hips=1), bw(Hips=.4, Tail=.6), bw(Tail=1), bw(Tail=.5, Tail1=.5), bw(Tail1=1), bw(Tail1=1), bw(Tail1=1), bw(Tail1=1), bw(Tail1=1)], (0, .5, 1), k=.006))
# ------------------------------------------------------------------ head (a right, b forward, c up from the head joint)
HW = bw(Head=1); hk = dict(group="head"); JAW = np.radians(20.0); JO = (.018, -.030)          # hinge (b, c); mouth open
def jaw(b, c): y, z = b - JO[0], c - JO[1]; return JO[0] + y * np.cos(JAW) + z * np.sin(JAW), JO[1] - y * np.sin(JAW) + z * np.cos(JAW)
def hloft(name, st, k=.004, n=90, **kw): C.append(Loft(name, [hd(a, b, c) for a, b, c, *_ in st], [r[3:7] for r in st], HW, HX[:, 2], "head", k, n)); return C[-1]
S_ = [(-.036, .010, .014, .016, .018), (-.022, .012, .034, .026, .030), (.002, .012, .0470, .0372, .040), (.028, .012, .0515, .0405, .042), (.052, .011, .0465, .0382, .042), (.070, .008, .0380, .0338, .037), (.084, .002, .0318, .0274, .031), (.098, -.003, .0265, .0220, .0262), (.120, -.0055, .0222, .0190, .0235), (.142, -.0070, .0205, .0168, .0215), (.158, -.0078, .0188, .0156, .0200), (.169, -.0085, .0160, .0130, .0170), (.1755, -.0090, .0085, .0065, .009)]
hloft("skull", [(0, b, c, h, h, t, d) for b, c, h, t, d in S_], k=.0032)
for x in (-1, 1):
    ell = lambda n, a, b, c, r, k=.005, ax=None: C.append(Ell(n, hd(x * a, b, c), r, HW, HX if ax is None else HX @ np.array(ax, float), "head", k))
    ell("brow", .0220, .0720, .0262, (.0115, .0120, .0065), .005); ell("cheek", .0365, .0300, -.0170, (.0140, .0300, .0220), .006); ell("zygo", .0365, .0600, -.0040, (.0070, .0230, .0070), .005); ell("whiskerpad", .0110, .1500, -.0170, (.0100, .0190, .0095), .003)
    hloft("lip", [(x * .0030, .1690, -.0225, .0040, .0040, .0045, .0030), (x * .0110, .1650, -.0240, .0042, .0042, .0050, .0036), (x * .0162, .1480, -.0265, .0044, .0044, .0060, .0040), (x * .0200, .1200, -.0285, .0044, .0044, .0075, .0042), (x * .0238, .0920, -.0305, .0046, .0046, .0125, .0042), (x * .0266, .0720, -.0345, .0046, .0046, .0170, .0050), (x * .0285, .0600, -.0380, .0040, .0040, .0170, .0050)], k=.0035)
    a1, c1 = jaw(.074, -.036); hloft("cheekweb", [(x * .0305, .058, -.030, .0050, .0050, .014, .014), (x * .0290, (.066 + a1) / 2 - .004, (-.036 + c1) / 2, .0035, .0035, .010, .012), (x * .0275, a1 - .006, c1, .0040, .0040, .010, .010)], k=.004)
JS = [(.010, -.046, .036, .010, .016), (.035, -.046, .0340, .0085, .0165), (.060, -.0445, .0285, .0080, .0155), (.085, -.0425, .0250, .0070, .0130), (.110, -.0412, .0216, .0066, .0112), (.135, -.0400, .0184, .0060, .0098), (.150, -.0392, .0150, .0054, .0084), (.1585, -.0385, .0090, .0034, .0056)]
hloft("jaw", [(0, *jaw(b, c), h, h, t, d) for b, c, h, t, d in JS], k=.0035); C[-1].U = nrm(np.broadcast_to(C[-1].U, C[-1].P.shape))
hloft("throat", [(0, .030, -.045, .027, .027, .018, .020), (0, .000, -.036, .032, .032, .024, .025), (0, -.030, -.018, .034, .034, .032, .032)], k=.010)
EYE = [hd(x * .0291, .0817, .0128) for x in (-1, 1)]; EYR = .0108; EAX = [nrm(HX @ A(x * .55, .82, .14)) for x in (-1, 1)]; GAZE = [nrm(HX @ A(x * .40, .87, .23)) for x in (-1, 1)]
SUB = [Ell("socket", EYE[i], (.0112, .0112, .0112), HW, HX, "head", .0015) for i in (0, 1)] + [Ell("palate", hd(0, .118, -.0315), (.0150, .050, .0060), HW, HX, "head", .002)]
class Lid:
    """skin over the eyeball: a thin shell round the ball with an almond opening"""
    def __init__(s, i, x):
        w = HW; s.c = to_bind(EYE[i], w[None])[0]; M = np.einsum("b,bij->ij", w, R0); ax = EAX[i]; r = nrm(np.cross(ax, HX[:, 2])); r = r * np.sign(r @ (HX[:, 0] * x)); u = np.cross(r, ax); u = u * np.sign(u @ HX[:, 2]); s.ax = np.stack([M @ ax, M @ r, M @ u], 1); s.name, s.group, s.k, s.W = "lid", "head", .0022, w; s.lo, s.hi = s.c - .035, s.c + .035
    def d(s, X):
        p = (X - s.c) @ s.ax; rho = np.linalg.norm(p, axis=1) + 1e-9; th = np.arctan2(p[:, 1], p[:, 0]); ph = np.arcsin(np.clip(p[:, 2] / rho, -1, 1)); sh = np.abs(rho - EYR - .0016) - .0013; c_ = np.cos(np.clip((th + .05) * 1.27, -np.pi / 2, np.pi / 2)); up, dn = .69 * c_ ** .68 + .06 * th, .60 * c_ ** .78 - .06 * th; o = np.minimum(up - ph, ph + dn) * rho - .0004; k = .0007; h = np.clip(.5 + .5 * (o - sh) / k, 0, 1); return sh * (1 - h) + o * h + k * h * (1 - h)
C += [Lid(0, -1), Lid(1, 1)]
NOSE = dict(c=(0, .1770, -.0045))
def field(X, comps, kg=None, want=None):
    """soft union of parts at points X; returns distance, and if wanted bone shares, nearest part and its place"""
    n = len(X); D = np.full((n, len(comps)), .05, np.float32)
    for i, c in enumerate(comps):
        m = ((X > c.lo) & (X < c.hi)).all(1)
        if m.any(): D[m, i] = c.d(X[m])
    K = np.array([c.k for c in comps], np.float32); mn = D.min(1); w = np.exp(-(D - mn[:, None]) / .004); kl = (w * K).sum(1) / w.sum(1); d = mn - kl * np.log(np.exp(-(D - mn[:, None]) / kl[:, None]).sum(1))
    if want is None: return d
    s = np.exp(-(D - mn[:, None]) / .0085); W = np.zeros((n, NB), np.float32); near = D.argmin(1)
    for i, c in enumerate(comps):
        m = s[:, i] > 1e-3
        if m.any():
            if isinstance(c, Loft): u, *_, j, f = c.coords(X[m]); cw = c.W[j] * (1 - f)[:, None] + c.W[j + 1] * f[:, None]
            else: cw = c.W[None]
            W[m] += s[m, i:i + 1] * cw
    return d, W / W.sum(1, keepdims=True), near
def noise(p, f, seed):
    r = np.random.default_rng(seed); V = r.normal(0, 1, (24,) * 3).astype(np.float32); q = np.asarray(p) * f + r.uniform(0, 24, 3); return map_coordinates(V, (q % 24).T, order=1, mode="grid-wrap") * 1.6
