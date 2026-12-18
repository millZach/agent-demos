"""The two puppets. Each builder returns a dict of control empties."""
from kit import *
import hands, skinhands

def head_sdf(p):
    m = p.copy(); m[:, 0] = np.abs(m[:, 0])  # symmetric face
    d = ellipsoid(p, (0, .12, .28), (.86, .95, 1.12))
    d = U(d, ellipsoid(p, (0, -.08, -.62), (.64, .70, .80)), .45)
    d = U(d, sphere(p, (0, -.46, -1.22), .27), .30)                 # chin
    d = U(d, sphere(m, (.44, -.55, -.36), .30), .30)                # cheeks
    d = U(d, capsule(m, (.12, -.86, .60), (.58, -.66, .58), .10), .22)  # brow
    d = S(d, sphere(m, (.37, -1.02, .22), .27), .22)                # sockets
    d = U(d, capsule(m, (.20, -.83, -.10), (.50, -.66, -.06), .055), .10)  # bags under the eyes
    nose = U(capsule(p, (0, -.82, .34), (0, -1.28, -.20), .13, .23), sphere(p, (0, -1.38, -.30), .285), .16)
    nose = U(nose, ellipsoid(m, (.22, -1.17, -.36), (.145, .19, .135)), .09)
    nose = S(nose, ellipsoid(m, (.125, -1.28, -.555), (.075, .12, .085)), .05)
    d = U(d, nose, .16)
    d = S(d, capsule(m, (.27, -1.02, -.42), (.50, -.80, -.78), .035), .16)  # laugh lines
    d = U(d, capsule(m, (0, -.80, -.98), (.17, -.76, -.97), .075), .07)     # lower lip
    d = S(d, capsule(m, (0, -.90, -.885), (.27, -.76, -.87), .028), .04)    # mouth line
    ear = S(ellipsoid(m, (.93, .14, -.02), (.13, .25, .37)), ellipsoid(m, (1.05, .05, 0), (.10, .15, .25)), .06); d = U(d, ear, .08)
    d = U(d, capsule(p, (0, .16, -.9), (0, .28, -2.3), .40, .46), .30)
    return d

def on_face(x, z, lo=-1.8, hi=.2):  # y of the face surface at (x, z)
    ys = np.linspace(lo, hi, 400, dtype=np.float32); out = []
    for a, b in zip(np.atleast_1d(x), np.atleast_1d(z)):
        d = head_sdf(np.stack([np.full(400, a, np.float32), ys, np.full(400, b, np.float32)], 1)); i = np.argmax(d < 0); out.append(ys[i] if d[i] < 0 else np.nan)
    return np.array(out)

def skin():
    m = Mat('skin', rough=.46, Subsurface_Weight=.28, Subsurface_Radius=(.9, .32, .18), Subsurface_Scale=.10, Specular_IOR_Level=.42); co = m.obj()
    blotch = m.noise(2.2, 5, co); base = m.mix(m.ramp(blotch, [(.35, 0.), (.68, 1.)]), '#C98A66', '#B56E50')
    def spot(c, r, tint, amt):  # warm nose, cheeks, ears
        nonlocal base; d = m.n('ShaderNodeVectorMath', 1, operation='DISTANCE', i0=co, i1=c); base = m.mix(m.math('MULTIPLY', m.ramp(m.math('DIVIDE', d, r), [(.25, 1.), (1., 0.)]), amt), base, tint)
    spot((0, -1.42, -.32), .50, '#B8442F', .62); spot((.55, -.7, -.3), .45, '#BE5A40', .5); spot((-.55, -.7, -.3), .45, '#BE5A40', .5); spot((.98, .1, 0), .4, '#C05540', .6); spot((-.98, .1, 0), .4, '#C05540', .6); spot((.36, -.8, .02), .26, '#8A4A48', .4); spot((-.36, -.8, .02), .26, '#8A4A48', .4); spot((0, -.8, -1.1), .6, '#8F7468', .45)
    m.set(**{'Base Color': base}); pores = m.n('ShaderNodeTexVoronoi', Vector=co, Scale=46.); m.set(Roughness=m.ramp(m.noise(9, 4, co), [(.3, .36), (.7, .56)]))
    m.bump(pores, .16, .012); m.bump(m.noise(26, 6, co), .22, .016); return m.m

def eyeball(name, parent, loc, r, iris='#6B8E8A'):
    e = empty(name, loc, parent); m = Mat(name + '_m', rough=.12, Coat_Weight=1., Coat_Roughness=.015, Subsurface_Weight=.1, Subsurface_Radius=(.4, .2, .15), Subsurface_Scale=.04); co = m.obj()
    x = m.n('ShaderNodeSeparateXYZ', Vector=co); t = m.t.nodes[-1]; rad = m.math('DIVIDE', m.math('SQRT', m.math('ADD', m.math('POWER', t.outputs[0], 2.), m.math('POWER', t.outputs[2], 2.))), r)
    ang = m.math('ARCTAN2', t.outputs[0], t.outputs[2]); comb = m.n('ShaderNodeCombineXYZ', X=m.math('MULTIPLY', ang, 7.), Y=rad); fib = m.noise(3.2, 4, comb)
    irisc = m.mix(fib, iris, '#1E2B2C'); irisc = m.mix(m.ramp(rad, [(.36, 0.), (.45, 1.)]), irisc, '#0B1012')
    veins = m.ramp(m.noise(7, 8, co, dist=2.2), [(.47, 0.), (.5, 1.), (.53, 0.)]); white = m.mix(m.math('MULTIPLY', veins, .22), '#DDD3C6', '#A8412F'); white = m.mix(m.ramp(rad, [(.62, 0.), (1., 1.)]), white, '#B98674')
    c = m.mix(m.ramp(rad, [(.445, 0.), (.49, 1.)]), irisc, white); c = m.mix(m.ramp(rad, [(.205, 0.), (.225, 1.)]), '#000000', c); front = m.ramp(m.math('MULTIPLY', t.outputs[1], -1. / r), [(0., 0.), (.1, 1.)]); m.set(**{'Base Color': m.mix(front, white, c)})
    a = np.linspace(0, math.pi, 60); prof = [(r * math.sin(q) , -r * math.cos(q) + (.075 * r * max(0, 1 - (math.sin(q) / .5) ** 2) if q > 2 else 0)) for q in a]; o = lathe(name + '_o', prof, m.m, e, 96, 'Y'); return e

def lid(name, parent, loc, r, material, upper=True):
    """A thick eyelid: part of a shell that rolls over the eyeball. rotation x = how closed."""
    e = empty(name, loc, parent); th = np.linspace(-.10, math.pi * .62, 46); ph = np.linspace(-math.pi * .5, math.pi * .5, 70); T, P = np.meshgrid(th, ph, indexing='ij')
    R = r * (1.075 + .05 * np.exp(-((T + .02) / .12) ** 2)); R = np.where(T < -.05, r * 1.015, R); x = R * np.sin(P); q = R * np.cos(P); s = 1 if upper else -1
    X = np.stack([x, -q * np.cos(T), s * q * np.sin(T)], -1); o = grid(name + '_o', X if not upper else X[:, ::-1], material, False, e); return e

def knit(nu, nv, cols, rows, amp):
    u = np.arange(nu) / nu * cols; v = np.linspace(0, 1, nv)[:, None] * rows; f = np.abs(u % 1 - .5)[None]; body = np.sqrt(np.clip(1 - ((f - .25) / .25) ** 2, 0, 1)); return amp * body * (.62 + .38 * np.cos(TAU * (v + f * 1.5)))

def wool(name, col, dark):
    m = Mat(name, rough=.92, Sheen_Weight=.55, Sheen_Roughness=.45, Sheen_Tint='#FFD2A8'); m.set(**{'Base Color': m.mix(m.ramp(m.noise(5, 5), [(.3, 0.), (.7, 1.)]), col, dark)}); m.bump(m.noise(150, 3), .5, .012); return m.m

def pilot(at=(0, 0, 0)):
    root = empty('pilot', at); H = empty('head', (0, 0, 5.15), root); sk = skin(); C = dict(root=root, head=H)
    sculpt('face', head_sdf, (-1.25, -1.85, -2.4), (1.25, 1.2, 1.55), .0165, sk, H)
    for s, n in ((-1, 'L'), (1, 'R')):
        loc = (s * .365, -.70, .235); C['eye' + n] = eyeball('eye' + n, H, loc, .275); C['lidU' + n] = lid('lidU' + n, H, loc, .275, sk); C['lidD' + n] = lid('lidD' + n, H, loc, .275, sk, False)
    # groom: mustache, brows, stubble
    grey = hairmat('tache', '#6A3B22', .34, .5); N = 5200; x = rng.uniform(-1, 1, N); x = np.sign(x) * np.abs(x) ** .82 * .56; z = -.605 - .12 * (np.abs(x) / .56) ** 1.6 + rng.uniform(-.085, .065, N); y = on_face(x, z); ok = ~np.isnan(y); x, z, y = x[ok], z[ok], y[ok]; N = len(x); s = np.sign(x); k = np.linspace(0, 1, 9)[None]
    L = rng.uniform(.75, 1.15, N)[:, None] * (.40 + .30 * np.abs(x)[:, None] / .56); clump = vnoise(np.stack([x * 15, z * 6, s], -1))[:, None]; out = np.clip(np.abs(x)[:, None] / .56, .12, 1)
    X = x[:, None] + s[:, None] * L * (out * .80 * k + .10 * k ** 2) + clump * .045 * k; Z = z[:, None] - L * (.50 * k + .42 * k ** 2 * (1 - out * .75)) + L * out * .20 * k ** 3 + rng.normal(0, .012, (N, 1)) * k; Y = y[:, None] - L * (.50 * np.sin(k * 2.0) * (.75 - .25 * out)) + .20 * L * out * k ** 2 + clump * .03 * k
    hair('tache', np.stack([X, Y, Z], -1), rng.uniform(.0042, .0075, N), grey, H)
    for s, n in ((-1, 'L'), (1, 'R')):
        B = empty('brow' + n, (s * .38, -.78, .62), H); C['brow' + n] = B; M = 1100; q = rng.uniform(0, 1, M); x = s * (.11 + q * .52); z = .605 + .055 * np.sin(q * math.pi) - .05 * q + rng.uniform(-.05, .05, M) * (1.1 - .5 * q); y = on_face(x, z); L = rng.uniform(.16, .30, M)[:, None]; k = np.linspace(0, 1, 6)[None]
        X = x[:, None] + s * L * .85 * k; Z = z[:, None] + L * (.55 * (1 - q[:, None]) * k - .28 * k ** 2 * q[:, None]) + rng.normal(0, .014, (M, 1)) * k; Y = y[:, None] - L * .42 * np.sin(k * 2.2); G = np.stack([X, Y, Z], -1) - np.array(B.location); ok = ~np.isnan(G).any((1, 2)); hair('brow' + n + '_h', G[ok], rng.uniform(.004, .007, ok.sum()), grey, B)
    M = 5200; x = rng.uniform(-.72, .72, M); z = rng.uniform(-1.42, -.55, M); y = on_face(x, z); ok = ~np.isnan(y) & (y < -.15) & ~((np.abs(x) < .3) & (z > -.75)); g = np.stack([x, y, z], -1)[ok]; d = rng.normal(0, .35, g.shape) + [0, -1, -.75]; d /= np.linalg.norm(d, axis=1, keepdims=True); hair('stubble', g[:, None] + d[:, None] * (np.linspace(0, 1, 3)[None, :, None] * rng.uniform(.025, .055, (len(g), 1, 1))), .0032, hairmat('stub', '#4A332A', .4, .4), H)
    # beanie: real stitches, a folded rib cuff, loose fuzz
    ow, od = '#D08A1C', '#93560C'; w = wool('beanie', ow, od); nu, nv = 1120, 520; a = np.arange(nu) / nu * TAU; t = np.linspace(0, 1, nv)[:, None]; e = t * math.pi * .5; slump = .06 * vnoise(np.stack([np.cos(a) * 1.6 + 0 * t, np.sin(a) * 1.6 + 0 * t, 2.6 * t + 0 * a], -1), 3); r = np.cos(e) ** .62 * 1.0 + slump * np.sin(e * 2) + knit(nu, nv, 84, 40, .034) * np.clip(np.cos(e) * 2.2, 0, 1)
    P = np.stack([r * 1.02 * np.cos(a), .12 + r * 1.10 * np.sin(a) + .16 * t ** 2, .62 + 1.18 * np.sin(e) * np.ones_like(a) + slump * .6], -1); hat = empty('hat', (0, .06, .30), H); hat.rotation_euler = (-.16, .05, 0); grid('beanie', P, w, parent=hat); C['hat'] = hat
    nv = 150; t = np.linspace(0, 1, nv)[:, None]; sec = t * TAU; th = .085 * np.sign(np.cos(sec)) * np.abs(np.cos(sec)) ** .7; rib = .030 * np.abs(np.sin(a * 46)) ** .7 * (np.cos(sec) > -.2); rr = 1.075 + th + rib + .018 * vnoise(np.stack([np.cos(a) * 3 + 0 * t, np.sin(a) * 3 + 0 * t, 0 * t + 0 * a], -1), 5); P = np.stack([rr * 1.02 * np.cos(a), .12 + rr * 1.08 * np.sin(a), .66 + .225 * np.sign(np.sin(sec)) * np.abs(np.sin(sec)) ** .8 + .02 * np.sin(a * 3)], -1); grid('cuff', P, w, parent=hat)
    M = 13000; q = rng.uniform(0, TAU, M); f = np.where(rng.random(M) < .42, rng.uniform(-.2, .2, M), 9); e = rng.uniform(0, 1.4, M); r0 = np.where(f < 5, 1.18, np.cos(e) ** .62 * 1.02); g = np.stack([r0 * 1.02 * np.cos(q), .12 + r0 * 1.09 * np.sin(q), np.where(f < 5, .66 + f, .62 + 1.19 * np.sin(e))], -1); d = g - [0, .12, .5]; d /= np.linalg.norm(d, axis=1, keepdims=True); d = d + rng.normal(0, .8, d.shape); k = np.linspace(0, 1, 5)[None, :, None]; hair('fuzz', g[:, None] + d[:, None] * k * rng.uniform(.015, .05, (M, 1, 1)) + rng.normal(0, .010, (M, 5, 3)) * k, .0013, hairmat('fuzzm', '#C98620', .55, .2), hat)
    # puffer jacket
    ny = Mat('nylon', rough=.36, Sheen_Weight=.25, Sheen_Roughness=.3, Coat_Weight=.18, Coat_Roughness=.28); co = ny.obj(); ny.set(**{'Base Color': ny.mix(ny.ramp(ny.noise(1.3, 4, co), [(.35, 0.), (.7, 1.)]), '#F0700E', '#C24A06')}); ny.bump(ny.noise(5.5, 5, ny.scale(co, (1, 1, 2.4)), dist=1.1), .38, .06); ny.bump(ny.noise(260, 2, co), .10, .004); ny = ny.m
    def puffs(v, a, n, depth, seed):  # quilted channels with gathered seams
        f = (v * n) % 1; puff = np.sin(f * math.pi) ** .42; gather = vnoise(np.stack(np.broadcast_arrays(np.cos(a) * 9 + seed, np.sin(a) * 9, np.floor(v * n) * 7.3), -1), seed) * .6 + vnoise(np.stack(np.broadcast_arrays(np.cos(a) * 21, np.sin(a) * 21 + seed, v * n * 1.3), -1), seed + 2) * .4; return 1 - depth + depth * puff + depth * .55 * gather * np.exp(-np.minimum(f, 1 - f) * 5.5)
    nu, nv = 520, 520; a = np.arange(nu) / nu * TAU; v = np.linspace(0, 1, nv)[:, None]; z = -1.6 + v * 4.75; base = np.interp(v, [0, .35, .7, .86, .95, 1], [1.30, 1.34, 1.36, 1.16, .80, .62]); r = base * puffs(v, a, 7.0, .13, 1); P = np.stack([r * 1.06 * np.cos(a), r * .80 * np.sin(a) + .1, z * np.ones_like(a)], -1); grid('jacket', P, ny, parent=root)
    zx = np.linspace(-1.5, 2.75, 120); yy = [.1 - .80 * float(np.interp((q + 1.6) / 4.75, [0, .35, .7, .86, .95, 1], [1.30, 1.34, 1.36, 1.16, .80, .62])) * (1 - .13 + .13 * math.sin((((q + 1.6) / 4.75 * 7) % 1) * math.pi) ** .42) - .02 for q in zx]; br = Mat('brass', '#B98A3E', .28, 1.); br.set(Roughness=br.ramp(br.noise(14, 5), [(.3, .18), (.7, .5)])); br = br.m
    for i, (q, yv) in enumerate(zip(zx, yy)): box('tooth', (.028 * (1 if i % 2 else -1), yv, q), (.075, .05, .026), .01, br, root, seg=2)
    tube('placket', [(.10, y - .005, q) for q, y in zip(zx[::6], yy[::6])], .055, ny, root, 160, 16)
    # shearling collar
    col = lathe('collar', [(.50, 2.55), (.92, 2.62), (1.06, 2.90), (.98, 3.22), (.72, 3.34), (.50, 3.1)], Mat('hide', '#8C6A4C', .9).m, root); col.scale = (1.08, .92, 1); col.location = (0, .12, 0)
    M = 9000; q = rng.uniform(0, TAU, M); ww = rng.uniform(0, 1, M); cr = np.interp(ww, [0, .25, .5, .75, 1], [.70, .95, 1.06, .96, .70]); cz = np.interp(ww, [0, .25, .5, .75, 1], [2.58, 2.64, 2.92, 3.24, 3.35]); g = np.stack([cr * 1.08 * np.cos(q), .12 + cr * .92 * np.sin(q), cz], -1); d = g - np.stack([.55 * np.cos(q), .12 + .5 * np.sin(q), np.full(M, 2.95)], -1); d /= np.linalg.norm(d, axis=1, keepdims=True); k = np.linspace(0, 1, 14)[None, :, None]; s1 = np.cross(d, rng.normal(0, 1, d.shape)); s1 /= np.linalg.norm(s1, axis=1, keepdims=True); s2 = np.cross(d, s1); ph = rng.uniform(0, TAU, (M, 1, 1)); cu = rng.uniform(.028, .05, (M, 1, 1))
    hair('shear', g[:, None] + d[:, None] * k * rng.uniform(.10, .20, (M, 1, 1)) + s1[:, None] * cu * np.sin(k * 12 + ph) * np.sqrt(k) + s2[:, None] * cu * np.cos(k * 12 + ph) * np.sqrt(k), .0075, hairmat('wool', '#D8C3A0', .6, .18), root, .7)
    # arms and gloves
    SL = {}
    def arm(n, pts, seed):
        tube('sleeve' + n, pts, .4, ny, root, 360, 220); tube('cuff' + n, [(0, 0, 0), (0, 0, .1), (0, 0, .2)], .2, w, root, 60, 160); v, a = np.linspace(0, 1, 360)[:, None], (np.arange(220) / 220 * TAU)[None]; vc, ac = np.linspace(0, 1, 60)[:, None], (np.arange(160) / 160 * TAU)[None]
        SL[n] = (pts, np.interp(v, [0, .12, .5, .9, 1], [.46, .60, .50, .43, .33]) * puffs(v, a, 6.0, .17, seed), np.interp(vc, [0, .45, .88, 1], [.325, .285, .240, .196]) * (1 + .07 * np.abs(np.sin(ac * 20)) * np.clip((1 - vc) * 8, 0, 1)))
    def lay(name, pts, R):
        C_ = bez(pts, R.shape[0]); T, N, B = frames(C_); a = np.arange(R.shape[1]) / R.shape[1] * TAU; me = bpy.data.objects[name].data; me.vertices.foreach_set('co', np.float32(C_[:, None] + R[..., None] * (np.cos(a)[None, :, None] * N[:, None] + np.sin(a)[None, :, None] * B[:, None])).ravel()); me.update()
    def reach(n, E, pose):  # sleeve and cuff follow the wrist, wherever the hand goes
        m = E.rotation_euler.to_matrix(); W = np.array(m @ Vector(pose['wrist']) + E.location); d = np.array(m @ Vector(pose['arm'])); d /= np.linalg.norm(d); pts, R, Rc = SL[n]
        lay('sleeve' + n, [pts[0], pts[1], tuple(.6 * (W + d * 1.05) + .4 * np.array(pts[2])), tuple(W + d * .42)], R); lay('cuff' + n, [tuple(W + d * k) for k in (.52, .36, .19)], Rc)
    C['reach'] = reach
    arm('R', [(.95, .15, 2.45), (1.52, -.30, 1.62), (1.66, -.98, 1.12), (1.40, -1.62, 1.28)], 11); arm('L', [(-.95, .15, 2.45), (-1.62, -.05, 1.42), (-1.72, -.92, .80), (-1.42, -1.72, .66)], 12)
    M = empty('mug', (.42, -2.62, 1.62), root); M.rotation_euler = (.04, -.06, .12); C['mug'] = M
    en = Mat('enamel', rough=.16, Coat_Weight=.8, Coat_Roughness=.05); sp = en.ramp(en.n('ShaderNodeTexVoronoi', Vector=en.obj(), Scale=17.), [(.10, 1.), (.15, 0.)]); chip = en.ramp(en.noise(6, 7, dist=.4), [(.665, 0.), (.68, 1.)]); en.set(**{'Base Color': en.mix(chip, en.mix(sp, '#E9DFC8', '#22384A'), '#15100D'), 'Roughness': en.mix(chip, (.16,) * 3 + (1,), (.75,) * 3 + (1,))}); en = en.m
    lathe('mugbody', rounded([(0, -.46), (.36, -.46), (.395, -.40), (.405, .44), (.43, .475), (.405, .49), (.375, .44), (.365, -.36), (0, -.38)], .03), en, M, 128); tube('mughandle', [(-.36, 0, .28), (-.62, 0, .24), (-.68, 0, -.02), (-.58, 0, -.24), (-.36, 0, -.28)], .05, en, M, 60, 24); lathe('coffee', [(0, .33), (.34, .33), (.372, .338)], Mat('coffee', '#1B0A04', .04, Coat_Weight=1.).m, M)
    G = empty('restL', (-1.10, -2.80, .34), root); G.rotation_euler = (.16, 0, .34); C['restL'] = G; C['handR'], C['handL'] = skinhands.build('grip', M), skinhands.build('rest', G); reach('R', M, skinhands.grip_pose()); reach('L', G, skinhands.rest_pose())
    return C

def robot(at=(0, 0, 0), R=1.22):
    root = empty('dot', at); B = empty('dotbody', (0, 0, 0), root); C = dict(root=root, body=B); n = -1
    pa = Mat('teal', rough=.28, Coat_Weight=.55, Coat_Roughness=.09); co = pa.obj(); geo = pa.n('ShaderNodeNewGeometry', 7); edge = pa.ramp(geo, [(.515, 0.), (.56, 1.)]); brk = pa.noise(7, 9, co, rough=.7); chips = pa.ramp(pa.math('ADD', pa.math('MULTIPLY', edge, .22), brk), [(.665, 0.), (.685, 1.)]); grime = pa.ramp(pa.noise(2.4, 7, co), [(.40, 0.), (.75, 1.)])
    col = pa.mix(pa.math('MULTIPLY', grime, .65), '#0E8C88', '#07474C'); pa.set(**{'Base Color': pa.mix(chips, col, '#6E655C'), 'Metallic': chips, 'Roughness': pa.mix(chips, pa.ramp(pa.noise(5, 8, co), [(.3, .18), (.75, .46)]), (.42,) * 3 + (1,)), 'Coat Weight': pa.mix(chips, (.55,) * 3 + (1,), (0, 0, 0, 1))}); pa.bump(pa.math('MULTIPLY', chips, -1.), .35, .015); pa.bump(pa.noise(3.5, 3, co), .06, .05); pa = pa.m
    gun = Mat('gun', '#23262B', .34, 1.); gun.set(Roughness=gun.ramp(gun.noise(12, 6), [(.3, .22), (.7, .5)])); gun = gun.m; rub = Mat('rubber', '#0C0D0F', .62).m; br = bpy.data.materials.get('brass') or Mat('brass', '#B98A3E', .28, 1.).m
    ez = .16
    def shell(p):
        d = np.linalg.norm(p, axis=1) - R; q = np.abs(d + .0)
        for c, a, w in ((-.50, 2, .016), (.83, 2, .014)): d = S(d, np.hypot(q, p[:, a] - c) - .030, .02)
        d = S(d, np.hypot(np.abs(d), p[:, 0] - 0) - np.where((p[:, 1] > 0) | (p[:, 2] < -.5), .026, -1), .015); d = S(d, np.hypot(p[:, 0], p[:, 2] - ez) - np.where(p[:, 1] < 0, .80, -9), .05)
        return d
    sculpt('shell', shell, (-1.35,) * 3, (1.35,) * 3, .0175, pa, B)
    for i in range(14):  # rivets along the lower seam
        a = i / 14 * TAU + .2; z = -.64; r = math.sqrt(R * R - z * z); o = lathe('rivet', [(0, .022), (.026, .016), (.036, 0)], br, B, 20); o.location = (r * math.cos(a), r * math.sin(a), z); o.rotation_euler = Vector((math.cos(a) * r, math.sin(a) * r, z)).to_track_quat('Z', 'Y').to_euler()
    E = empty('doteye', (0, -.42, ez), B); C['eye'] = E
    lathe('bezel', rounded([(.60, .10), (.60, .62), (.66, .70), (.76, .70), (.82, .62), (.82, .20), (.80, 0)], .035), gun, E, 200, 'Y'); lathe('ring', rounded([(.585, .50), (.585, .655), (.625, .675), (.645, .60)], .02), br, E, 200, 'Y')
    for i in range(48): a = i / 48 * TAU; o = box('knurl', (.825 * math.cos(a), -.46, .825 * math.sin(a)), (.03, .20, .045), .01, gun, E, seg=2); o.rotation_euler = (0, -a, 0)
    P = empty('pupil', (0, 0, 0), E); C['pupil'] = P
    ir = Mat('iris', rough=.3, metal=.7); c = ir.obj(); x = ir.n('ShaderNodeSeparateXYZ', Vector=c); t = ir.t.nodes[-1]; ang = ir.math('ARCTAN2', t.outputs[0], t.outputs[2]); rad = ir.math('SQRT', ir.math('ADD', ir.math('POWER', t.outputs[0], 2.), ir.math('POWER', t.outputs[2], 2.))); f = ir.noise(3., 5, ir.n('ShaderNodeCombineXYZ', X=ir.math('MULTIPLY', ang, 9.), Y=ir.math('MULTIPLY', rad, 3.))); cc = ir.mix(ir.ramp(f, [(.32, 0.), (.66, 1.)]), '#F0A83A', '#7A2E08'); cc = ir.mix(ir.ramp(rad, [(.25, .85), (.40, 0.)]), cc, '#FFD98A'); cc = ir.mix(ir.ramp(rad, [(.50, 0.), (.585, 1.)]), cc, '#2A120A'); ir.set(**{'Base Color': cc, 'Emission Color': cc, 'Emission Strength': .42}); ir.bump(f, .7, .03)
    lathe('irisdisc', [(.285, .28), (.315, .32), (.59, .22)], ir.m, P, 160, 'Y'); blk = Mat('void', '#020203', .08, Coat_Weight=1.).m; lathe('pupilwell', [(0, .02), (.25, .04), (.285, .29)], blk, P, 96, 'Y'); lathe('innerlens', [(0, .22), (.12, .21), (.24, .165), (.272, .13)], Mat('coated', '#05060A', .03, Coat_Weight=1., Coat_Tint='#8B5CFF', Thin_Film_Thickness=420., Thin_Film_IOR=1.6).m, P, 96, 'Y')
    gl = Mat('lens', '#FFFFFF', .0, Transmission_Weight=1., IOR=1.18, Coat_Weight=1., Coat_Roughness=.0, Thin_Film_Thickness=260., Thin_Film_IOR=1.38).m; a = np.linspace(0, 1, 40); g = lathe('glass', [(.59 * q, .50 + .20 * math.sqrt(max(0, 1 - (q * .97) ** 2))) for q in a], gl, E, 160, 'Y'); g.visible_shadow = False
    L = empty('dotlid', (0, 0, 0), E); C['lid'] = L; th = np.linspace(0, 1, 60)[:, None]; ph = np.linspace(-1, 1, 160)[None]; rim = .735  # shutter: an enamel visor that slides down over the lens
    def visor(y0, flip): X = rim * ph; top = np.sqrt(np.clip(rim ** 2 - X ** 2, 0, None)); Zc = top * (1 - th) + 0 * th; Y = -(y0 + .17 * np.sqrt(np.clip(1 - (X ** 2 + Zc ** 2) / (rim * 1.02) ** 2, 0, 1))); return np.stack([X + 0 * th, Y, Zc], -1)
    def shut(e):  # e: height of the lid's edge. Above .1 the whole visor lifts; below, it rolls down over the lens
        low = min(0., e - .1); X = rim * ph; top = np.sqrt(np.clip(rim ** 2 - X ** 2, 0, None)); Zc = top * (1 - th) + np.maximum(low, -top) * th; Y = -(.705 + .17 * np.sqrt(np.clip(1 - (X ** 2 + Zc ** 2) / (rim * 1.02) ** 2, 0, 1))); o1.data.vertices.foreach_set('co', np.float32(np.stack([X + 0 * th, Y, Zc], -1)[:, ::-1]).ravel()); o1.data.update(); L.location = (0, 0, max(e, .1)); w = math.sqrt(max(.02, 1 - (low / rim) ** 2)); lip.location = (0, -.17 * (1 - w) * -.35, low); lip.scale = (w, 1, 1)
    C['shut'] = shut
    o1 = grid('visor', visor(.705, 0)[:, ::-1], pa, False, L); so = o1.modifiers.new('s', 'SOLIDIFY'); so.thickness = .055; so.offset = -1; bv = o1.modifiers.new('b', 'BEVEL'); bv.width = .014; bv.segments = 2
    lip = tube('visorlip', [(x, -.735 - .17 * math.sqrt(max(0, 1 - (x / (rim * 1.02)) ** 2)), .0) for x in np.linspace(-.73, .73, 21)], .030, br, L, 120, 16)
    # antenna, hubs, hoses, grippers
    tube('spring', [(0, 0, R - .02), (0, 0, R + .2)], .075, gun, B, 60, 24, lambda v, a: 1 + .16 * np.sin(v * 60)); tube('whip', [(0, 0, R + .18), (.02, .02, R + .5), (.10, .04, R + .82)], .016, gun, B, 40, 12); sculpt('bulb', lambda p: sphere(p, (0, 0, 0), .075), (-.1,) * 3, (.1,) * 3, .008, glow('red', '#FF2A12', 9.), B).location = (.11, .04, R + .88)
    for s in (-1, 1): o = lathe('hub', rounded([(0, .20), (.15, .20), (.17, .16), (.17, .13), (.27, .12), (.29, .07), (.29, -.1)], .02), gun, B, 96); o.location = (s * (R - .05), .0, -.12); o.rotation_euler = (0, s * math.pi / 2, 0); o = lathe('hubcap', rounded([(0, .235), (.085, .235), (.10, .19)], .012), br, B, 48); o.location = (s * (R - .05), 0, -.12); o.rotation_euler = (0, s * math.pi / 2, 0)
    def claw(p, rot):
        K = empty('claw', p, root); K.rotation_euler = rot; lathe('wrist', rounded([(0, -.14), (.13, -.14), (.15, -.08), (.15, .06), (.10, .10), (0, .10)], .02), br, K, 64); J = []
        for i in range(3): a = i / 3 * TAU + .5; J.append((a, tube('finger', hands.prong(a, 0), lambda v: np.interp(v, [0, .5, 1], [.052, .058, .04]), gun, K, 40, 20), tube('pad', hands.prong(a, 0)[1:] and hands.padpath(a, 0), .062, rub, K, 24, 18)))
        return K, J
    hose = lambda v, a: 1 + .13 * np.abs(np.sin(v * 70)) ** .6
    tube('hoseR', [(R + .12, 0, -.12), (R + .62, -.45, -.35), (R + .55, -1.35, -.62), (R + .10, -1.95, -.62)], .088, rub, root, 420, 28, hose); C['clawR'], C['jawR'] = claw((R + .05, -2.03, -.60), (1.35, 0, -.5)); tube('hoseL', [(-R - .12, 0, -.12), (-R - .48, -.40, -.55), (-R - .30, -1.10, -1.0), (-R + .05, -1.55, -1.08)], .088, rub, root, 420, 28, hose); C['clawL'], C['jawL'] = claw((-R + .12, -1.63, -1.08), (1.4, 0, .5))
    return C
