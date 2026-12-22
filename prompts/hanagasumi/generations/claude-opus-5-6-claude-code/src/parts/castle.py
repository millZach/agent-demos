"""Part `castle`: landmark buildings, gates and bridges. Geometry in castle_*.py, all built with numpy; detail is picked per shot from how many pixels a metre fills."""
from kit import *
import castle_geo as G, castle_mats as M, castle_keep as K, castle_pagoda as P, castle_temple as T, castle_gates as Q, castle_bridges as R, castle_flags as FL, castle_roof as F, castle_flightwall as FW

def build(W):
    mt = M.mats(W); px = 1920 * W.lens / 36
    def lod(p, rad=0.0, fine=13.0, mid=4.0):
        """0 fine, 1 middle, 2 light, from the pixels per metre at the closest moment; light when it is never in the picture."""
        p = np.atleast_2d(np.asarray(p, float)); d = np.maximum(W.near(p) - rad, .5); s = px / d; return np.where(~W.seen(p, rad), 2, np.where(s > fine, 0, np.where(s > mid, 1, 2)))
    def backs(at, rad, zs):
        """Which sides of a model no camera of this shot can look at: 2 = light sheet will do, 1 = seen edge-on. Every roof slope is taken as gentle as it gets, so this errs on the side of detail."""
        o = {}
        for k, (nx, ny) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))): p = np.array([(at[0] + nx * rad * q, at[1] + ny * rad * q, at[2] + z) for z in zs for q in (.4, .8)]); d = np.asarray(W.cams)[None, ::3] - p[:, None]; s = ((d @ np.array([nx * .42, ny * .42, .9])) / np.linalg.norm(d, axis=-1)).max(); o[k] = 2 if s < -.05 else 1 if s < .06 else 0
        return o
    def one(name, fn, at, yaw=0.0, rad=0.0, zc=0.0, force=None, zs=None, **k):
        F.VIEW.update(back=backs(at, rad, zs) if zs else {}, px=float((px / np.maximum(W.near((at[0], at[1], at[2] + zc)) - rad, .5))[0]))
        l = int(lod((at[0], at[1], at[2] + zc), rad)[0]) if force is None else force; a = G.Acc(abs(hash_(name)) % 9973); r = fn(a, l, **k); a.emit(W, name, mt, at=at, yaw=yaw); F.VIEW.update(back={}, px=px / 60); return r, l
    hash_ = lambda s: sum((i + 1) * ord(c) for i, c in enumerate(s)); hz = lambda x, y: float(L.height(x, y)); cx, cy = map(float, L.C)
    # ---- castle hill
    one('keep', lambda a, l: K.keep(a, l), (cx, cy, 0), rad=18, zc=118, zs=(102, 112, 121, 128, 133))
    def many(name, fn, at, yaw, rad, zc, nk=2):
        """Copies of one model, each drawn at the detail its place needs."""
        at = np.asarray(at, float); l = lod(at + (0, 0, zc), rad); yaw = np.asarray(yaw, float); ti = np.random.default_rng(hash_(name)).random(len(at))
        for q in np.unique(l): a = G.Acc(hash_(name)); fn(a, int(q)); ob = a.emit(W, f'{name}{q}', mt, proto=True); m = l == q; W.instances(f'{name}{q}', [ob], at[m], 1.0, yaw[m], tint=ti[m])
    t = np.array(K.TURRETS); many('turret', K.turret, t[:, :3] + (cx, cy, 0), t[:, 3] * np.pi / 2, 6, 5); one('gatehouse', K.gatehouse, (cx + K.GATES[0][0], cy + K.GATES[0][1], 65.0), rad=7, zc=5)
    many('smallgate', K.smallgate, [(cx + x, cy + y, z) for x, y, z, _ in K.GATES[1:]] + [(cx + 64.6 * math.cos(math.radians(L.GRAND_STAIR)), cy + 64.6 * math.sin(math.radians(L.GRAND_STAIR)), 52.0)], [0, 0, math.radians(L.GRAND_STAIR + 90)], 4, 3)
    def flights(a, l):
        for f in K.FLIGHTS: K.flight(a, f, l)
        K.landing(a, K.FLIGHTS[0], l)
    one('flights', flights, (cx, cy, 0), rad=30, zc=60); FW.flightwalls(W, K.FLIGHTS); wp, wy, wl = [], [], []
    for q, z, gate in ((49.35, 65.0, 0), (36.35, 78.0, 1), (23.35, 92.0, 2)):
        x, y, a, s = K.ringwalk(q, 1.98); gx, gy, _, gw = K.GATES[gate]; ok = ~((np.abs(x - gx) < gw + .9) & (np.abs(y - gy) < 5)); d = np.min([np.maximum(np.abs(x - u[0]) - 3.0, np.abs(y - u[1]) - 2.8) for u in K.TURRETS], 0); ok &= d > .1; wp.append(np.c_[x + cx, y + cy, np.full(len(x), z)][ok]); wy.append(a[ok]); wl.append(np.full(ok.sum(), s / 1.98))
    wp, wy, wl = np.vstack(wp), np.concatenate(wy), np.concatenate(wl); l = lod(wp + (0, 0, 1), 1); rg = np.random.default_rng(41)
    for q in np.unique(l): pr = [K.wallpiece(int(q), 2.0, k).emit(W, f'wall{q}_{k}', mt, proto=True) for k in range(3)]; m = l == q; n = int(m.sum()); W.instances(f'walls{q}', pr, wp[m], np.c_[wl[m], np.ones(n), np.ones(n)], wy[m], rg.integers(0, 3, n), rg.random(n))
    if W.seen([(cx, cy - 40, 74)], 40)[0]: FL.banners(W, mt, (cx, cy), True)
    # ---- pagodas, with wind bells that sway
    tx, ty, tz = float(L.TEMPLE[0]), float(L.TEMPLE[1]), L.TEMPLE_Z; bells = []
    r, l0 = one('pagoda', lambda a, l: P.pagoda(a, 5, l), (tx, ty + 8, tz), rad=9, zc=22, zs=(6, 13, 20, 27, 34)); bells.append(r + (tx, ty + 8, tz)); ix, iy, iz = map(float, L.ISLETS[0][:3]); r3, l3 = one('pagoda3', lambda a, l: P.pagoda(a, 3, l), (0, 0, 0), rad=8, zc=0, force=int(lod((ix, iy, iz + 15), 9)[0])); ob = bpy.data.objects['castle_pagoda3']; ob.location = (ix, iy, iz); ob.scale = (.865,) * 3; bells.append(r3 * .865 + (ix, iy, iz))
    B = np.vstack(bells); bs = np.r_[np.full(len(bells[0]), 1.0), np.full(len(bells[1]), .865)]
    if (px / W.near(B)).max() > 6:
        bo = W.instances('bells', [P.bell(0).emit(W, 'bell', mt, proto=True)], B, bs, np.zeros((len(B), 3)), tint=np.random.default_rng(4).random(len(B))); ph = np.random.default_rng(6).uniform(0, 6.28, (len(B), 3))
        def sway(fr): t = fr['t']; g = .6 + .4 * np.sin(.9 * t + B[:, 0] * .15); W.move_instances(bo, rot=np.c_[(.10 * np.sin(2.9 * t + ph[:, 0]) + .05) * g, (.09 * np.sin(2.5 * t + ph[:, 1]) - .04) * g, .5 * np.sin(1.3 * t + ph[:, 2])])
        W.tick.append(sway); sway(dict(t=0.0))
    # ---- temple grounds
    _, lh = one('hall', T.hall, (tx + 16.5, ty - 10.8, tz), rad=12, zc=9, zs=(5, 9, 13)); bpy.data.objects['castle_hall'].scale = (.93,) * 3      # a mapped cherry stands at its south-east corner, so it is drawn in a little
    if lh < 2:
        for i, x in enumerate((-5.2, 0.0, 5.2)): q = bpy.data.lights.new(f'hall{i}', 'POINT'); q.energy, q.color, q.shadow_soft_size = 95, (1, .60, .30), .35; o = bpy.data.objects.new(q.name, q); o.location = (tx + 16.5 + x, ty - 11.6, tz + 3.7); W.link(o)
    d = L.TORII_PATH[-1] - L.TORII_PATH[-2]; d = d / np.hypot(*d); gp = L.TORII_PATH[-1] + d * 6.5; gy = math.atan2(d[1], d[0]) - math.pi / 2; one('templegate', T.templegate, (*map(float, gp), max(hz(*gp), 61.2)), gy, rad=6, zc=5)
    one('belltower', T.belltower, (tx + 9.5, ty + 21.5, tz), .35, rad=4, zc=4); one('burner', T.burner, (tx, ty - 8.6, tz), 0, rad=2, zc=2)
    pv = lambda a, l: (T.paving(a, [gp + d * 3.4, (tx - .4, ty - 21), (tx, ty + 1.2)], 3.2, 1), T.paving(a, [(tx + 1.6, ty - 24), (tx + 9, ty - 25), (tx + 16.5, ty - 24), (tx + 16.5, ty - 20.0)], 2.4, 2)); one('paving', pv, (0, 0, tz), rad=20)
    # ---- stone lanterns: temple ways, pagoda corners, shrine islands, both ends of the shrine bridge, hill gates
    la = [(tx + s * 2.7 + (.4 if y < ty - 12 else 0) * -1, y, tz) for y in np.arange(ty - 27, ty - 7, 4.2) for s in (-1, 1)] + [(tx + a, ty + 8 + b, tz) for a in (-8.3, 8.3) for b in (-8.3, 8.3) if not (a > 0 and b < 0)] + [(tx + 16.5 + s * 4.4, ty - 22.4, tz) for s in (-1, 1)]; sx, sy = map(float, L.SHRINE_ISLET); la += [(sx - 6.6, sy + s * 2.4, 9.8) for s in (-1, 1)] + [(-133.4, -86.7 + s * 2.6, None) for s in (-1, 1)]
    hx, hy, htz = map(float, L.ISLETS[1][:3]); la += [(hx + s * 2.4, hy - 6.5 - 4 * i, htz) for i in (0, 1, 2) for s in (-1, 1)]; ex, ey, ez = map(float, L.ISLETS[2][:3]); p0, p1 = L.TORII_PATH[0], L.TORII_PATH[1]; e = (p1 - p0) / np.hypot(*(p1 - p0)); nn = np.array([-e[1], e[0]]); la += [(*(p0 - e * 1.2 + nn * s * 2.9), None) for s in (-1, 1)]
    la = np.array([(x, y, hz(x, y) if z is None else z) for x, y, z in la]); ly = np.random.default_rng(8).uniform(-.15, .15, len(la)); l = lod(la + (0, 0, 1), 1)
    for q in np.unique(l): m = l == q; n = int(m.sum()); rq = np.random.default_rng(9 + q); W.instances(f'lanterns{q}', [T.lantern(min(int(q), 1), k).emit(W, f'lantern{q}_{k}', mt, proto=True) for k in range(2)], la[m], rq.uniform(.92, 1.1, n), ly[m], rq.integers(0, 2, n), rq.random(n))
    # ---- shrines and red gates
    one('shrine_lake', T.shrine, (sx + 1.6, sy, 9.8), -math.pi / 2, rad=3, zc=2); one('shrine_sky', T.shrine, (hx, hy, htz), 0, rad=3, zc=2); X, Y, yaw = L.WATER_TORII; one('watergate', Q.watergate, (X, Y, L.WATER), math.radians(yaw), rad=11, zc=8)
    def gate(name, at, yaw, h, w, big, rope, seed): l = min(int(lod((at[0], at[1], at[2] + h / 2), h / 2, 16, 5)[0]), 1); Q.torii(l, seed, h, w, True, big, rope).emit(W, name, mt, at=at, yaw=yaw)
    gate('gate_isle', (ex - 1.5, ey - 6.5, ez), math.radians(18), 6.4, 2.35, 1.75, True, 11); gate('gate_islet', (sx - 7.6, sy, 9.8), math.pi / 2, 3.9, 1.5, 1.05, True, 12); gate('gate_sky', (hx, hy - 17, htz), 0.0, 4.8, 1.9, 1.3, True, 13)
    # ---- the tunnel of gates up to the temple
    S = np.r_[0, np.cumsum(np.hypot(*np.diff(L.TORII_PATH, axis=0).T))]; s = np.arange(1.0, S[-1] - .3, 1.32); rg = np.random.default_rng(12); s = s + rg.normal(0, .07, len(s)); xy = np.c_[np.interp(s, S, L.TORII_PATH[:, 0]), np.interp(s, S, L.TORII_PATH[:, 1])]; f = np.c_[np.interp(s + 3, S, L.TORII_PATH[:, 0]) - np.interp(s - 3, S, L.TORII_PATH[:, 0]), np.interp(s + 3, S, L.TORII_PATH[:, 1]) - np.interp(s - 3, S, L.TORII_PATH[:, 1])]; at = np.c_[xy, [hz(*p) for p in xy]]; l = np.minimum(lod(at + (0, 0, 2), 2, 16, 5), 1); n = len(s); yaw = np.arctan2(f[:, 1], f[:, 0]) - math.pi / 2 + rg.normal(0, .02, n); sc = np.c_[rg.uniform(.96, 1.04, n), rg.uniform(.9, 1.15, n), rg.uniform(.93, 1.07, n)]; pk = rg.integers(0, 6, n); ti = rg.random(n); rot = np.c_[rg.normal(0, .009, (n, 2)), yaw]
    for q in np.unique(l): m = l == q; W.instances(f'tunnel{q}', [Q.torii(int(q), 20 + k, 4.25 + .06 * k, 1.92).emit(W, f'tunnel{q}_{k}', mt, proto=True) for k in range(6)], at[m], sc[m], rot[m], pk[m], ti[m])
    # ---- bridges
    for i, B_ in enumerate(L.bridges()):
        a, b, ln, yaw = R.span(B_); c = (a + b) / 2; l = int(lod(c + (0, 0, 1), ln / 2 if B_['kind'] != 'long' else 20)[0]); g = G.Acc(200 + i); R.bridge(g, B_, l); g.emit(W, f'bridge{i}_{B_["kind"]}', mt, at=tuple(a), yaw=yaw)
    for ob in W.cols[W.part].objects:
        if ob.type == 'MESH' and len(ob.data.polygons) > 20000: print(f'   {ob.name}: {len(ob.data.polygons) / 1e3:.0f} k faces', flush=True)
    # the drawing distance of paper lamps: they glow but light nothing by themselves, which keeps noise down
