"""The roof: 28 blades. A blade = one main rafter, the slice of thatch up to the next rafter, its bits of purlin, lath, lashing and ring.
Geometry is written in the blade's own space: x outward, y round the roof, z up, origin at the hinge (radius 6.8, on the outer ring beam)."""
import math
import numpy as np
from geo import Geo, rng, unit, hashnoise, spline

N = 28; D = 2 * math.pi / N; R0, Z0 = .75, 8.4; R1, Z1 = 8.2, 2.2
B = math.atan2(Z0 - Z1, R1 - R0); CB, SB = math.cos(B), math.sin(B); SL = (R1 - R0) / CB          # slope length 9.69 m
S_HINGE = (6.8 - R0) / CB; HINGE = np.array([6.8, 0, Z0 - S_HINGE * SB]); SPLIT = 4.2; KINDS = 7
MATS = ["rafter", "cord", "leaf"]                       # slots 0 1 2


def raf(s):
    return .042 + .0024 * np.maximum(s, 0)


def purlin_r(s):
    return .0105 + .0006 * s


def h_lath(s):
    return raf(s) + 2 * purlin_r(s) + .012


def cone(s, phi, h=0.0):
    """Slope distance from the ring, angle in the blade, height above the rafter line -> blade space."""
    s, phi, h = np.broadcast_arrays(np.asarray(s, float), np.asarray(phi, float), np.asarray(h, float)); r = R0 + s * CB + h * SB; z = Z0 - s * SB + h * CB
    return np.stack([r * np.cos(phi), r * np.sin(phi), z], -1) - HINGE


def arc(s, y, h=0.0):
    """Same, but the place across the slope in metres."""
    s = np.asarray(s, float); return cone(s, np.asarray(y, float) / (R0 + s * CB), h)


def rafter(g, k):
    r = rng(1, k); tip = [.045, .125, .07, .155, .055, .135, .095][k % 7] + r.uniform(-.015, .015); s = np.concatenate([-tip + np.array([0, .007, .018, .036]), np.arange(-tip + .066, 4.4, .037), np.linspace(4.42, SL + r.uniform(.0, .10), 66)]); L = len(s); W = 14
    y = .026 * hashnoise(s * .42 + 9, 100 + k) + .006 * hashnoise(s * 1.7, 200 + k); y -= np.interp(0.0, s, y); h = .008 * hashnoise(s * .6, 300 + k)
    P = arc(s, y, h); R = raf(s) * r.uniform(.84, 1.14) * (1 + .055 * hashnoise(s * 1.3, 400 + k)) * np.interp(s + tip, [0, .007, .018, .036, .066], [.42, .66, .83, .94, 1]); w = np.arange(W) / W * 2 * np.pi; F = np.ones((L, W)); knot = np.zeros((L, W))
    for _ in range(13):                                 # knots where branches were cut off
        s0, a0 = r.uniform(.1, SL), r.uniform(0, 6.28); d = np.exp(-((s[:, None] - s0) / r.uniform(.022, .045))**2 - (np.angle(np.exp(1j * (w[None] - a0))) / r.uniform(.4, .75))**2); F += d * r.uniform(.10, .24); knot = np.maximum(knot, d)
    F += .035 * hashnoise(w[None] * 1.6 + 3 * hashnoise(s[:, None] * .8, 5 + k), 500 + k) + .02 * hashnoise(s[:, None] * 5 + w[None] * 2, 600 + k)
    i = r.random(); tone = [.74, .40, .84, .60, .26, .70, .90][(k * 3) % 7] + r.uniform(-.06, .06); mk = np.stack([np.broadcast_to(s[:, None], (L, W)), knot, np.full((L, W), tone)], -1)
    g.tube(P, R, W, st_id=i, mk=mk[None], mat=0, bump=F[None])
    return lambda x: np.interp(x, s, y), lambda x: np.interp(x, s, R)


def poles(g, k, s0, s1, ys, seed, step=.085, sides=8, r0=.0125, grow=.0011):
    """Thin poles between the main rafters. ys: angle in the blade as a fraction of it."""
    r = rng(2, k, seed); s = np.arange(s0, s1, step); out = []
    for j, f in enumerate(ys):
        a = s0 + r.uniform(-.10, .06); t = np.linspace(a, s1, len(s)); rr = (r0 + grow * t) * r.uniform(.85, 1.2) * (1 + .06 * hashnoise(t * 3, 700 + k * 9 + j)); hp = raf(t) - rr - .001
        y = f * D * (R0 + t * CB) + .020 * hashnoise(t * .7, 800 + k * 9 + j + seed) + r.uniform(-.018, .018); P = arc(t, y, hp)
        mk = np.zeros((1, len(t), sides, 3)); mk[..., 0] = t[None, :, None]; mk[..., 2] = r.uniform(.25, .75); g.tube(P, rr, sides, st_id=r.random(), mk=mk, mat=0); out.append((t, y, rr))
    return out


def lash(g, r, s0, y0, Rr, rp, turns, seg, sides, cr, wide=1.0):
    """Cord round a rafter and the purlin above it: loops leaning both ways, so an X shows from below."""
    th = np.linspace(0, 2 * np.pi, seg + 1)[None] + r.uniform(0, 6, (turns, 1)); lean = np.where(np.arange(turns) % 2 == 0, 1, -1)[:, None] * r.uniform(.6, 1.15, (turns, 1)); off = np.linspace(-.5, .5, turns)[:, None] * cr * 2.2 * turns * .55 + r.normal(0, .0015, (turns, 1))
    c, n = np.cos(th), np.sin(th); up = np.maximum(n, 0); w = Rr + cr * (.7 + .8 * r.random((turns, 1)))
    h = np.where(n > 0, n * (w + 2 * rp + .004), n * w); y = c * w * (1 + .10 * up); s = s0 + off + lean * c * (rp + .006) * wide * 1.25
    P = arc(s, y0 + y, h); mk = np.zeros((turns, seg + 1, sides, 3)); mk[..., 0] = s0; g.tube(P, cr * r.uniform(.8, 1.2, (turns, 1)), sides, mk=mk, mat=1, caps=False)


def shade(r, s, y, k):
    """Leaf tone 0..1: single leaves differ, whole fronds and patches differ more."""
    a = y / (R0 + s * CB) + k * D; f = .5 + .30 * hashnoise(a * 26 + 3 * hashnoise(s * 1.1, 27), 28) + .24 * hashnoise(s * 1.9 + 40 * np.floor(a / D * 2.6), 29); return np.clip(f * .62 + r.random(s.shape) * .38, .01, .99)


def sag(s, y, k):
    a = y / (R0 + s * CB) + k * D; return .022 * hashnoise(a * 9 + 5 * hashnoise(s * .9, 34), 35) + .014 * hashnoise(s * 2.3 + 31 * np.floor(a * 9), 36) + .006


def tail_ends(g, r, s0, y0, ln, wd, L=7, start_h=None, who=0):
    """Loose leaf ends that hang from a lath: they leave along the slope and droop to the vertical."""
    n = len(s0); u = np.linspace(0, 1, L)[None]; rr = R0 + s0 * CB; ph = y0 / rr; e = np.stack([CB * np.cos(ph), CB * np.sin(ph), np.full(n, -SB)], -1); nn = np.stack([-SB * np.cos(ph), -SB * np.sin(ph), np.full(n, -CB)], -1); tg = np.stack([-np.sin(ph), np.cos(ph), np.zeros(n)], -1)
    d0 = unit(e * r.uniform(.3, 1, (n, 1)) + nn * r.uniform(.25, 1.0, (n, 1)) + tg * r.normal(0, .35, (n, 1))); d1 = unit(np.array([0, 0, -1.0]) + tg * r.normal(0, .28, (n, 1)) + e * r.normal(.0, .30, (n, 1))); curl = r.normal(0, .55, (n, 1, 1))
    k = np.clip(u / r.uniform(.25, .9, (n, 1)), 0, 1)[..., None]; d = unit(d0[:, None] * (1 - k) + d1[:, None] * k + (tg[:, None] * .6 + e[:, None]) * curl * (u[..., None] ** 2)); h = h_lath(s0) - .012 if start_h is None else start_h
    P = arc(s0, y0, h)[:, None] + np.concatenate([np.zeros((n, 1, 3)), np.cumsum(d[:, 1:] * (ln / (L - 1))[:, None, None], 1)], 1)
    tw = (r.uniform(-.7, .7, (n, 1)) + r.normal(0, 1.1, (n, 1)) * u)[..., None]; side = unit(tg[:, None] - (tg[:, None] * d).sum(-1, keepdims=True) * d); nor = np.cross(d, side); a = side * np.cos(tw) + nor * np.sin(tw); b = np.cross(d, a)
    w = wd[:, None] * .5 * np.clip((1.02 - u) / .55, .06, 1) ** .8 * (.7 + .3 * np.clip(u / .2, 0, 1)); x = np.array([-1, 0, 1.0]); fold = r.uniform(.15, .7, (n, 1, 1))
    V = P[:, :, None] + a[:, :, None] * (w[..., None] * x)[..., None] + b[:, :, None] * (np.abs(x)[None, None] * w[..., None] * fold)[..., None]
    st = np.stack([np.broadcast_to(x, V.shape[:3]), np.broadcast_to((u * ln[:, None])[..., None], V.shape[:3]), np.broadcast_to(np.clip(shade(r, s0, y0, who) + .12, 0, 1)[:, None, None], V.shape[:3])], -1)
    mk = np.stack([np.broadcast_to(s0[:, None, None], V.shape[:3]), np.ones(V.shape[:3]), np.broadcast_to(u[..., None], V.shape[:3])], -1); g.grid(V, st, mk, 2)


def thatch(g, r, rows, width, pins, L_prof, X, tails, many=1.0, k=0):
    """Woven rows. rows: slope positions of the laths. Every leaf bends round its lath, over or under, and slips outside the next row."""
    P = []
    for i, (s0, gap) in enumerate(rows):
        rr = R0 + s0 * CB; full = rr * D + min(.09, .2 * rr * D); n = max(3, round(full / width)); y = (np.arange(n) + .5 + r.normal(0, .13, n)) / n * full        # reaches past the next rafter, so that the blades cover each other
        P.append(np.stack([np.full(n, s0) + r.normal(0, .004, n), y, np.full(n, gap), (np.arange(n) * 1 + i * 2) % 5 != 0, np.full(n, width)], 1))
    s0, y0, gap, inside, wd = np.concatenate(P).T; n = len(s0); inside = np.where(r.random(n) < .62, 1, inside)[:, None]
    al, hi, ho = np.array(L_prof).T; ln = r.uniform(.88, 1.12, (n, 1)); s = s0[:, None] + al[None] * gap[:, None] * np.where(al > .2, ln, 1); u = np.linspace(0, 1, len(al))[None]
    over = .035 * np.clip((y0 - (R0 + s0 * CB) * D) / .05, 0, 1)[:, None]; h = h_lath(s0)[:, None] + sag(s0, y0, k)[:, None] + over + inside * hi + (1 - inside) * ho + r.normal(0, .0022, (n, 1)); skew = r.normal(0, .075, (n, 1)); W = wd * r.uniform(.72, 1.22, n)
    w = (W[:, None] * .5) * (.62 + .38 * np.clip((al[None] + .3) / .8, 0, 1)) * (1 + .10 * hashnoise(s * 14 + 7 * np.arange(n)[:, None], 21)); x = np.asarray(X, float); ax = np.abs(x)
    pleat = r.uniform(.002, .010, (n, 1, 1)) * ax + np.where(x == 0, -.0030, 0) + r.normal(0, .0035, (n, 1, 1)) * x; edge = .0035 * hashnoise(s[..., None] * 22 + x * 3 + 31 * np.arange(n)[:, None, None], 22) * ax
    V = arc(s[..., None], (y0[:, None] + skew * (s - s0[:, None]))[..., None] * 1 + w[..., None] * x, h[..., None] + pleat + edge); sh = V.shape[:3]
    st = np.stack([np.broadcast_to(x, sh), np.broadcast_to((s - s0[:, None])[..., None], sh), np.broadcast_to(shade(r, s0, y0, k)[:, None, None], sh)], -1); dd = np.minimum(y0, (R0 + s0 * CB) * D - y0) - raf(s0); near = .5 * np.exp(-(np.maximum(dd, 0) / .040)**2)          # grime and shade beside the main rafters
    mk = np.stack([np.broadcast_to(s[..., None], sh), np.broadcast_to(near[:, None, None], sh), np.broadcast_to(u[..., None], sh)], -1)
    keep = np.ones((n, sh[1] - 1, sh[2] - 1), bool); cen = (V[:, 1:, 1:] + V[:, :-1, :-1]) / 2
    for p in pins:
        keep &= np.linalg.norm(cen - p, axis=-1) > .030 * 0 - .008 * (sh[2] == 5)
    g.grid(V, st, mk, 2, keep=keep)
    for s1, gap1 in rows:                               # the laths themselves: split palm wood
        rr = R0 + s1 * CB; y = np.linspace(-.02, rr * D + .02, 7); c = arc(s1 + .003 * hashnoise(y * 6 + s1 * 50, 23), y, h_lath(s1) + sag(np.full(7, s1), y, k)); a = np.arange(5) / 5 * 6.2832
        mm = np.zeros((1, 7, 4, 3)); mm[..., 0] = s1; mm[..., 2] = r.uniform(.05, .35); g.tube(c, .0052, 4, mk=mm, mat=0, caps=False)
    m = int(n * tails * many); j = r.integers(0, n, m); ln = np.where(r.random(m) < .30, r.uniform(.14, .42, m), np.clip(r.exponential(.08, m) + .03, .03, .3)); tail_ends(g, r, s0[j] + r.uniform(-.01, .05, m), y0[j] + r.normal(0, .01, m), ln, r.uniform(.006, .017, m) + .03 * ln, 7 if len(X) == 5 else 5, start_h=h_lath(s0[j]) + sag(s0[j], y0[j], k) - .012, who=k)
    for _ in range(3 if len(X) == 5 else 4):
        j = r.integers(0, n); q = int(r.integers(9, 20)); tail_ends(g, r, np.full(q, s0[j]) + r.normal(0, .035, q), y0[j] + r.normal(0, .025, q), r.uniform(.12, .46, q), r.uniform(.008, .024, q), 7, start_h=h_lath(s0[j]) + sag(s0[j:j + 1], y0[j:j + 1], k)[0] - .010, who=k)


def backing(g, r, a, b, pins, step=.07, across=9):
    """The dark outer layers of the thatch. Its holes are the pinholes of sky."""
    s = np.arange(a, b + step, step).clip(None, b); f = np.linspace(0, 1.10, across + 1); y = f[None] * D * (R0 + s[:, None] * CB); h = h_lath(s)[:, None] + .055 + .010 * hashnoise(s[:, None] * 7 + f * 40, 25)
    V = arc(s[:, None], y, h); mk = np.stack([np.broadcast_to(s[:, None], y.shape), np.full(y.shape, 2.0), np.zeros(y.shape)], -1); st = np.stack([np.broadcast_to(f * 40 % 2 - 1, y.shape), np.broadcast_to(s[:, None], y.shape), np.full(y.shape, .9)], -1)
    cen = (V[1:, 1:] + V[:-1, :-1]) / 2; keep = np.ones(cen.shape[:2], bool)
    for p in pins:
        d = np.linalg.norm(cen - p, axis=-1); i, j = np.unravel_index(np.argmin(d), d.shape); keep[i, j] = False; q = V[[i, i, i + 1, i + 1], [j, j + 1, j + 1, j]]; u = np.arange(16) / 4; e = u.astype(int); u = (u - e)[:, None]; o = q[e] * (1 - u) + q[(e + 1) % 4] * u
        c = o.mean(0) * .3 + p * .7 + (o.mean(0) - p) @ _n * _n * .7; x = o - c; x = x / np.linalg.norm(x, axis=1, keepdims=True); inn = c + x * (r.uniform(.0028, .0075) * (1 + .5 * hashnoise(np.arange(16) * .7 + i * 9, 26)))[:, None]; W = np.stack([o, inn])       # a ragged little hole, not a missing square
        g.grid(W, np.full((2, 16, 3), .9), np.stack([np.full((2, 16), s[i]), np.full((2, 16), 2.0), np.zeros((2, 16))], -1), 2, closed=True)
    g.grid(V[None], st[None], mk[None], 2, keep=keep[None])


_n = np.array([SB, 0, CB])
RINGS_UP = [.30, .80, .885, 1.45, 2.05, 2.65, 3.30, 3.95]; RINGS_LOW = [4.6, 5.25, 5.95, 6.65, 7.35, 8.05, 8.75, 9.35]
PROF_FINE = [(-.42, -.003, .008), (-.09, -.0095, .0095), (.09, -.0098, .0088), (.42, -.0035, .005), (.98, .013, .014), (1.75, .028, .030)]
PROF_LOW = [(-.30, -.004, .009), (.05, -.010, .009), (.45, -.003, .006), (1.0, .013, .014), (1.6, .028, .030)]


def purlins(g, r, k, rings, sides=8):
    for j, s0 in enumerate(rings):
        rp = purlin_r(s0); rr = R0 + s0 * CB; side = (1 if (k + j) % 2 else -1) * rp * .98; ov = min(.10, .25 * rr * D); y = np.linspace(-ov, rr * D + ov, 11); s = s0 + side + .006 * hashnoise(y * 3 + s0 * 31, 60 + k)
        mk = np.zeros((1, 11, sides, 3)); mk[..., 0] = s0; mk[..., 2] = r.uniform(.2, .7); g.tube(arc(s, y, raf(s0) + rp + .002 * hashnoise(y * 5, 70 + k)), rp * r.uniform(.85, 1.12) * (1 + .06 * hashnoise(y * 9, 80 + k)), sides, st_id=r.random(), mk=mk, mat=0)


def upper(k, fine=1.0):
    """Everything of blade k that is seen from our seat in the great wheel: slope 0 to 4.2 m, and the whole main rafter."""
    g = Geo(); r = rng(3, k); Y, RR = rafter(g, k); pins = np.array([arc(s, f * D * (R0 + s * CB), h_lath(s) + .012) for s, f in zip(r.uniform(.6, SPLIT, 3) ** 1.0, r.uniform(.12, .88, 3))])
    ys = poles(g, k, .84, SPLIT + .02, [.5], 0) + poles(g, k, 2.68, SPLIT + .02, [.25, .75], 1); purlins(g, r, k, RINGS_UP)
    for s0 in RINGS_UP:
        lash(g, r, s0, Y(s0), RR(s0), purlin_r(s0) * 1.9, 5 if s0 < 3 else 4, 13, 4, .0032)
        for t, y, q in ys:
            if s0 > t[0] + .03:
                lash(g, r, s0, np.interp(s0, t, y), np.interp(s0, t, q), purlin_r(s0) * 1.6, 2, 11, 4, .0027)
    # the bent-wood ring: two bundles, one under the rafter tips, one on top, tied at every rafter
    for hh, ss, rad in ((-1, .045, .017), (-1, .083, .013), (1, .035, .015), (1, .075, .012)):
        rr = R0 + ss * CB; y = np.linspace(0, rr * D, 7); a = (k + y / (rr * D)) * D; f = 1 + .10 * np.sin(5 * a + ss * 90) + .06 * np.sin(13 * a + ss * 50)
        q = raf(0) + rad; mk = np.zeros((1, 7, 8, 3)); mk[..., 0] = .15; mk[..., 2] = .55; g.tube(arc(ss + .008 * np.sin(4 * a + ss * 70), y, hh * q + .004 * np.sin(6 * a)), rad * f, 8, st_id=.3 + ss, mk=mk, mat=0, caps=False)
    lash(g, r, .055, Y(.05), RR(.05) + .022, .020, 8, 16, 5, .0033, 1.6)
    rows, s = [], .10
    while s < SPLIT - .02:
        gap = .135 + .008 * s; rows.append((s, gap)); s += gap
    thatch(g, r, rows, .040 / fine, pins, PROF_FINE, (-1, -.15, 0, .15, 1), .80 * fine, k=k); backing(g, r, .02, SPLIT + .03, pins)
    m = 26; tail_ends(g, r, r.uniform(.03, .13, m), r.uniform(0, 1, m) * D * .82, r.uniform(.04, .20, m) , r.uniform(.004, .012, m), who=k)
    return g


def lower(v, fine=1.0):
    """Slope 4.2 m to the eave. Seven kinds, each used by four blades."""
    g = Geo(); r = rng(4, v); a, b = SPLIT - .02, SL; pins = np.array([arc(s, f * D * (R0 + s * CB), h_lath(s) + .012) for s, f in zip(r.uniform(SPLIT + .2, SL - .4, 4), r.uniform(.08, .92, 4))])
    ys = poles(g, v, SPLIT - .02, SL - .03, [.25, .5, .75], 5, step=.16, sides=7); purlins(g, r, v, RINGS_LOW, 7)
    for s0 in RINGS_LOW:
        lash(g, r, s0, 0, raf(s0) * 1.04, purlin_r(s0) * 1.9, 5, 12, 4, .0034)
        for t, y, q in ys:
            lash(g, r, s0, np.interp(s0, t, y), np.interp(s0, t, q), purlin_r(s0) * 1.6, 2, 10, 4, .0030)
    rows, s = [], SPLIT + .075
    while s < SL - .05:
        gap = .165 + .004 * (s - 4); rows.append((s, gap)); s += gap
    thatch(g, r, rows, .058 / fine, pins, PROF_LOW, (-1, 0, 1), .62 * fine, k=v * 4); backing(g, r, a, b, pins, .11, 12)
    m = int(150 * fine); rr = R1; tail_ends(g, r, SL - r.uniform(.0, .16, m), r.uniform(0, 1, m) * D * rr, np.clip(r.normal(.20, .07, m), .06, .36), r.uniform(.018, .048, m), start_h=h_lath(SL) + r.uniform(-.01, .06, m), who=v * 4)     # the fringe at the eave
    return g


# how a blade gives when it is thrown open: shape keys, amplitude 1 = one metre at the tip
_up = np.array([-CB, 0, SB]); _n = np.array([SB, 0, CB]); REACH = S_HINGE


def _along(V):
    return V @ _up


KEYS = dict(bend=lambda V: V + (np.maximum(_along(V), 0) / REACH)[:, None] ** 2.2 * _n, lag=lambda V: V + (np.maximum(_along(V), 0) / REACH)[:, None] ** 2.0 * np.array([0, 1.0, 0]),
            twist=lambda V: V + ((np.maximum(_along(V), 0) / REACH) * V[:, 1])[:, None] * _n)


def bits(n=4):
    """Loose leaf scraps that fall while the wheel turns."""
    out = []
    for i in range(n):
        g = Geo(); r = rng(6, i); L = 6; u = np.linspace(0, 1, L); ln = r.uniform(.03, .085); x = np.array([-1, 0, 1.0]); w = r.uniform(.004, .010) * np.sin(np.pi * np.clip(u * .85 + .12, 0, 1)); c = r.uniform(-1.5, 1.5)
        a = c * (u - .5); P = np.stack([np.zeros(L), (u - .5) * ln, np.cos(a * 2) * ln * .22], -1); tw = r.uniform(-1, 1) * (u - .5) * 2
        V = P[:, None] + (w[:, None] * x)[..., None] * np.stack([np.cos(tw), 0 * tw, np.sin(tw)], -1)[:, None] + (np.abs(x)[None] * w[:, None] * .4)[..., None] * np.array([0, 0, 1.0])
        st = np.stack([np.broadcast_to(x, V.shape[:2]), np.broadcast_to(u[:, None] * ln, V.shape[:2]), np.full(V.shape[:2], r.random())], -1); mk = np.stack([np.full(V.shape[:2], 6.0), np.ones(V.shape[:2]), np.broadcast_to(u[:, None], V.shape[:2])], -1); g.grid(V, st, mk, 2); out.append(g)
    return out
