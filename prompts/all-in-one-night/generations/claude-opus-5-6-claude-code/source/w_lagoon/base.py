"""the lie of the land, the wash and small shared builders. Real metres, 1 m = 0.06 in the globe"""
from geo import *
ZF = -9.6; ON = 25.2
WHITE = (.74, .72, .67); TIMB = (.22, .15, .095); GREYW = (.30, .265, .22); RED = (.50, .025, .020); GREEN = (.03, .20, .07); HUSK = (.17, .10, .05); PALMG = (.075, .165, .030)
def shore(x, y):
    """metres inland of the water line, negative outside"""
    q = np.sqrt(((x - .1) / 6.9) ** 2 + ((y - 3.1) / 6.5) ** 2) + .13 * (fbm(x * .21 + 3, y * .21 + 8, 3, 12) - .5) - .05 * np.exp(-((x + 3.2) / 1.6) ** 2 - ((y + 3) / 2.0) ** 2); return (1 - q) * 6.6
def chute(x): return np.exp(-((x - 1.1 + .5 * np.sin(x)) / 2.7) ** 2)
def land0(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); s = shore(x, y); d = np.maximum(-s, 0); up = .11 * np.clip(s, 0, 1.2) + .238 * np.clip(s - 1.2, 0, 2.0) + .62 * sm(2.3, 4.8, s) + .30 * sm(4.0, 6.4, s) * (.4 + 1.2 * fbm(x * .35, y * .35, 3, 5))
    fr = 1 - sm(-1.0, 4.5, y); ch = chute(x); n = fbm(x * .42, y * .42, 4, 31) - .5; d0 = 1.85 - .15 * ch + 1.1 * n; d1 = 5.1 - 2.0 * ch + 1.5 * n; fall = sm(d0, d1, d); deep = -(ZF - WL) - .22 * 1.9
    z = WL + up - .13 * np.minimum(d, 1.0) - .32 * np.clip(d - 1.0, 0, .9) - (deep * fr + 1.2 * (1 - fr)) * fall
    rug = (1 - .75 * ch) * sm(1.2, 2.6, d) * fr * (1 - .6 * sm(.92, 1.0, fall)); z = z + rug * (1.25 * (fbm(x * .85, y * .85, 4, 61) - .5) + .35 * (fbm(x * 2.9, y * 2.9, 3, 63) - .5))
    dn = sm(.97, 1.0, fall) * fr; return z + dn * .22 * (fbm(x * .33, y * .33, 3, 71) - .5)
CL = [(np.array([.12, .72]), np.array([-.50, -2.42])), None]
_d = CL[0][1] - CL[0][0]; _d = _d / np.linalg.norm(_d); CL[1] = (CL[0][0] + np.array([-_d[1], _d[0]]) * .95 + _d * .10, CL[0][1] + np.array([-_d[1], _d[0]]) * .95 + _d * .06)
def seg(x, y, a, b): d = b - a; L = np.linalg.norm(d); d = d / L; t = (x - a[0]) * d[0] + (y - a[1]) * d[1]; return t, -(x - a[0]) * d[1] + (y - a[1]) * d[0], L
def clue(x, y):
    m = 0 * x
    for a, b in CL: t, o, L = seg(x, y, a, b); o = o + .05 * np.sin(t * 1.5); m = np.maximum(m, np.exp(-(o / .080) ** 4) * sm(0, .35, t) * (1 - sm(L - .35, L, t)))
    return m
def ridge(x, y):
    m = 0 * x
    for a, b in CL: t, o, L = seg(x, y, a, b); o = o + .05 * np.sin(t * 1.5); m = np.maximum(m, np.exp(-((np.abs(o) - .165) / .05) ** 2) * sm(0, .35, t) * (1 - sm(L - .35, L, t)))
    return m
WALKS = [[(-4.3, .10), (-3.5, .42), (-2.5, .30), (-1.95, -.15), (-1.80, -.55)], [(3.35, -.15), (2.95, -.85), (2.62, -1.6), (2.40, -2.3)]]
def dents(x, y): return sum(dents1(x, y, w_) for w_ in WALKS)
def dents1(x, y, WALK):
    P = np.array(WALK); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.arange(.1, L[-1], .58); c = np.stack([np.interp(t, L, P[:, i]) for i in (0, 1)], -1); d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; z = 0 * x
    for i, (p, e) in enumerate(zip(c, d)):
        o = np.array([-e[1], e[0]]); p = p + o * (.12 if i % 2 else -.12); m = (np.abs(x - p[0]) < .4) & (np.abs(y - p[1]) < .4); a = ((x[m] - p[0]) * e[0] + (y[m] - p[1]) * e[1]) / .15; b = ((x[m] - p[0]) * o[0] + (y[m] - p[1]) * o[1]) / (.062 + .012 * np.sign(a)); r_ = np.sqrt(a * a + b * b); z[m] += -.050 * (1 - sm(.7, 1.15, r_)) + .016 * np.exp(-((r_ - 1.4) / .28) ** 2)
    return z
def land(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); return land0(x, y) - .075 * clue(x, y) + .030 * ridge(x, y)
HEAP = [(-2.75, -1.25, .92, .19), (-1.38, -.80, .74, .15)]
def heaps(x, y): return sum(h * np.exp(-(np.hypot(x - a, y - b) / w * (1 + .22 * (noise(x * 2.3, y * 2.3, 3) - .5))) ** 4) for a, b, w, h in HEAP)
def on(x, y, h=0.0): return np.array([x, y, float(land0(x, y)) + h])
def curve(P, n):
    P = np.asarray(P, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, L[-1], n); k = len(P); M = np.zeros((k, 3)); M[1:-1] = (P[2:] - P[:-2]) / (L[2:] - L[:-2])[:, None]; M[0] = (P[1] - P[0]) / L[1]; M[-1] = (P[-1] - P[-2]) / (L[-1] - L[-2]); i = np.clip(np.searchsorted(L, t, "right") - 1, 0, k - 2); h = (L[i + 1] - L[i])[:, None]; u = ((t - L[i]) / (L[i + 1] - L[i]))[:, None]
    return (2*u**3 - 3*u**2 + 1) * P[i] + (u**3 - 2*u**2 + u) * h * M[i] + (-2*u**3 + 3*u**2) * P[i + 1] + (u**3 - u**2) * h * M[i + 1]
def unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def leafs(G, mat, B, D, L, Wd, up, droop, col, wt=.5, n=5, fold=.25):
    """many narrow leaves at once: B base (m,3), D direction, L length, Wd half width, up vector, droop down at the tip; col (m,3); wt weight for the sway, (m,2) from base to tip"""
    m = len(B); t = np.linspace(0, 1, n); D = unit(D); L = np.broadcast_to(L, m)[:, None, None]; Wd = np.broadcast_to(Wd, m)[:, None, None]; dr = np.broadcast_to(droop, m)[:, None]; up = np.broadcast_to(np.asarray(up, float), (m, 3)); C = B[:, None] + D[:, None] * L * t[None, :, None]; C[..., 2] -= dr * t[None] ** 2; w = unit(np.cross(D, up))[:, None]; nn = unit(np.cross(w[:, 0], D))[:, None]; pr = (np.sin(np.clip(t * .93 + .07, 0, 1) * pi) ** .7)[None, :, None]; pr = np.maximum(pr, .03)
    V = np.stack([C - w * Wd * pr + nn * Wd * pr * fold, C, C + w * Wd * pr + nn * Wd * pr * fold], 2); k = np.arange(n - 1); f = np.concatenate([np.stack([k * 3 + a, k * 3 + a + 1, k * 3 + a + 4, k * 3 + a + 3], -1) for a in (0, 1)]); F = (f[None] + (np.arange(m) * 3 * n)[:, None, None]).reshape(-1, 4)
    wt = np.asarray(wt, float); wt = np.broadcast_to(wt, (m, 2)) if wt.ndim < 2 else wt; al = wt[:, :1] + (wt[:, 1:] - wt[:, :1]) * t[None]; G.add(mat, V.reshape(-1, 3), F, np.repeat(np.broadcast_to(np.asarray(col, float), (m, 3)), 3 * n, 0), np.repeat(al[..., None], 3, 2).ravel())
def frond(G, p, az_, el, L, seed, droop=1.0, col=PALMG, wt0=0.0, wt1=1.0, m=44, lights=None, dead=0.0):
    """a coconut palm leaf: stalk with two rows of leaflets that hang"""
    r = np.random.default_rng(seed); t = np.linspace(0, 1, 26); out_ = np.array([np.cos(az_), np.sin(az_), 0]); sidew = np.array([-np.sin(az_), np.cos(az_), 0]) * r.uniform(-.12, .12); ang = el - droop * (1.35 * t ** 1.35) ; ds = L / 25; Q = np.zeros((26, 3)); st = np.cos(ang)[:, None] * out_ + np.sin(ang)[:, None] * np.array([0, 0, 1.0]) + sidew * t[:, None]; Q[1:] = np.cumsum(unit(st)[:-1] * ds, 0); Q += p; T = unit(np.gradient(Q, axis=0))
    G.tube("frond", Q, np.linspace(.055, .010, 26), 6, (.16, .20, .05)); d = G.b["frond"]; d["C"][-1][:, 3] = np.repeat(wt0 + (wt1 - wt0) * t ** 1.6, 6)
    u = np.repeat(np.linspace(.13, .995, m), 2) + r.uniform(-.006, .006, 2 * m); u = np.clip(u, 0, 1); sg = np.tile([1.0, -1.0], m); keep = r.random(2 * m) > .035 + .05 * dead; u, sg = u[keep], sg[keep]; k = len(u); at = lambda A: np.stack([np.interp(u, t, A[:, i]) for i in range(3)], -1); B, Tt = at(Q), unit(at(T)); S_ = unit(np.cross(Tt, [0, 0, 1.0])); N_ = np.cross(S_, Tt); le = L * .235 * np.sin(np.clip(u * .90 + .12, 0, 1) * pi) ** .62 * r.uniform(.86, 1.1, k); a = (.98 - .55 * u) + r.normal(0, .06, k); D = S_ * (sg * np.sin(a))[:, None] + Tt * np.cos(a)[:, None] + N_ * (r.uniform(.05, .34, k) * (1 - u * .6))[:, None]
    c = np.asarray(col) * r.uniform(.75, 1.3, (k, 1)) * (1 - dead) + np.array([.30, .19, .07]) * dead; c = c + np.array([.05, .03, 0]) * (r.random((k, 1)) < .15); w0 = wt0 + (wt1 - wt0) * u ** 1.6; leafs(G, "frond", B, D, le, .030 + .012 * (1 - u), N_, le * r.uniform(.28, .72, k) * (.6 + droop * .6), c, np.stack([w0, w0 + .10], -1), 6, .55)
    if lights is not None:
        for j, uu in enumerate(np.linspace(.12, .97, lights[0])): q = np.array([np.interp(uu, t, Q[:, i]) for i in range(3)]) - [0, 0, .06]; w_ = wt0 + (wt1 - wt0) * uu ** 1.6; lights[1].append((q, w_))
    return Q
def palm(G, P, r0, r1, seed, nf=22, L=4.0, lights=None, nuts=7, dead=3):
    """trunk along curve P with ring scars, crown of leaves on top; returns the trunk line and the middle of the crown"""
    r = np.random.default_rng(seed); P = np.asarray(P, float); C = curve(P, 230); t = np.linspace(0, 1, 230); ln = np.linalg.norm(P[-1] - P[0]); rg = (t * ln / .145) % 1; R_ = (r0 + (r1 - r0) * t ** .7 + .20 * np.exp(-t * ln / .30)) * (1 + .075 * (rg < .78) * (1 - rg) + .02 * noise(t * 60, 0 * t, seed)); V, F = polytube(C, R_, 22); G.add("trunk", V, F, (.30, .25, .20)); top = C[-1]; out = []
    for i in range(nf):
        q = i / (nf - 1); a = i * 2.39996 + r.uniform(-.2, .2); el = 1.10 - 1.44 * q ** .8 + r.uniform(-.10, .10); dr = .55 + .75 * q + r.uniform(-.1, .15); frond(G, top + [np.cos(a) * .10, np.sin(a) * .10, .10 - .25 * q], a, el, L * (.72 + .30 * np.sin(min(1, .25 + q) * pi * .55)) * r.uniform(.92, 1.08), seed * 100 + i, dr, PALMG, .02, 1.0, 44, (lights[0], lights[1]) if lights and i % 2 == 1 and i > 4 else None)
    for i in range(dead): a = r.uniform(0, 2 * pi); frond(G, top - [0, 0, .25], a, -.55 - .3 * r.random(), L * .8, seed * 100 + 60 + i, .75, PALMG, .02, .8, 30, None, .85)
    for i in range(nuts): a = i * 2.39996; b_ = top + [np.cos(a) * .27, np.sin(a) * .27, -.22 - .10 * (i % 3)]; G.blob("husk", b_, (.125, .125, .155), (.22, .24, .06) if i % 3 else (.30, .17, .05), 10, .10, 1.4, i)
    for i in range(14): a = r.uniform(0, 2 * pi); G.tube("husk", np.stack([top + [np.cos(a) * .08, np.sin(a) * .08, -.15], top + [np.cos(a) * .22, np.sin(a) * .22, .12 + .2 * r.random()], top + [np.cos(a) * .30, np.sin(a) * .30, .28 + .3 * r.random()]]), [.05, .035, .01], 5, HUSK)
    return C, top
def blade_bush(G, c, r_, n, seed, mat="leaf", col=(.05, .14, .03), L=.34, W=.06, flowers=None, flat=.75):
    """a bush of real leaves standing out from a rounded body"""
    r = np.random.default_rng(seed); v = unit(r.normal(size=(n, 3)) * [1, 1, 1]); v[:, 2] = np.abs(v[:, 2]) * 1.0 - .12; v = unit(v); q = r.uniform(.45, 1.0, n) ** .5; lump = .75 + .5 * noise3(v * 1.7 + seed * 3.1, seed); B = np.asarray(c, float) + v * (q * lump)[:, None] * np.array([r_, r_, r_ * flat]); D = unit(v + r.normal(0, .45, (n, 3)) + [0, 0, .25]); cc = np.asarray(col) * r.uniform(.55, 1.5, (n, 1)) * (.35 + .65 * q[:, None] ** 2); leafs(G, mat, B, D, L * r.uniform(.6, 1.25, n), W * r.uniform(.7, 1.2, n), unit(r.normal(size=(n, 3)) + [0, 0, 2.0]), L * .30 * r.random(n), cc, .10, 4, .35)
    for i in range(int(r_ * 9)): a = r.uniform(0, 2 * pi); e = r.uniform(.3, .9); G.tube("trunk", np.stack([np.asarray(c, float) + [0, 0, -r_ * .5], np.asarray(c, float) + np.array([np.cos(a) * e * .5, np.sin(a) * e * .5, .15]) * r_, np.asarray(c, float) + np.array([np.cos(a) * e, np.sin(a) * e, .55 * flat]) * r_]), [.028, .018, .006], 5, HUSK)
    if flowers:
        m, fc, fs = flowers; k = np.argsort(-(q * lump * (1 + .5 * v[:, 2] - .3 * v[:, 1])))[:m * 5:5]
        for j in k: a = np.arange(5) * 2 * pi / 5 + r.uniform(0, 6); Z = unit(v[j] + [0, -.35, .2]); X = unit(np.cross([.1, .2, 1], Z)); Y = np.cross(Z, X); dd = np.cos(a)[:, None] * X + np.sin(a)[:, None] * Y + Z * .45; leafs(G, "petal", np.repeat((B[j] + v[j] * L * .8)[None], 5, 0), dd, fs, fs * .42, Z, .0, np.asarray(fc) * r.uniform(.8, 1.15), .10, 4, .2)
def star_shape(G, mat, c, R_, r_in, thick, N=(0, -1, 0), col=(.8, .3, .1), rot=0.0, arms=5):
    """a starfish: soft five armed cushion"""
    a = np.linspace(0, 2 * pi, arms * 12, endpoint=False); k = np.abs(((a * arms / (2 * pi)) % 1) - .5) * 2; rim = r_in + (R_ - r_in) * k ** 1.7; t = np.linspace(0, 1, 7); h = thick * np.sqrt(np.clip(1 - t ** 2, 0, 1)); Z = unit(N); X = unit(np.cross([.02, .01, 1.0] if abs(Z[2]) < .9 else [0, 1.0, 0], Z)); Y = np.cross(Z, X); aa = a + rot; P = np.asarray(c, float) + (np.outer(np.cos(aa) * rim, t))[..., None] * X + (np.outer(np.sin(aa) * rim, t))[..., None] * Y + (h * (.45 + .55 * (rim / R_)[:, None]))[..., None] * Z; G.grid(mat, P, col, close=True)
