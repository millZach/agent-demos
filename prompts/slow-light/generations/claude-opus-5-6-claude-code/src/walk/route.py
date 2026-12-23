"""The ground on our way, as changes to the lead's land. land/shape.py imports this file and calls cut(x, y, h, s) for every height it gives out,
so the meshes, stones, plants and feet of everyone else follow it.  Plain numpy, metres.   Pool: shore(), bank().   Gap: LIP, gap().
Nothing here may import shape at the top (shape imports us), only inside functions."""
import math
import numpy as np
import noise as N
fbm = N.fbm2; WATER = -6.5; BASE = -5.95; POOL = (4.0, 35.0); PI2 = 2 * math.pi; FINE = False            # BASE: level floor around the pool. FINE: the mesh builder asks for the smallest shapes too
# Where the two hands rest at the pool: a place on the flat top of each stone (x, y, z). The edge the fingers bend round: inner = x of the side facing the other stone, front = y of the side facing the water
HANDS = dict(left=(2.755, 30.37, -6.385), right=(3.625, 30.37, -6.385)); EDGES = dict(left=dict(inner=2.865, front=30.56), right=dict(inner=3.525, front=30.58))
# The two worn river stones: their outline from above where they are widest
STONES = dict(left=[(2.885, 29.98), (2.915, 30.20), (2.897, 30.42), (2.840, 30.565), (2.70, 30.640), (2.53, 30.655), (2.35, 30.610), (2.20, 30.47), (2.125, 30.27), (2.155, 30.06), (2.29, 29.90), (2.50, 29.82), (2.72, 29.84)],
              right=[(3.515, 30.02), (3.488, 30.22), (3.503, 30.42), (3.562, 30.575), (3.69, 30.655), (3.87, 30.665), (4.05, 30.590), (4.18, 30.43), (4.225, 30.22), (4.17, 30.02), (4.03, 29.90), (3.83, 29.85), (3.64, 29.885)])
NOTCH = (3.17, 30.22, .55, .76)                                            # the place worn by drinkers: middle, half width, half length
def smooth(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def stairs(t, n, k=.92): t = np.clip(t, 0, 1); return t - np.sin(PI2 * n * t) / (PI2 * n) * k           # a slope that comes down in n thin beds
def tip(b, k, i=7.13, j=13.7):
    """Every block leans its own way."""
    return k * (((b[..., 2] * i) % 1 - .5) * (b[..., 4] - b[..., 0]) + ((b[..., 2] * j) % 1 - .5) * (b[..., 5] - b[..., 1]))
def blocks(x, y, L, seed, turn=.4, sx=.85, wob=.0, wl=.6):
    """Voronoi blocks with crooked sides: centre x, y, number, distance to the crack, and the place itself."""
    u, v = (x + wob * fbm(x, y, wl, 3, seed + 500), y + wob * fbm(x + 31, y, wl, 3, seed + 501)) if wob else (x, y); return np.concatenate([N.blocks2(u, v, L, seed, .95, turn, sx), np.stack([u, v], -1)], -1)

# ---------------------------------------------------------------- the pool
def shore(x, y):
    """Metres out from the water's edge, negative over the water. The lead's outline plus the notch."""
    import shape as S
    r = np.hypot(x - POOL[0], y - POOL[1]) - S.pool_r(x, y); wx, wy = .13 * fbm(x, y, .55, 3, 607), .13 * fbm(x + 17, y, .55, 3, 608); u, v = (x + wx - NOTCH[0]) / NOTCH[2], (y + wy - NOTCH[1]) / NOTCH[3]; q = (np.sqrt(u * u + v * v + 1e-9) - 1) * NOTCH[2]; return smin(r, q, .16)
_line = {}
def stone_edge(x, y, side):
    """Metres outside the outline of a hand stone, negative inside."""
    import shape as S
    if side not in _line:
        P = np.array(STONES[side]); a = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]); P = P if a > 0 else P[::-1]; k = 14; P = np.concatenate([P[-2:], P, P[:3]]); q = [.5 * (2 * P[i] + (P[i + 1] - P[i - 1]) * t + (2 * P[i - 1] - 5 * P[i] + 4 * P[i + 1] - P[i + 2]) * t * t + (3 * P[i] - P[i - 1] - 3 * P[i + 1] + P[i + 2]) * t ** 3) for i in range(2, len(P) - 3) for t in np.arange(k) / k]; _line[side] = np.array(q + q[:1])
    q = S.near(x, y, _line[side]); return -q[..., 0] * q[..., 2]
def bedded(x, y, mud):
    """The two stones sit in the clay: on the land side it is pressed up against them, towards the water they stand free."""
    for side, out in (("left", -1), ("right", 1)):
        hx, hy = HANDS[side][:2]; m = np.hypot(x - hx, y - hy) < 1.15
        if not np.any(m): continue
        a, b = x[m], y[m]; e = stone_edge(a, b, side); land = np.maximum(smooth((30.06 - b) / .22), smooth((out * (a - hx) - .28) / .22) * smooth((30.50 - b) / .2)); p = -6.440 - BASE + .016 * fbm(a, b, .22, 4, 634) + .006 * fbm(a, b, .05, 4, 635) - .05 * smooth(e / .12) - .75 * np.clip(e - .07, 0, None) ** 1.15; p = mud[m] * (1 - land) + np.maximum(mud[m], p) * land; mud = mud.copy(); mud[m] = p
    return mud
def between(x, y): """The open water between the two stones and in front of them, where our face shows: 1 there. Nothing may stand in it."""; return smooth((.50 - np.abs(x - 3.19)) / .14) * smooth((y - 29.74) / .16) * smooth((31.7 - y) / .5)
def nearby(x, y, a, b, w): return np.exp(-(((x - a) ** 2 + (y - b) ** 2) / (w * w)) ** 1.5)
WAYS_IN = [(-.75, 35.35), (6.1, 39.45), (8.5, 37.3), (-.6, 32.9), (1.7, 39.2)]                                    # where the other trails reach the water
def back(x, y):
    """How far from the water the clay has broken away: from a bank right at the edge to a shelf over a metre wide."""
    a = np.arctan2(y - POOL[1], x - POOL[0]); c, s = 3 * np.cos(a), 3 * np.sin(a); b = .66 + .85 * fbm(c + 11, s, 2.4, 3, 611) + .38 * fbm(c, s + 30, .8, 3, 612); w = nearby(x, y, 3.0, 29.7, 1.0); return np.clip(b, .16, 1.7) * (1 - w) + .15 * w
def ramp(x, y): return np.max([nearby(x, y, a, b, 1.15) for a, b in WAYS_IN], 0)
PR = np.array([(-6, -9.9), (-3.4, -9.6), (-2.2, -9.0), (-1.35, -8.2), (-.80, -7.55), (-.42, -7.02), (-.18, -6.70), (0, -6.52), (.12, -6.455), (.35, -6.395), (.9, -6.34), (1.7, -6.30), (4, -6.30)])
def rock(x, y, r, fine=True):
    """The black rock: jointed blocks that step down into the water. Height, how close a crack is (1 in it), block number."""
    c = blocks(x, y, .74, 621, .35, .72, .10, .8); c2 = blocks(x, y, .27, 622, .9, .8, .035, .25); rc = shore(c[..., 0], c[..., 1]); z = np.interp(.72 * rc + .28 * r, PR[:, 0], PR[:, 1]) + .11 * (c[..., 2] - .5) + tip(c, .20); rag = 1 + .8 * fbm(x, y, .13, 4, 623)
    e, e2 = stairs(c[..., 3] / (.075 * rag), 3), stairs(c2[..., 3] / (.028 * rag), 2); gone = (c2[..., 2] > .82) * (c[..., 3] < .20); z = z - .11 * (1 - e) - .030 * (1 - e2) + .026 * (c2[..., 2] - .5) + tip(c2, .13) - .035 * gone; crack = np.maximum(np.exp(-(c[..., 3] / .016) ** 2), .8 * np.exp(-(c2[..., 3] / .008) ** 2))
    if fine: c3, c4 = blocks(x, y, .10, 624, .2, .8, .012, .1), blocks(x, y, .040, 625, .7, .7); z = z + .010 * (c3[..., 2] - .5) + tip(c3, .26) - .007 * np.exp(-(c3[..., 3] / .005) ** 2) + tip(c4, .30) + .003 * (c4[..., 2] - .5) + .008 * fbm(x, y, .30, 5, 626, .55) + .0022 * fbm(x, y, .035, 4, 627, .6)
    return z, crack, c[..., 2]
WHOLE = True; _shut = []
def closed(x, y):
    """Places where a single block of the clay lid was missing in the middle of a plate: a black pit with straight sides. They stay whole. walk/_pits.py finds them and writes their outlines (all of them bulge outwards) into closed.json."""
    if not _shut:
        import json, pathlib
        f = pathlib.Path(__file__).with_name("closed.json"); _shut.append([])
        for P in json.loads(f.read_text()) if f.exists() else []:
            P = np.array(P); e = np.roll(P, -1, 0) - P; a = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]); n = np.stack([e[:, 1], -e[:, 0]], -1) * np.sign(a); _shut[0].append((P.mean(0), np.ptp(P, 0).max(), n, (n * P).sum(1)))
    m = np.zeros(np.shape(x), bool)
    for c, r, n, d in _shut[0]:
        q = (np.abs(x - c[0]) < r) & (np.abs(y - c[1]) < r)
        if np.any(q): m[q] |= np.all(np.stack([np.asarray(x)[q], np.asarray(y)[q]], -1) @ n.T < d, -1)
    return m
# Where our two feet stand at the pool, a flat block of black rock under each: joint of the sole (x, y as in path.foot), direction of the toes (degrees to the right of straight ahead), height of the top. BLOCKS: their outlines around that joint in cm, x to the outside of the foot, y ahead; 3 cm or more wider than the sole everywhere (walk/_soles.py)
STANDS = dict(right=(3.340, 29.474, 3.5, -6.460), left=(3.040, 29.430, 3.5, -6.460))
BLOCKS = dict(right=[(18, 8), (9, 30), (-7, 29.5), (-17, 10), (-9, -10), (7, -12)], left=[(17.5, 10.5), (7, 30.5), (-9, 28), (-16.5, 7), (-6, -11.5), (10, -10)])
LEGS = (3.04, 3.66, 28.98, 29.50)          # x, x, y, y: no clay plate here. A leftover one stood where the right lower leg is, and a thin post beside it; what lies under them stays below 9 cm over the water in front, 19 behind
def stands(x, y, rough=True):
    """Metres inside the outline of the block under a foot (negative outside), its height there, and 1 in the joint between the two."""
    E, Z = [], []
    for side, (cx, cy, turn, z) in STANDS.items():
        a = math.radians(turn); g = 1 if side == "right" else -1; q = np.array(BLOCKS[side], float) * .01; q[:, 0] *= g; q = np.stack([cx + q[:, 0] * math.cos(a) + q[:, 1] * math.sin(a), cy - q[:, 0] * math.sin(a) + q[:, 1] * math.cos(a)], -1); d = np.roll(q, -1, 0) - q; n = np.stack([d[:, 1], -d[:, 0]], -1) * g * -1 / np.hypot(*d.T)[:, None]; n = n * np.sign(((q - q.mean(0)) * n).sum(1).mean()); E.append(np.min([(q[i, 0] - x) * n[i, 0] + (q[i, 1] - y) * n[i, 1] for i in range(len(q))], 0)); Z.append(z)
    E = np.array(E); e = E.max(0); z = np.array(Z)[E.argmax(0)]; seam = np.exp(-((E[0] - E[1]) / .010) ** 2) * (E.min(0) > -.02)
    if rough: m = e > -.20; a, b = np.asarray(x)[m], np.asarray(y)[m]; e = e.copy(); e[m] += .006 * fbm(a, b, .11, 4, 671, .5) + .004 * np.abs(fbm(a, b, .035, 3, 672)) - .002; z = z + 0.0 * e; z[m] += .0012 + .0014 * fbm(a, b, .10, 4, 673, .5) + .0007 * fbm(a, b, .02, 3, 674) - .0035 * np.clip(fbm(a, b, .07, 4, 675, .55) - .22, 0, .3) / .1 * (e[m] < .035); c = blocks(a, b, .052, 676, .5, .8, .006, .05); z[m] += .0018 * (c[..., 2] - .5) + tip(c, .045) - .0014 * np.exp(-(c[..., 3] / .0035) ** 2)          # broken, not worn: faint flat facets
    return e, z, seam
def bank(x, y, fine=True):
    """The rim of the pool: clay plates that crack, sink, lean and fall towards the water, a skirt of mud, black rock below. fine adds what only the close mesh can show.
    Returns the drop below the level floor and what each point is made of."""
    r = shore(x, y); rk, rcr, rid = rock(x, y, r, fine); rp = ramp(x, y); bt = between(x, y); rk = rk - np.maximum(rk - (WATER - .34), 0) * bt; under = np.zeros(np.shape(x), bool)
    legs = under.copy()
    if WHOLE and STANDS and np.any((np.abs(x - 3.2) < .7) & (np.abs(y - 29.5) < .7)): legs = (x > LEGS[0]) & (x < LEGS[1]) & (y > LEGS[2]) & (y < LEGS[3]); roof = WATER + .09 + .10 * smooth((29.38 - y) / .24); rk = np.where(legs & (x < 3.48), np.minimum(rk, roof + .012 * fbm(x, y, .10, 3, 677)), rk); e, z, seam = stands(x, y); under = e > -.012; rk = np.where(e > 0, z - .010 * np.clip(1 - e / .014, 0, 1) ** 2 - .022 * seam, np.where(e > -.06, np.maximum(rk, z - .010 - .34 * stairs(-e / .030, 3)), rk)); rcr = np.where(e > 0, seam, rcr); rk = np.where((e < 0) & (e > -.010), np.minimum(rk, z - .012), rk)          # the foot of a slab ends 6 cm beside it: without that its lowest step went on as a floor 31 cm under the whole pool (still so in the meshes of 22 December, 19:36; it cannot be seen)
    B = blocks(x + .07 * fbm(x, y, .30, 3, 613), y + .07 * fbm(x + 9, y, .30, 3, 614), .92, 615, .5, .8, .22, 1.1); M = blocks(x, y, .34, 616, .2, .85, .07, .30); far = lambda b, j, k: shore(b[..., 0], b[..., 1]) - back(b[..., 0], b[..., 1]) + j + k * (b[..., 2] - .5)
    K = blocks(x, y, .155, 619, .6, .85, .03, .2); dB, dM, dK = far(B, .10, .80), far(M, .10, .52), far(K, .09, .34); d = r - back(x, y); bitten = (dK < 0) | ((M[..., 2] * 7.7 % 1 < .24) & (dM < .20)) | ((K[..., 2] < .30) & (dK < .12)); alive = (dB > 0) & (dM > 0) & ~bitten; loose = np.exp(-np.clip(dB, 0, 9) / .42); rag = 1 + .4 * fbm(x, y, .25, 2, 617)
    sag = .05 * np.exp(-np.clip(r, 0, 9) / 1.3); top = -.02 - sag - (.03 + .17 * (B[..., 2] * 3.7 % 1)) * loose - .035 * np.exp(-np.clip(dM, 0, 9) / .10) * (M[..., 2] * 5.1 % 1) - loose * .10 * np.clip(-(r - shore(B[..., 0], B[..., 1])), -.4, .4) + tip(B, .10) * loose + tip(M, .07) * np.exp(-np.clip(dM, 0, 9) / .25)
    wB, wM = .010 + .015 * loose, .005 + .013 * np.exp(-np.clip(dM, 0, 9) / .22); deepB, deepM = .035 + .36 * loose, .012 + .34 * np.exp(-np.clip(dM, 0, 9) / .16); cB, cM = 1 - stairs(B[..., 3] / (wB * rag), 5, .8), 1 - stairs(M[..., 3] / (wM * rag), 4, .8); fade = 1 - smooth((r - 2.6) / .8); cl = top - np.maximum(deepB * cB, deepM * cM) * fade
    cl = cl * (1 - rp) + rp * (-.02 - .50 * smooth((1.5 - r) / 1.7) + .03 * fbm(x, y, .5, 4, 618)); alive = (alive | (rp > .5) | (closed(x, y) if WHOLE else False)) & ~under & ~legs                                                        # other ways in: trodden ramps
    mud = WATER - BASE - .035 + .25 * smooth((r + .05) / 1.15) ** 1.1 + .075 * fbm(x, y, .75, 4, 631) + .014 * fbm(x, y, .16, 4, 632) - .22 * smooth((-r - .02) / .3) - 3.2 * smooth((-r - .30) / 1.5)
    mud = bedded(x, y, mud); mud = mud - np.maximum(mud - (WATER - BASE - .035 - .30 * smooth((y - 29.72) / .50)), 0) * bt
    C = blocks(x, y, .20, 633, .7, .9, .03, .2); lump = (C[..., 2] < .42 * np.exp(-np.clip(-d - .05, 0, 9) / .38)) & (d < .06); ch = (.045 + .10 * (C[..., 2] * 9.1 % 1)) * smooth(C[..., 3] / .035) ** .6 + tip(C, .5) * lump; mud2 = mud + np.where(lump, np.maximum(ch, 0), 0) * smooth(r / .10 + .6) * (1 - bt)            # clods fallen from the bank
    mud2 = np.where(under, np.minimum(mud2, rk - BASE - .02), mud2); low = np.maximum(rk - BASE, mud2); z = np.where(alive, np.maximum(cl, low), low); what = dict(r=r, d=d, rock=(rk - BASE >= mud2 - .004) & (z <= low + 1e-6), clod=lump & (z <= low + 1e-6) & (rk - BASE < mud2), clay=alive & (cl > low), mud=(z <= low + 1e-6) & (rk - BASE < mud2 - .004), crack=np.where(alive & (cl > low), np.clip(np.maximum(cB * loose, cM * np.exp(-np.clip(dM, 0, 9) / .3)), 0, 1), rcr), ramp=rp, rid=rid, over=z - low); return z, what
def lead_rim(x, y):
    """What land/shape.py cut into the floor for its own first version of the rim (to take it out again)."""
    import shape as S
    pd = np.hypot(x - 4, y - 35); r = pd - S.pool_r(x, y); cl = N.blocks2(x, y, .85, 182, .95, .3); c3 = N.blocks2(x, y, .32, 183, .95, .8); rr = r + .34 * (cl[..., 2] - .5) + .13 * (c3[..., 2] - .5); drop = .13 * smooth((1.9 + .7 * fbm(x, y, 5., 3, 184) - rr) / .10) + .17 * smooth((.85 - rr) / .09) + .16 * smooth((.30 - rr) / .08) + .50 * smooth((.02 - rr) / .10) + .5 * smooth(-(r + .5) / 2.8); crackd = .035 * np.exp(-(cl[..., 3] / .02) ** 2) * smooth((2.4 - r) / .6); tilt = .10 * (cl[..., 2] - .5) * smooth((1.8 - rr) / .3); return np.where(r < 3.2, -drop - crackd + tilt, 0)
TRAIL = True; _tr = {}
def worn(x, y, lead):
    """The trail from the gap to the pool as feet make it: a main path and one or two others that wander, join and part, in a wider patchy strip. lead: the lead's own even band, which it becomes again at the pool."""
    import shape as S
    if not _tr: T = S.TRAILS[0]; o = np.argsort(T[:, 1]); _tr.update(x=T[o, 0], y=T[o, 1])
    x, y, lead = np.asarray(x, float), np.asarray(y, float), np.asarray(lead, float); L = x - np.interp(y, _tr["y"], _tr["x"]); m = (y > 7.5) & (y < 27.4) & (np.abs(L) < 3.4)
    if not np.any(m): return lead
    X, Y, L, z = x[m], y[m], L[m], 0 * L[m]; one = lambda k, a: fbm(z + 11.3 * k, Y, a, 3, 940 + k); u = L + .24 * fbm(X, Y, 1.2, 4, 951) + .06 * fbm(X, Y, .26, 3, 952); c1 = 1.5 * one(1, 6.0); c2 = c1 + .60 + 1.7 * one(4, 5.0); c3 = c1 - .80 + 1.9 * one(7, 6.5)
    path_ = lambda c, w, a: a.clip(0, 1) * smooth((w + .17 - np.abs(u - c)) / .32); t = np.maximum(path_(c1, .23 + .24 * one(2, 2.2), .85 + .6 * one(3, 3.0)), np.maximum(path_(c2, .15 + .22 * one(5, 1.9), .85 * smooth((one(6, 4.5) + .12) / .25)), path_(c3, .13 + .22 * one(8, 2.3), .75 * smooth((one(9, 5.0) + .04) / .22))))
    t = np.maximum(t, .46 * smooth((1.0 + 1.5 * one(10, 3.2) - np.abs(u - .5 * c1)) / .85) * smooth(.55 + 1.3 * fbm(X, Y, 1.5, 4, 953))); k = smooth((Y - 26.0) / 1.2); o = lead.copy(); o[m] = t * (1 - k) + lead[m] * k; return o
GAP = True; _gap = {}
def gap(x, y, h):
    """Heights in the gap in the ledge, blocks and all (made by walk/gap.py). GAP = False: the ledge as it was."""
    if not _gap:
        import pathlib
        f = pathlib.Path(__file__).resolve().parent.parent / "tex" / "walk_gap_h.npz"; _gap.update({k: v for k, v in np.load(f).items()} if f.exists() else {"h": None})
    if _gap["h"] is None: return h
    H, own, (x0, y0, dx) = _gap["h"], _gap["own"], _gap["at"]; i, j = (x - x0) / dx, (y - y0) / dx; m = (i > 1) & (j > 1) & (i < H.shape[1] - 2) & (j < H.shape[0] - 2)
    if not np.any(m): return h
    a, b = i[m], j[m]; ia, jb = a.astype(int), b.astype(int); u, v = a - ia, b - jb; z = (H[jb, ia] * (1 - u) + H[jb, ia + 1] * u) * (1 - v) + (H[jb + 1, ia] * (1 - u) + H[jb + 1, ia + 1] * u) * v; h = h.copy(); h[m] = np.where(own[jb, ia] & (z > -8), z, h[m]); return h
def cut(x, y, h, s):
    """Called by land/shape.py for every height."""
    x, y, h = np.asarray(x, float), np.asarray(y, float), np.asarray(h, float); m = (np.hypot(x - 4, y - 35) < 10.4) & (np.asarray(s) < -1)
    if np.any(m): h = h.copy(); a, b = x[m], y[m]; z, w = bank(a, b, FINE); k = smooth((3.4 - w["r"]) / .8); h[m] = h[m] - lead_rim(a, b) + z * k
    if TRAIL:
        m = (y > 7.5) & (y < 27.4) & (np.abs(x - 1.9) < 5) & (np.asarray(s) < -1)
        if np.any(m): import shape as S; a, b = x[m], y[m]; t = S.trail(a, b); h = h.copy(); h[m] -= (worn(a, b, t) * (.55 + .45 * smooth((b - 26) / 1.2)) - t) * (.07 + .035 * np.abs(fbm(a, b, .55, 3, 188)))          # narrow paths are trodden half as deep as the lead's band
    return gap(x, y, h) if GAP else h
