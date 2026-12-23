"""Sails: one ribbed stalk that runs on as a mast behind one spade-shaped leaf. Plain numpy.

leaf coordinates: x across from the midrib, y up along it, both measured on the flat leaf. The leaf rolls up like a scroll from
both edges towards the midrib, front inside, so a shut sail shows only the silver back.
sail(p, o, q)  builds plant p (a dict from KNEE or TALL) at opening o (0 tight scroll .. 1 open) with detail q (NEAR, MID, FAR).
The same p and q give the same points for every o. Materials: 0 front, 1 back, 2 rim, 3 stalk, 4 husk, 5 dead leaf.
Point attributes. On leaves: up (0 stalk .. 1 tip), side (0 midrib .. 1 edge), vein, whole (0 at a bite or tear .. 1). On stalks the same channels hold: side = joint, vein = leaf scar, whole = crest of a rib."""
import numpy as np
from .geo import *

NEAR = dict(name="near", nv=92, fill=2, nu=28, rows=1.0, thick=True, husk=1.0)
HALF = dict(name="near", nv=30, fill=-1, nu=10, rows=.36, thick=True, husk=.42)          # 8 to 30 m: real thickness, bites and rolled hems, about a tenth of the triangles
MID = dict(name="mid", nv=9, fill=0, nu=3, rows=.12, thick=False, husk=0)
FAR = dict(name="far")
BASE = dict(H=.66, W=(.27, .28), lobe=(.12, .11), wide=.16, tip=1.0, stalk=.30, r=(.0135, .0105), rtip=.0030, ribs=7, lean=(3, 1), tilt=22, nod=-6, side=0, yaw=0, twist=4, camber=.16, dihedral=(12, 9), ogee=.5, ruffle=.012, sag=.03, dead=(),
            hem=.17, rin=.006, rout=.0125, gap=.005, th=(.0030, .0013), vein=.0040, pillow=.0034, nvein=5, ext=.020, bites=(), tears=(), holes=(), eaten=None, husks=3, toes=5, nodes=4, skew=.04, seed=1, strips=0, pups=(), tall=False, fold=(), most=1.0, dry=False)
def P(**k): return dict(BASE, **k)

def edge(p, s, n):
    """The leaf edge of one side (0 right, 1 left), from the notch at the stalk round the lobe to the tip, on the flat leaf, metres."""
    w, H, b, m = p["W"][s], p["H"], p["lobe"][s], p["wide"]
    g = p["ogee"]; c = np.array([[.05, .004], [.22, -.62 * b], [.52, -b], [.85, -.60 * b], [.985, m - .14], [1.0, m + .03], [.965, m + .20], [.82, m + .36], [.56 - .05 * g, m + .20 + (.8 - m) * .52], [.29 - .06 * g, m + .20 + (.8 - m) * .74], [.125 * p["tip"], .915], [.010, 1.0]]) * [w, H]
    E = spline(c, n); t = np.linspace(0, 1, n); f = np.sin(np.pi * np.clip(t * 1.02, 0, 1)) ** .5; E[:, 0] *= 1 + .035 * f * n1(t * 5, p["seed"] * 7 + s) + .012 * f * n1(t * 23, p["seed"] * 7 + s + 40); E[:, 1] += .014 * H * f * n1(t * 4, p["seed"] * 7 + s + 80); return E

def columns(p, fill, d=.013):
    """Positions across half the leaf, 0 midrib .. 1 edge, with points right on every vein; and how much of a vein each one is."""
    k = p["nvein"]; av = (np.arange(k) + 1) / (k + .75)
    if fill == 0: a = np.array([0, .30, .60, .87, 1.0]); return a, np.zeros(5), av
    if fill < 0:
        a, h = [0.0], [0.0]; last = 0
        for x in av: a += [lerp(last, x, .27), lerp(last, x, .73), x]; h += [0, 0, 1.0]; last = x          # on the flanks of the ribs, where the slope is: tops and valleys alone would shade flat
        a += [lerp(last, 1, .35), lerp(last, 1, .75), .975, 1.0]; h += [0, 0, 0, .5]; i = np.argsort(a); return np.array(a)[i], np.array(h)[i], av
    a, h = [0, d * 1.2], [0, 0]; last = 0
    for x in av:
        for j in range(1, fill + 1): a.append(last + (x - last) * j / (fill + 1)); h.append(0)
        a += [x - d, x, x + d]; h += [.25, 1, .25]; last = x
    for j in range(1, fill + 2): a.append(last + (1 - last) * j / (fill + 2)); h.append(0)
    a += [1 - 1.6 * d, 1 - .6 * d, 1]; h += [.0, .8, .8]; i = np.argsort(a); return np.array(a)[i], np.array(h)[i], av

def flat(p, s, a, v):
    """Flat leaf positions for columns a and rows v: rows fan out from the notch and lean up towards the tip."""
    E = edge(p, s, 900); e = np.stack([np.interp(v, np.linspace(0, 1, 900), E[:, i]) for i in (0, 1)], -1); H = p["H"]; g = e[:, 1] / H; k = .035
    m = H * np.minimum(k * np.log1p(np.exp((g - .17 * (1 - g)) / k)) + .012 * v, 1); m = np.maximum.accumulate(np.where(v >= 1, H * .997, np.minimum(m, H * .997))); A = a[None]; aw = A + .035 * 4 * A * (1 - A) * fbm(np.stack(np.broadcast_arrays(A * 2.2, v[:, None] * 3, p["seed"] + s * .5), -1), 5, 2)
    return np.stack([e[:, None, 0] * aw, m[:, None] + (e[:, None, 1] - m[:, None]) * aw], -1), e, m

def rolled(p, s, o, x, y):
    """Where the flat point (x, y) goes when the leaf is open by o: sideways, forwards, and how flat it is there (1 flat, 0 inside the roll)."""
    E = edge(p, s, 900); H = p["H"]; k = int(np.argmin(E[:, 1])); yy = np.linspace(E[k, 1], H, 70); W = np.maximum(np.interp(yy, np.maximum.accumulate(E[k:, 1]), E[k:, 0]), .004 * H); oo = np.clip(o * (1 + p["skew"]) - p["skew"] * (.5 + (s - .5)), 0, 1) if 0 < o < 1 else o
    r0 = lerp(p["rin"], p["rout"], oo ** 3); R = np.sqrt(r0 ** 2 + W * p["gap"] / np.pi); hem = p["hem"]; u = np.clip(yy / H, 0, 1); mid = 4 * oo * (1 - oo)
    lin = R.max() * 1.03 + (W.max() * (1 - hem) - R.max() * 1.03) * oo * (1 + mid * .22 * (u - .35)); prop = R * 1.03 + (W * (1 - hem) - R * 1.03) * oo; sf = lerp(prop, np.minimum(lin, W * (1 - hem * .8)), .62) * (1 + (.05 * mid + .02) * n1(u * 3.1, p["seed"] + 9 * s, 2)); sf = np.maximum(sf, R * 1.03 * (1 - oo))
    nx = 520; X = np.linspace(0, W.max() * 1.06, nx); dx = X[1]; soft = np.maximum(.30 * R, .006 * W.max())[:, None]; f = ss(-1, 1, (X[None] - sf[:, None]) / soft); kap = p["camber"] * oo / W.max() * .8 + f / np.sqrt(r0 ** 2 + np.maximum(W[:, None] - X[None], 0) * p["gap"] / np.pi)
    ph = np.cumsum(kap, 1) * dx - kap * dx / 2 + np.radians(p["dihedral"][s]) * oo * ss(0, .03 * H, X)[None]; TX, TN = np.cumsum(np.cos(ph), 1) * dx, np.cumsum(np.sin(ph), 1) * dx; TX, TN = np.roll(TX, 1, 1), np.roll(TN, 1, 1); TX[:, 0] = TN[:, 0] = 0
    i = np.clip((y - yy[0]) / (yy[1] - yy[0]), 0, len(yy) - 1.001); j = np.clip(x / dx, 0, nx - 1.001); i0, j0 = i.astype(int), j.astype(int); fi, fj = i - i0, j - j0
    def b(T): return (T[i0, j0] * (1 - fj) + T[i0, j0 + 1] * fj) * (1 - fi) + (T[i0 + 1, j0] * (1 - fj) + T[i0 + 1, j0 + 1] * fj) * fi
    return b(TX), b(TN), 1 - b(f)

def spine(p, o, n):
    """The middle line of stalk and mast: points, tangent, front and side vectors, distance along; Ls is where the leaf starts."""
    Ls, H = p["stalk"], p["H"]; L = Ls + H * (1 + p["ext"]); s = np.linspace(0, L, n); u = np.clip(s / Ls, 0, 1); y = (s - Ls) / H; kn = .06 * H if not p["tall"] else .035 * H
    th = np.radians(lerp(p["lean"][0], p["lean"][1], u) + 2.2 * n1(u * 2.3, p["seed"] + 3) + ss(-kn, kn, s - Ls) * (p["tilt"] * o - p["lean"][1]) + np.clip(y, 0, 1.1) * p["nod"] * (.35 + .65 * o)); zig = np.interp(s, *zigzag(p)) if p["tall"] else 0; la = np.radians(zig + p["side"] * np.sin(u * np.pi * .5) * (1 - .6 * ss(0, .6, y)) + 2.0 * n1(u * 2.1, p["seed"] + 5))
    T = np.stack([np.sin(la), -np.sin(th) * np.cos(la), np.cos(th) * np.cos(la)], -1); C = np.concatenate([[[0, 0, 0]], np.cumsum((T[1:] + T[:-1]) / 2 * (L / (n - 1)), 0)])
    F = unit(np.array([[0, 1.0, 0]]) - T * T[:, 1:2]); S = np.cross(F, T); a = np.radians(p["yaw"] + p["twist"] * np.clip(y, -.3, 1.1))[:, None]; F, S = F * np.cos(a) + S * np.sin(a), S * np.cos(a) - F * np.sin(a); return s, C, T, F, S

def along(q, s, X): return np.stack([np.interp(q, s, X[:, i]) for i in range(3)], -1)

def stalk_radius(p, s):
    Ls, H = p["stalk"], p["H"]; r = np.where(s < Ls, lerp(p["r"][0], p["r"][1], np.clip(s / Ls, 0, 1) ** .8), lerp(p["r"][1] * .86, p["rtip"], np.clip((s - Ls) / (H * (1 + p["ext"])), 0, 1) ** .85)); return r

def nodes(p):
    """Heights of the old leaf scars and the side each one is on."""
    r = np.random.default_rng(p["seed"] + 50); k = p["nodes"]; g = np.cumsum(r.uniform(.75, 1.25, k + 1) * np.linspace(1.35, .7, k + 1)); return g[:-1] / g[-1] * p["stalk"] * .97, (r.uniform(0, 1) + np.arange(k) * .382) % 1 * 2 * np.pi

def zigzag(p): h, _ = nodes(p); k = np.repeat(h, 2) + np.tile([-.10, .10], len(h)); sg = np.repeat([(1.5 + (i * 7 % 5) * .25) * (-1) ** i for i in range(len(h) + 1)], 2)[1:-1]; return np.append(k, p["stalk"] + .4), np.append(sg, 0)

def stubs(p, sp):
    """Snapped remains of old leaf stems, sticking out of some of the scars."""
    r = np.random.default_rng(p["seed"] + 70); hs, ph = nodes(p); s, C, T, F, S = sp; out = []; tall = p["tall"]; r1 = p["r"][1]
    for h, a in zip(hs, ph):
        if r.random() > (.45 if tall else .5) or h < .12 * p["stalk"]: continue
        c, t, f, sd = (along(np.array([h]), s, X)[0] for X in (C, T, F, S)); b = np.cross(t, f); d = f * np.cos(a) + b * np.sin(a); L = r.uniform(.06, .30) if tall else r.uniform(.008, .034); u = np.linspace(0, 1, 9); el = np.radians(r.uniform(25, 60)); dr = d * np.cos(el) + t * np.sin(el); q0 = lerp(p["r"][0], r1, h / p["stalk"]); P = c + d * q0 * .75 + dr * (L * u)[:, None] + t * (.10 * L * u ** 2)[:, None]; rr = r1 * .42 * np.interp(u, [0, .15, .8, 1], [1.35, 1.0, .85, .80]); nu = 10; g = 1 + .10 * np.cos(np.arange(nu) * 2 * np.pi / nu * 5)[None] + .12 * around(np.arange(nu) * 2 * np.pi / nu, u[:, None] * 3 + h * 9, p["seed"], 2); m = tube(P, rr[:, None] * g, nu, up=t, mat=3, caps=(False, True), a=dict(up=np.full(9, .3), vein=u ** 6, whole=.5 + 0 * u)); k = len(m.v); m.v[-nu - 1:-1] += dr * (L * .16 + .3 * rr[-1]) * r.uniform(-.6, 1, (nu, 1)); out.append(m)
    return out

def eats(p): e = p["eaten"]; return () if not e else e if hasattr(e[0], "__len__") else (e,)
def strips(p, sp, small=False):
    """Ribbons of leaf left hanging where a giant stripped it: they run from the mast and fall."""
    r = np.random.default_rng(p["seed"] + 77); s, C, T, F, S = sp; out = []; H, Ls = p["H"], p["stalk"]; E = eats(p)
    for i in range(p["strips"]):
        e = E[i % len(E)]; sd = 1 - 2 * e[0]; y0 = lerp(e[1] + .02, e[2] - .12, (i + r.uniform(.1, .9)) / p["strips"]); c, t, f, w = (along(np.array([Ls + y0 * H]), s, X)[0] for X in (C, T, F, S)); L = H * r.uniform(.10, .38); W = H * r.uniform(.008, .026); n = 34 if not small else 12; u = np.linspace(0, 1, n); out0 = H * r.uniform(.03, .10); a = np.radians(np.interp(u, [0, .08, .25, 1], [70, 25, -55, -86])) + .25 * n1(u * 4 + i * 5, p["seed"], 2); d = np.cos(a)[:, None] * (w * sd + f * r.uniform(-.3, .5)) + np.sin(a)[:, None] * np.array([0, 0, 1]); P = c + f * p["r"][1] + np.cumsum(d, 0) * L / n; tw = np.cumsum(.10 * n1(u * 3 + i, p["seed"] + 3)) + r.uniform(-.6, .6); wd = f[None] * np.sin(tw)[:, None] + np.cross(unit(np.gradient(P, axis=0)), f) * np.cos(tw)[:, None]; v = np.linspace(-1, 1, 7 if not small else 3)[None]; wid = W * np.interp(u, [0, .1, .6, 1], [.8, 1, .75, .25])[:, None]; G = P[:, None] + wd[:, None] * (v * wid)[..., None] + f * (.35 * W * (1 - v ** 2))[..., None]; out.append(sheet(G, p["th"][1], np.minimum((1 - u[:, None]) * L - .05 * H * np.abs(n1(v * 2.2 + i * 3, p["seed"] + 8, 2)), 1), dict(up=np.full(G.shape[:2], y0), side=.6 + 0 * G[..., 0], whole=np.repeat(np.clip(1.2 * (1 - u[:, None]), .1, 1), G.shape[1], 1)), mats=(0, 1, 2), ref=np.stack(np.broadcast_arrays(v * .05, 0 * u[:, None], u[:, None]), -1)))
    return out

def stalk(p, o, q):
    Ls, H, tall = p["stalk"], p["H"], p["tall"]; L = Ls + H * (1 + p["ext"]); nu = q["nu"]
    if q["name"] == "mid": s0 = np.concatenate([np.linspace(0, Ls * .93, 3 if not tall else 9), Ls + H * np.array([.06, .5, 1 + p["ext"]])])
    elif not tall: s0 = np.concatenate([np.linspace(0, Ls * .1, 7)[:-1], np.linspace(Ls * .1, Ls * .85, 34)[:-1], np.linspace(Ls * .85, Ls + .1 * H, 16)[:-1], np.linspace(Ls + .1 * H, L, 26)])
    else: s0 = np.concatenate([np.linspace(0, .6, 22)[:-1], np.linspace(.6, Ls * .93, 330)[:-1], np.linspace(Ls * .93, Ls + .08 * H, 40)[:-1], np.linspace(Ls + .08 * H, L, 70)])
    if q["rows"] < 1 and q["name"] == "near": hs, _ = nodes(p); w0 = .004 if not tall else .03; s0 = np.unique(np.concatenate([s0[::(6 if not tall else 9)], hs, hs - 1.6 * w0, hs + 1.6 * w0, [L]])); s0 = s0[(s0 >= 0) & (s0 <= L)]
    s, C, T, F, S = spine(p, o, 420); c = along(s0, s, C); t, f = unit(along(s0, s, T)), unit(along(s0, s, F)); r = stalk_radius(p, s0); r = r * (1 + .42 * np.exp(-((s0 - Ls) / (.035 * H)) ** 2)); a = np.arange(nu) * 2 * np.pi / nu; z = s0[:, None]; k = p["ribs"]; grow = np.ones((len(s0), nu)); scar = np.zeros_like(grow); node = np.zeros_like(grow); crest = np.zeros_like(grow)
    if q["name"] == "near":
        hs, ph = nodes(p); amp = .13 if not tall else .15; band = np.searchsorted(hs, s0); crest = np.abs(np.cos((a[None] + band[:, None] * np.pi / k) * k / 2)) ** .7; grow += amp * (crest - .5) * (1 - .4 * ss(Ls, Ls + H, z)); w = .0035 if not tall else .022; rr = p["r"][0]
        for h, f0 in zip(hs, ph):
            d = z - h; g = np.exp(-(d / w) ** 2); da = np.angle(np.exp(1j * (a[None] - f0))); tw = w * (1 + 1.5 * np.exp(-(da / .7) ** 2)); g = np.exp(-(d / tw) ** 2); node = np.maximum(node, g); grow += g * ((.13 if not tall else .05) + (.10 if not tall else .20) * np.exp(-(da / .75) ** 2)) - .05 * np.exp(-((d - 2.6 * w) / (1.6 * w)) ** 2)
            e = np.sqrt((da * rr / (w * (1.7 if not tall else 3.4))) ** 2 + ((d - .2 * w) / (w * (1.25 if not tall else 2.6))) ** 2); scar = np.maximum(scar, ss(1.05, .75, e)); grow -= .10 * ss(1.0, .7, e)
        foot = np.exp(-s0 / (.028 if not tall else .22))[:, None]; grow += foot * (1.1 + .55 * np.cos(p["toes"] * a[None] + p["seed"])); grow += .03 * around(a, z / rr * .25, p["seed"]) + .10 * around(a, z / rr * .25, p["seed"] + 5) * foot
    B = np.cross(t, f); c0 = c - np.outer((s0 < Ls * .02) * (.02 if not tall else .1), [0, 0, 1])
    m = tube(c0, r[:, None] * grow, nu, mat=3, caps=(False, True), frame=(t, f, B), a=dict(up=s0 / L, side=node, vein=scar, whole=crest)); return m, (s, C, T, F, S)

def leaf(p, o, q, sp):
    s, C, T, F, S = sp; H, Ls = p["H"], p["stalk"]; near = q["name"] == "near"; v = np.linspace(0, 1, q["nv"]) if near else np.array([0, .12, .26, .40, .54, .68, .81, .92, 1.0]); a, hv, av = columns(p, q["fill"] if near else 0); parts = []
    if not near and o < .9: a = np.array([0, .22, .44, .64, .82, 1.0]); hv = 0 * a
    if near and p["tall"]: v = np.linspace(0, 1, int(q["nv"] * 1.35))
    for sd in (0, 1):
        Q, e, m = flat(p, sd, a, v); x, y = Q[..., 0], Q[..., 1]; X, N, fl = rolled(p, sd, o, x, y); W = p["W"][sd]; A = np.repeat(a[None], len(v), 0); V = np.repeat(v[:, None], len(a), 1); sg = 1 - 2 * sd; seed = p["seed"] * 3 + sd; keep = np.full(x.shape, 1.0); bend = np.zeros_like(x); wid = np.linalg.norm(e - np.stack([0 * m, m], -1), axis=1)[:, None]
        cut = np.full(x.shape, 9.0)
        for (bs, v0, r) in p["bites"]:
            if bs != sd: continue
            c = np.array([np.interp(v0, v, e[:, 0]), np.interp(v0, v, e[:, 1])]); d = Q - c; an = np.arctan2(d[..., 1], d[..., 0]); cut = np.minimum(cut, np.hypot(d[..., 0], d[..., 1]) - r * (1 + .16 * n1(an * 2.2 + v0 * 31, seed, 2)))
        for (bs, a0, v0, rx, ry) in p["holes"]:
            if bs != sd: continue
            c = np.array([np.interp(a0, a, np.array([np.interp(v0, v, Q[:, i, 0]) for i in range(len(a))])), np.interp(a0, a, np.array([np.interp(v0, v, Q[:, i, 1]) for i in range(len(a))]))]); d = Q - c; an = np.arctan2(d[..., 1], d[..., 0]); cut = np.minimum(cut, (np.hypot(d[..., 0] / rx, d[..., 1] / ry) - 1 - .22 * n1(an * 1.9 + v0 * 17, seed + 3, 2)) * min(rx, ry))
        for (bs, v0, v1, a1, amp, w) in p["tears"]:      # from the edge at row v0 down to column a1 at row v1; the outer strip bends by amp metres
            if bs != sd: continue
            t = np.clip((V - v1) / (v0 - v1), 0, 1); path = a1 + (1 - a1) * t ** 1.7 + .012 * n1(V * 40, seed + 7, 2) * np.minimum(t * 5, 1); side = (A - path) * wid; inside = (V > v1) & (V < v0 + .02); cut = np.where(inside, np.minimum(cut, np.abs(side) - w * t ** .7), cut); bend += np.where((V > v1) & (side > 0), amp * t ** 1.5 * ss(-.002, .012 * H, side) * (V < v0 + .01), 0)
        for _, lo, hi, a1 in (x for x in eats(p) if x[0] == sd):
            j = ss(lo - .05, lo + .05, V) * ss(hi + .05, hi - .05, V); lim = lerp(1.3, a1 + .10 * n1(V * 14, seed + 11, 3) + .05 * n1(V * 47, seed + 12, 2), j); lim = lim + sum(np.where(np.abs(A - q0) * wid < .0035 * H, (.04 + .22 * np.abs(n1(V * 9 + q0 * 50, seed + 13))) * j, 0) for q0 in av); cut = np.minimum(cut, (lim - A) * wid)
        keep = cut; fr = np.clip(fl, 0, 1); near_cut = np.exp(-np.maximum(cut, 0) / (.022 * H)); yy = y / H
        h = p["ruffle"] * A ** 2 * fr * (n1(yy * 4.2 + sd * 5.3, seed + 20, 2) + .5 * n1(yy * 11, seed + 21)) * (.25 + .75 * o) + p["sag"] * H * -(np.clip(-yy, 0, 1) * 6) ** 2 * fr * o + .010 * H * fbm(np.stack([x / H * 4, yy * 4, 0 * x + seed], -1), 3, 3) * (.3 + .7 * fr) * (.4 + .6 * o) + bend * fr + near_cut * .010 * H * n1(yy * 19 + A * 3, seed + 23) * fr
        if near:
            i = np.searchsorted(av, a); lo = np.concatenate([[0], av])[np.clip(i, 0, len(av))]; hi = np.concatenate([av, [1]])[np.clip(i, 0, len(av))]; f = np.clip((a - lo) / np.maximum(hi - lo, 1e-6), 0, 1); h = h + p["pillow"] * (1 - np.abs(2 * f - 1) ** 1.35)[None] * np.minimum(1, wid / (.5 * max(p["W"]))) - .3 * p["vein"] * hv[None] * (1 - .8 * V ** 1.4)
        off = stalk_radius(p, Ls + np.clip(y, 0, H)) * .72 + p["th"][0] * .5; yc = Ls + np.maximum(y, 0); c = along(yc.ravel(), s, C).reshape(x.shape + (3,)); tt, ff, sss = (along(yc.ravel(), s, Z).reshape(x.shape + (3,)) for Z in (T, F, S)); c = c + tt * np.minimum(y, 0)[..., None]
        pos = c + sss * (sg * X)[..., None] + ff * (N + off)[..., None]; parts.append(dict(pos=pos, h=h, x=x * sg, y=y, A=A, V=V, keep=keep, fl=fr, hv=np.repeat(hv[None], len(v), 0) * (1 - .8 * V ** 1.4), cut=np.clip(cut / (.05 * H), 0, 1)))
    R, L = parts; J = lambda k: np.concatenate([R[k][:, ::-1], L[k][:, 1:]], 1); pos = J("pos"); N = normals(pos); pos = pos + N * J("h")[..., None]; A, V = J("A"), J("V"); th = lerp(p["th"][0], p["th"][1], A ** .7); at = dict(vein=J("hv"), side=A, up=np.clip(J("y") / H, -.2, 1), whole=J("cut")); ref = np.stack([J("x"), 0 * A, J("y")], -1)
    uv = (.5 + J("x") / (2.4 * max(p["W"])), .12 + J("y") / H * .86)
    return sheet(pos, th, J("keep"), at, mats=(0, 1, 2), back=(p["vein"] * 1.3 * J("hv") + .0006) if near else None, uv=uv, solid=q["thick"], ref=ref)

def husks(p, o, sp, res=1.0):
    """Papery remains of older leaves round the foot, and root toes that grip the stones."""
    r = np.random.default_rng(p["seed"] + 90); out = []; k = 1.0 if not p["tall"] else 9.0; R0 = p["r"][0] * 1.7; s, C = sp[0], sp[1]
    for i in range(p["husks"]):
        h, wd, a0, fl = r.uniform(.030, .125) * k * (1 if not p["tall"] else .6), r.uniform(.8, 2.1), i * 2.4 + r.uniform(-.9, .9), r.uniform(.10, 1.0); u, v = np.meshgrid(np.linspace(-.5, .5, int(29 * res)), np.linspace(0, 1, int(18 * res))); an = a0 + u * wd * (1 - .25 * v) + .10 * n1(v * 3 + i, i + 60) * v; rad = R0 * (1.02 + .16 * i) + h * (fl * v ** 1.9 * (1 + .5 * n1(u * 3 + i, i + 9)) + .035 * n1(u * 8 + i * 9, i, 2) * v ** .5); c = along((v * h).ravel(), s, C).reshape(v.shape + (3,))
        P = c + np.stack([np.cos(an) * rad, np.sin(an) * rad, -.004 * k - .25 * fl * h * v ** 3], -1); split = np.maximum(0, np.abs(n1(u * 6.5 + i * 3 + p["seed"], 7 + i)) - .12) ** .8; keep = h * (1 - v - .06 - .42 * (2 * np.abs(u)) ** 1.6 - .95 * split - .16 * np.abs(n1(u * 24 + i, 70 + i)) - .35 * np.maximum(0, n1(u * 2.2 + i + p["seed"] * .7, 71))); out.append(sheet(P[:, ::-1], .0009 * k ** .6, np.minimum(keep, 1), dict(up=v, side=np.abs(2 * u)), mats=(4, 4, 4), ref=np.stack([u, 0 * u, v], -1)))
    for i in range(p["toes"]):
        a0 = i * 2 * np.pi / p["toes"] + r.uniform(-.35, .35) - p["seed"] / p["toes"]; L = r.uniform(.045, .095) * k * .75; t = np.linspace(0, 1, int(12 * res) + 1); d = np.array([np.cos(a0), np.sin(a0), 0]); w = np.array([-d[1], d[0], 0]); C2 = d * (R0 * .5 + L * t)[:, None] + w * (.18 * L * np.sin(t * 4 + i) * t)[:, None] + np.array([0, 0, 1]) * (.016 * k * (1 - t) ** 1.5 - .010 * k * t ** 2)[:, None]; out.append(tube(C2, p["r"][0] * lerp(.75, .28, t) * (1 + .15 * n1(t * 7, i + p["seed"], 2)), int(4 + 5 * res), up=(0, 0, 1), mat=3, a=dict(up=0 * t, whole=.5 + 0 * t)))
    return out

LITTLE = dict(name="near", nv=44, fill=1, nu=12, rows=1.0, thick=True, husk=0)
TINY = dict(name="near", nv=20, fill=-1, nu=6, rows=.3, thick=True, husk=0)
def crease(m, z0, ang, az, w):
    """Break something that stands along z: everything above z0 swings by ang (degrees) about a level axis at az, with a squashed fold of length w."""
    c, s = np.cos(np.radians(az)), np.sin(np.radians(az)); n = np.array([c, s, 0]); d = m.v @ n; t = ss(z0 - w, z0 + w, m.v[:, 2]); a = np.radians(ang) * t; z = m.v[:, 2] - z0; f = d * (1 - .55 * np.exp(-(z / w) ** 2)); low = np.minimum(z, 0); hi = np.maximum(z, 0); zz = low + hi * np.cos(a) - f * np.sin(a); dd = f * np.cos(a) + hi * np.sin(a); m.v = m.v + np.outer(dd - d, n); m.v[:, 2] = z0 + zz; return m
def bent(m, p, sp):
    """Folds that the wind or a giant left in the whole plant. Each: place along the leaf (0 its foot .. 1 its tip, below 0 on the stalk), degrees, direction (90 = forwards)."""
    s, C = sp[0], sp[1]
    for h, ang, az in p["fold"]: c = along(np.array([p["stalk"] + h * p["H"]]), s, C)[0]; m.v = m.v - [c[0], c[1], 0]; m = crease(m, c[2], ang, az, (.055 if h > 0 else .05) * p["H"]); m.v = m.v + [c[0], c[1], 0]
    return m
def dead_leaf(p, k, o, seed, small=False):
    """A dry, shut, tattered leaf of an earlier season: base at the origin, tip up +z, front +Y. Material 5 with its own mast."""
    r = np.random.default_rng(seed); q = dict(p, seed=seed, H=p["H"] * k, W=tuple(w * k * r.uniform(.8, 1) for w in p["W"]), tilt=0, nod=r.uniform(-25, 25), twist=r.uniform(-35, 35), side=r.uniform(-8, 8), lean=(0, 0), ruffle=p["ruffle"] * 1.6, skew=.5, dead=(), eaten=(int(r.integers(2)), r.uniform(.1, .4), r.uniform(.7, .95), r.uniform(.45, .8)), bites=(), tears=(), holes=((int(r.integers(2)), .5, r.uniform(.3, .6), .03 * p["H"], .05 * p["H"]),), rin=p["rin"] * r.uniform(1.3, 2.6), gap=p["gap"] * r.uniform(1.2, 2), stalk=.06 * p["H"])
    lv = dict(TINY if small else LITTLE); st, sp = stalk(q, o, lv); m = join([leaf(q, o, lv, sp), st]); keep = m.v[m.t][..., 2].max(1) > q["stalk"] * .25; m.t, m.uv, m.mat = m.t[keep], m.uv[keep], np.full(int(keep.sum()), 5); m.v = m.v - [0, 0, q["stalk"] * .5]; m = m.drop(); H = q["H"]; m.v[:, :2] *= lerp(.22, 1, ss(-.02 * H, .30 * H, m.v[:, 2]))[:, None]; w = .030 * H * ss(0, .25 * H, m.v[:, 2]); X = m.v / (.16 * H) + seed; m.v = m.v + np.stack([fbm(X, 5, 3), fbm(X + 31, 6, 3), .4 * fbm(X + 57, 7, 2)], -1) * w[:, None] + unit(m.v * [1, 1, 0] + 1e-9) * (w * .55 * (1 - 2 * np.abs(noise(X * [2.6, 2.6, .8], 8))))[:, None]; return m

def dead(p, sp, small=False):
    """Old leaves that still hang on. Each: height on the stalk, direction, size, opening, and maybe where it is broken (part of its length) and by how much (degrees)."""
    out = []; s, C = sp[0], sp[1]
    for i, (h, az, k, o, *brk) in enumerate(p["dead"]):
        m = dead_leaf(p, k, o, p["seed"] * 31 + i, small); at = along(np.array([h * p["stalk"]]), s, C)[0]; L = p["H"] * k; az = np.radians(az)
        if not p["tall"]: down = np.arccos(np.clip(-(at[2] - .035) / L, -1, 1))          # the tip rests on the ground
        else: down = np.radians(180 - 9 - 7 * ((i * 37) % 3))
        z = np.array([np.sin(down) * np.cos(az), np.sin(down) * np.sin(az), np.cos(down)]); x = unit(np.cross(z, [0, 0, 1])); y = np.cross(z, x); R = np.stack([x, y, z], 1) @ rot((0, 0, 1), i * 2.1 + p["seed"])
        if brk: L = p["H"] * k; m = crease(m, brk[0] * L, brk[1], 90 - np.degrees(i * 2.1 + p["seed"]) , .045 * L)
        out.append(m.at(R, at + np.array([np.cos(az), np.sin(az), 0]) * p["r"][1] * 1.1))
    return out

def far(p, o):
    """Under 12 triangles: a five-triangle leaf (or a three-sided scroll) and a flat stalk."""
    sp = spine(p, o, 60); s, C, T, F, S = sp; H, Ls = p["H"], p["stalk"]; k = p["r"][0] * 1.2; W = np.mean(p["W"]); out = []; V = [C[0] - S[0] * k, C[0] + S[0] * k, along(np.array([Ls]), s, C)[0] + S[0] * k * .8, along(np.array([Ls]), s, C)[0] - S[0] * k * .8]; out.append(M(V, [[0, 2, 1], [0, 3, 2]], mat=3))
    if o > .62:
        rows = [(-.09, .55), (.20, 1.0), (.58, .66)]; f = lerp(.62, 1.0, o); V = []
        for y, w in rows: c = along(np.array([Ls + max(y, 0) * H]), s, C)[0] + T[-1] * min(y, 0) * H; V += [c + S[-1] * w * W * f * .95, c - S[-1] * w * W * f * .95]
        V.append(along(np.array([Ls + H]), s, C)[0]); out.append(M(V, [[0, 1, 3], [0, 3, 2], [2, 3, 5], [2, 5, 4], [4, 5, 6]], mat=0, a=dict(up=np.array([0, 0, .2, .2, .58, .58, 1]), side=np.full(7, .5), whole=np.ones(7))))
    else:
        V = []; w0 = lerp(.045, .07, o) * H + o * W * .72
        for y, w in ((-.09, .75), (.40, 1.0), (1.0, .10)): c = along(np.array([Ls + max(y, 0) * H]), s, C)[0] + T[-1] * min(y, 0) * H; V += [c + S[-1] * w0 * w, c - S[-1] * w0 * w]
        d = .05 * H; V = np.array(V); V[:, :] += F[-1] * d * .5; out.append(M(V, [[0, 1, 3], [0, 3, 2], [2, 3, 5], [2, 5, 4]], mat=0 if o > .3 else 1, a=dict(up=np.array([0, 0, .4, .4, 1, 1]), side=np.full(6, .5), whole=np.ones(6)))); B = V.copy(); B = np.stack([(V[0] + V[1]) / 2 - F[-1] * d, V[0], V[1], (V[2] + V[3]) / 2 - F[-1] * d, V[2], V[3], V[4]]); out.append(M(B, [[0, 1, 4], [0, 4, 3], [2, 0, 3], [2, 3, 5], [3, 4, 6]], mat=1))
    return join(out)

def sail(p, o=1.0, q=NEAR):
    o = o * p["most"]; dry = lambda m: (m.mat.__setitem__(m.mat < 3, 5), m)[1] if p["dry"] else m
    if q["name"] == "far": return dry(bent(far(p, o), p, spine(p, o, 60)))
    st, sp = stalk(p, o, q); small = q["rows"] < 1; out = [dry(bent(join([leaf(p, o, q, sp), st] + (strips(p, sp, small) if p["strips"] and q["husk"] else [])), p, sp))]
    if q["husk"]: out += husks(p, o, sp, q["husk"]) + dead(p, sp, small) + ([bent(x, p, sp) for x in stubs(p, sp)] if not small or p["tall"] else [])
    for (x, y, turn, k, oo, over) in p["pups"]:           # a young shoot from the same root, still partly rolled
        if q["name"] == "near": out.append(sail(dict(p, dead=(), pups=(), strips=0, eaten=None, bites=(), tears=(), holes=(), husks=2, toes=2, seed=p["seed"] + 400, **over), oo * min(1, .25 + .75 * o), dict(HALF if small else LITTLE, husk=.42)).at(rot((0, 0, 1), np.radians(turn)), (x, y, 0), k))
    return join(out)

# knee-high plants, each with a life of its own. About half still carry an old leaf, every one broken its own way.
_nib = lambda s, v, n, r, d=.03, k=0: tuple((s, v + i * d, r * (1 + .5 * np.sin(i * 2.3 + k))) for i in range(n))
KNEE = [
    P(seed=1, H=.68, W=(.300, .310), stalk=.33, dihedral=(14, 8), bites=_nib(0, .62, 3, .012)),                                                                                  # 0 whole and strong
    P(seed=2, H=.62, W=(.310, .280), stalk=.22, tilt=25, side=9, dihedral=(6, 18), tears=((1, .80, .46, .66, -.055, .010),), bites=_nib(1, .33, 4, .014, .035), dead=((.8, 60, .8, .15, .42, 95),)),    # 1 torn on the left
    P(seed=3, H=.80, W=(.262, .250), lobe=(.10, .13), stalk=.52, side=-4, nod=-9, twist=9, ogee=1.2, holes=((0, .55, .60, .013, .022), (0, .70, .52, .008, .012))),                    # 2 tall and narrow
    P(seed=4, H=.58, W=(.270, .295), stalk=.27, tip=1.6, ruffle=.022, side=-10, dihedral=(20, 4), bites=_nib(0, .30, 5, .016, .045) + ((1, .70, .055), (1, .77, .035), (0, .93, .030)), tears=((0, .66, .40, .72, .040, .008),), husks=5, dead=((.62, 300, .85, .3, .58, 70), (.30, 145, .7, .10))),   # 3 old and chewed
    P(seed=5, H=.55, W=(.300, .305), lobe=(.14, .13), wide=.12, stalk=.10, tilt=30, lean=(-3, -2), nod=-2, ogee=.1),                                                             # 4 low and broad
    P(seed=6, H=.72, W=(.320, .300), stalk=.36, side=13, lean=(9, 6), twist=-10, dihedral=(4, 14), tears=((0, .86, .30, .50, .075, .013),), holes=((1, .6, .45, .010, .017),), dead=((.75, 190, .75, .12, .30, 120),)),   # 5 split nearly to the foot, leaning
    P(seed=7, H=.66, W=(.265, .320), stalk=.40, side=-7, nod=-14, camber=.3, dihedral=(16, 16), bites=((0, .52, .075), (0, .60, .050), (0, .445, .04)) + _nib(1, .60, 3, .010)),  # 6 one big bite
    P(seed=8, H=.42, W=(.180, .190), stalk=.20, wide=.20, tilt=18, nod=4, hem=.34, dihedral=(18, 20), ogee=1.0, r=(.0105, .0082), husks=2, toes=4),                             # 7 young, small, edges still rolled
    P(seed=9, H=.74, W=(.310, .325), lobe=(.13, .10), stalk=.24, tilt=24, side=5, ruffle=.018, tears=((1, .90, .58, .45, .045, .009), (0, .72, .50, .74, -.035, .008)), bites=((1, .20, .030), (1, .24, .022)), husks=4, dead=((.7, 250, .85, .18),)),   # 8 two tears
    P(seed=10, H=.64, W=(.290, .275), stalk=.34, side=6, lean=(-8, -5), eaten=(1, .30, .93, .30), strips=4, bites=_nib(0, .70, 2, .015), husks=4),                                # 9 half gone
    P(seed=11, H=.70, W=(.300, .300), stalk=.37, side=-5, lean=(4, 2), eaten=((0, .02, 1.02, .05), (1, .13, 1.02, .07)), strips=9, husks=5, dead=((.55, 20, .8, .22, .5, 60),)),   # 10 chewed to the stalk
    P(seed=12, H=.50, W=(.235, .220), lobe=(.11, .12), stalk=.045, tilt=38, side=12, lean=(8, 9), nod=3, twist=14, ruffle=.02, bites=((0, .35, .035), (1, .74, .030)), tears=((1, .62, .30, .60, .05, .008),), husks=2),   # 11 stunted, lying back
    P(seed=13, H=.71, W=(.285, .300), stalk=.44, side=-17, lean=(-11, 7), twist=-6, camber=.22, holes=((1, .48, .62, .012, .009),), bites=_nib(1, .45, 2, .02, .05), dead=((.86, 100, .65, .1, .36, 105),)),   # 12 fell once and grew up again
    P(seed=14, H=.69, W=(.295, .285), stalk=.31, side=3, dihedral=(10, 13), bites=((1, .82, .03),), pups=((.15, .05, 24, .62, .55, dict(H=.60, stalk=.24)), (-.12, .07, -33, .42, .10, dict(H=.62, stalk=.20)))),   # 13 with two young shoots
    P(seed=15, H=.72, W=(.300, .285), stalk=.36, side=4, fold=((.47, 146, 97),), bites=_nib(0, .34, 3, .014), husks=4),                                                          # 14 the wind broke it: the upper half hangs in front, silver side out
    P(seed=16, H=.68, W=(.290, .310), stalk=.30, side=-6, lean=(4, 2), fold=((.68, 112, 58),), tears=((1, .52, .22, .60, .05, .010),), bites=_nib(1, .30, 2, .02, .05)),          # 15 the tip folded over
    P(seed=17, H=.66, W=(.285, .300), stalk=.41, side=8, yaw=146, twist=44, ruffle=.022, tears=((0, .84, .44, .58, .06, .010),), holes=((1, .5, .5, .012, .016),)),                # 16 turned right round by the wind
]
def Q(**k): return P(**dict(dict(tall=True, H=3.6, W=(1.48, 1.52), stalk=8.3, r=(.150, .066), rtip=.010, ribs=11, tilt=15, nod=-7, camber=.2, ruffle=.075, hem=.15, rin=.035, rout=.075, gap=.032, th=(.016, .006), vein=.013, pillow=.017, nvein=7, ext=.018, nodes=15, toes=7, husks=4, lean=(2, 1)), **k))
TALL = [
    Q(seed=21, side=1.5, bites=_nib(0, .55, 3, .07) + ((1, .40, .11),), tears=((1, .84, .52, .62, -.24, .035),), dead=((.985, 200, .8, .12),)),
    Q(seed=22, H=3.45, W=(1.40, 1.55), stalk=8.7, side=-3, lean=(4, 2), twist=-7, tears=((0, .88, .34, .55, .34, .05), (0, .62, .42, .80, -.16, .03)), holes=((1, .55, .55, .05, .09),), dead=((.97, 350, .75, .2), (.90, 160, .7, .05))),
    Q(seed=23, H=3.75, W=(1.55, 1.42), stalk=8.0, side=4, lean=(-2, -3), nod=-11, bites=((1, .62, .22), (1, .68, .15), (0, .30, .10)), tears=((0, .92, .60, .5, .22, .035),)),
    Q(seed=24, H=3.2, W=(1.22, 1.28), stalk=9.1, side=-1, lean=(1, 4), hem=.15, tilt=11, bites=_nib(1, .28, 3, .06), dead=((.98, 90, .8, .1),)),
    Q(seed=25, H=3.35, W=(1.46, 1.48), stalk=9.9, side=0, lean=(0, 0), eaten=(0, .15, .97, .10), strips=8, tears=((1, .86, .40, .52, .30, .05),), bites=((1, .33, .16), (1, .66, .30), (1, .74, .24), (1, .58, .20))),
    Q(seed=26, H=3.3, W=(1.34, 1.30), stalk=8.6, side=2, lean=(3, 5), fold=((-1.04, 139, 28),), most=.42, dry=True, tears=((0, .80, .38, .55, .30, .05), (1, .66, .30, .62, .22, .04)), eaten=(1, .55, .95, .45), strips=4),        # 5 stalk broken half way up, the dead leaf on the ground
    Q(seed=27, H=3.5, W=(1.40, 1.46), stalk=8.4, side=-4, lean=(-2, -4), nod=-13, eaten=((0, .02, 1.02, .06), (1, .13, 1.02, .10)), strips=15, dead=((.97, 40, .7, .15),)),                                                      # 6 stripped to the mast by a giant
]
