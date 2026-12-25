"""spine_film.py: the long twig with hero spine, ending and glia for the scenes of the film. 1 unit = 100 nm, frame G.
   whole(st)          everything uncut (scenes fan and spine)
   branch(st)         scene branch: hero, ending and glia cut at x = -0.10 (neuron only above z = 5.6), the twig below whole; free tube of radius 2.7 round the x axis for |x| < 11.5 is empty (also of cytosol)
   branch_at(st, t)   call in at(): the near wall of the twig (plane y = path.wall(t)); needs the files film/spine/cut/y_*.npz
   Every function gives back a dict name -> object. Meshes: film/spine/mesh, cuts: film/spine/cut (cuts.py)."""
import os, glob, numpy as np, bpy, path
H = '/root/work/insideyou/film/spine'; M, C, I = f'{H}/mesh', f'{H}/cut', f'{H}/inst'; MOL = '/root/work/insideyou/spine/tmp/mol'
#            tone    scatter rough wet bump grain
LOOK = dict(neuron_membrane=('ivory', .80, .33, .65, .42, 12.), neuron_cytosol=('rose', .3, .5, .35, .6, 22.), axon_membrane=('grey', .70, .33, .65, .42, 12.), axon_cytosol=('grey', .3, .5, .35, .6, 22.), glia_membrane=('bone', .35, .33, .6, .45, 12.), glia_cytosol=('bone', .4, .5, .4, .6, 22.),
            er_membrane=('amber', .25, .40, .5, .22, 9.), er_lumen=('liver', .08, .5, .5, .8, 26.), mito_outer=('liver', .12, .38, .5, .3, 10.), mito_inner=('liver', .08, .42, .5, .3, 14.), mito_matrix=('liver', .06, .5, .4, .7, 26.), microtubules=('bone', .12, .45, .4, .25, 24.), psd=('liver', .03, .48, .45, .55, 70.), release_zone=('liver', .03, .48, .45, .55, 70.),
            vesicle=('bone', .10, .36, .5, .15, 30.), vesicle_lumen=('grey', .05, .6, .3, .1, 30.), eaat=('ivory', .05, .40, .5, .1, 60.), ampar=('amber', .012, .42, .45, .1, 60., .22), glud2=('grey', .007, .42, .45, .24, 110., .10), cav21=('rose', .008, .42, .45, .24, 110.), actin=('bone', .04, .45, .4, .1, 60.), aldolase=('grey', .02, .42, .5, .1, 60., .3), calbindin=('ivory', .02, .42, .5, .1, 60., .35))
SAME = dict(hero_membrane='neuron_membrane', rest_membrane='neuron_membrane', hero_cytosol='neuron_cytosol', rest_cytosol='neuron_cytosol', axon_far='axon_membrane', glia_far='glia_membrane', hero_er_membrane='er_membrane', rest_er_membrane='er_membrane', hero_er_lumen='er_lumen', rest_er_lumen='er_lumen', vesicle_cut='vesicle', vesicle_lumen_cut='vesicle_lumen')
MESH = dict(transporters='eaat', transporters_rest='eaat', ampa_receptors='ampar', bridges='glud2', calcium_channels='cav21', vesicles='vesicle', actin='actin', slab_a='aldolase', slab_b='calbindin', end_a='aldolase:end_large', end_b='calbindin', end_c='calbindin:end_small', dens_a='aldolase:dens_large', dens_b='calbindin:dens_small', dens_c='calbindin:dens_other', more_a='aldolase:end_teal', more_b='calbindin:end_small', wall_a='aldolase', wall_b='calbindin'); MATS = {}; COL = dict(end_large=(.060, .33, .56), end_small=(.16, .46, .64), end_teal=(.05, .44, .50), dens_large=(.62, .05, .29), dens_small=(.80, .09, .25), dens_other=(.56, .24, .56)); LOOK.update({k: ('liver', .02, .45, .45, .1, 60., .35) for k in ('dens_large', 'dens_small', 'dens_other')}); LOOK.update(end_teal=('grey', .02, .42, .5, .1, 60., .3), end_large=('grey', .02, .42, .5, .1, 60., .3), end_small=('grey', .02, .42, .5, .1, 60., .35))
OUT = ('rest_membrane', 'rest_cytosol', 'hero_membrane', 'hero_cytosol', 'axon_membrane', 'axon_cytosol', 'axon_far', 'glia_membrane', 'glia_cytosol', 'glia_far')
def mat(st, k):
    k = SAME.get(k, k)
    if k not in MATS: q = LOOK[k]; MATS[k] = st.tissue(k, q[0], COL.get(k, 'spine.' + k), *q[1:6], vary=q[6] if len(q) > 6 else 0)
    return MATS[k]
def soften(v, n, at=6.45, reach=1.3, wide=.42):
    """the skin of the twig has a crease round x = 6.45 (two fields of the model meet there): its shine is averaged across it, the shape stays"""
    r = np.hypot(v[:, 1], v[:, 2]); k = np.where((np.abs(v[:, 0] - at) < reach) & (r > 3.4) & (r < 6.3) & (v[:, 1] * n[:, 1] + v[:, 2] * n[:, 2] > .3 * r) & (np.abs(n[:, 1]) < .9995))[0]
    if len(k) < 50: return n
    P, N, G = v[k].astype('f4'), n[k].astype('f4'), {}; c = np.floor((P + 50) / (3 * wide)).astype(int); [G.setdefault(tuple(q), []).append(i) for i, q in enumerate(c)]; G = {q: np.array(i) for q, i in G.items()}; O = N.copy()
    for q, i in G.items():
        j = np.concatenate([G[a] for a in ((q[0] + x, q[1] + y, q[2] + z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1)) if a in G])
        for b in range(0, len(i), 2000): e = i[b:b + 2000]; w = np.exp(-((P[e][:, None] - P[j][None]) ** 2).sum(2) / (2 * wide ** 2)); O[e] = w @ N[j]
    O /= np.linalg.norm(O, axis=1)[:, None] + 1e-9; w = np.clip(1.6 * (1 - np.abs(P[:, 0] - at) / reach), 0, 1)[:, None]; w = w * w * (3 - 2 * w); O = N * (1 - w) + O * w; n = n.copy(); n[k] = O / (np.linalg.norm(O, axis=1)[:, None] + 1e-9); return n
def read(l): d = np.load(f'{M}/{l}.npz'); return d['v'], d['t'], soften(d['v'], d['n']) if l == 'rest_membrane' else d['n']
def add(st, l, r=None): v, t, n = r or read(l); return st.mesh('sp_' + l, v, t, mat(st, l), n)
def many(st, name, a, detail='fine'):
    k, _, skin = MESH[name].partition(':'); key = 'kind_' + (skin or k); src = bpy.data.objects.get(key)
    if src is None: d = np.load(f'{MOL}/{k}_{detail}.npz'); src = st.mesh(key, d['v'], d['t'], mat(st, skin or k), d['n']); src.hide_render = True
    return st.crowd('sp_' + name, a, src)
def groups(a, b):
    """the speckles of the cut cytosol: thinner in the ending, where most of the large ones and some small ones are blue, so that it reads as the blue cell"""
    e = lambda q: np.linalg.norm(q[:, :3] - (-.2, -.25, 9.76), axis=1) > 6.87; r = lambda q, k: np.mod(np.abs(q[:, 3] * 913.7 + q[:, 5] * 517.3) * 7.31 + k, 1.); ea, eb = e(a) & (a[:, 2] > 8), e(b) & (b[:, 2] > 8); ra, rb = r(a, .1), r(b, .4)
    return dict(slab_a=a[~ea & (ra < .85)], slab_b=b[~eb & (rb < .70)], end_a=a[ea & (ra < .75)], end_b=b[eb & (rb < .30)], end_c=b[eb & (rb > .30) & (rb < .50)])
def rest(a, b):
    """what groups() leaves out in the ending: it grows in while the camera comes close"""
    e = lambda q: np.linalg.norm(q[:, :3] - (-.2, -.25, 9.76), axis=1) > 6.87; r = lambda q, k: np.mod(np.abs(q[:, 3] * 913.7 + q[:, 5] * 517.3) * 7.31 + k, 1.); return dict(more_a=a[e(a) & (a[:, 2] > 8) & (r(a, .1) >= .75)], more_b=b[e(b) & (b[:, 2] > 8) & (r(b, .4) >= .50)])
GROUPS = ('slab_a', 'slab_b', 'end_a', 'end_b', 'end_c')
LAMPS = dict(key=(-1.35, 1.10, .62), rim=(1.55, .35, -1.0), rim2=(-1.2, -.5, -1.4))
def tame(st, t=None):
    """things that stand very near to a lamp do not burn out: their colour goes down as the light goes up. tame(st) once after building, tame(st, t) in at()"""
    if t is None:
        for m in bpy.data.materials:
            if not (m.name.startswith('near_') or m.name in ('axon_membrane', 'glia_membrane', 'neuron_membrane', 'eaat')) or m.get('tame'): continue
            m['tame'] = 1; n, l = m.node_tree.nodes, m.node_tree.links; p = next(x for x in n if x.type == 'BSDF_PRINCIPLED'); g = n.new('ShaderNodeNewGeometry'); last = None
            for k in LAMPS:
                c = n.new('ShaderNodeCombineXYZ'); c.name = 'lamp_' + k; [setattr(c.inputs[i], 'default_value', 1e6) for i in range(3)]; d = n.new('ShaderNodeVectorMath'); d.operation = 'DISTANCE'; l.new(g.outputs['Position'], d.inputs[0]); l.new(c.outputs[0], d.inputs[1]); q = n.new('ShaderNodeMath'); q.operation = 'DIVIDE'; q.name = 'reach_' + k; q.inputs[1].default_value = 1.; l.new(d.outputs['Value'], q.inputs[0]); w = n.new('ShaderNodeMath'); w.operation = 'POWER'; w.use_clamp = True; w.inputs[1].default_value = 3.0; l.new(q.outputs[0], w.inputs[0])
                if last is None: last = w.outputs[0]
                else: x = n.new('ShaderNodeMath'); x.operation = 'MULTIPLY'; l.new(last, x.inputs[0]); l.new(w.outputs[0], x.inputs[1]); last = x.outputs[0]
            v = n.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; l.new(p.inputs['Base Color'].links[0].from_socket, v.inputs[0]); l.new(last, v.inputs[3]); l.new(v.outputs[0], p.inputs['Base Color'])
            for k in ('Coat Weight', 'Specular IOR Level'): s = p.inputs[k]; x = n.new('ShaderNodeMath'); x.operation = 'MULTIPLY'; x.inputs[0].default_value = s.default_value; l.new(last, x.inputs[1]); l.new(x.outputs[0], s)
        return
    from mathutils import Vector
    q = path.camera(t); d = q['d']; size = d * st.lerp(d, [(1, .56), (75, .56), (1500, .62), (8000, .62)]); T = Vector(q['target']); R = (T - Vector(q['pos'])).to_track_quat('-Z', 'Y').to_matrix()
    for m in bpy.data.materials:
        if not m.get('tame'): continue
        for k, w in LAMPS.items():
            o = R @ Vector(w) * size; c = m.node_tree.nodes['lamp_' + k]; [setattr(c.inputs[i], 'default_value', (T + o)[i]) for i in range(3)]; m.node_tree.nodes['reach_' + k].inputs[1].default_value = o.length * (.85 if m.name.startswith('near_') else .62)
def inst(f): return np.load(f'{I}/{f}.npy')
def clean_near():
    """near.build puts the neuron's own coarse bumps on the left part of this twig; the long model has its own there"""
    for q in bpy.data.objects:
        if not q.name.startswith('bumps') or q.type != 'MESH' or 'turn' not in q.data.attributes or q.get('clean'): continue
        n = len(q.data.vertices); p = np.empty(n * 3, 'f4'); q.data.vertices.foreach_get('co', p); p = p.reshape(-1, 3); m = (np.abs(p[:, 0]) < 21.2) & (np.hypot(p[:, 1], p[:, 2]) < 9); q['clean'] = 1
        if m.any(): s = np.empty(n, 'f4'); q.data.attributes['size'].data.foreach_get('value', s); s[m] = 0; q.data.attributes['size'].data.foreach_set('value', s); p[m] = (0, 0, 0); q.data.vertices.foreach_set('co', p.ravel()); q.data.update()
def whole(st):
    clean_near(); o = {l: add(st, l) for l in OUT}
    for f in ('transporters', 'transporters_rest'): o[f] = many(st, f, inst(f), 'web')
    tame(st); return o
def plane(kind, value):
    """the file whose plane is nearest to the value"""
    f = sorted(glob.glob(f'{C}/{kind}_*[0-9].npz')); return min(f, key=lambda p: abs(int(os.path.basename(p)[2:-4]) - value * 1000))
def swap(st, o, D, layers):
    """takes the shapes of a cut file into the objects"""
    for l in layers:
        r = (D[l + '.v'], D[l + '.t'], D[l + '.n']) if l + '.v' in D else None
        if r and l == 'rest_membrane': r = (r[0], r[1], soften(r[0], r[2]))
        if r is None: 
            if l in o: o[l].hide_render = True
        elif l in o: st.fill(o[l].data, *r); o[l].hide_render = False
        else: o[l] = add(st, l, r)
HERO = ('hero_membrane', 'hero_cytosol', 'axon_membrane', 'axon_cytosol', 'glia_membrane', 'glia_cytosol', 'hero_er_membrane', 'hero_er_lumen', 'mito_outer', 'mito_inner', 'mito_matrix', 'psd', 'release_zone', 'vesicle_cut', 'vesicle_lumen_cut')
TWIG = ('rest_membrane', 'rest_cytosol', 'rest_er_membrane', 'rest_er_lumen', 'microtubules'); ONCE = ('transporters', 'ampa_receptors', 'bridges', 'calcium_channels', 'vesicles', 'actin'); _b = {}
def cut_hero(st, o, D):
    """hero, ending and glia behind the plane x = value of the file"""
    swap(st, o, D, HERO)
    for f in ONCE:
        a = inst(f)[D[f + '.k']]
        if f in o: st.place(o[f], a)
        else: o[f] = many(st, f, a)
    for f, a in {**groups(D['slab_a.i'], D['slab_b.i']), **{k[:-2]: D[k] for k in D.files if k.startswith('dens_')}}.items():
        if f in o: st.place(o[f], a)
        else: o[f] = many(st, f, a)
def branch(st):
    o = _b; o.clear(); D = np.load(plane('x', -.10)); cut_hero(st, o, D)
    for l in ('axon_far', 'glia_far'): o[l] = add(st, l)
    o['transporters_rest'] = many(st, 'transporters_rest', inst('transporters_rest')); branch_at(st, 14.1); return o
def branch_at(st, t):
    f = plane('y', path.wall(t))
    if _b.get('file') == f: return
    _b['file'] = f; D = np.load(f); w = int(os.path.basename(f)[2:-4]) / 1000; swap(st, _b, D, TWIG); a = inst('transporters_rest'); st.place(_b['transporters_rest'], a[a[:, 1] > w + .03])
    for f in ('wall_a', 'wall_b'):
        if f in _b: st.place(_b[f], D[f + '.i'])
        else: _b[f] = many(st, f, D[f + '.i'])
