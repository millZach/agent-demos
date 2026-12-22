"""Animals of the town and the shore, and what flies on lines: cats, dog, horses, small birds, butterflies, carp streamers, kites."""
from boats_beasts import *
import os
WIND = math.radians(22)      # the way the breeze blows, as the water has it
class Drop:
    """Finds the top of what other parts built, by a ray straight down. Falls back to the map."""
    def __init__(s): s.dg = None
    def __call__(s, x, y, z0, z1, parts=('town', 'terrain', 'castle')):
        sc = bpy.context.scene
        if s.dg is None: s.dg = bpy.context.evaluated_depsgraph_get()
        z = z0
        for _ in range(12):
            hit, p, n, i, ob, m = sc.ray_cast(s.dg, (float(x), float(y), float(z)), (0, 0, -1), distance=float(z - z1))
            if not hit: return None
            if ob.name.startswith(parts): return float(p[2]), np.array(n)
            z = p[2] - .004
        return None
    def look(s, name, t, sx, sy, far=70.0):
        """What the camera sees at screen place sx, sy: position, normal, object name."""
        import boats_birds as B; p, d = B.cam_frame(name, t)[0], unit(B.on_screen(name, t, sx, sy, 1.0) - B.cam_frame(name, t)[0]); sc = bpy.context.scene
        if s.dg is None: s.dg = bpy.context.evaluated_depsgraph_get()
        hit, q, n, _, ob, _ = sc.ray_cast(s.dg, tuple(map(float, p)), tuple(map(float, d)), distance=far); return (np.array(q), np.array(n), ob.name) if hit else None
    def sunny(s, p):
        from kit import SUN
        return not bpy.context.scene.ray_cast(s.dg, tuple(map(float, p)), tuple(map(float, SUN)), distance=120.0)[0]
    def skyline(s, name, t, xs):
        """Where the roofs meet the sky, for screen columns xs. Columns whose first thing is not a building are left out."""
        P = []
        for x in xs:
            lo = None
            for y in np.arange(.02, .80, .045):
                h = s.look(name, t, x, y)
                if h: lo = y; break
            if lo is None or lo < .03 or not h[2].startswith('town'): continue
            a, b = lo - .045, lo
            for _ in range(5):
                m = (a + b) / 2; g = s.look(name, t, x, m)
                if g: b, h = m, g
                else: a = m
            if not h[2].startswith('town'): continue
            top = s(h[0][0], h[0][1], h[0][2] + .5, h[0][2] - .4, ('town',)); P.append((h[0][0], h[0][1], top[0] if top else h[0][2]))
        return np.array(P, float).reshape(-1, 3)
    def ledge(s, name, t, xs, ys, near=(5.5, 17.0), known=None):
        """A sunlit stone or board edge in the picture, clear above and with a drop towards the camera: where a cat would lie. Best one, or None. known: a place that was found before; if it is still there and free, no search is made."""
        import boats_birds as B; C = B.cam_frame(name, t)[0]; best = None
        if known is not None:
            q = np.array(known, float); up = s(q[0], q[1], q[2] + .6, q[2] - .2, ('town', 'terrain', 'water', 'people', 'trees'))
            if up and abs(up[0] - q[2]) < .15 and up[1][2] > .8 and s.sunny((q[0], q[1], up[0] + .16)): q[2] = up[0]; return q, np.linalg.norm(q - C), unit((C - q) * (1, 1, 0))
        for x in xs:
            for y in ys:
                h = s.look(name, t, x, y, near[1])
                if not h or not h[2].startswith(('town', 'terrain', 'water')) or h[1][2] < .86: continue
                q = h[0]; d = np.linalg.norm(q - C)
                if d < near[0] or not s.sunny(q + (0, 0, .16)): continue
                e = unit((C - q) * (1, 1, 0)); f = q + e * .55; dn = s(f[0], f[1], q[2] + .3, q[2] - .7, ('town', 'terrain', 'water')); up = s(q[0], q[1], q[2] + .6, q[2] - .1, ('town', 'terrain', 'water', 'people', 'trees'))
                if dn or up is None or abs(up[0] - q[2]) > .05: continue
                if best is None or d < best[1]: best = (q, d, e)
        return best
def street(k, r, a): x, y = L.from_polar(r, a); return float(x), float(y), L.Z0 - L.DZ * k
# ---------------------------------------------------------------- cats and dog
def place_cat(W, mv, M, name, pose, kind, at, yaw, seed, near, walk=None):
    g, W8, rig, tn, hq = cat(pose, kind, seed, .0066 if near < 14 else .010, 20000 if near < 9 else 8000 if near < 16 else 1500); ob = g.mesh(W, name, M); V0 = g.arrays()[0].astype('f4'); ob.location, ob.rotation_euler = at, (0, 0, yaw); u = np.linspace(0, 1, tn[1] - tn[0]); r0 = V0[tn[0]]
    if walk: d, sp = np.array(walk[0], float), walk[1]; mv.add(ob, lambda t: (np.array(at) + d * sp * (t - walk[2]), (0, -math.atan2(d[2], math.hypot(d[0], d[1])), yaw))); mv.verts(ob, lambda t: tail_sway(rig.pose(V0, W8, walk_pose(sp * t / .34)), tn, .10 * math.sin(1.7 * t + seed), hq))
    else:
        dist = np.linalg.norm(V0[tn[0]:tn[1]] - V0[tn[0]:tn[0] + 12].mean(0), axis=1); w = ss(.12, .30, dist); hw = ss(.075, .035, np.linalg.norm((V0 - hq) * (1, 1, .9), axis=1) - .01) if pose == 'sit' else 0 * V0[:, 0]
        def move(t): V = V0.copy(); q = .5 + .5 * math.sin(1.1 * t + seed); V[tn[0]:tn[1], 1] += w * .035 * q; V[tn[0]:tn[1], 2] += w * .03 * max(math.sin(2.3 * t + seed), 0) ** 2; a = hw * (.42 * math.sin(.62 * t + seed)); c, s = np.cos(a), np.sin(a); X, Y = V[:, 0] - hq[0] + .03, V[:, 1]; V[:, 0], V[:, 1] = hq[0] - .03 + X * c - Y * s, X * s + Y * c; V[:, 2] += .0035 * math.sin(1.9 * t + seed) * np.clip(V0[:, 2] / .2, 0, 1); return V
        mv.verts(ob, move, False)
    return ob
def tail_sway(V, tn, a, hq): q = V[tn[0]:tn[1]]; o = q[:12].mean(0); w = np.clip((q[:, 2] - o[2]) / .22, 0, 1.2); q[:, 1] += a * w ** 1.5; V[tn[0]:tn[1]] = q; return V
def place_dog(W, mv, M, at, yaw, near):
    g, W8, rig, tl = dog(1, 44000 if near < 12 else 14000); ob = g.mesh(W, 'dog', M); V0 = g.arrays()[0].astype('f4'); ob.location, ob.rotation_euler = at, (0, 0, yaw)
    def move(t): V = rig.pose(V0, W8, {1: rot(0, .02 * math.sin(5.2 * t), 0), 2: rot(.14 * math.sin(.8 * t), .05 * math.sin(5.2 * t), .5 * math.sin(.55 * t + 1))}); V[tl[0]:tl[1], 1] += .035 * math.sin(11 * t) * np.clip((V0[tl[0]:tl[1], 2] - .12) / .12, 0, 1); return V
    mv.verts(ob, move, False)
def horses(W, mv, M, BM):
    """Cart horse waiting in its shafts, a pack horse grazing beside it."""
    x, y, yaw = 40.5, -42.6, 2.85; z = lambda a, b: float(L.height(a, b)); c, s = math.cos(yaw), math.sin(yaw); at = lambda f, l: (x + f * c - l * s, y + f * s + l * c)
    if W.near([(x, y, 10)])[0] > 240 or not W.seen([(x, y, 10)], 7)[0]: return
    near = W.near([(x, y, 10)])[0]; h = 24000 if near < 45 and W.seen([(x, y, 10)], 4).any() else 3000 if near < 110 else 600; G.lod = 0 if h > 9000 else 1 if near < 110 else 2; za, zb = z(*at(0, 0)), z(*at(2.1, 0)); pitch = -math.atan2(zb - za, 2.1); o = cart(1).mesh(W, 'cart', BM); o.location, o.rotation_euler = (x, y, za), (0, pitch, yaw)
    for i, (kind, p, hy, graze) in enumerate((('bay', at(2.15, 0), yaw, 0.0), ('grey', at(-2.6, -2.3), yaw + .8, 1.0))):
        g, W8, rig, tl = horse(kind, i + 2, h); V0 = g.arrays()[0].astype('f4'); zz = [z(p[0] + d * math.cos(hy), p[1] + d * math.sin(hy)) for d in (.42, -.62)]; ob = g.mesh(W, f'horse{i}', M); ob.location, ob.rotation_euler = (p[0], p[1], (zz[0] * .62 + zz[1] * .42) / 1.04), (0, -math.atan2(zz[0] - zz[1], 1.04), hy)
        if i: q = pack(3).mesh(W, 'pack', BM); q.location, q.rotation_euler = ob.location, ob.rotation_euler
        def move(t, V0=V0, W8=W8, rig=rig, tl=tl, i=i, graze=graze):
            n = graze * (1.02 + .05 * math.sin(.9 * t)) + (1 - graze) * (.10 + .10 * math.sin(.8 * t)); V = rig.pose(V0, W8, {1: rot(0, n, .10 * math.sin(.5 * t + i)), 2: rot(0, (-.35 * graze) + .10 * math.sin(1.7 * t + i), .12 * math.sin(.7 * t))}); q = V[tl[0]:tl[1]]; w = np.clip((1.08 - V0[tl[0]:tl[1], 2]) / .7, 0, 1); q[:, 1] += w ** 1.3 * (.16 * math.sin(1.9 * t + i) + .07 * math.sin(3.7 * t)); V[tl[0]:tl[1]] = q; return V
        mv.verts(ob, move, False)
    G.lod = 0
# ---------------------------------------------------------------- roof birds
class RoofBirds:
    """Birds sitting on ridges; those with a take-off time fly up and away in a burst."""
    def __init__(s, W, name, kind, M, pos, yaw, off, away, seed=0):
        """off: take-off time per bird (inf = stays). away: rough direction of flight (3,)."""
        rg = np.random.default_rng(seed); s.W, s.n = W, len(pos); s.p, s.y, s.o = np.asarray(pos, float), np.asarray(yaw, float), np.asarray(off, float); s.sc = rg.uniform(.92, 1.08, s.n); s.ph = rg.random(s.n); s.f = 6.2 if kind == 'pigeon' else 12.0; s.sp = 8.5 if kind == 'pigeon' else 7.0; a = np.asarray(away, float); s.d = unit(np.c_[a[0] + rg.normal(0, .30, s.n), a[1] + rg.normal(0, .30, s.n), a[2] + rg.normal(0, .13, s.n)]); s.w = rg.uniform(0, 6, s.n); s.k = rg.uniform(-.5, .5, s.n); s.nod = rg.random(s.n); s.fp = flyers(W, kind, M); s.sit = [small_bird(kind, False, j).mesh(W, f'{kind}_sit{j}', M, True) for j in range(2)]; s.up = .10 * (1 if kind == 'pigeon' else .44)
        s.a = W.instances(name + '_sit', s.sit, s.p, s.sc, s.yaws(0), np.arange(s.n) % 2); s.b = W.instances(name + '_fly', s.fp, s.p, s.sc, np.zeros((s.n, 3)), np.zeros(s.n)) if np.isfinite(s.o).any() else None; W.tick.append(s.tick)
    def yaws(s, t): j = np.floor(t * .8 + s.nod * 9); h = np.sin(j * 12.9 + s.w * 7) * .35; e = ss(0, .12, (t * .8 + s.nod * 9) % 1); h0 = np.sin((j - 1) * 12.9 + s.w * 7) * .35; return s.y + h0 + (h - h0) * e
    def tick(s, fr):
        t = fr['t']; q = np.clip(t - s.o, 0, None); go = t >= s.o; s.W.move_instances(s.a, s.p, np.c_[np.zeros((s.n, 2)), s.yaws(t)], np.repeat(np.where(go, 0, s.sc)[:, None], 3, 1))
        if s.b is None: return
        e = q - (1 - np.exp(-2.6 * q)) / 2.6; P = s.p + s.d * (s.sp * e)[:, None] + np.c_[-s.d[:, 1], s.d[:, 0], 0 * q] * (s.k * 1.6 * q ** 2 * .5)[:, None]; P[:, 2] += s.up + .75 * (1 - np.exp(-3.5 * q)) + .12 * np.sin(5 * q + s.w) * np.minimum(q, 1); h = np.arctan2(s.d[:, 1], s.d[:, 0]) + np.arctan(s.k * .25 * q); h0 = s.y + ((h - s.y + np.pi) % TAU - np.pi) * ss(0, .35, q); R = np.c_[.35 * np.sin(2.2 * q + s.w) * np.minimum(q, 1), -.75 * np.exp(-2.2 * q) - .12, h0]; s.W.move_instances(s.b, P, R, np.repeat(np.where(go, s.sc, 0)[:, None], 3, 1)); set_pick(s.b, ((q * s.f + s.ph) % 1 * 10).astype(int) % 10)
def ridge_points(drop, r, a0, a1, n, z0, seed, spread=.0, parts=('town',)):
    """Places along a line of roofs at radius r between two angles, standing on whatever the town built there."""
    rg = np.random.default_rng(seed); P = []
    for a in np.sort(rg.uniform(a0, a1, n)):
        best = None
        for dr in (np.linspace(-1.2, 1.2, 9) if spread == 0 else rg.normal(0, spread, 2)):      # the ridge is the highest spot across the roof
            x, y = L.from_polar(r + dr, a); h = drop(x, y, z0, z0 - 9, parts)
            if h and (best is None or h[0] > best[2]): best = (float(x), float(y), h[0])
        if best: P.append(best)
    return np.array(P).reshape(-1, 3)
# ---------------------------------------------------------------- butterflies and dragonflies
def fliers_at(W, mv, centre, n, seed, spread=(2.2, 1.6, .8), dragon=0, big=1.0, carry=None):
    """carry(t): a path the whole group follows; without it they stay about centre."""
    M = [painted(W, 'wing', .5, trans=.5, vary=.12, scale=300), painted(W, 'bug', .4, vary=.05)]; rg = np.random.default_rng(seed)
    for i in range(n):
        dr = i < dragon; g = G(seed + i); s = rg.uniform(.9, 1.15) * (big if not dr and i % 5 in (1, 4) else 1); col = [(.80, .78, .68), (.78, .62, .16), (.80, .79, .74), (.30, .44, .62), (.80, .52, .12)][i % 5]; wv = []
        if dr: g.tube([(.022, 0, 0), (.010, 0, .001), (-.004, 0, 0), (-.045, 0, .001)], (.004, .0045, .0022, .0016), 7, 1, col=(.42, .05, .02)); g.ball((.0245, 0, .001), (.0035, .0048, .0038), 8, 1, (.12, .03, .02)); sh = [((.010, .048, .0075), .10), ((.0, .046, .009), -.16)]
        else: g.tube([(.012, 0, 0), (.004, 0, .001), (-.016, 0, -.001)], (.0022, .0026, .0010), 6, 1, col=(.05, .04, .03)); [g.tube([(.012, 0, 0), (.022, e * .007, .004)], .0003, 3, 1, col=(.04, .03, .02)) for e in (1, -1)]; sh = [((.004, .032, .017), .42), ((-.004, .025, .017), -.55)]
        nb = sum(len(p['V']) for p in g.p)
        for e in (1, -1):
            for (x0, ln, wd), sw in sh:
                u, v = np.linspace(0, 1, 9), np.linspace(-1, 1, 7); hh = np.sqrt(np.clip(1 - ((u - .56) / .46) ** 2, 0, 1)) if not dr else np.interp(u, [0, .15, .7, .93, 1], [.3, .65, 1, .7, .1]); hh[0] = max(hh[0], .10); X = x0 + ln * u[:, None] * math.sin(sw) + wd * hh[:, None] * v[None]; Y = e * (.0025 + ln * u[:, None] * math.cos(sw)) * np.ones((1, 7)); edge = (u[:, None] > .80) | (np.abs(v)[None] > .9); c = np.where((edge if not dr else (u[:, None] > .80) & (u[:, None] < .9) & (v[None] > .2))[..., None], (.05, .04, .035) if i % 2 or dr else np.array(col) * .8, col if not dr else (.62, .56, .46)); g.add(np.stack([X, Y, 0 * X], -1), ring_faces(9, 7, False), None, 0, None, .5, c.reshape(-1, 3), True)
        ob = g.mesh(W, f'bug{seed}_{i}', M); V0 = g.arrays()[0].astype('f4'); a = rg.uniform(0, TAU, 6); w = rg.uniform(.7, 1.5, 3); c0 = np.array(centre) + rg.normal(0, 1, 3) * np.array(spread) * .6; f = rg.uniform(7, 9) if not dr else 24
        path = lambda t, a=a, w=w, c0=c0, dr=dr: c0 + (0 if carry is None else carry(t)) + np.array([(.7 * math.sin(w[0] * t + a[0]) + .16 * math.sin(3.4 * t + a[3])) * 1.2, .8 * math.sin(w[1] * t + a[1]) + .14 * math.sin(4.1 * t + a[4]), .30 * math.sin(w[2] * 1.3 * t + a[2]) + (.07 * math.sin(7.5 * t + a[5]) if not dr else .02 * math.sin(3 * t))])
        tg = np.arange(-1, 21.01, 1 / 15); pg = np.array([path(q)[:2] for q in tg]); dg = np.gradient(pg, axis=0); hg = np.unwrap(np.arctan2(dg[:, 1], dg[:, 0])); kn = np.exp(-.5 * (np.arange(-12, 13) / 4.5) ** 2); hg = np.convolve(np.pad(hg, 12, mode='edge'), kn / kn.sum(), 'valid')      # heading turned slowly: it would flip where the insect nearly stops
        def place(t, path=path, hg=hg, tg=tg, dr=dr): return path(t), (.25 * math.sin(2 * t), -.35 if not dr else 0, float(np.interp(t, tg, hg)))
        def flap(t, V0=V0, nb=nb, f=f, a=a, dr=dr): b = (.25 + .95 * math.sin(TAU * f * t * .5 + a[0])) if not dr else .30 * math.sin(TAU * 7.3 * t + a[0]); V = V0.copy(); Y = V0[nb:, 1]; V[nb:, 1] = Y * math.cos(b); V[nb:, 2] = np.abs(Y) * math.sin(b); return V
        ob.scale = (s,) * 3; mv.add(ob, place); mv.verts(ob, flap)
# ---------------------------------------------------------------- carp streamers
CARP = [((.025, .028, .035), (.60, .57, .50)), ((.42, .035, .03), (.66, .55, .42)), ((.035, .09, .24), (.62, .60, .55)), ((.06, .20, .12), (.62, .60, .50))]
def carp(k, ln, fine):
    """Cloth carp, mouth at the origin, body along +X. Returns rest verts (u, angle, radius), faces, colours."""
    n, m = ((30, 20), (52, 30), (112, 60))[fine]; u = np.linspace(0, 1, n); a = np.arange(m) * TAU / m; U, A = np.meshgrid(u, a, indexing='ij'); base, belly = np.array(CARP[k][0]), np.array(CARP[k][1]); s = np.sin(A); col = np.ones((n, m, 3)) * base; r = np.interp(u, [0, .05, .25, .6, .8, .88, 1], [.062, .070, .078, .056, .034, .036, .075]) * ln
    cu, ca = U * 17, A / TAU * 10; row = np.floor(cu); f1 = cu - row; f2 = (ca + .5 * (row % 2)) % 1 - .5; d = np.hypot(f1 - .02, f2 * 1.45); edge = (d > .60) & (d < .82); inn = d < .30; body = (U > .17) & (U < .82); col[body & edge] = belly * .95; col[body & inn] = base * 1.9 + .02; bl = (s < -.52) & (U > .06) & (U < .82); col[bl] = belly; g = np.hypot((U - .085) * 11, (np.abs(np.cos(A)) - .86) * 2.4) if False else np.hypot((U - .085) * 12, (np.arcsin(np.clip(s, -1, 1)) - .30) * 1.2); col[(g < .50) & (np.abs(s) < .95)] = (.72, .70, .64); col[g < .36] = (.02, .02, .02); col[g < .13] = (.65, .62, .55); col[U < .022] = (.70, .66, .55); gl = np.abs(U - .165 - .015 * np.cos(A * 2)) < .008; col[gl] = belly
    ray = (U > .83) & (np.sin(A * m / 2 + 1e-3 + np.pi / 4 * 0) > .2) & (((A / TAU * 10) % 1) < .4); col[ray] = belly * .9; return U, A, r, ring_faces(n, m), col.reshape(-1, 3)
def streamer_fn(U, A, r, ln, ph, wind, vol=1.0):
    n, m = U.shape; u = U[:, 0]
    def fn(t):
        gust = 1 + .18 * math.sin(.7 * t + ph) + .08 * math.sin(1.9 * t + 2 * ph); sag = -.24 * u ** 1.5 / gust; w1 = u ** 1.1 * (.060 * np.sin(TAU * (1.45 * u - 1.0 * t) + ph) + .025 * np.sin(TAU * (3.1 * u - 1.9 * t) + 2 * ph)); w2 = u ** 1.1 * (.045 * np.sin(TAU * (1.2 * u - .85 * t) + ph * 1.7)); C_ = np.stack([u * (1 - .05 * u), w1, sag + w2], 1) * ln; T, S, Up = frames(C_, (0, 0, 1)); breathe = 1 + .10 * np.sin(TAU * (2 * u - 1.6 * t) + ph) * u; fl = np.interp(u, [0, .5, .85, 1], [1, .92, .45, .16]); up = np.interp(u, [0, .5, .85, 1], [1, 1.05, 1.35, 1.75]); rr = r * breathe; fold = 1 + (.10 * u * np.sin(TAU * (4 * u - 2.4 * t))[:] )[:, None] * np.sin(3 * A); return (C_[:, None] + S[:, None] * (rr * fl)[:, None, None] * (np.cos(A) * fold)[..., None] + Up[:, None] * (rr * up)[:, None, None] * (np.sin(A) * fold)[..., None]).reshape(-1, 3)
    return fn
def carp_pole(W, mv, i, x, y, h, fine, sizes, M, BM):
    z = float(L.height(x, y)); g = G(i); t = np.linspace(0, 1, 26); P = np.c_[.10 * t ** 2 * math.cos(WIND), .10 * t ** 2 * math.sin(WIND), h * t]; bamboo(g, P, .055, .028, .42); g.ball((P[-1][0], P[-1][1], h + .10), .10, 14, COPPER)
    for k in range(3): q = k * TAU / 3 + i; g.tube([(.55 * math.cos(q), .55 * math.sin(q), 0), (0, 0, h * .42)], .010, 6, STRAW)
    ob = g.mesh(W, f'pole{i}', BM); ob.location = (x, y, z - .1); w = G(50 + i)      # arrow wheel spinning at the top
    for q in range(8): a = q * TAU / 8; c, s = math.cos(a), math.sin(a); w.beam((0, 0, 0), (0, .42 * c, .42 * s), .018, .018, (1, 0, 0), mi=WOOD, col=(.9, .85, .8)); w.slab([(.0, .27 * c - .06 * s, .27 * s + .06 * c), (.05, .27 * c + .06 * s, .27 * s - .06 * c), (.05, .42 * c + .06 * s, .42 * s - .06 * c), (.0, .42 * c - .06 * s, .42 * s + .06 * c)], .006, PAINT, [(.45, .04, .03), (.65, .6, .5)][q % 2])
    wo = w.mesh(W, f'wheel{i}', BM); wo.location = (x + P[-1][0] + .06, y + P[-1][1], z + h - .12); mv.add(wo, lambda t: ((x + P[-1][0] + .06 * math.cos(WIND), y + P[-1][1] + .06 * math.sin(WIND), z + h - .12), (3.1 * t + i, 0, WIND)))
    zz = h - .75; top = P[-1]
    for j, (k, ln) in enumerate(sizes):      # a windsock of five colours, then black, red and blue carp
        if k < 0: n, m = (44, 20) if fine == 2 else (16, 10); u = np.linspace(0, 1, n); A = np.arange(m) * TAU / m; U, A = np.meshgrid(u, A, indexing='ij'); F5 = np.array([(.03, .06, .20), (.42, .04, .03), (.62, .42, .06), (.66, .64, .58), (.03, .03, .035)]); col = F5[(A / TAU * 5).astype(int) % 5].reshape(-1, 3); r = np.interp(u, [0, 1], [.075, .055]) * ln; F = ring_faces(n, m); keep = ~((np.repeat(np.arange(n - 1), m) > n * .45) & (np.tile(np.arange(m), n - 1) % max(m // 5, 1) == 0)); F = F[keep]
        else: U, A, r, F, col = carp(k, ln, fine)
        fn = streamer_fn(U, A, r, ln, i * 2.1 + j * 1.3, WIND); q = raw_mesh(W, f'carp{i}_{j}', fn(0), F, None, M, None, True, dict(col=('FLOAT_COLOR', np.c_[col, np.ones(len(col))]), rn=('FLOAT', np.full(len(col), j * .17)), wc=('FLOAT_VECTOR', np.stack([U * ln, A * .1 * ln, 0 * U], -1).reshape(-1, 3)))); at = (x + top[0] * zz / h + .06, y + top[1] * zz / h, z + zz); q.location = at; mv.add(q, lambda t, at=at, j=j: (at, (0, 0, WIND + .10 * math.sin(.5 * t + j * .4 + i)))); mv.verts(q, fn, fine == 2); zz -= max(ln * .34, .75)
# ---------------------------------------------------------------- kites
def kite(W, mv, i, foot, up, dist, M, BM, kind=0, size=2.6):
    """Six-sided paper kite on bamboo spars, on a long line. foot: where the line is held."""
    g = G(i); h, w = size, size * .78; pts = np.array([(0, h / 2), (w / 2, h * .25), (w / 2, -h * .25), (0, -h / 2), (-w / 2, -h * .25), (-w / 2, h * .25)]); dk = W.near([(*foot[:2], up)])[0]; n = 76 if dk < 70 else 48 if dk < 170 else 28; a = np.linspace(-1, 1, n); Y, Z = np.meshgrid(a * w / 2, a * h / 2); lim = h / 2 - np.abs(Y) / (w / 2) * h * .25; Zc = np.clip(Z, -1, 1) * 1.0; Zc = Z / (h / 2) * lim; R = np.hypot(Y, Zc) / (w / 2); red, ink, paper, blue = (.42, .035, .025), (.025, .024, .028), (.70, .65, .54), (.04, .08, .21); c = np.ones((n, n, 3)) * paper
    if kind == 0: c[R < .52] = red; c[(np.abs(Zc) > h * .36)] = ink
    elif kind == 1: c[:] = red; c[(R < .62) & (R > .50)] = paper; [c.__setitem__(np.hypot(Y - .115 * w * math.cos(q), Zc - .115 * w * math.sin(q)) < .078 * w, paper) for q in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6)]
    elif kind == 2: k = np.floor((Zc / h + .5) * 5).astype(int); c[k % 2 == 0] = blue
    else: c[:] = ink; c[R < .58] = paper; c[R < .34] = red
    ed = np.abs(np.abs(Zc) - lim) < .03 * h; c[ed | (np.abs(Y) > .47 * w)] = np.array(ink) + .02; X = .10 * size * (Y / (w / 2)) ** 2; g.add(np.stack([X, Y, Zc], -1), grid(a, a, 0 * Y)[1], None, 0, np.stack([Zc, Y, 0 * Y], -1), None, c.reshape(-1, 3), True); s = [((-.02, 0, -h / 2 - .1), (-.02, 0, h / 2 + .1)), ((.10 * size - .02, -w / 2, h * .25), (.10 * size - .02, w / 2, h * .25)), ((.10 * size - .02, -w / 2, -h * .25), (.10 * size - .02, w / 2, -h * .25))]; g.tube(s[0], .012, 6, 1, col=(.45, .36, .18))
    for z in (.25, -.25): q = np.linspace(-1, 1, 13); g.tube(np.c_[.10 * size * q ** 2 - .02, q * w / 2, 0 * q + z * h], .010, 6, 1, col=(.45, .36, .18))
    for e in (1, -1):      # two paper tails
        u = np.linspace(0, 1, 40); g.add(np.stack([np.stack([.35 * u * h + .05 * np.sin(u * 14 + e), e * .12 * w + d + .07 * np.sin(u * 11 + e), -h / 2 - 1.5 * h * u], 1) for d in (-.04, .04)], 1), ring_faces(40, 2, False), None, 0, None, None, (.64, .60, .50) if e > 0 else red, True)
    ob = g.mesh(W, f'kite{i}', M); foot = np.array(foot, float); d = np.array([math.cos(WIND), math.sin(WIND)]); V0 = g.arrays()[0].astype('f4'); tail = V0[:, 2] < -h / 2 - .02
    def pos(t): b = WIND + .12 * math.sin(.32 * t + i * 1.9) + .05 * math.sin(.9 * t + i); e = up + 1.5 * math.sin(.45 * t + i * 2.2) + .4 * math.sin(1.3 * t + i); return foot + np.array([dist * math.cos(b), dist * math.sin(b), e])
    def place(t): p = pos(t); return p, (.16 * math.sin(.9 * t + i * 1.3), .62 + .06 * math.sin(1.1 * t + i), WIND + .16 * math.sin(.6 * t + i))
    def wave(t): V = V0.copy(); q = V0[tail]; k = (-h / 2 - q[:, 2]) / (1.5 * h); V[tail, 1] += .22 * k * np.sin(TAU * (1.3 * k - 1.1 * t) + i + np.sign(q[:, 1])); V[tail, 0] += .16 * k * np.sin(TAU * (1.0 * k - .9 * t) + i); return V
    mv.add(ob, place); mv.verts(ob, wave, False); m = 40; u = np.linspace(0, 1, m); near = W.near([pos(0)])[0]; r = np.clip(near * .00011, .0015, .012); lg = G(i); lg.tube(np.c_[u, 0 * u, 0 * u], r, 4, 1, False, col=(.62, .58, .48)); lo = lg.mesh(W, f'line{i}', M); an = np.arange(4) * TAU / 4
    def line(t): p = pos(t); P = foot + (p - foot) * u[:, None]; P[:, 2] -= .10 * dist * 4 * u * (1 - u) * .8; T, S, U_ = frames(P, (0, 0, 1)); return (P[:, None] + r * (S[:, None] * np.cos(an)[None, :, None] + U_[:, None] * np.sin(an)[None, :, None])).reshape(-1, 3)
    mv.verts(lo, line, False)

def build(W, mv):
    sh = W.shot; M = beast_mats(W); BM = [bpy.data.materials['boats_' + k] for k in ('hull', 'dry', 'bamboo', 'straw', 'copper', 'paper', 'redpaper', 'paint', 'bilge', 'shoji', 'roof', 'lacquer')]; drop = Drop(); BI = [feather_mat_(W), painted(W, 'horn', .3, bumps=.05, scale=200)]
    if os.environ.get('PARADE'): return parade(W, mv, M, BM, BI)
    cloth = [painted(W, 'streamer', .8, trans=.42, vary=.08, scale=30, bumps=.3)]; paper = [painted(W, 'kitepaper', .8, trans=.45, vary=.08, scale=14, bumps=.15), painted(W, 'cord', .8)]
    # carp streamers stand beside the thatched houses of the village
    H = L.houses(); v = np.flatnonzero((H['kind'] == 2) & (H['x'] > 62) & (H['x'] < 200)); P = []
    for j in v:
        for q in (.0, 1.2, -1.2, 2.4): 
            r = H['w'][j] * .62 + 2.4; x, y = H['x'][j] + r * math.cos(H['yaw'][j] + q), H['y'][j] + r * math.sin(H['yaw'][j] + q)
            if min(np.hypot(H['x'] - x, H['y'] - y) - H['w'] * .62) > 1.3 and L.lake(x, y) > 3 and L.outfall(x, y) > 3 and all(math.hypot(x - a, y - b) > 24 for a, b in P) and min(np.hypot(L.trees()['x'] - x, L.trees()['y'] - y)) > 3.2: P.append((float(x), float(y))); break
    for i, (x, y) in enumerate(P[:7]):
        d = W.near([(x, y, 18)])[0]
        if d < 420 and (d < 40 or W.seen([(x, y, 16)], 9)[0]): carp_pole(W, mv, i, x, y, [10.5, 9.2, 11.5, 9.8, 10.8, 9.4, 11][i], 2 if d < 50 else 1 if d < 125 else 0, [[(-1, 2.6), (0, 4.2), (1, 3.4), (2, 2.5)], [(-1, 2.0), (0, 3.4), (1, 2.6)], [(-1, 3.0), (0, 4.8), (1, 3.8), (2, 2.9), (3, 2.1)]][i % 3], cloth, BM)
    for i, (x, y, up, dist, k, s) in enumerate(((93, -84, 34, 26, 0, 2.8), (118, -104, 42, 30, 1, 2.5), (139, -88, 30, 24, 2, 2.6), (101, -128, 38, 30, 3, 2.8), (132, -128, 47, 34, 0, 2.4), (-118, -128, 36, 28, 1, 2.6), (-150, -96, 44, 30, 2, 2.6))):
        if W.near([(x, y, 45)])[0] < 460 and W.seen([(x, y, 15 + up / 2)], 30)[0]: kite(W, mv, i, (x, y, float(L.height(x, y)) + 1.35), up, dist, paper, BM, k, s)
    horses(W, mv, M, BM)
    if sh == 'picnic':      # butterflies that fly along with the camera: standing still they would only be streaks at this pace
        import boats_birds as B; T0 = [q for q in L.SHOTS if q[0] == 'picnic'][0][1] / L.FPS
        for j, (a, b, d, n) in enumerate((((.86, .56), (.40, .47), 3.1, 5), ((.10, .60), (.44, .50), 3.9, 3))):      # screen place at the start and the end of the shot, distance
            go = lambda t, a=a, b=b, d=d: B.on_screen('picnic', t, a[0] + (b[0] - a[0]) * (t - T0) / 2.5, a[1] + (b[1] - a[1]) * (t - T0) / 2.5, d)
            fliers_at(W, mv, go(T0), n, 7 + 24 * j, (.45, .45, .22), 0, 1.7, lambda t, go=go: go(t) - go(T0))      # the yellow and orange ones are swallowtails, 11 cm across
    if sh == 'lake': o = L._path(L.SHOTS[1][3], .30); fliers_at(W, mv, (o[0] + 1.0, o[1] + 4.2, 9.1), 4, 51, (1.5, 1.2, .3), 4)
    if sh == 'street': street_life(W, mv, M, BI, drop)
    if sh == 'canal': canal_life(W, mv, M, BI, drop)
def feather_mat_(W):
    import boats_birds; return boats_birds.feather_mat(W)
def street_life(W, mv, M, BI, drop):
    P = ridge_points(drop, 158.4, -114, -98.5, 34, 36, 5); n = len(P); print('boats: pigeons on street ridges', n); rg = np.random.default_rng(8)
    if n: a = np.degrees(np.arctan2(P[:, 1] - L.C[1], P[:, 0] - L.C[0])); off = np.where(rg.random(n) < .75, 5.75 + (a + 98.5) * -.055 + rg.uniform(0, .25, n), np.inf); RoofBirds(W, 'pigeons', 'pigeon', BI, P - (0, 0, .006), np.radians(a) + rg.choice([0, math.pi], n) + rg.normal(0, .3, n), off, (-.75, .15, .62), 3)
    Q = ridge_points(drop, 145.9, -108, -92, 26, 40, 6, .25); n = len(Q)
    print('boats: sparrows on lower ridges', n)
    if n: RoofBirds(W, 'sparrows', 'sparrow', BI, Q - (0, 0, .003), rg.uniform(0, TAU, n), np.where(rg.random(n) < .5, rg.uniform(5.9, 7.2, n), np.inf), (-.3, -.75, .4), 4)
    k = L.Z0 - L.DZ * 4
    def eave(a):
        """A place on the low tiled roof over the shop fronts, a little in from its edge."""
        H = []
        for r in np.arange(148.0, 144.4, -.12):
            x, y = L.from_polar(r, a); h = drop(x, y, k + 3.95, k + 2.2, ('town',))
            if h and h[1][2] > .7: H.append((float(x), float(y), h[0], h[1], r))
        if not H: return None
        q = [e for e in H if H[0][4] - .55 <= e[4] <= H[0][4] - .25] or H[:1]; return max(q, key=lambda e: e[2] - .4 * (H[0][4] - e[4]))
    for name, pose, kind, a, yaw, seed, walk in (('cat0', 'loaf', 'red', -96.7, -38, 1, 0), ('cat1', 'sit', 'calico', -98.0, -55, 2, 0), ('cat2', 'walk', 'kiji', -101.2, 0, 3, 1)):
        h = eave(a); print('boats:', name, 'on the eave at' if h else 'found no eave', h and np.round(h[:3], 2))
        if not h: continue
        p = (h[0], h[1], h[2] - .012); d = np.array([-math.sin(math.radians(a)), math.cos(math.radians(a)), 0]); yw = math.atan2(d[1], d[0]) if walk else math.radians(yaw)
        ob = place_cat(W, mv, M, name, pose, kind, p, yw, seed, W.near([p])[0], (d, .42, 6.6) if walk else None)
        if not walk: ob.rotation_euler = lean(h[3], yw, .85 if pose == 'loaf' else .45)
    x, y = 12.7, -12.75; h = drop(x, y, k + 1.0, k - .6, ('town', 'terrain')); p = (x, y, h[0] if h else k); print('boats: dog at', p, bool(h)); place_dog(W, mv, M, p, math.radians(22), W.near([p])[0])
def lean(n, yaw, much):
    """Euler angles that stand something on a slope with normal n, facing yaw; much: 0 upright, 1 square to the slope."""
    z = np.array([0, 0, 1.0]) * (1 - much) + np.array(n) * much; z /= np.linalg.norm(z); f = np.array([math.cos(yaw), math.sin(yaw), 0]); x = f - z * (f @ z); x /= np.linalg.norm(x); y = np.cross(z, x); return math.atan2(y[2], z[2]), -math.asin(x[2]), math.atan2(x[1], x[0])
def canal_life(W, mv, M, BI, drop):
    import boats_birds as B; rg = np.random.default_rng(9); T = [q for q in L.SHOTS if q[0] == 'canal'][0][1] / L.FPS
    for k, (xs, f, side) in enumerate(((np.linspace(.03, .36, 10), 26, 1), (np.linspace(.66, .97, 10), 26, -1))):      # pigeons along the roof line, on both sides of the water
        t = T + f / L.FPS; P = drop.skyline('canal', t, xs + rg.uniform(-.008, .008, len(xs))); n = len(P); print('boats: canal skyline', k, 'birds', n)
        if not n: continue
        _, F, R, *_ = B.cam_frame('canal', t); aw = F * .55 + R * .60 * side; RoofBirds(W, f'canal{k}', 'pigeon', BI, P - (0, 0, .006), rg.uniform(0, TAU, n), np.where(rg.random(n) < .72, T + .35 + .5 * k + rg.uniform(0, .9, n), np.inf), (aw[0], aw[1], .52), 30 + k)
    q = np.array([(0, 0, 0), (.055, .05, 1.5), (-.06, .035, .8), (.10, -.045, 3.0), (-.03, -.07, 2.4), (.045, .12, .4), (-.115, -.03, 3.4), (.155, .035, 4.2), (.02, -.13, 5.0)]); n = len(q); ph = rg.random(n); wo = rg.uniform(0, TAU, n)      # a flock climbing with the camera, near enough to see the feathers
    def up(t):
        u = np.clip((t - T) / 2.5, -.1, 1.1); P = np.array([B.on_screen('canal', t, .27 + .36 * u + a * (1 + .5 * u) + .012 * math.sin(1.7 * t + w), .50 - .27 * u + b * (1 + .4 * u) + .014 * math.sin(2.1 * t + 2 * w), 14.5 + 3.5 * u + c) for (a, b, c), w in zip(q, wo)]); return P
    def turn_(t): v = (up(t + .05) - up(t - .05)) / .1; return np.c_[.22 * np.sin(1.9 * t + wo), -.75 * np.arctan2(v[:, 2], np.hypot(v[:, 0], v[:, 1])), np.arctan2(v[:, 1], v[:, 0])]
    pick = lambda t: np.where(np.sin(1.3 * t + wo * 3) > -.82, ((t * 6.2 + ph) % 1 * 10).astype(int) % 10, 10); fl = W.instances('canalup', flyers(W, 'pigeon', BI), up(T), rg.uniform(.94, 1.06, n), turn_(T), pick(T))
    W.tick.append(lambda fr: (W.move_instances(fl, up(fr['t']), turn_(fr['t'])), set_pick(fl, pick(fr['t']))))
    for i, (f, xs, ys, pose, kind, turn, known) in enumerate(((14, np.linspace(.05, .36, 14), np.linspace(.60, .80, 26), 'sit', 'calico', .5, (-53.66, -31.15, 16.06)), (12, np.linspace(.68, .97, 14), np.linspace(.62, .80, 24), 'loaf', 'red', -1.1, (-45.83, -35.06, 15.95)), (44, np.linspace(.04, .96, 18), np.linspace(.62, .90, 18), 'loaf', 'kiji', .9, (-44.31, -10.51, 24.88)))):
        h = drop.ledge('canal', T + f / L.FPS, xs[::2], ys[::2], (5.5, 20.0), known); print('boats: canal cat', i, 'at' if h else 'found nowhere', h and (np.round(h[0], 2), round(h[1], 1)))
        if h: p = h[0] - h[2] * .10 - (0, 0, .006); place_cat(W, mv, M, f'cat{i}', pose, kind, tuple(p), math.atan2(h[2][1], h[2][0]) + turn, i + 4, W.near([p])[0])
def parade(W, mv, M, BM, BI):
    """Test row, only with PARADE set: every animal side by side on a floor in the air."""
    z = 400.0; g = G(0); g.slab([(-8, -8, z), (12, -8, z), (12, 8, z), (-8, 8, z)], .1, WOOD); g.mesh(W, 'floor', BM)
    for i, (p, k) in enumerate((('sit', 'calico'), ('loaf', 'red'), ('walk', 'kiji'), ('sit', 'tux'))): place_cat(W, mv, M, f'cat{i}', p, k, (.6 * i, 0, z), -1.2, i, 2, ((0, 0, 0), .45, 0) if p == 'walk' else None)
    place_dog(W, mv, M, (2.7, 0, z), -1.2, 2); BB = [small_bird(k, False, 1).mesh(W, f'b{k}', BI) for k in ('pigeon', 'sparrow')]
    for j, b in enumerate(BB): b.location = (-.6 - .35 * j, 0, z); b.rotation_euler = (0, 0, -.6)
    F = flyers(W, 'pigeon', BI) ; W.instances('fl', F, [(-.9 + .45 * (j % 6), .9, z + .3 + .5 * (j // 6)) for j in range(11)], 1, np.full(11, -.9), np.arange(11))
    for i, kd in enumerate(('bay', 'grey')): h, *_ = horse(kd, i); o = h.mesh(W, f'horse{i}', M); o.location = (-1 + 3.2 * i, 4.5, z); o.rotation_euler = (0, 0, -.5 - .6 * i)
    o = cart(1).mesh(W, 'cart', BM); o.location = (6.5, 4, z); o.rotation_euler = (0, 0, -2.2)
