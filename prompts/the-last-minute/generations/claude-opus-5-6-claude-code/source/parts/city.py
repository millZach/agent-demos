"""The Last Minute, part `city`: everything above the street seen from the rooftop. build(seg) for roof fall up tick midnight; pose(t).
Helpers: city_kit (meshes, shader formulas), city_mat (materials), city_house (houses), city_mark (landmarks)."""
from parts.city_mark import *
from parts import city_mat as cm, city_road as cr, city_front as cf, city_gala as cg
H = {}
# haze that suits this city: stage.CITY replaced by this ramp, then haze('city', 800, 2.0)
HAZE = [(88, (.036, .027, .020)), (120, (.0200, .0182, .0185)), (200, (.0140, .0148, .0180)), (900, (.011, .0125, .016))]
RIVER = (308.0, 402.0); ZW = 86.4

def road_x(y): y = np.asarray(y, float); return 52 * np.sin((y - 404) / 95) * sm((y - 404) / 90) * (1 + np.clip(y - 404, 0, 900) / 700)
def terrain(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); und = (fbm(x / 60 + 3, y / 60, 1, 2) - .5) * 5 * sm((np.abs(x) - 24) / 60) * sm((y - 5) / 60)
    left = 76 * sm((-x - 36) / 158) * sm((y + 5) / 165) * (1 - sm((y - 232) / 72)); right = 62 * sm((x - 28) / 88) * sm((y - 8) / 140) * (1 - sm((y - 222) / 76)) + 10 * np.exp(-((x - 53) / 26) ** 2 - ((y - 120) / 30) ** 2) * sm((x - 15.5) / 14)
    far = sm((y - 420) / 760) * (80 + 150 * fbm(x / 420 + 9, y / 420, 4, 3)) + 40 * sm((y - 430) / 500) * sm((np.abs(x) - 120) / 500); bank = np.where((y > RIVER[0]) & (y < RIVER[1]), -8.5, 0); return 92 + und + left + right + far + bank

def garden(x, y): return 200 < y < 312 and 29.5 < abs(x) < 92
def put_houses(c, mats, near=False):
    """unique houses round the crossing and along the avenue, then rows of copies that climb the two hills"""
    smoke, st = [], []; r = rng('plan')
    def one(name, x, y, rz, **k):
        mb = house(name, **k); z = float(terrain(x, y)) if abs(x) > 40 else 92.0; mb.obj('h_' + name, c, mats, (x, y, z), rz); a, b = math.cos(rz), math.sin(rz); smoke.extend((x + px * a - py * b, y + px * b + py * a, z + pz) for px, py, pz in mb.smoke[::2]); return z + mb.top
    Q = math.pi / 2; tops = []
    # the two corner blocks on the far side of the crossing
    tops.append(('R0', one('R0', 28, 4.5, 0, w=26, d=23, floors=8, roof='mansard', lod=0, kind=1, hid=.503, sides=(2, 0), gh=4.8, sur=3, balc=.12, base=2, chim=4))); turret(c, mats, 15.6, -6.4, 96, 128.8, 2.9)
    tops.append(('L0', one('L0', -28, 4.5, 0, w=26, d=23, floors=7, roof='side', lod=0, kind=0, hid=.21, sides=(0, 2), gh=4.8, sur=3, balc=.10, base=2, pitch=.83, dorm=5, dorm2=3, light=4)))
    av = dict(R=[(14, 13, 8, 'side'), (12, 14, 8, 'front'), (17, 14, 9, 'mansard'), (13, 13, 8, 'side'), (11, 13, 8, 'front'), (15, 14, 8, 'side'), (14, 13, 7, 'mansard'), (12, 12, 7, 'front'), (16, 13, 6, 'side'), (13, 13, 6, 'side'), (12, 12, 6, 'front'), (15, 13, 5, 'side'), (14, 12, 5, 'mansard'), (13, 12, 4, 'side'), (12, 12, 4, 'front'), (15, 12, 4, 'side'), (14, 12, 3, 'side'), (13, 12, 3, 'front')],
              L=[(12, 13, 9, 'front'), (15, 13, 8, 'side'), None, (15, 13, 8, 'side'), (12, 13, 7, 'front'), (14, 13, 7, 'mansard'), (13, 13, 7, 'side'), (12, 12, 6, 'front'), (16, 13, 6, 'side'), (13, 13, 5, 'front'), (15, 12, 5, 'side'), (14, 12, 4, 'mansard'), (13, 12, 4, 'side'), (12, 12, 4, 'front'), (15, 12, 3, 'side'), (14, 12, 3, 'side')])
    for s, side in ((1, 'R'), (-1, 'L')):
        y = 16.4
        for i, it in enumerate(av[side]):
            if it is None: y = 78; continue
            w, d, fl_, rf = it
            if y + w > (70 if near else 298): break
            tops.append((f'{side}{i + 1}', one(f'{side}{i + 1}', s * (15 + d / 2), y + w / 2, -s * Q, w=w, d=d, floors=fl_, roof=rf, lod=0 if y < 45 else 1, sides=(1, 1), balc=.10 if y < 45 else 0, base=3))); y += w + (.02 if r.random() < .8 else 3.5)
    print('[city] tops', [(n, round(t, 1)) for n, t in tops])
    if near: return smoke, st, []
    # rows of copies
    LIB = [(w, d, f, rf) for w, d, f, rf in [(9.5, 12, 3, 'side'), (12, 12, 3, 'side'), (8, 13, 3, 'front'), (10, 13, 4, 'front'), (13, 12, 4, 'side'), (15, 12, 4, 'side'), (9, 12, 4, 'side'), (12, 13, 4, 'mansard'), (8.5, 14, 4, 'front'), (11, 12, 5, 'side'), (14, 12, 5, 'side'), (16, 13, 5, 'mansard'), (9, 13, 5, 'front'), (10.5, 13, 5, 'front'), (12, 12, 5, 'side'), (17, 13, 5, 'side'), (13, 13, 6, 'side'), (15, 13, 6, 'mansard'), (9.5, 13, 6, 'front'), (11.5, 13, 6, 'front'), (14, 12, 6, 'side'), (18, 14, 6, 'mansard'), (12, 13, 7, 'side'), (15, 13, 7, 'side'), (10, 13, 7, 'front'), (13, 14, 3, 'hip'), (16, 14, 4, 'hip'), (11, 12, 3, 'front')]]
    lib = [house(('lib', i), w=w, d=d, floors=f, roof=rf, lod=1, sides=(1, 1), back=False) for i, (w, d, f, rf) in enumerate(LIB)]; objs = [m.obj(f'lib{i}', c, mats) for i, m in enumerate(lib)]; put = [[] for _ in lib]; ids_ = [[] for _ in lib]; free = []
    def blocked(x, y, rad):
        if abs(x) < 30.5 + rad and y < 305: return True
        if y > 402 and abs(x - float(road_x(y))) < 7 + rad: return True
        if y < 17 + rad and abs(x) < 41 + rad: return True
        if math.hypot(x + 34, y - 62) < 15 + rad: return True
        if math.hypot(x - 53, y - 120) < 22 + rad: return True
        c0, c1 = CATH; d = Vector((math.sin(-c1), math.cos(c1))); q = Vector((x - c0[0], y - c0[1])); k = clamp(q @ d, 0, 52); return (q - d * k).length < 15 + rad
    def row(sx, y0, th, x0, x1, lo, hi, amp=5.0, key=0):
        x = x0; prev = None
        while x < x1:
            want = lerp(lo, hi, r.random()); near_ = [i for i, L_ in enumerate(LIB) if abs(L_[2] - want) <= 1.0] or [0]; i = int(r.choice([q for q in near_ if q != prev] or near_)); prev = i; w, d = LIB[i][:2]; xm = x + w / 2; ph = xm / 34 + key * 1.7; t = th + amp / 34 * math.cos(ph); y = y0 - math.tan(th) * xm + amp * math.sin(ph); X = sx * xm; rz = -sx * -t * -1 if 0 else -sx * t
            if sx < 0: rz = t
            x += w * math.cos(t) + (.05 if r.random() < .82 else r.uniform(2.5, 7))
            if y < -8 + d or blocked(X, y, 6.5): free.append((X, y)); continue
            fx, fy = X + math.sin(rz) * d / 2, y - math.cos(rz) * d / 2; z = float(min(terrain(fx, fy), terrain(X, y) + 1)); iid = r.random() * .97 + .01; put[i].append(Matrix.Translation((X, y, z)) @ Matrix.Rotation(rz + r.normal() * .012, 4, 'Z')); ids_[i].append(iid); H.setdefault('spots', []).append((X, y)); (y < 260 and LIB[i][3] != 'front') and H.setdefault('eaves', []).append(tuple((X + s_ * w / 2 * math.cos(rz) + math.sin(rz) * (d / 2 + .5), y + s_ * w / 2 * math.sin(rz) - math.cos(rz) * (d / 2 + .5), z + 4.3 + 3.4 * LIB[i][2]) for s_ in (-1, 1))); st.append((X + math.sin(rz) * (d / 2 + 5), y - math.cos(rz) * (d / 2 + 5)))
            if y < 260 and r.random() < .30 and lib[i].smoke: px, py, pz = lib[i].smoke[int(r.integers(len(lib[i].smoke)))]; a, b = math.cos(rz), math.sin(rz); smoke.append((X + px * a - py * b, y + px * b + py * a, z + pz))
    for sx in (-1, 1):
        row(sx, 0.6, 0, 41.5, 230, 5, 7, 0, 1)
        for k in range(9):
            y0 = 33 + 31.5 * k; th = [.05, .12, .20, .26, .30, .30, .24, .14, .04][k] * (1.15 if sx < 0 else .8); top_ = 1.22 * (y0 + 40) + 45; row(sx, y0 + (0 if sx < 0 else 6), th, 44, top_, *((3.2, 5.8) if k < 5 else (2.8, 4.6)), 5.0 if k else 2, 10 * sx + k)
        for k in range(12):
            for q in range(5 - k // 3 if k > 4 else 1): e0, e1 = (3, 1.05 * (430 + 40 * k)) if k < 5 else (lambda a, b: (17 + a * 560, 17 + a * 560 + 40 + b * 110))(*rng('fr', sx, k, q).random(2)); row(sx, 436 + 34 * k + 1.6 * k * k + 9 * q, .05 + .02 * k, e0, e1, 2.6, 5.0 if k < 3 else 3.6, 7, 100 * sx + k)
    # gardens on this bank, left and right of the avenue: from up high the river is open there and carries the light of the fireworks
    gone = 0
    for i in range(len(put)): k_ = [q for q, m in enumerate(put[i]) if not garden(*m.translation[:2])]; gone += len(put[i]) - len(k_); put[i] = [put[i][q] for q in k_]; ids_[i] = [ids_[i][q] for q in k_]
    H['spots'] = [p for p in H.get('spots', []) if not garden(*p)]; H['eaves'] = [e for e in H.get('eaves', []) if not garden((e[0][0] + e[1][0]) / 2, (e[0][1] + e[1][1]) / 2)]; smoke[:] = [p for p in smoke if not garden(p[0], p[1])]; st[:] = [p for p in st if not garden(p[0], p[1])]; print(f'[city] {gone} houses made way for the river gardens')
    n = 0
    for i, o in enumerate(objs):
        if put[i]: scatter(f'rows{i}', o, put[i], c, dict(iid=ids_[i])); n += len(put[i])
        o.hide_render = True
    print(f'[city] {n} copies of {len(lib)} houses, {sum(len(o.data.vertices) for o in objs) / 1e3:.0f}k points in them'); return smoke, st, free
CATH = ((-196, 178), math.radians(27))

def put_ground(c, mats, st):
    xs = np.unique(np.concatenate([np.arange(-1400, -300, 25), np.arange(-300, 300.1, 5), np.arange(320, 1401, 25), [-7, -9, 7, 9]])); ys = np.unique(np.concatenate([np.arange(-7, 300, 5), [300, 306, 307.9, 308.1, 312, 398, 401.9, 402.1, 406], np.arange(410, 700, 12), np.arange(700, 2600, 45)])); X, Y = np.meshgrid(xs, ys); Z = terrain(X, Y) - .02; s = np.zeros_like(X); P = np.array(st or [(0.0, 5000.0)])
    for i in range(0, len(P), 200): q = P[i:i + 200]; d2 = ((X[..., None] - q[:, 0]) ** 2 + (Y[..., None] - q[:, 1]) ** 2).min(-1); s = np.maximum(s, np.clip(1.5 - np.sqrt(d2) / 9, 0, 1))
    s = np.maximum(s, np.where(Y < 405, np.clip((17 - np.abs(X)) / 4, 0, 1), np.clip((8 - np.abs(X - road_x(Y))) / 5, 0, .8))); s = np.where(Y > 406, s * .30, s); wood = sm((Y - 500) / 160) * sm((fbm(X / 160, Y / 160, 8, 3) - .40) / .10) * (s < .2); wood[Y > 1500] = 1
    n, m = X.shape; i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij'); k = i * m + j; me = mesh('land', np.stack([X, Y, Z], -1).reshape(-1, 3), np.stack([k, k + 1, k + m + 1, k + m], -1).reshape(-1, 4), True)
    for nme, v in (('st', s), ('wood', wood)): a = me.attributes.new(nme, 'FLOAT', 'POINT'); a.data.foreach_set('value', v.astype(np.float32).ravel())
    g = cm.ground(); add('land', me, c, mat=g)
    for q in ((-230, -48, -37, -7), (48, 230, -37, -7)): me = mesh('street', [(q[0], q[2], 92), (q[1], q[2], 92), (q[1], q[3], 92), (q[0], q[3], 92)], [(0, 1, 2, 3)]); a = me.attributes.new('st', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.ones(4, np.float32)); add('street', me, c, mat=g)
    add('river', mesh('river', [(-1400, RIVER[0] - 1, ZW), (1400, RIVER[0] - 1, ZW), (1400, RIVER[1] + 1, ZW), (-1400, RIVER[1] + 1, ZW)], [(0, 1, 2, 3)]), c, mat=cm.water())
    # quay walls and the bridge
    mb = MB(.3, 1.0); 
    for y, nn in ((RIVER[0], 1), (RIVER[1], -1)): f = Fr((700 * nn, y, 84), (0, nn)); boxes(mb, f, [(0, 1400, 0, 8.9, -.6, 0)], 'wall'); snowbars(mb, f, [(0, 1400, 8.9, .3, -.6, .05)], k=300)
    for sx in (-1, 1):
        f = Fr((sx * 9.5, RIVER[0] if sx > 0 else RIVER[1], 0), (sx, 0)); L = RIVER[1] - RIVER[0]; n = 4; w = L / n; q = np.linspace(0, math.pi, 17)
        for k in range(n): u = w * (k + .5); a = np.stack([u + (w / 2 - 1.6) * -np.cos(q), 85.5 + 5.2 * np.sin(q)], -1); t = np.stack([a[:, 0], 0 * q + 92.4], -1); mb.grid(np.stack([f.p(t[:, 0], t[:, 1]), f.p(a[:, 0], a[:, 1]), f.p(a[:, 0], a[:, 1], -9)]), 'wall', smooth=False); boxes(mb, f, [(w * k - 1.6, w * k + 1.6, 83, 92.4, 0, .9)], 'wall'); snowbars(mb, f, [(w * k - 1.6, w * k + 1.6, 92.4, .3, 0, .9)])
        boxes(mb, f, [(0, L, 92.3, 93.4, -.4, .15)], 'trim'); snowbars(mb, f, [(0, L, 93.4, .22, -.4, .15)], k=60)
    mb.put([(-9.5, RIVER[0], 92.3), (9.5, RIVER[0], 92.3), (9.5, RIVER[1], 92.3), (-9.5, RIVER[1], 92.3)], [(0, 1, 2, 3)], 'snow') if 0 else None; mb.obj('bridge', c, mats); me = mesh('deck', [(-9.4, RIVER[0], 92.3), (9.4, RIVER[0], 92.3), (9.4, RIVER[1], 92.3), (-9.4, RIVER[1], 92.3)], [(0, 1, 2, 3)]); a = me.attributes.new('st', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.ones(4, np.float32)); add('deck', me, c, mat=g)

def put_lamps(c, mats, st):
    P = [(s * 12.9, y) for y in np.arange(-5, 300, 21) for s in (-1, 1)] + [(s * 8.8, y) for y in np.arange(RIVER[0] + 6, RIVER[1], 16.5) for s in (-1, 1)] + [(float(road_x(y)) + s * 5.5, y + 9 * s) for y in np.arange(RIVER[1] + 14, 1000, 27) for s in (-1, 1)] + [(x, -8.2) for x in list(range(-200, -14, 24)) + list(range(20, 200, 24))] + [(x, -33.8) for x in (-44, -29, -13.5, 13.5, 29, 44)]
    P += [p for i, p in enumerate(st) if i % 2 == 0]; Z = [92.3 if abs(x) < 16 and y < 404 else float(terrain(x, y)) for x, y in P]; po = lamppost().obj('lamppost', c, mats); M_ = [Matrix.Translation((x, y, z)) for (x, y), z in zip(P, Z)]; scatter('lampposts', po, M_, c)
    bulb = add('bulb', mesh('bulb', *revolve([(.0, 5.08), (.11, 5.10), (.21, 5.38), (.22, 5.55), (.0, 5.66)], 10, 'Z'), True), c, mat=glow('c_bulb', (1, .56, .22), 26)); ghost(scatter('bulbs', bulb, M_, c), True, False, False, True, False)
    for (x, y), z in zip(P, Z):
        if y < 135 and abs(x) < (46 if y < -4 else 30): lamp('street', c, (x, y, z + 5.35), 'POINT', None, 420 if y > -4 else 300, .22, cm.AMBER)

def put_strings(c, eaves):
    """strings of small warm bulbs along a few eaves: it is New Year's Eve"""
    r = rng('strings'); P = []
    for (x0, y0, z0), (x1, y1, z1) in eaves:
        if r.random() > .10: continue
        n = int(math.dist((x0, y0), (x1, y1)) / .7); t = np.linspace(0, 1, n); P += [(x0 + (x1 - x0) * q, y0 + (y1 - y0) * q, z0 - .25 - .16 * abs(math.sin(q * n * .7 / 2.6 * math.pi))) for q in t]
    b = add('fairy', mesh('fairy', *revolve([(0, -.055), (.05, 0), (0, .055)], 6, 'Z')), c, mat=glow('c_fairy', (1, .62, .27), 16)); ghost(scatter('fairies', b, [Matrix.Translation(p) for p in P], c), True, False, False, False, False); print('[city] small bulbs', len(P))

def put_trees(c, mats, free):
    r = rng('trees'); T_ = [tree(k, h).obj(f'tree{k}', c, mats) for k, h in enumerate((10, 12, 9, 13, 11))]; P = [(x + r.normal() * 3, y + r.normal() * 3) for x, y in free if y > 25 and abs(x) > 33 and r.random() < .5] + [(s * 13.2, y) for y in np.arange(6, 295, 21) for s in (-1, 1)]
    for a in np.linspace(0, 6.28, 14)[:-1]: P.append((53 + 28 * math.cos(a), 120 + 28 * math.sin(a)))
    for _ in range(130): x, y = -196 + r.normal() * 55, 190 + r.normal() * 42; P.append((x, y))
    g = rng('garden'); P += [(s * (31 + 58 * a), 203 + 40 * b) for s in (-1, 1) for a, b in g.random((16, 2))] + [(s * x, 300.5) for s in (-1, 1) for x in np.arange(34, 92, 11.5)]
    P = [(x, y) for x, y in P if math.hypot(x + 34, y - 62) > 11 and (abs(x) > 28 or abs(abs(x) - 13.2) < .1)]; w = r.integers(0, 5, len(P))
    for k, o in enumerate(T_): scatter(f'trees{k}', o, [Matrix.Translation((x, y, float(terrain(x, y)))) @ Matrix.Rotation(r.uniform(0, 6.28), 4, 'Z') @ Matrix.Scale(r.uniform(.75, 1.15), 4) for (x, y), i in zip(P, w) if i == k], c)

def put_firs(c, mats):
    """spruces: woods on the far slopes and along the ridge, a few in the gardens on this side"""
    r = rng('firs'); F_ = [fir(k, h).obj(f'fir{k}', c, mats) for k, h in enumerate((15, 12, 17))]; x, y = r.uniform(-1300, 1300, 26000), r.uniform(425, 1700, 26000); d = fbm(x / 160, y / 160, 8, 3); ok = (d > .40 + .10 * r.random(26000)) & (y > 500 + 120 * r.random(26000)) & (np.abs(x - road_x(y)) > 9) & (np.abs(x) < 1.2 * (y + 60)); x, y = x[ok][:9000], y[ok][:9000]
    q = r.uniform(size=(420, 2)); gx = np.where(q[:, 0] < .5, -1, 1) * (45 + 190 * np.abs(q[:, 0] - .5) * 2); gy = 20 + 225 * q[:, 1]; x, y = np.concatenate([x, gx]), np.concatenate([y, gy]); z = terrain(x, y); w = r.integers(0, 3, len(x)); s = r.uniform(.6, 1.25, len(x)); a = r.uniform(0, 6.28, len(x))
    hs = np.array(H['spots']); keep = np.ones(len(x), bool)
    for i in range(0, len(x), 500): keep[i:i + 500] = np.hypot(x[i:i + 500, None] - hs[:, 0], y[i:i + 500, None] - hs[:, 1]).min(1) > 10
    keep &= ~((np.hypot(x + 34, y - 62) < 14) | (np.hypot(x - 53, y - 120) < 26) | (np.hypot(x - CATH[0][0], y - CATH[0][1]) < 40))
    for k, o in enumerate(F_): scatter(f'firs{k}', o, [Matrix.Translation((x[i], y[i], z[i])) @ Matrix.Rotation(a[i], 4, 'Z') @ Matrix.Scale(s[i], 4) for i in np.nonzero(keep & (w == k))[0]], c)
    print('[city] spruces', int(keep.sum()))

# ------------------------------------------------------------------ smoke from chimneys: one soft ribbon each, turned to us; stands still while the world does
def put_smoke(c, tops):
    r = rng('smoke'); V, F, U, A = [], [], [], []; eye = np.array([0, -38, 134.0]); keep = [p for p in tops if r.random() < .42]
    for p in keep:
        p = np.array(p); n = 16; t = np.linspace(0, 1, n); L = r.uniform(7, 15); w0 = r.uniform(.8, 1.3); path = p + np.stack([L * (.10 * t + .55 * t ** 1.7) * r.uniform(.8, 1.3), .12 * L * t * r.normal(), L * (t - .25 * t * t)], -1); path[:, 0] += .25 * L * .12 * np.sin(t * 7 + r.uniform(0, 6)); side = np.cross(np.gradient(path, axis=0), path - eye); side /= np.linalg.norm(side, axis=1)[:, None]; w = (.16 + 1.9 * t ** .8) * w0; k = len(V) * 2 * n
        V.append(np.stack([path - side * w[:, None], path + side * w[:, None]], 1).reshape(-1, 3)); i = np.arange(n - 1) * 2 + k; F.append(np.stack([i, i + 1, i + 3, i + 2], -1)); U.append(np.stack([np.stack([0 * t - 1, t * L], -1), np.stack([0 * t + 1, t * L], -1)], 1).reshape(-1, 2)); s = r.random(); A.append(np.stack([0 * t + s, t, 0 * t + r.uniform(.5, 1)], -1).repeat(2, 0))
    me = mesh('smoke', np.concatenate(V), np.concatenate(F), True)
    a = me.attributes.new('su', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.concatenate([np.concatenate(U), np.concatenate(A)[:, :1]], 1).astype(np.float32).ravel()); a = me.attributes.new('sv', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.concatenate(A).astype(np.float32).ravel())
    with NewMat('c_smoke') as m:
        u, l, s = xyz(attr('su')); _, t, st = xyz(attr('sv')); w = nd('ShaderNodeValue'); w.k.node.name = 'now'; w.k.node.outputs[0].default_value = 1.0; q = vec(u * (t * 1.5 + .5), l * .55 - w * 1.3, s * 50.0); n = noise(q, 1.1, 5.0, .6, .5); n2 = noise(vec(u * (t + .4), l * .25 - w * .6, s * 91.0), 1.0, 2.0)
        al = M('POWER', sat(1.0 - u * u), 1.4) * step(n + (n2 - .5) * .5 + (1.0 - t) * .22, .36, .72) * step(t, .0, .05) * (1.0 - step(t, .45, 1.0)) * st * .62; e = G.nt.nodes.new('ShaderNodeEmission'); feed(e.inputs[0], mix(step(t, .0, .35), (1, .80, .62), (.93, .95, 1.0))); feed(e.inputs[1], (n * .6 + .7) * .115); tr = G.nt.nodes.new('ShaderNodeBsdfTransparent'); mm = G.nt.nodes.new('ShaderNodeMixShader'); feed(mm.inputs[0], al); feed(mm.inputs[1], V_(tr)); feed(mm.inputs[2], V_(e)); m.out(V_(mm))
    m.m['nohaze'] = 1; o = add('smoke', me, c, mat=m.m); ghost(o, True, False, False, False, True); H['smoke'] = m.m.node_tree.nodes['now'].outputs[0]; dynval(m.m.node_tree, 'nodes["now"].outputs[0].default_value')
def V_(n): return V_cls(n.outputs[0])
V_cls = type(V(None)) if False else globals()['V']

# ------------------------------------------------------------------ fireworks: every star is a thin ribbon along its own path, computed from one clock
class Sky:
    tail = staticmethod(lambda q: 1 - .72 * q); shine = (9.5, 2.2, 1.15)
    def __init__(s): s.D = {k: [] for k in ('c', 'v', 'o')}; s.S = []; s.F = []; s.n = 0
    def stars(s, c, v, t0, trail, life, drag, grav, width, heat, seg=14, hue=0.0):
        """c, v: (n,3) start and speed; trail: seconds of path that glow behind each star"""
        c, v = np.broadcast_arrays(np.atleast_2d(np.asarray(c, float)), np.atleast_2d(np.asarray(v, float))); n = len(c); q = np.linspace(0, 1, seg + 1); view = c - np.array([0, -36, 140.0]); sd = np.cross(v + 1e-6, view); sd /= np.linalg.norm(sd, axis=1)[:, None] + 1e-9
        B = lambda x: np.broadcast_to(np.asarray(x, float), n); taper = np.clip(np.minimum(1, (1 - q) * 1.25) ** .8, .02, 1); taper[0] = .55
        for k, X in (('c', c), ('v', v), ('o', sd * B(width)[:, None])): s.D[k].append(np.repeat(np.repeat(X[:, None], seg + 1, 1)[:, :, None], 2, 2) * (np.array([-1, 1])[None, None, :, None] * taper[None, :, None, None] if k == 'o' else 1))
        A = np.stack([B(t0)[:, None] + 0 * q, B(trail)[:, None] * q, B(life)[:, None] + 0 * q, B(drag)[:, None] + 0 * q, B(grav)[:, None] + 0 * q, B(heat)[:, None] * s.tail(q), B(hue)[:, None] + 0 * q, q[None] + 0 * B(1)[:, None]], -1); s.S.append(np.repeat(A[:, :, None], 2, 2).reshape(-1, 8))
        i, j = np.meshgrid(np.arange(n), np.arange(seg), indexing='ij'); b = s.n + (i * (seg + 1) + j) * 2; s.F.append(np.stack([b, b + 1, b + 3, b + 2], -1).reshape(-1, 4)); s.n += n * (seg + 1) * 2
    def where(s, c, v, tau, drag, grav): k = (1 - np.exp(-drag * tau)) / drag; return c + v * k[..., None] - np.array([0, 0, 1.0]) * (grav * (tau - k) / drag)[..., None]
    def shell(s, key, c, t0, R=40, n=150, kind='gold', w=1.0):
        """one burst: stars, then the glitter they shed"""
        r = rng('shell', key); d = r.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; K = dict(gold=(1.7, 5.6, 1.32, 3.8), willow=(1.25, 5.5, 1.9, 4.6), peony=(2.3, 3.5, .42, 2.2))[kind]; drag, grav, trail, life = K; sp = R * drag / (1 - math.exp(-drag * 1.35)) * (.66 + .40 * r.random(n) ** .6); v = d * sp[:, None]; c = np.asarray(c, float); hue = r.random()
        s.stars(c, v, t0, trail * r.uniform(.8, 1.15, n), life * r.uniform(.8, 1.1, n), drag, grav, .135 * w * r.uniform(.55, 1.35, n), .35 + 1.15 * r.random(n) ** 1.6, 16, hue)
        m = n * (15 if kind != 'peony' else 3); i = r.integers(0, n, m); ts = r.uniform(.12, 2.4, m) ** 1.0; p = s.where(c, v[i], ts, drag, grav); e = np.exp(-drag * ts); u = v[i] * (e * .22)[:, None] + r.normal(size=(m, 3)) * 1.5; s.stars(p, u, t0 + ts, r.uniform(.12, .34, m), r.uniform(.6, 1.6, m), 1.2, 7.0, .125 * w * r.uniform(.6, 1.3, m), r.uniform(.4, 1.5, m), 3, hue)
    def shares(s, step_):
        """the stars sorted into groups that burn at about the same time: a group is only there while it burns"""
        G_, t0 = {}, min(float(a[:, 0].min()) for a in s.S)
        for i, C in enumerate(s.D['c']):
            n, m = C.shape[:2]; A = s.S[i].reshape(n, m, 2, 8); k = np.floor((A[:, 0, 0, 0] - t0) / step_).astype(int) * 2 + (A[:, 0, 0, 2] > 1.8)
            for g in np.unique(k): w = k == g; G_.setdefault(int(g), []).append((*[s.D[q][i][w] for q in ('c', 'v', 'o')], A[w]))
        for g, L in sorted(G_.items()):
            t = Sky(); t.shine = s.shine
            for C, V, O, A in L:
                n, m = C.shape[:2]; t.D['c'].append(C); t.D['v'].append(V); t.D['o'].append(O); t.S.append(A.reshape(-1, 8)); i, j = np.meshgrid(np.arange(n), np.arange(m - 1), indexing='ij'); b = t.n + (i * m + j) * 2; t.F.append(np.stack([b, b + 1, b + 3, b + 2], -1).reshape(-1, 4)); t.n += n * m * 2
            A = np.concatenate(t.S); yield t, float(A[:, 0].min()), float((A[:, 0] + A[:, 2]).max())
    def build(s, c, name='fireworks', like=None):
        """like: another group already built, whose clock and material this one shares"""
        P = np.concatenate([x.reshape(-1, 3) for x in s.D['c']]); me = mesh(name, P, np.concatenate(s.F)); A = np.concatenate(s.S)
        for k in ('v', 'o'): a = me.attributes.new('f' + k, 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.concatenate([x.reshape(-1, 3) for x in s.D[k]]).astype(np.float32).ravel())
        for i, k in enumerate(('t0', 'lag', 'life', 'drag', 'grav', 'heat', 'hue', 'q')): a = me.attributes.new('f' + k, 'FLOAT', 'POINT'); a.data.foreach_set('value', A[:, i].astype(np.float32))
        if like: ob = add(name, me, c, mat=like.data.materials[0]); ob.modifiers.new('fly', 'NODES').node_group = like.modifiers[0].node_group; return ghost(ob, True, False, False, True, True)
        with NewMat('c_spark') as m:
            h = attr('hot', out='Fac'); hue = attr('fhue', out='Fac'); col = mix(step(h, .25, s.shine[2]), (1, .36, .075), mix(hue, (1, .58, .20), (1, .70, .36))); col = mix(step(hue, 1.0, 1.7) * step(h, .1, .6), col, (1, .83, .63)); e = G.nt.nodes.new('ShaderNodeEmission'); feed(e.inputs[0], col); feed(e.inputs[1], (h * h * s.shine[0] + h * s.shine[1]) * mx(ex(raylen() * (-1.0 / 800.0)), .30)); m.out(V_(e)); m.m['nohaze'] = 1      # the haze only dims them: laid over them it turned the farthest ones into dark stars
        ob = add(name, me, c, mat=m.m); ng = bpy.data.node_groups.new(name, 'GeometryNodeTree'); ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); old = G.nt; G.nt = ng; gi, go = ng.nodes.new('NodeGroupInput'), ng.nodes.new('NodeGroupOutput')
        def at(k, kind='FLOAT'): n = ng.nodes.new('GeometryNodeInputNamedAttribute'); n.data_type = kind; n.inputs['Name'].default_value = 'f' + k; return V_cls([x for x in n.outputs if x.enabled and x.name == 'Attribute'][0])
        now = ng.nodes.new('ShaderNodeValue'); now.name = 'now'; age = V_(now) - at('t0'); tau = mx(age - at('lag'), 0.0); dr = at('drag'); k = (1.0 - ex(tau * dr * -1.0)) / dr; life = sat(age / at('life')); burn = (1.0 - life * life * life) * (age > 0.0); pos = VM('ADD', VM('SCALE', at('v', 'FLOAT_VECTOR'), s=k + (1.2 - at('q')) * 3e-4), vec(0.0, 0.0, (tau - k) / dr * at('grav') * -1.0)); pos = VM('ADD', pos, VM('SCALE', at('o', 'FLOAT_VECTOR'), s=mx(burn * sat(tau * 30.0 + .15), 1e-3)))      # stars that wait or are burnt out stay slivers a hair wide, each in its own place: thousands of faces folded into one point cost minutes of sorting
        sp = ng.nodes.new('GeometryNodeSetPosition'); ng.links.new(gi.outputs[0], sp.inputs['Geometry']); feed(sp.inputs['Offset'], pos); st = ng.nodes.new('GeometryNodeStoreNamedAttribute'); st.data_type = 'FLOAT'; st.domain = 'POINT'; st.inputs['Name'].default_value = 'hot'; feed([x for x in st.inputs if x.enabled and x.name == 'Value'][0], at('heat') * burn * (ex(age * -1.1) * .45 + .85) * sat(age * 3.2 + .22)); ng.links.new(sp.outputs[0], st.inputs['Geometry']); ng.links.new(st.outputs[0], go.inputs[0]); G.nt = old
        md = ob.modifiers.new('fly', 'NODES'); md.node_group = ng; ghost(ob, True, False, False, True, True); H.setdefault('now', []).append(ng.nodes['now'].outputs[0]); dynval(ng, 'nodes["now"].outputs[0].default_value'); return ob
EARLY = (70.0, 330.0, 230.0)

def put_fire(c, seg):
    s = Sky(); s.shell('early', EARLY, -.42, 42, 330, 'gold', .95); s.stars([(66, 330, 96)], [(1.5, 0, 98)], -3.0, .8, 3.3, .35, 9.8, .16, .35, 14)
    if tl.OPENING and seg == 'roof': s.tail = lambda q: (1 - q) ** 2.4      # next to the bottle it must read as a spark that climbs, not as a stick
    if seg != 'midnight': x, y, z, t, _ = cg.FIRST; cg.comet(s, x + 26, y, (x, y, z), cg.W0(t), 2.3, .95, 'first')      # the next rocket, halted on its way up; it bursts right after midnight
    s.build(c, 'early')
    L_ = lamp('early_light', c, (300, 85, 262), 'SUN', (0, 10, 131), .2, math.radians(9), (1, .60, .25))      # it comes a little more from the side than the burst itself: that shows the shape of roofs and snow; H['early'] = L_.data; dynval(L_.data, 'energy')
    nt = bpy.context.scene.world.node_tree; H['gold'] = nt.nodes['gold'].outputs[0]; dynval(nt, 'nodes["gold"].outputs[0].default_value')

def build(seg='all', **o):
    H.clear(); c = coll('city'); mats = cm.house_mats(); low = seg == 'fall'; smoke, st, free = put_houses(c, mats, low); put_ground(c, mats, st); put_lamps(c, mats, st); cr.R_['mats'] = mats; cr_m = cr.build_road(c, seg, mats); cr.street_life(c, mats, cr_m, seg); cr.build_glow(c); cf.build(c, mats); cm.clouds(); put_fire(c, seg)
    lamp('moon', c, (-300, -260, 520), 'SUN', (0, 60, 0), .21, math.radians(24), (.64, .77, 1.0))
    if low: n = sum(len(m.vertices) for m in bpy.data.meshes); print(f'[city] {seg}: {n / 1e6:.2f} M points', flush=True); return
    cg.G_.clear(); seg in ('midnight', 'all') and cg.build(c, Sky)
    put_strings(c, H['eaves']); put_trees(c, mats, free); put_firs(c, mats)
    H['hands'], H['q'], H['n'] = clocktower(c, mats); z = float(terrain(CATH[0][0], CATH[0][1])); cathedral(c, mats, (*CATH[0], z), CATH[1]); opera(c, mats, (53, 120, float(terrain(53, 120))), math.radians(-14)); put_smoke(c, smoke)
    # warm lamps at the foot of the tower and of the cathedral
    T_ = Vector((CLOCK.x, CLOCK.y, 0)); q = H['q']
    for dx, dz, w in ((-5.5, 131.2, 9000), (5.5, 131.2, 9000)): p = T_ + q @ Vector((dx, -10.5, dz)); lamp('flood', c, p, 'SPOT', T_ + q @ Vector((dx * .35, -4.5, 160)), w, .25, (1, .68, .36), 62, .9)
    p = T_ + q @ Vector((11, -6, 131)); lamp('flood', c, p, 'SPOT', T_ + q @ Vector((5, 0, 162)), 7000, .25, (1, .68, .36), 62, .9)
    for dx in (-4.6, 4.6): p = T_ + q @ Vector((dx, -8.6, 159.9)); lamp('flood', c, p, 'SPOT', T_ + q @ Vector((dx * .75, -5.6, 171)), 620, .2, (1, .70, .40), 95, .9)
    for dx in (-3.5, 3.5): p = T_ + q @ Vector((dx, -8.4, 176.6)); lamp('flood', c, p, 'SPOT', T_ + q @ Vector((dx * .3, -2.0, 186)), 1500, .2, (1, .66, .34), 80, .9)
    C = Vector((*CATH[0], z)); q2 = Quaternion((0, 0, 1), CATH[1])
    for dx, dy, w in ((-13, -16, 42000), (13, -16, 42000), (26, 24, 30000)): lamp('dom', c, C + q2 @ Vector((dx, dy, 3)), 'SPOT', C + q2 @ Vector((dx * .5, dy * .4 + 6, 42)), w, .5, (1, .64, .34), 70, .9)
    n = sum(len(m.vertices) for m in bpy.data.meshes); print(f'[city] {seg}: {n / 1e6:.2f} M points, {sum(1 for x in bpy.data.objects if x.type == "LIGHT")} lights', flush=True)

def pose(t):
    w = tl.world(t); cr.pose(t); cg.pose(t)
    if 'hands' in H:
        for k, f in (('h', tl.hour_hand), ('m', tl.minute_hand), ('s', tl.second_hand)): H['hands'][k].rotation_quaternion = H['q'] @ Quaternion((0, 1, 0), f(t))
    if 'smoke' in H: H['smoke'].default_value = w
    for x in H.get('now', []): x.default_value = w
    if 'early' in H: a = max(w + .42, 0.); on = ease(w, -.42, -.24); H['gold'].default_value = on * math.exp(-a * .5) * clamp(1 - (a / 3.8) ** 3); H['early'].energy = on * 1.9 * math.exp(-a * .55) * clamp(1 - (a / 3.8) ** 3) + .01
