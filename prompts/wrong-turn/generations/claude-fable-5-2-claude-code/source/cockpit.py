"""The cockpit set, lighting and camera.
blender -b --factory-startup -P cockpit.py -- still out.png [samples] [scale] [time]
blender -b --factory-startup -P cockpit.py -- shot outdir from to fps samples scale"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cast import *
args = sys.argv[sys.argv.index('--') + 1:]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
WIN = (.75, 5.6, 6.35); WR = 2.75

def vinyl(name, a, b, rough=.42):
    m = Mat(name, rough=rough, Coat_Weight=.12, Coat_Roughness=.3); co = m.n('ShaderNodeNewGeometry', 0); m.set(**{'Base Color': m.mix(m.ramp(m.noise(1.7, 7, co), [(.36, 0.), (.74, 1.)]), a, b), 'Roughness': m.ramp(m.noise(4.5, 7, co), [(.3, rough - .12), (.75, rough + .22)])}); m.bump(m.n('ShaderNodeTexVoronoi', Vector=co, Scale=34.), .10, .012); m.bump(m.noise(3.2, 5, co), .22, .05); return m.m
def metal(name, col, rough=.4, wear='#8E867B'):
    m = Mat(name, rough=rough); co = m.n('ShaderNodeNewGeometry', 0); pt = m.n('ShaderNodeNewGeometry', 7); e = m.ramp(m.math('ADD', m.math('MULTIPLY', m.ramp(pt, [(.51, 0.), (.58, 1.)]), .2), m.noise(5, 9, co, rough=.7)), [(.64, 0.), (.67, 1.)]); m.set(**{'Base Color': m.mix(e, m.mix(m.ramp(m.noise(2, 6, co), [(.4, 0.), (.8, 1.)]), col, '#14110F'), wear), 'Metallic': e, 'Roughness': m.ramp(m.noise(6, 7, co), [(.3, rough - .12), (.7, rough + .18)])}); m.bump(m.noise(60, 3, co), .06, .01); return m.m

def arrow_mesh(name, size, material, parent=None, loc=(0, 0, 0), flip=False, thick=.02):
    s = -1 if flip else 1; P = [(-1, -.22), (.12, -.22), (.12, -.68), (1, 0), (.12, .68), (.12, .22), (-1, .22)]; cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = thick; cu.bevel_depth = size * .04; sp = cu.splines.new('POLY'); sp.points.add(len(P) - 1); sp.use_cyclic_u = True
    for q, (x, y) in zip(sp.points, P): q.co = (s * x * size, y * size, 0, 1)
    cu.materials.append(material); o = link(bpy.data.objects.new(name, cu)); o.location = loc; o.parent = parent; o.rotation_euler = (math.pi / 2, 0, 0); return o

def space():
    m = Mat('space', '#000000', 1.); co = m.obj(); v = m.n('ShaderNodeTexVoronoi', 0, Vector=co, Scale=1.15); sz = m.n('ShaderNodeSeparateColor', 0, Color=m.n('ShaderNodeTexVoronoi', 1, Vector=co, Scale=1.15)); star = m.math('MULTIPLY', m.ramp(m.math('DIVIDE', v, m.math('ADD', m.math('MULTIPLY', m.math('POWER', sz, 6.), .085), .012)), [(.0, 1.), (1., 0.)]), 9.)
    n1 = m.ramp(m.noise(.07, 9, co, dist=1.6), [(.45, 0.), (.78, 1.)]); neb = m.mix(n1, '#05040F', '#5A1F6E'); neb = m.mix(m.ramp(m.noise(.11, 8, m.scale(co, (1, 1, 1.6)), dist=2.), [(.52, 0.), (.85, 1.)]), neb, '#D1477A')
    add = m.n('ShaderNodeVectorMath', operation='ADD', i0=m.n('ShaderNodeVectorMath', operation='SCALE', i0=neb, Scale=.16), i1=star); m.set(**{'Emission Color': add, 'Emission Strength': 1.}); o = mesh('sky', [(-40, 0, -40), (40, 0, -40), (40, 0, 40), (-40, 0, 40)], [(0, 1, 2, 3)], m.m); o.location = (0, 48, 6)
    g = Mat('giant', '#000000', 1.); co = g.obj(); nrm = g.n('ShaderNodeNewGeometry', 1); sun = g.n('ShaderNodeVectorMath', 1, operation='DOT_PRODUCT', i0=nrm, i1=Vector((-.62, -.50, .60)).normalized()); band = g.noise(1.4, 8, g.scale(co, (.16, .16, 1.5)), dist=.9); c = g.ramp(band, [(.28, '#4A1440'), (.42, '#B23A6B'), (.50, '#F09A6A'), (.60, '#8C2A63'), (.75, '#FFC98F')]); lit = g.ramp(sun, [(0., 0.), (.75, 1.)]); rim = g.n('ShaderNodeLayerWeight', 1, Blend=.28); atm = g.mix(g.math('MULTIPLY', g.math('POWER', rim, 2.2), lit), c, '#FFC7E8'); g.set(**{'Emission Color': atm, 'Emission Strength': g.math('ADD', g.math('MULTIPLY', lit, .50), .004)})
    a = np.linspace(0, math.pi, 120); o = lathe('giant', [(7.5 * math.sin(q), -7.5 * math.cos(q)) for q in a], g.m, seg=200); o.location = (6.6, 36, 11.2); o.rotation_euler = (.35, .42, 0); return o

def cabin():
    cream = vinyl('pad', '#B9AC93', '#7D6F5A'); dark = metal('dark', '#26292D', .5); gun = metal('gunwall', '#3C4147', .42); org = metal('orange', '#B8430F', .42); br = bpy.data.materials['brass']; rub = bpy.data.materials['rubber']; x0, y0, z0 = WIN
    # quilted cushions, skipping the porthole
    u = np.linspace(-1, 1, 40); X, Z = np.meshgrid(u, u); pu = (1 - np.abs(X) ** 5) * (1 - np.abs(Z) ** 5); H = .30 * pu ** .5 - .15 * np.exp(-(X ** 2 + Z ** 2) / .012) + .02 * np.sin(np.arctan2(Z, X) * 9) * np.exp(-((np.hypot(X, Z) - .2) / .18) ** 2); cush = grid('cush', np.stack([X * .68, -H, Z * .68], -1), cream, False); cush.hide_render = True
    wall = mesh('wall', [(-9, 0, -4), (9, 0, -4), (9, 0, 14), (-9, 0, 14)], [(0, 1, 2, 3)], dark); wall.location = (0, y0 + .02, 0); cut = lathe('cut', [(0, -1), (WR + .1, -1), (WR + .1, 1), (0, 1)], None, None, 120, 'Y'); cut.location = WIN; cut.hide_render = True; bo = wall.modifiers.new('h', 'BOOLEAN'); bo.object = cut; bo.operation = 'DIFFERENCE'
    for i in range(-5, 6):
        for k in range(-2, 8):
            x, z = i * 1.46 + .1, k * 1.46 + .35
            if math.hypot(x - x0, z - z0) < WR + 1.25: continue
            o = bpy.data.objects.new('cushion', cush.data); link(o); o.location = (x, y0 - .02, z); o.scale = (1, rng.uniform(.9, 1.15), 1)
    f = lathe('frame', rounded([(WR, -.2), (WR, .42), (WR + .12, .55), (WR + .42, .55), (WR + .52, .42), (WR + .60, .40), (WR + .74, .22), (WR + .74, -.2)], .05), gun, None, 240, 'Y'); f.location = WIN; f = lathe('seal', rounded([(WR - .10, .05), (WR - .10, .22), (WR + .02, .28)], .05), rub, None, 200, 'Y'); f.location = WIN; f = lathe('ringo', rounded([(WR + .16, .54), (WR + .18, .60), (WR + .34, .60), (WR + .36, .54)], .02), org, None, 200, 'Y'); f.location = WIN
    bolt = lathe('bolt', rounded([(0, .10), (.075, .10), (.095, .06), (.095, 0)], .02), br, None, 6, 'Y'); bolt.hide_render = True
    for i in range(28): a = i / 28 * TAU; o = link(bpy.data.objects.new('bolt', bolt.data)); o.location = (x0 + (WR + .50) * math.cos(a), y0 - .42, z0 + (WR + .50) * math.sin(a)); o.rotation_euler = (0, rng.uniform(0, 1), 0)
    # ribs give the cabin depth; each carries a warm light strip
    for j, (y, r) in enumerate(((3.9, 5.5), (1.6, 5.75), (-.9, 6.0))):
        a = np.linspace(-.35, math.pi + .35, 90); pts = [(r * 1.0 * math.cos(q) + .2, y, 3.6 + r * .98 * math.sin(q)) for q in a]; tube('rib', pts, .27, gun, None, 200, 4 if False else 20, lambda v, an: 1 + .10 * (np.cos(an * 4) > .3)); tube('rib2', [(x * .965 + .007, y - .24, (z - 3.6) * .965 + 3.6) for x, _, z in pts], .075, org, None, 160, 12)
        for q in np.linspace(.18, math.pi - .18, 13): o = link(bpy.data.objects.new('bolt', bolt.data)); o.location = (.2 + r * .985 * math.cos(q), y - .27, 3.6 + r * .965 * math.sin(q)); o.scale = (.8,) * 3
    strip = glow('strip', '#FFA552', 5.); [tube('striplight', [(.2 + 5.30 * math.cos(q), 2.75, 3.6 + 5.2 * math.sin(q)) for q in np.linspace(a0, a1, 12)], .055, strip, None, 60, 12) for a0, a1 in ((.50, .95), (2.2, 2.65))]
    # pipes and sagging cables running into depth
    for x, z, r, m in ((-3.3, 8.15, .17, gun), (-2.85, 8.38, .10, org), (-2.5, 8.5, .13, cream), (3.6, 8.05, .15, gun), (4.0, 7.7, .11, br)): tube('pipe', [(x, y, z) for y in np.linspace(-3, 5.6, 8)], r, m, None, 60, 24); [lathe('clamp', rounded([(r, -.1), (r + .06, -.1), (r + .06, .1), (r, .1)], .02), gun, None, 40, 'Y').__setattr__('location', (x, y, z)) for y in (-.3, 2.2, 4.4)]
    for i in range(9): x = rng.uniform(-4.4, 4.6); d = rng.uniform(.3, 1.1); y = rng.uniform(1.8, 4.6); tube('cable', [(x, y - 1.4, 8.6), (x + .3, y - .6, 8.5 - d), (x + .5, y + .3, 8.5 - d * .9), (x + .6, y + 1.2, 8.7)], rng.uniform(.03, .065), rub if i % 3 else org, None, 80, 12)
    # equipment racks left and right, full of small parts
    leds = [glow('led' + c, c, p) for c, p in (('#FF7A1E', 16.), ('#39E0C4', 11.), ('#FF2E1A', 14.), ('#FFE2A6', 10.))]
    for sx in (-1, 1):
        for k in range(5):
            for j in range(3): w, h = rng.uniform(.7, 1.15), rng.uniform(.5, .95); cx, cz, cy = sx * (3.75 + j * .95) + .2, .2 + k * 1.12, 4.7 - .35 * j; box('unit', (cx, cy, cz), (w, .9, h), .06, (gun, dark, cream, org)[int(rng.integers(0, 4) if rng.random() < .6 else 0)]); n = int(rng.integers(2, 6)); [box('led', (cx - w * .35 + q * .13, cy - .47, cz + h * .28), (.065, .05, .05), .012, leds[int(rng.integers(0, 4))], seg=2) for q in range(n)]; [box('slot', (cx, cy - .455, cz - h * .1 - q * .07), (w * .62, .03, .028), .008, rub, seg=1) for q in range(int(rng.integers(0, 4)))]
    # navigation screen behind them: one road, two ways
    N = empty('nav', (.46, 3.2, 2.72)); N.scale = (.60,) * 3; N.rotation_euler = (-.06, 0, 0); box('navcase', (0, .3, 0), (2.15, .8, 1.55), .16, cream, N, seg=5); box('navbez', (0, -.12, .02), (1.80, .12, 1.22), .12, dark, N, seg=4); sc = Mat('crt', '#04100E', .12, Coat_Weight=1.); co = sc.obj(); line = sc.math('SINE', sc.math('MULTIPLY', sc.n('ShaderNodeSeparateXYZ', 2, Vector=co), 190.)); sc.set(**{'Emission Color': '#0C5A4C', 'Emission Strength': sc.math('ADD', sc.math('MULTIPLY', line, .16), .5)}); box('crt', (0, -.17, .02), (1.56, .06, 1.0), .10, sc.m, N, seg=4); w1, w2 = glow('wayL', '#FF8A2B', 7.), glow('wayR', '#2BFFD5', 5.)
    tube('road', [(0, -.215, -.42), (0, -.215, -.22), (0, -.215, -.08)], .022, glow('road', '#E8FFF4', 4.), N, 20, 10); tube('way', [(0, -.215, -.08), (-.12, -.215, .08), (-.34, -.215, .16), (-.46, -.215, .2)], .022, w1, N, 30, 10); arrow_mesh('aL', .13, w1, N, (-.56, -.215, .22), True, .004); tube('way', [(0, -.215, -.08), (.12, -.215, .08), (.34, -.215, .16), (.46, -.215, .2)], .022, w2, N, 30, 10); arrow_mesh('aR', .13, w2, N, (.56, -.215, .22), False, .004)
    # seats
    lea = vinyl('leather', '#6E2F16', '#3A170B', .40)
    def seat(x, y, z, w, h):
        S = empty('seat', (x, y, z)); t = np.linspace(0, 1, 170)[:, None]; a = np.arange(180) / 180 * TAU; e = np.sign(np.sin(t * math.pi)) * np.abs(np.sin(t * math.pi)) ** .28; ch = 1 - .06 * (np.abs(np.sin(t * math.pi * 5)) < .16); sx = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .55; sy = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .55; grid('back', np.stack([w / 2 * e * sx * ch, .36 * e * sy * ch, (t - .5) * h + 0 * a], -1), lea, parent=S); return S
    seat(-1.75, 1.25, 2.6, 3.0, 5.2); seat(2.15, 1.35, 2.35, 2.9, 4.1); box('booster', (2.15, -.2, .95), (2.2, 2.0, .62), .22, lea, seg=6); box('book1', (2.12, -.35, 1.42), (1.8, 1.5, .26), .03, org); box('book2', (2.2, -.3, 1.66), (1.7, 1.45, .2), .03, cream)
    # fuzzy dice: the gravity gauge
    D = empty('dice', (3.05, .6, 8.6)); fz = hairmat('plush', '#C9251C', .5, .2); fw = hairmat('plushw', '#E9DFD0', .5, .15); wm, rm = Mat('dw', '#D9CDBB', .9).m, Mat('dr', '#A51C14', .9).m
    for i, (dx, L) in enumerate(((-.16, 1.75), (.22, 2.35))):
        tube('string', [(dx * .3, 0, 0), (dx * .7, 0, -L * .5), (dx, 0, -L + .3)], .014, rub, D, 30, 8); Q = empty('die', (dx, -.1 * i, -L), D); Q.rotation_euler = (.12, .10 - .3 * i, .5 + i * .4); h = .30; sculpt('die', lambda p: rbox(p, (0, 0, 0), (h,) * 3, .075), (-.36,) * 3, (.36,) * 3, .02, rm if i == 0 else wm, Q)
        M = 9000; ax = rng.integers(0, 3, M); sg = rng.choice([-1., 1.], M); g = rng.uniform(-h * .93, h * .93, (M, 3)); g[np.arange(M), ax] = sg * h; n = np.zeros((M, 3)); n[np.arange(M), ax] = sg; n += rng.normal(0, .38, (M, 3)); k = np.linspace(0, 1, 4)[None, :, None]; uvp = np.stack([np.delete(g[j], ax[j]) for j in range(M)]); pip = np.zeros(M, bool)
        for c in ((0, 0), (.15, .15), (-.15, -.15), (.15, -.15), (-.15, .15)): pip |= (np.hypot(uvp[:, 0] - c[0], uvp[:, 1] - c[1]) < .055)
        st = g[:, None] + n[:, None] * k * rng.uniform(.03, .06, (M, 1, 1)); hair('plush', st[~pip], .0038, fz if i == 0 else fw, Q); hair('pips', st[pip], .0042, hairmat('pip' + str(i), '#EFE6D8' if i == 0 else '#141110', .5, .1), Q)

def console():
    K = empty('console', (0, 0, .16)); dark = metal('desk', '#2B2D31', .46); gun = bpy.data.materials['gunwall']; br = bpy.data.materials['brass']; rub = bpy.data.materials['rubber']; cream = bpy.data.materials['pad']; org = bpy.data.materials['orange']
    x = np.linspace(-6, 6, 90); prof = np.array([(-1.72, -1.5), (-1.72, .02), (-1.80, .16), (-1.95, .20), (-2.10, .17), (-2.2, .10), (-4.3, -.42), (-6.2, -1.1), (-6.2, -2)]); P = np.stack([np.stack([x, np.full_like(x, yy) - .035 * x ** 2 * 0 + .02 * x ** 2, np.full_like(x, zz)], -1) for yy, zz in np.array(rounded(prof, .06))]); grid('desk', P, dark, False, K); tube('edge', [(q, -1.95 + .02 * q * q, .205) for q in np.linspace(-6, 6, 13)], .10, bpy.data.materials['leather'], K, 120, 20)
    top = lambda xx, yy: .10 - (-2.2 - (yy - .02 * xx * xx)) * .2476; tilt = math.atan(.2476); caps = [glow('cap' + c, c, p) for c, p in (('#FF6A12', 5.5), ('#FFC46B', 4.), ('#19D8BE', 3.6), ('#FF2416', 5.), ('#F7EBD2', 2.4))]
    def on(xx, yy, up=0.): return (xx, yy, top(xx, yy) + up)
    for bx, n in ((-3.35, 4), (-1.2, 3), (1.75, 4), (3.55, 3)):
        box('plate', on(bx, -3.45, .0), (n * .42 + .18, 1.35, .10), .05, gun, K, (tilt, 0, 0))
        for i in range(n):
            for j in range(3): xx, yy = bx + (i - (n - 1) / 2) * .42, -3.05 - j * .42; box('well', on(xx, yy, .05), (.33, .33, .10), .04, rub, K, (tilt, 0, 0)); box('cap', on(xx, yy, .11), (.25, .25, .13), .045, caps[int(rng.integers(0, 5))] if rng.random() < .62 else cream, K, (tilt, 0, 0), 4)
    for xx in np.linspace(-.35, .95, 6): b = on(xx, -4.1, .02); o = lathe('tb', rounded([(.0, .06), (.08, .06), (.10, 0)], .02), br, K, 24); o.location = b; tube('tog', [b, (b[0], b[1] + rng.choice([-.1, .1]), b[2] + .18), (b[0], b[1] + rng.choice([-.16, .16]), b[2] + .34)], lambda v: np.interp(v, [0, 1], [.028, .045]), br, K, 16, 14)
    for xx, yy in ((-.62, -2.72), (2.85, -2.7)): o = lathe('knob', rounded([(0, .24), (.17, .24), (.20, .20), (.22, .04), (.26, 0)], .03), rub, K, 60); o.location = on(xx, yy); o = lathe('kn2', [(0, .25), (.10, .25), (.10, .2)], br, K, 40); o.location = on(xx, yy)
    # the lever they are fighting over
    L = empty('lever', (.52, -2.72, -.05), K); box('lslot', on(.52, -2.72, .02), (1.25, .42, .12), .06, gun, K, (tilt, 0, 0)); box('lslit', on(.52, -2.72, .085), (1.0, .11, .03), .012, rub, K, (tilt, 0, 0)); tube('shaft', [(0, 0, 0), (0, 0, .6), (0, 0, 1.22)], .055, br, L, 30, 24); sculpt('lknob', lambda p: U(ellipsoid(p, (0, 0, 0), (.21, .21, .19)), capsule(p, (0, 0, -.2), (0, 0, -.1), .085), .08), (-.3,) * 3, (.3,) * 3, .012, Mat('lred', '#B3140A', .12, Coat_Weight=1., Coat_Roughness=.03).m, L).location = (0, 0, 1.36); L.rotation_euler = (.10, -.42, 0)
    return dict(lever=L)

def lights():
    c = Vector((0, 0, 4.4))
    light('key', (-4.6, -8.5, 9.2), (-1.2, 0, 4.9), 2.4, 1150, '#FFD2A0'); light('fill', (6.5, -9, 4), (1, 0, 3), 5, 120, '#86B8FF'); light('window', (WIN[0] + 1.2, 5.2, 7.6), (-.2, 0, 4.9), 3.0, 620, '#C77BFF', spread=110); light('cool', (6.0, 3.4, 6.2), (1.6, 0, 3.6), 1.6, 900, '#56D4FF', spread=110); light('warmback', (-5.6, 2.9, 6.6), (-2, 0, 5), 1.5, 760, '#FF8A3C', spread=110); light('desk', (0, -4.2, .35), (0, -.4, 4.2), 3.4, 130, '#FF9C4A', 1.0); light('wallwash', (-3.5, 1.5, 8.3), (-3.6, 5.6, 4), 1.5, 90, '#FFB46E'); light('wallwash2', (3.9, 1.5, 1.0), (3.9, 5.6, 4), 1.5, 70, '#4CC9FF')
    m = bpy.data.materials.new('haze'); m.use_nodes = True; t = m.node_tree; t.nodes.remove(t.nodes['Principled BSDF']); v = t.nodes.new('ShaderNodeVolumePrincipled'); v.inputs['Density'].default_value = .0042; v.inputs['Anisotropy'].default_value = .35; t.links.new(v.outputs[0], t.nodes['Material Output'].inputs['Volume']); h = box('haze', (0, 0, 4), (18, 11, 18), 0, m); h.modifiers.clear()

def camera():
    s = bpy.context.scene; cam = bpy.data.cameras.new('cam'); co = link(bpy.data.objects.new('cam', cam)); s.camera = co; cam.lens = 54; cam.dof.use_dof = True; cam.dof.aperture_fstop = .24; cam.dof.aperture_blades = 0; cam.dof.aperture_ratio = 1.25; return co, cam
def aim(co, cam, at, to, foc): co.location = at; co.rotation_euler = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); cam.dof.focus_distance = (Vector(foc) - Vector(at)) @ (Vector(to) - Vector(at)).normalized()

setup(samples=int(args[-2]) if args[0] == 'shot' else int(args[2]) if len(args) > 2 else 96, scale=float(args[-1]) if args[0] == 'shot' else float(args[3]) if len(args) > 3 else .6)
w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.004, .005, .009, 1)
WHO = os.environ.get('CAST', '')
if WHO == 'swap': import swap; PI = swap.machine((-1.75, 0, 0)); DO = swap.person_dot((2.15, -.55, 2.98))
else: PI = pilot((-1.75, 0, 0)); DO = robot((2.15, -.55, 2.98))
cabin(); CO = console(); space(); lights(); cam_o, cam_d = camera()
if WHO == 'swap': swap.relight()
if WHO == 'home': import home; home.build(PI, DO)

def pose(t):
    """Everything that moves, as a function of seconds."""
    if WHO == 'swap': return swap.pose(t, PI, DO, CO, cam_o, cam_d, aim)
    if WHO == 'home': return home.pose(t, PI, DO, CO, cam_o, cam_d, aim)
    try: import act; act.pose(t, PI, DO, CO, cam_o, cam_d, aim); return
    except ImportError: pass
    PI['head'].rotation_euler = (.05, -.03, .40)
    for n in 'LR': PI['eye' + n].rotation_euler = (.16, 0, .34); PI['lidU' + n].rotation_euler = (-.20, 0, 0); PI['lidD' + n].rotation_euler = (.42, 0, 0)
    PI['browL'].location.z += 0; DO['body'].rotation_euler = (-.10, -.03, -.46); DO['lid'].location = (0, 0, .20); DO['lid'].rotation_euler = (0, .26, 0); DO['pupil'].location = (-.10, 0, .10)
    aim(cam_o, cam_d, (.15, -15.5, 5.6), (.15, 0, 3.42), (-.9, -1.1, 5.2))
s = bpy.context.scene
if os.environ.get('CROP'): s.render.use_border = s.render.use_crop_to_border = True; s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = map(float, os.environ['CROP'].split(','))
if args[0] == 'times':
    for q in args[4].split(','): pose(float(q)); s.render.filepath = os.path.abspath(f'{args[1]}_{float(q):.2f}.png'); bpy.ops.render.render(write_still=True); print('DONE', q)
elif args[0] == 'still':
    pose(float(args[4]) if len(args) > 4 else 0.); s.render.filepath = os.path.abspath(args[1]); bpy.ops.render.render(write_still=True); print('DONE', args[1])
else:
    d, t0, t1, fps = os.path.abspath(args[1]), float(args[2]), float(args[3]), float(args[4]); os.makedirs(d, exist_ok=True)
    for i in range(round((t1 - t0) * fps)):
        f = os.path.join(d, f'{i:04d}.png')
        if os.path.exists(f): continue
        pose(t0 + i / fps); s.cycles.seed = i; s.render.filepath = f; bpy.ops.render.render(write_still=True); print('FRAME', i, flush=True)
