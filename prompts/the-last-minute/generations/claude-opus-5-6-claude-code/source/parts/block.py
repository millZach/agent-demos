"""Plain stand-ins for every part, for checking the camera and the timing. Owner: the lead."""
from stage import *
import timeline as tl
H = {}
def mat(name, col, rough=.6, metal=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; return m
def bx(n, c, s, p, m, rot=None): return add(n, mesh(n, *box(*s)), c, p, rot, None, m)
def text(n, c, s, size, p, m, depth=.03):
    cu = bpy.data.curves.new(n, 'FONT'); cu.body = s; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = depth; o = bpy.data.objects.new(n, cu); c.objects.link(o); me = bpy.data.meshes.new_from_object(o); bpy.data.objects.remove(o)
    return add(n, me, c, p, (math.pi / 2, 0, 0), None, m)
def drum_mesh(name, L, ribs, seg=64):
    pr = [(0, .1), (2.05, .1), (2.05, 0), (2.5, 0)]
    for i in range(ribs): y = L * i / ribs; pr += [(2.5, y + .02), (2.5, y + L / ribs * .7), (2.4, y + L / ribs * .72), (2.4, y + L / ribs)]
    return mesh(name, *revolve(pr + [(0, L)], seg))

def drums(seg):
    c = coll('b_drums'); st = mat('steel', (.36, .35, .34), .45, 1); mir = mat('mirror', (.8, .8, .82), .06, 1); dk = mat('ink', (.02, .02, .02), .5)
    if seg in ('well', 'swap', 'years', 'rise', 'new'):
        d = add('d26', drum_mesh('d26', L_DRUM, 180, 128), c, mat=st); t = text('t26', c, '2026', 1.7, (0, .08, 0), dk); t.parent = d; dyn(d); H['d26'] = d
    if seg in ('rise', 'new', 'up'):
        d = add('d27', drum_mesh('d27', L_DRUM, 180, 128), c, mat=mir); t = text('t27', c, '2027', 1.7, (0, .08, 0), dk); t.parent = d; dyn(d); H['d27'] = d
def wall(seg):
    c = coll('b_wall'); con = mat('concrete', (.16, .155, .15), .9); st = mat('steel', (.36, .35, .34), .45, 1); dk = mat('ink', (.02, .02, .02), .5); rust = mat('rust', (.16, .07, .035), .8); warm = glow('bulb', (1, .8, .5), 30); zlow = -4400 if seg in ('dive', 'stone', 'rise') else -900
    H['wall'] = 1; bx('face', c, (90, 1, 60 - zlow), (0, WALL_Y + .5, (60 + zlow) / 2), con)
    if seg != 'stone' and seg != 'dive':
        for x in (-45.5, 45.5): bx('side', c, (1, 90, 60 - zlow), (x, 0, (60 + zlow) / 2), con)
        bx('back', c, (90, 1, 60 - zlow), (0, -45.5, (60 + zlow) / 2), con)
        v, f = revolve([(11.0, 0), (90, 0)], 8, 'Z'); add('ceil', mesh('ceil', v, f), c, (0, -22, 60), (0, 0, math.pi / 8), None, con)
    s = add('wd', drum_mesh('wd', 6, 24, 40), c, mat=st); r = add('ring', mesh('ring', *revolve([(2.6, -.5), (2.95, -.5), (2.95, .3), (2.6, .3)], 40, closed=True)), c, mat=rust); b = add('lampm', mesh('lampm', *box(.5, .3, .2)), c, mat=warm)
    years = [y for y in range(2099 if zlow > -1000 else 2039, 900 if zlow > -1000 else -3300, -1) if row_z(y) > zlow]; full = [y for y in years if y < 2026]
    scatter('b_full', s, [Matrix.Translation(cradle(y)) for y in full], c); scatter('b_ring', r, [Matrix.Translation(cradle(y) + Vector((0, 4, 0))) for y in years], c); scatter('b_lamp', b, [Matrix.Translation(cradle(y) + Vector((0, -1.4, 3.2))) for y in full], c)
    scatter('b_walk', add('wk', mesh('wk', *box(33, 1.6, .15)), c, mat=rust), [Matrix.Translation((sx * 19.5, 44, row_z(y * 10) - 3.6)) for y in range(max(years) // 10, min(years) // 10, -1) for sx in (-1, 1)], c)
    if seg in ('well', 'swap', 'years', 'rise', 'new'):
        for y in range(1930, 2100): text(f'n{y}', c, str(y), 1.7, cradle(y) + Vector((0, .02 if y < 2026 else 5, 0)), dk)
        for y in range(1930, 2026, 2 if seg != 'years' else 1):
            p = cradle(y); lamp(f'l{y}', c, p + Vector((0, -1.4, 3.2)), 'SPOT', p + Vector((0, 0, -1)), 700, .12, (1, .9, .76) if y > 1970 else (1, .74, .45), 110)
    if seg in ('dive', 'rise', 'stone'):
        L = bpy.data.lights.new('head', 'AREA'); L.energy = 60000; L.size = 20; L.color = (1, .8, .55); o = add('head', L, c); H['head'] = o; dyn(o)
def machine(seg):
    c = coll('b_machine'); st = mat('steel2', (.22, .215, .21), .5, 1); y_ = mat('hazard', (.45, .30, .03), .6); dk = mat('dark', (.05, .05, .05), .6)
    fr = add('ax_f', mesh('ax_f', *revolve([(0, 0), (2.05, 0), (2.05, -.2), (2.75, -.2), (2.75, -1.6), (1.5, -2.2), (1.5, -52), (0, -52)], 48)), c, mat=st); re = add('ax_r', mesh('ax_r', *revolve([(0, 0), (2.05, 0), (2.05, .2), (2.75, .2), (2.75, 1.6), (1.5, 2.2), (1.5, 24), (0, 24)], 48)), c, mat=st); dyn(fr); dyn(re); H['ax'] = (fr, re); H['disc'] = []; H['cal'] = []
    for i, y in enumerate(tl.DISC_Y):
        hot = bpy.data.materials.new(f'hot{i}'); hot.use_nodes = True; b = hot.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.2, .19, .18, 1); b.inputs['Metallic'].default_value = 1; b.inputs['Emission Color'].default_value = (1, .22, .03, 1); hot.cycles.emission_sampling = 'NONE'
        d = add(f'disc{i}', mesh(f'disc{i}', *revolve([(1.6, -.35), (6.5, -.35), (6.5, .35), (1.6, .35)], 96, closed=True)), c, (0, y, 0), mat=hot); dyn(d); H['disc'].append((d, b)); dynval(hot.node_tree, 'nodes["Principled BSDF"].inputs["Emission Strength"].default_value')
        for sx in (-1, 1):
            for sy in (-1, 1): k = bx(f'cal{i}{sx}{sy}', c, (3.2, 1.3, 11), (sx * 6.4, y + sy * 1.2, 0), y_); dyn(k); H['cal'].append((k, y, sy))
            bx(f'tower{i}{sx}', c, (2.6, 3.4, 9), (sx * 8.3, y, -4), dk)
    for sx in (-1, 1): bx('gird', c, (2, 90, 3), (sx * 7.5, 0, -5.7), dk); bx('walk', c, (1.2, 90, .1), (sx * 9.2, 0, -4.1), y_)
    for i in range(18): bx('cross', c, (13, .8, 1.2), (0, -42.5 + 5 * i, -6), dk)
    H['bolt'] = []
    for i, y in enumerate(tl.BOLT_Y):
        for sx in (-1, 1): o = bx(f'bolt{i}{sx}', c, (4.5, 2, 1.7), (0, y, -2.3), st); dyn(o); H['bolt'].append((o, i, sx, y)); bx('hous', c, (4.6, 2.6, .4), (sx * 7.5, y, -1.2), y_); bx('hous', c, (4.6, .3, 2.2), (sx * 7.5, y + 1.25, -2.4), y_)
    bm = bx('beam', c, (1.4, 20, 1.8), (0, 0, 0), y_); dyn(bm); H['beam'] = bm; H['claw'] = []
    for k in range(2):
        for sx in (-1, 1):
            a = np.linspace(math.radians(88), math.radians(-40), 14); pr = [(2.56, w) for w in a] + [(3.0, w) for w in a[::-1]]; v = [(sx * r * math.cos(w), yy, r * math.sin(w)) for yy in (-.6, .6) for r, w in pr]; n = len(pr); f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
            o = add(f'claw{k}{sx}', mesh('claw', v, f), c, mat=y_); dyn(o); H['claw'].append((o, k, sx))
    for x in (-.5, .5):
        for yy in (3, 17): o = bx('chain', c, (.35, .35, 60), (0, 0, 0), dk); dyn(o); H.setdefault('chain', []).append((o, x, yy))
    if seg in ('well', 'swap', 'new', 'rise'):
        for p, w in (((-9, -6, 20), 26000), ((9, 30, 22), 22000), ((14, 4, 26), 16000)): lamp('work', c, p, 'AREA', (0, 16, 0), w, 1.6, (.87, .94, 1))
        lamp('key', c, (-7, -3, 11), 'AREA', (0, 9, 0), 7000, 1.2, (.87, .94, 1))
def city(seg):
    c = coll('b_city'); sn = mat('snow', (.62, .66, .74), .8); br = mat('brick', (.10, .075, .065), .9); win = glow('win', (1, .62, .28), 1.3); amber = glow('street', (1, .55, .2), 14); r = rng('city'); H['city'] = 1
    M, W = [], []
    for i in range(-16, 17):
        for j in range(-6, 24):
            x, y = i * 26, j * 26 + 6
            if abs(x) < 14 or (abs(y + 22) < 18) or (abs(x) < 34 and y < -34): continue
            h = 14 + 22 * r.random() + (8 if j < 3 else 0); M.append(Matrix.Translation((x, y, 92 + h / 2)) @ Matrix.Diagonal((21, 21, h, 1)))
            for k in range(int(h // 3.4)):
                for q in range(5):
                    if r.random() < .36: W.append(Matrix.Translation((x - 8 + 4 * q, y - 10.55, 94 + 3.4 * k)))
    u = add('unit', mesh('unit', *box(1, 1, 1)), c, mat=br); scatter('b_houses', u, M, c); scatter('b_roofs', add('rf', mesh('rf', *box(21.6, 21.6, .8)), c, mat=sn), [Matrix.Translation((m[0][3], m[1][3], 92.3 + m[2][2])) for m in M], c); scatter('b_win', add('w1', mesh('w1', *box(1.4, .1, 1.9)), c, mat=win), W, c)
    ground = [bx('g', c, (900, 700, 1), (0, y0, 91.5), sn) for y0 in (339,)] + [bx('g2', c, (439, 22, 1), (sx * 230.5, -22, 91.5), sn) for sx in (-1, 1)] + [bx('g3', c, (900, 4, 1), (0, -35, 91.5), sn)]
    bx('own', c, (60, 24, 40), (0, -49, 112), br); scatter('b_own', add('w2', mesh('w2', *box(1.5, .12, 2.1)), c, mat=win), [Matrix.Translation((-27 + 3.4 * i, -36.98, 94.3 + 3.33 * k)) for i in range(17) for k in range(12) if rng('own', i, k).random() < .45], c)
    bx('tower', c, (11, 11, 82), (-34, 68, 133), br); fc = glow('face', (1, .86, .62), 2.2); f = add('clock', mesh('clock', *revolve([(0, 0), (4.5, 0), (4.5, .3)], 64)), c, (-34, 62.4, 168), mat=fc); q = (Vector((0, -37.5, 132.5)) - Vector((-34, 62, 168))); H['hand'] = []
    dk = mat('ink', (.02, .02, .02), .5)
    for n, L, w in (('h', 2.4, .42), ('m', 3.7, .28), ('s', 4.1, .12)): o = add('hand' + n, mesh(n, *box(w, .06, L, (0, 0, L / 2 - .4))), c, (-34, 62.2 - .05 * len(H['hand']), 168), mat=dk); dyn(o); H['hand'].append((o, n))
    for a in range(12): bx('tick', c, (.2, .06, .7), (-34 + 4 * math.sin(a * math.pi / 6), 62.3, 168 + 4 * math.cos(a * math.pi / 6)), dk, (0, a * math.pi / 6, 0))
    H['leaf'] = []
    for sx in (-1, 1):
        l = bx(f'leaf{sx}', c, (11, 22, 1.2), (0, 0, 0), mat('asphalt', (.06, .06, .065), .8)); l.data.transform(Matrix.Translation((-sx * 5.5, 0, -.6))); l.location = (sx * 11, -22, 92); dyn(l); H['leaf'].append((l, sx))
        for q in (-3, 3): t = bx('track', c, (.5, 21, .02), (-sx * 5.5 + q, 0, .01), sn); t.parent = l
        if sx > 0: k = add('cone', mesh('cone', *revolve([(.3, 0), (.05, .75), (0, .75)], 24, 'Z')), c, (-7.5, -4, 0), mat=mat('cone', (.8, .2, .03), .5)); k.parent = l
    for i in range(-8, 9):
        for sx in (-1, 1):
            if abs(i * 22 + 5) > 12: p = Vector((sx * 12.5, i * 22 + 5, 98)); bx('sl', c, (.5, .5, .5), p, amber); (abs(i) < 5) and lamp('sl', c, p - Vector((0, 0, .5)), 'POINT', None, 900, .3, (1, .55, .2))
    lamp('moon', c, (-200, -200, 500), 'SUN', (0, 0, 0), .035, .02, (.6, .75, 1)); lamp('fw', c, (70, 330, 230), 'POINT', None, 3.5e6, 12, (1, .7, .3)); sky()
    s = bx('spark', c, (.5, .5, .5), (0, 0, 0), glow('gold', (1, .62, .2), 25)); P = r.normal(size=(500, 3)); P /= np.linalg.norm(P, axis=1)[:, None]; scatter('b_fw', s, [Matrix.Translation(Vector((70, 330, 230)) + Vector(p * 34 * k)) for p in P for k in (.7, .85, 1)], c)
    if seg == 'midnight':
        s2 = bx('spark2', c, (1, 1, 1), (0, 0, 0), glow('gold2', (1, .72, .35), 30)); H['burst'] = []
        for i in range(26):
            ctr = Vector((-420 + 840 * r.random(), 260 + 260 * r.random(), 190 + 130 * r.random())); P = r.normal(size=(260, 3)); P /= np.linalg.norm(P, axis=1)[:, None]; o = scatter(f'b_b{i}', s2, [Matrix.Translation(Vector(p) * 40 * k) for p in P for k in (.8, .9, 1)], c); o.location = ctr; dyn(o); H['burst'].append((o, 56 + 3.4 * i / 26))
def shaft_(seg):
    c = coll('b_shaft'); a = math.pi / 8; z = 92
    for h, col in ((.5, (.05, .05, .055)), (.5, (.12, .11, .10)), (2, (.2, .15, .09)), (6, (.13, .06, .04)), (9, (.10, .075, .05)), (9, (.15, .15, .145)), (5, (.2, .2, .2))): R = 11.0 / math.cos(a); v, f = revolve([(R, 0), (R, -h)], 8, 'Z'); add('layer', mesh('layer', v, f), c, (0, -22, z), (0, 0, a), None, mat(f'lay{z}', col, .9)); z -= h
    for i, (y, zz) in enumerate(((-30, 84), (-14, 80), (-27, 75), (-18, 70), (-24, 65))):
        for sx in (-1, 1): bx('pipe', c, (2.5, .6, .6), (sx * 10.4, y, zz), mat('steel2', (.22, .215, .21), .5, 1)); lamp('sh', c, (sx * 9.6, y + 2, zz), 'POINT', None, 1500, .2, (1, .6, .28))
def roof(seg):
    c = coll('b_roof'); sn = mat('snow', (.62, .66, .74), .8); gl = mat('bottle', (.02, .05, .02), .15); ck = mat('cork', (.45, .29, .16), .8); wt = mat('drop', (.9, .75, .5), .05)
    bx('ledge', c, (60, .75, 1.6), (0, -37.525, 131.3), sn); bx('flat', c, (60, 24, .4), (0, -50, 131.0), sn)
    add('bottle', mesh('bottle', *revolve([(0, 0), (.044, 0), (.044, .17), (.016, .24), (.016, .3), (0, .3)], 48, 'Z')), c, (.35, -37.5, 132.06), mat=gl); k = add('cork', mesh('cork', *revolve([(0, 0), (.015, 0), (.014, .025), (.019, .03), (.018, .045), (0, .05)], 32, 'Z')), c, mat=ck); dyn(k); H['cork'] = k
    r = rng('drops'); src = add('dr', mesh('dr', *revolve([(math.sin(x) * .5 + 1e-4, -math.cos(x) * .5) for x in np.linspace(0, math.pi, 9)], 12, 'Z')), c, mat=wt); H['spray'] = []
    for g in range(6):
        M = []
        for i in range(160): d = r.random() ** .7 * .55; w = .10 + d * .30; M.append(Matrix.Translation((d * .30 + r.normal() * w * .35, -d * .55 + r.normal() * w * .35, d * .9 + r.normal() * w * .2)) @ Matrix.Scale(.003 + .009 * r.random() ** 3, 4))
        o = scatter(f'b_sp{g}', src, M, c); o.location = (.35, -37.5, 132.36); dyn(o); H['spray'].append((o, g))
    fl = add('fl', mesh('fl', *box(.01, .01, .01)), c, mat=glow('flake', (.6, .65, .75), .35)); H['snowf'] = o = scatter('b_flakes', fl, [Matrix.Translation((r.uniform(-9, 9), r.uniform(-38, -20), r.uniform(126, 142))) for i in range(2600)], c); dyn(o)
    lamp('rl', c, (-1.8, -39.6, 133.4), 'AREA', (.3, -37.6, 132.4), 22, .5, (1, .62, .3)); lamp('rk', c, (3.5, -33, 136), 'AREA', (.4, -37.6, 132.5), 160, 1.5, (1, .78, .45))
def deep(seg):
    c = coll('b_deep'); rk = mat('rock', (.10, .085, .07), .95); ir = mat('iron', (.09, .07, .06), .7, .8); bx('floor', c, (90, 90, 2), (0, 0, ZB_ - 1), rk); bx('shelf', c, (3, 3, 1.8), (-.3, 34.0, ZB_), rk)
    s = add('stone', mesh('stone', *revolve([(0, -.02), (.14, -.02), (.145, 0), (.13, .02), (0, .02)], 48, 'Y')), c, (0, 33, ZB_ + 1.05), (-.35, 0, 0), None, mat('slab', (.34, .32, .28), .8)); g = mat('ink', (.02, .02, .02), .5); r = rng('scr')
    for i in range(365): u = add('s', bpy.data.meshes.get('scr') or mesh('scr', *box(.0012, .003, .012)), c, (-.1 + .2 * (i % 37) / 37 + .002 * r.normal(), -.021, .09 - .018 * (i // 37)), (0, .1 * r.normal(), 0), None, g); u.parent = s
    bx('lampb', c, (.09, .09, .04), (-.24, 32.9, ZB_ + .93), mat('clay', (.3, .16, .09), .9)); bx('flame', c, (.012, .012, .035), (-.24, 32.86, ZB_ + .985), glow('flame', (1, .55, .16), 60)); lamp('fl', c, (-.24, 32.84, ZB_ + 1.0), 'POINT', None, 4.5, .012, (1, .56, .22)); lamp('amb', c, (3, 25, ZB_ + 9), 'AREA', (3, 33, ZB_), 300, 3, (1, .7, .45))
    k = bx('cw', c, (3, 3, 5), (4.2, 33, ZB_ + 2.5), ir); dyn(k); ch = bx('cwc', c, (.4, .4, 300), (4.2, 33, ZB_ + 155), ir); dyn(ch); H['cw'] = (k, ch)
ZB_ = Z_BOTTOM

PARTS = dict(roof=('roof', 'city'), fall=('roof', 'city', 'shaft_', 'wall', 'machine', 'drums'), well=('wall', 'machine', 'drums'), swap=('wall', 'machine', 'drums'), years=('wall', 'machine', 'drums'), dive=('wall', 'deep'), stone=('wall', 'deep'), rise=('wall', 'machine', 'drums', 'deep'), new=('wall', 'machine', 'drums'), up=('roof', 'city', 'shaft_', 'machine', 'drums', 'wall'), tick=('roof', 'city'), midnight=('roof', 'city'))
def build(seg, only=None):
    H.clear()
    for p in PARTS[seg]:
        if not only or p in only: globals()[p](seg)
def pose(t):
    Y = Vector((0, 1, 0)); w = tl.world(t)
    if 'd26' in H: H['d26'].location = tl.drum26(t); H['d26'].rotation_quaternion = tl.drum26_tilt(t).to_quaternion() @ Quaternion(Y, tl.spin(t) if t < 30 else 0)
    if 'd27' in H: H['d27'].location = tl.drum27(t); H['d27'].rotation_quaternion = Quaternion(Y, tl.spin(t))
    if 'ax' in H:
        a, b = tl.axle(t); f, r = H['ax']; f.location = (0, 7 - a, 0); r.location = (0, 29 + b, 0); f.rotation_quaternion = r.rotation_quaternion = Quaternion(Y, tl.spin(t)); h = tl.heat(t); k = tl.clamp_brake(t)
        for d, b in H['disc']: d.rotation_quaternion = Quaternion(Y, tl.spin(t)); b.inputs['Emission Strength'].default_value = 5 * h ** 2
        for o, y, sy in H['cal']: o.location.y = y + sy * (1.45 - .42 * k)
        for o, i, sx, y in H['bolt']: o.location = (sx * (4.6 - 2.6 * tl.bolt(t, i) + 2.25), y, -2.3)
        p = tl.beam(t); H['beam'].location = p + Vector((0, 10, 4.2 - tl.beam_bend(t))); cl = tl.claws(t)
        for o, k, sx in H['claw']: yy, g = cl[k]; o.location = p + Vector((sx * .2 * (1 - g), yy, 0)); o.rotation_quaternion = Quaternion(Y, -sx * .55 * (1 - g))
        for o, x, yy in H['chain']: o.location = p + Vector((x, yy, 35))
    if 'hand' in H:
        for o, n in H['hand']: o.rotation_quaternion = Quaternion(Y, dict(h=tl.hour_hand, m=tl.minute_hand, s=tl.second_hand)[n](t))
        for l, sx in H['leaf']: l.rotation_quaternion = Quaternion(Y, -sx * tl.hatch(t))
        for o, t0 in H.get('burst', []): o.scale = (max(1e-3, ease_out(t, t0, t0 + 1.6, 3)),) * 3
    if 'cork' in H:
        d = (1.75 * w - .75 * w * w) if w <= 1 else 1 + 22 * (w - 1); n = Vector((.35, -37.5, 132.36)); e = Vector((.51, -37.84, 132.66)); H['cork'].location = n.lerp(e, .15 + .85 * d) if w <= 1 else e + Vector((0, .3 * (w - 1), 24 * (w - 1) - 2.2 * (w - 1) ** 2)); H['cork'].rotation_quaternion = Euler((.5 + 2 * w, .4 + 1.2 * w, 0)).to_quaternion()
        for o, g in H['spray']: s = clamp(.45 + .55 * min(w, 1) + .05 * g, .05, 1.2); o.scale = (s,) * 3; o.location.z = 132.36 - (4.9 * (w - 1) ** 2 if w > 1 else 0)
        H['snowf'].location = (0, 0, -.8 * w)
    if 'cw' in H: h = tl.counterweight(t); H['cw'][0].location.z = ZB_ + 2.5 + h; H['cw'][1].location.z = ZB_ + 155 + h
    if 'head' in H: import cam; p = cam.state(t)[0]; H['head'].location = p + Vector((0, -6, 14)); H['head'].rotation_quaternion = Euler((math.radians(60), 0, 0)).to_quaternion()
