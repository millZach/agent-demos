"""World 1 helper: the astronomical clock whose face is the next world's globe. Built flat (dial up = +y, towards the camera = +z) in clock metres
of CK units, then turned to face the camera. The globe has radius 98.75 clock metres (0.158); nothing here comes inside that."""
from w1_tower import *
from w1_extra import cradle
CK, GL = .0016, .158 / .0016

def polar(g, b, r, n, z=0.0, a0=0.0, inward=False, vary=True, scale=1.0):
    """n copies of b round the dial, b's +y pointing outwards."""
    a = a0 + np.arange(n) * TAU / n; g.many(b, np.c_[r * np.sin(a), r * np.cos(a), np.full(n, z)], -a + (math.pi if inward else 0), scale=scale, vary=vary)
def band(g, prof, mat, n=360, rnd=None): g.add(lathe(prof[::-1] if prof[0][0] < prof[-1][0] else prof, n), mat, rnd=rnd)
def screw(r, mat='gold'):
    b = Geo(1); b.add(lathe([(r, 0), (r, r * .35), (r * .75, r * .6), (1e-4, r * .66)], 14), mat); b.add(bar(0, 0, r * .64, r * 1.5, r * .2, r * .1), 'dark', rotz(.6)); return b
def glyph(ch, h, t=.6):
    """A character from Blender's own fonts as a thin solid, centred, h tall."""
    cu = bpy.data.curves.new('g', 'FONT'); cu.body = ch; cu.size = 1; cu.resolution_u = 4; cu.extrude = .03; cu.bevel_depth = .012; cu.bevel_resolution = 1; ob = bpy.data.objects.new('g', cu); bpy.context.scene.collection.objects.link(ob); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); V = np.array([v.co[:] for v in me.vertices]); g = Geo(2)
    if len(V):
        lo, hi = V.min(0), V.max(0); s = h / max(hi[1] - lo[1], .75 * (hi[0] - lo[0])); V = (V - [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]) * [s, s, t / (hi[2] - lo[2])]; by = {}
        for p in me.polygons: by.setdefault(len(p.vertices), []).append(list(p.vertices))
        g.add((V, [np.array(f) for f in by.values()]), 'gold')
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me); bpy.data.curves.remove(cu); return g

def face(P):
    """The parts that do not turn."""
    g = Geo(31)
    # polished bezel hugging the glass, with a coined edge
    band(g, [(88.6, 45.6), (89.2, 48.8), (91.0, 50.6), (93.2, 50.8), (94.2, 49.4), (95.0, 49.2), (96.0, 51.4), (98.4, 51.6), (99.6, 49.6), (100.2, 47.0), (102.6, 46.4), (103.2, 43.2)], 'polish'); band(g, [(88.6, 45.6), (94, 36), (101, 20), (102, -5)], 'ckbrass'); polar(g, Geo().add(cbox(-.42, .42, -1.3, 1.3, -1.4, 1.0, .18), 'polish'), 101.2, 288, 46.4); polar(g, screw(1.5), 97.2, 24, 51.5, .06)
    # minute track: silvered ring, engraved and filled
    band(g, [(103.2, 43.0), (113.4, 39.2)], 'silver', rnd=.5); sl = -3.8 / 10.2; tilt = rotx(math.atan(sl))
    for n, l, w, skip in ((60, 8.0, .62, 1), (300, 4.2, .24, 5), (900, 2.2, .10, 3)):
        a = np.arange(n); a = a[a % skip != 0] if skip > 1 else a; ang = a * TAU / n; b = Geo().put(Geo().add(box(-w / 2, w / 2, -l, 0, -.2, .22), 'black'), tilt); g.many(b, np.c_[112.8 * np.sin(ang), 112.8 * np.cos(ang), np.full(len(ang), 43 + 9.6 * sl)], -ang)
    band(g, [(113.4, 39.2), (113.6, 41.0), (114.6, 41.8), (115.8, 41.4), (116.2, 38.6)], 'polish'); polar(g, Geo().add(ball(.62, 8, 5), 'gold'), 114.7, 180, 41.9)
    # chapter ring: engraved brass with twelve enamel plaques
    band(g, [(116.2, 38.0), (141.0, 35.4)], 'engrave', rnd=.5); pq = Geo(); a = np.linspace(-.212, .212, 15); ri, ro = 118.6, 138.8; out = np.r_[np.c_[ro * np.sin(a), ro * np.cos(a)], np.c_[ri * np.sin(a[::-1]), ri * np.cos(a[::-1])]]; out = out[::-1] - [0, 128.7]; pq.add(prism(out * 1.012, -1, 1.0, out), 'polish'); pq.add(prism(out * .965, .9, 1.7, out * .93), 'enamel', rnd=.5)
    for k in range(12):
        an = k * TAU / 12; q = Geo(); q.put(pq); q.put(numeral(k or 12, 13.4, 'numblue', .55), None, [0, -.4, 1.66]); q.add(grid(np.stack([np.c_[out * f_, np.full(len(out), z_)] for f_, z_ in ((.905, 1.6), (.903, 1.85), (.882, 1.85), (.88, 1.6))]), wrap_v=True), 'gold'); [q.add(ball(.36, 6, 4), 'numblue', t=[x, 8.3 - (x / 25) ** 2 * 2.2, 1.7]) for x in np.linspace(-19, 19, 11)]; [q.put(screw(.62), None, [x * 25.6, y, 1.5]) for x in (-.93, .93) for y in (-7.0, 6.6)]; g.put(q, rotz(-an), [128.7 * math.sin(an), 128.7 * math.cos(an), 36.6]); an += TAU / 24; l = Geo(); l.add(lathe([(2.6, 0), (2.6, .8), (2.0, 1.4), (1.2, 1.6), (1e-3, 2.4)], 18), 'gold')
        for j in range(8): c = j * TAU / 8; l.add(ball(1, 8, 5, (1.0, 2.3, .55)), 'gold', rotz(c), [-math.sin(c) * 4.4, math.cos(c) * 4.4, .3])
        l.add(tube([[0, 6, .4], [1.2, 8.6, .6], [0, 10.6, .5]], [.7, .5, .2], 5), 'gold'); l.add(tube([[0, -6, .4], [-1.2, -8.2, .6], [0, -9.6, .5]], [.7, .5, .2], 5), 'gold'); g.put(l, rotz(-an), [128.7 * math.sin(an), 128.7 * math.cos(an), 36.9])
    band(g, [(141.0, 35.2), (141.2, 38.6), (142.2, 39.6), (143.6, 39.4), (144.4, 37.6), (144.6, 32.0)], 'polish'); band(g, [(158.8, 30), (159.0, 36.0), (160.0, 37.0), (161.2, 36.8), (162.0, 35.0), (162.2, 28)], 'polish'); polar(g, Geo().add(ball(.55, 7, 5), 'gold'), 160.6, 240, 37.0); band(g, [(185.0, 24), (185.2, 32.4), (186.4, 33.8), (189.4, 33.6), (190.6, 31.4), (191.0, 22), (191.0, 12)], 'ckbrass'); polar(g, screw(1.05, 'ckbrass'), 188.0, 120, 33.6)
    # outer frame: cast bronze over stone, with hour lamps and bosses
    band(g, [(191.0, 8), (202.0, 8)], 'ckbrass', rnd=.5); band(g, [(202, 8), (202, 22), (203.4, 25), (206, 26), (208, 25.4), (209, 22), (213, 20), (214.6, 17), (215, 8), (213, -6), (206, -16), (196, -20)], 'htrim', rnd='each'); vs = Geo(); vs.add(cbox(-2.1, 2.1, -6.6, 6.6, -1.2, 1.6, .5), 'htrim'); polar(g, vs, 208.4, 120, 23.6); polar(g, Geo().add(ball(1.5, 9, 6, (1, 1, .7)), 'gold'), 205.0, 60, 27.0, TAU / 240)
    for k in range(24):
        an = (k + .5) * TAU / 24; b = Geo(k); b.add(lathe([(3.4, 0), (3.2, 2), (2.0, 3), (1.6, 5), (2.6, 6)], 10), 'ckbrass'); b.add(lathe([(2.0, 6), (2.4, 8.6), (1.6, 10.4)], 8), 'glow'); b.add(lathe([(2.9, 10.2), (1.0, 12.4), (.3, 14.4), (1e-3, 14.6)], 8), 'ckbrass'); g.put(b, None, [209.0 * math.sin(an), 209.0 * math.cos(an), 24.4])
    # the drum behind, ribbed, with lit portholes
    band(g, [(206, -14), (206, -22), (200, -26), (199, -60), (203, -62), (203, -70), (197, -73), (176, -104), (140, -128), (90, -142), (30, -148), (1, -149)], 'ckbrass', 144); rib = Geo(); Q = np.array([(200, -26), (199.6, -60), (197.5, -73), (176.5, -104), (140.5, -128), (90.5, -142), (30, -149)]); rib.add(tube(np.c_[0 * Q[:, 0], Q[:, 0], Q[:, 1]], 1.9, 6), 'ckbrass'); [rib.add(ball(.9, 6, 4), 'ckbrass', t=[0, 201.4, z]) for z in np.arange(-58, -27, 5)]; g.many(rib, np.zeros((36, 3)), np.arange(36) * TAU / 36)
    ph = Geo(); ph.add(lathe([(5.4, -1), (5.4, 1.6), (4.2, 1.9), (4.0, 0.4)], 20), 'polish', rotx(-math.pi / 2)); ph.add(lathe([(4.1, .5), (1e-3, .5)], 18), 'glass', rotx(-math.pi / 2), rnd=.93); a = (np.arange(36) + .5) * TAU / 36; g.many(ph, np.c_[199.4 * np.sin(a), 199.4 * np.cos(a), np.full(36, -43)], -a, vary=False)
    return g
def moon_ring():
    """Blue enamel ring with stars and thirty phases of the moon. Turns."""
    g = Geo(32); band(g, [(144.6, 33.6), (158.8, 33.0)], 'blue', rnd=.5); rng = np.random.default_rng(5)
    for k in range(30):
        an = k * TAU / 30; ph = k / 30; s = Geo(k); s.add(lathe([(6.3, 0), (6.2, 1.1), (5.4, 1.4), (5.1, .2)], 26), 'polish'); s.add(ball(4.9, 20, 12, (1, 1, .55)), 'black', t=[0, 0, .6]); t = np.linspace(-math.pi / 2, math.pi / 2, 15); e = math.cos(ph * TAU); sg = 1 if ph < .5 else -1
        if .02 < ph < .98: A = np.c_[sg * np.cos(t), np.sin(t)]; B = np.c_[sg * e * np.cos(t), np.sin(t)]; k2 = np.linspace(0, 1, 6)[:, None, None]; X = (A[None] * (1 - k2) + B[None] * k2) * 4.96; g2 = np.sqrt(np.maximum(4.96 ** 2 - (X ** 2).sum(-1), 0)) * .56 + .66; s.add(grid(np.concatenate([X, g2[..., None]], -1)), 'pearl')
        g.put(s, rotz(-an), [151.7 * math.sin(an), 151.7 * math.cos(an), 33.3])
    st = Geo(); p = np.array([[math.cos(a) * r, math.sin(a) * r] for a, r in zip(np.arange(10) * TAU / 10 + .3, [1, .42] * 5)]); st.add(prism(p, 0, .35, p * .6), 'gold'); n = 900; a = rng.uniform(0, TAU, n); r = rng.uniform(146.2, 157.4, n); d = np.abs((a / TAU * 30 + .5) % 1 - .5) * TAU / 30 * 151; ok = np.hypot(d, r - 151.7) > 7.0; g.many(st, np.c_[r * np.sin(a), r * np.cos(a), np.full(n, 33.3)][ok], a[ok], scale=rng.uniform(.35, 1.1, n)[ok]); return g
def zodiac_ring():
    """Brass ring with the twelve signs and a degree scale. Turns."""
    g = Geo(33); band(g, [(162.2, 31.4), (185.0, 28.8)], 'engrave', rnd=.2); [band(g, [(r, z + .0), (r + .1, z + .8), (r + .7, z + .8), (r + .8, z)], 'polish') for r, z in ((163.6, 31.3), (179.6, 29.5))]
    for n, l, w in ((360, 2.6, .22), (72, 3.9, .42)): polar(g, Geo().add(box(-w / 2, w / 2, -l, 0, -.6, .35), 'black'), 184.4, n, 29.0, vary=False)
    for k in range(12):
        an = k * TAU / 12; m = Geo(k); m.add(lathe([(11.0, -1), (11.0, 1.6), (10.2, 2.5), (9.3, 2.0), (9.2, .7)], 48), 'polish'); m.add(lathe([(9.3, .8), (4, 1.2), (1e-3, 1.25)], 48), 'blue', rnd=.5); m.put(glyph(chr(0x2648 + k) + '\ufe0e', 12.4, 1.0), None, [0, 0, 1.15]); polar(m, Geo().add(ball(.5, 7, 4), 'gold'), 10.3, 36, 2.4); [m.add(ball(.42, 6, 4), 'gold', t=[7.6 * math.cos(q * 1.1 + k), 7.6 * math.sin(q * 1.1 + k), 1.2]) for q in range(6)]; g.put(m, rotz(-an), [171.6 * math.sin(an), 171.6 * math.cos(an), 30.4])
        for q in (1, 2): an2 = an + q * TAU / 36; s = Geo(k + q); [s.add(tube(np.array([[sx * (1 - math.cos(b)) * 3.4 * (1 - b / 9), -5 + b * 2.1, .5] for b in np.linspace(0, 4.7, 14)]), np.linspace(.75, .3, 14), 5), 'gold') for sx in (-1, 1)]; s.add(lathe([(1.5, 0), (1.3, .9), (1e-3, 1.5)], 12), 'gold'); s.add(ball(1.1, 8, 5), 'redstone', t=[0, 0, 1.2]); g.put(s, rotz(-an2), [171.6 * math.sin(an2), 171.6 * math.cos(an2), 30.0])
    return g
def gear(n, r, tooth, z0, z1, mat='ckbrass', spokes=0, hub=0.0):
    g = Geo(n); a = np.arange(n * 4) * TAU / (n * 4); q = np.tile([0, 1, 1, 0], n); rr = r - tooth / 2 + q * tooth; p = np.c_[rr * np.cos(a), rr * np.sin(a)]; ri = r * (.78 if spokes else .93); i = np.c_[ri * np.cos(a), ri * np.sin(a)]; P3 = lambda p, z: np.c_[p, np.full(len(p), z)]; g.add(grid(np.stack([P3(i, z0), P3(p, z0), P3(p, z1 - .3), P3(p * (1 - .3 / r), z1), P3(i, z1), P3(i, z0)]), wrap_v=True), mat, rnd=.5)
    for k in range(spokes): b = k * TAU / spokes; g.add(prism(np.array([[hub * .7, -r * .07], [ri * 1.01, -r * .045], [ri * 1.01, r * .045], [hub * .7, r * .07]]), z0 + .8, z1 - .8), mat, rotz(b))
    if hub: g.add(lathe([(hub, z0 - 1), (hub, z1 + 1.2), (hub * .6, z1 + 2), (hub * .5, z1 + 3.4), (1e-3, z1 + 3.6)], 20), 'polish'); polar(g, screw(hub * .12), hub * .78, 6, z1 + 1.3)
    return g
def pointer(kind):
    """Short hand that rides on the bezel and reaches out over the numerals, never over the glass."""
    g = Geo(35); z = 45.5; g.add(prism(np.array([[-2.2, 103.6], [2.2, 103.6], [1.5, 110], [.75, 128], [2.6, 131.5], [0, 139.6], [-2.6, 131.5], [-.75, 128], [-1.5, 110]]), z, z + 1.0), 'gold' if kind == 'sun' else 'silver')
    if kind == 'sun':
        g.add(lathe([(4.4, 0), (4.2, 1.2), (3.0, 1.9), (1e-3, 2.4)], 24), 'gold', t=[0, 109.5, z + .8])
        for k in range(16): a = k * TAU / 16; l = 8.2 if k % 2 == 0 else 6.6; g.add((np.array([[4 * math.cos(a - .17), 4 * math.sin(a - .17), 0], [4 * math.cos(a + .17), 4 * math.sin(a + .17), 0], [l * math.cos(a), l * math.sin(a), 0], [4.6 * math.cos(a), 4.6 * math.sin(a), 1.0]]), [np.array([[0, 2, 3], [2, 1, 3]])]), 'gold', None, [0, 109.5, z + 1.0])
    else: a = np.linspace(.6, TAU - .6, 24); o = np.c_[5 * np.cos(a), 5 * np.sin(a)]; i = np.c_[3.9 * np.cos(a * .94 + .19) + 1.6, 3.9 * np.sin(a * .94 + .19)]; g.add(grid(np.stack([np.c_[o, 0 * a], np.c_[o, 0 * a + 1.2], np.c_[i, 0 * a + 1.2], np.c_[i, 0 * a]])), 'silver', None, [0, 109.5, z + .8])
    return g
def gallery_bay(seed, P, w):
    """One bay of a level walkway, dial behind at +y."""
    g = Geo(seed); rng = np.random.default_rng(seed); d = 3.4; [g.add(box(-w / 2, w / 2, -d + i * .6, -d + .5 + i * .6, -.22, 0), 'wood') for i in range(6)]
    for y in (-d, .1): g.add(tube([[-w / 2, y, -.25], [w / 2, y, -.25]], .24, 6), 'polish'); [g.add(tube([[-w / 2, y, z], [w / 2, y, z]], .09, 5), 'polish') for z in (.9, 1.7)]; g.many(Geo().add(lathe([(.08, 0), (.13, .6), (.06, .9), (.09, 1.7)], 6), 'polish'), [[x, y, 0] for x in np.linspace(-w / 2, w / 2, 5)[:-1]])
    q = np.linspace(0, math.pi / 2, 7); g.add(tube(np.c_[0 * q, -d * np.cos(q) + .4, -.3 - 3.0 * np.sin(q)], .24, 6), 'ckbrass')
    if rng.random() < .55: g.put(P[int(rng.integers(len(P)))], rotz(rng.choice([-1, 1]) * math.pi / 2 + rng.uniform(-.6, .6)) * 1.65, [0, -d * .5, 0], rshift=rng.random())
    return g
def scaffold(seed, P, w=17.0):
    """Keepers' hanging platform, level floor; built upright with the dial face behind it at +y."""
    rng = np.random.default_rng(seed); g = Geo(seed); [g.add(box(-w / 2, w / 2, -4.6 + i * .96, -3.75 + i * .96, -.4, 0), 'wood') for i in range(5)]; g.add(box(-w / 2, w / 2, -4.75, -4.6, -1.1, .5), 'ckbrass'); [g.add(box(x - .15, x + .15, -3.4, .2, -.55, -.25), 'wood') for x in (-w * .4, 0, w * .4)]; pr = lambda P_, h: [g.add(tube(np.array(P_) + [0, 0, q], .09, 5), 'iron') for q in (h * .5, h)]; e = [[-w / 2, 0, 0], [-w / 2, -4.6, 0], [w / 2, -4.6, 0], [w / 2, 0, 0]]; pr(e, 3.2); [g.add(rod([x, y, -.3], [x, y, 3.3], .16, 5), 'iron') for x in (-w / 2, -w / 6, w / 6, w / 2) for y in (-4.6,)]; [g.add(rod([x, -3.2 * y, 0], [x * .8, 6 - 3 * y, 26], .10, 4), 'iron') for x in (-w / 2, w / 2) for y in (0, 1)]
    for k in range(3): g.put(P[int(rng.integers(len(P)))], rotz(math.pi + rng.uniform(-.7, .7)) * 2.3, [(k - 1) * w * .3 + rng.uniform(-1, 1), -1.6, 0], rshift=rng.random())
    g.add(lathe([(.8, 0), (1.1, 1.8), (1.0, 1.8), (.7, .2)], 10), 'iron', t=[w * .36, -2.4, 0]); g.add(rod([-w * .2, -1.4, .2], [-w * .17, 1.6, 4.4], .08, 4), 'wood'); return g
def yoke(side, P):
    """One of the two stone piers that carry the clock on its axle. 46 x 64 m on plan, 150 m tall."""
    g = Geo(41 + side); w, d, h = 46, 70, 150; zs = [0, 46, 92, 132]; f_ = [(1.0, 1.0), (.88, .86), (.76, .70)]
    for i in range(3):
        ww, dd, hh = w * f_[i][0], d * f_[i][1], zs[i + 1] - zs[i]; q = Geo(i)
        for a, D, Lw in ((0, dd, ww), (math.pi / 2, ww, dd), (-math.pi / 2, ww, dd)): f = Geo(i + 5); m = 1 if Lw < 50 else 2; e = (Lw - 8) / m; [f.add(flat(*sorted((s * Lw / 2, s * (Lw / 2 - 4))), 0, hh), 'hstone', rnd=.5) for s in (-1, 1)]; [window_bay(f, -Lw / 2 + 4 + e * (j + .5), 0, e, hh - 5, 4, 2, 'cglass', True, seed=i + j) for j in range(m)]; f.add(flat(-Lw / 2 + 4, Lw / 2 - 4, hh - 5, hh), 'hstone', rnd=.5); blind_arcade(f, -Lw / 2 + 4, Lw / 2 - 4, hh - 5, 4.2, int(Lw / 2.6), .8); M = rotz(a); q.put(f, M, M @ [0, -D / 2, 0])
        for sx in (-1, 1): b = Geo(); buttress(b, 0, 6, 9, hh * .74, 2, seed=i * 3 + sx + 50); q.put(b, None, [sx * ww * .47, -dd / 2, 0])
        if i == 0: q.add(mould(rect(ww, dd), [(7, -40), (7, 0), (5, 3), (0, 6)]), 'hstone', rnd=.5)
        cornice(q, ww, dd, hh, 2.6); parapet(q, ww, dd, hh + .4, 2.4, 2.2); q.add(prism(rect(ww, dd), hh - 1, hh + .2), 'pave'); rng = np.random.default_rng(i); [q.put(crowd(i * 9 + k, 3, 1.6, P), rotz(0) * 1.5, [rng.uniform(-.5, .5) * ww, -dd / 2 - .6, hh + .3]) for k in range(4)]; g.put(q, None, [0, 0, zs[i]])
    M = roty(math.pi / 2); o = [0, 0, h + 4]; g.add(lathe([(1e-3, -15), (15, -15), (17.5, -13), (17.5, 13), (15, 15), (1e-3, 15)], 40), 'ckbrass', M, o); g.add(lathe([(17.4, -6), (19.4, -5), (19.4, 5), (17.4, 6)], 40), 'polish', M, o); [g.add(cbox(-17, 17, s * 17 - 3, s * 17 + 3, 130, h + 6, .8), 'htrim') for s in (-1, 1)]; g.add(lathe([(9, 14), (9, 17), (5, 18), (4, 21), (1e-3, 21)], 24), 'polish', M, o); g.add(lathe([(9, 14), (9, 17), (5, 18), (4, 21), (1e-3, 21)], 24), 'polish', roty(-math.pi / 2), o)
    for a in np.arange(12) * TAU / 12: [g.put(screw(1.1, 'ckbrass'), roty(s * math.pi / 2), [s * 15, 12.5 * math.cos(a), h + 4 + 12.5 * math.sin(a)]) for s in (-1, 1)]
    [g.put(pinnacle(34), None, [sx * 18, sy * 24, 132]) for sx in (-1, 1) for sy in (-1, 1)]; return g

def clock_mats(W, M):
    import w1_mats as wm; H = wm.H
    def mat(name, f): M[name] = W.mat(name, lambda n: f(H(n)))
    def metal(col, hi, rough, wear, scale=1.0, engrave=None):
        def f(h):
            o = h.obj(); big = h.noise(o, .035 * scale, 6, .68); dirt = h.mr(h.noise(o, .16 * scale, 6, .72), .46, .70); c = h.mix(big, col, hi); ht = h.m('MULTIPLY', h.noise(o, 2.2, 4, .6), .05); ao = h.ao(5.0, 4); c = h.mix(h.mr(ao, .25, .95, .82, 0), c, '2f2415'); c = h.mix(h.m('MULTIPLY', dirt, wear * .6), c, '4a3820', 'MULTIPLY')
            if engrave:
                p = h.xyz(o); r = h.m('SQRT', h.m('ADD', h.m('MULTIPLY', p[0], p[0]), h.m('MULTIPLY', p[1], p[1]))); th = h.m('ARCTAN2', p[0], p[1]); u = h.m('MULTIPLY', th, engrave[0]); s1 = h.m('SINE', h.m('ADD', u, h.m('MULTIPLY', h.m('SINE', h.m('MULTIPLY', r, engrave[1])), 1.9))); s2 = h.m('SINE', h.m('SUBTRACT', u, h.m('MULTIPLY', h.m('SINE', h.m('MULTIPLY', r, engrave[1])), 1.9))); line = h.mr(h.m('MINIMUM', h.m('ABSOLUTE', s1), h.m('ABSOLUTE', s2)), 0, .30); c = h.mix(h.m('MULTIPLY', h.m('SUBTRACT', 1.0, line), .7), c, '2c200f'); ht = h.m('ADD', ht, h.m('MULTIPLY', line, .3))
            pt = h.m('MULTIPLY', h.mr(h.noise(o, .085 * scale, 7, .74), .55, .68), wear); pt = h.m('MAXIMUM', pt, h.m('MULTIPLY', h.mr(ao, .1, .6, .7, 0), wear)); nb = h.bump(ht, 1.0); ro = h.mr(h.noise(o, .4 * scale, 5, .7), .25, .75, rough * .65, rough * 1.55); return h.n('ShaderNodeMixShader', {0: pt, 1: h.pbr(c, ro, nb, metal=1.0), 2: h.pbr(h.mix(h.noise(o, .9, 4), '4f7d72', '86a896'), .85, nb)}).outputs[0]
        return f
    mat('polish', metal('b98a3e', 'e6bf72', .16, .10)); mat('gold', metal('c8963c', 'f0c878', .22, .08)); mat('ckbrass', metal('8a6430', 'b98d4c', .34, .55)); mat('silver', metal('b9b2a2', 'ded8c8', .30, .12)); mat('engrave', metal('a87a38', 'd2a65c', .30, .22, 1.0, (180, .95))); mat('copper', metal('7a4a30', 'a5674a', .42, .95, .8)); mat('bell', metal('6a5030', '94744a', .35, .35))
    def enamel(c0, c1, crack):
        def f(h): o = h.obj(); c = h.mix(h.noise(o, .12, 5, .65), c0, c1); e = h.vor(h.n('ShaderNodeVectorMath', {0: o, 1: h.n('ShaderNodeTexNoise', {'Vector': o, 'Scale': .5}).outputs[1]}, operation='ADD').outputs[0], .42, 'DISTANCE_TO_EDGE'); c = h.mix(h.mr(e, 0, .022, crack, 0), c, '5a4630'); c = h.mix(h.mr(h.ao(3.0, 4), .3, .95, .55, 0), c, '4e3d28'); c = h.mix(h.mr(h.noise(o, .06, 6, .7), .5, .75, 0, .35), c, '8f7a58', 'MULTIPLY'); return h.pbr(c, .22, h.bump(h.noise(o, .35, 3), .12), spec=.5, Coat_Weight=.6, Coat_Roughness=.06)
        return f
    mat('enamel', enamel('cbbf9f', 'dccfb0', .6)); mat('blue', enamel('122440', '1d3658', .25)); mat('black', enamel('100e0d', '1b1816', 0.0)); mat('numblue', enamel('15203c', '1b2a4e', 0.0)); mat('pearl', enamel('cfc8b6', 'ece6d6', .2)); mat('redstone', enamel('6a1418', '8a2422', 0.0))
    def hero(lo, mid, hi, blk):
        def f(h):
            o = h.obj(); z = h.xyz(o)[2]; n1 = h.noise(o, .05, 6, .66); c = h.ramp(n1, [(.25, lo), (.5, mid), (.78, hi)]); bh = h.m('MULTIPLY', h.noise(o, 1.6, 5, .65), .10)
            if blk: mf, bc = wm.blocks(h, o, 2.5, 1.1, .035); c = h.mix(h.mr(bc, 0, 1, 0, .55), c, lo); c = h.mix(h.mr(h.noise(o, .4, 4, .7), .35, .8, 0, .35), c, '9a7a58', 'MULTIPLY'); c = h.mix(h.m('MULTIPLY', mf, .65), c, '7a6248'); bh = h.m('SUBTRACT', bh, h.m('MULTIPLY', mf, .10))
            rain = h.mr(h.noise(h.map(o, (.15, .15, .022)), 1.0, 5, .6), .50, .74); c = h.mix(h.m('MULTIPLY', rain, .62), c, '6a5c50', 'MULTIPLY'); soot = h.mr(h.noise(h.map(o, (.05, .05, .009)), 1.0, 4, .6), .52, .74); c = h.mix(h.m('MULTIPLY', soot, .5), c, '7d6e60', 'MULTIPLY'); ao = h.ao(7.0, 6); c = h.mix(h.mr(ao, .18, .9, .78, 0), c, '4a3a2c'); li = h.mr(h.noise(o, .21, 7, .75), .60, .72); c = h.mix(h.m('MULTIPLY', li, .45), c, '8d8a64'); return h.pbr(c, .88, h.bump(bh, 1.0), spec=.25)
        return f
    mat('hstone', hero('b39a74', 'cdb890', 'dfcfae', True)); mat('htrim', hero('c6b08a', 'dccaa6', 'ebdfc6', False))
    def cglass(h):
        o = h.obj(); q = h.m('FRACT', h.m('ADD', h.rnd(), h.m('MULTIPLY', h.orn(), 3.3))); cell = h.vor(o, .55, out=1); hue = h.n('ShaderNodeSeparateColor', {0: cell}).outputs[0]; c = h.pal(hue, ['1d2f4d', '5c1a1a', '8a5a1c', '1f4440', '3a2450', '7a4a20', '20304a']); lead = h.mr(h.vor(o, .55, 'DISTANCE_TO_EDGE'), .02, .05); c = h.mix(lead, '0c0a09', c); lit = h.mr(h.noise(o, .02, 1), .45, .75); p = h.pbr(h.mix(.55, c, '0c0c10'), .18, h.bump(lead, .1), spec=.6); em = h.n('ShaderNodeEmission', {0: h.mix(.35, c, 'ffa860'), 1: h.m('MULTIPLY', lead, .55)}).outputs[0]; return h.n('ShaderNodeMixShader', {0: h.m('MULTIPLY', lit, .5), 1: p, 2: em}).outputs[0]
    mat('cglass', cglass)

def build_clock(W, M, P):
    F = face_to(W.path[-1]); rot = mathutils.Matrix(F.tolist()).to_quaternion(); parts = {}
    def put(name, g, turn=None, c=(0, 0, 0)):
        ob = to_mesh(W, name, g, M, proto=False); ob.rotation_mode = 'QUATERNION'; ob.scale = (CK,) * 3; ob.rotation_quaternion = rot; ob.location = F @ np.asarray(c, float) * CK; parts[name] = (ob, turn); return ob
    tick = lambda b, sharp=9.0: np.floor(b) + 1 - math.exp(-sharp * (b % 1)) * math.cos(14 * (b % 1))      # one beat = one tooth, with a little recoil
    put('face', face(P)); put('moon', moon_ring(), lambda fr: TAU / 360 * tick(fr['beats'])); put('zodiac', zodiac_ring(), lambda fr: -TAU / 360 * tick(fr['beats'])); n = 160; put('rimgear', gear(n, 195.4, 5.6, 14, 20), lambda fr: TAU / n * tick(fr['beats'])); put('sunhand', pointer('sun'), lambda fr: -(5.5 + TAU / 240 * tick(fr['beats']))); put('moonhand', pointer('moon'), lambda fr: -(.79 + TAU / 240 * tick(fr['beats'] / 2)))
    for i, a in enumerate((2.45, -2.45)): m = 30; r = 195.4 * m / n; c = (195.4 + r) * np.array([math.sin(a), math.cos(a), 0]); put(f'pinion{i}', gear(m, r, 5.6, 13, 21, 'polish', 6, 8), lambda fr, s=a: -TAU / m * tick(fr['beats']) + TAU / m / 2 + 0 * s, c)
    # things that stand upright on the leaning dial: keepers' platforms, rim gallery, piers
    up = Geo(50); at = lambda r, a, z: F @ np.array([r * math.sin(a), r * math.cos(a), z])
    for i, a in enumerate((75, 135, 165, -165, -105, -15, 14)): up.put(cradle(i, P, 8.0 + i % 3), None, at(112.5, math.radians(a), 43.5) + [0, -1.2, 0])
    for i, (a0, r0, r1) in enumerate(()):      # level galleries from the rim to the bezel (left out: they read as scratches on the dial)
        a0 = math.radians(a0); p, q = at(r0, a0, 43), at(r1, a0, 30); k = 11; L = np.linalg.norm(q - p) / k; hd = math.atan2(q[1] - p[1], q[0] - p[0]) + (math.pi if a0 < 0 else 0)
        for j in range(k): up.put(gallery_bay(i * 20 + j, P, L), rotz(hd), p + (q - p) * (j + .5) / k + [0, 0, 0])
    nt = 330; a = (np.arange(nt) + .5) * TAU / nt; r = 222.0; c = np.array([at(r, q, 12) for q in a]); tr = Geo(1).add(cbox(-2.5, 2.5, -3.4, 3.0, -.45, 0, .1), 'wood'); tr.add(box(-2.5, 2.5, -3.4, -3.2, -2.6, 0), 'ckbrass'); hd = np.arctan2(*(np.roll(c, -1, 0) - np.roll(c, 1, 0))[:, [1, 0]].T); up.many(tr, c, hd, vary=True); o2 = np.array([at(r + 2.6, q, 12) for q in a]); post = Geo(2).add(box(-.12, .12, -.12, .12, -.4, 2.6), 'iron'); up.many(post, o2[::2]); [up.add(tube(np.r_[o2, o2[:1]] + [0, 0, q], .12, 5), 'iron') for q in (1.3, 2.6)]
    br = [up.add(tube([at(214, q, 10), at(222, q, 5) - [0, 0, 3], at(223, q, 12) - [0, 0, .5]], [1.1, .9, .7], 5), 'ckbrass') for q in a[::6]]; rng = np.random.default_rng(8)
    for k in rng.choice(nt, 130, replace=False): up.put(P[int(rng.integers(len(P)))], rotz(rng.uniform(0, 6)) * 1.65, c[k], rshift=rng.random())
    ob = to_mesh(W, 'keepers', up, M, proto=False); ob.scale = (CK,) * 3
    for s in (-1, 1): y = to_mesh(W, f'yoke{s}', yoke(s, P), M, proto=False); y.scale = (CK,) * 3; y.location = (s * .372, .0, -(150 + 4) * CK); ax = to_mesh(W, f'axle{s}', Geo().add(lathe([(7, -30), (7, 60), (11, 61), (11, 66), (7, 67)], 24), 'ckbrass', roty(-s * math.pi / 2)), M, proto=False); ax.scale = (CK,) * 3; ax.location = (s * .372, 0, 0)
    # footbridge from the tower's balcony to the top of the rim
    top = at(222, 0, 12) * CK; y1 = TOWER_Y - .18; L = math.hypot(y1 - top[1], .0) + .012; b = to_mesh(W, 'footbridge', sky_bridge(P, L, .0016), M, proto=False); b.scale = (.0016,) * 3; b.rotation_euler = (0, 0, math.pi / 2); b.location = (0, (y1 + top[1]) / 2, top[2] + .001)
    def fn(fr, u):
        for ob, turn in parts.values():
            if turn: ob.rotation_quaternion = rot @ mathutils.Quaternion((0, 0, 1), turn(fr))
    W.tick.append(fn)
