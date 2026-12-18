"""CROWD: a clay city built from hundreds of them. His half points left, Dot's half points right.
blender -b --factory-startup -P w_crowd.py -- out.png [samples] [scale]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figs import *
from film import *
sm, sc = SAMPLES, SCALE; DRAIN, FIG = [], []; PAPER = '#EFE7D8'
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
setup(samples=sm, scale=sc, bloom=.14); s = bpy.context.scene; w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.05, .045, .07, 1)

def clay(name, base=None):
    m = Mat(name, rough=.62, Subsurface_Weight=.10, Subsurface_Radius=(.5, .25, .15), Subsurface_Scale=.05, Specular_IOR_Level=.38); wp = m.n('ShaderNodeNewGeometry', 0); co = m.obj(); col = m.n('ShaderNodeAttribute', 0, attribute_name='paint') if base is None else m.n('ShaderNodeRGB'); rnd = m.n('ShaderNodeObjectInfo', 5) if name != 'pair' else .5
    if base: m.t.nodes[-2].outputs[0].default_value = hexc(base)
    col = m.n('ShaderNodeHueSaturation', Color=col, Hue=m.math('ADD', .488, m.math('MULTIPLY', rnd, .024)), Value=m.math('ADD', .82, m.math('MULTIPLY', rnd, .30))); dr = m.t.nodes.new('ShaderNodeValue'); dr.outputs[0].default_value = 0.; DRAIN.append((name, dr)); m.set(**{'Base Color': m.mix(dr.outputs[0], m.mix(m.ramp(m.noise(3.5, 6, wp), [(.3, 0.), (.75, .30)]), col, '#5A4636'), PAPER), 'Roughness': m.ramp(m.noise(12, 4, wp), [(.3, .50), (.7, .75)])})
    cell = m.n('ShaderNodeTexVoronoi', 2, Vector=wp, Scale=3.2); d = m.n('ShaderNodeVectorMath', 1, operation='DISTANCE', i0=wp, i1=cell); fp = m.math('SINE', m.math('ADD', m.math('MULTIPLY', d, 260.), m.math('MULTIPLY', m.noise(5, 2, wp), 9.))); mask = m.ramp(m.noise(2.4, 3, wp), [(.48, 0.), (.60, 1.)]); m.bump(m.math('MULTIPLY', fp, mask), .22, .004); m.bump(m.noise(7, 5, wp), .45, .03); return m.m  # fingerprints
CL = clay('clay'); CLP = clay('pair'); GR = clay('earth'); cream, slate, sand, brick, tealc, ochre = (clay('c' + c, c) for c in ('#E8D9BC', '#3C3F4A', '#D8B58C', '#D2571C', '#138A86', '#D9971F'))
# the cast: a few poses each, then hundreds of copies
def cman(key, side, look, ld, mo, up): return paint_mesh('m' + key, lambda p: person(p, .60, ld, look, mo, compact(side, up), True), (-2.9, -2.1, -5.0), (2.9, 1.5, 1.6), .052, CL, key=('cman', key, side, look, ld, mo, up, 1), k=.05, soft=.02)
def cbot(key, side, look, ld): return paint_mesh('d' + key, lambda p: dot(p, look, ld, dot_compact(side)), (-2.1, -1.5, -1.5), (2.1, 1.2, 1.7), .034, CL, key=('cbot', key, side, look, ld, 1), k=.03, soft=.014)
def man(key, side, look, ld, mo, up): return paint_mesh('m' + key, lambda p: person(p, .60, ld, look, mo, pointing(side, up), True), (-3.4, -1.7, -5.0), (3.4, 1.5, 1.6), .052, CL, key=('man', key, side, look, ld, mo, up, 2), k=.05, soft=.02)
def bot(key, side, look, ld): return paint_mesh('d' + key, lambda p: dot(p, look, ld, dot_point(side)), (-2.6, -1.5, -1.5), (2.6, 1.2, 1.7), .034, CL, key=('bot', key, side, look, ld, 2), k=.03, soft=.014)
ML = [cman('a', -1, (-.4, 0.), .10, .0, .12), cman('b', -1, (.35, .05), .25, .10, .30), cman('c', -1, (-.2, -.2), -.05, .16, .02)]; MR = cman('r', 1, (.4, 0.), .1, .10, .2)
DR_ = [cbot('a', 1, (.16, .06), .20), cbot('b', 1, (-.16, .10), .34), cbot('c', 1, (0., 0.), .06)]; DL = cbot('l', -1, (-.16, .05), .25)
for o in ML + [MR] + DR_ + [DL]: o.hide_render = True; o.location = (0, 60, 0)
N = [0]; ROOF = []
def put(src, x, y, z, k, rz=0., rx=0.): o = link(bpy.data.objects.new('copy', src.data)); o.location = (x, y, z); o.scale = (k,) * 3; o.rotation_euler = (rx, rng.normal(0, .03), rz); N[0] += 1; FIG.append((o, o.location.copy(), tuple(o.rotation_euler), k, src.name[0])); return o
MAN = 4.80; pick = lambda A: A[int(rng.integers(0, len(A)))]
lit = [glow('win' + c, c, p) for c, p in (('#FFB65A', 5.), ('#FFD89A', 3.))]
def tower(x, y, kind, tiers, R, k=.215):
    z = 0.; col = brick if kind == 'm' else tealc; th = MAN * k + 1.40 * k if kind == 'm' else 2.7 * k * 1.75
    for i in range(tiers):
        r = R * (1 - .085 * i); lathe('slab', rounded([(0, z), (r, z), (r + .05, z + .07), (r, z + .16), (0, z + .16)], .05), cream if i % 2 == 0 else (ochre if kind == 'm' else sand), None, 80).location = (x, y, 0); z += .16; rc = r * .56; lathe('core', [(rc, z), (rc, z + th)], col, None, 60).location = (x, y, 0); n = int(TAU * rc / .30)
        for q in range(n):
            a = q / n * TAU
            for h in (.30, .62): box('win', (x + rc * math.cos(a), y + rc * math.sin(a), z + th * h), (.04, .13, .20), .012, lit[int(rng.integers(0, 2))] if rng.random() < .72 else slate, rot=(0, 0, a), seg=1)
        n = max(5, int(TAU * r * .84 / (.93 if kind == 'm' else 1.12)))
        for q in range(n):
            a = -math.pi / 2 + (q / n - .5) * TAU + .15 * i; rr = r * .84
            if math.sin(a) > .45: continue
            rz = (a + math.pi / 2) * .72
            if kind == 'm': put(MR if rng.random() < .03 else pick(ML), x + rr * math.cos(a), y + rr * math.sin(a), z + MAN * k, k, rz)
            else: kk = k * 1.52; put(DL if rng.random() < .03 else pick(DR_), x + rr * math.cos(a), y + rr * math.sin(a), z + 1.02 * kk, kk, rz)
        z += th
    r = R * (1 - .085 * tiers); lathe('slab', rounded([(0, z), (r, z), (r + .05, z + .07), (r, z + .16), (0, z + .16)], .05), cream, None, 80).location = (x, y, 0); z += .16
    if kind == 'm':  # a beanie for a roof
        a = np.arange(200) / 200 * TAU; t = np.linspace(0, math.pi / 2, 50)[:, None]; rb = r * .92; P = np.stack([rb * np.cos(t) ** .8 * (1 + .025 * np.abs(np.sin(a * 18))) * np.cos(a), rb * np.cos(t) ** .8 * (1 + .025 * np.abs(np.sin(a * 18))) * np.sin(a), rb * 1.05 * np.sin(t) + .12 + 0 * a], -1); grid('roof', P, ochre).location = (x, y, z); P = np.stack([(rb * 1.04 + .10 * np.cos(q_ := np.linspace(0, TAU, 30)[:, None]) + .03 * np.abs(np.sin(a * 24))) * np.cos(a), (rb * 1.04 + .10 * np.cos(q_) + .03 * np.abs(np.sin(a * 24))) * np.sin(a), .17 + .17 * np.sin(q_) + 0 * a], -1); grid('brim', P, ochre).location = (x, y, z); sculpt('pompom', lambda p: sphere(p, (0, 0, 0), .24) - .05 * vnoise(p * 14, 2), (-.35,) * 3, (.35,) * 3, .02, cream).location = (x, y, z + rb * 1.05 + .28)
    else: o = put(DR_[2], x, y, z + r * .92, r * .95, (0 - x) * -.02); ROOF.append(len(FIG) - 1)  # Dot for a roof
    return z
tower(-3.55, 1.2, 'm', 5, 1.62); tower(3.55, 1.0, 'd', 5, 1.62); tower(-6.1, 4.6, 'm', 7, 1.6); tower(6.2, 4.8, 'd', 8, 1.6); tower(-2.5, 7.2, 'm', 6, 1.35); tower(2.6, 7.6, 'd', 6, 1.35); tower(-5.6, 10.5, 'm', 9, 1.7); tower(5.4, 11., 'd', 10, 1.7); tower(-1.2, 13.5, 'm', 7, 1.3); tower(1.9, 14.5, 'd', 8, 1.3)
# ground and the fork in the road
X, Y = np.meshgrid(np.linspace(-11, 11, 520), np.linspace(-11, 17, 620)); p = np.stack([X.ravel(), Y.ravel(), 0 * X.ravel()], 1).astype(np.float32); rd = U(U(capsule(p, (0, -12, 0), (0, -3.4, 0), 1.25), capsule(p, (0, -3.4, 0), (-9, -.9, 0), 1.0), .9), capsule(p, (0, -3.4, 0), (9, -.9, 0), 1.0), .9); e = np.clip(rd / .06 + .5, 0, 1); z = -.10 + .10 * np.clip(rd / .10 + .5, 0, 1) + .012 * vnoise(p * 2.1, 8); g = grid('ground', np.stack([X, Y, z.reshape(X.shape)], -1)[:, ::1], GR, False); kerb = np.exp(-((rd - .10) / .07) ** 2)[:, None]; col = (1 - e)[:, None] * np.array(hexc('#454854')) + e[:, None] * np.array(hexc('#CDB18B')); col = col * (1 - kerb) + np.array(hexc('#F0E4CC')) * kerb; at = g.data.attributes.new('paint', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.float32(col).ravel())
for y in np.arange(-10, -4.4, .85): box('dash', (0, y, -.07), (.12, .46, .05), .02, cream)
def arrow(x, y, side, size, mat, rz):
    P = [(-1, -.20), (.15, -.20), (.15, -.62), (1, 0), (.15, .62), (.15, .20), (-1, .20)]; cu = bpy.data.curves.new('arrow', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = .03; cu.bevel_depth = .02; sp = cu.splines.new('POLY'); sp.points.add(6); sp.use_cyclic_u = True
    for q, (u, v) in zip(sp.points, P): q.co = (side * u * size, v * size, 0, 1)
    cu.materials.append(mat); o = link(bpy.data.objects.new('arrow', cu)); o.location = (x, y, -.04); o.rotation_euler = (0, 0, rz); return o
arrow(-3.1, -2.55, -1, .62, ochre, -.27); arrow(3.1, -2.55, 1, .62, tealc, .27)
# the two of them, still at it, on a monument in the middle
lathe('plinth', rounded([(0, 0), (1.25, 0), (1.25, .18), (1.05, .24), (1.0, .95), (1.14, 1.02), (1.14, 1.16), (0, 1.16)], .05), cream, None, 120).location = (0, -.9, 0); bpy.data.objects['plinth'].scale = (1.28, 1, 1); k = .34; PM = put(ML[1], -.74, -.9, 1.16 + MAN * k, k, .25); FIG.pop(); box('crate', (.84, -.9, 1.16 + .42), (.70, .70, .84), .06, sand, rot=(0, 0, .2)); PB = put(DR_[1], .84, -.95, 2.0 + .44, .44, -.25); FIG.pop()
# crowds on both sides, facing us
KM, KD = .150, .225
for side, kk, wx, wy_ in ((-1, KM, .66, .36), (1, KD, .80, .52)):
    for row, y in enumerate(np.arange(1.2, -6.6, -wy_)):
        for x in side * np.arange(.45 + (row % 2) * wx / 2, 7.0, wx):
            if float(rd[np.argmin(np.abs(Y[:, 0] - y)) * 520 + np.argmin(np.abs(X[0] - x))]) < .40 or math.hypot(x / 1.28, y + .9) < 1.62 or math.hypot(abs(x) - 3.55, y - 1.1) < 1.95 or rng.random() < .05: continue
            x_, y_ = x + rng.uniform(-.04, .04), y + rng.uniform(-.02, .02); odd = rng.random() < .025
            if (side < 0) != odd: put(MR if odd else pick(ML), x_, y_, MAN * KM, KM, rng.normal(0, .07))
            else: put(DL if odd else pick(DR_), x_, y_, KD + .01, KD, rng.normal(0, .07))
# mugs for cars
CARS = []
def car(x, y, rz, kind):
    E = empty('car', (x, y, -.02)); CARS.append((E, x, y, rz)); E.rotation_euler = (0, 0, rz); E.scale = (.62,) * 3; m = cream; lathe('body', rounded([(0, .16), (.40, .16), (.46, .22), (.48, .92), (.52, .97), (.47, .99), (.43, .93), (.42, .7), (0, .7)], .03), m, E, 80); tube('handle', [(0, .44, .80), (0, .74, .76), (0, .80, .52), (0, .70, .34), (0, .44, .32)], .06, m, E, 40, 16)
    for a, b in ((-.34, -.30), (.34, -.30), (-.34, .30), (.34, .30)): o = lathe('wheel', rounded([(0, -.07), (.17, -.07), (.17, .07), (0, .07)], .03), slate, E, 40); o.location = (a * 1.25, b, .17); o.rotation_euler = (0, math.pi / 2, 0)
    o = link(bpy.data.objects.new('driver', (DR_[0] if kind == 'd' else ML[0]).data)); o.parent = E; o.location = (0, -.02, 1.12 if kind == 'd' else 1.35); o.scale = ((.34 if kind == 'd' else .30),) * 3
car(-.52, -7.3, .10, 'm'); car(.58, -6.2, -.12, 'd'); car(-5.0, -2.0, -1.25, 'm'); car(5.1, -2.05, 1.25, 'd')
# sky: painted backdrop with clay clouds
sk = Mat('sky', '#000000', 1.); co = sk.n('ShaderNodeNewGeometry', 0); h = sk.n('ShaderNodeMapRange', Value=sk.n('ShaderNodeSeparateXYZ', 2, Vector=co), i1=0., i2=17.); sx = sk.n('ShaderNodeMapRange', Value=sk.n('ShaderNodeSeparateXYZ', 0, Vector=co), i1=-12., i2=12.); c = sk.mix(h, sk.mix(sx, '#FFB070', '#8FD6D2'), sk.mix(sx, '#C9508C', '#2C5FA8')); dr = sk.t.nodes.new('ShaderNodeValue'); dr.outputs[0].default_value = 0.; DRAIN.append(('sky', dr)); sk.set(**{'Emission Color': sk.mix(dr.outputs[0], c, PAPER), 'Emission Strength': .62}); mesh('backdrop', [(-26, 26, -6), (26, 26, -6), (26, 26, 30), (-26, 26, 30)], [(0, 1, 2, 3)], sk.m)
cw = clay('cloud', '#F4E7DC')
for x, z, k in ((-2.4, 12.6, 1.0), (2.9, 13.9, 1.2), (.2, 10.2, .7)):
    B = [(rng.uniform(-1.5, 1.5), rng.uniform(-.3, .3), rng.uniform(-.1, .35), rng.uniform(.45, .85)) for _ in range(8)]
    def cf(p, B=B):
        d = None
        for a, b, c_, r in B: e = sphere(p, (a, b, c_), r); d = e if d is None else U(d, e, .12)
        return U(d, 9 + 0 * d, 0)
    o = sculpt('cloud', cf, (-2.6, -1.4, -1.2), (2.6, 1.4, 1.5), .05, cw); o.location = (x, 18, z); o.scale = (k, k * .6, k * .7)
print('FIGURES', N[0])
c = Vector((0, 0, 3)); light('key', (-9, -9, 13), c, 2.2, 3600, '#FFC98A'); light('right', (10, -7, 8), (2, 1, 3), 4, 1500, '#7FE0FF'); light('rimL', (-9, 9, 10), (-3, 1, 4), 3, 2200, '#FF8A3C', spread=130); light('rimR', (9, 9, 10), (3, 1, 4), 3, 2400, '#4AD0FF', spread=130); light('front', (0, -14, 6), (0, 0, 2), 6, 520, '#FFEBD6'); light('deep', (0, 6, 16), (0, 12, 3), 6, 1500, '#FFC7D8')
SKM = bpy.data.materials['sky'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']; PA = [man('b', -1, (.35, .05), .25, .10, .30), man('c', -1, (-.2, -.2), -.05, .16, .02)]; PD = [bot('b', 1, (-.16, .10), .34), bot('a', 1, (.16, .06), .20)]; AIM = camera(50, .17); DUR = 7.0; BEAT = .46
RM = paint_mesh('mrest', man_rest, (-2.4, -2.1, -5.0), (2.4, 1.5, 1.6), .052, CL, key=('mrest', 3), k=.05, soft=.02); RB = paint_mesh('drest', lambda p: dot_bead(p, 0.), (-1.8, -1.5, -1.5), (1.8, 1.2, 1.7), .030, CL, key=('dbead', 0, 4), k=.03, soft=.014)
MX = [man('n', -1, (0., .08), -.14, .07, .12), man('m', -1, (.42, -.06), .02, .0, .12)]; BX = [bot('n', 1, (0., .10), .0), bot('m', 1, (-.20, .04), .12)]
for o in MX + BX + PA + PD + [RM, RB]: o.hide_render = True; o.location = (0, 60, 0)
for o in (PM, PB): o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = CLP
g = bpy.data.objects['ground']; KEEP = {g.name, 'backdrop', PM.name, PB.name} | {o.name for o in ML + [MR] + DR_ + [DL] + MX + BX + PA + PD + [RM, RB]} | {E.name for E, *_ in CARS}
isfig = {o.name for o, *_ in FIG}; SINK = [(o, o.location.copy()) for o in bpy.data.objects if o.parent is None and o.type in ('MESH', 'CURVE') and o.name not in KEEP and o.name not in isfig and not o.name.startswith('cloud')]; CLOUD = [(o, o.location.copy()) for o in bpy.data.objects if o.name.startswith('cloud')]
LIT = [(o.data, o.data.energy, tuple(o.data.color)) for o in bpy.data.objects if o.type == 'LIGHT']; GO = 4.75
def fall(x, y, t, big):  # the far city goes first, the nearest people last; every tower goes as one piece
    q = math.sin(x * 12.9 + y * 78.2) * 43758.5; q -= math.floor(q); d = .50 * (1 - min(1, max(0, (y + 6.6) / 20))) + (.10 if big else .34) * q; return 15.5 * EASE['in2'](seg(t, GO + d * .9, GO + .72 + d * .9))
def chant(t, phase): u = ((t / BEAT) + phase) % 2.; return math.sin(min(1, u / .62) * math.pi) if u < .62 else 0.  # one side jabs, then the other
TW = [(-3.55, 1.2), (3.55, 1.0), (-6.1, 4.6), (6.2, 4.8), (-2.5, 7.2), (2.6, 7.6), (-5.6, 10.5), (5.4, 11.), (-1.2, 13.5), (1.9, 14.5)]
def home_(x, y):
    for a, b in TW:
        if math.hypot(x - a, y - b) < 1.9: return a, b, True
    return x, y, False
TFIG = [home_(p.x, p.y) for _, p, *_ in FIG]; TSINK = [home_(p.x, p.y) for _, p in SINK]
def pose(t):
    quiet = 1 - seg(t, GO - .25, GO + .10); dr = io(seg(t, GO + .05, GO + 1.35))
    for n, v in DRAIN: v.outputs[0].default_value = 0. if n == 'pair' else dr
    for (o, p, r, k, kind), (a, b, big) in zip(FIG, TFIG):
        if not big or p.z > 0:
            sd = -1 if kind == 'm' else 1; q = math.sin(p.x * 31.7 + p.y * 17.3 + p.z * 9.1) * 9173.1; q -= math.floor(q); j = chant(t - .035 * math.hypot(p.x, p.y) - .10 * q, 0. if kind == 'm' else 1.) * quiet * (.75 + .5 * q); z = p.z - fall(a, b, t, big); o.hide_render = z < -6.; o.location = (p.x + sd * .30 * k * j, p.y, z + (.55 if kind == 'm' else .34) * k * j); o.rotation_euler = (r[0], r[1] + sd * (.07 if kind == 'm' else .22) * j, r[2])
    for (o, p), (a, b, big) in zip(SINK, TSINK): z = p.z - fall(a, b, t, big) if o.name.split('.')[0] not in ('plinth', 'crate') else p.z - 2.4 * io(seg(t, GO + .55, GO + 1.35)); o.location = (p.x, p.y, z); o.hide_render = p.z - z > 15.4
    for o, p in CLOUD: o.location = (p.x + .10 * t, p.y, p.z + 9 * EASE['in2'](seg(t, GO, GO + 1.2)))
    for i, (E, x, y, rz) in enumerate(CARS):
        s_ = (t - 2.6) * (.85 if i < 2 else .62); off = 15 * EASE['in2'](seg(t, GO + .30 + .06 * i, GO + 1.1)); E.location = (x - math.sin(rz) * s_, y + math.cos(rz) * s_ if i < 2 else y + .27 * abs(s_) * (1 if s_ > 0 else -1), -.02 + .015 * abs(math.sin(t * 19 + i)) - off); E.rotation_euler = (0, .03 * math.sin(t * 15 + i), rz)
    g.scale = (1, 1, max(.004, 1 - dr)); SKM.default_value = .62 + .50 * dr; g.location = (0, 0, 0)
    for L, e, col in LIT: L.color = [a + (b - a) * dr for a, b in zip(col, (1, .95, .88))]; L.energy = e * (1 + (-.42 if L.name.startswith(('key', 'front')) else -.60) * dr)
    W_ = w.node_tree.nodes['Background'].inputs; W_[0].default_value = tuple(a + (b - a) * dr for a, b in zip((.05, .045, .07, 1), (.50, .50, .53, 1)))
    # ---- the two of them
    down = io(seg(t, GO + .55, GO + 1.35)); on = seg(t, GO + .62, GO + .70); look = seg(t, GO + .66, GO + .72) * (1 - seg(t, GO + 1.50, GO + 1.56)); a = chant(t, 0.) * (1 - on); b = chant(t, 1.) * (1 - on); k = .34
    mi = PA[1] if a > .25 else PA[0]; bi = PD[1] if b > .25 else PD[0]
    if look > .5: mi, bi = MX[0], BX[0]
    elif t > GO + 1.74: mi, bi = RM, RB
    elif t > GO + 1.5: mi, bi = MX[1], BX[1]
    PM.data = mi.data; PB.data = bi.data
    for o in (PM, PB): o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = CLP
    tm = kf(t, (GO + .66, 0.), (GO + .90, -.42), (GO + 1.08, -.42), (GO + 1.34, .34), (GO + 1.55, .10)); PM.location = (-.74 + .10 * down - .05 * a, -.9, max(0., 1.16 - 2.4 * down) + MAN * k + .10 * a + .02 * abs(ring(t, GO + 1.35, 16, .15))); PM.rotation_euler = (0, -.05 * a, .25 + tm)
    sb = .44 - .07 * down; PB.location = (.84 - .15 * down + .05 * b, -.95 + .05 * down, max(0., 2.0 - 2.4 * down) + sb + .16 * b + .05 * abs(ring(t, GO + 1.35, 18, .2))); PB.scale = (sb,) * 3; PB.rotation_euler = (0, .16 * b, -.25 + kf(t, (GO + .70, 0.), (GO + .96, .60), (GO + 1.12, .60), (GO + 1.40, -.30), (GO + 1.6, 0.)))
    # ---- camera: off a clay rooftop, over the city, down to the monument, and square on to the paper
    o, p, *_ = FIG[ROOF[0]]; n = Vector(p); u = io(seg(t, 0, 1.15)); z = math.exp(math.log(1.15) + (math.log(19.) - math.log(1.15)) * u); v = Vector((-1, -.60, .55)).normalized().lerp((Vector((0, -18.5, 6.7)) - n).normalized(), io(seg(t, .15, 1.05))).normalized(); at = (n + v * z).lerp(Vector((0, -18.5, 6.7)), io(seg(t, .55, 1.25))); to = n.lerp(Vector((0, 0, 3.55)), io(seg(t, .25, 1.2))); f = n + v * .86; f = f.lerp(Vector((0, -.9, 2.6)), io(seg(t, .3, 1.1)))
    q = seg(t, 2.05, 3.55); q = io(q); at = at.lerp(Vector((.04, -8.5, 3.15)), q); to = to.lerp(Vector((.05, -.9, 2.28)), io(seg(t, 1.95, 3.35))); f = f.lerp(Vector((0, -1.2, 2.4)), q); e = io(seg(t, GO + .45, GO + 1.65)); at = at.lerp(Vector((.043, -8.16, 1.75)), e); to = to.lerp(Vector((0, -.9, 1.60)), e); f = f.lerp(Vector((0, -1., 1.6)), e); at = at + Vector((0, 1.1 * io(seg(t, 1.1, 2.4)) * (1 - q), 0))
    AIM(tuple(at), tuple(to), tuple(f), 0., 50 + 8 * e, kf(t, (0., 1.1), (.9, .2), (2.2, .17), (3.5, .24), (GO + .6, .24), (GO + 1.6, .45)))
run(pose, 1.6)
