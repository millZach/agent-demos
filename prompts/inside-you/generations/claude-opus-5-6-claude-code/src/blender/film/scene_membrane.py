"""The gap between two nerve cells as single molecules. 10.20 to 14.60 s. Everything is worked out in film/membrane (surf, receptor, place, crowd, flow); here it is drawn and moved."""
import os, json, numpy as np, bpy, path, look; from mathutils import Quaternion
D = '/root/work/insideyou/film/membrane/tmp'; M, SP = '/root/work/insideyou/membrane/tmp/mol', '/root/work/insideyou/spine/tmp'; Z = {}
KINDS = ['pc', 'pe', 'ps', 'sm', 'pip', 'gm1', 'cholesterol']; FRONT = -.150                 # lipids in front of this: fine shapes with tails
WARM = dict(pc=(.92, .28, .07), pe=(.80, .17, .05), sm=(1.0, .40, .13), ps=(.82, .14, .10), pip=(.68, .08, .20), gm1=(.97, .48, .17))     # heads of the spine side: its orange (SIMPLIFIED)
DIM = .85                                                                    # the ending throws no shadow (no_shade), so its colours are darker
COOL = dict(pc=(.075, .38, .60), pe=(.05, .26, .52), sm=(.12, .52, .64), ps=(.20, .28, .64), pip=(.40, .22, .62), gm1=(.17, .52, .64))
sm = lambda t, a, b: path.ease(t, a, b)
def npz(p): return np.load(p)
def qmul(a, b): ax, ay, az, aw = a.T; bx, by, bz, bw = b.T; return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], 1)
def qvec(r): a = np.linalg.norm(r, axis=1, keepdims=True); return np.c_[r * np.where(a > 1e-9, np.sin(a / 2) / np.maximum(a, 1e-9), .5), np.cos(a / 2)]
def turn(q, v): u = q[..., :3]; w = q[..., 3:]; c = np.cross(u, v); return v + 2 * (w * c + np.cross(u, c))
class Waves:
    """a slow, smooth stream inside the membrane that packs nothing together: sideways waves"""
    def __init__(s, seed, n=14, amp=.0050, long=(.18, .5), rate=(.5, 1.5)):
        r = np.random.default_rng(seed); k = r.normal(0, 1, (n, 3)); k /= np.linalg.norm(k, axis=1)[:, None]; a = np.cross(k, r.normal(0, 1, (n, 3))); a /= np.linalg.norm(a, axis=1)[:, None]; L = r.uniform(*long, n); s.k = k * (2 * np.pi / L)[:, None]; s.a = a * amp * (L / L.mean())[:, None] * np.sqrt(2 / n); s.w = r.uniform(*rate, n) * r.choice([-1, 1], n); s.f = r.uniform(0, 6.283, n)
    def __call__(s, P, t): return np.cos(P @ s.k.T + s.w * t + s.f) @ s.a
class Jitter:
    """every molecule trembles for itself: three slow and quick waves for each direction"""
    def __init__(s, n, seed, dims=3, rate=(2.5, 12)): r = np.random.default_rng(seed); s.w = r.uniform(*rate, (n, dims, 3)); s.f = r.uniform(0, 6.283, (n, dims, 3))
    def __call__(s, t): return np.sin(s.w * t + s.f).sum(2) / 1.9
def build(st):
    Z.clear(); S = bpy.context.scene; tis = lambda name, c, vary=.16, scatter=.005, rough=.36, wet=.6, bump=.22, grain=160.: st.tissue(name, 'ivory', c, scatter, rough, wet, bump, grain, vary)
    PAL = st.PAL
    # ---------- lipids ----------
    L = npz(f'{D}/lipids.npz'); pairs = npz(f'{D}/pairs.npz')
    tailm = [tis(f'tail_{i + 1}', f'membrane.tail_{i + 1}', .14) for i in range(5)]; chol = tis('cholesterol', 'membrane.cholesterol', .12); cholf = tis('cholesterolf', tuple(DIM * x for x in PAL['membrane.cholesterol']), .12); Z['tails'] = []; tailf = [tis(f'tailf_{i + 1}', (.58 - .025 * i, .37 - .02 * i, .08), .14) for i in range(5)]
    for j in range(30): d = npz(f'{M}/tail_{j % 5 + 1}_fine.npz'); o = st.mesh(f'{"tail" if j < 15 else "fn_tail"}{j}', d['v'], d['t'], (tailm if j < 15 else tailf)[j % 5]); Z['tails'].append((o, d['v'].astype(float)))
    Z['lip'] = []
    for name in ('on', 'oi', 'fn', 'fi'):
        warm = name[0] == 'o'; a, k, tl, N = L[name].astype(float), L[name + '_k'], L[name + '_t'], L[name + '_n'].astype(float); parts = []
        for i, kind in enumerate(KINDS):
            for front in (1, 0):
                m = (k == i) & ((a[:, 0] > FRONT) == bool(front))
                if not m.any(): continue
                if kind == 'cholesterol' and not front: continue                          # hidden under the heads
                f = kind if kind == 'cholesterol' else 'head_' + kind; key = f'{f}_{name[0]}_{front}'
                if key not in Z:
                    d = npz(f'{M}/{f}_{"fine" if front else "web"}.npz'); mk = 'm_' + f + name[0]; Z[mk] = Z.get(mk) or ((chol if warm else cholf) if kind == 'cholesterol' else tis(f + '_' + name[0], WARM[kind] if warm else tuple(DIM * x for x in COOL[kind]), .18)); Z[key] = st.mesh(key, d['v'], d['t'], Z[mk], None if front else d['n'])
                parts.append((st.crowd(f'{name}_{f}_{front}', a[m], Z[key]), np.where(m)[0]))
        for j in range(15):
            m = (tl == j) & (a[:, 0] > FRONT)
            if m.any(): parts.append((st.crowd(f'{name}_tail{j}', a[m], Z['tails'][j if warm else j + 15][0]), np.where(m)[0]))
        n = len(a); e = np.cross(N, [1., 0, .02]); e /= np.linalg.norm(e, axis=1)[:, None]; Z['lip'].append(dict(pairs=pairs[name].T, low=.0042 * (k == 6), edge=np.clip((path.RECEPTOR[0] - .001 - a[:, 0]) / .05, 0, 1), a=a, N=N, e=e, g=np.cross(N, e), parts=parts, wave=Waves(3 if warm else 4), jit=Jitter(n, 7 + n % 5, 6), calm=L[name + '_c'] if name + '_c' in L else np.ones(n)))
    c = npz(f'{D}/core.npz')
    for name, col in (('on', (.80, .30, .06)), ('fn', (.55, .30, .09))): st.mesh('core_' + name, c[name + '_v'], c[name + '_t'], tis('core_' + name, col, 0, bump=.4, grain=220.))
    seen = lambda v, t: t[((v[t].mean(1) > (-3.2, -4.6, 11.8)) & (v[t].mean(1) < (9, 6.0, 19.5))).all(1)]
    def part(name, v, t, n, mat): t = seen(v, t); u, i = np.unique(t, return_inverse=True); return st.mesh(name, v[u], i.reshape(-1, 3), mat, n[u]) if len(t) else None
    big = lambda name, sc=.3, rough=.33, wet=.65, bump=.42, grain=12.: st.tissue(name, 'ivory', 'spine.' + name, sc, rough, wet, bump, grain)
    for l, sc in (('neuron_membrane', .8), ('axon_membrane', .7)): part(l, c[l + '_v'], c[l + '_t'], c[l + '_n'], big(l, sc))
    r = npz(f'{D}/rest.npz')
    part('neuron_cytosol', r['neuron_cytosol_v'], r['neuron_cytosol_t'], r['neuron_cytosol_n'], tis('neuron_cytosol', (.30, .125, .020), .1, rough=.5, wet=.2, bump=.6, grain=22.))      # dark gold: only the shade between the proteins of the cytosol
    part('axon_cytosol', r['axon_cytosol_v'], r['axon_cytosol_t'], r['axon_cytosol_n'], big('axon_cytosol', .3, .5, .35, .6, 22))
    for l, sc in (('glia_membrane', .35), ('glia_cytosol', .4), ('er_membrane', .25), ('er_lumen', .08)): d = npz(f'{SP}/cut/{l}.npz'); part(l, d['v'], d['t'], d['n'], big(l, sc))
    for l, mat in (('vesicle_cut', 'vesicle'), ('vesicle_lumen_cut', 'vesicle_lumen')): d = npz(f'{SP}/cut/{l}.npz'); g = d['t'][np.linalg.norm(d['v'][d['t']].mean(1) - (-.129, -1.30, 16.903), axis=1) > .24]; part(l, d['v'], g, d['n'], big(mat, .1, .36, .5, .15, 30))      # without the one that has fused
    # ---------- proteins ----------
    pro = npz(f'{D}/proteins.npz'); prot = lambda name, col, vary=0, **k: tis(name, col, vary, **{**dict(scatter=.004, rough=.42, wet=.45, bump=.24, grain=110.), **k}); gold = prot('ampar', 'spine.ampar', .06); Z['stand'] = []
    for key, src, mat in (('ampar', f'{M}/ampar_closed_fine', gold), ('glud2', f'{SP}/mol/glud2_fine', prot('glud2', (.54, .74, .42), .1)), ('cav21', f'{M}/cav21_web', prot('cav21', 'spine.cav21'))):
        d = npz(src + '.npz'); a = pro[key].astype(float); Z['stand'].append((st.crowd('p_' + key, a, st.mesh('src_' + key, d['v'], d['t'], mat)), a, Jitter(len(a), 31, 3, (1.2, 4.5))))
    h = pro['hero'][0]; d = npz(f'{D}/receptor.npz'); v = d['v'].astype(float); mats = [prot('hero_a', (1.0, .45, .07)), prot('hero_b', (1.0, .62, .16)), prot('hero_c', (.80, .30, .10)), prot('hero_cut', (1.0, .70, .31), bump=.35)]; o = st.mesh('hero', v * .001, d['t'], mats, None, np.where(d['cap'], 3, d['m'])); o.rotation_mode = 'QUATERNION'; Z['hero'] = dict(o=o, v=v, d=d['d'].astype(float), at=h[:3], q=h[3:7], cap=np.abs(v[:, 0]) < 2e-3); xo, xc = d['xo'].astype(float), d['xc'].astype(float)
    # ---------- crowd ----------
    col = dict(s_large=((.93, .15, .46), (.98, .27, .12)), s_camkii=((.97, .42, .66),) * 2, s_small=((.96, .24, .42), (1.0, .38, .15)), s_rod=((.78, .46, .78), (.90, .58, .68)), e_large=((.07, .31, .54), (.05, .42, .48)), e_small=((.20, .44, .64), (.90, .58, .18)), e_rod=((.3, .4, .7),) * 2)
    Z['col'] = col; Z['mat'] = {f'{k}_{z}': prot(f'c_{k}_{z}', c_[z], .2) for k, c_ in col.items() for z in (0, 1)}; q = npz(f'{D}/crowd.npz'); srcs = dict(large=f'{M}/cytosol_large_fine', small=f'{M}/cytosol_small_fine', camkii=f'{SP}/mol/camkii_fine', rod=f'{M}/spectrin_fine')
    for k in q.files:
        a = q[k].astype(float)
        if len(a): d = npz(srcs[k.split('_')[1]] + '.npz'); Z['stand'].append((st.crowd('c_' + k, a, st.mesh('src_' + k, d['v'], d['t'], Z['mat'][k])), a, Jitter(len(a), 77 + len(a), 3, (1.0, 4.0))))
    Z['cut'] = []
    for n, side, k, z, *at_ in json.load(open(f'{D}/cut.json')):
        d = npz(f'{D}/cut/{n}.npz'); mat = Z['mat'][f'{side}_{k}_{z}'] if side != 'm' else (gold if k == 'ampar_cut' else bpy.data.materials['cav21']); o = st.mesh(f'cut{n}', d['v'], d['t'], mat); o.location = at_; o['ending'] = int(side != 's'); Z['cut'].append((o, np.array(at_), .35 if side == 'm' else 1.0))
    Z['cutj'] = Jitter(len(Z['cut']), 5, 3, (1.0, 4.0))
    for f, m, mc in (('slab_a', 'aldolase', None), ('slab_b', 'calbindin', None), ('actin', 'actin', None), ('vesicles', 'vesicle', None)):
        a = np.load(f'{SP}/{"inst" if f[0] == "s" else "cut"}/{f}.npy').astype(float); a = a[(a[:, 2] > 12) & (np.abs(a[:, 1]) < 5) & (a[:, 0] > -1.6)]; e = json.load(open(f'{D}/slab.json')) if f[0] in 'sa' and os.path.exists(f'{D}/slab.json') else None
        if e: a = a[np.isin(np.arange(len(a)), e[f])]
        d = npz(f'{SP}/mol/{m}_fine.npz'); st.crowd('b_' + f, a, st.mesh('src_b_' + f, d['v'], d['t'], bpy.data.materials.get(m) or prot(m, 'spine.' + m, .2, grain=60.), d['n']))
    # ---------- small things ----------
    w = npz(f'{D}/flow.npz'); g = npz(f'{D}/messenger.npz'); mm = tis('messenger', (.97, .82, .32), .08, .006, .3, .7, .1, 200.); im = tis('ion', (.26, .66, .95), .08, .004, .25, .8, .05, 200.); ball(st, 'ion_src', .0032, im); src = st.mesh('messenger_src', g['v'], g['t'], mm)
    K = w['kind']; X = w['free'].astype(float); r = np.random.default_rng(4); n = len(K); ax = r.normal(0, 1, (n + 2, 3)); ax /= np.linalg.norm(ax, axis=1)[:, None]; rq = r.normal(0, 1, (n + 2, 4)); rq /= np.linalg.norm(rq, axis=1)[:, None]
    f = dict(X=X, K=K, t0=float(w['t0']), rate=float(w['rate']), ax=ax, q0=rq, stay=(r.random(n) < .5) * 1., gone=r.uniform(10.25, 10.85, n), sp=r.uniform(1.0, 4.0, n + 2) * r.choice([-1, 1], n + 2)); Z['free'] = f; nm = int((K == 0).sum()); f['mess'] = st.crowd('messenger', np.c_[X[0][K == 0], rq[:nm], np.ones(nm)], src); f['ions'] = st.crowd('ions', np.c_[X[0][K == 1], np.tile([0, 0, 0, 1.], (n - nm, 1)), np.ones(n - nm)], bpy.data.objects['ion_src'])
    near = lambda p: np.argsort(np.linalg.norm(xc - p, axis=1))[:40]; Z['bind'] = dict(way=w['way_bind'].astype(float), site=w['bind'].astype(float), shift=np.array([(xo - xc)[near(p)].mean(0) for p in w['bind']]), t=(11.12, 11.30), q0=rq[-2:], o=st.crowd('bound', np.c_[w['bind'], rq[-2:], np.ones(2)], src))
    W = w['way_ion'].astype(float); gate = w['gate']; r = np.random.default_rng(12); T, t = [], path.GATE + .40
    while t < 15.0: T.append(t); t += .072 + min(r.exponential(.075), .30)
    T = np.array(T); i = np.arange(len(T)) % len(W); seg = np.r_[[np.r_[0, np.cumsum(np.linalg.norm(np.diff(W[j], axis=0), axis=1))] for j in range(len(W))]]; Z['ion'] = dict(W=W[i], room=w['room'].astype(float)[i], s=seg[i], g=np.array([seg[j][gate[j]] for j in i]), T=T, v=r.uniform(.85, 1.2, len(T)), j=Jitter(len(T), 9, 3, (3, 11)), ball=ico(bpy.data.objects['ion_src']), o=None); b = Z['ion']['ball']; nT = len(T); Z['ion']['o'] = st.mesh('passing', np.tile(b[0], (nT, 1)), (b[1][None] + np.arange(nT)[:, None, None] * len(b[0])).reshape(-1, 3), im); Z['ion']['o'].data.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT'); no_shade(); tame()
    if os.environ.get('CROP'): R = S.render; R.use_border = R.use_crop_to_border = True; R.border_min_x, R.border_max_x, R.border_min_y, R.border_max_y = (float(x) for x in os.environ['CROP'].split())
def no_shade():
    """from 12.9 s the key lamp stands inside the ending; without its shadow the spine stays lit as before"""
    for o in bpy.data.objects:
        if o.name.startswith(('fn_', 'fi_', 'core_fn', 'axon_', 'c_e_', 'src_e_', 'p_cav21', 'src_cav21', 'b_vesicles', 'src_b_vesicles', 'vesicle')) or o.get('ending') or (o.name.startswith(('head_', 'cholesterol_')) and '_f_' in o.name): o.visible_shadow = False
RIM2, FILL = look.DETAIL['rim2'], look.DETAIL['fill']
LAMPS = dict(key=(-1.35, 1.10, .62), rim=(1.55, .35, -1.0), rim2=(-1.2, -.5, -1.4))      # as in look.DETAIL
def tame(t=None):
    """what stands close to a lamp does not burn out: its colour goes down as the light goes up (idea of the spine scene). Once after building, then for every picture"""
    if t is None:
        Z['tame'] = []; Z['glia'] = []; Z['deep'] = []; last_col = dict(large=(.96, .085, .45), small=(1., .13, .40), camkii=(1., .20, .58), rod=(.84, .36, .84))
        for m in bpy.data.materials:
            if not (m.name.endswith(('_f', 'f')) and m.name.startswith(('head_', 'chol')) or m.name.startswith(('tailf', 'core_fn', 'c_e_', 'c_s_', 'vesicle')) or m.name in ('axon_membrane', 'neuron_membrane', 'glia_membrane', 'glia_cytosol', 'axon_cytosol', 'neuron_cytosol', 'er_membrane', 'er_lumen', 'cav21')): continue
            n, l = m.node_tree.nodes, m.node_tree.links; p = next(x for x in n if x.type == 'BSDF_PRINCIPLED'); g = n.new('ShaderNodeNewGeometry'); last = None; hold = []
            for k in LAMPS:
                d = n.new('ShaderNodeVectorMath'); d.operation = 'DISTANCE'; l.new(g.outputs['Position'], d.inputs[0]); q = n.new('ShaderNodeMath'); q.operation = 'DIVIDE'; l.new(d.outputs['Value'], q.inputs[0]); w = n.new('ShaderNodeMath'); w.operation = 'POWER'; w.use_clamp = True; w.inputs[1].default_value = 2.4; l.new(q.outputs[0], w.inputs[0]); hold.append((k, d.inputs[1], q.inputs[1]))
                if last is None: last = w.outputs[0]
                else: x = n.new('ShaderNodeMath'); x.operation = 'MULTIPLY'; l.new(last, x.inputs[0]); l.new(w.outputs[0], x.inputs[1]); last = x.outputs[0]
            deep = .035 if m.name.startswith(('tailf', 'chol', 'core_fn')) else .13 if m.name.startswith('c_e_') else 0
            if deep: sx, mr, x = n.new('ShaderNodeSeparateXYZ'), n.new('ShaderNodeMapRange'), n.new('ShaderNodeMath'); x.operation = 'MULTIPLY'; mr.interpolation_type = 'SMOOTHSTEP'; mr.inputs['From Min'].default_value = path.RECEPTOR[0] - deep; mr.inputs['From Max'].default_value = path.RECEPTOR[0] - .004; mr.inputs['To Min'].default_value = .12; mr.inputs['To Max'].default_value = .85; l.new(g.outputs['Position'], sx.inputs[0]); l.new(sx.outputs[0], mr.inputs['Value']); l.new(mr.outputs[0], x.inputs[0]); l.new(last, x.inputs[1]); last = x.outputs[0]      # deeper behind the cut it is darker, in place of the missing shadow
            if m.name.startswith('glia'): x = n.new('ShaderNodeMath'); x.operation = 'MULTIPLY'; l.new(last, x.inputs[0]); Z['glia'].append(x.inputs[1]); last = x.outputs[0]
            v = n.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; c = p.inputs['Base Color'].links[0].from_socket
            if m.name.startswith('c_s_'): _, _, kind, z = m.name.split('_'); y = n.new('ShaderNodeVectorMath'); y.operation = 'MULTIPLY'; l.new(c, y.inputs[0]); Z['deep'].append((y.inputs[1], np.array(last_col[kind]) / Z['col']['s_' + kind][int(z)])); c = y.outputs[0]      # seen from afar it takes the full magenta of the neighbour scenes
            l.new(c, v.inputs[0]); l.new(last, v.inputs[3]); l.new(v.outputs[0], p.inputs['Base Color'])
            for k in ('Coat Weight', 'Specular IOR Level'): s = p.inputs[k]; x = n.new('ShaderNodeMath'); x.operation = 'MULTIPLY'; x.inputs[0].default_value = s.default_value; l.new(last, x.inputs[1]); l.new(x.outputs[0], s)
            Z['tame'].append((hold, dict(rim=1.15) if m.name.startswith('c_s_') else {}))
        return
    from mathutils import Vector; q = path.camera(t); T = Vector(q['target']); R = (T - Vector(q['pos'])).to_track_quat('-Z', 'Y').to_matrix(); size = q['d'] * .56
    look.DETAIL['rim2'] = (RIM2[0], RIM2[1], RIM2[2] * (.08 + .92 * sm(t, 10.7, 12.0)), RIM2[3])      # as in the spine scene while the two dissolve: this lamp stands in the picture there
    look.DETAIL['fill'] = (FILL[0], FILL[1], FILL[2] * (1 + 2.0 * sm(t, 13.0, 13.8) * (1 - sm(t, 14.0, 14.6))), FILL[3])      # the camera slides from the bright skin to the shaded inside: the soft lamp helps for that time
    for x, c in Z['deep']: x.default_value = 1 + (c - 1) * sm(t, 13.0, 14.3)
    for x in Z['glia']: x.default_value = .2 + .8 * sm(t, 12.0, 13.4)
    for h, far in Z['tame']:
        for k, where, reach in h: o = R @ Vector(LAMPS[k]) * size; where.default_value = T + o; reach.default_value = o.length * (.75 + (far.get(k, .75) - .75) * sm(t, 13.5, 14.3))
def ico(o): q = o.data; v = np.empty(len(q.vertices) * 3, 'f4'); q.vertices.foreach_get('co', v); f = np.empty(len(q.polygons) * 3, 'i4'); q.polygons.foreach_get('vertices', f); return v.reshape(-1, 3).astype(float), f.reshape(-1, 3)
def ball(st, name, r, mat):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=(0, 0, 0)); o = bpy.context.object; o.name = name; o.data.materials.append(mat); o.data.polygons.foreach_set('use_smooth', np.ones(len(o.data.polygons), bool)); o.hide_render = True; return o
_x = np.linspace(-6, 6, 4801); _v = 42 + 200 / (1 + (_x / .17) ** 2) ** 1.25; _s = np.r_[0, np.cumsum((_v[1:] + _v[:-1]) / 2 * np.diff(_x))]; HURRY = (_x, _s - np.interp(0, _x, _s))       # way of an ion (Angstrom) against the time from the gate: slow, quick through the channel, slow
def shells(t): return sm(t, 11.30, 11.78)                                    # the binding shells close round the messenger
def opened(t): return sm(t, path.GATE - .04, path.GATE + .42)                 # the gate in the membrane
def shape(v, t):
    """share of the way from closed to open for each height, and the slow swaying of the outer parts (Angstrom, frame of the receptor)"""
    z = v[:, 2]; k = np.clip((z - 34) / 18, 0, 1); k = k * k * (3 - 2 * k); u = opened(t) * (1 - k) + shells(t) * k; u = u + .035 * np.sin(5.1 * t + z * .06) * np.sin(2.3 * t) * u
    b = np.clip((z - 34) / 110, 0, 1.2) ** 1.4; ph = np.where(v[:, 1] > 0, 0, 1.7); s = np.stack([1.6 * np.sin(1.9 * t + ph) * b, 3.4 * (np.sin(1.35 * t) + .5 * np.sin(3.1 * t + ph)) * b, 1.0 * np.sin(2.7 * t + ph) * b], 1); return u, s
def hero_place(): h = Z['hero']; return h['at'], h['q']
def bound_at(t):
    """places of the two messengers in the receptor, moving with the shells (Angstrom), and how wide their pockets are"""
    b = Z['bind']; u, s = shape(b['site'], t); return b['site'] + b['shift'] * u[:, None] + s, np.array([10.5 - 3.7 * sm(t, 11.30, 11.78)] * 2)
def out_of(p, t):
    """frame of the receptor (Angstrom) -> film frame, with its sway"""
    q, o = hero_turn(t); return turn(np.tile(q, (len(p), 1)), p * .001) + o
def hero_turn(t):
    h = Z['hero']; a = .016 * np.sin(1.25 * t + .6) + .007 * np.sin(3.3 * t); q = qmul(np.array([[np.sin(a / 2), 0, 0, np.cos(a / 2)]]), h['q'][None])[0]; return q, h['at'] + np.array([0, .0011 * np.sin(1.1 * t), .0007 * np.sin(1.9 * t + 1)])
def at(st, t):
    bpy.context.scene.camera.rotation_mode = 'XYZ'; tame(t)      # else stage.light() places the lamps by the camera of the picture before (found by the branch scene)
    # tails bend, each of the fifteen kinds for itself, the two legs apart
    for j, (o, v) in enumerate(Z['tails']):
        s = np.clip(-(v[:, 2] + .004) / .017, 0, 1.2) ** 1.4; leg = np.where(v[:, 0] > 0, 1.9, 0) + (j % 15) * 2.4 + j // 15; w = 3.1 + (j * .77) % 2.6; q = v.copy(); q[:, 0] += s * .0011 * np.sin(w * t + leg + 1.6 * s); q[:, 1] += s * .0013 * np.sin((w * .83 + .7) * t + 1.3 * leg - 1.4 * s); q[:, 2] += s * .0005 * np.sin(w * 1.4 * t + leg); o.data.vertices.foreach_set('co', q.astype('f4').ravel()); o.data.update()
    for l in Z['lip']:
        a, N, e, g = l['a'], l['N'], l['e'], l['g']; J = l['jit'](t); u = l['wave'](a[:, :3], t); u -= (u * N).sum(1)[:, None] * N; u *= l['calm'][:, None]; u[:, 0] *= l['edge']
        P = a[:, :3] + u + (e * J[:, :1] + g * J[:, 1:2]) * .00055 + N * J[:, 2:3] * .0004; i, j = l['pairs']; n = len(P); low = N * l['low'][:, None]; P = P + low
        for _ in range(3): w = P[i] - P[j]; r = np.sqrt((w * w).sum(1)); w *= (np.clip(.0060 - r, 0, .006) * .5 / np.maximum(r, 1e-5))[:, None]; P = P + np.stack([np.bincount(i, w[:, k], n) - np.bincount(j, w[:, k], n) for k in range(3)], 1)       # neighbours keep their distance
        P = P - low; P[:, 0] = np.minimum(P[:, 0], path.RECEPTOR[0] - .0004); R = (e * J[:, 3:4] + g * J[:, 4:5]) * .075 + N * J[:, 5:6] * .25; Q = qmul(qvec(R), a[:, 3:7]); A = np.c_[P, Q, a[:, 7]]
        for o, i in l['parts']: st.place(o, A[i])
    for o, a, j in Z['stand']: J = j(t); b = a.copy(); b[:, :3] += J * .0011; b[:, 3:7] = qmul(qvec(J[:, [1, 2, 0]] * .022), a[:, 3:7]); st.place(o, b)
    J = Z['cutj'](t)
    for (o, c, k), (x, y, z) in zip(Z['cut'], J): o.location = (c[0], c[1] + .0015 * k * x, c[2] + .0012 * k * y); o.rotation_euler = (.03 * k * z, 0, 0)       # only inside the cut plane, so the cut faces stay true
    h = Z['hero']; u, s = shape(h['v'], t); s[h['cap'], 0] = 0; q, o = hero_turn(t); h['o'].location = o; h['o'].rotation_quaternion = (q[3], *q[:3]); v = h['v'] + (1 - u)[:, None] * h['d'] + s
    for c, R in zip(*bound_at(t)): w = v - c; l = np.linalg.norm(w, axis=1); m = l < R * 1.5; k = np.clip(1 - l[m] / (R * 1.5), 0, 1); v[m] += w[m] / np.maximum(l[m], .5)[:, None] * (R * 1.5 * k ** 1.6 * .67 / .62)[:, None] * .75      # an open pocket, that closes round the messenger
    h['o'].data.vertices.foreach_set('co', (v * .001).astype('f4').ravel()); h['o'].data.update()
    # free messenger and ions
    f = Z['free']; i = (t - f['t0']) * f['rate']; k = int(np.clip(i, 0, len(f['X']) - 2)); w = i - k; X = f['X'][k] * (1 - w) + f['X'][k + 1] * w; Q = qmul(qvec(f['ax'] * (f['sp'] * t)[:, None]), f['q0']); m = f['K'] == 0; n = m.sum(); st.place(f['mess'], np.c_[X[m], Q[:-2][m], f['stay'][m] + (1 - f['stay'][m]) * (1 - np.array([sm(t, a, a + .55) for a in f['gone'][m]]))]); st.place(f['ions'], np.c_[X[~m], np.tile([0, 0, 0, 1.], ((~m).sum(), 1)), np.ones((~m).sum())])
    # the two that bind
    b = Z['bind']; P = []; B = []
    for j in range(2):
        way = b['way'][j]; T = b['t'][j]; a = np.clip(1 - (T - t) / 1.6, 0, 1); a = a * a * (3 - 2 * a); x = a * (len(way) - 1); k = min(int(x), len(way) - 2); p = way[k] + (way[k + 1] - way[k]) * (x - k); free = 1 - sm(t, T - .5, T); p = p + free * 4 * np.array([np.sin(7 * t + j), np.sin(9.1 * t + 2 * j), np.sin(8 * t + 1)]); P.append(p + (bound_at(t)[0][j] - b['site'][j]) * sm(t, T - .5, T)); B.append(f['sp'][-2 + j] * (t - T) * free if t < T else 0)
    q = qmul(qvec(f['ax'][-2:] * np.array(B)[:, None]), b['q0']); st.place(b['o'], np.c_[out_of(np.array(P), t), q, np.ones(2)])
    # ions through the channel, one after another
    c = Z['ion']; P = ions(t); V = (ions(t + 1 / 96) - ions(t - 1 / 96)) * 48; b = c['ball'][0]; q = c['o'].data; q.vertices.foreach_set('co', (P[:, None] + b[None]).astype('f4').ravel()); q.attributes['velocity'].data.foreach_set('vector', np.repeat(V, len(b), 0).astype('f4').ravel()); q.update()
def ions(t):
    """places of the ions that go through the channel, film frame"""
    c = Z['ion']; dt = (t - c['T']) * c['v']; s = c['g'] + np.interp(dt, HURRY[0], HURRY[1]); end = c['s'][:, -1]; s = np.where(s > end - 25, end - 25 * np.exp(-(s - end + 25) / 25), s); s = np.where(s < 25, 25 * np.exp((s - 25) / 25), s); p = np.zeros((len(dt), 3)); room = np.zeros(len(dt))
    for i in range(len(dt)): x = c['s'][i]; p[i] = [np.interp(s[i], x, c['W'][i][:, k]) for k in range(3)]; room[i] = np.interp(s[i], x, c['room'][i])
    far = np.clip((np.linalg.norm(p - (0, 0, 10), axis=1) - 45) / 30, 0, 1); p = p + c['j'](t) * (far * np.clip(room * .8, 0, 9.0))[:, None] * (.5, 1, 1); return out_of(p, t)
