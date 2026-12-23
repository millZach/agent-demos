"""What the hands wear and hold, as points and faces (numpy only): sleeve with a rolled cuff, red thread, fine hair, cup, bubbles, the head for the reflection."""
import math
import numpy as np
import cupshape, skel

TAU = 2 * math.pi
CARD = (.40, -.012, .20)              # our portrait for the mirror in the brew: camera distance, height, half width at the eyes (m, head space)


def noise(p, seed=0):
    p = np.asarray(p, float); i = np.floor(p).astype(np.int64); u = p - i; u = u * u * u * (u * (u * 6 - 15) + 10); out = np.zeros(len(p))
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = (i[:, 0] + dx) * 374761393 + (i[:, 1] + dy) * 668265263 + (i[:, 2] + dz) * 2147483647 + seed * 1274126177; h = (h ^ (h >> 13)) * 1274126177; h = h ^ (h >> 16)
                w = (u[:, 0] if dx else 1 - u[:, 0]) * (u[:, 1] if dy else 1 - u[:, 1]) * (u[:, 2] if dz else 1 - u[:, 2]); out += w * ((h & 0xFFFFFF) / 0x7FFFFF - 1)
    return out


def sst(a, b, x):
    x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


def tube_faces(ns, na, close=True):
    i = np.arange(ns * na).reshape(ns, na); j = np.roll(i, -1, 1); return np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4)


def sleeve(seed, na=176):
    """Along the arm of the right hand's rest pose (arm straight back along -y): shirt sleeve from the shoulder to mid-forearm, end rolled up three times.
    One long strip of cloth: down the arm, over the roll, round its front edge and back inside. Returns points, faces, cloth coordinates, weights by bone."""
    E, S = -skel.FORE, -skel.FORE - skel.UPPER
    # place along the arm (m) and height over the skin (m) of the strip
    line = np.array([(S + .010, .030), (S + .06, .026), (E - .10, .017), (E - .03, .015), (E + .03, .013), (-.178, .0095), (-.1702, .0092), (-.1690, .0112), (-.1700, .0142), (-.1676, .0168), (-.160, .0172), (-.150, .0160), (-.1465, .0152), (-.1440, .0158), (-.134, .0160), (-.124, .0150), (-.1185, .0125), (-.1165, .0095), (-.1180, .0066), (-.124, .0050), (-.140, .0046), (-.158, .0044)])
    k = np.concatenate([[2 * line[0] - line[1]], line, [2 * line[-1] - line[-2]]]); pts = []
    for i in range(1, len(k) - 2):
        a, b, c, d = k[i - 1:i + 3]; t = np.linspace(0, 1, 30, endpoint=False)[:, None]; m0, m1 = (c - a) / 2, (d - b) / 2; L = np.linalg.norm(c - b); m0 *= min(1, 1.3 * L / (np.linalg.norm(m0) + 1e-9)); m1 *= min(1, 1.3 * L / (np.linalg.norm(m1) + 1e-9)); pts.append((2 * t ** 3 - 3 * t ** 2 + 1) * b + (t ** 3 - 2 * t ** 2 + t) * m0 + (3 * t ** 2 - 2 * t ** 3) * c + (t ** 3 - t ** 2) * m1)
    q = np.concatenate(pts + [line[-1:]]); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); want = [0]
    while want[-1] < d[-1]:                                                # fine at the roll, wider towards the shoulder
        y = np.interp(want[-1], d, q[:, 0]); want.append(want[-1] + (.00075 if y > -.182 else .0030))
    s = np.array(want[:-1]); y, h = np.interp(s, d, q[:, 0]), np.interp(s, d, q[:, 1]); ns = len(s); a = np.arange(na) / na * TAU; Y, A = np.repeat(y, na), np.tile(a, ns); Hh, Sg = np.repeat(h, na), np.repeat(s, na)
    fw = np.interp(-Y, [.08, .14, .2, .26, .33, .45, .56], [.0335, .038, .042, .0435, .043, .047, .052]); fd = np.interp(-Y, [.08, .14, .2, .26, .33, .45, .56], [.0225, .0285, .032, .0345, .040, .047, .052]); fp = np.interp(-Y, [.08, .14, .2, .26, .33, .45, .56], [.0245, .0295, .033, .035, .040, .046, .052])
    ca, sa = np.cos(A), np.sin(A); rad = 1 / np.sqrt((ca / fw) ** 2 + (sa / np.where(sa > 0, fd, fp)) ** 2)
    c3 = lambda f, g, sd, w=0.0: noise(np.stack([ca * f + Y * w, sa * f, Y * g + sd], 1), seed + sd)
    ridge = lambda v: (1 - np.abs(v) * 2.2).clip(-.6, 1)                   # folds are narrow on top and wide between
    cuff = sst(-.176, -.166, Y); near_elbow = np.exp(-((Y - E) / .06) ** 2); push = np.exp(-((Y + .195) / .030) ** 2)
    amp = (1 - cuff) * (.0036 + .0042 * near_elbow + .0040 * push)
    fold = amp * (ridge(c3(1.3, 16, 3, 9.0)) * .8 + ridge(c3(1.9, 34, 5, -14.0)) * .55 + .35 * c3(3.0, 60, 7))
    roll = cuff * (.0017 * c3(1.6, 9, 11) + .0011 * ridge(c3(2.6, 70, 13, 20.0)) + .0005 * c3(6, 160, 17)); lay = cuff * .0022 * np.sin(A * 1.0 + 1.3 + seed) * (Hh > .008)
    r = rad + Hh * (1 + .25 * c3(1.2, 7, 19)) + fold + roll + lay; r = np.maximum(r, rad + .0025)
    edge = cuff * (.0032 * noise(np.stack([ca * 1.4, sa * 1.4, 0 * ca + seed], 1), seed + 23) + .0014 * noise(np.stack([ca * 4, sa * 4, 0 * ca + seed], 1), seed + 29))        # the cuff is never quite straight
    P = np.stack([ca * r, Y + edge, sa * r], 1); worn = np.clip(np.abs(fold) / .006 + np.repeat((np.abs(np.gradient(h, s)) > .6), na) * .7, 0, 1)
    up = 1 - sst(E - .040, E + .040, Y); f2 = sst(-.165, -.045, Y); W = {"upper": up, "fore": (1 - up) * (1 - f2), "fore2": (1 - up) * f2}
    return P, tube_faces(ns, na), np.stack([A * .042, Sg, worn * .001], 1), W


def tee(seed=8, na=132):
    """The stranger's T-shirt sleeve: from the shoulder to the middle of the upper arm, wide, soft, with a stitched hem."""
    E, S = -skel.FORE, -skel.FORE - skel.UPPER; y = np.concatenate([np.linspace(S - .035, E - .110, 60), np.linspace(E - .1095, E - .0915, 16), [E - .0908, E - .0912, E - .0935], np.linspace(E - .098, E - .125, 8)]); h = np.concatenate([np.linspace(.016, .017, 60), np.linspace(.0168, .0165, 16), [.0150, .0130, .0125], np.linspace(.0122, .0120, 8)]); h[58:61] -= .0009; ns = len(y); a = np.arange(na) / na * TAU
    Y, A, Hh = np.repeat(y, na), np.tile(a, ns), np.repeat(h, na); ca, sa = np.cos(A), np.sin(A); k = 1.12; w = np.interp(-Y, [.25, .33, .45, .58], [.043, .046, .050, .060]) * k; u = np.interp(-Y, [.25, .33, .45, .58], [.036, .043, .049, .060]) * k; r = 1 / np.sqrt((ca / w) ** 2 + (sa / u) ** 2)
    n3 = lambda f, g, sd, tw=0.0: noise(np.stack([ca * f + Y * tw, sa * f, Y * g + sd], 1), seed + sd); ridge = lambda v: (1 - np.abs(v) * 2.0).clip(-.5, 1); free = sst(S - .02, E - .10, Y); fold = .0062 * ridge(n3(1.4, 6, 1, 6.0)) + .0036 * ridge(n3(2.4, 13, 3, -11.0)) + .0008 * n3(7, 70, 5); edge = free ** 3 * (.0055 * n3(1.5, 0, 7) + .0045 * np.sin(A * 2 + .4)); R = r + Hh * (1 + .35 * n3(1.1, 3, 9)) + fold; P = np.stack([ca * R, Y + edge, sa * R], 1); up = 1 - sst(E - .040, E + .040, Y)
    return P, tube_faces(ns, na), np.stack([A * .055, Y, np.clip(np.abs(fold) / .008, 0, 1) * .001], 1), {"upper": up, "fore": 1 - up}


def thread(v, seed=3):
    """Three turns of red cotton lying on the wrist, a small knot on the back of it, two frayed ends. v: skin points of the hand (rest pose)."""
    near = v[(v[:, 1] > -.034) & (v[:, 1] < -.006)]; ang = np.arctan2(near[:, 2], near[:, 0]); rr = np.hypot(near[:, 0], near[:, 2]); r = np.random.default_rng(seed); P, F, U = [], [], []; count = 0

    def skin(a, y):
        d = (((ang - a + math.pi) % TAU - math.pi) * .026) ** 2 + (near[:, 1] - y) ** 2; i = np.argpartition(d, 10)[:10]; return rr[i].max()

    def tube(c, rad, m=10):
        nonlocal count
        c = np.asarray(c); t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; ref = np.where(np.abs(t[:, 1:2]) > .9, [[1.0, 0, 0]], [[0, 1.0, 0]]); u = np.cross(t, ref); u /= np.linalg.norm(u, axis=1)[:, None]; w = np.cross(t, u); a = np.arange(m) / m * TAU; s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); rad = np.broadcast_to(rad, len(c))
        tw = 1 + .20 * np.cos(2 * (a[None] + s[:, None] / .0024 * TAU))      # two plies twisted together
        q = c[:, None] + (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * w[:, None]) * (rad[:, None] * tw)[..., None]; P.append(q.reshape(-1, 3)); F.append(tube_faces(len(c), m) + count); U.append(np.stack([np.repeat(s, m), np.tile(a / TAU, len(c)), 0 * np.repeat(s, m)], 1)); count += len(c) * m
    n = 900; a = np.linspace(0, 3 * TAU, n) + 1.9; k = np.linspace(0, 3, n); rad = .00060; y = -.0205 + k * .0019 + .0011 * np.sin(a * 1.0 + .7) * np.sin(k * 2.1 + .4) + .0005 * np.sin(2.3 * a)
    R = np.array([skin((b + math.pi) % TAU - math.pi, c) for b, c in zip(a, y)]); R = np.convolve(np.pad(R, 12, mode="edge"), np.ones(25) / 25, "valid") + rad * 1.05 + .0004 * (np.sin(a * 1.7 + 1) > .93); tube(np.stack([np.cos(a) * R, y, np.sin(a) * R], 1), rad)
    K = np.array([math.cos(1.9) * (R[0] + .0009), -.0178, math.sin(1.9) * (R[0] + .0009)]); o = K / np.linalg.norm(K * [1, 0, 1]) * [1, 0, 1]; sd = np.cross(o, (0, 1, 0)); t = np.linspace(0, TAU * 1.5, 70)          # the knot: a small overhand lump
    tube(K + np.outer(np.cos(t) * .0011, sd) + np.outer(np.sin(2 * t) * .0009, (0, 1, 0)) + np.outer(.0005 + .0006 * np.sin(3 * t), o), rad * 1.02); t = np.linspace(0, TAU, 40); tube(K + np.outer(np.cos(t) * .0008, (0, 1, 0)) + np.outer(np.sin(t) * .0010, o) + np.outer(.0002 * t, sd), rad * .98)
    for q, (dy, ds, ln) in enumerate(((.8, 1.0, .013), (.35, -1.0, .010))):
        t = np.linspace(0, 1, 34); c = K + np.outer(t * ln * dy, (0, 1, 0)) + np.outer(t * ln * ds * .8, sd) + np.outer(.0006 + .0022 * np.sin(t * 2.6) - .0016 * t ** 2, o) + np.outer(np.sin(t * 5 + q) * .0007, sd); tube(c, rad * (1 - .12 * t))
        for b in range(9):                                                 # frayed into single fibres
            g = np.linspace(0, 1, 9); e = r.normal(0, 1, 3) * .0011; dirn = (c[-1] - c[-4]) / np.linalg.norm(c[-1] - c[-4]); tube(c[-2] + np.outer(g * r.uniform(.0018, .0042), dirn) + np.outer(g ** 1.6, e), .00009, 4)
    return np.concatenate(P), np.concatenate(F), np.concatenate(U)


def hair(v, n, up, isf, s, finger, count=950, seed=5, strong=1.0):
    """Fine hairs: thin three-sided threads lying along the skin of the forearm, the edge of the hand and the first finger bones. Returns points, faces, root index."""
    r = np.random.default_rng(seed); y = v[:, 1]; x = v[:, 0]; w = np.where(y < -.022, sst(-.05, .5, up) * .9 + .12, 0) * (1 + 1.2 * sst(-.03, -.10, y)); w = w + np.where((y > .012) & (isf < .3), sst(.25, .8, up) * sst(.004, .030, x) * .22 * strong, 0) + np.where((isf > .9) & (finger > 0) & (s > 12) & (s < 31), sst(.5, .95, up) * .55 * strong, 0); w = np.maximum(w, 0); pick = r.choice(len(v), count, p=w / w.sum(), replace=False)
    P, F, I = [], [], []; seg = 6
    for c, i in enumerate(pick):
        nn = n[i]; flow = np.array([.45 * np.sign(x[i]) + r.normal(0, .3) + (.6 if y[i] > 0 else 0), .75 + r.normal(0, .2), r.normal(0, .15)]); t = flow - nn * (flow @ nn); t /= np.linalg.norm(t); L = r.uniform(.005, .0115) * (1.15 if y[i] < 0 else .55) * (.85 + .3 * strong); k = np.linspace(0, 1, seg); lift = r.uniform(.28, .5); side = np.cross(nn, t); curve = r.normal(0, .18)
        q = v[i] - nn * .0003 + np.outer(k * L, t) + np.outer(L * lift * (k - .62 * k * k), nn) + np.outer(L * curve * k * k, side); rad = .000034 * (1 - .8 * k) * (.8 + .5 * strong) + .000004; a = np.arange(3) / 3 * TAU; P.append((q[:, None] + (np.cos(a)[None, :, None] * side + np.sin(a)[None, :, None] * nn) * rad[:, None, None]).reshape(-1, 3)); F.append(tube_faces(seg, 3) + c * seg * 3); I.append(np.full(seg * 3, i))
    return np.concatenate(P), np.concatenate(F), np.concatenate(I)


def cup(na=420):
    """Turned bowl. Returns points, faces, `cup` (profile place mm, distance to the crack mm, inside) and `wear` (rim, wet, stain)."""
    line = np.concatenate([cupshape.smooth_line(cupshape.OUTER, 78), cupshape.smooth_line(cupshape.OUTER[-1:] + cupshape.RIM + cupshape.INNER[:1], 24)[1:], cupshape.smooth_line(cupshape.INNER, 62)[1:]]); ns = len(line); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]); top = np.argmax(line[:, 1]); inside = sst(s[top] - .002, s[top] + .003, s)
    a = np.arange(na) / na * TAU; A, R, Z, I, S = np.tile(a, ns), np.repeat(line[:, 0], na), np.repeat(line[:, 1], na), np.repeat(inside, na), np.repeat(s, na); ca, sa = np.cos(A), np.sin(A); nz = lambda f, g, sd: noise(np.stack([ca * f, sa * f, Z * g + sd], 1), sd)
    t = np.gradient(line, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; nr, nh = np.repeat(t[:, 1], na), np.repeat(-t[:, 0], na)                    # outward across the profile
    R = R * cupshape.wobble(A, Z); out = 1 - I; rim = np.exp(-(np.repeat(s - s[top], na) / .0042) ** 2); body = sst(.010, .024, R)
    d = out * body * (.00022 * np.sin(S / .0031 * TAU + 1.6 * nz(1.2, 20, 3)) * (.5 + .5 * nz(1.5, 30, 5)) + .00045 * nz(1.7, 28, 7)) + I * .00012 * np.sin(S / .0024 * TAU) * body
    d += out * .00055 * np.maximum(0, np.cos(A * 13 + nz(1, 10, 9) * 2)) ** 3 * sst(-.030, -.050, Z) * body                                  # knife cuts near the foot
    d -= rim * (.00035 + .00060 * np.maximum(0, nz(2.2, 5, 11)) + .00030 * nz(7, 5, 13))                                                      # rim worn down by mouths and hands
    for at, w, dp in ((2.05, .055, .0011), (5.1, .03, .0006), (3.9, .09, .0005)):
        d -= rim * dp * np.exp(-((((A - at + math.pi) % TAU) - math.pi) / w) ** 2)
    P = np.stack([ca * (R + nr * d), sa * (R + nr * d), Z + nh * d], 1); depth = np.abs(np.repeat(s - s[top], na)); wander = .0011 * noise(np.stack([depth / .0045, depth * 0, depth * 0 + 3], 1), 31) + .0005 * noise(np.stack([depth / .0014, depth * 0, depth * 0 + 5], 1), 33); arc = ((A - 2.42 + math.pi) % TAU - math.pi) * np.maximum(R, .004) - wander * depth / (depth + .003); reach = np.where(I > .5, .013, .027); crack = arc * 1e3 + np.sign(arc) * np.maximum(0, depth - reach) * 1e3 * .35; crack = np.where(depth > reach + .002, 9 * np.sign(arc + 1e-9), crack)
    film = .0058 + .0016 * nz(1.6, 0, 17) + .0010 * nz(5, 0, 19); wet = I * (1 - sst(film - .0004, film + .0010, Z)); drip = I * np.maximum(0, nz(9, 0, 21) - .35) * 1.3 * (Z > film) * (1 - sst(.007, .011, Z)); wet = np.clip(wet + drip, 0, 1); stain = I * np.exp(-((Z - film) / .0007) ** 2) * .8 + I * np.exp(-((Z - .0012) / .0008) ** 2) * .5
    return P, tube_faces(ns, na), np.stack([S * 1e3, np.clip(crack, -9, 9), I], 1), np.stack([np.clip(rim * .9 + .30 * out * np.maximum(0, nz(2, 20, 23)), 0, 1), wet, np.clip(stain, 0, 1)], 1)


def bubbles(count=34, seed=9):
    """Places (share of the radius, angle, size) of the fine bubbles, most of them in clusters along the wall."""
    r = np.random.default_rng(seed); out = []; seats = [.55, 1.0, 2.75, 3.05, 4.4, 5.55]
    while len(out) < count:
        a = (seats[r.integers(len(seats))] + r.normal(0, .13)) % TAU; size = float(np.clip(r.lognormal(-7.45, .42), .00026, .0013)); rho = 1 - (size * .9 + abs(r.normal(0, .0011))) / .052; x = np.array([math.cos(a), math.sin(a)]) * rho
        if all(np.hypot(*(x - np.array([math.cos(b), math.sin(b)]) * q)) * .052 > (size + z) * .93 for q, b, z in out):
            out.append((rho, a, size))
    return out


def dome(m=14, n=6):
    a = np.arange(m) / m * TAU; b = np.linspace(0, math.pi / 2 * .96, n); P = np.stack([np.outer(np.cos(b), np.cos(a)), np.outer(np.cos(b), np.sin(a)), np.repeat(np.sin(b), m).reshape(n, m) * .86], -1).reshape(-1, 3); i = np.arange(n * m).reshape(n, m); j = np.roll(i, -1, 1); return P, np.concatenate([np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4)])


def card(scale=.80, up=.010):
    """The gently curved card that carries our portrait in front of the round hair. Returns points, faces and `rest`: x, y = place in the photograph (0 to 1), z = share of the way to the edge of the head."""
    D, Z, H = CARD; n = 48; a, b = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n), indexing="ij"); x, z = a * H, Z + b * H; rho = np.hypot(x, z - .002); y = .012 - .085 * np.clip(rho / .14, 0, 1.45) ** 2; C = np.array([0, D, Z]); P = np.stack([x, 0 * x, z], -1); P = C + (P - C) * ((D - y) / D)[..., None]; I = np.arange(n * n).reshape(n, n)
    e = np.hypot(P[..., 0] * scale / .119, (P[..., 2] * scale - .002) / .127); return (P * scale + [0, 0, up]).reshape(-1, 3), np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4), np.stack([.5 - a / 2, .5 + b / 2, e], -1).reshape(-1, 3)


def head(seed=4):
    """Seen only as a dark shape in the brew: a face looking down, round hair, a few loose curls at its edge. Origin between the eyes, +y ahead of the face, z up.
    Returns hair (points, faces), face, two glints, and the ring of sky behind it all (points, faces, place)."""
    P, F = [], []; c = 0; r = np.random.default_rng(seed); a, b = np.meshgrid(np.arange(96) / 96 * TAU, np.linspace(.02, math.pi - .02, 60)); ca, sb = np.cos(a), np.sin(b); f = tube_faces(60, 96)
    q = np.stack([ca * sb * .119, np.sin(a) * sb * .088 - .104, np.cos(b) * .127 + .002], -1).reshape(-1, 3); q = q * (1 + .030 * noise(q * 26, 3) + .018 * noise(q * 70, 5))[:, None]; P.append(q * [.90, 1, .92] - [0, 0, .008]); F.append(f); c = len(q)          # the mass of the hair; the curls at its edge are in the photograph on the card
    for k in range(0):                                                   # its edge is a fuzz of small tight curls that overlap, their ends hidden in the mass
        a_ = k / 140 * TAU + r.uniform(-.06, .06); d = np.array([math.cos(a_) * .119, 0, math.sin(a_) * .127]); side = np.array([-math.sin(a_), 0, math.cos(a_)]); u = d / np.linalg.norm(d); R = r.uniform(.0035, .0085); m = 6; h = np.radians(np.linspace(-125, 125, 26)); lean = r.uniform(-.5, .5); tw = r.uniform(-.006, .006)
        p = d * (.985 + r.uniform(-.02, .03)) + np.array([0, -.100 + r.uniform(-.035, .035), .002]) - u * R * r.uniform(.10, .75) + np.outer(np.cos(h) * R, u) + np.outer(np.sin(h) * R * 1.15 + np.cos(h) * R * lean, side) + np.outer(np.sin(h) * tw, (0, 1, 0)); w = np.full(26, r.uniform(.0014, .0026)); e = np.arange(m) / m * TAU; tg = np.gradient(p, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; n1 = np.cross(tg, (0, 1, 0)); n1 /= np.linalg.norm(n1, axis=1)[:, None]; n2 = np.cross(tg, n1)
        q = p[:, None] + (np.cos(e)[None, :, None] * n1[:, None] + np.sin(e)[None, :, None] * n2[:, None]) * w[:, None, None]; P.append(q.reshape(-1, 3)); F.append(tube_faces(26, m) + c); c += 26 * m
    X, Z = ca * sb, np.cos(b); Y = np.sin(a) * sb; x, z = X * .070, Z * .104 - .018; G2 = lambda u, v, su, sv: np.exp(-((x - u) / su) ** 2 - ((z - v) / sv) ** 2); front = np.clip(Y, 0, 1) ** .5
    y = Y * .090 - .088 + front * (.021 * G2(0, -.030, .011, .020) + .010 * G2(0, -.006, .009, .026) + .006 * G2(0, .022, .045, .010) - .008 * (G2(.031, .000, .014, .010) + G2(-.031, .000, .014, .010)) + .007 * G2(0, -.062, .022, .010) + .006 * G2(0, -.092, .020, .014) + .004 * (G2(.036, -.032, .018, .018) + G2(-.036, -.032, .018, .018))); face = np.stack([x, y, z], -1).reshape(-1, 3)
    s_, sf = np.meshgrid(np.arange(12) / 12 * TAU, np.linspace(.05, math.pi - .05, 8)); ball = np.stack([np.cos(s_) * np.sin(sf), np.sin(s_) * np.sin(sf), np.cos(sf)], -1).reshape(-1, 3) * .0008; gl = np.concatenate([ball + [x_ * .80, .0100, .0032] for x_ in (-.0292, .0312)]); gf = np.concatenate([tube_faces(8, 12), tube_faces(8, 12) + len(ball)])
    n = 240; h = np.arange(n) / n * TAU; k = np.linspace(0, 1, 7); hp = np.stack([np.concatenate([np.cos(h) * (.112 + .026 * u) for u in k]), np.full(n * 7, -.118), np.concatenate([np.sin(h) * (.120 + .026 * u) + .002 for u in k])], 1); hr = np.stack([np.repeat(k, n), np.tile(h, 7), np.zeros(n * 7)], 1)
    return (np.concatenate(P), np.concatenate(F)), (face, f), (gl, gf), (hp, tube_faces(7, n), hr)
