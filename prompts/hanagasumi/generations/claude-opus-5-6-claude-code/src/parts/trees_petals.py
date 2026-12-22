"""Every loose petal: falling through the air, lying on the ground, floating on the water. Movement is a function of film time only."""
import sys
from kit import *
from trees_geo import *

def land(x, y):
    """Height of the finished ground: the terrain part's own surface if it was built in this run, else the map."""
    T = sys.modules.get('terrain_map'); x, y = np.asarray(x, float), np.asarray(y, float)
    if T is None: return L.height(x, y)
    z = T.ground(x, y); r, a = L.polar(x, y); t = (r - L.R0) % L.RW; full = L.Z0 - L.DZ * np.floor((r - L.R0) / L.RW); return np.where((r > L.R0) & (r < L.R0 + L.RN * L.RW) & (t > 10.3) & (t < 15.4) & (np.abs(z + .35 - full) < .08), full + .012, z)      # streets: top of the paving
_C = {}
def coarse(x, y):
    """Quick height and slope from a 2.5 m grid, for far clumps."""
    if not _C: gx, gy = np.arange(-345, 346, 2.5), np.arange(-275, 291, 2.5); X, Y = np.meshgrid(gx, gy); _C['z'] = land(X.ravel(), Y.ravel()).reshape(X.shape)
    Z = _C['z']; u, v = np.clip((x + 345) / 2.5, 0, Z.shape[1] - 1.01), np.clip((y + 275) / 2.5, 0, Z.shape[0] - 1.01); i, j = u.astype(int), v.astype(int); f, g = u - i, v - j; a, b, c, d = Z[j, i], Z[j, i + 1], Z[j + 1, i], Z[j + 1, i + 1]; return a * (1 - f) * (1 - g) + b * f * (1 - g) + c * (1 - f) * g + d * f * g, unit(np.c_[-((b - a) * (1 - g) + (d - c) * g) / 2.5, -((c - a) * (1 - f) + (d - b) * f) / 2.5, np.ones(len(x))])
def window(W):
    """Film time at the middle of this shot. Petals are placed for that moment and drift a little either way, so nothing ever has to jump back."""
    s = next((q for q in L.SHOTS if q[0] == W.shot), None); return None if s is None else (s[1] + s[2]) / 2 / L.FPS
def air(W, trees, petals):
    """trees (n,3) of cherry crowns. A steady fall from the west, thicker near the trees, a few right past the lens."""
    rg = np.random.default_rng(31); tm = window(W); C = W.cams; free = tm is None; tm = 0 if free else tm; dur = 2.5 if W.shot != 'finale' else 5.0; step = np.linalg.norm(np.diff(C, axis=0), axis=1).sum() if not free else 0; fast = step / dur > 25
    def ball(n, R, near=0): i = rg.integers(0, len(C), n); return C[i] + unit(rg.normal(0, 1, (n, 3))) * (near + (R - near) * rg.random((n, 1)) ** (1 / 2.4))
    R = 34 if fast else 27; vol = 4.19 * R ** 3 * (len(C) if free else 1) + 3.14 * R * R * step; P = ball(int(min(vol * (.13 if fast else .85), 300000)), R); d = np.full(len(P), 1e9)
    P4, T4 = P.astype('f4'), np.asarray(trees, 'f4')      # a few thousand at a time: all at once took 1.5 GB
    for q in range(0, len(P) if len(T4) else 0, 4000): d[q:q + 4000] = np.sqrt(((P4[q:q + 4000, None] - T4[None]) ** 2).sum(2).min(1))
    P = P[rg.random(len(P)) < (.30 + .70 * np.exp(-np.maximum(d - 3, 0) / 8))]; far = W.near(P); P = P[(rg.random(len(P)) < np.interp(far, [6, 12, R], [1, .34, .12])) & W.seen(P, .7)]; P = np.r_[P, ball(420 if not fast else 900, 3.4 if not fast else 9, .4)]; P = P[W.seen(P, .7)]; n = len(P)
    if n == 0: return
    v = np.c_[rg.normal(1.15, .38, n), rg.normal(.12, .28, n), -rg.uniform(.45, 1.05, n)]; A = rg.uniform(.04, .26, (n, 1)); w = rg.uniform(2.2, 5.2, (n, 1)); ph = rg.uniform(0, 6.28, (n, 1)); ax = unit(rg.normal(0, 1, (n, 3)) + [0, .8, 0]); om = rg.uniform(1.4, 6.0, n) * rg.choice([-1, 1], n); R0 = frame(rg.normal(0, 1, (n, 3)), rg.uniform(0, 6.28, n)); wa = rg.uniform(.3, 1.0, n); wf = rg.uniform(1.5, 3.5, n)
    gust = lambda t: np.array([.42 * math.sin(.83 * t + .4) + .16 * math.sin(1.9 * t), .20 * math.sin(.61 * t + 1.7), .10 * math.sin(1.3 * t)])
    zg = land(P[:, 0], P[:, 1]) + .012; zg = np.where(np.isnan(q := L.water_z(P[:, 0], P[:, 1])), zg, q + .01); zg = np.where(L.edge(P[:, 0], P[:, 1]) > 1, zg, -1e4); keep = P[:, 2] > zg; fall = np.where(keep, (P[:, 2] - zg) / -v[:, 2], 0)
    def at(t):
        T = np.minimum(t, fall)[:, None]; k = A * np.minimum(1, (fall[:, None] - T) * 2); p = P + v * T + (gust(t + tm) - gust(tm)) * np.minimum(1, (fall[:, None] - T) * 1.2) + np.c_[np.cos(w * T + ph), np.sin(w * T + ph), .25 * np.sin(2 * w * T + ph)] * k; p[:, 2] = np.maximum(p[:, 2], np.where(fall[:, None] < 1e3, zg[:, None], -1e5)[:, 0]); T = T[:, 0]; return p, rod(ax, om * T + wa * np.sin(wf * T + ph[:, 0])) @ R0
    near = np.full(n, 1e9)      # never into the lens
    if not free:
        F = np.linspace(-dur / 2, dur / 2, len(C)); c = np.nonzero(W.near(P) < 7)[0]
        for t, cam in zip(F[::2], C[::2]): near[c] = np.minimum(near[c], np.linalg.norm(at(t)[0][c] - cam, axis=1))
    else: near = W.near(P)
    s = np.where(keep & (near > .38), rg.uniform(.8, 1.15, n), 0) * np.interp(W.near(P), [10, R], [1, 1.08]); ob = W.instances('air', petals, P, s, euler(R0), rg.integers(0, len(petals), n), np.clip(rg.normal(.36, .13, n), 0, .8))
    def tick(fr): t = (fr['t'] % 2.5) - 1.25 if free else fr['t'] - tm; p, R_ = at(t); W.move_instances(ob, p, euler(R_))
    W.tick.append(tick); print(f'  petals in the air {n}', flush=True)
def flat(rg, P, N, size, lod):
    """Petals lying on a surface: points P, normals N, one mesh piece."""
    n = len(P); yaw = rg.uniform(0, 6.28, n); x = np.c_[np.cos(yaw), np.sin(yaw), np.zeros(n)]; z = unit(N + rg.normal(0, .16 if lod < 2 else .10, (n, 3))); y = unit(np.cross(z, x)); x = np.cross(y, z); R = np.stack([x, y, z], 2); p = petal(1) if lod == 0 else piece([(-.5, 0, 0), (0, -.42, .05), (.52, -.12, .1), (.1, .42, .06)], [(0, 1, 2), (0, 2, 3)], PETAL, [.4, .8, .95, .8]); return bake(p, R, P, size * rg.uniform(.75, 1.2, n), rg.random(n))
def cloth(x, y): return np.any([(np.abs((x - a) * math.cos(t) + (y - b) * math.sin(t)) < 1.8) & (np.abs((y - b) * math.cos(t) - (x - a) * math.sin(t)) < 1.35) for a, b, t in L.PICNIC], axis=0)
def lawn(x, y, d):
    """How high the grass holds a petal up here; d = distance from the camera (the far grass is taller)."""
    G = sys.modules.get('terrain_ground'); a = np.zeros(len(x)) if G is None else np.asarray(G.allowed(np.c_[x, y, 0 * x])).ravel(); return np.where(a > .4, np.interp(d, [0, 10, 30, 60], [.075, .10, .17, .22]), .012)
BANDS = ((0, 6.5, .0172, 0, .6, 900), (4.5, 14, .0178, 1, .6, 900), (11, 40, .040, 1, 1.0, 190), (36, 460, .17, 2, 4.0, 5))      # from, to (metres from the camera), size, detail, cell, most per square metre
def strew(rg, W, amount, zfun, skip=lambda x, y: np.zeros(len(x), bool)):
    """Points on the ground near the camera for each band of distance: amount(x, y) 0..1, more where the noise makes drifts."""
    lo, hi = W.cams.min(0), W.cams.max(0)
    for d0, d1, size, lod, c, peak in BANDS:
        gx, gy = np.arange(max(lo[0] - d1, -345), min(hi[0] + d1, 345), c), np.arange(max(lo[1] - d1, -275), min(hi[1] + d1, 290), c)
        if not len(gx) or not len(gy): continue
        X, Y = (q.ravel() for q in np.meshgrid(gx, gy)); m = amount(X, Y); k = m > .004; X, Y, m = X[k], Y[k], m[k]
        if not len(X): continue
        P = np.c_[X, Y, zfun(X, Y)]; d = W.near(P); k = (d > d0 - c) & (d < d1 + c) & W.seen(P, c); X, Y, m, d = X[k], Y[k], m[k], d[k]; m = m * np.clip((d1 - d) / (.35 * d1), 0, 1) * (np.clip((d - d0) / 3, 0, 1) if d0 else 1); i = np.repeat(np.arange(len(X)), rg.poisson(m * peak * c * c)); x, y = X[i] + rg.uniform(-c / 2, c / 2, len(i)), Y[i] + rg.uniform(-c / 2, c / 2, len(i)); f = .36 + 1.25 * L.fbm(x / 1.9, y / 1.5, 81, 3) + .40 * L.noise(x / .33, y / .33, 85); k = (rg.random(len(x)) < np.clip(f, .05, 1)) & ~skip(x, y); x, y = x[k], y[k]
        if len(x): yield x, y, d[i][k], size, lod
def ground(W, F, T):
    """Fallen petals. T (n,4) = x, y, crown radius, amount, for every cherry."""
    rg = np.random.default_rng(37); out = []; T = T[(W.near(np.c_[T[:, 0], T[:, 1], coarse(T[:, 0], T[:, 1])[0]]) < 470)]
    def under(x, y):
        """0..1: under and just east of the crowns."""
        m = np.zeros(len(x)); o = np.argsort(x); xs = x[o]
        for a, b, r, w in T:
            i, j = np.searchsorted(xs, (a - 2.2 * r, a + 2.2 * r + 2))
            if j > i: q = o[i:j]; m[q] += w * np.exp(-(((x[q] - a - .9) ** 2 + (y[q] - b) ** 2) / (.92 * r) ** 2) ** 1.3)
        return np.clip(m, 0, 1)
    town = lambda x, y: (lambda r, a: (r > L.R0) & (r < L.R0 + L.RN * L.RW) & (L.in_town(a) > .9))(*L.polar(x, y)); wet = lambda x, y: ~np.isnan(L.water_z(x, y)) | (L.edge(x, y) < 2)
    for x, y, d, size, lod in strew(rg, W, under, lambda x, y: coarse(x, y)[0], wet):
        z, N = coarse(x, y); n = len(x); z = np.where(cloth(x, y), land(x, y) + .037, land(x, y) + lawn(x, y, d) * rg.uniform(.5, 1.08, n)) if lod < 2 else z + .16; out.append(flat(rg, np.c_[x, y, z], np.where(town(x, y)[:, None], [[0, 0, 1.0]], N), size, lod))
    for q in range(L.RN):      # blown along the paved streets and swept together at the edges
        r0 = L.R0 + L.RW * q; full = L.Z0 - L.DZ * q; g = np.arange(-205, 25, 1.0); x, y = L.from_polar(r0 + 13, g)
        if W.near(np.c_[x, y, np.full(len(g), full)]).min() > 48: continue
        def street(x, y): r, a = L.polar(x, y); t = r - r0; e = np.minimum(np.abs(t - 10.95), np.abs(15.25 - t)); return np.where((t > 10.3) & (t < 15.4) & (L.in_town(a) > .97) & (L.river(x, y) > L.river_width(r) / 2 + .5), .17 + .83 * np.exp(-(e / .50) ** 1.5), 0)
        for x, y, d, size, lod in strew(rg, W, street, lambda x, y: np.full(len(x), full), lambda x, y: street(x, y) < .05):
            if lod < 2: out.append(flat(rg, np.c_[x, y, full + rg.uniform(.0, .014, len(x))], np.tile([0, 0, 1.0], (len(x), 1)), size, lod))
    out += roofs(rg, W, T)
    if out: q = join(out); q[4][:] = 1.9 + 2.4 * q[4]; F.W.link(F.solid('fallen', q)); print(f'  petals lying {sum(len(o[1]) for o in out) / 1e3:.0f}k faces', flush=True)
def roofs(rg, W, T, reach=28.0):
    """Petals on the tiles: looks up the tile copies the town part has laid near the camera and strews their upper faces."""
    out = []; tot = 0
    for ob in [o for c in bpy.data.collections if c.name.startswith('town') for o in c.objects if o.type == 'MESH' and 'inst' in o.modifiers]:
        me = ob.data; col = bpy.data.collections.get(f'{me.name}_protos')
        if col is None or 'i_pick' not in me.attributes: continue
        pr = sorted(col.objects, key=lambda o: o.name); tiles = [j for j, o in enumerate(pr) if 'tile' in o.data.name or 'thatch' in o.data.name]
        if not tiles: continue
        n = len(me.vertices); g = lambda a, k, t='value', d='f4': (b := np.empty(n * k, d), a.foreach_get(t, b))[0]; P = g(me.vertices, 3, 'co').reshape(-1, 3); pk = g(me.attributes['i_pick'].data, 1, 'value', 'i4'); near = W.near(P); w = np.isin(pk, tiles) & (near < reach) & W.seen(P, 4)
        if not w.any(): continue
        S = g(me.attributes['i_scale'].data, 3, 'vector').reshape(-1, 3); E = g(me.attributes['i_rot'].data, 3, 'vector').reshape(-1, 3)
        for j in np.unique(pk[w]):
            m = pr[j].data; m.calc_loop_triangles(); nt = len(m.loop_triangles); v = np.empty(len(m.vertices) * 3, 'f4'); m.vertices.foreach_get('co', v); v = v.reshape(-1, 3); f = np.empty(nt * 3, 'i4'); m.loop_triangles.foreach_get('vertices', f); f = f.reshape(-1, 3); a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; N = np.cross(b - a, c - a); up = np.where(N[:, 2] > 0, np.linalg.norm(N, axis=1), 0) * (N[:, 2] > .5 * np.linalg.norm(N, axis=1))
            if up.sum() == 0: continue
            i = np.nonzero(w & (pk == j))[0]; tr = np.min(np.hypot(P[i, 0, None] - T[None, :, 0], P[i, 1, None] - T[None, :, 1]) / T[None, :, 2], axis=1); per = np.minimum(up.sum() / 2 * S[i].prod(1) ** (2 / 3) * (12 + 88 * np.exp(-np.maximum(tr - .8, 0) * 1.6)) * np.clip((reach - near[i]) / 14, 0, 1), 400); i = np.repeat(i, rg.poisson(per)); q = len(i)
            if q == 0: continue
            k = rg.choice(nt, q, p=up / up.sum()); u = rg.random((q, 2)); fl = u.sum(1) > 1; u[fl] = 1 - u[fl]; p = a[k] + (b - a)[k] * u[:, :1] + (c - a)[k] * u[:, 1:]; cx, sx, cy, sy, cz, sz = (g_(E[i, ax]) for ax in range(3) for g_ in (np.cos, np.sin)); R = np.stack([np.stack([cy * cz, sx * sy * cz - cx * sz, cx * sy * cz + sx * sz], 1), np.stack([cy * sz, sx * sy * sz + cx * cz, cx * sy * sz - sx * cz], 1), np.stack([-sy, sx * cy, cx * cy], 1)], 1)
            p = np.einsum('nij,nj->ni', R, p * S[i]) + P[i]; no = unit(np.einsum('nij,nj->ni', R, unit(N)[k] / np.maximum(S[i], 1e-3))); ok = no[:, 2] > .5; d = W.near(p); tot += int(ok.sum())
            for lo, hi, size, lod in ((0, 5, .0165, 0), (5, 13, .0175, 1), (13, reach, .031, 1)):
                z = ok & (d >= lo) & (d < hi)
                if z.any(): out.append(flat(rg, p[z] + no[z] * .006, no[z], size, lod))
    print(f'  petals on roofs {tot}', flush=True); return out
def pools():
    """The canal's real surface, read from the water part's own meshes: {pool: f(r, u) -> height}. Its movement runs before ours, so petals ride the same waves."""
    out = {}
    for k in range(L.RN + 1):
        ob = next((o for o in bpy.data.objects if o.name.startswith(f'water_pool{k}') and o.type == 'MESH'), None)
        if ob is None: continue
        a, b = 58.6 if k == 0 else L.R0 + L.RW * k - .9, L.R0 + L.RW * k + L.RW - .95 if k < L.RN else 199.78; n = len(ob.data.vertices); nc = next((c for c, d in ((256, .05), (128, .09), (64, .22), (32, .5)) if n == c * (int((b - a) / d) + 1)), None)
        if nc is None: continue
        def f(r, u, me=ob.data, a=a, b=b, n=n, nc=nc):
            z = np.empty(n * 3, 'f4'); me.vertices.foreach_get('co', z); Z = z[2::3].reshape(-1, nc); i = np.clip((r - a) / (b - a), 0, 1) * (len(Z) - 1); j = np.clip((u + 1) / 2 * 255 / (256 // nc), 0, nc - 1); i0, j0 = np.minimum(i.astype(int), len(Z) - 2), np.minimum(j.astype(int), nc - 2); p, q = i - i0, j - j0
            return (Z[i0, j0] * (1 - q) + Z[i0, j0 + 1] * q) * (1 - p) + (Z[i0 + 1, j0] * (1 - q) + Z[i0 + 1, j0 + 1] * q) * p
        out[k] = f
    print(f'  petals ride {len(out)} real pools', flush=True); return out
def afloat(W, F, T):
    """Petals on the lake in drifting rafts, and riding down the canal."""
    rg = np.random.default_rng(41); n = 260000; X, Y = rg.uniform(-140, 110, n), rg.uniform(-160, -30, n); w = L.water_z(X, Y); k = w == L.WATER; X, Y = X[k], Y[k]; p = np.c_[X, Y, np.full(len(X), L.WATER)]; near = W.near(p); k = W.seen(p, .3) & (near < 140); X, Y, near = X[k], Y[k], near[k]
    if len(X):
        shore = np.exp(L.lake(X, Y) / 9.0); d = np.full(len(X), 1e9)
        for x, y, r, _ in T[np.hypot(T[:, 0] - L.LAKE[0], T[:, 1] - L.LAKE[1]) < 150]: d = np.minimum(d, np.hypot(X - x - 2, Y - y) / r)
        q = L.fbm(X / 9 + 3, Y / 4.5, 83, 4) + .55 * L.fbm(X / 1.3, Y / 1.0, 87, 3); k = rg.random(len(X)) < np.clip((q - .36 + .9 * shore + .8 * np.exp(-d)) * 1.7, 0, 1); X, Y, near = X[k], Y[k], near[k]; out = []
        for lo, hi, m, size, lod in ((0, 30, 9, .0170, 0), (0, 70, 9, .036, 1), (50, 140, 3 if W.shot != 'street' else 1, .12, 2)):
            j = np.nonzero((near >= lo) & (near < hi))[0]
            if not len(j): continue
            j = np.repeat(j, m); s = .30 if lod < 2 else .1; P = np.c_[X[j] + rg.normal(0, s, len(j)), Y[j] + rg.normal(0, s * .6, len(j)), L.WATER + .010 + rg.uniform(0, .012, len(j))]; P = P[L.water_z(P[:, 0], P[:, 1]) == L.WATER]; out.append(flat(rg, P, np.tile([0, 0, 1.0], (len(P), 1)), size, lod))
        if out: q = join(out); q[4][:] = 1.6 + 2.4 * q[4]; ob = F.W.link(F.solid('rafts', q)); W.tick.append(lambda fr: setattr(ob, 'location', (.045 * fr['t'] + .05 * math.sin(.5 * fr['t']), .012 * fr['t'], .004 * math.sin(1.1 * fr['t']))))
    LIP = np.array([L.R0 + L.RW * q + L.RW - .95 for q in range(L.RN)] + [199.78]); PL = np.array([float(L.level(L.R0 + L.RW * q + 3)) - .8 for q in range(L.RN)] + [12.2, L.WATER])      # where the canal pours over, and the level of each pool, as in the water part
    n = 64000; r0 = rg.uniform(62, 199, n); c = rg.integers(0, 2600, n); m = rg.random(n) < .62; r0 = np.where(m, rg.uniform(62, 199, 2600)[c] + rg.normal(0, .42, n), r0); u = np.clip(np.where(m, rg.uniform(-.9, .9, 2600)[c] + rg.normal(0, .045, n), rg.normal(0, .30, n) + .55 * L.noise(r0 / 3.1, r0 * 0, 91)), -.95, .95)      # most ride in loose rafts
    v = np.where(m, rg.uniform(1.05, 1.35, 2600)[c], rg.uniform(1.0, 1.4, n)) * (1 - .45 * np.abs(u) ** 3); s = rg.uniform(.7, 1.1, n); yaw = rg.uniform(0, 6.28, n); om = rg.normal(0, .7, n); ph = rg.uniform(0, 6.28, n); bob = np.where(rg.random(n) < .75, .035, .06); pool = pools(); tm = window(W) or 1.0
    def at(t):      # ride down the pools; near a lip a petal shrinks away into the white water and is born again below the fall
        r = r0 + v * (t - tm); q = np.clip(np.searchsorted(LIP, r), 0, len(LIP)); d = np.where(q < len(LIP), LIP[np.minimum(q, len(LIP) - 1)] - r, 9); e = np.where(q > 0, r - LIP[np.maximum(q - 1, 0)], 9); k = np.clip(d / .5, 0, 1) * np.clip((e - 1.6) / .9, 0, 1); a = L.river_angle(r) - np.degrees(u * L.river_width(r) / 2 / r); x, y = L.from_polar(r, a); z = PL[q] + bob + .012 * np.sin(2.3 * t + ph)
        for i, f in pool.items(): j = q == i; wd = L.river_width(r[j]); z[j] = f(r[j], -u[j] * wd / (wd + .44)) + .008
        return np.c_[x, y, z], k
    p, _ = at(tm); near = W.near(p); k = W.seen(p, 1.0) & (near < 80) & (rg.random(n) < np.interp(near, [7, 16, 80], [1, .22, .04])); far = ((near > 20) | (rg.random(n) < .3))[k]
    if k.sum() > 20:
        cupped = flat(rg, np.c_[rg.normal(0, .05, (9, 2)), rg.uniform(0, .012, 9)], np.c_[rg.normal(0, .3, (9, 2)), np.ones(9)], .026, 1)
        r0, u, v, s, yaw, om, ph, bob = (q[k] for q in (r0, u, v, s, yaw, om, ph, bob)); ob = W.instances('canal', [F.solid('raftpetal', petal(1, .0175), True), F.solid('raftclump', cupped, True)], p[k], s, yaw, far.astype(int), np.clip(rg.normal(.34, .12, len(s)), 0, .8)); free = window(W) is None
        def tick(fr): t = fr['t'] % 2.5 if free else fr['t']; q, f = at(t); W.move_instances(ob, q, np.c_[np.zeros((len(yaw), 2)), yaw + om * t], np.repeat((s * f)[:, None], 3, 1))
        W.tick.append(tick)
