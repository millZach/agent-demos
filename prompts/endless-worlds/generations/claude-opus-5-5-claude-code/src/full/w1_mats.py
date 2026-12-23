"""World 1 helper: materials. Parts are modelled in metres and shrunk by their instance, so pattern sizes are in metres too."""
from base import *

class H:
    """Short names for the nodes used over and over."""
    def __init__(s, n): s.n = n; s.c = {}
    def obj(s): s.c.setdefault('obj', s.n('ShaderNodeTexCoord').outputs['Object']); return s.c['obj']
    def att(s, name, out='Fac', kind='GEOMETRY'):
        if (name, kind) not in s.c: s.c[name, kind] = s.n('ShaderNodeAttribute', attribute_name=name, attribute_type=kind)
        return s.c[name, kind].outputs[out]
    def rnd(s): return s.att('rnd')
    def orn(s): s.c.setdefault('orn', s.n('ShaderNodeObjectInfo').outputs['Random']); return s.c['orn']
    def m(s, op, a, b=0.0, c=None, clamp=False):
        i = {0: a, 1: b}
        if c is not None: i[2] = c
        return s.n('ShaderNodeMath', i, operation=op, use_clamp=clamp).outputs[0]
    def mr(s, x, a, b, c=0.0, d=1.0, smooth=True): return s.n('ShaderNodeMapRange', {0: x, 1: a, 2: b, 3: c, 4: d}, interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR').outputs[0]
    def mix(s, f, a, b, mode='MIX'):
        a, b = [srgb(q) if isinstance(q, str) else q for q in (a, b)]; return s.n('ShaderNodeMix', {0: f, 6: a, 7: b}, data_type='RGBA', blend_type=mode).outputs[2]
    def ramp(s, x, stops, const=False):
        r = s.n('ShaderNodeValToRGB', {0: x}); e = r.color_ramp.elements; r.color_ramp.interpolation = 'CONSTANT' if const else 'LINEAR'
        while len(e) < len(stops): e.new(.5)
        for q, (p, c) in zip(e, stops): q.position = p
        for q, (p, c) in zip(r.color_ramp.elements, stops): q.color = srgb(c) if isinstance(c, str) else (c, c, c, 1)
        return r.outputs[0]
    def pal(s, x, cols): return s.ramp(x, [(i / len(cols), c) for i, c in enumerate(cols)], True)
    def map(s, v, scale=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0)): return s.n('ShaderNodeMapping', {'Vector': v, 'Scale': scale, 'Location': loc, 'Rotation': rot}).outputs[0]
    def noise(s, v, scale, det=3.0, rough=.55, dist=0.0): return s.n('ShaderNodeTexNoise', {'Vector': v, 'Scale': scale, 'Detail': det, 'Roughness': rough, 'Distortion': dist}).outputs[0]
    def vor(s, v, scale, feat='F1', out=0, rand=1.0): return s.n('ShaderNodeTexVoronoi', {'Vector': v, 'Scale': scale, 'Randomness': rand}, feature=feat).outputs[out]
    def xyz(s, v): return s.n('ShaderNodeSeparateXYZ', {0: v}).outputs
    def comb(s, x, y, z=0.0): return s.n('ShaderNodeCombineXYZ', {0: x, 1: y, 2: z}).outputs[0]
    def size(s):
        """How much this copy was shrunk: bump and occlusion distances are in world units."""
        if 'size' not in s.c: s.c['size'] = s.n('ShaderNodeVectorMath', {0: s.n('ShaderNodeVectorTransform', {0: (0, 0, 1)}, vector_type='VECTOR', convert_from='OBJECT', convert_to='WORLD').outputs[0]}, operation='LENGTH').outputs[1]
        return s.c['size']
    def bump(s, h, dist, strength=1.0, nrm=None, size=None):
        i = {'Height': h, 'Distance': s.m('MULTIPLY', s.size() if size is None else size, dist), 'Strength': strength}
        if nrm is not None: i['Normal'] = nrm
        return s.n('ShaderNodeBump', i).outputs[0]
    def ao(s, dist, samples=6): return s.n('ShaderNodeAmbientOcclusion', {'Distance': s.m('MULTIPLY', s.size(), dist)}, samples=samples, only_local=False).outputs[1]
    def pbr(s, col, rough=.8, nrm=None, metal=0.0, spec=.35, **kw):
        i = {'Base Color': srgb(col) if isinstance(col, str) else col, 'Roughness': rough, 'Metallic': metal, 'Specular IOR Level': spec}; i.update({k.replace('_', ' '): v for k, v in kw.items()})
        if nrm is not None: i['Normal'] = nrm
        return s.n('ShaderNodeBsdfPrincipled', i).outputs[0]
    def thin(s, col, amt=.35, rough=.8, nrm=None):
        """Cloth and leaves: light comes through."""
        i = {0: col}; j = {'Color': col}
        if nrm is not None: i['Normal'] = nrm
        return s.n('ShaderNodeMixShader', {0: amt, 1: s.pbr(col, rough, nrm, spec=.2), 2: s.n('ShaderNodeBsdfTranslucent', j).outputs[0]}).outputs[0]

LIME = ['ebe3d3', 'e2d3b6', 'd9c096', 'eee9dd', 'cfae86', 'e6dcc8', 'c99a78', 'ece4d4', 'c4bba8', 'dcc4a4', 'b9c0b8', 'e8dfcd']
CLOTH = ['93452f', 'd9cdb4', '8c6f4e', 'b98a44', 'c9ad80', 'a9613f', 'e0d6c0', '6b7a7c', '4f7571', 'b8a27a', '7a3b30', 'cfbf9f']

def grime(h, z, o, col, amt=1.0):
    """Rain streaks, blotches and splashed feet: what years do to a wall."""
    st = h.mr(h.noise(h.map(o, (1.7, 1.7, .13)), 1.0, 4, .6), .52, .78); bl = h.mr(h.noise(o, .33, 4, .6), .42, .72); ft = h.mr(h.m('ADD', z, h.m('MULTIPLY', h.noise(o, .9, 2), 2.2)), .6, 2.8, 1.0, 0.0)
    col = h.mix(h.m('MULTIPLY', st, .42 * amt), col, '6f5f4c', 'MULTIPLY'); col = h.mix(h.m('MULTIPLY', bl, .34 * amt), col, 'a58a68', 'MULTIPLY'); return h.mix(h.m('MULTIPLY', ft, .55 * amt), col, '7c6650', 'MULTIPLY')
def blocks(h, o, w=.85, t=.36, mortar=.014):
    """Coursed stone on walls facing any way: height, mortar mask and a per-stone colour number."""
    x = h.xyz(o); v = h.comb(h.m('ADD', x[0], x[1]), x[2]); b = h.n('ShaderNodeTexBrick', {'Vector': v, 'Color1': (0, 0, 0, 1), 'Color2': (1, 1, 1, 1), 'Mortar': (.5, .5, .5, 1), 'Scale': 1.0, 'Mortar Size': mortar, 'Mortar Smooth': .3, 'Bias': 0.0, 'Brick Width': w, 'Row Height': t}); return b.outputs[1], b.outputs[0]

def make(W):
    """All of world 1's shared materials. W.clock_v is set to the time in seconds by the tick."""
    M = {}; tv = W.times = []; W.opens = []; a_, b_ = math.radians(W.sun_dir[0]), math.radians(W.sun_dir[1]); SUN = (math.sin(b_) * math.sin(a_), -math.cos(b_) * math.sin(a_), math.cos(a_))
    def opens(h):      # 1 in the opening frame, 0 from frame 45 on: everything that belongs to the opening light hangs on this
        if 'open' not in h.c: v = h.n('ShaderNodeValue'); v.outputs[0].default_value = 0.0; W.opens.append(v); h.c['open'] = v.outputs[0]
        return h.c['open']
    def glint(h):      # the normal that throws the sun straight into the camera, how far it is from upright (cosine), and the surface's own normal
        g = h.n('ShaderNodeNewGeometry').outputs; v = h.n('ShaderNodeVectorMath', {0: h.n('ShaderNodeVectorMath', {0: g['Incoming'], 1: SUN}, operation='ADD').outputs[0]}, operation='NORMALIZE').outputs[0]; return v, h.xyz(v)[2], g['Normal']
    def lean(h, f, a, b): return h.n('ShaderNodeVectorMath', {0: h.n('ShaderNodeMix', {0: f, 4: a, 5: b}, data_type='VECTOR').outputs[1]}, operation='NORMALIZE').outputs[0]
    def quarter(h, k): return h.m('COMPARE', h.att('tint', kind='INSTANCER'), float(k), .3)      # houses carry the number of their quarter: 2 pale limewash, 3 slate roofs, 4 copper roofs
    def ink(name, cols, rough=.9, spec=.15): M[name] = W.mat(name, lambda n: (lambda h: h.pbr(h.pal(h.m('FRACT', h.m('ADD', h.rnd(), h.m('MULTIPLY', h.orn(), 3.7))) if name == 'robe2' else h.rnd(), cols), rough, spec=spec))(H(n)))
    ink('robe2', ['26374b', '6b2a21', '35322d', '7f4a20', '3a4a33', 'efe5d2', '4c2836', '23484c', '74321d', 'e2d5ba', '2d2b3a', '8a3a26']); ink('bird', ['6f7680', '8a9098', '42464e', 'b9bcc0', '5d6570', 'e8e6e0', 'f2f0ea'], .6, .3); ink('fur', ['1c1a1a', '2a2624', 'b5672e', 'e6dccb'], .85)
    M['sky'] = W.mat('sky', lambda n: H(n).pbr('27343e', .07, spec=.9))
    def time(h):
        v = h.n('ShaderNodeValue'); tv.append(v); return v.outputs[0]
    def mat(name):
        def deco(f): M[name] = W.mat(name, lambda n: f(H(n))); return f
        return deco
    @mat('lime')
    def _(h):
        o = h.obj(); z = h.xyz(o)[2]; col = h.mix(quarter(h, 2), h.pal(h.orn(), LIME), h.pal(h.orn(), ['f2ecdf', 'ece2cf', 'ebe7df', 'f0e0c9', 'e0e3dc', 'f3efe6'])); mf, bc = blocks(h, o, .62, .27); worn = h.mr(h.m('ADD', h.noise(o, .55, 5, .62), h.mr(z, 0.0, 3.0, .07, 0.0)), .60, .635); col = h.mix(h.mr(h.noise(o, 1.6, 5, .7), .3, .8, 0, .30), col, 'b79c78', 'MULTIPLY'); st = h.mix(bc, 'a9825c', 'c9a67a'); st = h.mix(mf, st, '8d7355'); col = h.mix(worn, col, st); col = grime(h, z, o, col)
        bh = h.m('SUBTRACT', h.m('MULTIPLY', h.noise(o, 3.5, 4, .6), .022), h.m('MULTIPLY', worn, h.m('ADD', .03, h.m('MULTIPLY', mf, .03)))); return h.pbr(col, .9, h.bump(bh, 1.0), spec=.2)
    @mat('stone')
    def _(h):
        o = h.obj(); z = h.xyz(o)[2]; mf, bc = blocks(h, o); col = h.mix(bc, 'c19a6c', 'dcc094'); col = h.mix(h.orn(), col, h.mix(.5, col, 'b08a6a')); col = h.mix(h.mr(h.noise(o, 2.2, 5, .65), .35, .75, 0, .4), col, '9b7a57', 'MULTIPLY'); col = h.mix(h.m('MULTIPLY', mf, .7), col, '7b634a'); col = grime(h, z, o, col, 1.1)
        bh = h.m('SUBTRACT', h.m('MULTIPLY', h.noise(o, 5, 4, .65), .03), h.m('MULTIPLY', mf, .035)); return h.pbr(col, .88, h.bump(bh, 1.0), spec=.25)
    @mat('trim')
    def _(h):
        o = h.obj(); z = h.xyz(o)[2]; col = h.ramp(h.noise(o, .7, 5, .65), [(.25, 'b8976c'), (.5, 'd8c09a'), (.75, 'e6d6b8')]); col = grime(h, z, o, col, .8); return h.pbr(col, .85, h.bump(h.noise(o, 9, 3, .6), .012), spec=.25)
    @mat('tile')
    def _(h):
        o = h.obj(); r = h.rnd(); col = h.ramp(r, [(0, '57301f'), (.2, '7d4129'), (.5, '955036'), (.78, 'ab6c4a'), (.93, 'c09472'), (1, '4c362b')]); hs = h.pal(h.m('FRACT', h.m('MULTIPLY', h.orn(), 13.7)), ['95523a', 'a9825f', '6f4233', 'a0693f', '8c7459', '7a4636', 'b38c66', '8a4a34', '5f4a3e', '9c7a52']); col = h.mix(.55, col, hs); col = h.mix(h.m('MULTIPLY', quarter(h, 2), .6), col, h.mix(r, 'a77f5e', 'd3ae8a')); col = h.mix(quarter(h, 3), col, h.ramp(r, [(0, '35373a'), (.35, '4d5153'), (.7, '686a69'), (.93, '8f8d86'), (1, '3d3c3b')])); col = h.mix(quarter(h, 4), col, h.mix(h.mr(h.noise(h.map(o, (.9, .9, .25)), 1.0, 4, .65), .36, .62), '5c7067', '8f9f8e')); pc = h.n('ShaderNodeSeparateColor', {0: h.vor(o, .55, out=1)}).outputs[0]; col = h.mix(h.m('MULTIPLY', h.mr(pc, 0, 1, 0, .55), h.m('LESS_THAN', h.att('tint', kind='INSTANCER'), 2.5)), col, h.mix(pc, '5d3c2c', 'b07c58')); col = h.mix(h.mr(h.noise(h.map(o, (1.6, 1.6, .5)), 1.0, 4, .65), .45, .75, 0, .6), col, '4f3f35', 'MULTIPLY'); li = h.mr(h.noise(o, 1.1, 5, .7), .55, .72); col = h.mix(h.m('MULTIPLY', li, .55), col, '8b8465'); col = h.mix(h.mr(h.noise(o, .3, 3), .4, .75, 0, .5), col, '6d5447', 'MULTIPLY'); return h.pbr(col, .86, h.bump(h.noise(o, 12, 3), .01), spec=.25)
    @mat('glaze')
    def _(h):      # the clock tower's roof: glazed tiles in the city's own red, laid in diamonds with ochre lines
        o = h.obj(); p = h.xyz(o); a = h.m('DIVIDE', h.m('ADD', p[0], p[1]), 15.0); b = h.m('DIVIDE', p[2], 19.0); q = [h.m('PINGPONG', h.m(op, a, b), .5) for op in ('ADD', 'SUBTRACT')]; line = h.m('LESS_THAN', h.m('MINIMUM', *q), .075); core = h.m('GREATER_THAN', h.m('MINIMUM', *q), .33)
        c = h.ramp(h.rnd(), [(0, '6f2a1c'), (.45, '8e3a27'), (.85, 'a54a32'), (1, '5a2a20')]); c = h.mix(core, c, h.mix(h.rnd(), '3a2420', '573029')); c = h.mix(line, c, h.mix(h.rnd(), 'b98a42', 'd9b068')); c = h.mix(h.mr(h.noise(o, .12, 6, .7), .48, .74, 0, .6), c, '6f5a48', 'MULTIPLY'); return h.pbr(c, h.mr(h.noise(o, .3, 4), .3, .7, .22, .5), h.bump(h.noise(o, 1.4, 3), .06), spec=.5)
    @mat('wood')
    def _(h):
        o = h.obj(); col = h.mix(h.rnd(), '5a4230', '8d7253'); col = h.mix(h.mr(h.noise(h.map(o, (9, 9, 1.2)), 1.5, 4, .7), .35, .7, 0, .6), col, '3b2b20', 'MULTIPLY'); return h.pbr(col, .8, spec=.25)
    @mat('paint')
    def _(h):
        o = h.obj(); col = h.pal(h.m('FRACT', h.m('ADD', h.rnd(), h.orn())), ['4f6f6c', '6f7d5c', '8c5a3c', '54697c', '7c4434', '86765a', '3f5c55', 'a08a5e', '6a4a36']); col = h.mix(h.mr(h.noise(o, 3.0, 5, .7), .48, .68, 0, .7), col, '8f7a60'); return h.pbr(col, .7, spec=.3)
    @mat('paintw')
    def _(h): return h.pbr(h.pal(h.m('FRACT', h.m('ADD', h.rnd(), h.orn())), ['cfc4ae', '6b4f38', '5c7270', '9a8260', 'ded6c6', '4c3a2c']), .7, spec=.3)
    @mat('glass')
    def _(h):
        q = h.m('FRACT', h.m('ADD', h.rnd(), h.m('MULTIPLY', h.orn(), 7.31))); lit = h.m('MAXIMUM', h.m('GREATER_THAN', q, .80), h.m('COMPARE', h.rnd(), .93, .005)); o = h.obj(); col = h.mix(h.noise(o, 1.3, 2), 'ff9a4a', 'ffcf8a'); dk = h.mix(h.noise(o, 1.7, 2), '14110e', '3a3028'); p = h.pbr(dk, .12, spec=.6)
        return h.n('ShaderNodeMixShader', {0: h.m('MULTIPLY', lit, .8), 1: p, 2: h.n('ShaderNodeEmission', {0: col, 1: 1.5}).outputs[0]}).outputs[0]
    @mat('glow')
    def _(h): return h.n('ShaderNodeEmission', {0: srgb('ffc580'), 1: 2.2}).outputs[0]
    @mat('dark')
    def _(h): return h.pbr('1d1814', .8)
    @mat('iron')
    def _(h): return h.pbr(h.mix(h.noise(h.obj(), 3, 3), '2c2826', '5c4334'), .6, metal=.5)
    @mat('brass')
    def _(h):
        o = h.obj(); pt = h.mr(h.noise(o, .55, 6, .7), .50, .66); dr = h.mr(h.noise(h.map(o, (1.6, 1.6, .2)), 1.0, 4), .5, .8); col = h.mix(h.noise(o, 2.0, 4), '9c7434', 'd0a55c'); col = h.mix(h.m('MULTIPLY', dr, .5), col, '5c4526', 'MULTIPLY'); hv, _, nv = glint(h); own = h.m('SUBTRACT', 1.0, h.m('MULTIPLY', h.m('MINIMUM', h.att('tint', kind='INSTANCER'), 1.0), .45)); gl = h.m('MULTIPLY', h.m('MULTIPLY', opens(h), own), h.mr(h.n('ShaderNodeVectorMath', {0: hv, 1: nv}, operation='DOT_PRODUCT').outputs[1], .62, .90)); met = h.n('ShaderNodeMixShader', {0: h.m('MULTIPLY', pt, h.m('SUBTRACT', .75, h.m('MULTIPLY', gl, .6))), 1: h.pbr(col, h.m('ADD', h.mr(h.noise(o, 1.3, 4), .2, .8, .28, .5), h.m('MULTIPLY', gl, .12)), lean(h, gl, nv, hv), metal=1.0), 2: h.pbr(h.mix(h.noise(o, 3, 3), '5f8f82', '8fae9a'), .85)}); return met.outputs[0]
    @mat('verdi')
    def _(h):      # weathered copper
        o = h.obj(); q = h.noise(h.map(o, (1, 1, .25)), .8, 6, .7); c = h.mix(h.mr(q, .35, .7), '4f7f74', '8fb3a0'); c = h.mix(h.mr(h.noise(h.map(o, (1.4, 1.4, .12)), 1.0, 5, .65), .52, .72, 0, .8), c, '5a4030'); return h.pbr(c, .7, h.bump(q, .03), spec=.35)
    @mat('mosaic')
    def _(h):      # floor of a square, 20 units to the edge: star, plain flags with thin rays, inlaid border; two warm greys and a little brick, worn and dusty
        o = h.obj(); p = h.xyz(o); r = h.m('SQRT', h.m('ADD', h.m('MULTIPLY', p[0], p[0]), h.m('MULTIPLY', p[1], p[1]))); a = h.m('ARCTAN2', p[1], p[0]); band = lambda lo, hi: h.m('MULTIPLY', h.m('GREATER_THAN', r, lo), h.m('LESS_THAN', r, hi)); saw = lambda k, sh=0.0: h.m('PINGPONG', h.m('ADD', h.m('MULTIPLY', a, k / TAU * 2), sh), 1.0)
        fl = h.n('ShaderNodeTexBrick', {'Vector': o, 'Color1': (0, 0, 0, 1), 'Color2': (1, 1, 1, 1), 'Mortar': (.5, .5, .5, 1), 'Scale': 1.0, 'Mortar Size': .025, 'Mortar Smooth': .2, 'Bias': 0.0, 'Brick Width': 1.1, 'Row Height': .7}); c = h.mix(fl.outputs[0], '9c8769', 'bba988'); c = h.mix(h.m('MULTIPLY', fl.outputs[1], .5), c, '7a6850')
        ray = h.m('MULTIPLY', band(6.6, 15.4), h.m('LESS_THAN', h.m('MULTIPLY', saw(16), r), .9)); star = h.m('MULTIPLY', h.m('LESS_THAN', r, 6.0), h.m('GREATER_THAN', h.m('SUBTRACT', 6.0, r), h.m('MULTIPLY', saw(8), 4.2))); bd = h.m('MULTIPLY', band(16.0, 18.2), h.m('GREATER_THAN', saw(36, h.m('MULTIPLY', r, .45)), .5)); ln = h.m('MAXIMUM', h.m('MAXIMUM', band(6.0, 6.45), band(15.4, 15.8)), band(18.4, 18.8))
        c = h.mix(h.m('MULTIPLY', ray, .9), c, '5f564a'); c = h.mix(h.m('MULTIPLY', star, .85), c, '7a4f3c'); c = h.mix(h.m('MULTIPLY', bd, .85), c, h.mix(h.m('GREATER_THAN', h.orn(), .5), '675b4e', '7c523f')); c = h.mix(h.m('MULTIPLY', ln, .9), c, '4f473d')
        c = h.mix(h.mr(h.noise(o, .12, 6, .7), .42, .7, 0, .45), c, 'a88e6b'); c = h.mix(h.mr(h.noise(o, .5, 6, .72), .5, .78, 0, .55), c, '8b7355', 'MULTIPLY'); return h.pbr(c, .85, h.bump(h.m('MULTIPLY', fl.outputs[1], -1.0), .02), spec=.25)
    @mat('terrace')
    def _(h):      # roof terraces: square clay or lime tiles, stained where the rain stands
        o = h.obj(); b = h.n('ShaderNodeTexBrick', {'Vector': o, 'Color1': (0, 0, 0, 1), 'Color2': (1, 1, 1, 1), 'Mortar': (.5, .5, .5, 1), 'Scale': 1.0, 'Mortar Size': .02, 'Mortar Smooth': .2, 'Bias': 0.0, 'Brick Width': .5, 'Row Height': .5}, offset=0.0); q = h.m('FRACT', h.m('MULTIPLY', h.orn(), 9.1)); lo, hi = h.pal(q, ['8f5a41', 'b8a386', '9c7351', 'a8957c']), h.pal(q, ['b07a59', 'd8c8ab', 'bd9670', 'c7b497']); c = h.mix(b.outputs[0], lo, hi); c = h.mix(h.m('MULTIPLY', quarter(h, 2), .75), c, 'ddd0b8'); c = h.mix(h.m('MULTIPLY', b.outputs[1], .6), c, '6a5846'); c = h.mix(h.mr(h.noise(o, .45, 6, .72), .42, .72, 0, .75), c, '7d6850', 'MULTIPLY'); c = h.mix(h.mr(h.ao(1.6, 4), .35, .9, .6, 0), c, '4f4032', 'MULTIPLY'); return h.pbr(c, .85, h.bump(h.m('MULTIPLY', b.outputs[1], -1.0), .012), spec=.3)
    def fabric(h, col, amt): o = h.obj(); return h.thin(h.mix(h.mr(h.noise(o, 1.1, 4, .6), .35, .8, 0, .35), col, '8a745a', 'MULTIPLY'), amt, .9)
    @mat('cloth')
    def _(h): r = h.rnd(); c = h.pal(h.m('FRACT', h.m('ADD', r, h.orn())), CLOTH); return fabric(h, h.mix(h.m('LESS_THAN', r, .03), c, 'e2d6bd'), .32)
    @mat('linen')
    def _(h): return fabric(h, h.pal(h.rnd(), ['f2ecdf', 'e8e0d0', 'f4f1ea', 'b0523a', '3f6078', 'ece0c6', 'c4964a', 'efe9dd', '7d8f6a', 'f0e8da']), .32)
    @mat('sail')
    def _(h): return fabric(h, h.mix(h.rnd(), h.pal(h.orn(), ['e4d8be', 'd8bf94', 'c79a6a', 'e6dfd0', 'b5694a']), 'f0e6d2'), .4)
    @mat('canvas')
    def _(h):
        o = h.obj(); r = h.rnd(); acc = h.pal(h.m('FRACT', h.m('ADD', r, h.orn())), ['8e3d2c', '40596b', 'b4803a', '5e6a48', '7b4a3a']); base = h.mix(h.mr(r, .05, .16, 0, 1, False), 'b09c78', 'cfc0a0'); base = h.mix(h.m('FRACT', h.m('MULTIPLY', h.orn(), 5.3)), base, 'c9a878', 'MULTIPLY'); col = h.mix(h.m('LESS_THAN', r, .16), acc, base); col = h.mix(h.mr(h.noise(o, .25, 5, .65), .42, .75, 0, .45), col, '8f7a60', 'MULTIPLY'); return h.pbr(col, .62, spec=.3)
    def foliage(name, lo, mid, hi, amt=.35):
        @mat(name)
        def _(h): c = h.ramp(h.rnd(), [(0, lo), (.5, mid), (1, hi)]); c = h.mix(h.mr(h.orn(), 0, 1, 0, .35), c, '8a7f45', 'MULTIPLY'); return h.thin(c, amt, .6)
    foliage('leaf', '3f5426', '62772f', '8c9a4a'); foliage('leafd', '25351f', '34492a', '50623a', .15); foliage('olive', '5f6b4c', '7f8a64', 'a3ab86', .25); foliage('bloom', 'a83a4c', 'c8637a', 'e2b0a0', .3)
    @mat('bark')
    def _(h): return h.pbr(h.mix(h.noise(h.map(h.obj(), (4, 4, .8)), 2, 4), '4e3c2c', '86705a'), .95)
    @mat('robe')
    def _(h): return h.pbr(h.pal(h.m('FRACT', h.m('ADD', h.rnd(), h.m('MULTIPLY', h.orn(), 3.7))), ['e0d4bc', '9a4631', '41566c', 'c39a5a', '5f5246', '7d8467', 'cbb79a', '6d3a3a', 'd8cfc0', '39423f', 'a8734a']), .9, spec=.15)
    @mat('skin')
    def _(h): return h.pbr(h.ramp(h.m('FRACT', h.m('ADD', h.rnd(), h.orn())), [(0, '5c3b28'), (.5, '9a6b4a'), (1, 'd0a080')]), .65)
    @mat('straw')
    def _(h): return h.pbr(h.mix(h.rnd(), 'b7975a', 'd9c086'), .9)
    @mat('sack')
    def _(h): return h.pbr(h.mix(h.rnd(), 'a89068', 'cdb88e'), .95)
    @mat('goods')
    def _(h): return h.pbr(h.pal(h.m('FRACT', h.m('ADD', h.rnd(), h.orn())), ['c8742c', 'a83a26', '7f8c3a', 'd2a83c', '6d3246', 'd8b88a', '8a4a2c']), .55)
    @mat('hide')
    def _(h): return h.pbr(h.pal(h.m('FRACT', h.m('ADD', h.rnd(), h.orn())), ['4a3222', '7a5438', 'a8906e', '2e2622', '8a6a4a']), .7)
    @mat('hull')
    def _(h): o = h.obj(); return h.pbr(h.mix(h.mr(h.noise(h.map(o, (5, .7, 5)), 1.5, 4), .4, .7, 0, .6), h.pal(h.m('FRACT', h.m('ADD', h.rnd(), h.orn())), ['5c4330', '7a3b2a', '3f5f66', '86683f', '4a4a3c', 'c9bb9c']), '2e241c', 'MULTIPLY'), .55, spec=.4)
    @mat('pave')
    def _(h): o = h.obj(); return h.pbr(h.mix(h.vor(o, 2.4, 'DISTANCE_TO_EDGE'), '94795a', 'c6ae89'), .9)
    @mat('lawn')
    def _(h): o = h.obj(); return h.pbr(h.ramp(h.noise(o, .4, 7, .75), [(.3, '4f5a2c'), (.5, '6d7438'), (.7, '98904f')]), .95, h.bump(h.noise(o, 8.0, 3, .7), .05), spec=.1)
    @mat('gravel')
    def _(h): o = h.obj(); return h.pbr(h.mix(h.noise(o, .35, 6, .75), '9c815d', 'c4ab83'), .95, h.bump(h.noise(o, 9.0, 3, .7), .03), spec=.2)
    @mat('pool')
    def _(h): o = h.obj(); t = time(h); return h.pbr('2c6664', .06, h.bump(h.noise(h.n('ShaderNodeVectorMath', {0: o, 1: h.comb(0.0, 0.0, h.m('MULTIPLY', t, .8))}, operation='ADD').outputs[0], 3.0, 3), .05), spec=.6)
    @mat('foam')
    def _(h): return h.thin(h.mix(.5, 'dfe9e6', 'f4f6f2'), .3, .6)

    # ---- land and water. 'lp' holds local metres (along, across, height), 'col' holds tone, dark varnish, green, cliff
    @mat('land')
    def _(h):
        lp = h.att('lp', 'Vector'); c = h.n('ShaderNodeSeparateColor', {0: h.att('col', 'Color')}).outputs; cl = h.att('col', 'Alpha'); x = h.xyz(lp); sz = h.m('MULTIPLY', h.att('mr'), h.size())
        band = h.m('ADD', c[0], h.m('MULTIPLY', h.m('SUBTRACT', h.noise(h.map(lp, (.05, .05, .9)), 1.0, 5, .65), .5), .55)); rock = h.ramp(band, [(.0, '8a4a2e'), (.18, 'b06a42'), (.34, 'c98f60'), (.48, 'd9b384'), (.60, 'b8754a'), (.74, 'e0c79c'), (.88, 'a9623f'), (1, 'd2a274')]); fine = h.noise(lp, .55, 8, .68); rock = h.mix(h.mr(fine, .38, .68, 0, .55), rock, '8c6446', 'MULTIPLY')
        vs = h.m('MULTIPLY', c[1], h.mr(h.noise(h.map(lp, (.42, .42, .035)), 1.0, 5, .6), .36, .66)); rock = h.mix(h.m('MULTIPLY', vs, .8), rock, '46322a'); wob = h.n('ShaderNodeVectorMath', {0: h.map(lp, (.10, .10, .42)), 1: h.n('ShaderNodeVectorMath', {0: h.n('ShaderNodeTexNoise', {'Vector': lp, 'Scale': .16, 'Detail': 4.0}).outputs[1], 1: (1.5, 1.5, 1.1)}, operation='MULTIPLY').outputs[0]}, operation='ADD').outputs[0]; ck = h.vor(wob, 1.0, 'DISTANCE_TO_EDGE'); rock = h.mix(h.m('MULTIPLY', h.mr(ck, 0, .035, .5, 0), h.mr(h.noise(lp, .07, 3), .45, .62)), rock, '4c352a', 'MULTIPLY')
        cob = h.vor(lp, 2.1, 'DISTANCE_TO_EDGE'); big = h.noise(lp, .05, 5, .6); pv = h.mix(h.vor(lp, 2.1, out=1), 'a58b6a', 'c5ae8a'); pv = h.mix(h.mr(cob, 0, .09, .5, 0), pv, '7a6248'); q = h.xyz(lp); hyp = h.m('SQRT', h.m('ADD', h.m('MULTIPLY', q[0], q[0]), h.m('MULTIPLY', q[1], q[1]))); ia = h.m('SUBTRACT', hyp, 1 / .0045); iu = h.m('MULTIPLY', h.m('ARCTAN2', q[1], q[0]), 1 / .0045)
        sl = h.n('ShaderNodeTexBrick', {'Vector': h.comb(iu, ia), 'Color1': (0, 0, 0, 1), 'Color2': (1, 1, 1, 1), 'Mortar': (.5, .5, .5, 1), 'Scale': 1.0, 'Mortar Size': .035, 'Mortar Smooth': .2, 'Bias': 0.0, 'Brick Width': 1.5, 'Row Height': .95}); slab = h.mix(sl.outputs[0], '9d8869', 'c5b392'); slab = h.mix(h.m('MULTIPLY', sl.outputs[1], .7), slab, '6b5a46'); g_ = TAU / .0045 / 180; ln = lambda v: h.m('LESS_THAN', h.m('ABSOLUTE', h.m('SUBTRACT', h.m('PINGPONG', v, g_ / 2), 0.0)), .24); grid_ = h.m('MAXIMUM', ln(iu), ln(h.m('ADD', ia, 2.0))); mid_ = (7 + .690 * math.log(2) / .0045 - 10) / 2; edge = .690 * math.log(2) / .0045; near = lambda c_, w_: h.mr(h.m('ABSOLUTE', h.m('SUBTRACT', ia, c_)), w_ - .05, w_ + .05, 1, 0)
        pk = h.n('ShaderNodeSeparateColor', {0: h.vor(h.comb(iu, ia), 1 / 31.0, out=1)}).outputs[0]; walk = h.m('MAXIMUM', h.m('MAXIMUM', near(mid_, 2.6), near(edge - 4.8, 4.8)), h.m('GREATER_THAN', pk, .55)); pv = h.mix(walk, pv, slab); pv = h.mix(h.m('MULTIPLY', grid_, .75), pv, '7d6a54'); pv = h.mix(h.m('MULTIPLY', h.m('MAXIMUM', h.m('MAXIMUM', near(edge - 1.1, .16), near(edge - 8.6, .2)), h.m('MAXIMUM', near(mid_ - 2.5, .16), near(mid_ + 2.5, .16))), .8), pv, '5f5040'); rut = h.m('MAXIMUM', near(mid_ - .75, .13), near(mid_ + .75, .13)); pv = h.mix(h.m('MULTIPLY', rut, .4), pv, '6b563f', 'MULTIPLY')
        dust = h.mr(big, .40, .68); pv = h.mix(h.m('MULTIPLY', dust, .50), pv, 'c2a582'); pv = h.mix(h.mr(h.noise(lp, .22, 5, .7), .5, .8, 0, .5), pv, '8a6e50', 'MULTIPLY')
        col = h.mix(cl, pv, rock); gr = h.mr(h.m('ADD', c[2], h.m('MULTIPLY', h.m('SUBTRACT', h.noise(lp, .35, 6, .7), .5), .9)), .45, .62); col = h.mix(gr, col, h.ramp(h.noise(lp, .9, 4, .7), [(.3, '4d5529'), (.55, '73783c'), (.8, '9c9455')]))
        away = h.mr(h.n('ShaderNodeVectorMath', {0: h.n('ShaderNodeNewGeometry').outputs['True Normal'], 1: SUN}, operation='DOT_PRODUCT').outputs[1], -.10, .28, 1, 0); col = h.mix(h.m('MULTIPLY', h.m('MULTIPLY', away, cl), opens(h)), col, '8f9db4', 'MULTIPLY'); bh = h.n('ShaderNodeMix', {0: cl, 2: h.m('MULTIPLY', h.mr(cob, 0, .12), .05), 3: h.m('ADD', h.m('MULTIPLY', fine, .9), h.mr(ck, 0, .06, -.25, 0))}, data_type='FLOAT').outputs[0]; return h.pbr(col, .92, h.bump(bh, 1.0, 1.0, size=sz), spec=.15)
    @mat('river')
    def _(h):
        lp = h.att('lp', 'Vector'); c = h.n('ShaderNodeSeparateColor', {0: h.att('col', 'Color')}).outputs; t = time(h); sz = h.m('MULTIPLY', h.att('mr'), h.size()); flow = h.n('ShaderNodeVectorMath', {0: lp, 1: h.comb(h.m('MULTIPLY', t, -3.0), 0.0, h.m('MULTIPLY', t, .5))}, operation='ADD').outputs[0]
        w1 = h.noise(h.map(flow, (.16, .42, .3)), 1.0, 5, .62, .6); w2 = h.noise(flow, 1.3, 3, .6, .4); fm = h.noise(h.map(flow, (.22, .9, .6)), 1.3, 6, .72, .8); foam = h.mr(h.m('ADD', fm, h.m('SUBTRACT', h.m('MULTIPLY', c[0], .62), .5)), .34, .52)
        deep = h.mix(h.mr(h.noise(h.map(lp, (.03, .12, 1)), 1.0, 4), .3, .7), '1c4a42', '33796a'); deep = h.mix(c[1], deep, '5f9c84'); col = h.mix(h.m('MULTIPLY', foam, .92), deep, 'e9ede6'); bh = h.m('ADD', h.m('MULTIPLY', w1, .75), h.m('MULTIPLY', w2, .12)); nb = h.bump(bh, 1.0, .9, size=sz)
        hv, up, _ = glint(h); wind = h.mr(h.noise(h.map(flow, (.03, .075, 1)), 1.0, 3), .35, .65); cr = h.m('MAXIMUM', h.noise(h.map(flow, (1.5, 3.6, 1.6)), 1.0, 2, .5, .3), h.m('SUBTRACT', h.noise(h.map(flow, (.75, 1.9, 1.0)), 1.0, 2, .5, .3), .045)); th = h.m('SUBTRACT', .715, h.m('ADD', h.m('MULTIPLY', wind, .11), h.mr(up, .66, .86, -.03, .05, False))); sp = h.m('MULTIPLY', h.mr(h.m('SUBTRACT', cr, th), 0.0, .12), opens(h))
        return h.pbr(col, h.m('ADD', h.m('ADD', .07, h.m('MULTIPLY', foam, .6)), h.m('MULTIPLY', sp, .20)), lean(h, sp, nb, hv), spec=h.m('ADD', .5, h.m('MULTIPLY', opens(h), .4)))
    @mat('fall')
    def _(h):      # sheets of falling water; object space, z down the sheet, in metres
        o = h.obj(); t = time(h); x = h.xyz(o); s = h.comb(h.m('MULTIPLY', x[0], 1.5), h.m('MULTIPLY', x[1], .3), h.m('ADD', h.m('MULTIPLY', x[2], .16), h.m('MULTIPLY', t, 1.5))); q = h.noise(s, 1.0, 6, .68, .5); col = h.mix(h.mr(q, .34, .58), '6fa39b', 'f3f6f2'); e = h.att('rnd'); a = h.mr(h.m('ADD', q, h.m('MULTIPLY', e, .6)), .42, .58)
        return h.n('ShaderNodeMixShader', {0: a, 1: h.n('ShaderNodeBsdfTransparent').outputs[0], 2: h.thin(col, .35, .35)}).outputs[0]
    def vapour(name, col, dens, speed, sc):      # a card that faces the camera: x -1..1, z 0..1 up the plume
        @mat(name)
        def _(h):
            o = h.obj(); x = h.xyz(o); t = h.m('ADD', time(h), h.m('MULTIPLY', h.orn(), 50)); w = h.m('ADD', .10, h.m('MULTIPLY', h.m('POWER', x[2], .8), .62)); bend = h.m('MULTIPLY', h.m('SUBTRACT', h.noise(h.comb(h.m('MULTIPLY', h.orn(), 9), 0.0, h.m('SUBTRACT', h.m('MULTIPLY', x[2], 1.5), h.m('MULTIPLY', t, speed))), 1.0, 1), .5), h.m('MULTIPLY', x[2], .9))
            r = h.m('DIVIDE', h.m('ABSOLUTE', h.m('SUBTRACT', x[0], bend)), w); q = h.noise(h.comb(h.m('MULTIPLY', x[0], sc), h.m('MULTIPLY', h.orn(), 30), h.m('SUBTRACT', h.m('MULTIPLY', x[2], sc * 1.2), h.m('MULTIPLY', t, speed * sc))), 1.0, 5, .62, .7); body = h.mr(r, .25, 1.0, 1, 0); fade = h.m('MULTIPLY', h.mr(x[2], 0, .06), h.mr(x[2], .35, 1.0, 1, 0)); a = h.m('MULTIPLY', h.m('MULTIPLY', h.mr(h.m('ADD', q, h.m('MULTIPLY', body, .35)), .48, .85), h.m('MULTIPLY', body, fade)), dens)
            return h.n('ShaderNodeMixShader', {0: a, 1: h.n('ShaderNodeBsdfTransparent').outputs[0], 2: h.thin(srgb(col), .5, 1.0)}).outputs[0]
    vapour('smoke', 'b9afa3', .42, .22, 3.2); vapour('mist', 'eef2f0', .55, .3, 2.6)
    for name in ('smoke', 'mist', 'fall'):      # haze belongs on the solid part only, or the clear part of a card glows as a faint square
        t = M[name].node_tree; hz = next(n for n in t.nodes if n.type == 'GROUP' and n.node_tree == W.haze); end = hz.outputs[0].links[0].to_socket; mx = hz.inputs[0].links[0].from_node; solid = mx.inputs[2].links[0].from_socket; t.links.new(solid, hz.inputs[0]); t.links.new(hz.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], end)
    return M
