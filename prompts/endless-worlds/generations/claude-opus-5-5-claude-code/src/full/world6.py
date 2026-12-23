"""World 6: the Treetop Cities. Wood and leaves in w6_tree, town parts in w6_kit, the plan in w6_land, the flower in w6_flower, air and materials in w6_mats.
W6_SET="sun_w=9,..." (environment) overrides the look; W6_SKIP=towns,green,flower,far leaves things out."""
import time as _time
import mathutils
import w6_mats, w6_flower
from w6_land import *
import w6_land
ENV = os.environ.get; SKIP = set(ENV('W6_SKIP', '').split(','))
LOOK = dict(horizon='cfd3b6', haze_len=90, haze_max=.7, sky='clear', sky_rot=1.2, sky_strength=.55, sky_tint=(.95, 1.02, .98), sun_dir=(50, -101), sun=(1, .86, .64), sun_w=12.5, aperture=.0030, exposure=.34)
RAD = dict(pod=5, hut=5, hall=10, channel=3, mill=4, pavilion=4, terrace=26, leafs=2.5, clump=10, farclump=10, fillclump=10, vine=1.5, nest=3, lift=5, stall=2.5, dye=4, loom=3, swing=2, segment=3)

def segment():
    """Two metres of ring deck, 5.5 m deep, with its braces and rail. The trunk is at -x."""
    g = Geo(11); [g.add(box(x - .20, x + .20, -1.02, 1.02, -.07, g.rng.uniform(-.008, .01)), 'plank', rnd=g.rng.random()) for x in np.arange(-2.55, 2.8, .42)]; [g.add(box(-3.4, 2.7, y - .09, y + .09, -.36, -.07), 'timber', rnd=.3) for y in (-.6, .6)]; g.add(rod([2.2, 0, -.3], [-3.0, 0, -4.6], .16, 6), 'timber', rnd=.5); g.add(box(2.6, 2.75, -1.02, 1.02, -.32, .03), 'timber', rnd=.4); railing(g, [[2.62, -1, 0], [2.62, 1, 0]], 1.0, 1.0); return g

def build():
    t0 = _time.time(); look = dict(LOOK); look.update(eval(f"dict({ENV('W6_SET', '')})")); W = World(5, 'Treetop cities', **look); w6_mats.air(W, **eval(f"dict({ENV('W6_AIR', '')})")); M = w6_mats.make(W); w6_flower.mats(W, M); w6_land.SUN[0] = w6_mats.sun_vec(W); say = lambda *a: print('  w6', *a, f'{_time.time() - t0:.1f}s', flush=True)
    obs, N, info = library(W, M); obs['segment'] = [to_mesh(W, 'segment', segment(), M)]; say('library', W.polys); B = Bag(); ropes = Geo(3); T, tob, P, limbs = giants_and_boughs(W, M, B); A = limbs['A']; say('wood')
    for i, o in enumerate(tob): obs[f'tree{i}'] = [o]
    obs['farclump'] = obs['fillclump'] = obs['clump']
    rng = np.random.default_rng(6)
    if 'green' not in SKIP:
        leaves_on(W, B, P, rng); [dress_limb(W, B, L, rng, hue=P[nm]['hue'] if nm in P else .55, path=2.0 if nm == 'A' or P[nm]['kind'] == 'tree' else .2, dens=1.0 if nm == 'A' else .7) for nm, L in limbs.items()]; [trunk_green(B, p, rng) for p in P.values() if p['kind'] in ('tree', 'low')]; say('green')
    if 'towns' not in SKIP:
        for nm, p in P.items():
            if p['kind'] == 'tree': trunk_town(W, B, p, rng, math.atan2(-p['o'][1], -p['o'][0]), .8 if nm in ('o', 'n', 'j') else 1.0)
            elif p['kind'] == 'shelf': shelf_town(W, B, p, rng, info[p['sh']])
            elif p['kind'] == 'low' or int(p['q'] * 1000) % 5 == 0: low_town(W, B if p['kind'] == 'low' else Bag(), p, rng)
        quarter = lambda s: .95 if vnoise(s / 70, .5, 3) > .46 else .12
        road(W, B, ropes, A, rng, .03, .83, quarter, halls=.5); waterworks(B, A, rng, .05, .80)
        for nm, L in limbs.items():
            if nm != 'A' and P[nm]['kind'] == 'tree': road(W, B, ropes, L, rng, .30, .955, lambda s: .62 if vnoise(s / 55, 1.5, 7) > .5 else .10)
        near = lambda a, b, ha, hb: bridges.append((a, b, ha, hb)); bridges = []; say('towns')
        hb = 0
        def foot(nm, face, h):      # a door on the ring deck of a tree, on the side towards 'face'
            p = P[nm]; T_ = p['T']; z = T_['hf'] * h; d = np.asarray(face) - p['o']; l = p['fr'].R.T @ d; a = math.atan2(l[1], l[0]); r = np.interp(z, T_['z'], T_['r']) + 5.0; ax = [np.interp(z, T_['z'], T_['ax'][:, j]) for j in range(2)]; return p['fr'].pt([ax[0] + r * math.cos(a), ax[1] + r * math.sin(a), z])[0], p['m']
        for a, b in (('g0', 'g1'), ('g1', 'g2'), ('g2', 'g3'), ('g3', 'g4'), ('a', 'g1'), ('a', 'c'), ('b', 'c'), ('b', 'g3'), ('c', 'd'), ('c', 'e'), ('d', 'f'), ('f', 'e'), ('f', 'h'), ('i', 'f'), ('j', 'h'), ('i', 'j'), ('o', 'j'), ('n', 'e')):
            pa, ma = foot(a, P[b]['o'], .48); pb, mb = foot(b, P[a]['o'], .48); hb += rope_bridge(W, B, ropes, pa, pb, ma, mb, rng)
        for nm, p in P.items():      # shelves hang on bridges from the nearest stretch of the road
            if p['kind'] != 'shelf': continue
            top, zt = info[p['sh']][1]; i = np.argmin(np.linalg.norm(A.P - p['o'], axis=1) / np.linalg.norm(A.P, axis=1)); q, m, *_ = A.at(np.array([i / (len(A.P) - 1)]), 0.0, .3); c = p['fr'].pt([*top.mean(0), zt + .3])[0]; hb += rope_bridge(W, B, ropes, q[0], c, m[0], p['m'], rng, .05)
        say('bridges', hb)
    if 'flower' not in SKIP: w6_flower.build(W, M, B, ropes, A, obs); say('flower')
    if 'far' not in SKIP: backdrop(W, M, B, rng); fill_holes(W, B, obs); say('far')
    to_mesh(W, 'ropes', ropes, M, smooth=60, proto=False); W.counts = {}
    for kind in B.d:
        p, s, R_, k, ti = B.get(kind); ok = keeps(W, obs, kind, p, s, k)
        if not ok.any(): continue
        ob = W.instances(kind, obs[kind], p[ok], s[ok], eulers(R_[ok]), k[ok].astype(int), ti[ok]); W.counts[kind] = int(ok.sum())
        if kind == 'fillclump': ob.visible_shadow = False
        if kind in ('clump', 'farclump', 'fillclump', 'fern', 'vine', 'tuft', 'rosette', 'orchid', 'conk', 'rice', 'dewdrop'): ob.visible_diffuse = ob.visible_glossy = ob.visible_transmission = False      # seen and casting shadows, but scattered light does not go looking through it: measured on 19 Dec, that search was 17 of 22 seconds a frame. Their own shade is in the 'bough' material
    say('instances', sum(W.counts.values())); air_things(W, M, obs, P, limbs, rng); say('air'); moves(W); two_suns(W); print('  w6', W.counts, flush=True); return W

def far_reach(o): c = np.empty(len(o.data.vertices) * 3, 'f4'); o.data.vertices.foreach_get('co', c); return float(np.linalg.norm(c.reshape(-1, 3), axis=1).max())
def keeps(W, obs, kind, p, s, k):
    """Which placements survive: inside the glass, out of the camera's way, clear of the heart."""
    d = np.linalg.norm(p, axis=1); reach = np.array([far_reach(o) for o in obs[kind]]); ok = d + reach[k.astype(int)] * s.max(1) < 39.6 if not kind.startswith('tree') else d < 39
    if kind in RAD: ok &= (d < 38.6) & ~W.clear(p, RAD[kind] * s[:, 0] * .8, .10)
    elif not kind.startswith('tree'): ok &= ~W.clear(p, s[:, 0], .08)
    return ok & (d > .172 + s.max(1))
def fill_holes(W, B, obs, frames_=(1100, 1112, 1124, 1136, 1150, 1166, 1195, 1250)):
    """Closes the gaps of bare sky low between the trunks, as seen along the way in. A few windows high up stay open."""
    import base; ASP = base.ASPECT
    C = []; new = []; rg = np.random.default_rng(83); far = max(far_reach(o) for o in obs['clump'])
    for kind in ('clump', 'farclump'): p, s, _, k, _ = B.get(kind); ok = keeps(W, obs, kind, p, s, k); C.append(np.c_[p, s[:, 0] * 6.4][ok]); print('  w6', kind, len(ok), 'kept', int(ok.sum()), flush=True)
    C = np.concatenate(C)
    for f in frames_:
        fr, i, u = state(f); u -= i != 5; d = R * math.exp(-u * LN); v = np.asarray(cam_dir(fr['az'], fr['el']), float); c = v * d; x = unit(np.cross(-v, [0, 0, 1.0])[None])[0]; y = np.cross(x, -v); t = math.tan(math.radians(30))
        Y, X = np.meshgrid(np.linspace(t, -t, 60), np.linspace(-t * ASP, t * ASP, round(60 * ASP)), indexing='ij'); D = unit((-v + X[..., None] * x + Y[..., None] * y).reshape(-1, 3)); b = D @ c; h = b * b - (c @ c - 36.0 ** 2); D, b, h = D[h > 0], b[h > 0], h[h > 0]; E = c + D * (-b + np.sqrt(h))[:, None]; k = E[:, 2] < 16; D, E = D[k], E[k]; hit = E[:, 2] < -23; q = C[:, :3] - c; qq = (q * q).sum(1)[:, None]
        for a in range(0, len(D), 300): m = q @ D[a:a + 300].T; hit[a:a + 300] |= ((m > 0) & (qq - m * m < C[:, 3:4] ** 2)).any(0)
        add = []
        for e in E[~hit]:
            if not add or np.linalg.norm(np.array(add)[:, :3] - e, axis=1).min() > 1.1: add.append(np.r_[e, 1.6])
        if add: C = np.r_[C, add]; new += add
    P_ = np.array(new)[:, :3]; n = len(P_); s = np.minimum(rg.uniform(.24, .30, n), (39.5 - np.linalg.norm(P_, axis=1)) / far); B.put('fillclump', P_, s, frames(unit(-P_ * [1, 1, 0] + [0, 0, 40]) + rg.normal(0, .18, (n, 3)), rg.uniform(0, 6, n)), rg.integers(0, 8, n), np.clip(.42 + rg.normal(0, .12, n), 0, 1)); print('  w6 holes filled', n, flush=True)
def backdrop(W, M, B, rng):
    """The forest beyond: a bowl of far canopy that climbs the glass on the far side, pale trunks in the mist, and the forest floor, far down."""
    n = 2300; a = rng.uniform(0, TAU, n); far = np.clip(np.sin(a) * .75 + .55, 0, 1); lo = np.full(n, -25.0); hi = -13 + 41 * far; z = lo + (hi - lo) * rng.random(n) ** .85; s = rng.uniform(.20, .38, n); rr = 39.3 - 10.4 * s - rng.uniform(0, 2.2, n); q = np.sqrt(np.maximum(rr ** 2 - z ** 2, 1)); p = np.c_[q * np.cos(a), q * np.sin(a), z]; gap = vnoise(a * 3.2 + 20, z / 8, 9); ok = ((gap > .15) | (z < 12)) & ~sunlit(p, .20); p, s, n = p[ok], s[ok], ok.sum(); up = unit(-p * [1, 1, 0] + [0, 0, 46]) + rng.normal(0, .18, (n, 3)); B.put('farclump', p, s, frames(up, rng.uniform(0, 6, n)), rng.integers(0, 8, n), np.clip(.45 + .5 * (vnoise(a[ok] * 4, z[ok] / 6, 2) - .5) + rng.normal(0, .12, n), 0, 1))
    r = np.linspace(.2, 33.5, 60); th = np.arange(140) * TAU / 140; Rr, Th = np.meshgrid(r, th, indexing='ij'); z = -25.0 + 5.5 * (Rr / 33) ** 3 * np.clip(np.sin(Th) + .4, 0, 1.4) + 2.2 * (fbm(Rr * np.cos(Th) / 7 + 9, Rr * np.sin(Th) / 7 + 9, 4) - .5); X, Y = Rr * np.cos(Th), Rr * np.sin(Th); lim = np.sqrt(np.maximum(39.2 ** 2 - Rr ** 2, 0)); z = np.maximum(z, -lim); V, F = grid(np.stack([X, Y, z], -1)[::-1], wrap_v=True); M['ground'] = W.mat('ground', lambda n_: (lambda h: h.pbr(h.mix(h.noise(h.obj(), .5, 5, .7), '24351f', '5a6a35'), .95, spec=.1))(w6_mats.H(n_))); M['ground']['pc'] = [.05, .08, .04]; c = V[F[0]].mean(1); W.mesh('floor', V, F[0], [M['ground']], smooth=True)
    n = 2100; r = 32.5 * np.sqrt(rng.random(n)); a = rng.uniform(0, TAU, n); x, y = r * np.cos(a), r * np.sin(a); z = -25 + 5.5 * (r / 33) ** 3 * np.clip(np.sin(a) + .4, 0, 1.4) + 1.0 + 3.0 * fbm(x / 4 + 30, y / 4 + 30, 8, 3); s = rng.uniform(.13, .26, n); ok = (np.sqrt(x * x + y * y + z * z) + 10.4 * s < 39.3); n = ok.sum(); B.put('farclump', np.c_[x, y, z][ok], s[ok], frames(np.c_[rng.normal(0, .2, (n, 2)), np.ones(n)], rng.uniform(0, 6, n)), rng.integers(0, 8, n), np.clip(.42 + .6 * (vnoise(x[ok] / 5, y[ok] / 5, 3) - .5) + rng.normal(0, .08, n), 0, 1))
    wd = Wood()      # pale trunks between the giants and the glass
    for i, b in enumerate(np.r_[np.linspace(8, 172, 15) + rng.normal(0, 3, 15), -14, 196, 205]):
        q = rng.uniform(31.5, 34.5); t = np.linspace(0, 1, 40); zt = 13.5; z0 = -math.sqrt(38.8 ** 2 - (q + 1.5) ** 2); rr = rng.uniform(.75, 1.35) * (1 - .45 * t) * (1 + 1.1 * np.exp(-t * 9)); ax = pol(q, b, 0) + np.c_[.8 * np.sin(t * 3 + i), .8 * np.cos(t * 2 + i), z0 + (zt - z0) * t]; V, bc, *_ = sweep(ax, rr, 40, i, 1.0, .5 * np.exp(-t * 8)); wd.add(V, bc / .25); c = np.repeat(ax[[22, 28, 33, 37, 39]], 4, 0) + rng.normal(0, 1, (20, 3)) * [1.6, 1.6, .9]; B.put('farclump', c, rng.uniform(.20, .31, 20), rng.uniform(0, 6, 20), rng.integers(0, 8, 20), np.clip(rng.normal(.5, .16) + rng.normal(0, .08, 20), 0, 1))
    V = np.concatenate(wd.V); V = V * np.minimum(1, 39.3 / np.linalg.norm(V, axis=1))[:, None]; W.mesh('fartrunks', V, np.concatenate(wd.F), [M['bark']], smooth=True, attrs={'bc': ('FLOAT_VECTOR', 'POINT', np.concatenate(wd.c).astype('f4')), 'met': ('FLOAT', 'POINT', np.full(len(V), .25, 'f4'))})
    # the morning itself: a bright misty wall behind it all, seen only by the camera
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=39.4); bmesh.ops.reverse_faces(bm, faces=bm.faces); me = bpy.data.meshes.new('W6_mistwall'); bm.to_mesh(me); bm.free(); me.shade_smooth()
    def wall(n_):
        h = w6_mats.H(n_); o = h.obj(); z = h.xyz(o)[2]; to = h.n('ShaderNodeVectorMath', {0: h.n('ShaderNodeVectorMath', {0: o}, operation='NORMALIZE').outputs[0], 1: tuple(SUN[0] * [1, 1, .4] / np.linalg.norm(SUN[0] * [1, 1, .4]))}, operation='DOT_PRODUCT').outputs[1]; c = h.ramp(h.mr(z, -26, 30, 0, 1, False), [(0, '1f2d26'), (.30, '4c6252'), (.58, 'b3bb96'), (1, 'e2e4ca')]); c = h.mix(h.m('MULTIPLY', h.mr(to, 0, 1), .7), c, 'fff2d2'); c = h.mix(h.mr(h.noise(h.map(o, (1, 1, 2.2)), .06, 4, .55), .35, .7, 0, .20), c, 'f4f2e0'); back = h.n('ShaderNodeNewGeometry').outputs['Backfacing']; dv = h.n('ShaderNodeValue'); dv.outputs[0].default_value = 40.0; W.extra_v.append(('real', dv)); near = h.mr(dv.outputs[0], 42, 76, 1, 0)      # from outside there is open sky round the trees; the mist closes in on the way in
        return h.m('MULTIPLY', near, h.m('SUBTRACT', 1.0, back)), h.n('ShaderNodeEmission', {0: c, 1: .78}).outputs[0]
    me.materials.append(W.mat('mistwall', wall)); ob = W.link(bpy.data.objects.new(me.name, me)); [setattr(ob, q, False) for q in ('visible_shadow', 'visible_diffuse', 'visible_glossy', 'visible_transmission')]

def air_things(W, M, obs, P, limbs, rng):
    """Light through the mist, smoke, spray, riders on their birds, butterflies."""
    quiet = lambda o: [setattr(o, q, False) for q in ('visible_shadow', 'visible_diffuse', 'visible_glossy', 'visible_transmission')]; s = SUN[0]; cam = cam_dir(14, 31); side = unit(np.cross(s, cam)); V, F, U, o = [], [], [], 0
    for i, (x, y, z, w, ln) in enumerate([(-10, 19, -6, 2.6, 34), (4, 22, -5, 2.2, 32), (13, 17, -8, 2.8, 34), (-3, 12, -7, 1.5, 26), (-15, 9, -9, 1.9, 22), (8, 9, -6, 1.2, 24), (-5, 6.5, -4, .8, 15), (3.5, 6, -3.6, .75, 15), (-1.4, 4.4, -2.6, .5, 11), (4.6, 3, -3, .6, 11), (-2.6, 2.4, -1.9, .33, 7), (1.5, 2.7, -1.6, .30, 6.5), (2.2, 1.2, -1.7, .26, 5), (-1.15, 1.5, -1.1, .18, 3.6), (.75, 1.35, -.95, .15, 3.2)]):
        e = np.array([x, y, z], float); a = e + s * ln; k = np.linalg.norm(a); a = a if k < 38.5 else e + s * ln * .8; a = a if np.linalg.norm(a) < 38.8 else a * 38.5 / np.linalg.norm(a); t = np.linspace(0, 1, 9); c = a + (e - a) * t[:, None]; r = rng.random()
        for j in range(8): V += [c[j] - side * w * (.75 + .35 * t[j]), c[j] + side * w * (.75 + .35 * t[j]), c[j + 1] + side * w * (.75 + .35 * t[j + 1]), c[j + 1] - side * w * (.75 + .35 * t[j + 1])]; U += [(-1, t[j], r), (1, t[j], r), (1, t[j + 1], r), (-1, t[j + 1], r)]; F.append([o, o + 1, o + 2, o + 3]); o += 4
    quiet(W.mesh('shafts', np.array(V), np.array(F), [M['shaft']], attrs={'uvr': ('FLOAT_VECTOR', 'POINT', np.array(U, 'f4'))}))
    pos, sc = [], []
    for nm, p in P.items():      # cooking smoke, one or two to a tree, and spray where water falls
        if p['kind'] == 'tree' and 'doors' in p:
            q, a, r = p['doors']
            for i in rng.choice(len(q), min(2, len(q)), replace=False): pos.append(p['fr'].pt(q[i] + [r[i] * math.cos(a[i]) * .3, r[i] * math.sin(a[i]) * .3, 9.0])[0]); sc.append(p['m'] * np.array([5.5, 5.5, 22]) * rng.uniform(.7, 1.1))
    pos, sc = np.array(pos), np.array(sc); ok = ~W.clear(pos + [0, 0, 1] * sc[:, 2:] * .5, sc[:, 0], .12) & (np.linalg.norm(pos, axis=1) < 33); e = np.tile([math.radians(-24), 0, math.radians(13)], (ok.sum(), 1)); quiet(W.instances('smoke', obs['plume'], pos[ok], sc[ok], e))
    pos, sc = [], []
    for i in range(160): q = math.exp(rng.uniform(math.log(1.6), math.log(24))); b = rng.uniform(25, 335); pos.append(pol(q, b, float(base(q)) - q * rng.uniform(.12, .5))); sc.append(np.array([.36, .36, .15]) * q * rng.uniform(.7, 1.3))
    solid = np.concatenate([np.c_[L.P, L.r] for L in limbs.values()] + [np.r_[p['o'], 27 * p['m']][None] for p in P.values() if p['kind'] == 'shelf'])      # centre and radius of everything a bank could cut into
    free = [i for i, (c, s_) in enumerate(zip(pos, sc)) if (np.linalg.norm(solid[:, :3] - c, axis=1) - solid[:, 3]).min() > .75 * s_[0]][:12]; assert len(free) >= 6, 'too few clear places for mist'; print('  w6 mist banks', len(free), 'of', len(pos), flush=True); pos, sc = [pos[i] for i in free], [sc[i] for i in free]
    pos, sc = np.array(pos), np.array(sc); ok = ~W.clear(pos, sc[:, 0], .10) & (np.linalg.norm(pos, axis=1) < 34); e = np.tile([math.radians(-24), 0, math.radians(13)], (ok.sum(), 1)); quiet(W.instances('mist', obs['mist'], pos[ok], sc[ok], e))
    # birds with riders, in loose flights that cross the well
    q = np.array([1.5, 2.2, 2.6, 3.4, 4.2, 5.2, 6.0, 7.6, 8.4, 10, 12, 13.5, 16, 18, 21]); b = np.radians([205, 20, 250, 150, 318, 200, 25, 262, 165, 305, 35, 215, 150, 300, 80]); p = np.c_[q * np.cos(b), q * np.sin(b), base(q) + q * np.array([.26, .62, .10, .66, .12, .34, .50, .08, .52, .10, .44, .10, .46, .04, .50])]; p = np.r_[p, p * 1.06 + np.c_[-np.sin(b), np.cos(b), 0 * b + .2] * q[:, None] * .13]; hd = np.r_[b, b] + math.pi / 2 + rng.normal(0, .35, 30); k = np.arange(30) < 22; p, hd = p[k], hd[k]; s_ = MET * np.linalg.norm(p, axis=1) * rng.uniform(1.15, 1.5, len(p)); ok = ~W.clear(p, 8 * s_, .10); p, hd, s_ = p[ok], hd[ok], s_[ok]; d = np.c_[np.cos(hd), np.sin(hd), .08 + 0 * hd]; R_ = aim(d, unit(np.array([-.25, .1, 1.0]))); ob = W.instances('birds', obs['bird'], p, s_, eulers(R_), np.arange(len(p)) % 4); v = d * (s_ * 9.0)[:, None]; tc = (1128 + 1335) / 60
    base_ = []
    for i, o_ in enumerate(obs['bird']): c = np.empty(len(o_.data.vertices) * 3, 'f4'); o_.data.vertices.foreach_get('co', c); base_.append((o_.data, c.reshape(-1, 3), i * 1.55))
    n = 46; q = np.exp(rng.uniform(math.log(.42), math.log(5), n)); b = np.radians(rng.uniform(150, 390, n)); pf = np.c_[q * np.cos(b), q * np.sin(b), -.25 * q - .22 + rng.uniform(-.28, .32, n) * q]; ok = ~W.clear(pf, .03 * q, .16) & (np.linalg.norm(pf, axis=1) > .5); pf, q, b = pf[ok], q[ok], b[ok]; n = len(pf); sf = .020 * q ** .8 * rng.uniform(.8, 1.3, n); hf = rng.uniform(0, TAU, n); of = W.instances('butterflies', obs['fly'], pf, sf, np.c_[rng.normal(0, .25, n), rng.normal(-.25, .2, n), hf], rng.integers(0, 8, n)); ph = rng.uniform(0, 6, n); bf = []
    for i, o_ in enumerate(obs['fly']): c = np.empty(len(o_.data.vertices) * 3, 'f4'); o_.data.vertices.foreach_get('co', c); bf.append((o_.data, c.reshape(-1, 3), i * .8))
    def tick(fr, u):
        t = fr['t']; x = p + v * (t - tc) + np.c_[0 * hd, 0 * hd, s_ * .8 * np.sin(t * 2.1 + hd * 5)]; ob.data.vertices.foreach_set('co', x.astype('f4').ravel()); ob.data.update()
        for me, c, a0 in base_:      # wing beats: a slow stroke on every second beat of the music
            y = c[:, 1]; l = np.clip(np.abs(y) - .55, 0, None); st = math.sin(fr['beats'] * math.pi + a0); an = .42 * st + .12; w = c.copy(); w[:, 2] += l * np.sin(an) + .045 * l * l * (.3 - st * .5); w[:, 1] = np.sign(y) * np.minimum(np.abs(y), .55 + l * math.cos(an)); rid = (np.abs(y) < .5); w[rid] = c[rid]; me.vertices.foreach_set('co', w.ravel()); me.update()
        x = pf + np.c_[np.sin(t * 1.3 + ph), np.sin(t * 1.7 + 2 * ph), np.sin(t * 2.9 + 3 * ph)] * (sf * 1.2)[:, None]; of.data.vertices.foreach_set('co', x.astype('f4').ravel()); of.data.update()
        for me, c, a0 in bf: an = .55 + .75 * math.sin(t * 11 + a0); w = c.copy(); w[:, 2] += np.abs(c[:, 1]) * math.sin(an); w[:, 1] = c[:, 1] * math.cos(an); me.vertices.foreach_set('co', w.ravel()); me.update()
    W.tick.append(tick)

def two_suns(W, power=10.0):
    """The sun stands at right angles to the way in, so the day and night line of the round heart ran straight across its middle. So the heart gets a sun of its own, from the same side but nearer the front, and the world's sun lights everything else just as before.
    Both belong to this world; the shared sun that World.finish makes is left at zero, because still.py points that one at the heart as well."""
    def sun(name, energy, turn): o = bpy.data.objects.new(name, bpy.data.lights.new(name, 'SUN')); o.data.color, o.data.energy, o.data.angle = W.sun, energy, math.radians(.6); o.rotation_euler = turn; return W.link(o)
    main = sun('W6_mainsun', W.sun_w, (math.radians(W.sun_dir[0]), 0, math.radians(W.sun_dir[1]))); main.light_linking.receiver_collection = main.light_linking.blocker_collection = W.col; W.sun_w = 0.0
    v = W.path[-1] / np.linalg.norm(W.path[-1]); d = unit((v * .95 + SUN[0] * .45)[None])[0]; heart = sun('W6_heartsun', 0.0, mathutils.Vector(d.tolist()).to_track_quat('Z', 'Y').to_euler()); only = bpy.data.collections.new('W6_heart_only'); heart.light_linking.receiver_collection = heart.light_linking.blocker_collection = only; W.heart_dir = d
    def tick(fr, u):      # the next world's shell exists only once that world is finished, so it is looked up here; without it this sun stays off
        c = bpy.data.collections.get(f'Shell{W.k + 2}')
        if c is None: heart.data.energy = 0.0; return
        if c.name not in only.children: only.children.link(c)
        heart.data.energy = power
    W.tick.append(tick)
def moves(W):
    def tick(fr, u):
        d = R * math.exp(-u * LN); W.v_d.outputs[0].default_value = d; sc = W.v_scale.outputs[0].default_value
        now = dict(scale=sc, d=d, real=getattr(W, 'd_real', d), glow=1.25 + .7 * fr['beat'])      # the lanterns swell a little on the beat
        for k, v in W.extra_v: v.outputs[0].default_value = now[k]
        for v in W.times: v.outputs[0].default_value = fr['t']
    W.tick.append(tick); test = dict(q.split(':') for q in ENV('W6_TEST', '').split(';') if q)      # W6_TEST="1216:clump,leafs;1217:tree" hides kinds in single frames, to see what costs time
    if test: W.tick.append(lambda fr, u: [setattr(o, 'hide_render', True) for f, ks in test.items() if abs(state(int(f))[0]['t'] - fr['t']) < 1e-6 for o in W.col.objects if o.name.startswith(tuple('W6_' + k for k in ks.split(',')))])
    sw = next((o for o in W.col.objects if o.name.startswith('W6_swing_pts')), None)
    if sw:
        n = len(sw.data.vertices); e = np.empty(n * 3, 'f4'); sw.data.attributes['i_rot'].data.foreach_get('vector', e); e = e.reshape(-1, 3); ph = np.arange(n) * 1.7
        def swing_(fr, u): q = e.copy(); q[:, 1] += .42 * np.sin(fr['beats'] * math.pi / 2 + ph); sw.data.attributes['i_rot'].data.foreach_set('vector', q.ravel()); sw.data.update()
        W.tick.append(swing_)
