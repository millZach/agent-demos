"""tw30_jump.py: builds lib/tw30_jump.blend, the trail builders' wooden ramp, in world place (course10).  Inside: x = to the right, y = along the trail from the lip, z above the trail line"""
import sys, os; sys.path.insert(0, "/root/collie/work"); os.environ["FPS"] = "120"; os.environ.setdefault("GAPW", "8"); import course10 as C, tw30_wood as W, bpy, math, time, numpy as np
from tw30_lib import *
T0 = time.time(); g = np.random.default_rng(41); K = lambda y: C.kick(np.minimum(C.S_LIP + np.asarray(y, float), C.S_LIP)); PG = D + "tex/wood_planks_grey"
def mplank():
    s = Nodes("tw30_plank"); uv = s.uv(); o = s.obj(); a = s.attr("tw"); M_, G_, B = s.sep(a.outputs["Color"])[:3]; pt = s.uv("pl"); c0 = s.img(PG + "_diff.jpg", uv); n = s.noise(pt, 7, 5, .62); n2 = s.noise(pt, 42, 4, .65); fib = s.noise(s.map(pt, (5, 170, 5)), 1, 5, .7); tone = a.outputs["Alpha"]
    c = s.hsv(c0, .60); c = s.mix(tone, s.mul(c, (.42, .33, .26)), s.mul(c, (1.62, 1.22, .88))); c = s.scale(c, s.ramp(fib, .25, .75, .55, 1.40)); crk = s.ramp(s.noise(s.map(pt, (1.3, 46, 5)), 1, 4, .55, .3), .30, .335, .12, 1.); c = s.scale(c, crk); c = s.mix(s.math("MULTIPLY", s.ramp(B, .15, .9), .75), c, (.050, .023, .012))
    mud = s.ramp(s.math("ADD", M_, s.math("ADD", s.math("MULTIPLY_ADD", n, 1., -.5), s.math("MULTIPLY_ADD", n2, .6, -.3))), .25, .75); c = s.mix(s.math("MULTIPLY", mud, .93), c, s.mix(n2, (.040, .027, .017), (.100, .068, .044))); alg = s.math("MULTIPLY", s.ramp(s.math("ADD", G_, s.math("MULTIPLY_ADD", n, 1., -.5)), .15, .9), .75); c = s.mix(alg, c, s.mix(n2, (.022, .026, .008), (.056, .062, .016)))
    wet = s.ramp(s.noise(pt, 2.6, 4, .6), .36, .52); c = s.scale(c, s.ramp(wet, 0, 1, .82, .50)); r = s.mix(wet, s.ramp(fib, .2, .8, .46, .66), s.ramp(n2, .3, .7, .20, .42)); r = s.mix(mud, r, s.ramp(n, .35, .65, .50, .86)); h = s.math("ADD", s.math("ADD", s.math("MULTIPLY", fib, .8), s.math("MULTIPLY", crk, 1.1)), s.math("MULTIPLY", mud, s.math("MULTIPLY_ADD", n2, 1.6, .5))); return s.set(color=c, rough=r, spec=s.ramp(mud, 0, 1, .36, .14), normal=s.bump(h, .0042, .9))
def mnail():
    s = Nodes("tw30_nail"); n = s.noise(s.obj(), 220, 3); return s.set(color=s.mix(n, (.020, .010, .007), (.060, .034, .022)), rough=.7, metal=0., spec=.3)
PLK, NAIL = mplank(), mnail(); MATS = W.M + W.SC + [PLK, NAIL]; iP, iN = len(MATS) - 2, len(MATS) - 1; ps, UV2 = [], []
# ------------------------------------------------------------------ deck: split cedar boards, each with its own width, twist and wane
n_ = 27; w_ = g.choice([.55, .72, .85, 1., 1.15, 1.35, 1.6], n_) * g.uniform(.94, 1.06, n_); w_ = w_ / w_.sum() * C.KICK_L; ye = -C.KICK_L + np.r_[0, np.cumsum(w_)]; ST = (-.60, 0., .60); tops = []
for j in range(n_):
    y0, y1 = ye[j], ye[j + 1]; w = y1 - y0 - (g.uniform(.006, .020) if g.random() < .8 else g.uniform(.026, .040)); yc = (y0 + y1) / 2; Lx = 1.71 + float(np.clip(g.normal(0, .095), -.20, .17)); xo = g.normal(0, .042); th = g.uniform(.032, .058); nx, k = int(Lx / .0095), 21; lip = j == n_ - 1
    # cross-section: closed ring, top first; r = edge radius
    r = g.uniform(.007, .017) if not lip else .016; a = np.linspace(0, math.pi / 2, 5); up = np.r_[np.c_[-w / 2 + r - r * np.cos(a), -r + r * np.sin(a)], np.c_[np.linspace(-w / 2 + r, w / 2 - r, k)[1:-1], np.zeros(k - 2)], np.c_[w / 2 - r + r * np.sin(a), -r + r * np.cos(a)]]; dn = np.c_[np.linspace(w / 2, -w / 2, 7), np.full(7, -th)]; sec = np.r_[up, dn]; q = len(sec); X = np.linspace(-Lx / 2, Lx / 2, nx); XX, I = np.meshgrid(X, np.arange(q), indexing="ij"); XX, I = XX.ravel(), I.ravel(); sy, sz = sec[I, 0], sec[I, 1]; sd = 300 + j
    top = sm(sz, -r, 0); q_ = np.c_[XX * 1.5, np.sign(sy) * 5., 0 * XX]; am = g.uniform(.004, .014); fr_ = np.clip(.35 + fbm(q_, sd, 2) + .35 * fbm(q_ * [6, 1, 1], sd + 60, 3), 0, 1.5) * am; bite = (np.clip(.10 + 1.1 * fbm(q_ * [1.6, 1, 1], sd + 61, 2), 0, 1) * .030 * (.55 + .45 * np.clip(.5 + 1.6 * fbm(np.c_[XX * 34, 0 * XX, 0 * XX], sd + 62, 3), 0, 1)) + .034 * np.exp(-((XX + .34 + .02 * np.sin(XX * 90)) / .085) ** 4)) * (sy > 0) if lip else 0.; e = -np.sign(sy) * (fr_ + bite) * sm(np.abs(sy), w / 2 - .035, w / 2 - r * .6); spl = .0020 * fbm(np.c_[XX * 2.0, sy * 55, 0 * XX], sd + 1, 4) + .0032 * fbm(np.c_[XX * 1.1, sy * 9, 0 * XX], sd + 2, 2); worn = -.0075 * np.exp(-((XX + .05) / .36) ** 4) * (1 - (2 * sy / w) ** 2).clip(0); Z = sz + (spl + worn) * top - .006 * top * sm(np.abs(sy), w / 2 - .02, w / 2) * .4; twist = float(np.clip(g.normal(0, .013), -.022, .022)); bowx = g.normal(0, .006); sg_ = np.sign(XX); rough_ = np.where(sg_ > 0, g.choice([.010, .012, .040]), g.choice([.010, .012, .040])); jag = rough_ * fbm(np.c_[sy * 34, sz * 22, sg_ * 3 + j], sd + 4, 3) + np.where(sg_ > 0, g.normal(0, .13), g.normal(0, .13)) * sy; xw = XX + jag * sm(np.abs(XX), Lx / 2 - .16, Lx / 2) + xo
    for sp in range(g.integers(0, 3)): s0, sx_, ls = g.uniform(-.30, .30) * w, g.choice([-1, 1]), g.uniform(.07, .34); Z = Z - .7 * th * top * np.exp(-((sy - s0 - .010 * fbm(np.c_[XX * 7, 0 * XX, 0 * XX], sd + 7 + sp, 2)) / g.uniform(.0030, .0052)) ** 2) * sm(XX * sx_, Lx / 2 - ls, Lx / 2 - ls * .35)
    Z = Z + g.normal(0, .016) * sy + g.normal(0, .0016) * (2 * sy / w) ** 2 - (1 - top) * .16 * th * fbm(np.c_[XX * 1.6, sy * 6, 0 * XX], sd + 8, 2) - .010 * top * sm(np.abs(XX), Lx / 2 - .045, Lx / 2) * np.clip(.5 + 1.5 * fbm(np.c_[sy * 16, sg_, 0 * XX], sd + 9, 2), 0, 1); edge = sm(np.abs(XX), Lx / 2 - .03, Lx / 2); Z = Z - .004 * edge * top
    # ends closed by bringing the last ring together
    y = yc + sy + e + twist * XX; sl = float((K(yc + .02) - K(yc - .02)) / .04) if yc < -.03 else float((K(-.0001) - K(-.03)) / .03); nt = np.array([0, -sl, 1.]) / math.hypot(1, sl); z = K(yc) + (y - yc) * sl + Z + bowx * ((XX / Lx * 2) ** 2 - .3) + g.normal(0, .0024); y = y - Z * sl
    P = np.stack([xw, y, z], -1); trk = np.exp(-((xw + .30 + .05 * np.sin(y * 1.3)) / .085) ** 2) + np.exp(-((xw - .20 - .04 * np.sin(y * 1.7 + 1)) / .085) ** 2); mud = np.clip((.74 * np.exp(-((xw + .05) / .54) ** 4) + .46 * trk * (.75 + .25 * np.sign(np.sin(y * 2 * math.pi / .026 + 3 * np.abs(xw * 20 % 2 - 1))))) * np.clip(.62 + .95 * fbm(np.c_[xw * 3.6, y * 2.6, 0 * xw], 7, 4), .12, 1.4) + .30 * (1 - top), 0, 1) * sm(y, -.02, -.5) ** .3; mud = np.maximum(mud, .75 * sm(y, -3.2, -3.75)); moss_ = np.clip(sm(np.abs(xw), .54, .86) * (.70 + .75 * fbm(P * 4, 8, 3)) + .30 * sm(np.abs(sy), w / 2 - .02, w / 2) * sm(np.abs(xw), .55, .78), 0, 1); rust = np.zeros(len(P)); nl = []
    for x in ST:
        for s_ in ((-.28, .25) if g.random() < .8 else (-.25, .02, .27)): nx_, ny_ = x + g.normal(0, .014) - xo, s_ * w; nl.append((nx_, ny_)); rust = np.maximum(rust, .95 * np.exp(-((XX - nx_) / .030) ** 2 - ((sy - ny_) / .0085) ** 2) * top)
    pk = g.integers(0, 5); vs = g.uniform(0, 1); uv = np.stack([.2 * pk + .016 + .168 * np.clip((sy + w / 2) / w, 0, 1), vs + xw / 1.15], -1); m = np.stack([mud, moss_, rust, np.full(len(P), np.clip(g.normal(.5, .28), 0, 1))], -1); F = quads(q, nx, True)[:, ::-1]; V, M4, U = P, m, uv
    for e_, o_ in ((0, 0), (nx - 1, (nx - 1) * q)): cc = P[o_:o_ + q].mean(0); ix = len(V); V = np.r_[V, P[o_:o_ + q], [cc]]; em = np.r_[m[o_:o_ + q], [m[o_:o_ + q].mean(0)]]; em[:, 0] = .15; em[:, 1] = .35; M4 = np.r_[M4, em]; U = np.r_[U, uv[o_:o_ + q], [uv[o_:o_ + q].mean(0)]]; f3 = np.array([[ix + t, ix + (t + 1) % q, ix + q] for t in range(q)]); ps.append(part(V[ix:], (f3 - ix)[:, ::-1] if e_ else f3 - ix, U[ix:], M4[ix:], iP)); UV2.append(np.c_[V[ix:, 1] + j * 3.1, V[ix:, 2], V[ix:, 0]][:, :2])
    ps.append(part(P, F, uv, m, iP)); UV2.append(np.c_[xw + j * 5.3, y + j * 1.7]); T_ = (I >= 3) & (I < 5 + k - 2 + 2); tops.append((P[T_], np.tile(nt, (T_.sum(), 1)), moss_[T_], mud[T_]))
    for nx_, ny_ in nl: i = np.argmin((XX - nx_) ** 2 + (sy - ny_) ** 2 + 9 * (top < .9)); c = P[i]; ps.append(part(np.array([c + nt * .0010 + np.array([math.cos(t) * .0052, math.sin(t) * .0052, sl * math.sin(t) * .0052]) for t in np.linspace(0, 2 * math.pi, 9)[:-1]] + [c + nt * .0022]), np.array([[t, (t + 1) % 8, 8] for t in range(8)]), None, None, iN)); UV2.append(np.zeros((9, 2)))
# ------------------------------------------------------------------ frame: stringers, crib of crossed logs, posts, braces
def log(p, q, r, seed, bark=.75, mossy=.45, nm=260, knots=4, stubs=0, taper=.94, fresh=.25, ends=("saw", "saw")):
    p, q = np.asarray(p, float), np.asarray(q, float); L = np.linalg.norm(q - p); L_, _ = W.trunk(L, r, r * taper, seed, bark=bark, bend=.012, res=.0078, endA=ends[0], endB=ends[1], rot=.15, knots=knots, stubs=stubs, thick=.0075, sink=0., mossy=mossy, n_moss=nm); d = (q - p) / L; x = np.cross(d, [0, 0, 1.]); x = x / np.linalg.norm(x) if np.linalg.norm(x) > .05 else np.array([1., 0, 0]); u = np.cross(x, d); R = np.stack([x, d, u], 1); a = g.uniform(-.7, .7); Ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]); out = []
    for i, t in enumerate(W.ps_flat(L_)):
        v = t["v"] - [0, 0, r]; t = dict(t); t["v"] = (v @ Ry.T) @ R.T + (p + q) / 2
        if np.all(np.asarray(t["mat"]) == W.END): t["m"] = np.tile([0, .24, fresh + .35, .22], (len(v), 1))
        elif t["m"] is not None and np.all(np.asarray(t["mat"]) == W.WOOD): t["m"] = np.array(t["m"], float); t["m"][:, 3] = np.maximum(t["m"][:, 3], .46)
        out.append(t)
    return out
def under(t):
    """nothing of the frame grows up through the deck: faces that reach into the planks are left out"""
    v = t["v"]; bad = (np.abs(v[:, 0]) < .82) & (v[:, 1] > -3.8) & (v[:, 1] < .0) & (v[:, 2] > K(v[:, 1]) - .036)
    if not bad.any(): return t
    t = dict(t); cut = lambda f: f[~bad[f].any(1)]
    if isinstance(t["f"], list): t["f"] = [(cut(np.asarray(f)), np.asarray(m)[~bad[np.asarray(f)].any(1)] if np.ndim(m) else m) for f, m in t["f"]]
    else:
        ok = ~bad[t["f"]].any(1); t["mat"] = np.asarray(t["mat"])[ok] if np.ndim(t["mat"]) else t["mat"]; t["f"] = t["f"][ok]
    print("UNDER left out", int(bad.sum()), "points, mat", np.unique(np.asarray(t["mat"]))[:3], flush=True); return t
def put(L_):
    for t in L_:
        if np.all(np.asarray(t["mat"]) == W.MOSSM): t = under(t)
        if isinstance(t["f"], list) or len(t["f"]): ps.append(t); UV2.append(np.zeros((len(t["v"]), 2)))
zs = lambda y, r=.060: float(K(y)) - .044 - r
for i, x in enumerate(ST):          # stringers follow the curve of the deck in three straight pieces, lapped
    for k, (a, b) in enumerate(((-2.9, -1.95), (-2.05, -.98), (-1.08, .035))): put(log((x + .012 * k, a, zs(a) - .006), (x - .010 * k, b, zs(b) - .006), .060, 11 + 3 * i + k, .6, .15, 60, 3))
R_ = .073; sd = 40
for kind, z, ar in (("L", .060, 1.75), ("C", .203, (.10, 1.14)), ("L", .347, .93), ("C", .490, (.11, .46)), ("C", .650, (.12,)), ("C", .018, (2.12,))):
    for t in ((-.60, .60) if kind == "L" else ar):
        sd += 1; j = g.normal(0, .02, 4)
        if kind == "L": put(log((t + j[0], -ar - j[2], z), (t + j[1], .05 + abs(j[3]), z), R_ * g.uniform(.95, 1.04), sd, .8, .5, 420, 5, 0))
        else: put(log((-.83 - abs(j[2]), -t + j[0], z), (.84 + abs(j[3]), -t + j[1], z), (.088 if z > .6 else R_) * g.uniform(.97, 1.03), sd, .8, .5, 420, 5, 0))
for sg in (-1, 1): put(log((sg * .915, -.30, -.18), (sg * .885, -.26, .845), .046, 60 + sg, .7, .4, 260, 4, 0)); put(log((sg * .955, -1.62, -.10), (sg * .930, -.10, .70), .036, 70 + sg, .5, .3, 160, 6, 0)); put(log((sg * .52, .30, -.12), (sg * .50, .045, .70), .040, 80 + sg, .75, .4, 160, 3, 0))
ps.append(tube(np.array([[-.93, -.27, .655], [-.90, -.27, .652], [-.84, -.13, .650]]), .0035, 6, 1., None, iN)); UV2.append(np.zeros((len(ps[-1]["v"]), 2)))
# ------------------------------------------------------------------ on the deck: moss at the sides, needles, leaves (the soil at the feet is the film's own mud)
TP, TN, TG, TM = (np.concatenate(q) for q in zip(*tops)); keep = lambda q: (ps.append(q), UV2.append(np.zeros((len(q["v"]), 2))))
keep(moss(TP, TN, sm(TG, .35, .8) ** 1.5, 9500, g, (.006, .022), W.MOSSM)); keep(needles(TP, TN, 1300, g, W.LIT, w=.25 + sm(np.abs(TP[:, 0]), .3, .8))); keep(leaves(TP, TN, 34, g, (.03, .075), W.LIT, w=.3 + sm(np.abs(TP[:, 0]), .3, .8)))
i = np.nonzero((np.abs(TP[:, 0]) < .55) & (TM > .5))[0]; u, v = np.meshgrid(np.linspace(0, 2 * math.pi, 11), np.linspace(0, math.pi, 7)); d0 = np.stack([np.sin(v.ravel()) * np.cos(u.ravel()), np.sin(v.ravel()) * np.sin(u.ravel()), np.cos(v.ravel())], -1)
for k in range(70): c = g.choice(i); d = d0 * (1 + .55 * fbm(d0 * 1.6, 900 + k, 2))[:, None]; keep(part(d * [1, g.uniform(.5, .95), g.uniform(.20, .38)] * (.003 + .012 * g.random() ** 3) @ rnd_frames(1, g, TN[c][None])[0].T + TP[c], quads(11, 7), None, np.r_[np.array([.030, .022, .015]) * g.uniform(.7, 1.3), 1], W.LIT))
# what falls into the gaps: mud, needles, bits of bark
yy = np.repeat(ye[1:-1], 22); xx = g.uniform(-.80, .80, len(yy)); ok = fbm(np.c_[xx * 2.6, yy * 3, 0 * xx], 951, 2) > -.12; yy, xx = yy[ok], xx[ok]; u, v = np.meshgrid(np.linspace(0, 2 * math.pi, 8), np.linspace(0, math.pi, 6)); d1 = np.stack([np.sin(v.ravel()) * np.cos(u.ravel()), np.sin(v.ravel()) * np.sin(u.ravel()), np.cos(v.ravel())], -1)
for k in range(5): tv = d1 * (1 + .6 * fbm(d1 * 1.5, 960 + k, 2))[:, None] * [1.5, .8, .7]; q = slice(k, None, 5); m_ = len(yy[q]); keep(strew(tv, quads(8, 6), np.c_[xx[q], yy[q] + g.normal(-.006, .004, m_), K(yy[q]) - g.uniform(.017, .032, m_)], rnd_frames(m_, g, np.tile([0, 0, 1.], (m_, 1))), .005 + .008 * g.random(m_), np.array([.026, .019, .013]) * g.uniform(.6, 1.35, (m_, 1)), W.LIT))
m_ = 260; yn, xn = g.choice(ye[1:-1], m_), g.uniform(-.82, .82, m_); keep(needles(np.c_[xn, yn - .006, K(yn) - .004], np.tile([0, 0, 1.], (m_, 1)), m_, g, W.LIT))
# ------------------------------------------------------------------ mud: thrown against the foot of everything that stands in it, splashed over the lowest hand-widths
_pr = np.load("/root/collie/cache/tw30_probe.npz"); _ta = np.arange(C.S_LIP - 4.4, C.S_LIP + 2., .04) - C.S_LIP; _tl = np.arange(-1.6, 1.61, .04); _tg = _pr["trail"] - C.at(_ta + C.S_LIP)[:, 2][:, None]
def gz(x, y): fi = np.clip((y - _ta[0]) / .04, 0, len(_ta) - 1.001); fj = np.clip((x - _tl[0]) / .04, 0, len(_tl) - 1.001); i, j = fi.astype(int), fj.astype(int); u, w = fi - i, fj - j; return (_tg[i, j] * (1 - w) + _tg[i, j + 1] * w) * (1 - u) + (_tg[i + 1, j] * (1 - w) + _tg[i + 1, j + 1] * w) * u
for p in ps:
    mt = np.asarray(p["mat"]) if not isinstance(p["f"], list) else np.array([-1])
    if np.all(mt == W.WOOD) or np.all(mt == W.END):
        v = p["v"]; hz = v[:, 2] - gz(v[:, 0], v[:, 1]); sp = np.clip(sm(hz, .23, .05) * 1.25 + .9 * sm(hz, .34, .10) * sm(fbm(v * 21, 990, 3), .10, .34) + .25 * fbm(v * 7, 991, 3) * sm(hz, .3, .1), 0, 1); mm = np.array(np.broadcast_to(p["m"], (len(v), 4)), float); mm[:, 2] = np.maximum(mm[:, 2], sp); mm[:, 1] *= 1 - .9 * sp; mm[:, 0] *= 1 - .5 * sp; p["m"] = mm
    elif np.all(mt == W.MOSSM) and len(p["f"]): v = p["v"]; low = (v[:, 2] - gz(v[:, 0], v[:, 1])) < .16 + .06 * fbm(v * 9, 992, 2); ok = ~low[p["f"]].any(1); p["mat"] = np.asarray(p["mat"])[ok] if np.ndim(p["mat"]) else p["mat"]; p["f"] = p["f"][ok]
k_ = [i for i, p in enumerate(ps) if isinstance(p["f"], list) or len(p["f"])]; ps, UV2 = [ps[i] for i in k_], [UV2[i] for i in k_]
_x, _y = np.arange(-1.34, 1.341, .0125), np.arange(-3.3, .90, .0125); _X, _Y = np.meshgrid(_x, _y); _q = np.c_[_X.ravel(), _Y.ravel(), 0 * _X.ravel()]; _x9, _y9 = _q[:, 0], _q[:, 1]; bump = np.zeros(len(_q)); n9 = lambda k, s: np.clip(.62 + .85 * fbm(_q * k + [0, 0, s], 993, 3), .05, 1.7)
for px, py, r_, h_, w9 in [(sg * .915, -.29, .046, .062, .060) for sg in (-1, 1)] + [(sg * .953, -1.55, .040, .045, .055) for sg in (-1, 1)] + [(sg * .515, .245, .042, .070, .062) for sg in (-1, 1)]: d = np.hypot(_x9 - px, _y9 - py); bump = np.maximum(bump, h_ * np.exp(-(np.clip(d - r_, 0, None) / w9) ** 1.5) * n9(7, px * 3 + py))
for sg in (-1, 1): bump = np.maximum(bump, .055 * np.exp(-(np.clip(np.abs(_x9 - sg * .60) - .060, 0, None) / .060) ** 1.5) * sm(_y9, -2.05, -1.80) * sm(_y9, .22, .06) * n9(5, sg))
bump = np.maximum(bump, .115 * np.exp(-((_y9 + .10) / .115) ** 2) * sm(np.abs(_x9), 1.02, .82) * n9(4.2, 5.)); bump = np.maximum(bump, .075 * np.exp(-((_y9 + 2.12) / .10) ** 2) * sm(np.abs(_x9), 1.0, .80) * n9(4.2, 9.)); bump = bump * (1 + .35 * fbm(_q * 24, 994, 4)) + .004 * fbm(_q * 60, 995, 3) * sm(bump, 0, .02)
_v = np.c_[_x9, _y9, gz(_x9, _y9) + bump - .005]; _f = quads(len(_x), len(_y)); _f = _f[(bump[_f] > .0035).any(1)]; _i, _inv = np.unique(_f, return_inverse=True); MUDP = (_v[_i], _inv.reshape(_f.shape), bump[_i])
# ------------------------------------------------------------------ to the world, one object per material
FL = []
for p, u2 in zip(ps, UV2):
    if isinstance(p["f"], list):
        for f, m in p["f"]: i, inv = np.unique(f, return_inverse=True); FL.append((dict(v=p["v"][i], f=inv.reshape(f.shape), uv=p["uv"][i], m=p["m"][i], mat=m), u2[i] if len(u2) == len(p["v"]) else np.zeros((len(i), 2))))
    else: FL.append((p, u2))
def world(v): q = C.at(C.S_LIP + v[:, 1], v[:, 0]); q[:, 2] += v[:, 2]; return q
org = C.at(C.S_LIP); tot = 0
for i, m in enumerate(MATS):
    L = [(p, u) for p, u in FL if np.all(np.asarray(p["mat"]) == i)]
    if not L: continue
    p = join([q for q, _ in L]); U2 = np.concatenate([u for q, u in L if len(q["v"])]); p["v"] = world(p["v"]) - org; p["f"] = [(f, np.zeros(len(f), int)) for f, _ in p["f"]]; me = mesh("tw30_jump_" + m.name[5:], p, [m])
    if i == iP: lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv); u = me.uv_layers.new(name="pl"); u.data.foreach_set("uv", U2[lv].astype(np.float32).ravel()); me.set_sharp_from_angle(angle=math.radians(50))
    o = bpy.data.objects.new("tw30_jump_" + m.name[5:], me); o.location = org; bpy.context.scene.collection.objects.link(o); tot += len(me.polygons); print("MADE %-12s %d polygons %.0f s" % (m.name, len(me.polygons), time.time() - T0), flush=True)
[bpy.data.materials.remove(m) for m in list(bpy.data.materials) if not m.name.startswith("tw30_")]; bpy.data.orphans_purge(do_recursive=True)
_v, _f, _b = MUDP; _mm = bpy.data.materials.new("tw30_mudfoot"); _mm.use_nodes = True; _mm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.045, .033, .024, 1); _mm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .5
me = bpy.data.meshes.new("tw30_jump_mud"); me.from_pydata((world(_v) - org).tolist(), [], _f.tolist()); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.materials.append(_mm)
for _n, _d in (("sl", np.c_[_v[:, 0], C.S_LIP + _v[:, 1], np.full(len(_v), -.6)]), ("wet", np.c_[-.006 - .5 * _b, 0 * _b, 0 * _b])): _a = me.attributes.new(_n, "FLOAT_VECTOR", "POINT"); _a.data.foreach_set("vector", _d.astype(np.float32).ravel())
o = bpy.data.objects.new("tw30_jump_mud", me); o.location = org; bpy.context.scene.collection.objects.link(o); tot += len(_f); print("MADE mud %d polygons, higher than the trail up to %.3f" % (len(_f), _b.max()), flush=True)
for im in bpy.data.images:
    if im.source == "FILE" and im.filepath and im.users: im.pack()
bpy.data.orphans_purge(); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath="/root/collie/lib/tw30_jump.blend", compress=True); print("SAVED %.0f s, %d polygons" % (time.time() - T0, tot))
