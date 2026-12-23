"""The rim of the pool in the round: clay plates with hard and soft beds and undercuts, fallen pieces, black rock below. System Python, through walk/build.py. Writes tex/walk_pool.npz."""
import math, time
import numpy as np, cv2
from scipy.spatial import cKDTree
import carve as C, skins as K, route as R
from skins import S, M, N, fbm, fbm3, smooth, mix, BONE, WET, BLACK, MUD
NEAR = (.55, 6.25, 28.45, 32.05); OUT = 7.80                                    # the finely made part (x, y), and how far out from the middle the rest goes
# how far the soft beds are eaten back, by depth below the top of the plate
BEDS = np.array([(0, 0), (.040, 0), (.056, .040), (.100, .052), (.140, .036), (.156, .006), (.225, .000), (.243, .036), (.300, .050), (.365, .042), (.385, .010), (.430, .008), (.455, .040), (.9, .05)])
def maps(X, Y):
    """Everything per place: height, what it is made of, colour of the open ground."""
    R.FINE = True; h, d = S.height(X, Y, True, loose=False); _, w = R.bank(X, Y, True); P = np.stack([X, Y, h], -1); up = np.zeros_like(P); up[..., 2] = 1; c, fr, wet = M.dress(P, up, d); rb, _ = M.rubble(X, Y, d); r = np.hypot(X - 4, Y - 35) - S.pool_r(X, Y); c = mix(c, BONE * .92, smooth((3.6 - np.abs(r)) / .6) * (d["ledge"] < 0)); h = h - sunk(X, Y) * (R.stands(X, Y, False)[0] < -.015 if R.WHOLE and R.STANDS else 1)
    for side in R.HANDS: e = R.stone_edge(X, Y, side); h = np.where(e < -.012, np.minimum(h, R.HANDS[side][2] - .085), h)                                   # nothing of the bank comes up through a hand stone
    return dict(h=h, col=c, frost=fr, wetland=wet, rubble=rb, r=w["r"], rock=w["rock"] * 1.0, clay=w["clay"] * 1.0, crack=w["crack"], over=w["over"], rid=w["rid"], ramp=w["ramp"])
_sunk = {}
def sunk(x, y, again=False):
    """How far each place must go down so that no rock stands alone in the water: whatever is not joined to the bank goes under."""
    f = K.ROOT / "out" / "walk" / "sunk.npz"
    if not f.exists() or (again and time.time() - f.stat().st_mtime > 100):
        dx = .008; X, Y = np.meshgrid(np.arange(4 - 7.9, 4 + 7.9, dx), np.arange(35 - 7.9, 35 + 7.9, dx)); R.FINE = True; h = S.height(X, Y, loose=False); m = (h > R.WATER - .012).astype("u1"); n, L, st, mid = cv2.connectedComponentsWithStats(m, connectivity=4); big = st[:, 4] * dx * dx > 1.0; big[0] = True; bad = ~big[L]; a = np.where(bad, h - (R.WATER - .060), 0).astype("f4"); q = int(.05 / dx) * 2 + 1; a = cv2.GaussianBlur(cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (q, q))), (0, 0), .018 / dx); free = cv2.GaussianBlur((m * big[L]).astype("f4"), (0, 0), .010 / dx); a = np.maximum(a, np.where(bad, h - (R.WATER - .045), 0)) * np.clip(1 - 2 * free, 0, 1); f.parent.mkdir(parents=True, exist_ok=True); K.keep.savez(f, a=a.astype("f4"), at=np.array([X[0, 0], Y[0, 0], dx])); w = [(round(float(mid[i, 0] * dx + X[0, 0]), 2), round(float(mid[i, 1] * dx + Y[0, 0]), 2), int(st[i, 4] * dx * dx * 1e4)) for i in np.argsort(-st[:, 4]) if not big[i]]; print(f"  {len(w)} rocks stood alone in the water and go under; the largest (x, y, square cm): {w[:12]}", flush=True)
    if not _sunk: _sunk.update(np.load(f))
    x0, y0, dx = _sunk["at"]; return S._pick(_sunk["a"], np.asarray(x, float), np.asarray(y, float), x0, y0, dx, cv2.INTER_LINEAR).astype(float)
def thin_beds(dx):
    """The thin beds of the clay by depth (table every half millimetre): no two of the same thickness or hardness. Beds that the cells cannot show are smoothed away."""
    r = np.random.default_rng(77); w = np.clip(np.exp(r.normal(math.log(.0125), .60, 160)), .006, .042); v = np.where(np.arange(160) % 2, 1, -1) * r.uniform(.0008, .0062, 160) + r.normal(0, .0014, 160); d = np.arange(0, 1.4, .0005); t = v[np.minimum(np.searchsorted(np.cumsum(w), d), 159)].astype("f4"); return d, cv2.GaussianBlur(t[None], (0, 0), max(.0011, .42 * dx) / .0005)[0].astype(float)
def recess(G, X, Y, dx):
    bd, bt = thin_beds(dx)
    q = int(.06 / dx) * 2 + 1; top = cv2.dilate(G["h"].astype("f4"), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (q, q))); amp = np.clip(.75 + 1.5 * fbm(X, Y, .75, 3, 721), .15, 1.6) * smooth((3.0 - G["r"]) / .5); warp = (.030 * fbm(X, Y, .55, 3, 722) + .010 * fbm(X, Y, .10, 3, 723)).astype("f4"); clay = cv2.dilate(G["clay"].astype("f4"), np.ones((5, 5), "u1")); rockbeds = .5 + .5 * np.sin(np.linspace(0, 60, 400) + 2 * np.sin(np.linspace(0, 23, 400))); z0 = R.WATER
    def f(k, z):
        t = top - z + warp; a = np.interp(t, BEDS[:, 0], BEDS[:, 1]) * amp + np.interp(t + .35 * warp, bd, bt); b = np.interp(t, np.linspace(0, 1.6, 400), rockbeds) * .013; low = .032 * math.exp(-max(z - z0, 0) / .045) if z > z0 - .10 else 0.0; return a * clay + b * (1 - clay) + low * (.4 + .6 * clay)
    return f
def fallen(G, V, X, Y, n, lo, hi, seed, edge=None):
    """Pieces that broke off the plates and lie at their foot."""
    r = np.random.default_rng(seed); foot = (G["over"] < .01) & (G["clay"] < .5); D = cv2.distanceTransform((G["clay"] < .5).astype("u1"), cv2.DIST_L2, 5) * V.dx; w = foot * np.exp(-(D / .16) ** 1.5) * smooth((G["r"] + .16) / .2) * smooth((1.8 - G["r"]) / .5) * (1 - G["ramp"]) * np.clip(.4 + 1.6 * fbm(X, Y, .5, 3, 731), .03, 2); w *= 1 - .95 * R.nearby(X, Y, 3.17, 30.1, .50); w = edge * w if edge is not None else w; c = np.cumsum(w.ravel()); out = []
    if c[-1] <= 0: return out
    for q in np.searchsorted(c, r.random(n) * c[-1]):
        j, i = divmod(int(q), w.shape[1]); a = (lo ** -1.3 + r.random() * (hi ** -1.3 - lo ** -1.3)) ** (-1 / 1.3); b, h = a * r.uniform(.55, .95), a * r.uniform(.30, .62); nn, dd = C.block(r, a, b, h, 7); at = np.array([X[j, i], Y[j, i], G["h"][j, i] + h * r.uniform(.25, .8)]); q_ = (at, nn, dd, a, r.random() < .22, r.random())
        if G["h"][j, i] > R.WATER + .003 or at[2] + a < R.WATER - .008: out.append(q_)                                                                         # none that stands in the water and looks out
    return out
def before(G, X, Y):
    """The maps as they were while single blocks were missing inside the plates (route.closed): fallen() reads these, so that every fallen piece stays where it was."""
    o = {k: G[k].copy() for k in ("h", "over", "clay")}; R.closed(np.zeros(1), np.zeros(1)); R.WHOLE = False
    for c, r, _, _ in R._shut[0] + [(np.array(v[:2]), .42, 0, 0) for v in R.STANDS.values()]:
        q = np.flatnonzero(np.abs(Y[:, 0] - c[1]) < r + .02), np.flatnonzero(np.abs(X[0] - c[0]) < r + .02)
        if len(q[0]) and len(q[1]): b = np.ix_(*q); g = maps(X[b], Y[b]); [o[k].__setitem__(b, g[k]) for k in o]
    R.WHOLE = True; return dict(G, **o)
def sample(V, q, threads=8):
    """The volume at points q (cells: z, y, x in rows)."""
    from scipy.ndimage import map_coordinates
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(threads) as T: return np.concatenate(list(T.map(lambda i: map_coordinates(V.d, q[:, i:i + 200000], order=1, mode="nearest", output=np.float32), range(0, q.shape[1], 200000))))
def shift(V, P, Q, n, move, how=3):
    """Moves the points of the skin by `move` metres outwards without tearing it: not across a narrow crack or a thin ledge, along a way out that is the same for neighbours, and less wherever a square would turn over. (Along each point's own normal the walls folded over at every bed: torn stripes, and we looked into the inside.)"""
    C_, D_ = ((P - np.array(V.o)) / V.dx)[:, ::-1].T, (n / V.dx)[:, ::-1].T; q = np.arange(1.6 * V.dx, max(.030, 4 * V.dx) + 1e-9, .6 * V.dx)[::-1]; out, inn = np.full(len(P), q[0]), np.full(len(P), q[0])
    for a in q: out[sample(V, C_ + a * D_) > 0] = a; inn[sample(V, C_ - a * D_) < 0] = a          # free way out to the next stone, thickness inwards
    lo, hi = -.38 * inn, .38 * out; e = np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]]); many = np.maximum(np.bincount(e[:, 0], minlength=len(P)) + np.bincount(e[:, 1], minlength=len(P)), 1); mean = lambda v: (np.bincount(e[:, 0], v[e[:, 1]], len(P)) + np.bincount(e[:, 1], v[e[:, 0]], len(P))) / many
    m0 = move; way = n
    if how > 1:
        g = np.zeros_like(P)
        for h in (2.0, 3.5, 5.0):
            for a in range(3): o = np.zeros((3, 1)); o[2 - a] = h; g[:, a] += (sample(V, C_ - o) - sample(V, C_ + o)) / h
        L = np.linalg.norm(g, axis=1); way = g / (L[:, None] + 1e-9); move = move * S.smooth(((way * n).sum(1) - .15) / .4); way = np.where(L[:, None] > 1e-6, way, n)
    move = np.clip(move, lo, hi)
    for _ in range(3): move = np.clip(.5 * move + .5 * mean(move), lo, hi)
    if how > 2:
        f = lambda p: np.cross(p[Q[:, 2]] - p[Q[:, 0]], p[Q[:, 3]] - p[Q[:, 1]]); f0 = f(P); f0 /= np.linalg.norm(f0, axis=1, keepdims=True) + 1e-12
        for k in range(12):
            f1 = f(P + way * move[:, None]); bad = (f1 * f0).sum(1) < .25 * np.linalg.norm(f1, axis=1)
            if not bad.any(): break
            hit = np.zeros(len(P)); hit[Q[bad].ravel()] = 1; hit = np.maximum(hit, .7 * (mean(hit) > 0)); move = move * (1 - (.5 if k < 8 else 1.0) * hit)
        print(f"  squares that still turn over: {int(bad.sum())} after {k + 1} rounds", flush=True)
    print(f"  held back at {(np.abs(m0 - move) > .002).mean() * 100:.1f} % of the points", flush=True); return P + way * move[:, None]
def paint(P, n, G, V, pieces, Q=None):
    """Colour, wetness and kind for every point of the skin; moves the points by the finest shapes."""
    x, y, z = P.T; dx = V.dx; steep = smooth((.80 - n[:, 2]) / .30); bx, by = x - n[:, 0] * .03 * steep, y - n[:, 1] * .03 * steep
    def at(k, u=x, v=y, a=cv2.INTER_LINEAR): m = 30000; q = -(-len(u) // m); i = np.zeros(m * q, "f4"); j = i.copy(); i[:len(u)], j[:len(u)] = (u - V.x[0]) / dx, (v - V.y[0]) / dx; return np.concatenate([cv2.remap(G[k].astype("f4"), i.reshape(q, m)[s:s + 8000], j.reshape(q, m)[s:s + 8000], a, borderMode=cv2.BORDER_REPLICATE) for s in range(0, q, 8000)]).reshape((m * q,) + G[k].shape[2:])[:len(u)].astype(float)
    rk, cl, r, h0 = at("rock", bx, by), at("clay", bx, by), at("r"), at("h", bx, by); piece = np.zeros(len(P)); tint = np.zeros(len(P)); T = cKDTree(P)
    for c, nn, dd, a, dark, q in pieces:
        i = np.array(T.query_ball_point(c, a * 2.0), int)
        if len(i): s = (dd - (P[i] - c) @ nn.T).min(1); i = i[s > -1.5 * dx]; piece[i] = 2 if dark else 1; tint[i] = q
    cl = np.where(piece == 1, 1, np.where(piece == 2, 0, cl)); rk = np.where(piece == 2, 1, np.where(piece == 1, 0, rk)); s_ = np.maximum(rk + cl, 1); rk, cl = rk / s_, cl / s_; mud = 1 - rk - cl; crack = at("crack") * (piece == 0); inside = smooth((3.0 - r) / .7); up = z - R.WATER; deep_in = np.clip(h0 - z, 0, 1)
    f1, f2, f3, lam = fbm(x, y, .8, 5, 641), fbm(x, y, .16, 5, 642), fbm3(P, .09, 5, 643, .6), fbm3(P * np.array([.25, .25, 1.0]), .035, 4, 644, .6); g = fbm3(P, .030, 4, 645, .6); chip = smooth((fbm3(P, .14, 4, 646, .55) - .10) / .06)
    move = steep * (cl * (.010 * f3 + .0045 * lam + .003 * g - .007 * chip) + rk * (.010 * f3 + .004 * g - .005 * chip)) + (1 - steep) * rk * .0025 * g + (piece > 0) * (.004 * f3 + .002 * g); move = move * inside
    P = P + n * move[:, None] if Q is None else shift(V, P, Q, n, move)
    soft = np.interp(deep_in + .030 * fbm(x, y, .55, 3, 722) + .010 * fbm(x, y, .10, 3, 723), BEDS[:, 0], BEDS[:, 1]) / .05
    face = BONE * np.array([.88, .83, .78]) * (1 + .17 * lam + .14 * f3 + .10 * g)[:, None]; face = mix(face, face * np.array([.74, .66, .60]), np.clip(soft, 0, 1) * .8); top = at("col"); side = np.maximum(steep, (piece == 1) * .85); clay = mix(top, face, side * inside); clay = clay * (1 + .22 * (tint - .5) * (piece == 1))[:, None]
    mudc = mix(MUD, BONE * np.array([.56, .57, .60]), smooth((up - .13 + .06 * f1) / .10)) * (1 + .22 * f2 + .16 * f3)[:, None]; rock = BLACK * (1 + .35 * f3 + .35 * g)[:, None]; dust = smooth((n[:, 2] - .80) / .15) * smooth((up - .075 - .05 * f1) / .07) * smooth(.55 + 1.1 * f2 - .6 * crack); rock = mix(rock, BONE * .62, dust * .72)
    k = clay * cl[:, None] + mudc * mud[:, None] + rock * rk[:, None]; k = mix(k, k * np.array([.32, .29, .27]), crack * cl * inside * .85)
    # soaked by the water: about 6 cm up a side, 15 to 25 cm over level ground, fading out
    rise = .058 + .022 * f1 + .010 * f2; low = smooth((rise + .10 - up) / .08); soak = np.maximum(smooth((rise - up) / .016), smooth((.215 + .08 * f1 + .03 * f2 - r) / .17) * low) * (1 - .30 * rk) * inside; soak = np.maximum(soak, .55 * mud * smooth((.17 - up) / .08) * inside); line = lambda c, s: np.exp(-((up - c) / s) ** 2); salt = np.clip(line(rise + .012, .005) * smooth(.35 + 1.6 * f2) + .5 * line(rise + .062 + .02 * f1, .005) * smooth(.2 + 1.8 * f2), 0, 1) * steep * (1 - soak) * inside
    k = mix(k, np.array([.62, .575, .51]), salt * .5); k = mix(k, k * np.array([.36, .335, .32]), soak * (.45 + .55 * (1 - rk))); k = mix(k, k * .6, np.exp(-(np.clip(up, 0, 9) / .008) ** 2) * (up > -.004)); silt = (up < 0) * smooth((n[:, 2] - .6) / .3) * smooth(.6 + 1.3 * f2); k = mix(k, MUD * .45, silt * .55 * rk)
    wet = np.where(up < 0, .6, np.maximum(soak, at("wetland") * (1 - inside))); mine = inside * np.maximum(np.maximum(np.maximum(rk, mud), (piece > 0) * 1.0), np.maximum(steep, smooth(soak * 1.6)))
    return dict(co=P, col=np.clip(k, .001, .85), wet=wet, frost=at("frost") * (1 - inside), rubble=at("rubble") * (1 - inside), mine=mine, rocky=rk * inside)
def build(px=1.0):
    """The near part and the ring are made side by side, each in a process of its own."""
    import pickle, subprocess, sys
    sunk(0.0 * np.zeros(1), np.zeros(1), again=True)
    tmp = K.ROOT / "out" / "walk"; tmp.mkdir(parents=True, exist_ok=True); run = [subprocess.Popen([sys.executable, __file__, w, str(px)], cwd=K.ROOT) for w in ("near", "ring")]
    if any([q.wait() for q in run]): raise SystemExit("the rim failed")
    parts = {}
    for w in ("near", "ring"): f = tmp / f"rim_{w}.pkl"; a, b = pickle.loads(f.read_bytes()); parts |= a; LEVEL.update(b); f.unlink()
    K.pack("pool", parts); K.keep.savez(K.ROOT / "tex" / "walk_level.npz", **LEVEL)
def one(which, px=1.0):
    t = time.time(); say = lambda s: print(f"  {s}, {time.time() - t:.0f} s", flush=True); parts = {}
    for name, box, dx, n, lo, hi, seed in (("near", NEAR, .004 * px, 95, .016, .075, 5), ("ring", (4 - OUT, 4 + OUT, 35 - OUT, 35 + OUT), .012 * px, 230, .045, .13, 6)):
        if name != which: continue
        V = C.Volume(*box, -6.93 if name == "near" else -7.05, -5.70, dx); X, Y = V.grid(); G = maps(X, Y); say(f"{name}: heights {X.shape}"); V.ground(G["h"], recess(G, X, Y, dx)); say("carved"); e = ((X < NEAR[0]) | (X > NEAR[1]) | (Y < NEAR[2]) | (Y > NEAR[3])) * 1.0 if name == "ring" else None; ps = [q for q in fallen(before(G, X, Y), V, X, Y, n, lo, hi, seed, e) if not R.closed(q[0][:1], q[0][1:2])[0] and not (R.STANDS and R.stands(q[0][:1], q[0][1:2], False)[0][0] > -.8 * q[3] - .005)]; [V.piece(*p[:3]) for p in ps]; drown(V, name); level(V, name); P, Q = V.skin(); m = P[Q[:, 0]] * .5 + P[Q[:, 2]] * .5; far = np.hypot(m[:, 0] - 4, m[:, 1] - 35)
        keep = (m[:, 2] > V.z[1] + dx) & (far < OUT); keep &= (m[:, 0] > NEAR[0] + .03) & (m[:, 0] < NEAR[1] - .03) & (m[:, 1] > NEAR[2] + .03) & (m[:, 1] < NEAR[3] - .03) if name == "near" else ~((m[:, 0] > NEAR[0] + .04) & (m[:, 0] < NEAR[1] - .04) & (m[:, 1] > NEAR[2] + .04) & (m[:, 1] < NEAR[3] - .04)); P, Q, _ = C.only(P, Q, keep); keep, L, ok = C.fixed(P, Q, lambda p: edge_of(p, V, name)); say(f"{int((~ok).sum())} pieces hung in the air or were bubbles, the largest of {np.bincount(L)[~ok].max(initial=0)} points, and are gone"); P, Q, _ = C.only(P, Q, keep); nn = C.normals(P, Q); say(f"skin {len(Q) / 1e6:.2f} M quads, {len(ps)} pieces"); parts["rim_" + name] = dict(face=Q, **paint(P, nn, G, V, ps, Q)); say("painted")
    return parts
def drown(V, name, least=.0030):
    """Crumbs of rock that look out of the water on their own (less than `least` square metres seen from above) are cut off two centimetres under it."""
    k = int(np.ceil((R.WATER + .001 - V.o[2]) / V.dx)); up = (V.d[k:k + max(2, int(.05 / V.dx))] > 0).any(0).astype("u1"); n, L, st, c = cv2.connectedComponentsWithStats(up, connectivity=8); small = (st[:, 4] * V.dx ** 2 < least) & (st[:, 0] > 2) & (st[:, 1] > 2) & (st[:, 0] + st[:, 2] < up.shape[1] - 2) & (st[:, 1] + st[:, 3] < up.shape[0] - 2); small[0] = False; m = small[L].astype("u1"); m = (cv2.dilate(m, np.ones((5, 5), "u1")) > 0) & (cv2.dilate((up > 0).astype("u1") * (1 - m), np.ones((3, 3), "u1")) == 0) & (np.hypot(*(a - b for a, b in zip(V.grid(), (4, 35)))) - S.pool_r(*V.grid()) < .9); a = k - int(np.ceil(.02 / V.dx)); V.d[a:, m] = np.minimum(V.d[a:, m], -.3 * V.dx); print(f"  {int(small.sum())} crumbs looked out of the water alone and are cut off under it", flush=True)
def edge_of(p, V, name):
    """Points where the mesh is cut off: at the bottom of the box and at its sides."""
    x, y, z = p.T; e = 2.5 * V.dx; low = z < V.z[1] + 2.5 * V.dx; a = np.minimum(np.minimum(x - NEAR[0], NEAR[1] - x), np.minimum(y - NEAR[2], NEAR[3] - y)); return low | ((a < .03 + e) if name == "near" else (np.hypot(x - 4, y - 35) > OUT - e) | (a > .04 - e))
LEVEL = {}
def level(V, name):
    """Where this volume breaks the water (metres inside) and how deep the water is over it, for the water's own pictures."""
    k = (R.WATER - V.o[2]) / V.dx; a = int(k); s = V.d[a] * (1 - k + a) + V.d[a + 1] * (k - a); i = V.d[:a + 1] > 0; top = np.where(i.any(0), a - np.argmax(i[::-1], 0), -1); deep = np.where(top >= 0, R.WATER - V.z[np.maximum(top, 0)], 9.0); LEVEL[name] = s.astype("f4"); LEVEL[name + "_deep"] = np.where(s > 0, 0, deep).astype("f4"); LEVEL[name + "_at"] = np.array([V.x[0], V.y[0], V.dx])
# ---------------------------------------------------------------- the two stones the hands rest on: river stones, worn round by water, one side of each broken off
# lean: how the top slopes to +x and +y. chop: planes of the broken side (place, normal). crack: x at y = 30.2, slope, of the joint that has something growing in it
SLABS = dict(left=dict(lean=(-.030, -.055), seed=3, round=.070, chop=[((2.520, 30.545, -6.400), (-.42, .60, .66)), ((2.405, 30.50, -6.43), (-.78, .56, .22)), ((2.66, 30.612, -6.415), (.10, .86, .46))], crack=(2.505, .16)),
             right=dict(lean=(.035, -.045), seed=9, round=.066, chop=[((3.900, 30.555, -6.402), (.34, .66, .66)), ((4.060, 30.47, -6.43), (.80, .55, .20)), ((3.77, 30.615, -6.42), (-.12, .88, .42))], crack=(3.955, -.20)))
def breaks(side):
    """What walk/facets.py breaks out of the round shoulder: flat faces ("p", place, direction) and small blocks ("b", middle, sides)."""
    import json, pathlib
    f = pathlib.Path(__file__).with_name("facets.json"); return json.loads(f.read_text()).get(side, []) if f.exists() else []
def unbroken(B, x, y, z):
    """Metres from the nearest break, above 0 in what is left of the stone."""
    d = np.full(np.broadcast(x, y, z).shape, .5)
    for kind, c, q in B:
        if kind == "p": d = np.minimum(d, (c[0] - x) * q[0] + (c[1] - y) * q[1] + (c[2] - z) * q[2])
        elif np.ndim(z) or abs(z - c[2]) < .09:
            m = (np.abs(x - c[0]) < .07) & (np.abs(y - c[1]) < .07) & (np.abs(z - c[2]) < .07); u, v, w = x[m] - c[0], y[m] - c[1], (z[m] if np.ndim(z) else z) - c[2]; d[m] = np.minimum(d[m], np.max([u * k[0] + v * k[1] + w * k[2] - k[3] for k in q], 0))
    m = np.abs(d) < .012
    if B and m.any(): x, y, z = np.broadcast_arrays(x, y, z); q = np.stack([x[m], y[m], z[m]], -1); d[m] += .0032 * fbm3(q, .100, 3, 849, .5) + .0046 * np.abs(fbm3(q, .030, 4, 850, .55)) - .0006          # no break is smooth
    return d
def hand_stone(side, dx=.0018):
    """Also says where a hand can lie."""
    from concurrent.futures import ThreadPoolExecutor
    B = breaks(side); q = SLABS[side]; sd = q["seed"]; O = np.array(R.STONES[side]); V = C.Volume(O[:, 0].min() - .05, O[:, 0].max() + .05, O[:, 1].min() - .05, O[:, 1].max() + .05, -6.86, -6.350, dx); X, Y = V.grid(); hx, hy, hz = R.HANDS[side]; ex, ey = X - hx, Y - hy; d2 = ex * ex + ey * ey; calm = np.exp(-(d2 / .11 ** 2) ** 1.5)
    a, b, c, w = fbm(X, Y, .30, 4, 811 + sd, .5), fbm(X, Y, .080, 5, 812 + sd, .55), fbm(X, Y, .018, 4, 813 + sd, .6), fbm(X, Y, .55, 3, 814 + sd); e0 = -R.stone_edge(X + .020 * fbm(X, Y, .24, 3, 831 + sd) + .003 * b, Y + .020 * fbm(X, Y, .24, 3, 832 + sd), side); r = q["round"] * np.clip(1 + .9 * fbm(X, Y, .30, 3, 833 + sd), .55, 1.6)
    # thin beds that crop out on the worn top like the lines on a map, and the joint
    lay = (.30 * X + .17 * Y + .030 * a + .009 * b + .0025 * c) / .0125; lay = lay + 1.7 * np.interp(lay, np.arange(-40, 700), np.random.default_rng(850 + sd).uniform(-.5, .5, 740)); saw = lay - np.floor(lay); hard = np.random.default_rng(851 + sd).random(4096)[np.floor(lay).astype(int) % 4096]; show = smooth((w + .8 * a + .02) / .20); beds = (smooth(saw / .22) * (1 - saw)) * .0021 * show * hard ** 1.5; x0, k = q["crack"]; g = (X - x0 - k * (Y - 30.2) - .045 * fbm(X, Y, .34, 4, 834 + sd) - .006 * b) / math.hypot(1, k); wide = .0016 + .0042 * smooth(.45 + 1.4 * fbm(X, Y, .13, 3, 835 + sd)); joint = np.exp(-(g / wide) ** 2); lip = np.exp(-(g / .013) ** 2); grow = np.exp(-(g / (.006 + .010 * smooth(1.6 * fbm(X, Y, .10, 3, 836 + sd)))) ** 2) * smooth((fbm(X, Y, .075, 4, 837 + sd) + .07) / .12); tuft = N_cells(X, Y, .0075, 838 + sd); pit = N_cells(X, Y, .030, 839 + sd, .30) * smooth((fbm(X, Y, .22, 3, 840 + sd) + .02) / .2)
    chip_ = fbm(X, Y, .11, 5, 852 + sd, .55); scab = smooth((chip_ - .19 + .10 * smooth((.10 - e0) / .10)) / .018); hz = hz + .4 * .010 * float(w[np.unravel_index(np.argmin(d2), d2.shape)]) * 0; top = hz + q["lean"][0] * ex + q["lean"][1] * ey - .16 * d2 + (.0125 * a + .0036 * b + .0007 * c + .010 * w) * (1 - .4 * calm) + beds - .0022 * pit - .0045 * scab - .016 * joint - .0022 * lip; top = top + grow * (.0125 * joint + .0020 + .0042 * tuft); P0, NN = np.array([c_[0] for c_ in q["chop"]]), np.array([c_[1] for c_ in q["chop"]]); NN = NN / np.linalg.norm(NN, axis=1, keepdims=True)
    def level_(i):
        z = V.z[i]; t = top - z; e = e0 - .42 * np.clip(t - r - .02, 0, None) ** 1.35; u, v = np.clip(r - e, 0, None), np.clip(r - t, 0, None); D = np.where((e > r) & (t > r), np.minimum(e, t), r - np.sqrt(u * u + v * v))
        s = np.min([(p[0] - X) * n[0] + (p[1] - Y) * n[1] + (p[2] - z) * n[2] for p, n in zip(P0, NN)], 0); m = np.abs(s) < .06
        if m.any(): Q = np.stack([X[m], Y[m], np.full(int(m.sum()), z)], -1); s[m] += .016 * fbm3(Q, .13, 4, 841 + sd, .5) + .0045 * np.abs(fbm3(Q, .034, 4, 842 + sd, .55))
        V.d[i] = np.minimum(np.minimum(D, s), unbroken(B, X, Y, z)) if B else np.minimum(D, s)
    with ThreadPoolExecutor(12) as T: list(T.map(level_, range(len(V.z))))
    level(V, "hand_" + side); P, Q = V.skin(); m = P[Q[:, 0], 2] > V.z[1] + dx; P, Q, _ = C.only(P, Q, m); n = C.normals(P, Q); g1, g2, g3 = fbm3(P, .11, 5, 821 + sd, .6), fbm3(P, .020, 5, 822 + sd, .62), fbm3(P, .34, 4, 823 + sd); s = np.min([(p - P) @ k_ for p, k_ in zip(P0, NN)], 0) + .016 * fbm3(P, .13, 4, 841 + sd, .5) + .0045 * np.abs(fbm3(P, .034, 4, 842 + sd, .55)); new = smooth((.0045 - s) / .003); u_ = unbroken(B, *P.T); open_ = smooth((.0024 - u_) / .0014) * (1 - new); worn = np.exp(-((u_ - .0034) / .0016) ** 2) * (1 - open_) * (1 - new); P = P + n * (new * (.0016 * g2 + .0011 * fbm3(P, .008, 3, 843)) + open_ * (.0007 * g2 + .0005 * fbm3(P, .006, 3, 848)) + (1 - new) * (1 - open_) * .0003 * g2)[:, None]; n = C.normals(P, Q)
    i, j = ((P[:, 0] - V.x[0]) / dx).round().astype(int).clip(0, len(V.x) - 1), ((P[:, 1] - V.y[0]) / dx).round().astype(int).clip(0, len(V.y) - 1); at = lambda A: A[j, i].astype(float); z = P[:, 2]; up = z - R.WATER; e = np.hypot(P[:, 0] - hx, P[:, 1] - hy); flat = smooth((n[:, 2] - .55) / .35); f = fbm(P[:, 0], P[:, 1], .16, 4, 844)
    rind = np.array([.122, .124, .126]) * (1 + .38 * g1 + .28 * g2 + .22 * g3 + .30 * (at(hard) - .5) * at(show))[:, None]; band = smooth((np.sin((at(lay) + .4 * g1) * .9) - .55) / .4); rind = mix(rind, rind * np.array([.70, .69, .70]), band * .55); rind = mix(rind, rind * np.array([.62, .60, .60]), at(scab) * .8); fresh = np.array([.086, .086, .087]) * (1 + .55 * g2 + .35 * g1)[:, None]; col = mix(rind * (1.12 + .33 * smooth((.85 - n[:, 2]) / .5))[:, None], fresh, new); col = mix(col, np.array([.158, .162, .166]) * (1 + .34 * g2 + .22 * g1)[:, None], open_ * .85); col = mix(col, np.array([.235, .238, .238]), worn * .55); vein = np.exp(-((fbm3(P, .42, 3, 845 + sd) - .035) / .0035) ** 2) + .7 * np.exp(-((fbm3(P + 3, .30, 3, 846 + sd) - .10) / .0028) ** 2); col = mix(col, np.array([.41, .405, .395]), np.clip(vein, 0, 1) * smooth(.1 + 2 * g3) * .55)
    rub = np.exp(-(e / .16) ** 2) * .85 + .5 * smooth((.80 - n[:, 2]) / .25) * smooth((n[:, 2] - .25) / .2) * np.exp(-(e / .30) ** 2); rub = np.clip(rub, 0, .92) * (1 - new) * .35; hollow = np.clip(.40 - 1.15 * at(a) - .7 * at(b) + .55 * at(lip) + .9 * at(pit) + .5 * g3, 0, 1); dust = flat * hollow * (1 - rub) * (1 - .5 * new) * (1 - .7 * open_); col = mix(col, col * np.array([.74, .72, .72]), rub * .7); col = mix(col, BONE * np.array([.58, .57, .55]), dust * .55)
    gr = at(grow) * flat; tip = at(tuft); col = mix(col, mix(np.array([.070, .036, .020]), np.array([.185, .105, .050]), smooth((tip - .35) / .5)) * (1 + .5 * g2)[:, None], np.clip(gr * 1.3, 0, 1)); col = mix(col, col * .30, np.clip(at(joint) * (1 - at(grow)), 0, 1) * flat * .9)
    climb = np.clip(.010 + .010 * f + .004 * g1 + .0012 * g2, .003, .03); damp = smooth((climb - up) / .005); wide_ = smooth((climb + .030 + .020 * g1 - up) / .034); line = lambda c_, s_: np.exp(-((up - c_) / s_) ** 2); tide = np.clip(.5 + (up - climb) / .08, 0, 1); salt = 0 * climb; col = mix(col, col * np.array([.86, .86, .86]), wide_); col = mix(col, col * np.array([.80, .80, .80]), damp); col = mix(col, np.array([.40, .37, .33]), salt * .30); silt = (up < 0) * smooth((n[:, 2] - .7) / .25); col = mix(col, MUD * .5, silt * .5); one = np.ones(len(P)); wet = np.where(up < 0, .5, np.maximum(np.maximum(.30 * damp, .08 * wide_), .08 * rub * flat))
    s = (e < .055) & (n[:, 2] > .7); F = np.linalg.lstsq(np.c_[one[s], P[s, 0] - hx, P[s, 1] - hy], z[s], rcond=None)[0]; T = P[(n[:, 2] > .8) & (z > -6.42)]; sg = 1 if side == "left" else -1
    def bend(ux, uy):
        """How far from the hand's place the top has dropped by 1, 2 and 4 cm, along a direction."""
        l = np.arange(0, .4, .004); h = np.array([z[(np.abs(P[:, 0] - hx - v * ux) < .004) & (np.abs(P[:, 1] - hy - v * uy) < .004)].max(initial=-9) for v in l]); return [round(float(l[np.argmax(h < F[0] - q_)]), 3) for q_ in (.01, .02, .04)]
    print(f"  hand stone {side}: top at the hand ({hx}, {hy}) is z {F[0]:.4f}, rises {F[1]:+.3f} per metre to +x and {F[2]:+.3f} to +y; it has dropped 1, 2 and 4 cm at {bend(sg, 0)} m towards the other stone and {bend(0, 1)} m towards the water; top x {T[:, 0].min():.2f} to {T[:, 0].max():.2f}, y {T[:, 1].min():.2f} to {T[:, 1].max():.2f}; {len(Q)} quads", flush=True); return dict(co=P, face=Q, col=np.clip(col, .001, .8), wet=wet, mine=one, rocky=one, calm=(1 - new) * (1 - gr) * (1 - open_), tide=tide)
def N_cells(X, Y, L, seed, share=1.0):
    """Little round bumps, 1 in the middle of each, only a share of them."""
    c = K.N.blocks2(X, Y, L, seed, .95, .6); d = np.hypot(X - c[..., 0], Y - c[..., 1]) / (.55 * L); return np.clip(1 - d * d, 0, 1) * (c[..., 2] < share)
if __name__ == "__main__":
    import pickle, sys
    got = one(sys.argv[1], float(sys.argv[2])); (K.ROOT / "out" / "walk" / f"rim_{sys.argv[1]}.pkl").write_bytes(pickle.dumps((got, LEVEL), 5))
