"""Scene "spine", 4.20 to 10.70 s. Bump and ending whole; the plane x = path.section(t) opens them; the camera flies to the gap; a docked vesicle fuses at 8.75 and the messenger spreads.
   Shapes: film/spine (model.py, build_long.py, cuts.py, fusion.py). Everything here is a function of the time. whole(st) is also used by scene "fan"."""
import os, glob, numpy as np, bpy, path, near, spine_film as sf, look; from mathutils import Quaternion
whole = sf.whole; F = f'{sf.H}/fuse'; Z = {}; PX = -.10; TC = 6.55                       # TC: the section stands still from here on
MD, MM = '/root/work/insideyou/film/membrane/tmp', '/root/work/insideyou/membrane/tmp/mol'
ease = path.ease; LAMPS_ = dict(look.DETAIL)
def section(t): return 3.40 - 3.50 * float(ease(t, 5.35, 6.55))                           # as path.section, but it starts where the ending begins (path.section starts at 9 and opens nothing before 5.95 s); same end
def smooth(u): u = np.clip(u, 0, 1); return u * u * (3 - 2 * u)
# ---------- the tissue breathes ----------
def drift(P, t):
    """slow movement of the whole tissue, 10 to 20 nm, and close to the gap a much smaller one; only along the cut plane, so that the section stays flat"""
    P = np.asarray(P, float); u = np.zeros((len(P), 2)); a = float(ease(t, 4.2, 5.2) * (1 - ease(t, 6.3, 7.3))); x, y, z = P.T
    if a > 1e-4:
        w = a * (1 - smooth((np.abs(x) - 11) / 8)) * (1 - smooth((np.abs(y) - 14) / 14)) * smooth((z + 7) / 9)
        u[:, 0] += w * (.11 * np.sin(1.7 * t + .30 * z + .16 * x) + .06 * np.sin(2.9 * t - .42 * z + .31 * y + 1)); u[:, 1] += w * (.07 * np.sin(1.3 * t + .33 * y + .2 * x + 2) + .04 * np.sin(2.5 * t - .5 * y + .3 * z))
    b = float(ease(t, 6.4, 7.6) * (1 - ease(t, 9.9, 10.3)))
    if b > 1e-4:
        w = b * np.exp(-((y + 1.25) ** 2 / 2.6 + (z - 16.7) ** 2 / 2.0)); u[:, 1] += w * (.0060 * np.sin(2.1 * t + 3.4 * y + 1.1 * x) + .0035 * np.sin(3.7 * t - 6.1 * y + 2. * x + 1)); u[:, 0] += w * .0035 * np.sin(1.7 * t + 3. * z + 1.4 * x)
    return np.c_[np.zeros(len(P)), u]
def still(t): return float(ease(t, 4.2, 5.2) * (1 - ease(t, 6.3, 7.3))) < 1e-4
class Jitter:
    """every molecule trembles for itself"""
    def __init__(s, n, seed, rate=(2., 9.)): r = np.random.default_rng(seed); s.w = r.uniform(*rate, (n, 3, 3)); s.f = r.uniform(0, 6.283, (n, 3, 3))
    def __call__(s, t): return np.sin(s.w * t + s.f).sum(2) / 1.9
# ---------- look of cut membranes ----------
TAILS = dict(neuron_membrane=(.60, .43, .065), axon_membrane=(.96, .40, .085))            # as the oily tails of the next scene
def membrane(st, k, second=None):
    """the approved tissue; on cut faces (depth 0..1) heads, tails, heads, coming up as the camera gets near; close by the skin shows single heads"""
    m = sf.mat(st, k)
    if m.get('leaf'): return m
    m['leaf'] = 1; n, l = m.node_tree.nodes, m.node_tree.links; p = next(x for x in n if x.type == 'BSDF_PRINCIPLED'); base = p.inputs['Base Color'].links[0].from_socket; guard = base.node.inputs[3].links[0].from_socket if m.get('tame') and base.node.type == 'VECT_MATH' else 1.      # how much the lamps near by take away (sf.tame)
    def M(op, a, b=None, c=None, clamp=False):
        x = n.new('ShaderNodeMath'); x.operation = op; x.use_clamp = clamp
        for s, w in zip(x.inputs, (a, b, c)):
            if w is None: continue
            if isinstance(w, (int, float)): s.default_value = w
            else: l.new(w, s)
        return x.outputs[0]
    def val(name): x = n.new('ShaderNodeValue'); x.name = name; x.outputs[0].default_value = 0; return x.outputs[0]
    def mix(f, a, b):
        x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; l.new(f, x.inputs[0])
        for s, w in ((x.inputs[6], a), (x.inputs[7], b)):
            if isinstance(w, tuple): s.default_value = (*w, 1)
            else: l.new(w, s)
        return x.outputs[2]
    at = lambda name: (lambda x: (setattr(x, 'attribute_name', name), x.outputs['Fac'])[1])(n.new('ShaderNodeAttribute')); d, way, gold = at('depth'), at('way'), at('gold'); near_, close = val('near'), val('close')
    cut = M('GREATER_THAN', d, -.02); on = M('MULTIPLY', cut, near_); fr = M('FRACT', M('MULTIPLY', way, 1 / .0078)); u = M('MULTIPLY_ADD', fr, 2., -1.); far = M('ABSOLUTE', M('SUBTRACT', d, .5)); v = M('MULTIPLY', M('SUBTRACT', far, .425), 1 / .078); r2 = M('ADD', M('MULTIPLY', u, u), M('MULTIPLY', v, v)); bead = M('SQRT', M('SUBTRACT', 1., r2, clamp=True))
    if second:
        wn = n.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '1D'; l.new(M('ADD', M('FLOOR', M('MULTIPLY', way, 1 / .0078)), M('MULTIPLY', M('GREATER_THAN', d, .5), 517.)), wn.inputs['W']); tc_ = next(x for x in n if x.type == 'TEX_COORD'); vc = n.new('ShaderNodeTexVoronoi'); vc.inputs['Scale'].default_value = 128; l.new(tc_.outputs['Object'], vc.inputs['Vector']); sp = n.new('ShaderNodeSeparateColor'); l.new(vc.outputs['Color'], sp.inputs[0]); rnd = n.new('ShaderNodeMix'); l.new(cut, rnd.inputs[0]); l.new(sp.outputs[0], rnd.inputs[2]); l.new(wn.outputs['Value'], rnd.inputs[3]); base = mix(M('LESS_THAN', rnd.outputs[0], gold), base, tuple(st.PAL[second]))
    TAIL = TAILS.get(k, (.90, .50, .13))
    head = M('SMOOTH_MIN', 1., M('MULTIPLY', M('SUBTRACT', far, .33, clamp=True), 22.), .1); head = M('MINIMUM', M('MAXIMUM', head, 0.), 1.); bend = n.new('ShaderNodeTexNoise'); bend.noise_dimensions = '2D'; bend.inputs['Scale'].default_value = 1.; cv = n.new('ShaderNodeCombineXYZ'); l.new(M('MULTIPLY', way, 95.), cv.inputs[0]); l.new(M('MULTIPLY', d, 2.6), cv.inputs[1]); l.new(cv.outputs[0], bend.inputs['Vector']); way2 = M('ADD', way, M('MULTIPLY', M('SUBTRACT', bend.outputs[0], .5), .0170)); rod = M('ABSOLUTE', M('SINE', M('MULTIPLY', way2, 3.14159 / .0039))); rod = M('POWER', rod, .7); lid = n.new('ShaderNodeTexWhiteNoise'); lid.noise_dimensions = '1D'; l.new(M('ADD', M('FLOOR', M('MULTIPLY', way2, 1 / .0078)), M('MULTIPLY', M('GREATER_THAN', d, .5), 517.)), lid.inputs['W']); one = n.new('ShaderNodeTexWhiteNoise'); one.noise_dimensions = '1D'; l.new(M('ADD', M('FLOOR', M('MULTIPLY', way2, 1 / .0039)), M('MULTIPLY', M('GREATER_THAN', M('ADD', d, M('MULTIPLY', M('SUBTRACT', lid.outputs['Value'], .5), .20)), .5), 517.)), one.inputs['W']); pale = M('MULTIPLY', M('LESS_THAN', one.outputs['Value'], .20), M('MULTIPLY_ADD', M('FRACT', M('MULTIPLY', one.outputs['Value'], 31.7)), .5, .25)); tint = M('MULTIPLY_ADD', M('FRACT', M('MULTIPLY', one.outputs['Value'], 17.3)), .45, .72); streak = M('MULTIPLY', M('MULTIPLY_ADD', rod, .95, .12), tint); seam = M('SUBTRACT', 1., M('MULTIPLY', M('SUBTRACT', 1., M('MULTIPLY', far, 22.), clamp=True), .30))
    def bright(c, f): x = n.new('ShaderNodeVectorMath'); x.operation = 'SCALE'; (l.new(c, x.inputs[0]) if not isinstance(c, tuple) else setattr(x.inputs[0], 'default_value', c)); l.new(f, x.inputs[3]); return x.outputs[0]
    heads = bright(base, M('MULTIPLY_ADD', bead, .95, .50)); tails = bright(mix(pale, TAIL, (.95, .86, .66)), M('MULTIPLY', streak, seam)); leaf = mix(head, tails, heads); l.new(mix(on, base, leaf), p.inputs['Base Color']); w = p.inputs['Subsurface Weight']; l.new(M('MULTIPLY', M('SUBTRACT', 1., M('MULTIPLY', on, .75)), w.default_value), w); w = p.inputs['Coat Weight']; l.new(M('MULTIPLY', M('SUBTRACT', 1., M('MULTIPLY', on, .6)), w.links[0].from_socket if w.is_linked else w.default_value), w); w = p.inputs['Coat Weight']; l.new(M('MULTIPLY', M('SUBTRACT', 1., M('MULTIPLY', close, .75)), w.links[0].from_socket), w); w = p.inputs['Specular IOR Level']; l.new(M('MULTIPLY', M('SUBTRACT', 1., M('MULTIPLY', close, .5)), w.links[0].from_socket if w.is_linked else w.default_value), w)
    tc = next(x for x in n if x.type == 'TEX_COORD'); vo = n.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 128; l.new(tc.outputs['Object'], vo.inputs['Vector']); ball_ = M('SQRT', M('SUBTRACT', 1., M('POWER', M('MULTIPLY', vo.outputs['Distance'], 1.45), 2.), clamp=True)); off = M('MULTIPLY', close, M('SUBTRACT', 1., cut)); skin = M('MULTIPLY', ball_, off); old = p.inputs['Base Color'].links[0].from_socket; hue = n.new('ShaderNodeSeparateColor'); l.new(vo.outputs['Color'], hue.inputs[0]); own = mix(M('MULTIPLY', off, M('MULTIPLY', val('late'), M('SUBTRACT', 1., gold))), old, bright(mix(hue.outputs[1], *HEADS[k]), M('MULTIPLY', guard, DARK[k]))) if k in HEADS else old; l.new(mix(off, old, bright(own, M('MULTIPLY_ADD', ball_, 1.05, .22))), p.inputs['Base Color']); cutb = M('MULTIPLY', on, M('ADD', M('MULTIPLY', bead, .9), M('MULTIPLY', streak, .22)))
    if k in HEADS:                                                               # single heads do not shine like a wet skin seen from the side
        for q_, w_ in (('Coat Weight', .97), ('Specular IOR Level', .85)): x_ = p.inputs[q_]; l.new(M('MULTIPLY', M('SUBTRACT', 1., M('MULTIPLY', M('MULTIPLY', n['late'].outputs[0], off), w_)), x_.links[0].from_socket if x_.is_linked else x_.default_value), x_)
    b = n.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .8; b.inputs['Distance'].default_value = .0042; l.new(M('ADD', skin, cutb), b.inputs['Height']); l.new(p.inputs['Normal'].links[0].from_socket, b.inputs['Normal']); l.new(b.outputs[0], p.inputs['Normal']); return m
def dimmer(m):
    """value 'dim': colour times 1 - dim"""
    n, l = m.node_tree.nodes, m.node_tree.links; p = next(x for x in n if x.type == 'BSDF_PRINCIPLED'); v, x, k = n.new('ShaderNodeValue'), n.new('ShaderNodeMath'), n.new('ShaderNodeVectorMath'); v.name = 'dim'; v.outputs[0].default_value = 0; x.operation = 'SUBTRACT'; x.inputs[0].default_value = 1; l.new(v.outputs[0], x.inputs[1]); k.operation = 'SCALE'; l.new(p.inputs['Base Color'].links[0].from_socket, k.inputs[0]); l.new(x.outputs[0], k.inputs[3]); l.new(k.outputs[0], p.inputs['Base Color'])
DARK = dict(neuron_membrane=.62, axon_membrane=.85)
HEADS = dict(neuron_membrane=((.80, .055, .015), (1.0, .20, .035)), axon_membrane=((.05, .26, .46), (.12, .46, .58)))      # single heads close by, the colours of the next scene
SKIN = ('neuron_membrane', 'axon_membrane', 'glia_membrane', 'er_membrane', 'vesicle')
def lets_light(m):
    """the shadow of this material can be taken away bit by bit (value 'clear'): in the next scene the ending throws none"""
    if m.get('clear'): return
    m['clear'] = 1; n, l = m.node_tree.nodes, m.node_tree.links; u = next(x for x in n if x.type == 'OUTPUT_MATERIAL'); s = u.inputs['Surface'].links[0].from_socket; lp, v, x, t, h = n.new('ShaderNodeLightPath'), n.new('ShaderNodeValue'), n.new('ShaderNodeMath'), n.new('ShaderNodeBsdfTransparent'), n.new('ShaderNodeMixShader'); v.name = 'clear'; v.outputs[0].default_value = 0; x.operation = 'MULTIPLY'; l.new(lp.outputs['Is Shadow Ray'], x.inputs[0]); l.new(v.outputs[0], x.inputs[1]); l.new(x.outputs[0], h.inputs[0]); l.new(s, h.inputs[1]); l.new(t.outputs[0], h.inputs[2]); l.new(h.outputs[0], u.inputs['Surface'])
ENDING = ('axon_membrane', 'axon_cytosol', 'vesicle', 'cav21', 'end_large', 'end_small', 'end_teal')
def attr(o, **k):
    for name, v in k.items(): q = o.data; a = q.attributes.get(name) or q.attributes.new(name, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(v, 'f4'))
def way_of(v): return v[:, 1]
# ---------- objects that keep their shape in rest, so that the drift can move them ----------
def show(st, name, v, t, n, mat, **a):
    """puts a shape into an object (new or old)"""
    o = Z['o'].get(name)
    if o is None: o = Z['o'][name] = st.mesh('sp_' + name, v, t, mat, n)
    else: st.fill(o.data, v, t, n)
    if a: attr(o, **a)
    o.hide_render = False; Z['v'][name] = np.asarray(v, 'f4'); return o
def hide(name):
    if name in Z['o']: Z['o'][name].hide_render = True; Z['v'].pop(name, None)
def crowd(st, name, a, kind=None):
    if name in Z['o']: st.place(Z['o'][name], a); Z['o'][name].hide_render = False
    else: Z['o'][name] = sf.many(st, name, a) if kind is None else st.crowd('sp_' + name, a, kind)
def layer(st, l, D, key=None):
    """a layer from a cut file, or whole when the file does not touch it"""
    if D is not None and l + '.v' in D: r = [D[l + k] for k in ('.v', '.t', '.n')]; a = dict(depth=D[l + '.d'], way=way_of(r[0])) if l + '.d' in D else {}
    else: r = sf.read(l); a = dict(depth=np.full(len(r[0]), -1.)) if l in ('hero_membrane', 'axon_membrane', 'glia_membrane', 'hero_er_membrane', 'rest_membrane') else {}
    show(st, l, *r, sf.mat(st, l), **a)
INNER = ('hero_er_membrane', 'hero_er_lumen', 'mito_outer', 'mito_inner', 'mito_matrix', 'psd'); SHELL = ('hero_membrane', 'hero_cytosol', 'axon_membrane', 'axon_cytosol', 'glia_membrane', 'glia_cytosol'); FAR = ('rest_membrane', 'rest_cytosol', 'axon_far', 'glia_far')
def build(st):
    Z.clear(); Z.update(o={}, v={}, state=None, I={}); keep = set(bpy.data.objects); near.build(st, radius=float(os.environ.get('NEAR', 45))); sf.clean_near(); Z['near'] = [o for o in bpy.data.objects if o not in keep and not o.hide_render]
    sf.LOOK and [sf.mat(st, k) for k in SKIN]; sf.mat(st, 'eaat'); sf.tame(st)
    [membrane(st, k, 'spine.vesicle' if k == 'axon_membrane' else None) for k in SKIN]
    for l in SHELL + FAR: layer(st, l, None)
    [dimmer(sf.mat(st, k)) for k in ('axon_cytosol', 'glia_membrane', 'glia_cytosol')]
    # molecules: the receptors stand where the next scene has them
    p = np.load(f'{MD}/proteins.npz'); I = Z['I']; I.update({f: sf.inst(f).astype(float) for f in ('transporters', 'transporters_rest', 'ampa_receptors', 'bridges', 'calcium_channels', 'vesicles', 'actin')}); f_ = lambda a: a[a[:, 0] > PX - 1e-3]
    I['ampa_receptors'] = np.vstack([p['hero'], p['ampar'], f_(I['ampa_receptors'])[np.linalg.norm(f_(I['ampa_receptors'])[:, :3] - p['hero'][0, :3], axis=1) > .17]]); I['bridges'] = np.vstack([p['glud2'], f_(I['bridges'])]); I['calcium_channels'] = np.vstack([p['cav21'], f_(I['calcium_channels'])]); Z['ampar_n'] = 1 + len(p['ampar'])
    d = np.load(f'{MM}/ampar_closed_fine.npz'); src = st.mesh('kind_ampar', d['v'], d['t'], sf.mat(st, 'ampar'), d['n']); src.hide_render = True
    g = np.load(f'{MD}/messenger.npz'); Z['mess'] = st.mesh('kind_mess', g['v'] * 1.05, g['t'], st.tissue('messenger', 'ivory', (1.0, .78, .28), .006, .3, .7, .1, 200., .10)); Z['mess'].hide_render = True
    for f in ('transporters', 'transporters_rest'): crowd(st, f, I[f])
    Z['jv'] = Jitter(len(I['vesicles']), 3, (2.5, 9.)); Z['jp'] = {f: Jitter(len(I[f]), 5 + i, (1.2, 4.5)) for i, f in enumerate(('ampa_receptors', 'bridges', 'calcium_channels'))}
def planes(): return sorted(int(os.path.basename(f)[2:-4]) for f in glob.glob(f'{sf.C}/x_*[0-9].npz'))
def ves_shift(t):
    """vesicles tremble along the cut plane by 0.5 nm or less: their neighbours are further away than that"""
    return Z['jv'](t) * (0, .0045, .0045) * float(ease(t, 5.6, 6.9))
def at(st, t):
    bpy.context.scene.camera.rotation_mode = 'XYZ'                                             # else stage.light() places the lamps with the direction of the picture before
    s = section(t); I = Z['I']; o = Z['o']; final = t >= TC; f = 'final' if final else 'whole' if s > 3.36 else sf.plane('x', s)
    if f != Z['state']:
        Z['state'] = f; D = None if f == 'whole' else np.load(f if f != 'final' else sf.plane('x', PX)); Z['D'] = D
        if f != 'whole':
            N = np.load(f'{F}/near.npz') if final else None
            for l in SHELL + INNER: layer(st, l, N if final and l + '.v' in N else D)
            v, tr, n, k = (D['vesicle_cut' + x] for x in ('.v', '.t', '.n', '.k')) if 'vesicle_cut.v' in D else (np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 3)), np.zeros(0, int))
            if final: g = (k != 0)[tr[:, 0]]; tr = tr[g]
            if len(tr): u, i = np.unique(tr, return_inverse=True); c = I['vesicles'][k[u], :3]; q = v[u] - c; r = np.linalg.norm(q, axis=1); cut = np.abs(n[u][:, 0] - 1) < 1e-4; cut &= np.abs(v[u][:, 0] - (PX if final else int(os.path.basename(f)[2:-4]) / 1000)) < 3e-4; show(st, 'vesicle_cut', v[u], i.reshape(-1, 3), n[u], sf.mat(st, 'vesicle'), depth=np.where(cut, np.clip((r - .142) / .0465, 0, 1), -1), way=np.arctan2(q[:, 2], q[:, 1]) * .165); Z['vk'] = k[u]
            else: hide('vesicle_cut')
            a = sf.groups(*[(N if final else D)[x + '.i'] for x in ('slab_a', 'slab_b')]); a.update({x[:-2]: D[x] for x in D.files if x.startswith('dens_')}); Z['slab'] = a; Z['mk'] = D['mess.k'] if 'mess.k' in D else np.zeros(0, int); Z['mp'] = D['mess.p'] if 'mess.p' in D else np.zeros((0, 3))
            if final: prepare(st, {**a, **sf.rest(N['slab_a.i'], N['slab_b.i'])})
    if final: closeup(st, t)
    # everything that stands in the tissue
    k = {x: Z['D'][x + '.k'] for x in ('transporters', 'vesicles', 'actin')} if Z['D'] is not None else {}
    lim = {'ampa_receptors': .0, 'bridges': .0, 'calcium_channels': 0.}
    def put(name, a): a = a.copy(); a[:, :3] += drift(a[:, :3], t); crowd(st, name, a)
    if f != 'whole' and not (final and still(t)) or Z.get('last') != f or final:
        for x in ('transporters',): put(x, I[x][k[x]] if x in k else I[x])
        if f != 'whole':
            put('vesicles', np.c_[(I['vesicles'][:, :3] + ves_shift(t)), I['vesicles'][:, 3:]][k['vesicles']]); put('actin', I['actin'][k['actin']])
            for x in lim: a = I[x].copy(); m = a[:, 0] < s + 1e-3; a[:, :3] += Z['jp'][x](t) * .0011 * float(ease(t, 6., 7.)); put(x, a[m])
            if not final: [put(x, a) for x, a in Z['slab'].items()]; q = Z['mp'] + ves_shift(t)[Z['mk']]; crowd(st, 'mess', np.c_[q + drift(q, t), np.tile([0, 0, 0, 1.], (len(q), 1)), np.ones(len(q))], Z['mess'])
    if not still(t) or f == 'whole': put('transporters_rest', I['transporters_rest'])
    Z['last'] = f
    # drift of the shapes
    for name, v in Z['v'].items():
        if o[name].hide_render: continue
        if still(t) and name not in CLOSE: continue
        q = v + (ves_shift(t)[Z['vk']] if name == 'vesicle_cut' else 0); q = q + drift(v, t); q = q + Z['pull'][name] * thinner(t) if name in Z.get('pull', ()) else q; o[name].data.vertices.foreach_set('co', q.astype('f4').ravel()); o[name].data.update()
    [lets_light(sf.mat(st, x)) for x in ENDING if final]
    sf.tame(st, t); dip = float(ease(t, 5.25, 5.62) * (1 - ease(t, 6.02, 6.40)))             # the lamp rim2 flies through the big bump at the left edge: it goes out for that time
    for m in bpy.data.materials:
        if m.get('tame') and dip > 1e-4: m.node_tree.nodes['reach_rim2'].inputs[1].default_value *= max(.01, 1 - dip)
    d = path.camera(t)['d']; a, b = float(1 - smooth((np.log(d) - np.log(3.2)) / np.log(3.2))), float(1 - smooth((np.log(d) - np.log(1.1)) / np.log(2.6)))
    for m in bpy.data.materials:
        if m.get('clear'): m.node_tree.nodes['clear'].outputs[0].default_value = float(ease(t, 8.35, 9.7))
        if m.get('leaf'): m.node_tree.nodes['near'].outputs[0].default_value = a; m.node_tree.nodes['close'].outputs[0].default_value = b
        if 'late' in m.node_tree.nodes: m.node_tree.nodes['late'].outputs[0].default_value = float(ease(t, 9.1, 10.1))
    sf.mat(st, 'axon_cytosol').node_tree.nodes['dim'].outputs[0].default_value = .62 * float(ease(t, 8.35, 9.9))
    for k, w in (('glia_membrane', .80), ('glia_cytosol', .80)): sf.mat(st, k).node_tree.nodes['dim'].outputs[0].default_value = w * float(ease(t, 8.9, 9.9))      # the blurred sheath at the left edge pulled the eye
    more = 1 + .65 * float(ease(t, 5.35, 6.25) * (1 - ease(t, 8.5, 9.4)))                       # the same lamps, stronger while the section is open: as bright as the approved picture of the cut
    for k, w in LAMPS_.items(): look.DETAIL[k] = (*w[:2], w[2] * more * ((1 - .92 * float(ease(t, 7.8, 9.2))) * max(.004, 1 - dip) if k == 'rim2' else 1), w[3])      # rim2 stands inside the gap when the camera is near: it made a pale patch at the left
    gone = t > 7.35
    for x in Z['near']: x.hide_render = gone
    for x in ('rest_membrane', 'rest_cytosol', 'axon_far', 'glia_far', 'transporters_rest'): o[x].hide_render = gone
CLOSE = ('hero_membrane', 'axon_membrane', 'axon_patch', 'hero_patch', 'fuse', 'vesicle_cut', 'psd', 'hero_cytosol', 'axon_cytosol')
def prepare(st, a):
    """once, when the section stands: fine membranes near the gap, the crowd in a trembling and a resting part, the messenger"""
    S = np.load(f'{F}/still.npz')
    for k in ('axon', 'hero'): show(st, k + '_patch', S[k + '.v'], S[k + '.t'], S[k + '.n'], sf.mat(st, 'axon_membrane' if k == 'axon' else 'neuron_membrane'), depth=S[k + '.d'], way=way_of(S[k + '.v']))
    Z['grid'] = (S['grid.o'], S['grid.ft'], S['grid.nt']); Z['pull'] = {k + '_patch': pull(S[k + '.v'], S[k + '.d'], S[k + '.n'], S['grid.' + ('ft' if k == 'axon' else 'nt')], S['grid.o'], S['box']) for k in ('axon', 'hero')}; Z['foot'], Z['n0'] = S['foot'][:3], S['foot'][3:]; Z['live'] = {}
    for x, q in a.items():
        m = (np.abs(q[:, 1] + 1.2) < 2.3) & (np.abs(q[:, 2] - 16.8) < 1.7); hide(x); old = Z['o'].pop(x, None); r = q[~m]
        if old: old.name = 'gone_' + x                                              # its name must be free: Blender takes the tone of every copy (Object Info, Random) from the name of the object, and a program that starts later never had the old one
        if len(r) and x[:4] != 'more': Z['o'][x + '_rest'] = sf.many(st, x, r)
        b = q[m].astype(float); Z['live'][x] = (b, Jitter(len(b), 11, (1.5, 7.)))
    W = np.load(f'{F}/drops.npz'); Z['drops'] = (W['X'].astype(float), float(W['t0']), float(W['rate'])); r = np.random.default_rng(6); n = W['X'].shape[1]; m = Z['mk'] != 0; Z['mp'], Z['mk'] = Z['mp'][m], Z['mk'][m]; N = n + m.sum(); q = r.normal(0, 1, (N, 4)); Z['mq'] = q / np.linalg.norm(q, axis=1)[:, None]; ax = r.normal(0, 1, (N, 3)); Z['mx'] = ax / np.linalg.norm(ax, axis=1)[:, None]; Z['mw'] = r.uniform(1, 4, N) * r.choice([-1, 1], N); Z['mj'] = Jitter(int(m.sum()), 9, (3, 12)); Z['ff'] = None
def pull(v, d, n, V, o, box):
    """way of every point of a patch towards the outer face when the membrane gets thinner: nothing at the outer face, full at the inner one, fading out at the border of the patch"""
    w = o[3]
    def f(P):
        X = np.clip((P - o[:3]) / w, 0, np.array(V.shape) - 1.001); i = X.astype(int); u = X - i; r = 0
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1): r = r + V[i[:, 0] + a, i[:, 1] + b, i[:, 2] + c] * (u[:, 0] if a else 1 - u[:, 0]) * (u[:, 1] if b else 1 - u[:, 1]) * (u[:, 2] if c else 1 - u[:, 2])
        return r
    g = np.stack([f(v + e) - f(v - e) for e in np.eye(3) * .02], 1); g[:, 0] = 0; g /= np.linalg.norm(g, axis=1)[:, None] + 1e-9; dep = np.where(d >= 0, d, np.clip(-f(v) / .075, 0, 1)); e = smooth(np.minimum(np.minimum(v[:, 1] - box[0, 1], box[1, 1] - v[:, 1]), .35) / .35); return (g * (dep * e)[:, None]).astype('f4')
def thinner(t): return .019 * float(smooth((t - 7.2) / 2.2))                          # as thick() in fusion.py
def qmul(a, b): ax, ay, az, aw = a.T; bx, by, bz, bw = b.T; return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], 1)
def closeup(st, t):
    # the surface of the fusion
    f = min(glob.glob(f'{F}/f_*.npz'), key=lambda p: abs(int(os.path.basename(p)[2:-4]) - t * 1000))
    if f != Z['ff']:
        Z['ff'] = f; D = np.load(f); v, d = D['v'], D['d']; C, R = D['ball'][:3], float(D['ball'][3]); q = v - Z['foot']; h = q @ Z['n0']; r = np.sqrt(np.maximum((q * q).sum(1) - h * h, 0)); e = np.linalg.norm(v - C, axis=1); share = float(smooth((t - 8.75) / 1.2)); wv = .0465 + (.0285 - thinner(t)) * share
        g = smooth(.5 + (np.abs(h - .0375) - np.abs(e - R - wv / 2)) / .02) if R > 0 else np.zeros(len(v)); g = np.maximum(g, h > .115)
        if t > 8.8:                                                              # its lipids flow out into the membrane of the ending and mix
            c = (C - Z['foot']) @ Z['n0'] if R > 0 else 0; a2 = max(0., R * R - c * c) if R > 0 else 0; cap_ = 2 * np.pi * R * (R + c) if R > 0 else 0; rg = np.sqrt(max(0., a2 + max(0., 4 * np.pi * .142 ** 2 - cap_) / np.pi)); g = np.maximum(g, smooth((rg + .03 - r) / .09)) * (1 - float(ease(t, 9.0, 10.15)))
        on = (e - R - wv / 2 < .035) & (h > .05) if R > 0 else np.zeros(len(v), bool); up_ = Z['n0'][1:] / np.linalg.norm(Z['n0'][1:]); w = v[:, 1:] - C[1:]; y = np.where(on, C[1] + up_[0] * R + np.arctan2(w[:, 0] * up_[1] - w[:, 1] * up_[0], w @ up_) * (R + .02), v[:, 1]); show(st, 'fuse', v, D['t'], D['n'], sf.mat(st, 'axon_membrane'), depth=d, way=y, gold=g)
    # crowd: trembles; where the vesicle was, its neighbours move in
    C0 = Z['I']['vesicles'][0, :3]; k = float(smooth((t - 8.95) / 1.1)); up = float(ease(t, 6.55, 7.3))
    for x, (b, j) in Z['live'].items():
        a = b.copy(); soft = .25 if x[:4] == 'dens' else 1.; q = a[:, :3] - C0; d = np.linalg.norm(q, axis=1); w = np.cbrt(np.maximum(d ** 3 - .212 ** 3 * k * np.exp(-np.maximum(d - .5, 0) / .5), 1e-6)) / d; a[:, :3] = C0 + q * (w if soft == 1 else np.ones(len(w)))[:, None]; e = j(t) * soft; a[:, :3] += e * (.0045, .0075, .0075) * up; q = np.c_[e * .10 * up, np.ones(len(a))]; a[:, 3:7] = qmul(q / np.linalg.norm(q, axis=1)[:, None], a[:, 3:7]); a[:, 0] = np.minimum(a[:, 0], PX - .012)
        low = (a[:, :3] - Z['foot']) @ Z['n0']; fix = (d < .75) & (low < .100) & (soft == 1); a[fix, :3] += Z['n0'] * (.100 - low[fix])[:, None] * k; a[:, :3] += drift(a[:, :3], t)
        if x[:4] == 'more': z = np.mod(np.abs(b[:, 4] * 377.7), 1.); a[:, 7] *= smooth((t - 7.4 - 1.5 * z) / 1.0)
        Z['o'][x + '_live'] = Z['o'].get(x + '_live') or sf.many(st, x, a); st.place(Z['o'][x + '_live'], a)
    # messenger
    X, t0, rate = Z['drops']; i = np.clip((t - t0) * rate, 0, len(X) - 1.001); m = int(i); p = X[m] * (1 - i + m) + X[m + 1] * (i - m); r = Z['mp'] + ves_shift(t)[Z['mk']] + Z['mj'](t) * (.001, .0022, .0022) * up; p = np.vstack([p, r]); p += drift(p, t); w = Z['mw'] * t / 2; q = qmul(np.c_[Z['mx'] * np.sin(w)[:, None], np.cos(w)], Z['mq']); z = np.ones(len(p)); n = X.shape[1]; h = np.mod(np.arange(n) * .61803, 1.); z[:n] = np.where(h < .62, 1 - smooth((t - 9.55 - h * 1.35) / .30), 1.); crowd(st, 'mess', np.c_[p, q, z], Z['mess'])
