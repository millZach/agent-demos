"""Materials of the landmark buildings. All read the vertex colour 'gr' = (along the grain, y, z, tint)."""
import bpy
from kit import *

def _base(n):
    a = n('ShaderNodeAttribute', attribute_name='gr', attribute_type='GEOMETRY'); it = n.attr('tint', 'INSTANCER'); t = n.math('FRACT', n.math('MULTIPLY_ADD', it, 3.7, a.outputs['Alpha'])); return a.outputs['Vector'], t, it
def _obj(n, it):
    """Object position, shifted per copy so copies do not carry the same stains."""
    return n('ShaderNodeVectorMath', {0: n('ShaderNodeTexCoord').outputs['Object'], 1: n('ShaderNodeCombineXYZ', {0: n.math('MULTIPLY', it, 57.0), 1: n.math('MULTIPLY', it, 31.0)}).outputs[0]}, operation='ADD').outputs[0]
def _map(n, v, sc): return n('ShaderNodeVectorMath', {0: v, 1: sc}, operation='MULTIPLY').outputs[0]
def _noise(n, v, scale=1.0, detail=3.0, rough=.55): return n('ShaderNodeTexNoise', {'Vector': v, 'Scale': scale, 'Detail': detail, 'Roughness': rough}).outputs[0]
def _step(n, v, a, b): return n('ShaderNodeMapRange', {0: v, 1: a, 2: b}, interpolation_type='SMOOTHSTEP').outputs[0]
def _bump(n, h, strength=.4, dist=.02): return n('ShaderNodeBump', {'Height': h, 'Strength': strength, 'Distance': dist}).outputs[0]
def _bsdf(n, col, rough=.7, metal=0.0, normal=None, spec=.5, **k):
    d = {'Base Color': col, 'Roughness': rough, 'Metallic': metal, 'Specular IOR Level': spec, **k}
    if normal is not None: d['Normal'] = normal
    return n('ShaderNodeBsdfPrincipled', d)
def _shade(n, col, f):
    """Multiply a colour by a grey value."""
    return n('ShaderNodeVectorMath', {0: col[:3] if isinstance(col, tuple) else col, 3: f}, operation='SCALE').outputs[0]
def _mult(n, t, lo, hi): return n('ShaderNodeMapRange', {0: t, 1: 0.0, 2: 1.0, 3: lo, 4: hi}).outputs[0]

def tile(joint):
    def f(n):
        g, t, it = _base(n); s = n('ShaderNodeSeparateXYZ', {0: g}); row, c, kind = s.outputs; ob = _obj(n, it); cell = n('ShaderNodeCombineXYZ', {0: n.math('ROUND', row), 1: n.math('FLOOR', c), 2: n.math('MULTIPLY', it, 91.0)}).outputs[0]; v = n('ShaderNodeTexWhiteNoise', {'Vector': cell}, noise_dimensions='3D').outputs[0]
        big = _noise(n, ob, .22, 3); fine = _noise(n, ob, 5.0, 3, .65); col = n.ramp(v, [(0, '6b6c6a'), (.35, '777874'), (.7, '83827d'), (.93, '918f86'), (1, 'a19c8d')]); col = n.mix(n.math('MULTIPLY', _step(n, big, .46, .70), .55), col, srgb('8b8879'))
        moss = n.math('MULTIPLY', _step(n, n.math('MULTIPLY_ADD', fine, .45, n.math('MULTIPLY', big, .62)), .55, .66), n.math('MULTIPLY_ADD', kind, -.45, .75)); col = n.mix(n('ShaderNodeClamp', {0: moss}).outputs[0], col, srgb('57583a')); col = _shade(n, col, n.math('MULTIPLY', _mult(n, fine, .80, 1.20), n.math('SUBTRACT', 1.0, n.math('MULTIPLY', n.math('LESS_THAN', kind, .5), .42))))       # the flat tiles lie in the shade of the round ones, so the rows read from afar
        if joint:                                                          # white lime worked over the joints of the round tiles, partly washed off
            fr = n.math('FRACT', c); m = n.math('MULTIPLY', n.math('LESS_THAN', fr, .20), n.math('COMPARE', kind, 1.0, .3)); m = n.math('MULTIPLY', m, _step(n, _noise(n, ob, 1.6, 2), .34, .52)); far = n.math('MULTIPLY', n.math('COMPARE', kind, 2.0, .3), .10); col = n.mix(n.math('MULTIPLY', n.math('ADD', m, far), .85), col, srgb('c9c1b0'))
        return _bsdf(n, col, n.math('MULTIPLY_ADD', fine, .30, .42), normal=_bump(n, fine, .25, .012), spec=.32)
    return f
def ridge(n):
    g, t, it = _base(n); s = n('ShaderNodeSeparateXYZ', {0: g}); ob = _obj(n, it); fine = _noise(n, ob, 5.0, 3, .65); big = _noise(n, ob, .5, 2); blk = n('ShaderNodeCombineXYZ', {0: n.math('FLOOR', n.math('MULTIPLY_ADD', s.outputs[0], 2.3, n.math('MULTIPLY', n.math('FLOOR', n.math('MULTIPLY', s.outputs[2], 17.0)), .37))), 1: n.math('FLOOR', n.math('MULTIPLY', s.outputs[2], 17.0))}).outputs[0]; v = n('ShaderNodeTexWhiteNoise', {'Vector': blk}, noise_dimensions='3D').outputs[0]
    col = n.ramp(v, [(0, '43484b'), (.5, '4b5053'), (1, '55595a')]); col = n.mix(n.math('MULTIPLY', _step(n, big, .5, .7), .5), col, srgb('6b6a61')); gap = n.math('LESS_THAN', n.math('FRACT', n.math('MULTIPLY', s.outputs[2], 17.0)), .26); col = n.mix(n.math('MULTIPLY', gap, .72), col, srgb('1f2124')); return _bsdf(n, _shade(n, col, _mult(n, fine, .65, 1.35)), n.math('MULTIPLY_ADD', fine, .3, .35), normal=_bump(n, fine, .3, .012))
def disc(n): g, t, it = _base(n); ob = _obj(n, it); f = _noise(n, ob, 4.0, 3, .65); return _bsdf(n, _shade(n, n.ramp(t, [(0, '54595c'), (.6, '6d7274'), (1, '8b8b82')]), _mult(n, f, .6, 1.4)), .5, normal=_bump(n, f, .2, .01))
def plaster(base='e8e0cf', stain='a89a80', amt=.55):
    def f(n):
        g, t, it = _base(n); ob = _obj(n, it); st = _noise(n, _map(n, ob, (1.7, 1.7, .10)), 1.0, 4, .6); cl = _noise(n, ob, .55, 4, .6); fi = _noise(n, ob, 9.0, 3, .6); d = n.math('MULTIPLY', _step(n, n.math('ADD', n.math('MULTIPLY', st, .6), n.math('MULTIPLY', cl, .5)), .50, .74), amt); col = n.mix(d, srgb(base), srgb(stain)); col = n.mix(n.math('MULTIPLY', _step(n, _noise(n, ob, 2.3, 5, .7), .66, .74), .35), col, srgb('8d8168'))
        return _bsdf(n, _shade(n, col, _mult(n, fi, .90, 1.08)), .85, normal=_bump(n, fi, .18, .01), spec=.25)
    return f
def wood(dark, mid, light, worn=None, rough=.62, wear=.35, fade=.12):
    """Timber with grain along the piece. worn = colour that shows where paint has gone."""
    def f(n):
        g, t, it = _base(n); ob = _obj(n, it); a = _noise(n, _map(n, g, (.55, 11, 11)), 1.0, 4, .62); b = _noise(n, _map(n, g, (2.2, 60, 60)), 1.0, 2, .6); big = _noise(n, ob, .8, 3); k = n.math('ADD', n.math('MULTIPLY', a, .72), n.math('MULTIPLY', b, .28)); col = n.ramp(k, [(.28, dark), (.5, mid), (.74, light)]); col = _shade(n, col, _mult(n, t, .72, 1.24)); col = _shade(n, col, _mult(n, big, .74, 1.24))
        if worn: m = n.math('MULTIPLY', _step(n, n.math('ADD', n.math('MULTIPLY', a, .55), n.math('MULTIPLY', _noise(n, ob, 2.6, 4, .65), .5)), .56, .68), wear); col = n.mix(m, col, srgb(worn)); col = n.mix(n.math('MULTIPLY', _step(n, _noise(n, _map(n, ob, (1.2, 1.2, .25)), 1.0, 3), .52, .75), fade * 2.4), col, srgb('c98a6c'))
        return _bsdf(n, col, n.math('MULTIPLY_ADD', k, .3, rough - .15), normal=_bump(n, k, .35, .012))
    return f
def vermilion(n): return wood('54251b', '8e4736', 'a86b54', '6b584b', .62, .73, .19)(n)
def water_vermilion(n):
    """The gate in the lake: paint above, dark weed and a pale tide line at the water."""
    g, t, it = _base(n); ob = _obj(n, it); a = _noise(n, _map(n, g, (.5, 7, 7)), 1.0, 5, .62); b = _noise(n, _map(n, g, (1.6, 42, 42)), 1.0, 2, .6); k = n.math('ADD', n.math('MULTIPLY', a, .7), n.math('MULTIPLY', b, .3)); big = _noise(n, _map(n, ob, (.9, .9, .28)), 1.0, 4, .6); med = _noise(n, ob, 3.2, 5, .68); ck = _noise(n, _map(n, g, (.22, 5.5, 5.5)), 1.0, 3, .5); crack = n.math('MULTIPLY', _step(n, n.math('ABSOLUTE', n.math('SUBTRACT', ck, .5)), .016, .004), _step(n, _noise(n, _map(n, g, (.45, 1.3, 1.3)), 1.0, 2), .46, .58))      # long drying cracks along the grain
    col = n.ramp(k, [(.26, '4d2118'), (.42, '783a2c'), (.56, '914d3c'), (.76, 'ab735c')]); col = _shade(n, col, _mult(n, t, .80, 1.18)); col = n.mix(n.math('MULTIPLY', _step(n, big, .46, .70), .55), col, srgb('b98468')); col = n.mix(n.math('MULTIPLY', _step(n, n.math('ADD', n.math('MULTIPLY', a, .55), n.math('MULTIPLY', med, .5)), .55, .66), .75), col, srgb('5d483b')); col = n.mix(n.math('MULTIPLY', crack, .82), col, srgb('1f1410'))
    z = n('ShaderNodeSeparateXYZ', {0: n('ShaderNodeNewGeometry').outputs['Position']}).outputs[2]; h = n.math('ADD', z, n.math('MULTIPLY', n.math('SUBTRACT', med, .5), 1.5)); h = n.math('ADD', h, n.math('MULTIPLY', n.math('SUBTRACT', big, .5), 1.2)); soak = _step(n, h, 11.4, 9.3); col = n.mix(n.math('MULTIPLY', soak, .72), col, srgb('4a2f24')); weed = _step(n, h, 9.35, 8.75); col = n.mix(weed, col, n.mix(_step(n, med, .42, .6), srgb('23241a'), srgb('3f4427'))); salt = n.math('MULTIPLY', n.math('MULTIPLY', _step(n, h, 9.0, 9.35), _step(n, h, 10.0, 9.5)), _step(n, med, .47, .62)); col = n.mix(n.math('MULTIPLY', salt, .8), col, srgb('a79c86'))
    return _bsdf(n, col, n('ShaderNodeMix', {0: weed, 2: .55, 3: .28}).outputs[0], normal=_bump(n, n.math('SUBTRACT', n.math('ADD', k, n.math('MULTIPLY', n.math('MULTIPLY', soak, med), 1.4)), n.math('MULTIPLY', crack, 1.6)), .6, .035))
def ishi(n):
    """Stone walls: gr.z is 0 in the joints and 1 on the face, tint is per stone."""
    g, t, it = _base(n); ob = _obj(n, it); s = n('ShaderNodeSeparateXYZ', {0: g}); f = _noise(n, ob, 3.5, 6, .68); big = _noise(n, ob, .16, 3); col = n.ramp(t, [(0, '5e5e59'), (.25, '7f7d74'), (.5, '6d6c66'), (.72, '8c887d'), (.9, '78756b'), (1, '9b968a')]); col = _shade(n, col, _mult(n, f, .70, 1.30)); col = n.mix(n.math('MULTIPLY', _step(n, n.math('ADD', n.math('MULTIPLY', f, .5), n.math('MULTIPLY', big, .6)), .60, .76), .5), col, srgb('4c5030')); col = _shade(n, col, _mult(n, n.math('POWER', s.outputs[2], 1.25), .11, 1.0)); st = _noise(n, _map(n, ob, (.7, .7, .07)), 1.0, 3); col = n.mix(n.math('MULTIPLY', _step(n, st, .54, .72), .38), col, srgb('4a4740')); return _bsdf(n, col, .88, normal=_bump(n, f, .7, .05), spec=.3)
def ashlar(n):
    g, t, it = _base(n); ob = _obj(n, it); f = _noise(n, ob, 4.5, 6, .7); sp = _noise(n, ob, 60.0, 2, .7); big = _noise(n, ob, .7, 3); col = n.ramp(t, [(0, '736e64'), (.5, '8e877a'), (1, 'a39b8b')]); col = _shade(n, col, _mult(n, f, .62, 1.36)); col = _shade(n, col, _mult(n, sp, .75, 1.25)); up = n('ShaderNodeSeparateXYZ', {0: n('ShaderNodeNewGeometry').outputs['Normal']}).outputs[2]; m = n.math('MULTIPLY', _step(n, n.math('ADD', n.math('MULTIPLY', big, .55), n.math('MULTIPLY', f, .5)), .50, .64), n.math('MULTIPLY_ADD', up, .35, .4)); col = n.mix(n('ShaderNodeClamp', {0: m}).outputs[0], col, srgb('535733')); return _bsdf(n, col, .86, normal=_bump(n, f, .5, .02), spec=.3)
def bronze(n): g, t, it = _base(n); ob = _obj(n, it); f = _noise(n, ob, 6.0, 4, .65); v = _step(n, f, .40, .62); return _bsdf(n, _shade(n, n.mix(v, srgb('5b452c'), srgb('5f8576')), _mult(n, t, .75, 1.2)), n('ShaderNodeMix', {0: v, 2: .38, 3: .72}).outputs[0], n.math('SUBTRACT', 1.0, n.math('MULTIPLY', v, .75)), _bump(n, f, .3, .01))
def gold(n): g, t, it = _base(n); ob = _obj(n, it); f = _noise(n, ob, 7.0, 4, .65); return _bsdf(n, n.mix(_step(n, f, .42, .66), srgb('d9a94a'), srgb('8a6630')), n.math('MULTIPLY_ADD', f, .35, .18), 1.0, _bump(n, f, .25, .01))
def scales(n):
    """Gilded fish scales: gr = (along the body, round the body, -)."""
    g, t, it = _base(n); s = n('ShaderNodeSeparateXYZ', {0: g}); u, v = n.math('MULTIPLY', s.outputs[0], 9.0), n.math('MULTIPLY', s.outputs[1], 14.0); r = n.math('FLOOR', u); q = n.math('ADD', v, n.math('MULTIPLY', n.math('MODULO', r, 2.0), .5)); x = n.math('SUBTRACT', n.math('FRACT', q), .5); y = n.math('FRACT', u); d = n.math('SQRT', n.math('ADD', n.math('MULTIPLY', x, x), n.math('MULTIPLY', y, n.math('MULTIPLY', y, .55)))); h = _step(n, d, .62, .30); f = _noise(n, _obj(n, it), 7.0, 3); return _bsdf(n, _shade(n, n.mix(h, srgb('7d5a28'), srgb('dcae52')), _mult(n, f, .75, 1.2)), .30, 1.0, _bump(n, h, .8, .03))
def paper(e):
    def f(n): g, t, it = _base(n); ob = _obj(n, it); f = _noise(n, ob, 1.2, 2); c = n.mix(f, srgb('f08a3c'), srgb('f7b066')); core = n.math('POWER', n.math('SUBTRACT', 1.0, n('ShaderNodeLayerWeight', {0: .5}).outputs[1]), 1.5); return n('ShaderNodeAddShader', {0: _bsdf(n, srgb('cbb087'), .85), 1: n('ShaderNodeEmission', {0: c, 1: n.math('MULTIPLY', _mult(n, t, e * .55, e * 1.25), _mult(n, core, .30, 1.0))})})
    return f
def rope(n):
    """Twisted straw: strands wind round the rope."""
    g, t, it = _base(n); s = n('ShaderNodeSeparateXYZ', {0: g}); an = n.math('ARCTAN2', s.outputs[2], s.outputs[1]); w = n.math('MULTIPLY_ADD', n.math('SINE', n.math('MULTIPLY_ADD', s.outputs[0], 26.0, n.math('MULTIPLY', an, 2.0))), .5, .5); f = _noise(n, _map(n, g, (8, 60, 60)), 1.0, 3); return _bsdf(n, _shade(n, n.mix(w, srgb('5e503a'), srgb('a39371')), _mult(n, f, .7, 1.3)), .95, normal=_bump(n, w, .7, .02), spec=.2)
def bark(n):
    """Cypress-bark roofs: thin layers, brown grey, some moss."""
    g, t, it = _base(n); ob = _obj(n, it); a = _noise(n, _map(n, g, (3.0, 26, 3.0)), 1.0, 4, .65); b = _noise(n, ob, .9, 4, .6); col = n.ramp(a, [(.3, '2e251e'), (.55, '55463a'), (.75, '75675a')]); col = n.mix(n.math('MULTIPLY', _step(n, b, .52, .68), .55), col, srgb('56592f')); return _bsdf(n, col, .88, normal=_bump(n, a, .6, .03), spec=.2)
def banner(base, mark):
    """Hanging cloth with a plain crest (a ring with three bars) and a band at the foot; light shines through it. gr = (down from the top, across, -)."""
    def f(n):
        g, t, it = _base(n); s = n('ShaderNodeSeparateXYZ', {0: g}); v, u = s.outputs[0], s.outputs[1]; r = n.math('SQRT', n.math('ADD', n.math('MULTIPLY', u, u), n.math('POWER', n.math('SUBTRACT', v, 1.0), 2.0))); ring = n.math('MULTIPLY', n.math('LESS_THAN', r, .46), n.math('GREATER_THAN', r, .35)); m = n.math('MAXIMUM', n.math('MAXIMUM', ring, n.math('MULTIPLY', n.math('LESS_THAN', r, .40), n.math('MAXIMUM', n.math('LESS_THAN', n.math('ABSOLUTE', n.math('SUBTRACT', v, 1.0)), .055), n.math('COMPARE', n.math('ABSOLUTE', n.math('SUBTRACT', v, 1.0)), .205, .05)))), n.math('MULTIPLY', n.math('GREATER_THAN', v, 3.55), n.math('LESS_THAN', v, 4.1)))
        w = _noise(n, _map(n, g, (3, 60, 1)), 1.0, 2); col = _shade(n, n.mix(m, srgb(base), srgb(mark)), _mult(n, w, .84, 1.12)); b = _bsdf(n, col, .9, spec=.15); return n('ShaderNodeMixShader', {0: .38, 1: b, 2: n('ShaderNodeBsdfTranslucent', {'Color': col})})
    return f
def flat(c, rough=.8, metal=0.0, var=.2):
    def f(n): g, t, it = _base(n); f = _noise(n, _obj(n, it), 3.0, 3); return _bsdf(n, _shade(n, srgb(c), n.math('MULTIPLY', _mult(n, t, 1 - var, 1 + var), _mult(n, f, .8, 1.2))), rough, metal)
    return f

TABLE = dict(tile=tile(False), tile_c=tile(True), ridge=ridge, disc=disc, white=plaster(), panel=plaster('ddd2bd', 'a1917a', .6), gegyo=flat('2b2825', .5), black=flat('1d1b1a', .45), dark=flat('0d0b0a', .9), gold=gold, scales=scales, bronze=bronze, copper=bronze,
             red=vermilion, wred=water_vermilion, redb=wood('412019', '6c3b2f', '855343', '5c4c40', .6, .7), tip=flat('b99c68', .7), tipw=flat('d9d0bd', .7), green=flat('4b6152', .65), wood=wood('2d221b', '55433a', '7d6a5a', None, .74), woodl=wood('4a3626', '7d5f45', 'a08263', None, .7), woodg=wood('3d3732', '6a615a', '8f877d', None, .8), door=wood('2a1c14', '4b3223', '664a35', None, .6),
             ishi=ishi, ashlar=ashlar, bark=bark, paper=paper(.85), glow=paper(.48), leaf=flat('a88a52', .42, .55, .12), rope=rope, iron=flat('23211f', .55, .5), cloth0=banner('ddd4c2', '333c50'), cloth1=banner('47526a', 'd8d0be'), cloth2=banner('7d4438', 'd8d0be'))
def mats(W): return lambda name: W.mat(name, TABLE[name])
