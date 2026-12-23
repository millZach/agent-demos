"""World 8 helper: materials. Sunlight is one hard lamp; glows are clear shells that only add light, so they never grey the black."""
from w1_mats import H
from base import *
import w8_kit as MP
DIR = os.path.join(ROOT, 'assets', 'w8'); SUN_DIR = (57, -72)
_a, _b = math.radians(SUN_DIR[0]), math.radians(SUN_DIR[1]); SUN = np.array([math.sin(_b) * math.sin(_a), -math.cos(_b) * math.sin(_a), math.cos(_a)])
L0, L1 = math.log(MP.R0), math.log(MP.R1)

def img(name, data=False):
    path = os.path.join(DIR, name + '.png')
    if not os.path.exists(path):      # a machine without the baked pictures makes them once
        import subprocess; print('  w8: baking', name, flush=True); job = 'clouds' if name.startswith('cloud') else 'galaxy' if name.startswith('galaxy') else 'moon' if name.startswith('moon') else name
        subprocess.run(['python3', os.path.join(HERE, 'w8_maps.py'), DIR, job], check=True)
    im = bpy.data.images.load(path, check_existing=True); im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; im.alpha_mode = 'CHANNEL_PACKED'; return im

class X(H):
    """H from world 1 plus what space needs."""
    def tex(s, name, v, data=False, ext='REPEAT', interp='Linear'): return s.n('ShaderNodeTexImage', {0: v}, image=img(name, data), extension=ext, interpolation=interp).outputs
    def val(s, W, key, v=0.0): q = s.n('ShaderNodeValue'); q.outputs[0].default_value = v; W.vals.setdefault(key, []).append(q); return q.outputs[0]
    def vm(s, op, a, b=(0, 0, 0)): q = s.n('ShaderNodeVectorMath', {0: a, 1: b}, operation=op).outputs; return q['Value'] if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE') else q[0]
    def geo(s): s.c.setdefault('geo', s.n('ShaderNodeNewGeometry').outputs); return s.c['geo']
    def facing(s): return s.m('ABSOLUTE', s.vm('DOT_PRODUCT', s.geo()['Normal'], s.geo()['Incoming']))       # 1 looking straight at the surface, 0 at the edge
    def sunny(s): return s.m('MULTIPLY', s.vm('DOT_PRODUCT', s.geo()['True Normal'], tuple(SUN)), s.m('SUBTRACT', 1.0, s.m('MULTIPLY', s.geo()['Backfacing'], 2.0)))      # Cycles turns the normal round on back faces; turn it back, or the night side glows
    def sph(s, spin=0.0):
        p = s.xyz(s.vm('NORMALIZE', s.obj())); return s.comb(s.m('ADD', s.m('ADD', s.m('DIVIDE', s.m('ARCTAN2', p[1], p[0]), TAU), .5), spin), s.m('ADD', s.m('DIVIDE', s.m('ARCSINE', p[2]), math.pi), .5))
    def scale(s, c, f): return s.mix(1.0, c, s.comb(f, f, f), 'MULTIPLY')
    def glow(s, col, st): return s.n('ShaderNodeAddShader', {0: s.n('ShaderNodeBsdfTransparent').outputs[0], 1: s.n('ShaderNodeEmission', {0: srgb(col) if isinstance(col, str) else col, 1: st}).outputs[0]}).outputs[0]
    def emit(s, col, st): return s.n('ShaderNodeEmission', {0: srgb(col) if isinstance(col, str) else col, 1: st}).outputs[0]
    def uvm(s): return s.att('uvm', 'Vector')
    def tint(s): return s.att('tint', kind='INSTANCER')
    def sun_o(s): return s.vm('NORMALIZE', s.n('ShaderNodeVectorTransform', {0: tuple(SUN)}, vector_type='VECTOR', convert_from='WORLD', convert_to='OBJECT').outputs[0])
    def planet_shadow(s, p):      # on a ring round a ball of radius 1: 0 where the ball hides the sun
        S_ = s.sun_o(); al = s.vm('DOT_PRODUCT', p, S_); pr = s.m('SQRT', s.m('MAXIMUM', s.m('SUBTRACT', s.vm('DOT_PRODUCT', p, p), s.m('MULTIPLY', al, al)), 0)); return s.m('MAXIMUM', s.mr(pr, .985, 1.012), s.m('GREATER_THAN', al, 0.0))
    def ring_shadow(s, row, ri, ro, deep=.86):      # on the ball: the ring's fine stripes of shade
        p = s.vm('NORMALIZE', s.obj()); S_ = s.sun_o(); pz, sz = s.xyz(p)[2], s.xyz(S_)[2]; t = s.m('DIVIDE', s.m('MULTIPLY', pz, -1.0), sz); h = s.xyz(s.vm('ADD', p, s.n('ShaderNodeVectorMath', {0: S_, 'Scale': t}, operation='SCALE').outputs[0])); r = s.m('SQRT', s.m('ADD', s.m('MULTIPLY', h[0], h[0]), s.m('MULTIPLY', h[1], h[1]))); q = s.m('DIVIDE', s.m('SUBTRACT', r, ri), ro - ri)
        a = s.tex('rings', s.comb(q, (row + .5) / 8), ext='CLIP')[1]; a = s.m('MULTIPLY', a, s.m('MULTIPLY', s.m('GREATER_THAN', t, 0.0), s.m('MULTIPLY', s.m('GREATER_THAN', q, 0.0), s.m('LESS_THAN', q, 1.0)))); return s.m('SUBTRACT', 1.0, s.m('MULTIPLY', a, deep))
    def sat(s, c, k): return s.n('ShaderNodeHueSaturation', {'Saturation': k, 'Color': c}).outputs[0]
    def seen(s): return s.n('ShaderNodeLightPath').outputs['Is Camera Ray']
    def mixs(s, f, a, b): return s.n('ShaderNodeMixShader', {0: f, 1: a, 2: b}).outputs[0]
    def box2(s, o):
        """Two flat coordinates on whichever side of a box the surface faces, in the part's own space."""
        nr = s.n('ShaderNodeVectorTransform', {0: s.geo()['True Normal']}, vector_type='NORMAL', convert_from='WORLD', convert_to='OBJECT').outputs[0]; a = s.xyz(s.vm('ABSOLUTE', nr)); p = s.xyz(o)
        fx = s.m('GREATER_THAN', a[0], s.m('MAXIMUM', a[1], a[2])); fz = s.m('GREATER_THAN', a[2], s.m('MAXIMUM', a[0], a[1])); u = s.m('ADD', s.m('MULTIPLY', p[0], s.m('SUBTRACT', 1, fx)), s.m('MULTIPLY', p[1], fx)); v = s.m('ADD', s.m('MULTIPLY', p[2], s.m('SUBTRACT', 1, fz)), s.m('MULTIPLY', p[1], fz)); return s.comb(u, v)

def make(W):
    M = W.M = {}; W.vals = {}
    def mat(name):
        def deco(f): M[name] = W.mat(name, lambda n: f(X(n))); return f
        return deco
    beat = lambda h: h.val(W, 'beat')
    # ---- hulls. det: panel lines per unit; parts are about 100 long, or 1 for the big rings and shells
    def plated(h, cols, det, rough=(.42, .66), metal=.12, wear=.22, spec=.42):
        o = h.obj(); r = h.rnd(); uv = h.box2(o); lines = h.n('ShaderNodeTexBrick', {'Vector': uv, 'Color1': (0, 0, 0, 1), 'Color2': (1, 1, 1, 1), 'Mortar': (.5, .5, .5, 1), 'Scale': det, 'Mortar Size': .018, 'Mortar Smooth': .1, 'Bias': 0.0, 'Brick Width': 1.0, 'Row Height': .42}, offset=.37, squash=1.6, squash_frequency=3)
        c = h.ramp(r, cols); c = h.mix(h.m('MULTIPLY', h.tint(), .30), c, 'd8cdb4', 'MULTIPLY'); pl = h.n('ShaderNodeSeparateColor', {0: lines.outputs[0]}).outputs[0]; c = h.scale(c, h.mr(pl, 0, 1, .93, 1.05)); c = h.mix(h.m('MULTIPLY', lines.outputs[1], .40), c, '1c1c20')
        st = h.mr(h.noise(h.map(o, (.10 * det, .55 * det, .55 * det)), 1.0, 4, .65), .50, .80); c = h.mix(h.m('MULTIPLY', st, wear), c, '4a443d', 'MULTIPLY'); bl = h.mr(h.noise(o, .16 * det, 4, .6), .52, .74); c = h.mix(h.m('MULTIPLY', bl, wear * .8), c, '8a8177', 'MULTIPLY')
        return h.pbr(c, h.mr(h.noise(o, .4 * det, 3), .3, .7, *rough), h.bump(h.m('SUBTRACT', 1.0, lines.outputs[1]), .035 / det), metal, spec)
    HULL = [(0, '7c7f83'), (.16, '8d8f90'), (.45, '9d9c98'), (.72, '93938f'), (.90, 'aca79b'), (.97, '74777c'), (1, 'bab4a6')]
    @mat('hull')
    def _(h): return plated(h, HULL, .62)
    @mat('hull1')
    def _(h): return plated(h, HULL, 62.0)
    @mat('accent')
    def _(h): return plated(h, [(0, '7a3a1e'), (.5, '94492a'), (1, 'a55a36')], .62, wear=.6)
    @mat('accent1')
    def _(h): return plated(h, [(0, '7a3a1e'), (.5, '94492a'), (1, 'a55a36')], 62.0, wear=.6)
    @mat('primer')
    def _(h): return h.pbr(h.ramp(h.rnd(), [(0, '6b3a24'), (.6, '8a5233'), (1, '9c6a48')]), .8, spec=.2)
    @mat('dark')
    def _(h): return h.pbr(h.mix(h.rnd(), '17181b', '2c2d30'), .6, metal=.3)
    @mat('metal')
    def _(h): return h.pbr(h.mix(h.rnd(), '55575b', '8b8a86'), .42, metal=.55, spec=.5)
    @mat('inner')
    def _(h): return h.pbr(h.mix(h.rnd(), '857c6c', 'b5aa95'), .55, metal=.25)
    for i, (a, b) in enumerate((('6b2f22', '8a4a36'), ('2f4650', '4a6672'), ('8d8260', 'a89c78'), ('6a6c6a', '8e908c'))): M[f'cargo{i}'] = W.mat(f'cargo{i}', lambda n, a=a, b=b: (lambda h: h.pbr(h.mix(h.mr(h.noise(h.obj(), .9, 4, .65), .45, .75, 0, .5), h.mix(h.rnd(), a, b), '4d443c', 'MULTIPLY'), .62, spec=.3))(X(n)))
    @mat('panel')
    def _(h):
        o = h.obj(); p = h.xyz(o); g = h.m('MINIMUM', *[h.m('PINGPONG', h.m('MULTIPLY', q, 1.7), .5) for q in p[:2]]); return h.pbr(h.mix(h.m('LESS_THAN', g, .05), h.mix(h.rnd(), '101b33', '1d2c4c'), '75736b'), .18, metal=.2, spec=.7, Coat_Weight=.6, Coat_Roughness=.06)
    @mat('ice')
    def _(h): o = h.obj(); return h.pbr(h.mix(h.noise(o, 1.4, 4, .6), h.mix(h.tint(), '8d8170', 'b3a48c'), h.mix(h.tint(), 'cfc3ad', 'e8e4da')), h.mr(h.noise(o, 3, 3), .3, .7, .35, .75), h.bump(h.noise(o, 1.1, 5, .65), .5), spec=.5)
    @mat('glass')
    def _(h): return h.pbr('0b0d11', .10, spec=.7)
    @mat('lit')
    def _(h): return h.emit(h.ramp(h.rnd(), [(0, 'ffb163'), (.6, 'ffd39a'), (1, 'e9efff')]), h.m('MULTIPLY', h.mr(h.rnd(), 0, 1, .5, 2.6), h.m('ADD', 1, h.m('MULTIPLY', beat(h), .25))))
    @mat('flood')
    def _(h): return h.emit('fff2dc', 9.0)
    @mat('throat')
    def _(h): return h.emit('bcd6ff', h.m('ADD', 9, h.m('MULTIPLY', beat(h), 4)))
    @mat('plume')
    def _(h):
        z = h.xyz(h.uvm())[0]; f = h.m('POWER', h.facing(), 1.7); a = h.m('POWER', h.m('SUBTRACT', 1, h.m('MINIMUM', z, 1.0)), 2.4); return h.glow(h.mix(h.m('POWER', z, .5), 'dbe9ff', '4f7fd6'), h.m('MULTIPLY', h.m('MULTIPLY', f, a), h.m('ADD', 2.1, h.m('MULTIPLY', beat(h), 1.0))))
    @mat('halo')
    def _(h): return h.glow('8fb4f2', h.m('MULTIPLY', h.m('POWER', h.facing(), 5.0), h.m('ADD', .20, h.m('MULTIPLY', beat(h), .10))))
    @mat('dome')
    def _(h): f = h.m('SUBTRACT', 1, h.facing()); return h.mixs(h.mr(f, .0, 1.0, .07, .55), h.n('ShaderNodeBsdfTransparent', {0: (.90, .95, .97, 1)}).outputs[0], h.n('ShaderNodeBsdfGlossy', {0: (.9, .95, 1, 1), 1: .04}).outputs[0])
    @mat('garden')
    def _(h): o = h.obj(); return h.pbr(h.ramp(h.noise(o, 2.2, 4, .7), [(.3, '2f4a26'), (.5, '54702f'), (.62, '93924f'), (.7, '3f6f70')]), .8, spec=.2)
    @mat('town')
    def _(h): return h.pbr(h.ramp(h.rnd(), [(0, 'b9b2a4'), (.5, 'd8d0bf'), (1, '8f8a82')]), .7, spec=.3)
    # ---- ground
    @mat('land')
    def _(h):
        t = h.tex('land', h.map(h.uvm(), (2.0, 1.0, 1.0))); w = t[1]; c = h.scale(h.sat(t[0], .62), .95); return h.pbr(c, h.mr(w, 0, 1, .85, .22), h.bump(h.m('MULTIPLY', h.n('ShaderNodeRGBToBW', {0: c}).outputs[0], h.m('SUBTRACT', 1, w)), .22), spec=h.mr(w, 0, 1, .2, .6))
    def stone(h, cols, sc, b=1.0):
        o = h.obj(); a = h.noise(o, 1.3 * sc, 6, .62); c = h.ramp(h.m('ADD', h.m('MULTIPLY', a, .8), h.m('MULTIPLY', h.orn(), .25)), cols); c = h.mix(h.mr(h.vor(o, 7 * sc), .0, .5, .45, 0), c, '2b2622', 'MULTIPLY'); cr = h.mr(h.vor(o, 4.5 * sc, 'SMOOTH_F1'), .08, .42); return h.pbr(c, .95, h.bump(h.m('ADD', h.m('MULTIPLY', h.noise(o, 5 * sc, 7, .68), .9), h.m('MULTIPLY', cr, .55)), .075 * b / sc), spec=.15)
    @mat('rock')
    def _(h): return stone(h, [(.25, '4a423b'), (.45, '6f6459'), (.62, '8b7c6c'), (.8, 'a99a87')], 1.0)
    @mat('rockbig')
    def _(h): return stone(h, [(.25, '4d443c'), (.45, '74685b'), (.62, '8f8070'), (.8, 'ac9d89')], 2.6, 1.2)
    def moon(cols):
        def f(h): v = h.sph(); b = h.tex('moon_bright', v, True)[0]; ht = h.tex('moon_height', v, True)[0]; o = h.obj(); c = h.ramp(h.m('ADD', b, h.m('MULTIPLY', h.m('SUBTRACT', h.noise(o, 14, 5, .6), .5), .16)), cols); return h.pbr(c, .95, h.bump(h.m('ADD', ht, h.m('MULTIPLY', h.noise(o, 60, 5, .65), .028)), .062), spec=.08)
        return f
    M['moon0'] = W.mat('moon0', lambda n: moon([(.15, '4b4845'), (.45, '7f7a73'), (.7, 'a8a298'), (.95, 'd8d3c9')])(X(n))); M['moon1'] = W.mat('moon1', lambda n: moon([(.15, '5a4334'), (.45, '8c6a50'), (.7, 'b08d6d'), (.95, 'dcc5a6')])(X(n)))
    def giant(tex, gain=1.0, ring=None, rim='a8bfe0'):
        def f(h):
            c = h.tex(tex, h.sph(h.val(W, 'spin')))[0]; e = h.m('POWER', h.m('SUBTRACT', 1, h.facing()), 3.0); c = h.scale(c, gain); c = h.mix(h.m('MULTIPLY', e, .55), c, rim); c = h.scale(c, h.ring_shadow(*ring)) if ring else c; return h.pbr(c, 1.0, spec=0.0)
        return f
    for k, g, rg in (('giant_rust', .92, (1, 1.32, 2.15)), ('giant_gold', .95, (2, 1.25, 1.85)), ('giant_slate', .95, (3, 1.5, 1.95))): M[k] = W.mat(k, lambda n, k=k, g=g, rg=rg: giant(k, g, rg)(X(n)))
    @mat('earth')
    def _(h):
        t = h.tex('earth', h.sph(h.val(W, 'spin'))); rgb = h.n('ShaderNodeSeparateColor', {0: t[0]}).outputs; sea = h.mr(h.m('SUBTRACT', rgb[2], rgb[0]), .03, .08); night = h.mr(h.sunny(), .06, -.10); c = h.mix(h.m('MULTIPLY', h.m('POWER', h.m('SUBTRACT', 1, h.facing()), 3.0), .6), t[0], '9fc0ea')
        return h.n('ShaderNodeAddShader', {0: h.pbr(c, h.mr(sea, 0, 1, .95, .28), spec=h.mr(sea, 0, 1, .05, .5)), 1: h.emit('ffc98c', h.m('MULTIPLY', h.m('MULTIPLY', h.m('MULTIPLY', h.m('POWER', t[1], 1.6), h.mr(h.noise(h.obj(), 64, 4, .75), .50, .66)), night), 1.25))}).outputs[0]
    def air(col, st):      # a thin glow on the sunlit edge
        def f(h): x = h.facing(); a = h.m('MULTIPLY', h.mr(x, 0.0, .15), h.mr(x, .52, .13)); return h.glow(col, h.m('MULTIPLY', h.m('MULTIPLY', a, h.mr(h.sunny(), -.22, .5)), st))
        return f
    M['air_blue'] = W.mat('air_blue', lambda n: air('7fa8e8', .55)(X(n))); M['air_tan'] = W.mat('air_tan', lambda n: air('b9c4dc', .34)(X(n)))
    # ---- rings: alpha and colour by distance from the planet
    def ring(row, ri, ro, hero=False):
        def f(h):
            o = h.obj(); p = h.xyz(o); r = h.m('SQRT', h.m('ADD', h.m('MULTIPLY', p[0], p[0]), h.m('MULTIPLY', p[1], p[1])))
            if hero:      # ripples on the gap edges, trailing away from each shepherd moon
                an = h.m('ARCTAN2', p[1], p[0])
                for rr, a0, amp in W.shep: q = h.m('FRACT', h.m('DIVIDE', h.m('SUBTRACT', an, a0), TAU)); wv = h.m('MULTIPLY', h.m('SINE', h.m('MULTIPLY', q, 260.0)), h.m('EXPONENT', h.m('MULTIPLY', q, -13.0))); nr = h.mr(h.m('ABSOLUTE', h.m('SUBTRACT', r, rr)), .022, .004); r = h.m('ADD', r, h.m('MULTIPLY', h.m('MULTIPLY', wv, nr), amp))
            t = h.m('DIVIDE', h.m('SUBTRACT', r, ri), ro - ri); tx = h.tex('rings', h.comb(t, (row + .5) / 8), ext='CLIP'); a = tx[1]; c = tx[0]
            if hero: g = h.noise(o, 520, 4, .75); a = h.m('MULTIPLY', a, h.mr(g, .30, .62, .62, 1.0)); c = h.scale(c, h.mr(g, .3, .7, .72, 1.22)); cl = h.noise(h.comb(h.m('MULTIPLY', r, 90), h.m('MULTIPLY', h.m('ARCTAN2', p[1], p[0]), 5)), 1.0, 5, .6); c = h.scale(c, h.mr(cl, .3, .7, .82, 1.14))
            a = h.m('MULTIPLY', a, h.m('MULTIPLY', h.m('GREATER_THAN', t, 0.0), h.m('LESS_THAN', t, 1.0))); c = c if hero else h.scale(c, h.planet_shadow(o)); s = h.mixs(.22, h.n('ShaderNodeBsdfDiffuse', {0: c}).outputs[0], h.n('ShaderNodeBsdfTranslucent', {0: c}).outputs[0]); return a, s
        return f
    W.ringmat = lambda name, *k, **kw: M.setdefault(name, W.mat(name, lambda n: ring(*k, **kw)(X(n))))
    # ---- the sun of the half-built shell
    @mat('star')      # what the camera sees keeps its grain; what lights the shell is stronger
    def _(h): o = h.obj(); x = h.facing(); g = h.mr(h.noise(o, 9, 5, .6), .3, .7, .86, 1.1); gr = h.mr(h.vor(o, 26, 'SMOOTH_F1'), .05, .55, 1.16, .74); spots = h.mr(h.noise(o, 3.2, 4, .6), .64, .72, 1.0, .42); see = h.m('MULTIPLY', h.m('MULTIPLY', h.m('MULTIPLY', gr, spots), h.mr(x, 0, 1, .34, 1.0)), 2.5); return h.emit(h.mix(h.m('POWER', x, .6), 'ff9d52', 'ffe6c4'), h.m('MULTIPLY', h.m('ADD', 1, h.m('MULTIPLY', beat(h), .15)), h.m('ADD', h.m('MULTIPLY', h.seen(), see), h.m('MULTIPLY', h.m('SUBTRACT', 1, h.seen()), h.m('MULTIPLY', g, 5.0)))))
    M['star'].cycles.emission_sampling = 'FRONT'
    @mat('corona')
    def _(h): x = h.facing(); return h.glow('ffc07c', h.m('ADD', h.m('MULTIPLY', h.m('POWER', x, 9.0), .9), h.m('MULTIPLY', h.m('POWER', x, 3.0), .10)))
    # ---- the galaxy
    def polar(h):
        p = h.xyz(h.obj()); r = h.m('SQRT', h.m('ADD', h.m('MULTIPLY', p[0], p[0]), h.m('MULTIPLY', p[1], p[1]))); lr = h.m('LOGARITHM', h.m('MAXIMUM', r, 1e-4), math.e); return r, lr, h.comb(h.m('DIVIDE', h.m('ARCTAN2', p[1], p[0]), TAU), h.m('DIVIDE', h.m('SUBTRACT', h.m('MINIMUM', h.m('MAXIMUM', lr, L0 + .004), L1 - .004), L0), L1 - L0))
    def near(h, lr, floor):      # once we are inside, only the far arms stay bright; the floor under us sinks to 'floor'
        x = h.mr(h.m('SUBTRACT', lr, h.val(W, 'lnd', 3.7)), math.log(1.1), math.log(4.2)); g = h.m('ADD', floor, h.m('MULTIPLY', x, h.m('SUBTRACT', h.val(W, 'far', 1.0), floor))); k = h.val(W, 'inside'); return h.m('ADD', h.m('MULTIPLY', h.m('SUBTRACT', 1, k), 1.0), h.m('MULTIPLY', k, g))
    @mat('stars')
    def _(h):
        r, lr, v = polar(h); c = h.tex('galaxy_stars', v)[0]; c = h.mix(h.mr(r, .62, 1.5, .94, 0), c, (.40, .29, .17, 1)); c = h.mix(h.m('MAXIMUM', h.val(W, 'inside'), .55), c, h.scale(h.sat(h.mix(1.0, c, c, 'MULTIPLY'), .60), 2.1)); c = h.mix(h.mr(r, 4.0, 13.0), c, (.86, .97, 1.16, 1), 'MULTIPLY'); pr = h.m('ADD', h.m('MULTIPLY', h.m('EXPONENT', h.m('DIVIDE', r, -13.0)), 1.75), h.m('MULTIPLY', h.m('EXPONENT', h.m('MULTIPLY', h.m('POWER', h.m('DIVIDE', r, 1.3), .8), -1.0)), h.m('SUBTRACT', 3.2, h.m('MULTIPLY', h.val(W, 'inside'), 2.9)))); pr = h.m('MULTIPLY', pr, h.mr(r, 25.0, 36.5, 1, 0))
        return h.glow(c, h.m('MULTIPLY', h.m('MULTIPLY', pr, 3.0), h.m('MULTIPLY', near(h, lr, h.val(W, 'floor', .07)), 1.15)))
    @mat('dust')
    def _(h):
        r, lr, v = polar(h); t = h.m('MULTIPLY', h.tex('galaxy_dust', v, True)[0], 4.0); t = h.m('MULTIPLY', h.m('MULTIPLY', t, near(h, lr, .05)), h.mr(r, 22.0, 36.0, 1, 0)); c = h.comb(*[h.m('EXPONENT', h.m('MULTIPLY', t, -q)) for q in (.80, 1.10, 1.50)])
        return h.n('ShaderNodeAddShader', {0: h.n('ShaderNodeBsdfTransparent', {0: c}).outputs[0], 1: h.emit('5b3b28', h.m('MULTIPLY', h.m('SUBTRACT', 1, h.m('EXPONENT', h.m('MULTIPLY', t, -.8))), .045))}).outputs[0]
    @mat('core')
    def _(h): x = h.facing(); return h.glow('ffd7a0', h.m('MULTIPLY', h.val(W, 'core', 1.0), h.m('ADD', h.m('MULTIPLY', h.m('POWER', x, 14.0), 1.5), h.m('MULTIPLY', h.m('POWER', x, 3.5), .20))))
    @mat('spark')
    def _(h): return h.emit(h.ramp(h.m('FRACT', h.tint()), [(0, 'ffc489'), (.25, 'ffe7c9'), (.5, 'f4f3f5'), (.75, 'cfdcf8'), (1, 'a9c2f5')]), h.m('MULTIPLY', h.m('MULTIPLY', h.m('FLOOR', h.tint()), .22), h.val(W, 'spark', 1.0)))
    for k in range(4): M[f'cloud{k}'] = W.mat(f'cloud{k}', lambda n, k=k: (lambda h: (lambda t: (h.m('MULTIPLY', h.m('MULTIPLY', t[1], h.tint()), .50), h.emit(t[0], .05)))(h.tex(f'cloud{k}', h.uvm(), ext='CLIP')))(X(n)))
    @mat('far')
    def _(h): return h.glow(h.tex('far', h.uvm(), ext='CLIP')[0], h.m('MULTIPLY', h.tint(), 1.5))
    @mat('back')
    def _(h):      # black sky: stars of many sizes, a breath of distant light
        d = h.vm('NORMALIZE', h.obj()); st = 0.0
        for sc, rad, gain, thr in ((46, .052, 5.0, .55), (118, .085, 2.2, .62), (230, .125, .9, .50)): v = h.n('ShaderNodeTexVoronoi', {'Vector': d, 'Scale': sc}, feature='F1').outputs; q = h.n('ShaderNodeSeparateColor', {0: v[1]}).outputs; b = h.m('POWER', h.mr(q[0], thr, 1.0, 0, 1, False), 4.0); s = h.m('MULTIPLY', h.m('MULTIPLY', h.mr(v[0], rad, rad * .25), b), gain); st = s if st == 0.0 else h.m('ADD', st, s)
        hz = h.m('MULTIPLY', h.m('POWER', h.mr(h.noise(d, 2.1, 5, .6, 1.2), .42, .85), 2.0), .010); col = h.ramp(h.noise(d, 60, 1), [(.3, 'ffd9b0'), (.5, 'ffffff'), (.7, 'bcd0ff')]); a = h.n('ShaderNodeAddShader', {0: h.emit(col, st), 1: h.emit('6b6f86', hz)}).outputs[0]
        return h.mixs(h.geo()['Backfacing'], h.n('ShaderNodeBsdfTransparent').outputs[0], a)
    @mat('sand')
    def _(h):      # stand-in for the planet's own surface until world 1 is loaded; from behind it is clear, so it never shades what is inside
        o = h.obj(); p = h.xyz(o); a = h.m('ADD', h.m('ARCTAN2', p[1], p[0]), h.m('MULTIPLY', h.m('LOGARITHM', h.m('ADD', h.m('SQRT', h.m('ADD', h.m('MULTIPLY', p[0], p[0]), h.m('MULTIPLY', p[1], p[1]))), .05), math.e), -2.6)); riv = h.mr(h.m('ABSOLUTE', h.m('ADD', h.m('SINE', a), h.m('MULTIPLY', h.m('SUBTRACT', h.noise(o, 5, 5), .5), 1.2))), .10, .04); c = h.ramp(h.noise(o, 3, 7, .6), [(.3, '8f6544'), (.5, 'b98a5e'), (.7, 'd4b184')]); c = h.mix(riv, c, '2f7f80'); return h.mixs(h.geo()['Backfacing'], h.pbr(c, .9, spec=.1), h.n('ShaderNodeBsdfTransparent').outputs[0])
    return M

def emit(W, name, p, remap=None, proto=True, smooth_all=None):
    """Turn a w8_kit part into a mesh object."""
    names = []; [names.append(q) for q in [(remap or {}).get(b[2], b[2]) for b in p.b] if q not in names]; V = np.concatenate([b[0] for b in p.b]).astype('f4'); n0 = np.cumsum([0] + [len(b[0]) for b in p.b])
    ln = np.concatenate([np.full(len(b[1]), b[1].shape[1]) for b in p.b]); fl = np.concatenate([(b[1] + o).ravel() for b, o in zip(p.b, n0)]); mi = np.concatenate([np.full(len(b[1]), names.index((remap or {}).get(b[2], b[2]))) for b in p.b]); sh = np.concatenate([np.full(len(b[1]), not b[3]) for b in p.b]); rn = np.concatenate([b[4] for b in p.b]).astype('f4')
    me = bpy.data.meshes.new(f'W8_{name}'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(len(fl)); me.loops.foreach_set('vertex_index', fl.astype('i4')); me.polygons.add(len(ln)); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(ln)[:-1]].astype('i4')); me.polygons.foreach_set('material_index', mi.astype('i4')); me.attributes.new('rnd', 'FLOAT', 'FACE').data.foreach_set('value', rn)
    if any(b[5] is not None for b in p.b): uv = np.concatenate([np.zeros((len(b[0]), 3)) if b[5] is None else b[5] for b in p.b]).astype('f4'); me.attributes.new('uvm', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.ascontiguousarray(uv).ravel())
    me.update(calc_edges=True); me.shade_smooth()
    if sh.any(): (me.attributes.get('sharp_face') or me.attributes.new('sharp_face', 'BOOLEAN', 'FACE')).data.foreach_set('value', sh)
    for k in names: me.materials.append(W.M[k])
    me.update(); W.polys = getattr(W, 'polys', 0) + len(ln); ob = bpy.data.objects.new(me.name, me)
    if proto: W.lib.objects.link(ob); return ob
    return W.link(ob)
