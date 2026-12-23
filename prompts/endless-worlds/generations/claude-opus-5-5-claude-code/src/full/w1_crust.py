"""World 1 helper: the planet under the city. The land is cut off where it meets the sky globe; this closes it with a bowl of layered rock,
so that from outside (through world 8's planet) the canyon sits in solid ground. Where the river reaches the edge it falls down the rock."""
from w1_land import *
from w1_geo import fbm
def edge_height(th, rad=39.55):
    """Height at which the land meets the globe, for each angle."""
    z = np.zeros_like(th); x = (th % TAU) / TAU
    for _ in range(12):
        q = np.log2(np.sqrt(np.maximum(rad ** 2 - z ** 2, 1)) / .3) + x; n = np.floor(q); f = q - n; t = np.clip((f - F_C) / (1 - F_C), 0, 1); z = floor_(n, x) * (1 - t) + floor_(n + 1, x) * t
    return z, f
def add(W):
    na, nz = 1440, 150; th = np.linspace(0, TAU, na, endpoint=False); ze, f = edge_height(th); lo = np.min([np.roll(ze, k) for k in range(-3, 4)], 0) - .04
    s = np.linspace(0, 1, nz)[:, None]; R0 = 39.58; la0 = np.arcsin(np.clip(lo / R0, -1, 1)); la = la0 + (-math.pi / 2 + .02 - la0) * s ** 1.25
    z = R0 * np.sin(la); a = np.broadcast_to(th, z.shape); rel = fbm(a * 9.0, z * .16, 5, 5) * .9 + fbm(a * 30.0, z * .8, 9, 4) * .35 + .28 * np.abs(((z * .42 + 1.5 * fbm(a * 5.0, z * .1, 3, 3)) % 1) - .5); seam = np.clip(np.minimum(a, TAU - a) / .12, 0, 1)
    side = np.minimum(f - (F_Q - .004), (F_P + .004) - f); fallm = np.clip(side / ((F_P - F_Q) / 2 + .004), 0, 1)      # 0 at the banks, 1 in midstream
    rel = rel * seam * np.clip(s * 14, 0, 1) * (1 - .45 * np.clip(fallm * 3, 0, 1)); rr = R0 - np.clip(rel, 0, 1.9)
    V = np.stack([rr * np.cos(la) * np.cos(a), rr * np.cos(la) * np.sin(a), rr * np.sin(la)], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(nz - 1), np.arange(na), indexing='ij'); i, j = i.ravel(), j.ravel(); k = (j + 1) % na
    F = np.c_[i * na + j, (i + 1) * na + j, (i + 1) * na + k, i * na + k]
    def build(n):
        M = lambda op, p, q=0.0: n('ShaderNodeMath', {0: p, 1: q}, operation=op).outputs[0]; pos = n('ShaderNodeTexCoord').outputs['Object']; xyz = n('ShaderNodeSeparateXYZ', {0: pos}).outputs; at = lambda nm: n('ShaderNodeAttribute', attribute_name=nm).outputs['Fac']
        mr = lambda v, lo_, hi_, p=0.0, q=1.0: n('ShaderNodeMapRange', {0: v, 1: lo_, 2: hi_, 3: p, 4: q}, interpolation_type='SMOOTHSTEP').outputs[0]; mix = lambda g, p, q: n('ShaderNodeMix', {'Factor': g, 6: srgb(p) if isinstance(p, str) else p, 7: srgb(q) if isinstance(q, str) else q}, data_type='RGBA').outputs[2]
        big = n('ShaderNodeTexNoise', {'Vector': pos, 'Scale': .10, 'Detail': 8.0, 'Roughness': .6}).outputs[0]; fine = n('ShaderNodeTexNoise', {'Vector': pos, 'Scale': .9, 'Detail': 9.0, 'Roughness': .68}).outputs[0]
        band = M('FRACT', M('ADD', M('MULTIPLY', xyz[2], .21), M('MULTIPLY', big, 1.9))); cr = n('ShaderNodeValToRGB', {0: band}); e = cr.color_ramp.elements
        stops = [(0, '8a4a2e'), (.2, 'b06a42'), (.36, 'd0a274'), (.5, 'b8754a'), (.66, 'e0c79c'), (.82, 'a05a3a'), (1, '8a4a2e')]
        while len(e) < len(stops): e.new(.5)
        for el, (p, c) in zip(e, stops): el.position = p; el.color = srgb(c)
        col = mix(mr(fine, .35, .7, 0, .55), cr.outputs[0], '6b4330'); col = mix(mr(at('depth'), .25, 1.0, 0, .8), col, '3c2b26'); green = M('MULTIPLY', mr(at('depth'), .10, 0.0), mr(fine, .48, .62)); col = mix(M('MULTIPLY', green, .7), col, '5c6a3a')
        tm = n('ShaderNodeValue'); W.times.append(tm); v = n('ShaderNodeCombineXYZ', {0: M('MULTIPLY', at('ang'), 260.0), 1: M('ADD', M('MULTIPLY', xyz[2], .22), M('MULTIPLY', tm, .9)), 2: 0.0}); wa, wb = (n('ShaderNodeTexNoise', {'Vector': v, 'Scale': q, 'Detail': 7.0, 'Roughness': .7, 'Distortion': .6}).outputs[0] for q in (.8, 4.5)); wt = M('ADD', M('MULTIPLY', wa, .55), M('MULTIPLY', wb, .45))
        # the river goes over the edge in one sheet and the rock soon splits it into separate falls, the thin ones ending first in spray
        q = n('ShaderNodeCombineXYZ', {0: M('MULTIPLY', at('ang'), 30.0), 1: M('MULTIPLY', xyz[2], .07), 2: 4.0}); st = n('ShaderNodeTexNoise', {'Vector': q, 'Scale': 1.0, 'Detail': 4.0, 'Roughness': .62}).outputs[0]
        st = M('MULTIPLY', M('ADD', st, M('MULTIPLY', M('SUBTRACT', wt, .5), .30)), mr(M('ADD', at('fall'), M('MULTIPLY', M('SUBTRACT', n('ShaderNodeTexNoise', {'Vector': pos, 'Scale': .55, 'Detail': 5.0, 'Roughness': .65}).outputs[0], .62), M('MULTIPLY', mr(at('depth'), .0, .22), 1.5))), 0.0, .34, .15, 1.0)); cut = M('ADD', mr(at('depth'), 0.0, .16, .14, .47), mr(at('depth'), .16, .80, 0.0, .30))
        fm = mr(M('SUBTRACT', st, cut), -.02, .05); col = mix(fm, col, mix(mr(wt, .36, .54), '6fa9ab', 'f6f9f6'))
        bump = n('ShaderNodeBump', {'Height': M('ADD', M('MULTIPLY', fine, 1.0), M('MULTIPLY', band, .4)), 'Strength': .8, 'Distance': .6}); return n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': M('SUBTRACT', .92, M('MULTIPLY', fm, .4)), 'Normal': bump, 'Specular IOR Level': .2})
    m = W.mat('crust', build); return W.mesh('crust', V, F, [m], True, attrs={k_: ('FLOAT', 'POINT', np.ascontiguousarray(np.broadcast_to(v_, z.shape), 'f4')) for k_, v_ in (('depth', s), ('fall', fallm), ('ang', a))})
