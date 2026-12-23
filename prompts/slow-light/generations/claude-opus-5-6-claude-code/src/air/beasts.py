"""The small animals, built from the inside out: one spine, limbs in pairs with joints, a head in front with eyes, fan ears and whiskers (ANATOMY.md). Plain numpy.
Metres; +y the way it goes, +x its right side, +z up. Every animal is a Kind: Kind(n, **pose) gives its points for n of them at once, always in the same order; Kind.lines(n, **pose) gives whiskers and feelers.

flyer    a small warm-blooded flyer, 26 cm from tip to tip. Its hands are its wings: six long finger bones spread like a fan, thin skin between them. It beats a few times and glides. On the ground it stands on hind feet and wrists, the fans shut along its sides. A relative of the giants and of us.
hopper   sits up on long hind feet and listens with two big ear fans; one push through the ground and it is off. 9 cm and a tail.
walker   a low plated thing on three pairs of legs, 4 cm. It feels its way with two long feelers and eats what is dry and dead.
gnat     slim, 2 cm, very long feelers and legs, two narrow fan wings shut over its back. The clouds round the giants are made of these."""
import math
import numpy as np
from forms import TAU, Form, ring, mixc, smooth
COAT, BACK, SKIN, PALE, FAN, WING, BARE, AMBER, HORN = (.120, .070, .045), (.050, .034, .030), (.026, .019, .018), (.50, .40, .30), (.300, .125, .055), (.165, .092, .060), (.055, .036, .032), (.55, .26, .05), (.34, .27, .20)
lerp = lambda a, b, t: a + (b - a) * t
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def st(*q): return np.stack(np.broadcast_arrays(*q), -1)
def many(n, *q): return [np.broadcast_to(np.asarray(x, float), (n,)) for x in q]
def along(P, u):
    """Smooth curve through points (n, k, 3) at places u in 0..1."""
    k = P.shape[1]; x = np.clip(u, 0, 1) * (k - 1); i = np.minimum(x.astype(int), k - 2); f = (x - i)[None, :, None]; a, b, c, d = (P[:, np.clip(i + j, 0, k - 1)] for j in (-1, 0, 1, 2)); return b + .5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a)))
def tube(path, rx, rz, m, side=(1.0, 0, 0), keel=0.0):
    """Skin round a line (n, k, 3): half width rx, half height rz, m points round it, starting at the right side and going up. keel: how much deeper it is below."""
    d = unit(np.gradient(path, axis=1)); s = np.broadcast_to(np.asarray(side, float), path.shape); s = unit(s - (s * d).sum(-1, keepdims=True) * d); t = np.cross(s, d); a = ring(m); rx, rz, kl = (np.broadcast_to(np.asarray(q, float), path.shape[:2])[..., None, None] for q in (rx, rz, keel)); sn = np.sin(a)[None, None, :, None]; return path[:, :, None] + rx * np.cos(a)[None, None, :, None] * s[:, :, None] + rz * sn * (1 + kl * (sn < 0)) * t[:, :, None]
def bones(J, r, m=6, side=(1.0, 0, 0), flat=1.0, fine=2, root=None, least=0.0):
    """A limb through joints (n, j, 3), r = (thick end, thin end) of each bone. The joints stand out a little. root: a place inside the trunk that the flesh grows out of. least: no thinner than this. flat: how much narrower the first bone's flesh is from side to side."""
    P, R = ([J[:, 0] - (J[:, 1] - J[:, 0]) * .10], [r[0][0] * .5]) if root is None else ([root, lerp(root, J[:, 0], .55)], [r[0][0] * .75, r[0][0] * 1.02]); j = J.shape[1]
    for i in range(j - 1):
        a, b = J[:, i], J[:, i + 1]; ra, rb = r[i]
        for q, w in ((0 if i == 0 else .16, ra), (.42, lerp(ra, rb, .55) * .96), (1.0 if i == j - 2 else .84, rb)): P.append(lerp(a, b, q)); R.append(w)
        if i < j - 2: c = J[:, i + 2]; P.append(b * .60 + .20 * (lerp(a, b, .84) + lerp(b, c, .16))); R.append(max(rb, r[i + 1][0]) * 1.10)
    P.append(P[-1] + (P[-1] - P[-2]) * .06); R.append(R[-1] * .35); P, R = np.stack(P, 1), np.array(R); W = R * np.interp(np.arange(len(R)), [0, 3, 5], [flat, flat, 1.0]); u = np.linspace(0, 1, (len(R) - 1) * fine + 1); Q = along(np.concatenate([np.stack([R, W, 0 * R], -1)[None]], 1), u)[0]; lo = np.reshape(least, (-1, 1)); return tube(along(P, u), np.maximum(Q[None, :, 1], lo), np.maximum(Q[None, :, 0], lo), m, side)
def foot(at, fwd, side, k, thick, spread=.32, curl=0.0, least=0.0):
    """Four toes: two long ones in the middle, a shorter one on each side."""
    o = []; dn = np.array([0, 0, -1.0]); k = k * smooth(thick / np.maximum(np.reshape(least, (-1, 1, 1)), 1e-6), .45, .8); thick_ = np.maximum(thick * np.array([.85, .62, .52, .02]), np.reshape(least, (-1, 1)) * np.array([.9, .9, .8, .02]))
    for a, l in ((-1.5, .66), (-.42, 1.0), (.42, 1.0), (1.5, .66)):
        d = unit(fwd * math.cos(a * spread) + side * math.sin(a * spread)); q = np.array([0, .45, .85, 1.0]); P = at[:, None] + side[:, None] * (a * thick * .9) + d[:, None] * (k * l * q[None, :, None]) + dn * (curl * k * l * q[None, :, None] ** 2); o.append(tube(P, thick_, thick_, 5, side[:, None]))
    return np.concatenate(o, 1)                                                            # (n, 16, 5, 3): four short tubes one after the other
def fan(base, axis, across, R, half, cup=.0, rays=5, nu=6, sub=3, torn=0):
    """An ear: rays spread from its foot, skin between them, a softly scalloped edge."""
    nv = (rays - 1) * sub + 1; v = np.arange(nv) / sub; th = (v / (rays - 1) * 2 - 1) * half[:, None]; u = np.linspace(.02, 1, nu); nr = np.cross(across, axis); sc = 1 - .09 * np.abs(np.sin(np.pi * v)) - .035 * np.abs(np.sin(7.3 * np.arange(nv) + torn)) - .20 * (np.arange(nv) == (torn * sub - 1 if torn else -1)) - .07 * (np.arange(nv) == (nv - 2 - torn)); long = 1 - .16 * (v / (rays - 1) * 2 - 1) ** 2; r = R * u[:, None] * (1 - (1 - sc) * u[:, None] ** 3) * long; c, s = np.cos(th), np.sin(th); depth = cup * R * (u[:, None] ** 1.4 * (1 - (v / (rays - 1) * 2 - 1) ** 2) - .5 * u[:, None]) + .035 * R * u[:, None] * np.abs(np.sin(np.pi * v))
    return base[:, None, None] + r[None, ..., None] * (c[:, None, :, None] * axis[:, None, None] + s[:, None, :, None] * across[:, None, None]) + depth[None, ..., None] * nr[:, None, None], v
def eyeball(at, out, r, m=10):
    a = np.linspace(0, np.pi * .62, 6); b = ring(m); up = np.array([0, 0, 1.0]); s = unit(np.cross(up, out)); t = np.cross(out, s); return at[:, None, None] + r * (np.cos(a)[None, :, None, None] * out[:, None, None] + np.sin(a)[None, :, None, None] * (np.cos(b)[None, None, :, None] * s[:, None, None] + np.sin(b)[None, None, :, None] * t[:, None, None]))
class Kind:
    def __init__(s, parts, paint, lines, **still):
        f = Form(); s.parts, s.lines = parts, lines
        for name, P, wrap in parts(1, **still): f.grid(name, P[0], *paint(name, P[0]), wrap)
        f.done(); s.V, s.F, s.Cc, s.Pp, s.U, s.names = f.V, f.F, f.Cc, f.Pp, f.U, f.parts
    def __call__(s, n, **pose): return np.concatenate([P.reshape(n, -1, 3) for _, P, _ in s.parts(n, **pose)], 1)

# ------------------------------------------------------------------------------------------------ what flyer and hopper share: how a warm small body is coloured
def coat(P, head, belly=1.0, stripe=1.0):
    """Colours for the trunk: rows run from the nose to the tail root, columns round it from the right side over the back. head: where the skull ends, 0..1."""
    R, C_ = P.shape[:2]; u = np.linspace(0, 1, R)[:, None]; a = ring(C_)[None]; up, sd = np.sin(a), np.abs(np.cos(a)); h = 1 - smooth(u, head * .92, head * 1.12); top = smooth(up, .05, .75)
    c = mixc(COAT, BACK, top * (.35 + .65 * smooth(u, .2, .5))); c = mixc(c, PALE, smooth(-up, .10, .80) * smooth(u, .02, .10) * (1 - .6 * smooth(u, .86, 1)) * .80 * belly); c = mixc(c, PALE, h * smooth(sd, .35, .75) * smooth(up, .62, .30) * .42); bare = h * smooth(up, .50, .82) * stripe; bare = np.maximum(bare, 1 - smooth(u, .015, .055)); back = np.exp(-(np.cos(a) / .42) ** 2) * (up > 0) * smooth(u, .06, .12) * (1 - .5 * smooth(u, .8, 1)) * stripe; c = mixc(c, SKIN, back * .80); c = mixc(c, SKIN, bare); mouth = smooth(np.abs(up + .36), .20, .05) * (1 - smooth(u, head * .50, head * .60)) * smooth(u, .02, .04); c = mixc(c, SKIN, mouth * .9)
    return c, 1.0, np.stack([0 * bare, .86 - .38 * bare, .20 * (1 - bare)], -1), np.stack([u * np.ones_like(bare), a * np.ones_like(bare), 5 * (1 - bare)], -1)
def eye_paint(P):
    R, C_ = P.shape[:2]; a = np.linspace(0, np.pi * .62, R)[:, None]; b = ring(C_)[None]; x, y = np.sin(a) * np.cos(b), np.sin(a) * np.sin(b); bar = smooth(np.abs(y), .34, .20) * smooth(np.abs(x), .86, .70); c = mixc(AMBER, (.006, .005, .005), bar); return mixc(c, (.012, .010, .010), smooth(a, 1.05, 1.30) * np.ones_like(b)), 1.0, (0, .07, 0), None
def fan_paint(P, rays, sub, k=1.0):
    R, C_ = P.shape[:2]; u, v = np.linspace(0, 1, R)[:, None], (np.arange(C_) / sub)[None]; c = mixc(mixc(np.array(BARE) * 1.5, FAN, smooth(u, .05, .55) * np.ones_like(v)), PALE, smooth(u, .88, 1.0) * .55 * np.ones_like(v)) * k; U = np.zeros((R, C_, 3)); U[..., 0], U[..., 1], U[..., 2] = u, v, 4; return c, 1.0, (.80, .55, .25), U
def hand_paint(c0, c1): return lambda P: (mixc(c0, c1, smooth(np.linspace(0, 1, P.shape[0])[:, None] * np.ones((1, P.shape[1])), .25, .75)), 1.0, (0, .7, .35), None)

# ------------------------------------------------------------------------------------------------ the flyer
#            y      z      half width, half height: from the nose to the root of the tail
FLY = np.array([[.0752, .0030, .0008, .0008], [.0742, .0032, .0022, .0020], [.0705, .0042, .0031, .0028], [.0645, .0060, .0031, .0033], [.0575, .0084, .0042, .0047], [.0505, .0104, .0066, .0067], [.0440, .0106, .0077, .0075], [.0370, .0085, .0066, .0068], [.0290, .0050, .0074, .0082], [.0200, .0020, .0104, .0112], [.0100, .0000, .0122, .0126], [-.0020, -.0004, .0112, .0112], [-.0140, .0006, .0092, .0090], [-.0240, .0012, .0088, .0084], [-.0320, .0012, .0062, .0060], [-.0385, .0010, .0030, .0030]])
SIT = np.array([[.0672, .0342], [.0663, .0345], [.0628, .0357], [.0570, .0378], [.0503, .0405], [.0436, .0427], [.0374, .0424], [.0312, .0378], [.0255, .0318], [.0190, .0268], [.0105, .0236], [-.0015, .0215], [-.0135, .0196], [-.0235, .0176], [-.0315, .0150], [-.0375, .0124]])
TIP = np.radians([-14, 8, 30, 54, 80, 106.0]); LONG = np.array([.086, .093, .084, .070, .058, .050]); SUB, CELLS, NU = 4, 7, 9; SHO, SHO_S = np.array([.0092, .0140, .0050]), np.array([.0095, .0165, .0290]); WR_S, EL_S = np.array([.0165, .0235, .0036]), np.array([.0195, .0030, .0225])
def _spine(n, A, B, k, look, bob, m, rows=38, keel=None):
    """Trunk and head as one skin. Gives the grid and a function that turns a point of the head (measured from the skull) into a place."""
    K = lerp(A[None, :, :2], B[None], k[:, None, None]); P = np.zeros((n, len(A), 3)); P[..., 1:] = K; P[..., 2] += bob[:, None]; piv = P[:, 7].copy(); w = np.concatenate([np.ones(6), [.75, .3], np.zeros(len(A) - 8)])[None] * look[:, None]; d = P - piv[:, None]; P = piv[:, None] + np.stack([d[..., 0] * np.cos(w) + d[..., 1] * np.sin(w), -d[..., 0] * np.sin(w) + d[..., 1] * np.cos(w), d[..., 2]], -1); u = np.linspace(0, 1, rows) ** 1.12; r = along(np.repeat(np.concatenate([A[None, :, 2:], A[None, :, :1] * 0], -1), 1, 0), u)[0]; skull = P[:, 6]; c, s = np.cos(look), np.sin(look)
    def at(p): x, y, z = p; return skull + np.stack([x * c + y * s, -x * s + y * c, z + 0 * c], -1)
    def way(p): x, y, z = p; return unit(np.stack([x * c + y * s, -x * s + y * c, z + 0 * c], -1))
    return tube(along(P, u), r[:, 0], r[:, 1], m, (-1.0, 0, 0), keel=0 if keel is None else np.interp(u * (len(A) - 1), np.arange(len(A)), keel)), at, way, P
def flyer(n, ph=0, amp=1, fold=0, t=0, look=0, ear=0, leg=0, thin=0):
    """ph: turns of the beat. amp: 1 beating, 0 gliding. fold: 1 sitting with the fans shut. t: seconds, for tail and ears. look: head turned to its right, radians. leg: 1 = feet stretched out for the ground."""
    ph, amp, fold, t, look, ear, leg, thin = many(n, ph, amp, fold, t, look, ear, leg, thin); w = TAU * ph; amp = amp * (1 - fold); k3 = fold[:, None, None]; bob = .0052 * np.cos(w) * amp; o = []                    # no lift on the way up: it falls a little, and the next stroke catches it
    trunk, at, way, S = _spine(n, FLY, SIT, fold, look, bob, 18, keel=[0, 0, 0, 0, .1, .15, .1, 0, .05, .25, .38, .28, .10, 0, 0, 0]); o.append(("trunk", trunk, True)); z0 = np.zeros((n, 3)); z0[:, 2] = bob
    up = smooth(np.cos(w), -.3, 1) * amp; aw, bw = .030 - .009 * up, .006 - .005 * up; v = np.arange(CELLS * SUB + 1) / SUB; i0 = np.minimum(v.astype(int), CELLS - 1); f = v - i0; U = np.linspace(0, 1, NU)[None, :, None]; T = np.concatenate([TIP[None] * (1 + .14 * up[:, None]) + .16 * up[:, None], np.arctan2(.042 + bw, 0 - aw)[:, None], np.arctan2(.0 + bw, 0 - aw)[:, None]], 1); G = np.concatenate([np.repeat(LONG[None], n, 0), np.hypot(.042 + bw, aw)[:, None], np.hypot(bw, aw)[:, None]], 1); real = (i0 < 5)
    th = lerp(T[:, i0], T[:, i0 + 1], f)[:, None]; ln = lerp(G[:, i0], G[:, i0 + 1], f)[:, None] * (1 - .13 * np.sin(np.pi * f) * np.where(i0 < 6, 1, 0) * U ** 3); a, b = aw[:, None, None] + ln * U * np.cos(th), bw[:, None, None] - ln * U * np.sin(th); c = -.0052 * np.sin(np.pi * f) * U * np.where(real, 1, .4) - .006 * U ** 2 * np.where(i0 < 6, 1, 0) * (.4 + .6 * amp[:, None, None])
    def lift(a, b, c):
        s_ = (slice(None),) + (None,) * (np.ndim(a) - 1); rho = np.clip(a / .122, 0, 1); lag = w[s_] - .95 * rho ** 1.1; fi = .15 + .05 * (1 - amp[s_]) + .68 * amp[s_] * np.sin(lag); c = c - .32 * amp[s_] * np.cos(lag) * (.006 - b) * rho ** .6; return SHO[0] + a * np.cos(fi) - c * np.sin(fi), SHO[1] + b, SHO[2] + a * np.sin(fi) + c * np.cos(fi)
    X, Y, Z = lift(a, b, c); base = WR_S + np.arange(6)[:, None] * np.array([-.0004, -.0016, .0013]); dr = unit(np.stack([np.full(6, -.045), np.full(6, -.93), .30 + .028 * np.arange(6)], -1)); ends = np.concatenate([base + dr * LONG[:, None] * (.92 + .015 * np.arange(6))[:, None], [[.0085, -.024, .0185]], [SHO_S]]); base = np.concatenate([base, base[-1:], base[-1:]]); line = base[:, None] + (ends - base)[:, None] * np.linspace(0, 1, NU)[None, :, None]; shut = lerp(line[i0], line[i0 + 1], f[:, None, None]).transpose(1, 0, 2); shut = shut + np.array([1.0, 0, .2]) * ((.0022 * np.sin(np.pi * f) * np.where(real, 1, .3))[None] * np.sin(np.pi * np.clip(U[0], .04, .96)) ** .4)[..., None]
    skin = lerp(np.stack([X, Y, Z], -1), shut[None], k3[..., None]); ex, ey, ez = lift(np.full(n, .015) - .002 * up, np.full(n, -.0085), np.full(n, .001)); wx, wy, wz = lift(aw, bw, 0 * aw); arm = np.stack([np.repeat(SHO[None], n, 0), np.stack([ex, ey, ez], -1), np.stack([wx, wy, wz], -1)], 1); arm = lerp(arm, np.stack([SHO_S, EL_S, WR_S])[None], k3)
    leg_ = leg; leg = lerp(lerp(np.array([[.0062, -.0255, .0000], [.0100, -.0185, -.0078], [.0088, -.0345, -.0098], [.0090, -.0405, -.0125]]), np.array([[.0062, -.0255, .0000], [.0118, -.0170, -.0080], [.0108, -.0270, -.0205], [.0114, -.0165, -.0262]]), leg[:, None, None]), np.array([[.0068, -.0235, .0170], [.0128, -.0110, .0135], [.0112, -.0290, .0062], [.0122, -.0205, .0016]]), k3)
    for sg in (1, -1):
        m = np.array([sg, 1, 1.0]); q = skin * m + z0[:, None, None]; q = q if sg > 0 else q[:, :, ::-1]; o.append((f"skin{sg}", q, False)); A = arm * m + z0[:, None]; o.append((f"arm{sg}", bones(A, [(.0054, .0031), (.0030, .0021)], 10, (0, .2, 1.0), root=A[:, 0] * (.30, 1, 1) + np.array([0, -.001, -.001]), least=thin), True))
        for i in range(6): P = skin[:, :, i * SUB] * m + z0[:, None]; r0 = .00125 if i < 2 else .00095; r = np.maximum(np.linspace(1, .32, NU) * r0, thin[:, None] * np.linspace(1, .6, NU)) * smooth(r0 / np.maximum(thin, 1e-6), .30, .50)[:, None]; o.append((f"rib{sg}{i}", tube(P, r, r, 5, (0, .25, 1.0)), True))
        L = leg * m + z0[:, None]; o.append((f"leg{sg}", bones(L, [(.0056, .0028), (.0023, .0013), (.0013, .0012)], 9, (1.0, 0, .2), .7, root=L[:, 0] * (.30, 1, 1) + np.array([0, .002, .001]), least=thin), True)); kl = np.maximum(fold, leg_); fw = unit(np.stack([0 * fold + .10 * sg, lerp(-.8, 1.0, kl), lerp(-.6, 0, kl)], -1)); sd = np.repeat(np.array([[1.0, -.1 * sg, 0]]), n, 0); toes = foot(L[:, 3], fw, sd, .0100, .00095, .30, .10, thin); o += [(f"toe{sg}{j}", toes[:, 4 * j:4 * j + 4], True) for j in range(4)]
        wr = A[:, 2]; th_ = foot(wr, unit(np.stack([0 * fold + .25 * sg, 1 + 0 * fold, lerp(.1, -.18, fold)], -1)), sd, .0052, .00075, .42, .0, thin); o += [(f"thumb{sg}{j}", th_[:, 4 * j:4 * j + 4], True) for j in (0, 3)]
        tw = .10 * np.sin(1.7 * t + sg) + .05 * np.sin(4.3 * t + 2 * sg) + ear; ax = way(np.array([sg * lerp(.42, .58, fold) + 0 * t, lerp(-.80, -.34, fold) + tw, lerp(.42, .74, fold)])); cr = unit(np.cross(ax, way(np.array([sg * .75 + 0 * t, .62 + 0 * t, .18 + 0 * t])))); E, _ = fan(at((sg * .0046, -.0008, .0036)), ax, cr * sg, .0178, np.full(n, 1.05) * lerp(.62, 1.0, fold), -.30, 6, 7, 3, 3 if sg < 0 else 0); o.append((f"ear{sg}", E, False)); o.append((f"eye{sg}", eyeball(at((sg * .0052, .0062, .0018)), way(np.array([sg * .90 + 0 * t, .36 + 0 * t, .22 + 0 * t])), .0027), True))
    s = np.linspace(0, 1, 14); root = S[:, -1]; sw = .010 * np.sin(1.3 * t[:, None] - 2.4 * s) + .006 * np.sin(2.9 * t[:, None] - 3.5 * s); fly = st(sw * s ** 1.5, -.082 * s, -.016 * s ** 1.7 + .006 * amp[:, None] * np.sin(w[:, None] - 2.6 * s) * s); sit = st(.018 * np.sin(2.6 * s + .4 * np.sin(.5 * t)[:, None]) * s, -.080 * s, np.maximum(-.0120 * smooth(s, 0, .42), -.0112)); P = np.concatenate([S[:, -4:-2], root[:, None] + lerp(fly, sit, k3)], 1); r = np.maximum(np.concatenate([[.0040, .0042], np.interp(s, [0, .1, .70, .80, .92, 1], [.0031, .0022, .0011, .0020, .0022, .0001])])[None], thin[:, None] * np.r_[1, 1, np.interp(s, [0, .97, 1], [1, 1, .1])]); o.append(("tail", tube(P, r, r, 8, (-1.0, 0, 0)), True)); return o
def flyer_paint(name, P):
    R, C_ = P.shape[:2]
    if name == "trunk": return coat(P, .40)
    if name.startswith("skin"):
        u = np.linspace(0, 1, R)[:, None]; v = np.arange(C_)[None] / SUB; v = v if name == "skin1" else CELLS - v; body = smooth(v, 5.2, 6.4); c = mixc(mixc(np.array(BARE) * 1.7, WING, smooth(u, .05, .60) * np.ones_like(v)), PALE, smooth(u, .88, 1.0) * (1 - body) * .55); c = mixc(c, COAT, body * .75); U_ = np.zeros((R, C_, 3)); U_[..., 0], U_[..., 1], U_[..., 2] = u, v, 4; return c, 1.0, np.stack([.85 * (1 - .8 * body), .5 + 0 * body, .25 + 0 * body], -1) * np.ones((R, C_, 1)), U_
    if name.startswith("ear"): return fan_paint(P, 6, 3)
    if name.startswith("eye"): return eye_paint(P)
    if name.startswith("arm"): return hand_paint(COAT, np.array(BARE) * 1.3)(P)
    if name.startswith("rib"): return mixc(np.array(BARE) * 1.2, HORN, smooth(np.linspace(0, 1, R)[:, None] * np.ones((1, C_)), .75, 1)), 1.0, (0, .55, .2), None
    if name.startswith("leg"): return hand_paint(COAT, BARE)(P)
    if name.startswith("tail"): u = np.linspace(0, 1, R)[:, None] * np.ones((1, C_)); return mixc(mixc(COAT, BARE, smooth(u, .05, .3)), PALE, smooth(u, .74, .84)), 1.0, (0, .85, .2), (0, 0, 5)
    return mixc(BARE, HORN, smooth(np.linspace(0, 1, R)[:, None] * np.ones((1, C_)), .7, 1)), 1.0, (0, .5, .1), None
def whiskers(at, way, n, k, base, long, t, fold):
    """Stiff pale hairs round the muzzle, three a side, and two long ones above that lead the way."""
    o, s = [], np.linspace(0, 1, k);
    for sg in (1, -1):
        for j, (x, y, z, l) in enumerate(((.62, .60, .10, 1.0), (.80, .36, -.08, .72), (.45, .85, .40, 1.45))): d = way(np.array([sg * x + 0 * t, y + 0 * t, z + .10 * np.sin(1.9 * t + j * 2 + sg)])); o.append(at((sg * base[0], base[1] - .0022 * j, base[2] + .0007 * j))[:, None] + d[:, None] * (long * l * s)[None, :, None] + np.array([0, 0, -1.0]) * (.16 * long * l * s ** 2)[None, :, None])
    return np.stack(o, 1), np.tile(np.interp(s, [0, 1], [.00030, .00010]), (6, 1)), np.tile(np.array([.62, .56, .48]), (6, 1))
def flyer_lines(n, k=16, ph=0, amp=1, fold=0, t=0, look=0, ear=0, leg=0, thin=0): ph, amp, fold, t, look = many(n, ph, amp, fold, t, look); _, at, way, _ = _spine(n, FLY, SIT, fold, look, .0052 * np.cos(TAU * ph) * amp * (1 - fold), 4, 5); return whiskers(at, way, n, k, (.0026, .0262, -.0058), .030, t, fold)

# ------------------------------------------------------------------------------------------------ the hopper
HOP = np.array([[.0560, .0335, .0008, .0008], [.0550, .0338, .0023, .0021], [.0512, .0350, .0032, .0030], [.0455, .0372, .0036, .0039], [.0390, .0402, .0054, .0060], [.0322, .0428, .0082, .0083], [.0255, .0432, .0092, .0090], [.0185, .0395, .0088, .0092], [.0120, .0345, .0100, .0108], [.0040, .0310, .0125, .0132], [-.0060, .0300, .0152, .0160], [-.0170, .0292, .0168, .0174], [-.0270, .0258, .0160, .0160], [-.0350, .0205, .0118, .0118], [-.0400, .0160, .0060, .0060], [-.0430, .0130, .0028, .0028]])
LEAP = np.array([[.0690, .0330], [.0680, .0332], [.0640, .0342], [.0580, .0360], [.0512, .0382], [.0440, .0400], [.0368, .0398], [.0290, .0370], [.0215, .0335], [.0120, .0305], [.0010, .0285], [-.0110, .0265], [-.0225, .0240], [-.0320, .0212], [-.0385, .0190], [-.0425, .0175]])
def hopper(n, leap=0, t=0, look=0, crouch=0, ear=0, wag=0, thin=0):
    """leap: 0 sitting .. 1 stretched out in the air. crouch: 1 just before it goes. ear: turns the fans. wag: tail up against the body, radians."""
    leap, t, look, crouch, ear, wag, thin = many(n, leap, t, look, crouch, ear, wag, thin); k3 = leap[:, None, None]; o = []; bob = -.0060 * crouch * (1 - leap) + .0004 * np.sin(9.0 * t) * (1 - leap)
    trunk, at, way, S = _spine(n, HOP, LEAP, leap, look, bob, 20, 40, [0, 0, 0, 0, .1, .15, .1, 0, 0, .1, .15, .15, .1, 0, 0, 0]); o.append(("trunk", trunk, True))
    hind = lerp(np.array([[.0115, -.0215, .0250], [.0205, .0015, .0190], [.0185, -.0300, .0062], [.0200, -.0060, .0026]]), np.array([[.0105, -.0245, .0200], [.0140, -.0280, .0020], [.0125, -.0540, -.0010], [.0120, -.0715, -.0125]]), k3); fore = lerp(np.array([[.0085, .0095, .0290], [.0118, .0020, .0170], [.0088, .0150, .0085], [.0092, .0178, .0024]]), np.array([[.0080, .0170, .0270], [.0110, .0120, .0160], [.0090, .0280, .0135], [.0090, .0320, .0110]]), k3); z = np.zeros((n, 1, 3)); z[:, 0, 2] = bob
    for sg in (1, -1):
        m = np.array([sg, 1, 1.0]); H = hind * m; H[:, :2] += z; A = fore * m; A[:, :2] += z; o.append((f"thigh{sg}", bones(H, [(.0124, .0066), (.0048, .0022), (.0020, .0018)], 12, (1.0, 0, .2), .62, root=H[:, 0] * (.35, 1, 1) + np.array([0, -.001, .002]), least=thin), True)); sd = np.repeat(np.array([[1.0, -.12 * sg, 0]]), n, 0); fw = unit(np.stack([.12 * sg + 0 * t, lerp(1.0, -.70, leap), lerp(0, -.70, leap)], -1)); q = foot(H[:, 3], fw, sd, .0165, .0015, .20, .03, thin); o += [(f"toe{sg}{j}", q[:, 4 * j:4 * j + 4], True) for j in range(4)]
        o.append((f"arm{sg}", bones(A, [(.0054, .0030), (.0026, .0016), (.0015, .0014)], 9, (1.0, 0, .2), .7, root=A[:, 0] * (.30, 1, 1) + np.array([0, 0, .002]), least=thin), True)); q = foot(A[:, 3], unit(np.stack([.1 * sg + 0 * t, 1 + 0 * t, lerp(-.15, -.5, leap)], -1)), sd, .0060, .0009, .30, .05, thin); o += [(f"paw{sg}{j}", q[:, 4 * j:4 * j + 4], True) for j in range(4)]
        tw = (.12 * np.sin(1.1 * t + 2 * sg) + .06 * np.sin(3.7 * t + sg)) * (1 - leap) + ear * sg; ax = way(np.array([sg * lerp(.50, .30, leap) + 0 * t, lerp(-.16, -.93, leap) + tw, lerp(.86, .28, leap)])); cr = unit(np.cross(ax, way(np.array([sg * lerp(.55, .85, leap), .80 + 0 * t, .10 + 0 * t])))); E, _ = fan(at((sg * .0052, -.0030, .0038)), ax, cr * sg, .0318, 1.0 * lerp(1.0, .45, leap), -.32, 7, 8, 3, 0 if sg < 0 else 5); o.append((f"ear{sg}", E, False)); o.append((f"eye{sg}", eyeball(at((sg * .0066, .0090, .0014)), way(np.array([sg * .90 + 0 * t, .34 + 0 * t, .24 + 0 * t])), .0034), True))
    s = np.linspace(0, 1, 18); root = S[:, -1]; lay = st(.030 * np.sin(3.4 * s + .3 * np.sin(.7 * t)[:, None]) * s ** .8, -.098 * s, np.maximum(-.0125 * smooth(s, 0, .35), -.0112)); fly = st(.012 * np.sin(5 * t[:, None] - 3 * s) * s, -.100 * s * np.cos(wag[:, None] * s ** .4), .014 * np.sin(2.2 * s) + .100 * s * np.sin(wag[:, None] * s ** .4)); lay = lay + st(0, 0, np.maximum(wag, 0)[:, None] * .055 * s ** 1.3); P = np.concatenate([S[:, -4:-2], root[:, None] + lerp(lay, fly, k3)], 1); r = np.maximum(np.concatenate([[.0066, .0056], np.interp(s, [0, .08, .68, .78, .90, 1], [.0034, .0026, .0012, .0030, .0036, .0001])])[None], thin[:, None] * np.r_[1, 1, np.interp(s, [0, .97, 1], [1, 1, .1])]); o.append(("tail", tube(P, r, r, 9, (-1.0, 0, 0)), True)); return o
def hopper_paint(name, P):
    R, C_ = P.shape[:2]; u = np.linspace(0, 1, R)[:, None] * np.ones((1, C_))
    if name == "trunk": return coat(P, .40)
    if name.startswith("ear"): return fan_paint(P, 7, 3)
    if name.startswith("eye"): return eye_paint(P)
    if name.startswith("thigh"): return mixc(mixc(COAT, BACK, .3), BARE, smooth(u, .55, .8)), 1.0, (0, .85, .2), (0, 0, 5)
    if name.startswith("arm"): return hand_paint(COAT, BARE)(P)
    if name == "tail": return mixc(mixc(COAT, BACK, smooth(u, .70, .78)), PALE, smooth(u, .86, .90)), 1.0, (0, .85, .2), (0, 0, 5)
    return mixc(BARE, HORN, smooth(u, .7, 1)), 1.0, (0, .5, .1), None
def hopper_lines(n, k=16, leap=0, t=0, look=0, crouch=0, ear=0, wag=0, thin=0): leap, t, look, crouch = many(n, leap, t, look, crouch); _, at, way, _ = _spine(n, HOP, LEAP, leap, look, -.0060 * crouch * (1 - leap), 4, 5); return whiskers(at, way, n, k, (.0028, .0258, -.0076), .036, t, leap)

# ------------------------------------------------------------------------------------------------ the walker and the gnat
#             y      z      half width, half height
WALK = np.array([[.0225, .0040, .0010, .0008], [.0215, .0044, .0030, .0022], [.0188, .0052, .0043, .0033], [.0160, .0056, .0040, .0034], [.0145, .0060, .0062, .0042], [.0095, .0068, .0088, .0054], [.0060, .0070, .0086, .0056], [.0055, .0070, .0098, .0060], [.0005, .0074, .0106, .0064], [-.0025, .0072, .0098, .0060], [-.0030, .0072, .0104, .0062], [-.0080, .0070, .0100, .0058], [-.0105, .0066, .0086, .0052], [-.0110, .0066, .0090, .0053], [-.0160, .0060, .0076, .0044], [-.0180, .0056, .0060, .0038], [-.0185, .0056, .0062, .0037], [-.0225, .0050, .0040, .0026], [-.0245, .0046, .0010, .0010]])
def leg_at(p, y0, step, duty=.62):
    """Where a foot is on its own round: on the ground it slides back as fast as the body goes ahead, then swings forward."""
    p = p % 1.0; st = p < duty; q = np.where(st, p / duty, (p - duty) / (1 - duty)); return y0 + step * np.where(st, .5 - q, -.5 + smooth(q)), np.where(st, 0, np.sin(np.pi * q))
def walker(n, ph=0, t=0, feel=0, thin=0):
    """ph: turns of the walk (one turn carries it STRIDE * size ahead)."""
    ph, t, feel, thin = many(n, ph, t, feel, thin); o = []; P = np.zeros((n, len(WALK), 3)); P[..., 1:] = WALK[None, :, :2]; P[..., 2] += (.0004 * np.sin(2 * TAU * ph))[:, None]; P[..., 0] += .0006 * np.sin(TAU * ph)[:, None] * np.linspace(1, -1, len(WALK)); u = np.linspace(0, 1, 46); k = len(WALK); r = np.stack([np.interp(u * (k - 1), np.arange(k), WALK[:, j]) for j in (2, 3)]); L = np.stack([np.interp(u * (k - 1), np.arange(k), P[0, :, j]) * np.ones((n, 1)) if n == 1 else np.stack([np.interp(u * (k - 1), np.arange(k), P[i, :, j]) for i in range(n)]) for j in range(3)], -1); o.append(("trunk", tube(L, r[0], r[1], 18, (-1.0, 0, 0), keel=-.45), True))
    for sg in (1, -1):
        for i, (y, span, out) in enumerate(((.0090, .0100, .0150), (.0010, .0010, .0185), (-.0075, -.0110, .0165))): fy, lf = leg_at(ph + (.5 if (i + (sg > 0)) % 2 else 0) + .03 * i, y + span, .0120); J = np.stack([np.stack([np.full(n, sg * .0060), np.full(n, y), np.full(n, .0050)], -1), np.stack([np.full(n, sg * (.0060 + out * .52)), y + (fy - y) * .45, .0125 + .0030 * lf], -1), np.stack([np.full(n, sg * (.0060 + out * .86)), y + (fy - y) * .86, .0046 + .0036 * lf], -1), np.stack([np.full(n, sg * (.0060 + out)), fy, .0006 + .0034 * lf], -1)], 1); o.append((f"leg{sg}{i}", bones(J, [(.0015, .0011), (.0010, .0006), (.0006, .0004)], 6, (0, 1.0, .2), fine=1, least=thin), True))
        o.append((f"eye{sg}", eyeball(P[:, 2] + np.array([sg * .0036, .0004, .0012]), np.repeat(unit(np.array([[sg * .8, .45, .35]])), n, 0), .0010, 8), True))
    return o
STRIDE = .0120 / .62
def walker_paint(name, P):
    R, C_ = P.shape[:2]; u = np.linspace(0, 1, R)[:, None]; a = ring(C_)[None]; up = np.sin(a)
    if name == "trunk":
        y = u * (len(WALK) - 1); edge = np.max([np.exp(-((y - q) / .55) ** 2) for q in (6, 9, 12, 15)], 0) * np.ones_like(a); c = mixc((.030, .021, .020), (.105, .050, .032), smooth(up, .2, .95) * np.ones_like(u)); c = mixc(c, HORN, edge * .75 * smooth(up, -.1, .2)); spot = smooth(np.abs(np.abs(np.cos(a)) - .55), .16, .06) * smooth(up, .3, .5) * np.max([np.exp(-((y - q) / .7) ** 2) for q in (5, 8, 10.6, 13.6)], 0); c = mixc(c, PALE, spot * .55); return mixc(c, BARE, smooth(-up, .1, .4) * np.ones_like(u)), 1.0, (0, .38, .1), None
    if name.startswith("eye"): return (.008, .006, .006), 1.0, (0, .1, 0), None
    return mixc((.050, .030, .026), HORN, smooth(u, .75, 1) * np.ones_like(a)), 1.0, (0, .45, .1), None
def feelers(n, k, root, long, t, feel, spread, low, w):
    o, s = [], np.linspace(0, 1, k)
    for sg in (1, -1): a = spread + .34 * np.sin(2.3 * t + 1.7 * sg) + .16 * np.sin(5.1 * t + sg) + feel * sg; d = np.stack([sg * np.sin(a), np.cos(a), np.full(n, .30)], -1); q = root * np.array([sg, 1, 1.0]) + d[:, None] * (long * s)[None, :, None]; q[..., 2] = np.maximum(q[..., 2] - low * long * s ** 2 * (1 + .25 * np.sin(3.1 * t + sg))[:, None], .0005); o.append(q)
    return np.stack(o, 1), np.tile(np.interp(s, [0, .1, .9, 1], [.00050, .00036, .00026, .00030]) * w, (2, 1)), np.tile(np.array([.36, .26, .19]), (2, 1))
def walker_lines(n, k=16, ph=0, t=0, feel=0, thin=0): t, feel = many(n, t, feel); return feelers(n, k, np.array([.0022, .0205, .0050]), .0260, t, feel, .55, .55, 1.0)
GNAT = np.array([[.0098, .0062, .0004, .0004], [.0092, .0064, .0011, .0011], [.0078, .0070, .0016, .0016], [.0062, .0074, .0012, .0012], [.0050, .0078, .0018, .0020], [.0022, .0086, .0027, .0030], [-.0006, .0082, .0022, .0024], [-.0022, .0076, .0013, .0014], [-.0045, .0072, .0020, .0020], [-.0080, .0062, .0021, .0020], [-.0115, .0050, .0016, .0015], [-.0145, .0040, .0008, .0008], [-.0158, .0036, .0002, .0002]])
def gnat(n, ph=0, t=0, open_=0, thin=0):
    """Sitting or walking: the wings lie shut over its back. open_: 1 = spread and beating too fast to be seen, drawn as the space they sweep."""
    ph, t, open_, thin = many(n, ph, t, open_, thin); P = np.zeros((n, len(GNAT), 3)); P[..., 1:] = GNAT[None, :, :2]; u = np.linspace(0, 1, 30); r = along(np.concatenate([GNAT[None, :, 2:], 0 * GNAT[None, :, :1]], -1), u)[0]; o = [("trunk", tube(along(P, u), r[:, 0], r[:, 1], 12, (-1.0, 0, 0)), True)]
    for sg in (1, -1):
        for i, (y, span, out) in enumerate(((.0040, .0075, .0080), (.0018, .0002, .0110), (-.0004, -.0095, .0105))): fy, lf = leg_at(ph + (.5 if (i + (sg > 0)) % 2 else 0), y + span, .0060); J = np.stack([np.stack([np.full(n, sg * .0016), np.full(n, y), np.full(n, .0070)], -1), np.stack([np.full(n, sg * (.0016 + out * .55)), y + (fy - y) * .42, .0118 + .0012 * lf], -1), np.stack([np.full(n, sg * (.0016 + out * .92)), y + (fy - y) * .90, .0030 + .0016 * lf], -1), np.stack([np.full(n, sg * (.0016 + out)), fy, .0004 + .0014 * lf], -1)], 1); o.append((f"leg{sg}{i}", bones(J, [(.00050, .00036), (.00034, .00022), (.00022, .00016)], 5, (0, 1.0, .2), fine=1, least=thin), True))
        s, v = np.linspace(0, 1, 9)[:, None], np.linspace(0, 1, 7)[None]; wd = .0054 * np.sin(np.pi * np.clip(s * .93 + .05, 0, 1) ** .8) ** .8; sit = st((.0004 + wd * (v - .28)), .0020 - .0205 * s, .0112 - .0042 * s - 1.5 * wd * np.abs(v - .28) ** 1.3 + .0002 * np.cos(np.pi * 6 * v)); fl = st(.0022 + .0195 * s * np.cos(.35 * (1 - 2 * v)), .0032 - .0050 * s * (1 - .2 * v), .0106 + .0195 * s * np.sin(1.25 * (v - .42))); q = lerp(sit[None], fl[None], open_[:, None, None, None]) * np.array([sg, 1, 1.0]); o.append((f"wing{sg}", q if sg > 0 else q[:, :, ::-1], False)); o.append((f"eye{sg}", eyeball(P[:, 2] + np.array([sg * .0011, .0002, .0004]), np.repeat(unit(np.array([[sg * .85, .4, .3]])), n, 0), .0009, 8), True))
    return o
def gnat_paint(name, P, spread=False):
    R, C_ = P.shape[:2]; u = np.linspace(0, 1, R)[:, None]; a = ring(C_)[None]
    if name == "trunk": y = u * (len(GNAT) - 1); band = .5 + .5 * np.cos(TAU * (y - 7.4) / 1.15); dusty = mixc(COAT, PALE, .50 * np.ones_like(u * a)); c = mixc(dusty, COAT, smooth(np.sin(a), .1, .9) * np.ones_like(u)); return mixc(c, PALE, smooth(band, .55, .9) * smooth(y, 7.2, 8) * .75 * np.ones_like(a)), 1.0, (0, .7, .5), None          # paler than the arm it sits on
    if name.startswith("wing"): v = np.linspace(0, 1, C_)[None]; U = np.zeros((R, C_, 3)); U[..., 0], U[..., 1], U[..., 2] = u, v * 5, 4; return mixc(mixc(np.array(BARE) * 1.4, FAN, .55), PALE, (.18 + .30 * smooth(u, .5, 1)) * np.ones_like(v)), .16 if spread else .80, (.75, .35, .1), U
    if name.startswith("eye"): return (.010, .007, .006), 1.0, (0, .1, 0), None
    return (.060, .038, .030), 1.0, (0, .5, .1), None
def gnat_lines(n, k=16, ph=0, t=0, open_=0, thin=0): t, = many(n, t); return feelers(n, k, np.array([.0008, .0088, .0074]), .0210, t, 0 * t, .42, .30, .62)
FLYER = Kind(flyer, flyer_paint, flyer_lines); HOPPER = Kind(hopper, hopper_paint, hopper_lines); WALKER = Kind(walker, walker_paint, walker_lines); GNATS = Kind(gnat, gnat_paint, gnat_lines); GNATS_AIR = Kind(gnat, lambda a, b: gnat_paint(a, b, True), gnat_lines, open_=1)
if __name__ == "__main__":
    for k in (FLYER, HOPPER, WALKER, GNATS): print(len(k.V), len(k.F), np.isfinite(k.V).all(), k.V.min(0).round(4), k.V.max(0).round(4))
