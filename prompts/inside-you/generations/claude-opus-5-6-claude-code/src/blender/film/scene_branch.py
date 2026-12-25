"""Scene "branch", 14.10 to 26.25 s: neck, twig, whole mitochondrion, slice, micrograph, hooked crista, ridge of turning motors. Files: film/branch (README in branch/base.sh)."""
import os, sys, json, glob, numpy as np, bpy, path; from mathutils import Matrix, Vector, Euler
B = '/root/work/insideyou/film/branch'; O = B + '/out'; sys.path.insert(0, B); import motion, over                             # over: camera and slice of this scene
HK, MO = path.HOOK, path.MOTOR; import look; RIM = look.DETAIL['rim']
P = 'mito.'; VIEW = {}; o = {}; I = {}
def nodes(m): n = m.node_tree.nodes; return n, m.node_tree.links, next(x for x in n if x.type == 'BSDF_PRINCIPLED'), next(x for x in n if x.type == 'OUTPUT_MATERIAL')
def value_group(name, v):
    g = bpy.data.node_groups.get(name)
    if g is None: g = bpy.data.node_groups.new(name, 'ShaderNodeTree'); g.interface.new_socket('v', in_out='OUTPUT', socket_type='NodeSocketFloat'); a, b = g.nodes.new('ShaderNodeValue'), g.nodes.new('NodeGroupOutput'); a.name = 'v'; a.outputs[0].default_value = v; g.links.new(a.outputs[0], b.inputs[0])
    return g
def setv(name, v): bpy.data.node_groups[name].nodes['v'].outputs[0].default_value = float(v)
def value(n, name, v=0.): x = n.new('ShaderNodeGroup'); x.node_tree = value_group(name, v); return x.outputs[0]
def math(n, l, op, a, b=None, c=None):
    x = n.new('ShaderNodeMath'); x.operation = op
    for s, w in zip(x.inputs, (a, b, c)):
        if w is None: continue
        if isinstance(w, (int, float)): s.default_value = w
        else: l.new(w, s)
    return x.outputs[0]
def clip(m, colour, group='slice'):
    """everything in front of the slice is gone; what the slice opens looks solid"""
    n, l, p, out = nodes(m); g = n.new('ShaderNodeNewGeometry'); s = n.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Position'], s.inputs[0]); gone = math(n, l, 'LESS_THAN', s.outputs['Y'], value(n, group, -9.))
    d = n.new('ShaderNodeBsdfDiffuse'); d.inputs['Color'].default_value = (*[min(1, x * 1.05 + .05) for x in colour], 1); c = n.new('ShaderNodeCombineXYZ'); c.inputs[1].default_value = -1; l.new(c.outputs[0], d.inputs['Normal']); a = n.new('ShaderNodeMixShader'); l.new(g.outputs['Backfacing'], a.inputs[0]); l.new(p.outputs[0], a.inputs[1]); l.new(d.outputs[0], a.inputs[2])
    t = n.new('ShaderNodeBsdfTransparent'); b = n.new('ShaderNodeMixShader'); l.new(gone, b.inputs[0]); l.new(a.outputs[0], b.inputs[1]); l.new(t.outputs[0], b.inputs[2]); l.new(b.outputs[0], out.inputs['Surface']); return m
def multiply(m, colour_socket, amount=1.):
    n, l, p, _ = nodes(m); x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = amount; l.new(p.inputs['Base Color'].links[0].from_socket, x.inputs[6]); l.new(colour_socket, x.inputs[7]); l.new(x.outputs[2], p.inputs['Base Color'])
def through(m, dark, mixed):
    """the cristae show through the outer membrane, as in the approved picture of the whole"""
    n, l, p, _ = nodes(m); a = n.new('ShaderNodeAttribute'); a.attribute_name = 'under'; r = n.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position = .18; e[0].color = (*dark, 1); e[1].position = .72; e[1].color = (1, .95, .86, 1); l.new(a.outputs['Fac'], r.inputs['Fac']); multiply(m, r.outputs[0], mixed); return m
def skin(m, share):
    n, l, p, out = nodes(m); w = n.new('ShaderNodeLayerWeight'); w.inputs['Blend'].default_value = .20; q = n.new('ShaderNodeMapRange'); q.inputs['To Min'].default_value = 1 - share; q.inputs['To Max'].default_value = 1; l.new(w.outputs['Facing'], q.inputs['Value']); t = n.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value = (1, .95, .87, 1); x = n.new('ShaderNodeMixShader'); l.new(q.outputs[0], x.inputs[0]); l.new(t.outputs[0], x.inputs[1]); l.new(p.outputs[0], x.inputs[2]); l.new(x.outputs[0], out.inputs['Surface']); return m
def plane_uv(n, l, x0, z0, wx, wz):
    g = n.new('ShaderNodeNewGeometry'); s = n.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Position'], s.inputs[0]); c = n.new('ShaderNodeCombineXYZ'); l.new(math(n, l, 'MULTIPLY_ADD', s.outputs['X'], 1 / wx, .5 - x0 / wx), c.inputs[0]); l.new(math(n, l, 'MULTIPLY_ADD', s.outputs['Z'], 1 / wz, .5 - z0 / wz), c.inputs[1]); return c.outputs[0], c
def leaflets(m):
    """cut membrane: two layers of heads with the oily middle between them, and lipids side by side"""
    n, l, p, _ = nodes(m); uv, _c = plane_uv(n, l, 0, 0, 22., 6.); t = n.new('ShaderNodeTexImage'); t.name = 'depth'; t.interpolation = 'Cubic'; t.extension = 'EXTEND'; l.new(uv, t.inputs['Vector']); r = n.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position = .10; e[0].color = (.86, .86, .86, 1); e[1].position = .92; e[1].color = (.86, .86, .86, 1)
    for x, v in ((.27, 1.0), (.36, .52), (.50, .40), (.64, .52), (.73, 1.0)): k = e.new(x); k.color = (v, v, v, 1)
    l.new(t.outputs['Color'], r.inputs['Fac']); multiply(m, r.outputs[0], .75); z = n.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value = 130; z.inputs['Detail'].default_value = 2; tc = next(x for x in n if x.type == 'TEX_COORD'); l.new(tc.outputs['Object'], z.inputs['Vector'])
    b = n.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .55; b.inputs['Distance'].default_value = .012; l.new(math(n, l, 'MULTIPLY_ADD', z.outputs['Fac'], .45, r.outputs[0]), b.inputs['Height']); l.new(p.inputs['Normal'].links[0].from_socket, b.inputs['Normal']); l.new(b.outputs[0], p.inputs['Normal']); return m
def picture(f, m):
    t = m.node_tree.nodes['depth']; old = t.image
    if old and old.filepath == f: return
    t.image = bpy.data.images.load(f); t.image.colorspace_settings.name = 'Non-Color'
    if old: bpy.data.images.remove(old)
def fill(st, ob, D, k):
    st.fill(ob.data, D[k + '.v'], D[k + '.f'], D[k + '.n'], D[k + '.m']); q = ob.data; a = q.attributes.get('under') or q.attributes.new('under', 'FLOAT', 'POINT'); a.data.foreach_set('value', D[k + '.u'])
def alive(t, w):
    """the living, uncut mitochondrion bends softly"""
    for k in ('outer', 'inner'):
        if (k, 'v') not in VIEW: VIEW[k, 'v'] = np.load(f'{O}/cut/whole.npz')[k + '.v']
        q = o[k].data; q.vertices.foreach_set('co', motion.sway(VIEW[k, 'v'], t, w).astype('f4').ravel()); q.update()
def shape(st, f):
    """swaps the membranes: whole, slice at some depth, finished slice"""
    if VIEW.get('shape') == f: return
    VIEW['shape'] = f; D = np.load(f'{O}/cut/{f}.npz')
    for k in ('outer', 'inner', 'matrix'):
        if k + '.v' in D: fill(st, o[k], D, k); o[k].hide_render = False
        else: o[k].hide_render = True
    if os.path.exists(f'{O}/cut/{f}.png'): [picture(f'{O}/cut/{f}.png', I[k]) for k in ('outer_cap', 'inner_cap')]
# ---- molecules
TINT = dict(alpha=(1.0, .56, .12), beta=(1.0, .72, .25), top=(.95, .42, .08), stalk=(.88, .36, .07), base=(.80, .30, .10), ring=(.70, .84, .76), mark=(.008, .20, .32), gamma=(.86, .92, .82), foot=(.008, .20, .32))          # fixed parts warm, turning parts pale and teal
KIND = dict(respirasome='respirasome', complex2='complex2', vdac=None, tom=None, near_a='gdh', near_b='mdh', ribosome='ribosome', pdc='pdc', hsp60='hsp60', gdh='gdh', fumarase='fumarase', citsyn='citsyn', aconitase='aconitase', mdh='mdh', cytc='cytc', granule='granule_hi')
OUTSIDE, FACE, MATRIX = ('vdac', 'tom', 'near_a', 'near_b'), ('respirasome', 'complex2', 'cytc'), ('ribosome', 'pdc', 'hsp60', 'gdh', 'fumarase', 'citsyn', 'aconitase', 'mdh', 'granule')
def mol(f): p = f'{O}/fine/{f}.npz'; return np.load(p if os.path.exists(p) else f'/root/work/insideyou/mito/out/prot/{f}.npz')
def motor_look(st, k, group='slice'): return clip(atoms(st.tissue('atp_' + k + group, 'amber', TINT[k], scatter=.008, rough=.50, wet=.24, bump=.30, grain=230)), TINT[k], group)
def ringpart(k):
    """two of the eight parts of the ring, right below the foot, are dark: so one sees it turn"""
    d = mol('atp_ring'); c = d['v'][d['f']].mean(1); a = np.degrees(np.arctan2(c[:, 1], c[:, 0])) % 360; m = (a > 74) & (a < 164); return dict(v=d['v'], n=d['n'], f=d['f'][m if k == 'mark' else ~m])
def parts(st, name, ks, mats, load):
    V, N, F, M, c = [], [], [], [], 0
    for i, k in enumerate(ks): d = load(k); V.append(d['v']); N.append(d['n']); F.append(d['f'] + c); M.append(np.full(len(d['f']), i)); c += len(d['v'])
    return st.mesh(name, np.concatenate(V), np.concatenate(F), mats, np.concatenate(N), np.concatenate(M))
def build(st):
    S = bpy.context.scene; S.cycles.transparent_max_bounces = 48; [value_group(k, -9.) for k in ('slice', 'shaft')]; T = lambda k, *a: st.tissue('mito_' + k, 'ivory', P + k, *a)
    I['outer'] = skin(through(T('outer', .04, .36, .3, .5, 34.), (.52, .33, .26), .8), .93); I['inner'] = through(T('inner', .03, .34, .55, .4, 22.), (.40, .17, .11), 1.); I['matrix'] = T('matrix', .10, .42, .55, .9, 8.)
    I['outer_cap'] = leaflets(T('outer_cap', .05, .42, .4, .35, 22.)); I['inner_cap'] = leaflets(T('inner_cap', .04, .40, .5, .3, 24.)); I['matrix_cap'] = T('matrix_cap', .10, .45, .5, 1., 12.)
    for k in ('outer', 'inner', 'matrix'): o[k] = st.mesh('mito_' + k, np.zeros((3, 3)), np.array([[0, 1, 2]]), [I[k], I[k + '_cap']])
    motion.load(O)
    for k, f in KIND.items():
        d = mol(f or k); c = [min(1, 1.02 * x ** 1.22) for x in st.PAL[P + k]]; m = clip(atoms(st.tissue('p_' + k, 'ivory', c, scatter=.010, rough=.50, wet=.28, bump=.40, grain=190, vary=.28), dark=.80), c); src = st.mesh('one_' + k, d['v'], d['f'], m, d['n']); o[k] = st.crowd('many_' + k, motion.rows(k, 14.1), src)
    fixed = ('alpha', 'beta', 'top', 'stalk', 'base'); turning = ('ring', 'mark', 'gamma', 'foot'); a = st.crowd; part = lambda k: ringpart(k) if k in ('ring', 'mark') else mol('atp_' + k)
    o['stator'] = a('many_stator', motion.stators(), parts(st, 'one_stator', fixed, [motor_look(st, k, 'shaft') for k in fixed], part)); o['rotor'] = a('many_rotor', motion.rotors(14.1), parts(st, 'one_rotor', turning, [motor_look(st, k, 'shaft') for k in turning], part))
    if os.path.exists(O + '/cut/pair.npz'): D = np.load(O + '/cut/pair.npz'); o['pair'] = parts(st, 'pair', fixed, [bpy.data.materials['atp_' + k + 'shaft'] for k in fixed] + [cutface(st, k) for k in fixed], lambda k: {x: D[k + '.' + x] for x in 'vnf'}); 
    if 'pair' in o: q = o['pair'].data; q.polygons.foreach_set('material_index', np.concatenate([i + 5 * D[k + '.m'] for i, k in enumerate(fixed)]).astype('i4'))
    value_group('skin', 0.); lipids(I['inner'], False); lipids(I['inner_cap'], True)
    depths(st); plate(st); VIEW['mito'] = [o[k] for k in o]
    VIEW['twig'] = []; have = set(bpy.data.objects)
    if not os.environ.get('NOTWIG'):
        import near; near.build(st, radius=float(os.environ.get('NEAR', 14)))
        if os.path.exists('/root/work/insideyou/film/spine/cut/y_+00000.npz'):
            import spine_film; spine_film.branch(st); gild(spine_film.mat(st, 'neuron_membrane')); VIEW['sf'] = spine_film; spine_film.tame(st); F = np.load(O + '/fill.npz'); VIEW['fill'] = [(st.crowd('fill_' + k, F[k], bpy.data.objects['kind_' + dict(a='aldolase', b='calbindin')[k[0]]]), F[k]) for k in F.files if len(F[k])]
        else:
            for k in ('neuron_membrane', 'axon_membrane', 'glia_membrane'): d = np.load(f'/root/work/insideyou/spine/tmp/web/{k}.npz'); m = st.tissue('old_' + k, 'ivory', 'spine.' + k, .8, .33, .65, .42, 12.); st.mesh('old_' + k, d['v'], d['t'], clip(m, st.PAL['spine.' + k], 'wall'), d['n'])
    VIEW['twig'] = [x for x in set(bpy.data.objects) - have if not x.hide_render]
def gild(m):
    """the cut edge of the outer skin starts as gold as in the scene before and fades slowly to its own paler colour (value group 'gild')"""
    n, l, p, _ = nodes(m); g = n.new('ShaderNodeNewGeometry'); a, b = n.new('ShaderNodeSeparateXYZ'), n.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Position'], a.inputs[0]); l.new(g.outputs['True Normal'], b.inputs[0]); f = math(n, l, 'MULTIPLY', math(n, l, 'GREATER_THAN', math(n, l, 'ABSOLUTE', b.outputs['X']), .99), math(n, l, 'LESS_THAN', math(n, l, 'ABSOLUTE', math(n, l, 'ADD', a.outputs['X'], .10)), .006)); f = math(n, l, 'MULTIPLY', f, value(n, 'gild'))
    x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[7].default_value = (*GOLD, 1); l.new(f, x.inputs[0]); l.new(p.inputs['Base Color'].links[0].from_socket, x.inputs[6]); l.new(x.outputs[2], p.inputs['Base Color'])
    s = p.inputs['Subsurface Weight']; v = s.default_value; l.new(math(n, l, 'MULTIPLY', math(n, l, 'SUBTRACT', 1., f), v), s) if not s.is_linked else None; return m
GOLD = (.95, .36, .045)
def atoms(m, size=.0036, depth=.0011, dark=.74):
    """close up a protein is a pile of atoms: fine balls of 0.36 nm on its skin, darker between them"""
    n, l, p, _ = nodes(m); t = next((x for x in n if x.type == 'TEX_COORD'), None) or n.new('ShaderNodeTexCoord'); v = n.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 1 / size; v.inputs['Randomness'].default_value = .85; l.new(t.outputs['Object'], v.inputs['Vector']); d = v.outputs['Distance']
    r = n.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = .15; r.inputs['From Max'].default_value = .68; r.inputs['To Min'].default_value = 1.05; r.inputs['To Max'].default_value = dark; l.new(d, r.inputs['Value']); on = value(n, 'skin'); multiply(m, r.outputs[0], 1.); l.new(on, next(x for x in n if x.type == 'MIX' and x.blend_type == 'MULTIPLY' and x.inputs[7].is_linked and x.inputs[7].links[0].from_node == r).inputs[0])
    b = n.new('ShaderNodeBump'); l.new(math(n, l, 'MULTIPLY', on, .75), b.inputs['Strength']); b.inputs['Distance'].default_value = depth; l.new(math(n, l, 'SQRT', math(n, l, 'SUBTRACT', 1., math(n, l, 'POWER', math(n, l, 'MINIMUM', math(n, l, 'MULTIPLY', d, 1.35), 1.), 2.))), b.inputs['Height']); l.new(p.inputs['Normal'].links[0].from_socket, b.inputs['Normal']); l.new(b.outputs[0], p.inputs['Normal']); return m
def depths(st):
    """the crowded matrix swallows light: what lies deeper is darker"""
    a, b = np.array([-9.5, .24, -2.4]), np.array([1.5, 3.2, 2.6]); v = np.array([[(a, b)[i][0], (a, b)[j][1], (a, b)[k][2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)]); m = bpy.data.materials.new('deep'); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear(); w = n.new('ShaderNodeVolumeAbsorption'); w.inputs['Color'].default_value = (.30, .16, .34, 1); w.inputs['Density'].default_value = float(os.environ.get('DEEP', 1.0)); q = n.new('ShaderNodeOutputMaterial'); l.new(w.outputs[0], q.inputs['Volume'])
    VIEW['deep'] = st.mesh('deep', v, np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]), m, smooth=False); VIEW['deep'].hide_render = True
def cutface(st, k): return st.tissue('cutface_' + k, 'amber', tuple(min(1, x * y) for x, y in zip(TINT[k], (.92, .72, .75))), scatter=.03, rough=.5, wet=.3, bump=.5, grain=90)
def plate(st):
    """the micrograph: a sheet right in front of the slice that makes its own light"""
    L = json.load(open(O + '/em/levels.json')) if os.path.exists(O + '/em/levels.json') else None
    if not L: return
    y = -.004; v = np.array([(-13, y, -6.6), (11, y, -6.6), (11, y, 7.0), (-13, y, 7.0)], float); m = bpy.data.materials.new('micrograph'); m.use_nodes = True; n, l, p, out = nodes(m); last = None
    for k in ('wide', 'mid', 'near'):
        q = L[k]; uv, c = plane_uv(n, l, q['x'], q['z'], q['width'], q['height']); t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{O}/em/{k}.png'); t.image.colorspace_settings.name = 'Non-Color'; t.extension = 'EXTEND'; t.interpolation = 'Cubic'; l.new(uv, t.inputs['Vector'])
        if last is None: last = t.outputs['Color']; continue
        e = [math(n, l, 'ABSOLUTE', math(n, l, 'SUBTRACT', c.inputs[i].links[0].from_socket, .5)) for i in (0, 1)]; r = n.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; r.inputs['From Min'].default_value = .40; r.inputs['From Max'].default_value = .49; r.inputs['To Min'].default_value = 1; r.inputs['To Max'].default_value = 0; l.new(math(n, l, 'MAXIMUM', *e), r.inputs['Value'])
        x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; l.new(math(n, l, 'MULTIPLY', r.outputs['Result'], value(n, 'em_' + k)), x.inputs[0]); l.new(last, x.inputs[6]); l.new(t.outputs['Color'], x.inputs[7]); last = x.outputs[2]
    f = n.new('ShaderNodeFloatCurve'); K = json.load(open(B + '/tone.json')); c = f.mapping.curves[0]; pts = K['points']
    while len(c.points) < len(pts): c.points.new(.5, .5)
    for w, (a, b) in zip(c.points, pts): w.location = (a, b); w.handle_type = 'AUTO_CLAMPED'
    f.mapping.update(); l.new(last, f.inputs['Value']); lin = math(n, l, 'POWER', 2., math(n, l, 'MULTIPLY_ADD', f.outputs[0], K['hi'] - K['lo'], K['lo'])); e = n.new('ShaderNodeEmission'); l.new(lin, e.inputs['Strength']); t = n.new('ShaderNodeBsdfTransparent'); x = n.new('ShaderNodeMixShader'); lp = n.new('ShaderNodeLightPath')
    l.new(math(n, l, 'MULTIPLY', value(n, 'grey'), lp.outputs['Is Camera Ray']), x.inputs[0]); l.new(t.outputs[0], x.inputs[1]); l.new(e.outputs[0], x.inputs[2]); l.new(x.outputs[0], out.inputs['Surface']); o['plate'] = st.mesh('micrograph', v, np.array([[0, 1, 2, 3]]), m, smooth=False); o['plate'].visible_shadow = o['plate'].visible_diffuse = o['plate'].visible_glossy = False
def lipids(m, cut):
    """close up: heads of 0.8 nm on the wall, two rows of heads with tails on the cut edge (branch/skin.py); value group 'skin': 0 the smooth look from far away, 1 single lipids"""
    n, l, p, _ = nodes(m); on = value(n, 'skin'); b = n.new('ShaderNodeBump'); base = p.inputs['Base Color'].links[0].from_socket; x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; l.new(base, x.inputs[6]); l.new(p.inputs['Normal'].links[0].from_socket, b.inputs['Normal'])
    if cut:
        q = json.load(open(O + '/cut/lipids.json')); uv, c = plane_uv(n, l, q['x'], q['z'], q['width'], q['height']); t = []
        for f in ('lipids', 'lipids_h'): i = n.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(f'{O}/cut/{f}.png'); i.interpolation = 'Cubic'; i.extension = 'EXTEND'; l.new(uv, i.inputs['Vector']); t.append(i)
        t[1].image.colorspace_settings.name = 'Non-Color'; e = [math(n, l, 'ABSOLUTE', math(n, l, 'SUBTRACT', c.inputs[i].links[0].from_socket, .5)) for i in (0, 1)]; r = n.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; r.inputs['From Min'].default_value = .36; r.inputs['From Max'].default_value = .49; r.inputs['To Min'].default_value = 1; r.inputs['To Max'].default_value = 0; l.new(math(n, l, 'MAXIMUM', *e), r.inputs['Value'])
        k = math(n, l, 'MULTIPLY', r.outputs['Result'], on); l.new(t[0].outputs['Color'], x.inputs[7]); l.new(t[1].outputs['Color'], b.inputs['Height']); b.inputs['Distance'].default_value = .0035
    else:
        k = on; g = n.new('ShaderNodeNewGeometry'); v = n.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 118; l.new(g.outputs['Position'], v.inputs['Vector']); s = n.new('ShaderNodeSeparateColor'); l.new(v.outputs['Color'], s.inputs[0]); d = v.outputs['Distance']; r = n.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].color = (.46, .08, .03, 1); e[1].color = (1., .46, .13, 1)
        for a, c in ((.25, (.86, .21, .05, 1)), (.5, (.98, .33, .07, 1)), (.75, (.78, .15, .07, 1))): e.new(a).color = c
        l.new(s.outputs[0], r.inputs['Fac']); w = n.new('ShaderNodeMix'); w.data_type = 'RGBA'; w.blend_type = 'MULTIPLY'; w.inputs[0].default_value = 1; l.new(r.outputs[0], w.inputs[6]); u = n.new('ShaderNodeMapRange'); u.inputs['From Min'].default_value = .25; u.inputs['From Max'].default_value = .62; u.inputs['To Min'].default_value = 1; u.inputs['To Max'].default_value = .28; l.new(d, u.inputs['Value']); l.new(u.outputs['Result'], w.inputs[7]); l.new(w.outputs[2], x.inputs[7]); l.new(math(n, l, 'MULTIPLY', d, -1.), b.inputs['Height']); b.inputs['Distance'].default_value = .006
    l.new(k, x.inputs[0]); l.new(x.outputs[2], p.inputs['Base Color']); l.new(math(n, l, 'MULTIPLY', k, .9), b.inputs['Strength']); l.new(b.outputs[0], p.inputs['Normal'])
    for s, a in (('Roughness', .62), ('Coat Weight', .04), ('Specular IOR Level', .22), ('Subsurface Scale', .012)): v0 = p.inputs[s].default_value; l.new(math(n, l, 'MULTIPLY_ADD', on, a - v0, v0), p.inputs[s])
    return m
def slices():
    if 'slices' not in VIEW: f = [os.path.basename(x)[:-4] for x in glob.glob(O + '/cut/y_*.npz')]; VIEW['slices'] = sorted((int(x[2:]) / 1e4, x) for x in f)
    return VIEW['slices']
def drift(t):
    w = 1 - path.ease(t, 17.75, 18.42); s = np.sin; return Matrix.Translation((.045 * w * s(1.1 * t + .4), .03 * w * s(.9 * t + 2), .045 * w * s(1.3 * t + 1.2))) @ Euler((.030 * w * s(.8 * t), .0035 * w * s(1.0 * t + 1), .0035 * w * s(.7 * t + 2))).to_matrix().to_4x4()
def at(st, t):
    bpy.context.scene.camera.rotation_mode = 'XYZ'                       # else stage.light() places the lamps with the camera of the picture before (a step of light at the first picture of every run)
    y = float(path.slice_(t)); g = float(path.grey(t)); full = g > .9995 and 'plate' in o; late = t > 20.5
    st.look.DETAIL['rim'] = (*RIM[:2], RIM[2] * (float(path.ease(t, 22.42, 23.6)) if late else 1.), RIM[3])       # this lamp comes through the membranes at 22.40 s and lit the right side from one picture to the next: dark until it is inside, then softly on
    r2 = VIEW.setdefault('rim2', st.look.DETAIL['rim2']); st.look.DETAIL['rim2'] = (*r2[:2], r2[2] * (1 - .88 * float(path.ease(t, 22.05, 22.7)) * (1 - float(path.ease(t, 24.2, 25.3)))), *r2[3:])      # the warm lamp stands close to the left wall in these seconds and burned a red spot into it
    w = float(path.wall(t)); setv('gild', 1 - path.ease(t, 14.7, 16.4))
    for c, a in VIEW.get('fill', []):                                    # cell fluid round the mitochondrion, opened by the same plane as the twig
        c.hide_render = bool(full or late or a[:, 1].max() < w or a[:, 1].min() > w + .45)
        if not c.hide_render and VIEW.get(c.name) != w: VIEW[c.name] = w; b = a.copy(); b[a[:, 1] < w + .02, 7] = 0; st.place(c, b)
    if VIEW.get('sf') and not late:                                      # the twig goes while the micrograph covers everything (from 20.5 s): later it would only stand in the way of a lamp
        VIEW['sf'].branch_at(st, t)
        if hasattr(VIEW['sf'], 'tame'): VIEW['sf'].tame(st, t)
    if 'wall' in bpy.data.node_groups: setv('wall', path.wall(t))
    if y < -2.56: shape(st, 'whole')
    elif t < 19.93 and slices(): f = min(slices(), key=lambda a: abs(a[0] - y)); shape(st, f[1] if abs(f[0] - y) < .3 else 'whole')
    elif os.path.exists(O + '/cut/rest.npz'): shape(st, 'rest')
    w = 1 - float(path.ease(t, 17.75, 18.42)); still = VIEW.get('w') == 0 and w == 0
    if VIEW['shape'] == 'whole' and not still: alive(t, w); VIEW['w'] = w
    M = drift(t); [setattr(x, 'matrix_world', M) for x in VIEW['mito'] if x.name != 'micrograph']
    setv('slice', y if y > -2.56 else -9.); setv('shaft', y - .10 * path.ease(t, 21.75, 22.45) if y > -2.56 else -9.); setv('skin', path.ease(t, 21.35, 22.4))      # shaft: the motors grow out of the slice and are whole
    inner = y > -2.56
    for k in KIND:
        o[k].hide_render = full or (k not in OUTSIDE and not inner)
        if not o[k].hide_render:
            a = motion.rows(k, t, late, y)
            if w > 0: a[:, :3] = motion.sway(a[:, :3], t, w)
            st.place(o[k], a)
    for k in ('stator', 'rotor'): o[k].hide_render = full or not inner
    if inner and not full: st.place(o['rotor'], motion.rotors(t, .13 if late else y))
    if 'pair' in o: o['pair'].hide_render = full or t < 19.93 or late
    if 'pair' in o: st.place(o['stator'], motion.stators(t < 19.93 or late, .13 if late else y))
    if late: o['matrix'].hide_render = True
    VIEW['deep'].hide_render = full or not late
    if full: [setattr(o[k], 'hide_render', True) for k in ('outer', 'inner', 'matrix')]
    elif not late or VIEW['shape'] == 'rest': o['outer'].hide_render = o['inner'].hide_render = False
    far = late and not os.environ.get('KEEPTWIG')
    for x in VIEW['twig']: 
        if x.name in bpy.data.objects and not x.name.startswith(('sp_', 'fill_')): x.hide_render = full or late
    if VIEW.get('sf'): [setattr(x, 'hide_render', full or late) for x in bpy.data.objects if x.name.startswith('sp_') and t > 19.94]
    if 'plate' in o:
        o['plate'].hide_render = g < 5e-4; setv('grey', g); d = path.camera(t)['d'] * .536; setv('em_mid', 1 - path.ease(np.log(d), np.log(4.4), np.log(6.6))); setv('em_near', 1 - path.ease(np.log(d), np.log(2.3), np.log(3.4)))
