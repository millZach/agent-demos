"""Materials of the terrain part."""
import numpy as np
from kit import *
import terrain_map as T
def noise(n, vec, scale, detail=4.0, rough=.55, dist=0.0): return n('ShaderNodeTexNoise', {'Vector': vec, 'Scale': scale, 'Detail': detail, 'Roughness': rough, 'Distortion': dist}).outputs[0]
def vmul(n, v, k): return n('ShaderNodeVectorMath', {0: v, 1: k}, operation='MULTIPLY').outputs[0]
def pos(n): return n('ShaderNodeNewGeometry').outputs['Position']
def step(n, a, b, x): return n('ShaderNodeMapRange', {'Value': x, 'From Min': a, 'From Max': b}, interpolation_type='SMOOTHSTEP', clamp=True).outputs[0]
def nz(n, true=False): return n('ShaderNodeSeparateXYZ', {0: n('ShaderNodeNewGeometry').outputs['True Normal' if true else 'Normal']}).outputs[2]
def bump(n, h, dist=1.0, k=1.0): return n('ShaderNodeBump', {'Strength': k, 'Distance': dist, 'Height': h}).outputs[0]
def mul(n, c, f): return n.mix(1.0, c, n('ShaderNodeCombineColor', {0: f, 1: f, 2: f}).outputs[0], 'MULTIPLY')
def pbr(n, col, rough=.85, normal=None, spec=.35, **more):
    d = {'Base Color': col, 'Roughness': rough, 'Specular IOR Level': spec, **more}
    if normal is not None: d['Normal'] = normal
    return n('ShaderNodeBsdfPrincipled', d).outputs[0]
def rasters(W):
    """The ground maps as two pictures the shader can look up."""
    if hasattr(W, '_ter_img'): return W._ter_img
    M = T.maps(); out = []
    for nm, ks in (('a', ('earth', 'gravel', 'wet')), ('b', ('rice', 'moss', 'soil')), ('c', ('rim', 'town'))):
        im = bpy.data.images.new('terrain_' + nm, T.MNX, T.MNY, alpha=False, is_data=True); px = np.ones((T.MNY, T.MNX, 4), 'f4')
        for i, k in enumerate(ks): px[..., i] = M[k]
        im.pixels.foreach_set(px.ravel()); im.update(); out.append(im)
    W._ter_img = out; return out
def lookup(n, W, P):
    uv = n('ShaderNodeVectorMath', {0: P, 1: (-T.MX0 + T.MS / 2, -T.MY0 + T.MS / 2, 0)}, operation='ADD').outputs[0]; uv = vmul(n, uv, (1 / (T.MNX * T.MS), 1 / (T.MNY * T.MS), 0)); o = []
    for im in rasters(W): t = n('ShaderNodeTexImage', {'Vector': uv}, image=im, interpolation='Linear', extension='EXTEND'); s = n('ShaderNodeSeparateColor', {0: t.outputs[0]}); o += list(s.outputs[:3])
    return o
GRASS = [(0, '263f24'), (.35, '3b5a30'), (.62, '56743c'), (.85, '80904c'), (1, 'a3a660')]      # low in red: the sun is orange and would turn an olive green brown
LAWN = [(.2, '2b5a36'), (.42, '437a46'), (.62, '6c9854'), (.85, 'adbc74')]
MEADOW = [(.2, '2b5534'), (.42, '427442'), (.62, '6b9250'), (.85, 'a9b36e')]
def ground(W):
    def b(n):
        P = pos(n); M = n.math; earth, gravel, wet, rice, moss, soil, rim, town, _ = lookup(n, W, P); nA, nB, nE, nC, nD = noise(n, P, .04, 3), noise(n, P, .33, 4, .6), noise(n, P, 1.05, 4, .62), noise(n, P, 2.6, 5, .62), noise(n, P, 15, 4, .68); br = M('MULTIPLY', M('SUBTRACT', nC, .5), .9); edge = lambda m, a=.4, c=.62: step(n, a, c, M('ADD', m, br)); slope = nz(n)
        g = n.ramp(M('ADD', M('MULTIPLY', nA, .40), M('ADD', M('MULTIPLY', nB, .33), M('MULTIPLY', nE, .32))), [(.38, '234728'), (.46, '356337'), (.54, '4b7c45'), (.61, '6a9450'), (.68, '92ab62')]); hol = M('MULTIPLY', n.attr('hollow'), M('SUBTRACT', 1.0, rice)); g = n.mix(M('MULTIPLY', step(n, .05, .75, hol), .7), g, srgb('254628')); g = n.mix(M('MULTIPLY', step(n, -.05, -.7, hol), .4), g, srgb('8fa662')); g = mul(n, g, M('MULTIPLY', M('MULTIPLY_ADD', nD, 1.3, .36), M('MULTIPLY_ADD', nC, .9, .56))); g = n.mix(M('MULTIPLY', edge(moss, .5, .9), .7), g, n.ramp(nC, [(.3, '24452a'), (.7, '476c38')]))
        s = n.ramp(M('MULTIPLY_ADD', nB, .5, M('MULTIPLY', nC, .5)), [(.36, '4d4438'), (.5, '6f6352'), (.62, '8d816c')]); s = mul(n, s, M('MULTIPLY_ADD', nD, .9, .55)); v = n('ShaderNodeTexVoronoi', {'Vector': P, 'Scale': 11.0}); pc = n('ShaderNodeSeparateColor', {0: v.outputs['Color']}).outputs[0]
        gr = n.ramp(pc, [(0, '5e5a52'), (.4, '857f74'), (.8, 'a39c8e'), (1, 'b9b0a0')]); gr = mul(n, gr, M('MULTIPLY_ADD', step(n, .6, .1, v.outputs['Distance']), .55, .5)); mud = n.ramp(nC, [(.35, '2c251c'), (.65, '4a3e2e')]); mud = n.mix(step(n, .45, .6, M('ADD', nB, M('MULTIPLY', M('SUBTRACT', pc, .5), .3))), mud, mul(n, gr, .62))
        s = n.mix(M('MULTIPLY', town, step(n, .46, .58, nE)), s, mul(n, gr, .72)); s = n.mix(M('MULTIPLY', town, step(n, .57, .66, M('ADD', M('MULTIPLY', nB, .6), M('MULTIPLY', nC, .45)))), s, g)      # yards: earth, trodden gravel, weeds
        c = n.mix(M('MULTIPLY', edge(soil, .5, .9), .5), g, s); c = n.mix(edge(earth), c, s); c = n.mix(M('MULTIPLY', edge(gravel), step(n, .95, .72, moss)), c, gr); c = n.mix(edge(wet, .35, .65), c, mud)
        rc = mul(n, n.ramp(M('ADD', M('MULTIPLY', nE, .6), M('MULTIPLY', nC, .4)), [(.36, '2f4830'), (.47, '456241'), (.56, '5f7850'), (.66, '7f8c62')]), M('MULTIPLY_ADD', nD, 1.1, .45)); rc = n.mix(step(n, .60, .74, M('ADD', nB, M('MULTIPLY', M('SUBTRACT', 1.0, slope), .35))), rc, mul(n, n.ramp(nC, [(.35, '35352b'), (.65, '4e4c3e')]), M('MULTIPLY_ADD', nD, .9, .55))); c = n.mix(rice, c, rc); st = M('MULTIPLY', step(n, .74, .5, M('ADD', slope, M('MULTIPLY', br, .25))), M('SUBTRACT', 1.0, M('MAXIMUM', rice, M('MULTIPLY', rim, .7)))); rk = mul(n, n.ramp(nB, [(.35, '4f493f'), (.55, '75695a'), (.7, '8a7f6b')]), M('MULTIPLY', M('MULTIPLY_ADD', nD, .9, .55), M('MULTIPLY_ADD', nC, 1.0, .5))); c = n.mix(st, c, rk)
        h = M('ADD', M('MULTIPLY', nC, .13), M('ADD', M('MULTIPLY', nD, .045), M('MULTIPLY', nE, .12))); h = M('SUBTRACT', h, M('MULTIPLY', M('MULTIPLY', v.outputs['Distance'], .05), M('MAXIMUM', gravel, wet)))
        return pbr(n, c, n('ShaderNodeMapRange', {0: wet, 3: .92, 4: .45}).outputs[0], bump(n, h, 1.0, .9), .3, **{'Sheen Weight': .22, 'Sheen Roughness': .55, 'Sheen Tint': (.48, .58, .32, 1)})
    return W.mat('ground', b)
def rock(W, name='rock', grass=1.0, ramp=None):
    def b(n):
        P = pos(n); M = n.math; bed, dirt = n.attr('bed'), n.attr('dirt'); nB, nC, nD = noise(n, P, .16, 5, .6), noise(n, P, 1.1, 7, .68), noise(n, P, 6.5, 5, .7); streak = noise(n, vmul(n, P, (.55, .55, .045)), 1.0, 5, .6); streak2 = noise(n, vmul(n, P, (1.9, 1.9, .11)), 1.0, 4, .6)
        c = n.ramp(M('ADD', M('MULTIPLY', bed, .75), M('MULTIPLY', nB, .28)), ramp or [(.05, '5a544c'), (.22, '7a7165'), (.36, '978872'), (.5, '79736b'), (.64, 'ab997e'), (.78, '877c6c'), (.95, 'bdac91')])
        c = n.mix(M('MULTIPLY', step(n, .5, .72, streak), .55), c, srgb('8c5f3b')); c = n.mix(M('MULTIPLY', step(n, .52, .68, streak2), .62), c, srgb('2f2b27')); c = mul(n, c, M('MULTIPLY_ADD', nC, 1.25, .36)); c = n.mix(M('MULTIPLY', step(n, .6, .7, noise(n, P, .8, 6, .7)), .4), c, srgb('a9a48e')); c = mul(n, c, M('SUBTRACT', 1.0, M('MULTIPLY', dirt, .62)))
        up = nz(n); z = n('ShaderNodeSeparateXYZ', {0: P}).outputs[2]; top = step(n, -38.0, 9.0, z) if grass == 1.0 else 1.0; m = M('ADD', up, M('MULTIPLY', M('SUBTRACT', nC, .5), 1.1)); m = M('ADD', m, M('MULTIPLY', M('SUBTRACT', nB, .5), 1.0)); f = step(n, .42, .66, m); f = M('MULTIPLY', f, M('MULTIPLY_ADD', top, .8, .2)) if grass == 1.0 else f
        f2 = M('MULTIPLY', step(n, .50, .66, M('ADD', noise(n, vmul(n, P, (.3, .3, .12)), 1.0, 5, .65), M('MULTIPLY', M('SUBTRACT', top, .75), .28) if grass == 1.0 else 0.0)), M('MULTIPLY', top, .75)); f = M('MAXIMUM', f, f2)
        gc = n.ramp(M('MULTIPLY_ADD', nB, .5, M('MULTIPLY', nD, .5)), [(.34, '23371f'), (.48, '3a522b'), (.6, '546c38'), (.72, '7f864a')]); c = n.mix(f, c, gc); h = M('ADD', M('MULTIPLY', nC, .55), M('MULTIPLY', nD, .11)); return pbr(n, c, .9, bump(n, h, 1.0, .85), .25)
    return W.mat(name, b)
def stone(W, name='wall', moss=.5, tone=1.0, ramp=None, scale=1.0, wet=0.0, dirt=1.0, worn=1.0):
    """Cut or field stone. Needs vertex values tint and edge."""
    def b(n):
        P = pos(n); M = n.math; t, e = n.attr('tint'), n.attr('edge'); it = n.attr('tint', 'INSTANCER'); nA, nB, nC, nD = noise(n, P, .22, 3), noise(n, P, 1.6, 5, .62), noise(n, P, 9, 5, .66), noise(n, P, 46, 3, .6); streak = noise(n, vmul(n, P, (1.7, 1.7, .13)), 1.0, 4, .6)
        key = n('ShaderNodeMath', {0: M('ADD', t, M('MULTIPLY', it, 3.33))}, operation='FRACT').outputs[0]; c = n.ramp(key, ramp or [(0, '66665f'), (.18, '858279'), (.34, '9a9383'), (.5, '70736f'), (.66, 'a39d8d'), (.82, '7c776b'), (1, '8d8e87')])
        c = mul(n, c, M('MULTIPLY', M('MULTIPLY_ADD', nB, .8, .62), M('MULTIPLY_ADD', nC, .8, .6))); c = n.mix(M('MULTIPLY', step(n, .5, .7, streak), .5 * dirt), c, srgb('3a342d')); c = n.mix(M('MULTIPLY', step(n, .6, .68, noise(n, P, 5, 5, .7)), .5), c, srgb('b3ad97')); c = n.mix(M('MULTIPLY', step(n, .62, .7, noise(n, P, 2.7, 5, .7)), .35 * dirt), c, srgb('8a6a45')); c = mul(n, c, M('SUBTRACT', 1.0, M('MULTIPLY', e, .38 * dirt * worn)))
        f = M('ADD', M('MULTIPLY', nA, 1.0), M('ADD', M('MULTIPLY', nB, .55), M('MULTIPLY', e, .20))); f = M('ADD', f, M('MULTIPLY', M('MAXIMUM', nz(n), 0.0), .12)); f = step(n, 1.12 - .42 * moss, 1.24 - .42 * moss, f); c = n.mix(M('MULTIPLY', f, .88), c, n.ramp(M('MULTIPLY_ADD', nC, .6, M('MULTIPLY', nB, .4)), [(.38, '2b3618'), (.5, '465222'), (.64, '69702f')])); c = mul(n, c, tone)
        h = M('ADD', M('ADD', M('MULTIPLY', nB, .05 * scale), M('MULTIPLY', nC, .030 * scale)), M('MULTIPLY', nD, .006)); return pbr(n, c, .86 - .4 * wet, bump(n, h, 1.0, .9), .35)
    return W.mat(name, b)
def gap(W): return W.mat('gap', lambda n: pbr(n, n.ramp(noise(n, pos(n), 1.3, 5, .65), [(.36, '211c16'), (.52, '332c21'), (.63, '3c4420')]), .95, bump(n, noise(n, pos(n), 9, 4), .05)))
def blade(W, name, stops, glow=.35):
    """Leaves of grass and reeds: vertex value h runs 0 to 1 from root to tip."""
    def b(n):
        M = n.math; it, h, v = n.attr('tint', 'INSTANCER'), n.attr('h'), n.attr('v'); P = pos(n); k = M('ADD', M('MULTIPLY', it, .45), M('ADD', M('MULTIPLY', v, .35), M('MULTIPLY', noise(n, P, .25, 3), .3))); c = n.ramp(k, stops); c = mul(n, c, M('MULTIPLY_ADD', h, .95, .35)); d = pbr(n, c, .55, None, .35); t = n('ShaderNodeBsdfTranslucent', {0: n.mix(.35, c, srgb('94b75e'))}); return n('ShaderNodeMixShader', {0: glow, 1: d, 2: t}).outputs[0]
    return W.mat(name, b)
def paddy(W):
    def b(n):
        P = pos(n); M = n.math; h = noise(n, vmul(n, P, (1.0, 1.0, 0)), 2.2, 3, .5); mud = n.ramp(noise(n, P, .5, 4), [(.35, '2b2a1d'), (.65, '46422c')]); return pbr(n, mud, .035, bump(n, h, .004, .5), .6, IOR=3.0 if W.shot in ('fly_in', 'finale') else 1.33)
    return W.mat('paddy', b)
