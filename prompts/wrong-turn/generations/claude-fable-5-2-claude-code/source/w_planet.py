"""PLANET: the pilot's face is a world, wound from one single thread that starts at the tip of the nose.
blender -b --factory-startup -P w_planet.py -- out.png [samples] [scale]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from yarn import *
from film import *
sm, sc = SAMPLES, SCALE
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
setup(samples=sm, scale=sc, bloom=.10); s = bpy.context.scene; w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.010, .012, .022, 1)
H = lambda c: np.array(hexc(c)[:3])
SK, FL, HA, HD, DK, WH, PU, LD = map(H, ('#E58A55', '#CF4A28', '#E3A01E', '#B06F10', '#4A2212', '#F2E7D2', '#16222E', '#C2683E'))

BASE = dict(lid=.20, low=-.40, brow=0., tilt=0., nose=(0, 0, 0), big=1., mouth=0., tache=0., lookL=(.20, -.97, -.10), lookR=(-.16, -.98, -.10), puff=0.)
FACES = dict(base=BASE, wide=dict(BASE, lid=.70, low=-.52, brow=.30, lookL=(.44, -.89, .10), lookR=(-.44, -.89, .10)), sniff=dict(BASE, lid=.02, low=-.22, brow=.16, tilt=.10, nose=(.10, -.06, .16), big=1.06, lookL=(.40, -.91, .08), lookR=(-.40, -.91, .08)),
    ahh=dict(BASE, lid=-.26, low=-.30, brow=.40, tilt=.16, nose=(0, -.04, .34), big=1.16, mouth=1., tache=.22, puff=.06), choo=dict(BASE, lid=-.30, low=-.26, brow=-.20, tilt=-.16, nose=(0, -.16, -.16), big=1.10, mouth=.50, tache=-.08, puff=.10))
def regions(p, X, paint=False):
    nx, ny, nz = X['nose']; b = X['big']; m = p.copy(); m[:, 0] = np.abs(m[:, 0]); sk = np.linalg.norm(p, axis=1) - 3.
    sk = U(sk, capsule(m, (.45, -2.72, 1.12 + X['brow'] * .7), (1.65, -2.15, 1.05 + X['brow'] * .7), .34), .45); sk = U(sk, sphere(m, (1.28, -2.12 - X['puff'], -.62), .82 + X['puff']), .6); sk = U(sk, sphere(p, (0, -2.35, -2.15 - .30 * X['mouth']), .72), .5); sk = S(sk, sphere(m, (1.02, -3.02, .42), .60), .40)
    sk = U(sk, ellipsoid(m, (3.02, .1, .05), (.34, .55, .80)), .25); tip = (nx, -3.78 + ny, -.52 + nz); nose = U(capsule(p, (0, -2.75, .80), (nx, -3.55 + ny, -.42 + nz), .30, .52 * b), sphere(p, tip, .66 * b), .25); nose = U(nose, ellipsoid(p, (nx - .52 * b, -3.28 + ny, -.66 + nz), (.34 * b, .42, .30 * b)), .16); nose = U(nose, ellipsoid(p, (nx + .52 * b, -3.28 + ny, -.66 + nz), (.34 * b, .42, .30 * b)), .16); sk = U(sk, nose, .22)
    sk = S(sk, capsule(m, (.80, -3.0, -.70), (1.60, -2.6, -1.60), .10), .30); mo = X['mouth']; lip = U(capsule(m, (0, -2.82, -1.86 - .42 * mo), (.36, -2.75, -1.82 - .34 * mo), .16), 9 + 0 * sk, 0); sk = U(sk, lip, .15); cave = 9 + 0 * sk
    if mo > .05: hole = ellipsoid(p, (0, -3.05, -1.78 - .10 * mo), (.40 + .34 * mo, .90, .10 + .40 * mo)); sk = S(sk, hole, .14); cave = np.where(hole < .10, sk - (.20 if paint else 0), 9)
    eye = sphere(m, (1.02, -2.42, .40), .60); q = p - np.stack([np.sign(p[:, 0]) * 1.02, np.full(len(p), -2.42), np.full(len(p), .40)], 1); lid = np.maximum(sphere(m, (1.02, -2.42, .40), .68), -(q[:, 2] - X['lid'])); low = np.maximum(sphere(m, (1.02, -2.42, .40), .66), q[:, 2] - X['low'])
    ax = np.where(p[:, :1] < 0, V(*X['lookL'])[None], V(*X['lookR'])[None]); ax = ax / np.linalg.norm(ax, axis=1, keepdims=True); al = (q * ax).sum(1); off = np.linalg.norm(q - al[:, None] * ax, axis=1); pup = np.where(al > 0, np.maximum(eye - (.16 if paint else .012), off - .25), 9); iri = np.where(al > 0, np.maximum(eye - (.08 if paint else .006), off - .37), 9)
    bz, tl = X['brow'], X['tilt']; brow = capsule(m, (.38, -2.98, 1.22 + bz + tl), (1.78, -2.36, 1.36 + bz - tl), .23, .13); tz = X['tache']; ta = U(capsule(m, (.16, -3.42, -1.20 + tz), (1.15, -2.98, -1.48 + tz), .33, .32), capsule(m, (1.15, -2.98, -1.48 + tz), (2.30, -2.15, -1.12 + tz * 1.5), .32, .06), .12)
    z = p[:, 2]; rr = np.hypot(p[:, 0], p[:, 1]); ang = np.arctan2(p[:, 1], p[:, 0]); cuff = np.hypot(np.maximum(np.abs(rr - 2.62) - .10, 0), np.maximum(np.abs(z - 1.86) - .28, 0)) - .16 - .035 * np.abs(np.sin(ang * 26)); dome = np.maximum(ellipsoid(p, (0, 0, 1.75), (2.64, 2.64, 1.75)) - .03 * np.abs(np.sin(ang * 20)), 1.8 - z)
    cover = -np.minimum(lid, low) * 3; nb = sphere(p, (nx, -3.5 + ny, -.45 + nz), .9) * .0 + nose
    return [(SK, sk), (FL, nb + .05), (WH, eye), (np.array([.10, .28, .28]), np.maximum(iri, cover) if paint else iri), (PU, np.maximum(pup, cover) if paint else pup), (LD, lid), (LD, low), (DK, brow), (DK, ta), (HD, cuff), (HA, dome), (np.array([.05, .008, .006]), cave)]
def planet(p, X=BASE):
    d = None
    for _, e in regions(p, X): d = e if d is None else U(d, e, .05)
    return d
# meridians from the nose tip outwards; wind the thread at even spacing along the real surface
NA, NF = 720, 440; th = np.arange(NA) / NA * TAU; ph = np.linspace(.0, math.radians(122), NF); pole = V(0, -.990, -.140); pole /= np.linalg.norm(pole); e1 = np.array([1., 0, 0]); e2 = np.cross(pole, e1) * -1
DIR = np.cos(ph)[:, None, None] * pole + np.sin(ph)[:, None, None] * (np.cos(th)[None, :, None] * e1 + np.sin(th)[None, :, None] * e2); PITCH = .064; TURNS = [0]; per = 900
def winding(name):
    X = FACES[name]; f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cache', 'wind_%s_5.npz' % name)
    if os.path.exists(f): z = np.load(f); TURNS[0] = TURNS[0] or int(z['t']); return z['P'], z['N'], z['C']
    d = np.float32(DIR.reshape(-1, 3)); t = np.full(len(d), 5.4, np.float32)
    for _ in range(70): t = np.maximum(t - .62 * planet(d * t[:, None], X), 1.)
    RAD = t.reshape(NF, NA); SUR = DIR * RAD[..., None]; arc = np.concatenate([np.zeros((1, NA)), np.cumsum(np.linalg.norm(np.diff(SUR, axis=0), axis=2), axis=0)]); kern = np.exp(-(np.arange(-48, 49) / 18.) ** 2); kern /= kern.sum(); sm_ = np.stack([np.convolve(np.concatenate([r[-48:], r, r[:48]]), kern, 'valid') for r in arc]); TURNS[0] = TURNS[0] or int(sm_[-1].min() / PITCH)
    a = np.arange(TURNS[0] * per) / per; J = (a * NA) % NA; j0 = J.astype(int) % NA; j1 = (j0 + 1) % NA; fr = J - np.floor(J); tgt = a * PITCH + .012; PH = np.zeros(len(a))
    for j in range(NA): k = np.nonzero(j0 == j)[0]; PH[k] += np.interp(tgt[k], sm_[:, j], ph) * (1 - fr[k]); k = np.nonzero(j1 == j)[0]; PH[k] += np.interp(tgt[k], sm_[:, j], ph) * fr[k]
    i = np.clip(PH / ph[-1] * (NF - 1), 0, NF - 1.001); i0 = i.astype(int); fi = i - i0; R_ = (RAD[i0, j0] * (1 - fi) + RAD[i0 + 1, j0] * fi) * (1 - fr) + (RAD[i0, j1] * (1 - fi) + RAD[i0 + 1, j1] * fi) * fr; TH = a * TAU; P = (np.cos(PH)[:, None] * pole + np.sin(PH)[:, None] * (np.cos(TH)[:, None] * e1 + np.sin(TH)[:, None] * e2)) * R_[:, None]
    pf = np.float32(P); e = .02; g = np.stack([planet(pf + V(*(e * np.eye(3)[q])), X) - planet(pf - V(*(e * np.eye(3)[q])), X) for q in range(3)], 1); NN = g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6); G = regions(pf, X, True); DD = np.stack([d for _, d in G], 1); wt = np.exp(-np.clip((DD - DD.min(1, keepdims=True)) / .022, 0, 40)); wt /= wt.sum(1, keepdims=True); col = wt @ np.array([c for c, _ in G]); col = np.clip(col * (1 + .10 * vnoise(np.stack([a * 9, a * 0, a * 0], 1), 4))[:, None], 0, 1)
    P, NN, col = (np.float32(q) for q in (P + NN * .010, NN, col)); np.savez(f, P=P, N=NN, C=col, t=TURNS[0]); return P, NN, col
WIND = {n: winding(n) for n in FACES}
W = empty('world'); W.rotation_euler = (.0, .07, .20); TM = wool_thread()
CORE = sculpt('core', lambda p: planet(p) + .40, (-3.7, -4.7, -3.4), (3.7, 3.3, 3.8), .06, Mat('core', '#2A0A06', .95).m, W)
# the end of the thread drifts away into space; the start pokes out of the nose
C_ = bez([(-1.2, 1.2, -2.4), (-.2, .9, -3.2), (1.0, -.6, -3.95), (2.5, -1.3, -4.15), (4.0, -1.2, -3.3), (4.35, -1.0, -1.9), (3.95, -.9, -1.2), (3.65, -1.0, -1.9), (4.4, -1.1, -2.7), (6.2, -.9, -2.9)], 700); yarn('tail', C_, None, SK * [1.05, .85, .7], .0335, TM, None, fuzz=.5)

# Dot in this world: a ball of teal yarn with a button for an eye, and a flag
top = np.array([-.17, -3.86, .36]); DOT0 = Vector((-.07, -3.86, .66)); ND = empty('dot', tuple(top + [.10, 0, .30]), W); ND.scale = (.46,) * 3; ND.rotation_euler = (.10, .10, .28); ball('wool', 1., H('#159A94'), .050, TM, ND, 30, 8); K = empty('eye', (0, -1.02, .10), ND)
bk = Mat('btnblack', '#0B0C0F', .22, Coat_Weight=.8).m; am = Mat('btnamber', '#E8951E', .18, Coat_Weight=1., Subsurface_Weight=.2, Subsurface_Radius=(.6, .3, .1), Subsurface_Scale=.1); am.set(**{'Base Color': am.ramp(am.n('ShaderNodeVectorMath', 1, operation='LENGTH', i0=am.scale(am.obj(), (1, .0, 1))), [(.22, '#FFC247'), (.40, '#F09A1E'), (.54, '#B95A08')])}); am = am.m
sculpt('eyecup', lambda q: np.minimum(np.hypot(np.maximum(np.abs(np.hypot(q[:, 0], q[:, 2]) - .60) - .03, 0), np.maximum(np.abs(q[:, 1]) - .30, 0)) - .045, torus(q, (0, -.32, 0), .60, .085, 1)), (-.75, -.45, -.75), (.75, .40, .75), .024, bk, K)
sculpt('eyedome', lambda q: ellipsoid(q, (0, -.17, 0), (.57, .25, .57)), (-.64, -.5, -.64), (.64, .2, .64), .024, am, K)
PU_ = empty('pupil', (0, -.42, 0), K); sculpt('pup', lambda q: ellipsoid(q, (0, 0, 0), (.22, .045, .22)), (-.27, -.1, -.27), (.27, .1, .27), .014, bk, PU_); sculpt('spark', lambda q: ellipsoid(q, (-.085, -.045, .095), (.055, .02, .055)), (-.17, -.09, .01), (.0, .0, .18), .008, glow('spark', '#FFFFFF', 1.1), PU_)
felt = Mat('felt', '#0E7C78', .95, Sheen_Weight=.8, Sheen_Roughness=.5); felt.bump(felt.noise(40, 6), .6, .02); felt = felt.m; LIDS = [sculpt('lid%d' % n_, lambda q, c_=c_: np.maximum(np.maximum(ellipsoid(q, (0, -.17, 0), (.625, .345, .625)), -ellipsoid(q, (0, -.17, 0), (.575, .275, .575))), np.maximum(c_ - q[:, 2], q[:, 1] + .12)), (-.72, -.6, -.72), (.72, .0, .72), .022, felt, K) for n_, c_ in enumerate((.36, .14, -.06, -.50))]
for o in LIDS: o.rotation_euler = (0, .12, 0)
def cleaner(pts, parent, c='#1B1D22', r=.05):  # pipe cleaner: wire with bristles
    Q = resample(bez(pts, 200), .02)[0]; tube('wire', Q[::4], r * .35, bk, parent, 60, 8); M = len(Q) * 26; i = rng.integers(0, len(Q), M); d = rng.normal(0, 1, (M, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); curves('bristle', list(Q[i][:, None] + d[:, None] * np.linspace(0, 1, 3)[None, :, None] * r * rng.uniform(1.1, 2., (M, 1, 1))), [.006] * M, [H(c)] * M, TM, parent)
cleaner([(.95, -.1, -.1), (1.45, -.3, .10), (1.75, -.45, .62)], ND); cleaner([(-.95, -.1, -.1), (-1.35, -.35, -.5), (-1.15, -.5, -1.0)], ND); cleaner([(.3, 0, -.9), (.36, -.1, -1.15), (.34, -.3, -1.28)], ND); cleaner([(-.3, 0, -.9), (-.36, -.1, -1.15), (-.34, -.3, -1.28)], ND); cleaner([(0, 0, .95), (.06, 0, 1.25), (.16, 0, 1.5)], ND, r=.03); o = ball('pom', .10, H('#E23A22'), .02, TM, ND, 10, 5); [setattr(q, 'location', (.18, 0, 1.6)) for q in bpy.data.objects if q.name.startswith('pom')]
FL_ = empty('flag', (1.22, -.30, -1.20), ND); FL_.rotation_euler = (0, .07, 0); FLOC = FL_.matrix_basis.copy(); pole_ = Mat('wood', '#D9B27A', .6); pole_.bump(pole_.noise(6, 5, pole_.scale(pole_.obj(), (20, 20, 1))), .4, .01); tube('pole', [(0, 0, 0), (0, 0, 2.2), (.02, 0, 4.5)], .045, pole_.m, FL_, 40, 12); sculpt('match', lambda p: ellipsoid(p, (0, 0, 0), (.085, .085, .14)), (-.12,) * 3, (.12, .12, .2), .012, Mat('matchhead', '#B8231A', .8).m, FL_).location = (.02, 0, 4.58)
uu, vv = np.meshgrid(np.linspace(0, 1, 60), np.linspace(0, 1, 40)); fx, fz = .04 + uu * 1.85, 4.35 - vv * 1.15; fy = -.10 * np.sin(uu * 5.2 + .4) * uu - .02; cream = Mat('feltcream', '#EFE2C6', .95, Sheen_Weight=.7); cream.bump(cream.noise(40, 6), .6, .02); o = grid('cloth', np.stack([fx, fy, fz], -1), cream.m, False, FL_); so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .035
def on(u, v): return (.04 + u * 1.85, -.10 * math.sin(u * 5.2 + .4) * u - .075, 4.35 - v * 1.15)
for pts in ([(.18, .5), (.5, .5), (.80, .5)], [(.58, .22), (.70, .36), (.82, .5)], [(.58, .78), (.70, .64), (.82, .5)]): yarn('arrow', bez([on(*q) for q in pts], 40), None, H('#0E8C86'), .045, TM, FL_, fuzz=.4)

# night sky: navy cloth, sewn stars, button moons
cl = Mat('cloth', rough=.95, Sheen_Weight=.35, Sheen_Tint='#7FA0FF'); co = cl.n('ShaderNodeNewGeometry', 0); wx, wz = (cl.n('ShaderNodeTexWave', 0, Vector=co, Scale=9., Distortion=.6, Detail=2., bands_direction=q) for q in 'XZ'); cl.set(**{'Base Color': cl.mix(cl.ramp(cl.noise(.35, 6, co), [(.35, 0.), (.7, 1.)]), '#101A3E', '#221448')}); cl.bump(cl.math('ADD', wx, wz), .55, .03); cl.bump(cl.noise(.8, 4, co), .4, .25); SK = [(-90, 6), (20, 6)] + [(20 + 8 * math.sin(q * math.pi / 24), 6 - 8 * (1 - math.cos(q * math.pi / 24))) for q in range(1, 13)] + [(28, -90)]; mesh('sky', [(x, y, z) for x, y in SK for z in (-70, 70)], [(2 * q, 2 * q + 2, 2 * q + 3, 2 * q + 1) for q in range(len(SK) - 1)], cl.m)  # curves round the right side, where the last dive looks
for i in range(64):
    x, z = rng.uniform(-7.4, 7.4), rng.uniform(-7.4, 9.4); q = rng.uniform(.08, .26); c = H(('#FFF1D0', '#FFD27A', '#9FD8FF', '#FFB59A')[int(rng.integers(0, 4))]); r0 = rng.uniform(0, 1)
    for k in range(2 if q < .15 else 4): an = r0 + k * math.pi / (2 if q < .15 else 4); dx, dz = q * math.cos(an), q * math.sin(an); yarn('star', bez([(x - dx, 5.99, z - dz), (x - dx * .7, 5.94, z - dz * .7), (x, 5.91 - .02 * k, z), (x + dx * .7, 5.94, z + dz * .7), (x + dx, 5.99, z + dz)], 24), None, c, .020, TM)
for (x, z, r, c, t) in ((-4.3, 5.2, 1.05, '#E9DCC2', '#C0392B'), (4.6, -3.9, .62, '#B23A5E', '#FFE2A6')): b = button('moon', r, Mat('moonb' + c, c, .25, Coat_Weight=.7, Subsurface_Weight=.15, Subsurface_Radius=(.5, .4, .3), Subsurface_Scale=.1).m, None, 4, H(t), TM); b.location = (x, 5.78, z); b.rotation_euler = (.06, .4, -.05)
c = Vector((0, -1, 0)); light('key', (-7, -10.5, 7.5), c, 2.8, 2700, '#FFE4C4'); light('fill', (8, -10, -2), c, 6, 520, '#A9C0FF'); light('rimR', (7.2, 2.8, 4.5), c, 2.4, 1300, '#7FC8FF', spread=130); light('rimL', (-7, 2.5, -2), c, 2.4, 800, '#FF8A4A', spread=130); light('sky', (0, -6, 12), (0, 6, 3), 4, 1100, '#A9B8FF')
AIM = camera(66, .34); DUR = 9.0; STAB = 2.05; CHOO = 5.45
LAMPS = [(o.data, o.data.energy) for o in bpy.data.objects if o.type == 'LIGHT']; bpy.context.scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.010, .011, .050, 1); HOLD = [o for o in bpy.data.objects if o.name.startswith('tail')]
def face(t):
    """Blend of the woven expressions"""
    K = dict(wide=kf(t, (STAB, 0.), (STAB + .10, 1., 'out2'), (2.95, 1.), (3.15, .0), (CHOO + .16, 0.), (CHOO + .42, 1.)), sniff=kf(t, (2.95, 0.), (3.15, 1.), (3.70, 1.), (3.95, 0.), (4.55, 0.), (4.65, .6), (4.80, 0.)), ahh=kf(t, (3.70, 0.), (4.10, .62), (4.40, .70), (4.60, .30), (5.28, 1.08, 'in2'), (CHOO - .005, 1.12), (CHOO + .005, 0.)), choo=kf(t, (CHOO - .005, 0.), (CHOO + .005, 1.15), (CHOO + .16, 1.), (CHOO + .42, 0.)))
    b = WIND['base']; P, N, C = b[0].copy(), b[1].copy(), b[2].copy()
    for n, w in K.items():
        if abs(w) > .001: q = WIND[n]; P += (q[0] - b[0]) * w; N += (q[1] - b[1]) * w; C += (q[2] - b[2]) * min(1, max(0, w))
    tw = .10 * math.sin(t * 31) * math.exp(-((t - 3.42) / .20) ** 2) + .07 * math.sin(t * 37) * math.exp(-((t - 4.5) / .12) ** 2); near = np.exp(-(np.linalg.norm(P - [0, -3.8, -.45], axis=1) / .75) ** 2)[:, None]; P += near * np.array([tw, 0, .05 * abs(tw) * 10 * .5]); sq = .06 * ring(t, CHOO, 15, .28); P *= np.array([1 + sq, 1 + sq, 1 - sq]); return P, np.clip(N, -2, 2), np.clip(C, 0, 1)
def pose(t):
    drop('line', 'line_fuzz', 'whip', 'whip_fuzz'); P, N, C_ = face(t); un = EASE['in2'](seg(t, CHOO + .10, 8.35)) ** .72; arc_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); cut = int(np.searchsorted(arc_, un * arc_[-1])); NY = 26000; ycut = int(un * NY); CORE.hide_render = t > CHOO + .06
    W.rotation_euler = (.03 * math.sin(t * .8) - .13 * kf(t, (3.7, 0.), (4.1, .5), (4.6, .25), (5.3, 1.), (CHOO, 1.), (CHOO + .06, -1.2, 'in2'), (CHOO + .7, 0.)), .07 + .03 * math.sin(t * .7), .20 + .05 * math.sin(t * .55) + .9 * un ** 2); W.location = (0, .9 * un ** 2, .06 * math.sin(t * 1.3))
    if cut < len(P) - 30: yarn('line', P, N, C_, .0335, TM, W, fuzz=.14, n=NY, cut=ycut)
    # ---- Dot: proud, then worried, then airborne
    hop = .16 * max(0, math.sin(seg(t, 1.35, 1.65) * math.pi)) + .22 * max(0, math.sin(seg(t, STAB - .42, STAB) * math.pi)) + .05 * abs(math.sin(t * 9)) * (2.4 < t < 2.95); ride = Vector((0, -.04, .34)) * kf(t, (3.7, 0.), (4.1, .62), (4.4, .7), (4.6, .3), (5.28, 1.05), (CHOO, 1.05)) + Vector((.10, -.04, .12)) * kf(t, (2.95, 0.), (3.15, 1.), (3.7, 1.), (3.95, 0.)); p0 = DOT0 + ride + Vector((0, 0, hop)); lean = kf(t, (3.9, 0.), (4.2, .25), (4.6, .1), (5.3, .42), (CHOO, .45)); R0 = (.10 + lean, .10 - .16 * (2.1 < t < 2.95) * math.sin(t * 6), .28 + kf(t, (1.0, 0.), (1.2, -.5, 'snap'), (1.5, -.5), (1.62, .25, 'snap'), (1.9, 0.), (3.2, 0.), (3.4, -.25)))
    if t <= CHOO: ND.location, ND.rotation_euler = p0, R0; FL_.matrix_basis = Matrix.Translation((0, 0, kf(t, (0, 2.2), (STAB - .40, 2.2), (STAB - .12, 2.9), (STAB, 0., 'in3')))) @ FLOC; ND.parent = W
    else:
        ND.parent = None; q = t - CHOO; start = W.matrix_world.translation + Vector((-.6, -4.0, .9)); way = [(0., tuple(start)), (.30, (1.5, -7.2, 3.2), 'out2'), (1.15, (-2.3, -8.6, 3.9)), (2.05, (2.3, -8.6, 2.3)), (2.80, (.15, -8.2, 1.25)), (3.60, (.05, -8.2, 1.15))]; ND.location = kf(q, *way); sp = min(q, 2.75) / 2.75; sp = 1 - (1 - sp) ** 1.8; ND.rotation_euler = (.55 + (.10 - .55) * sp + .16 * math.sin(q * 5.3) * (1 - sp), .10 + sp * 4 * math.pi, .03 - .25 * sp + .30 * math.sin(q * 3.9) * (1 - sp))  # a cartwheel, so his face stays towards us; FL_.matrix_basis = FLOC
    bpy.context.view_layer.update(); px, pz = kf(t, (0, (.06, .02)), (1.0, (.06, .02)), (1.08, (-.16, .05), 'snap'), (1.45, (-.16, .05)), (1.53, (.17, -.02), 'snap'), (STAB, (.17, -.06)), (2.35, (.02, .04), 'snap'), (3.1, (.02, .04)), (3.2, (-.06, -.17), 'snap'), (CHOO, (-.04, -.17)), (CHOO + .08, (0., 0.), 'snap'), (7.9, (0., 0.)), (8.0, (-.12, .0), 'snap')); fly = seg(t, CHOO, CHOO + .06) * (1 - seg(t, 7.75, 7.95))
    if fly > .5: px, pz = .11 * math.cos(t * 11), .11 * math.sin(t * 11)
    PU_.location = (px, -.17 - .25 * math.sqrt(max(.05, 1 - (px * px + pz * pz) / .57 ** 2)) - .012, pz); PU_.rotation_euler = (-pz * .9, 0, px * .9); PU_.scale = (1 - .34 * fly, 1, 1 - .34 * fly)
    show(LIDS, 3 if blink(t, .9, 1.9, 2.75, 4.2, 7.85) > .5 else 4 if fly > .5 or STAB < t < STAB + .5 else 0 if 3.1 < t < CHOO else 1 if t < STAB else 2 if t > 7.9 else 1)
    # the thread is snagged on his flag: wherever he goes, the planet follows
    if t > CHOO + .02 and cut < len(P) - 30:
        a = W.matrix_world @ Vector(P[min(cut, len(P) - 1)]); tn = (W.matrix_world.to_3x3() @ Vector((P[max(0, cut - 9)] - P[min(cut + 9, len(P) - 1)]).astype(float))).normalized(); out_ = (W.matrix_world.to_3x3() @ Vector(N[cut])).normalized(); b = FL_.matrix_world @ Vector((0, 0, 1.0)); L = (b - a).length; k = np.linspace(0, 1, 60); c1 = a + tn * L * .30 + out_ * L * .25; c2 = b + Vector((.2, .6, -.7)) * L * .22; X_ = np.outer((1 - k) ** 3, a) + np.outer(3 * (1 - k) ** 2 * k, c1) + np.outer(3 * (1 - k) * k * k, c2) + np.outer(k ** 3, b); env = np.sin(k * math.pi)[:, None]; X_ = X_ + env * .34 * np.stack([np.sin(k * 17 - t * 24), np.cos(k * 13 - t * 19) * .6, np.sin(k * 15 - t * 27 + 1)], 1); yarn('whip', bez(X_, 500), None, np.array(C_[min(cut, len(P) - 1)]), .0335, TM, None, fuzz=.3)
    for o in HOLD: o.hide_render = False; o.location = (0, 0, .05 * math.sin(t * 1.6))
    AIM(*CAM(t)); near_ = 1 - .55 * io(seg(t, 8.1, 8.8))
    for L, e in LAMPS: L.energy = e * near_
CAMAT = lambda t: kf(t, (0., (-.2, -20., 1.1)), (DUR, (0, -20, 1.1)))
def CAM(t):
    near = W.matrix_world @ (DOT0 + Vector((0, 0, .02))); z = math.exp(math.log(.60) + (math.log(6.2) - math.log(.62)) * EASE['io'](seg(t, 0, 1.25))); a0 = near + Vector((-.42 * (1 - seg(t, .2, 1.4)), -1, .22)).normalized() * z; k = io(seg(t, 2.15, 3.15)); a1 = Vector((0, -20, 1.1)); push = Vector((0, 1.2 * io(seg(t, 3.7, 5.3)), 0)) - Vector((0, 1.6 * io(seg(t, CHOO, CHOO + .5)), 0)); s = .26 * decay(t, CHOO, .30) + .006
    at = a0.lerp(a1 + push, k) + Vector((shake(t, 1) * s, 0, shake(t, 2) * s)); to = near.lerp(Vector((0, 0, .42)), k); f = near.lerp(Vector((0, -3.2, .4)), k); end = io(seg(t, 7.4, 8.4)); f = f.lerp(Vector(ND.matrix_world.translation) + Vector((0, -.4, 0)), end if t > CHOO else 0.)
    if t > 8.0: u = seg(t, 8.0, 8.96); n = Vector(ND.matrix_world.translation); v = Vector(at) - n; L = v.length; v = v.normalized().lerp(Vector((-1, -.28, .42)).normalized(), io(min(1, u * 1.5))).normalized(); at = n + v * math.exp(math.log(L) + (math.log(.58) - math.log(L)) * u ** 1.5); to = to.lerp(n, io(min(1, u * 1.8))); f = f.lerp(n + v * .46, io(min(1, u * 1.5)))
    return tuple(at), tuple(to), tuple(f), .04 * ring(t, CHOO, 11, .3), None, .34 if (k > .5 and t < 8.3) else .9
run(pose, 2.9)
