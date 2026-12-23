"""Lids, lashes and the wet edge of the great eye. One closed piece of skin round the opening, so there are no seams at the corners.
Iris radius = 1 (6 mm in a real eye), eyeball radius 2, its middle at z = CY. The outer corner is at -x, the nose at +x.
Shape keys on everything that belongs to the lids: smile (lower lid lifts, cheek and crow's feet follow), wide (upper lid opens), tremble_a and tremble_b (lashes)."""
import math
import bpy
import numpy as np
import look
from lib import *

CY = -1.73; W = 2.62


def ball(x, y):
    return CY + np.sqrt(np.maximum(4.0 - (x * np.where(np.abs(x) > 1, 1 - .26 * ss(1, 2.7, np.abs(x)), 1)) ** 2 - y ** 2, .0025))


def margin(x, up):
    q = np.clip(np.abs(x + (.12 if up else -.18)) / (W + .2), 0, 1); return 1.10 * (1 - q ** 2.3) ** .85 - .06 if up else -1.17 * (1 - q ** 2.1) ** .9 + .03


def corners():
    x = np.linspace(-2.82, 2.82, 6000); ok = x[margin(x, 1) > margin(x, 0) + .004]; return ok[0], ok[-1]


XL, XR = corners()


def lift(x, y, d, up):
    """How far a point goes with the lower lid's smile and with the upper lid's opening."""
    k = np.clip(1 - (x / 2.64) ** 2, 0, 1); lo = np.where(up, 0, 1.) * k * np.exp(-(d / .62) ** 1.3); hi = np.where(up, 1., 0) * k * np.exp(-(d / .40) ** 1.3); return .215 * lo, .085 * hi


def slide(x, y, d, up, which):
    """Offset of a point for a shape key: along y, and forward with the ball underneath."""
    s, w = lift(x, y, d, up); dy = s if which == "smile" else w; near = np.exp(-(d / .5) ** 2); cx = np.clip(x, -2.5, 2.5); return np.stack([0 * x, dy, (ball(cx, y + dy) - ball(cx, y)) * near + (.05 * s / .215 if which == "smile" else 0)], -1)


def keys_on(o, V, shapes):
    o.shape_key_add(name="Basis", from_mix=False)
    for n, D in shapes.items():
        k = o.shape_key_add(name=n, from_mix=False); k.data.foreach_set("co", (V + D).astype(np.float32).ravel()); k.slider_min, k.slider_max = -2, 2
    return o


def m_skin():
    g = G("eye_skin"); p = g.obj(); d = g.attr("out"); s = g.attr("arc"); rim = g.attr("rim"); w = g.noise(p, 2.6, 3, .55, color=True) - .5; q = p + w * .10
    e1 = g.voronoi(q * g.xyz(.78, 1.15, .9), 15, "DISTANCE_TO_EDGE"); e2 = g.voronoi(q * g.xyz(1.1, .85, 1.) + g.xyz(3, 1, 2), 37, "DISTANCE_TO_EDGE"); lines = g.map(e1, .0, .13) * .62 + g.map(e2, .0, .15) * .38                 # the fine net of crossing lines
    pore = g.map(g.voronoi(p, 21), .05, .20) * .5 + .5; soft = g.noise(p, 9, 4, .6); long_ = g.noise(g.xyz(s * 1.3, g.attr("arc2") * 1.3, d * 6.5) + w * .7, 1.7, 3, .55); fold = g.map(g.abs(long_ - .5), 0, .055)
    big = g.noise(p, 1.1, 4, .6); c = g.ramp(big, [(.28, (.37, .170, .096)), (.5, (.49, .250, .150)), (.75, (.58, .325, .205))]); c = g.mixc(g.map(g.noise(p, 4.2, 3), .45, .72, 0, .35), c, (.47, .165, .115)); c = g.mixc(rim * .85, c, (.62, .235, .175)); c = g.mixc(g.map(d, .10, .75, .42, 0), c, (.45, .165, .120))
    frk = g.map(g.voronoi(p + w * .2, 3.1), .03, .075, 1, 0) * g.map(g.noise(p + g.xyz(5, 5, 5), 1.7, 2), .5, .6); c = g.mixc(frk * .30, c, (.24, .095, .045)); c = g.hsv(c, .5, 1.02, g.map(lines, .2, 1., .80, 1.05) * g.map(pore, .5, 1, .86, 1.))
    h = lines * .55 + pore * .35 + soft * .5 + fold * .55; wet = g.map(rim, .55, 1.)
    return g.out(g.bsdf(c, .43, sss=.55, sss_r=(1, .36, .19), sss_s=.075, spec=.5, coat=g.map(wet, 0, 1, .10, 1.), coat_r=g.map(wet, 0, 1, .38, .06), sheen=.12, normal=g.bump(h, .017, .62)))


def m_lash():
    g = G("eye_lash"); al = g.attr("al"); return g.out(g.mix(g.map(al, .55, 1., .06, .42), g.bsdf(g.mixc(al, (.016, .008, .005), (.075, .030, .012)), .34, coat=.35, coat_r=.25), g.translucent((.38, .15, .05))))


def m_fuzz():
    g = G("eye_fuzz"); return g.out(g.mix(.5, g.bsdf((.75, .52, .32), .4), g.translucent((.95, .66, .36))))


def build(col, loc, q="final", seed=5):
    Q = np.random.default_rng(seed); k = 1. if q == "final" else .6; h = {}
    # ---- the skin: rays from the middle of the opening
    na, nd = int(1100 * k), int(210 * k); ph = np.linspace(0, TAU, na, endpoint=False); xm, hw = (XL + XR) / 2, (XR - XL) / 2; cx = xm + hw * np.cos(ph); up = ph < math.pi; cy = np.where(up, margin(cx, 1), margin(cx, 0)); yk = (margin(XL, 1) + margin(XL, 0)) / 2, (margin(XR, 1) + margin(XR, 0)) / 2
    end = np.exp(-((np.abs(np.cos(ph)) - 1) / .0025) ** 2); cy = cy * (1 - end) + np.where(cx < 0, yk[0], yk[1]) * end; C = np.stack([cx, cy], 1); D = C / np.linalg.norm(C, axis=1, keepdims=True); arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    v = np.linspace(0, 1, nd); e = np.clip(v / .085, 0, 1); o_ = .040 * (1 - np.cos(e * math.pi / 2)) + 4.6 * np.clip((v - .085) / .915, 0, 1) ** 1.75; rise = .150 * np.sin(e * math.pi / 2)
    X, Y = C[:, 0:1] + D[:, 0:1] * o_, C[:, 1:2] + D[:, 1:2] * o_; Dd = np.broadcast_to(o_, X.shape); U = np.broadcast_to(up[:, None], X.shape); mh = ball(np.clip(cx, -2.5, 2.5), cy)[:, None]
    zf = -.60 + .64 * ss(1.25, 2.75, Y) * (1 - .35 * ss(1.2, 3.8, np.abs(X))) + .14 * ss(-1.75, -3.3, Y) - .40 * ss(1.6, 4.4, -X) + .95 * ss(2.95, 4.7, X); zs = ball(X, Y) + .150; a = np.clip(.5 + .5 * (zs - zf) / .34, 0, 1); field = zf * (1 - a) + zs * a + .34 * a * (1 - a)
    w = ss(.0, .42, Dd - .04); Z = (mh + rise) * (1 - w) + field * w
    wander = lambda s, sd: look.noise(np.stack([X.ravel() * s, 0 * X.ravel(), 0 * X.ravel() + sd], 1), sd).reshape(X.shape)
    act = np.clip(1 - (np.abs(X) / 2.95) ** 2.2, 0, 1); calm = ss(.0, .22, np.abs(Y - np.where(X < 0, yk[0], yk[1]))); yc = margin(np.clip(X, -2.8, 2.8), 1) + .50 * act ** .8 + .06 + .03 * wander(1.4, 3); t_ = Y - yc; upm = U * ss(0, .25, act) * calm
    Z = Z + upm * (.115 * np.exp(-((t_ - .19) / .16) ** 2) - .095 * np.exp(-(t_ / .062) ** 2) * (1 + .3 * wander(3, 4)) - .020 * np.exp(-((t_ + .21 + .03 * wander(2.2, 5)) / .022) ** 2) - .030 * np.exp(-((t_ - .52 - .05 * wander(1.1, 6)) / .05) ** 2))
    lm = (~U) * ss(0, .25, act) * calm; yl = margin(np.clip(X, -2.8, 2.8), 0); t1 = Y - (yl - .40 * act ** .6 - .05 + .035 * wander(1.7, 7)); t2 = Y - (yl - .86 + .10 * X * .4 + .05 * wander(1.2, 8)); Z = Z + lm * (.055 * np.exp(-((t1 - .20) / .13) ** 2) - .050 * np.exp(-(t1 / .042) ** 2) - .034 * np.exp(-(t2 / .055) ** 2) * ss(-2.6, -.4, X))
    rx, ry = X - XL, Y - yk[0]; rr = np.hypot(rx, ry); an = np.degrees(np.arctan2(ry, -rx)); feet = sum(k_ * np.exp(-((an - a_ - 5 * np.sin(rr * 2.3 + a_) - 7 * rr * np.sign(a_)) / (4.6 / (.35 + rr))) ** 2) for a_, k_ in ((-31, .8), (-13, 1.), (5, .9), (22, .7))) * ss(.10, .5, rr) * (1 - ss(.9, 2.0, rr)) * (X < XL + .1)
    q3 = np.stack([X, Y, Z], -1).reshape(-1, 3); wob = (look.noise(q3 * .8, 2) * .050 + look.noise(q3 * 2.3, 3) * .020 + look.noise(q3 * 6, 9) * .006).reshape(X.shape) * ss(.05, .5, Dd); Z = Z + wob - .040 * feet
    V = np.stack([X, Y, Z], -1); sm = slide(X, Y, Dd, U, "smile"); cheek = np.exp(-((Y + 2.05) / .55) ** 2 - ((X + .2) / 1.9) ** 2); sm[..., 2] += .15 * cheek - .055 * feet + .05 * lm * np.exp(-((t1 - .2) / .15) ** 2); sm[..., 1] += .07 * cheek; wd = slide(X, Y, Dd, U, "wide")
    turn_ = arc[-1] / TAU; ph_ = arc / turn_ * (1 - 1 / na)
    o = mesh("eye_lids", V.reshape(-1, 3), grid_faces(na, nd, wrap_u=True), m_skin(), attrs=dict(rim=np.broadcast_to(1 - ss(.045, .16, v)[None], X.shape).ravel(), out=Dd.ravel(), arc=np.broadcast_to((turn_ * np.cos(ph_))[:, None], X.shape).ravel(), arc2=np.broadcast_to((turn_ * np.sin(ph_))[:, None], X.shape).ravel()), col=col, loc=loc); keys_on(o, V.reshape(-1, 3), dict(smile=sm.reshape(-1, 3), wide=wd.reshape(-1, 3))); h["lids"] = o
    # ---- peach fuzz that lights up against the sun
    n = int(11000 * k); i = Q.integers(0, na, n); j = np.clip((np.sqrt(Q.uniform(.04, .62, n)) * nd).astype(int), 0, nd - 1); base = V[i, j]; ln = Q.uniform(.06, .22, n); dr = np.stack([D[i, 0] * .8 - .35, D[i, 1] * .55 + .25, np.full(n, .42)], 1) + Q.normal(0, .22, (n, 3)); dr /= np.linalg.norm(dr, axis=1, keepdims=True); s = np.linspace(0, 1, 6); P = base[:, None] + dr[:, None] * (ln[:, None] * s)[..., None] - np.array([0, 0, 1.]) * (.5 * ln[:, None] * s ** 2)[..., None]
    hairs("eye_fuzz", P, Q.uniform(.0009, .0017, (n, 1)) * (1 - .8 * s), m_fuzz(), None, col, loc)
    # ---- lashes: small uneven groups whose tips lean together
    lash = m_lash(); kk = 22; s = np.linspace(0, 1, kk)
    for up_ in (1, 0):
        ng = 66 if up_ else 50; c0 = np.linspace(XL + .16, XR - (.40 if up_ else .55), ng) + Q.normal(0, .020, ng); cnt = Q.choice([1, 2, 3, 4, 5], ng, p=[.10, .22, .32, .24, .12] if up_ else [.28, .34, .26, .10, .02]); g_ = np.repeat(np.arange(ng), cnt); n = len(g_); gl = Q.uniform(.78, 1.12, ng); gt = Q.normal(0, .10, ng)
        x0 = np.clip(c0[g_] + Q.normal(0, .026, n), XL + .08, XR - .2); row = Q.uniform(0, 1, n); y0 = margin(x0, up_); sg = 1 if up_ else -1; z0 = ball(np.clip(x0, -2.5, 2.5), y0) + .150 - .012 * row; y0 = y0 + sg * (.028 + .045 * row); ln = gl[g_] * Q.uniform(.82, 1.15, n) * (1.10 if up_ else .52) * (1 - .38 * np.abs((x0 - .05) / W) ** 2.2); fan = x0 * .24 + gt[g_] + Q.normal(0, .045, n); lean = (c0[g_] - x0) * .75; curl = Q.uniform(.85, 1.18, n)[:, None]
        L = ln[:, None]; PX = x0[:, None] + (fan[:, None] * s ** 1.15) * L + lean[:, None] * s ** 1.4; PY = y0[:, None] + sg * L * (.10 * s + .74 * curl * s ** 2.1 if up_ else .28 * s + .50 * curl * s ** 1.8); PZ = z0[:, None] + L * (.98 * s - (.52 if up_ else .46) * s ** 2.3); P = np.stack([PX, PY, PZ], -1)
        R = (Q.uniform(.0062, .0088, (n, 1)) if up_ else Q.uniform(.0044, .0062, (n, 1))) * np.clip(1 - s, .02, 1) ** .62 * (.80 + .20 * np.sin(np.clip(s * 4, 0, 1) * math.pi / 2)); v_, f_, i_, al, ar = tubes(P, R, 7); o = mesh(f"eye_lashes_{up_}", v_, f_, lash, attrs=dict(al=al), col=col, loc=loc)
        b = np.stack([x0, y0, z0], 1); mv = {w_: slide(b[:, 0], b[:, 1], np.full(n, .05), np.full(n, bool(up_)), w_)[i_] for w_ in ("smile", "wide")}; r1, r2 = Q.normal(0, 1, (2, n, 3)); amp = (al ** 1.8)[:, None] * ln[i_][:, None] * .012; keys_on(o, v_, dict(mv, tremble_a=r1[i_] * amp, tremble_b=r2[i_] * amp)); h[f"lash{up_}"] = o
    # ---- wet edge, and the small pink flesh in the inner corner
    g = G("eye_wet"); wet = g.out(g.mix(g.fresnel(1.4) * .9 + .05, g.transparent((1, .93, .88)), g.glossy((1, .95, .9), .03)))
    for up_ in (1, 0):
        n = 240; x = np.linspace(XL + .02, XR - .02, n); y = margin(x, up_); sg = 1 if up_ else -1; r = (.034 if not up_ else .022) * (1 + .2 * np.sin(x * 7) + .15 * np.sin(x * 17 + 2)); y = y - sg * .010; z = ball(np.clip(x, -2.5, 2.5), y) + .030; v_, f_, i_, al, ar = tubes(np.stack([x, y, z], 1)[None], r[None], 12); o = mesh(f"eye_tear_{up_}", v_, f_, wet, col=col, loc=loc); j = np.repeat(np.arange(n), len(v_) // n) if len(v_) % n == 0 else np.clip((al * (n - 1)).round().astype(int), 0, n - 1)
        keys_on(o, v_, {w_: slide(x, y, np.full(n, .02), np.full(n, bool(up_)), w_)[j] for w_ in ("smile", "wide")}); h[f"tear{up_}"] = o
    # moist pink flesh that closes both corners: it starts behind the turning eyeball and comes forward to the lids; at the nose with the small round caruncle and the fold beside it
    g = G("eye_fornix"); p = g.obj(); red = g.map(g.noise(p, 5, 4, .6), .35, .7); cn = g.attr("corner"); pink = g.mixc(red * .6, (.66, .30, .22), (.58, .19, .135)); c = g.mixc(cn, g.mixc(red * .35, (.60, .50, .42), (.62, .33, .25)), pink)
    fm = g.out(g.bsdf(c, .24, sss=.6, sss_r=(1, .4, .25), sss_s=.08, coat=1., coat_r=.05, normal=g.bump(g.noise(p, 15, 4, .6), .010, .5), emit=c, emit_s=cn * .10))
    for side in (-1, 1):
        nx, nt = 170, 70; xx = np.linspace(XL - .10, -1.72, nx) if side < 0 else np.linspace(1.72, XR + .10, nx); tt = np.linspace(-.08, 1.08, nt); lo, hi = margin(xx, 0)[:, None], margin(xx, 1)[:, None]; yk_ = yk[0 if side < 0 else 1]; gap = np.maximum(hi - lo, .05); mid = (hi + lo) / 2; Yf = mid + gap * (tt[None] - .5); Xf = np.broadcast_to(xx[:, None], Yf.shape); cor = np.maximum(np.abs(Xf - (XL if side < 0 else XR)) * np.where(np.sign(Xf) * (np.abs(Xf) - (abs(XL) if side < 0 else XR)) * side > 0, 0, 1), 0)
        Zf = ball(np.clip(Xf, -2.5, 2.5), Yf) - .05 - .25 * (1 - ss(1.72, 2.05, np.abs(Xf))) + (.10 if side < 0 else .13) * (1 - ss(.0, .60, cor))
        if side > 0:
            wob = look.noise(np.stack([Xf.ravel() * 7, Yf.ravel() * 7, 0 * Yf.ravel()], 1), 4).reshape(Xf.shape); Zf = Zf + (.075 + .018 * wob) * np.exp(-((Xf - XR + .235) / .125) ** 2 - ((Yf - yk_ + .01) / .10) ** 2) + .035 * np.exp(-((Xf - XR + .50 - .5 * (Yf - yk_) ** 2) / .055) ** 2)
        mesh(f"eye_fornix_{side}", np.stack([Xf, Yf, Zf], -1).reshape(-1, 3), grid_faces(nx, nt, flip=False), fm, attrs=dict(corner=(1 - ss(.10, .62, cor)).ravel()), col=col, loc=loc)
    return h


def animate(h, f0, f1, smile, wide):
    T = [f / 60 for f in range(f0 - 1, f1 + 2)]; val = dict(smile=[smile(t) for t in T], wide=[wide(t) for t in T], tremble_a=[math.sin(t * 9.1) * .8 + math.sin(t * 23.7 + 1) * .5 + 1.6 * max(0, 1 - abs(t - 49.56) * 6) * math.sin(t * 70) for t in T], tremble_b=[math.sin(t * 11.3 + 2) * .8 + math.sin(t * 19.1) * .5 for t in T])
    for o in h.values():
        kb = o.data.shape_keys
        for n in kb.key_blocks.keys():
            if n in val:
                look.keys(kb, f'key_blocks["{n}"].value', f0 - 1, val[n])
