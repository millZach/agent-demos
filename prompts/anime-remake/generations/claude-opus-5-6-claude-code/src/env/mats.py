"""mats.py : painted materials of the world. All emission. Light comes from the baked attribute `bk` (R sun, G sky, B lake)."""
import bpy, math, sys
sys.path.insert(0, '/root/work/anime/src')
import look
from look import NT, lin
SUN_EL = 2.7
TEX = '/root/work/anime/share/tex'


def new(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); return m, NT(m.node_tree)


def finish(t, c, alpha=None, strength=1.0):
    e = t.n('ShaderNodeEmission'); t.put(e.inputs[0], c); t.put(e.inputs[1], strength); o = t.n('ShaderNodeOutputMaterial')
    if alpha is None: t.l(e.outputs[0], o.inputs[0]); return
    tr = t.n('ShaderNodeBsdfTransparent'); mx = t.n('ShaderNodeMixShader'); t.put(mx.inputs[0], alpha); t.l(tr.outputs[0], mx.inputs[1]); t.l(e.outputs[0], mx.inputs[2]); t.l(mx.outputs[0], o.inputs[0])


def tones(t, v, cols, soft=.16, flat=.7):
    """flat tones with clean edges plus a soft gradient"""
    n = len(cols) - 1; x = t.m('MULTIPLY', t.m('MULTIPLY', v, 1.0, clamp=True), n - .001); i = t.m('FLOOR', x); f = t.m('SUBTRACT', x, i)
    s = t.step(f, .5, soft); y = t.m('ADD', i, t.m('ADD', t.m('MULTIPLY', f, 1 - flat), t.m('MULTIPLY', s, flat)))
    r = t.n('ShaderNodeValToRGB'); t.l(t.m('DIVIDE', y, n), r.inputs[0]); el = r.color_ramp.elements
    while len(el) < len(cols): el.new(.5)
    for k, c in enumerate(cols): el[k].position = k / n; el[k].color = lin(c)
    return r.outputs[0]


def noise(t, vec, scale, detail=3, rough=.5, dist=0.0, dim='3D', w=None, col=False):
    x = t.n('ShaderNodeTexNoise', noise_dimensions=dim); t.put(x.inputs['Vector'], vec); x.inputs['Scale'].default_value = scale; x.inputs['Detail'].default_value = detail; x.inputs['Roughness'].default_value = rough; x.inputs['Distortion'].default_value = dist
    if w is not None: t.put(x.inputs['W'], w)
    return x.outputs['Color'] if col else x.outputs['Fac']


def xyz(t, v):
    s = t.n('ShaderNodeSeparateXYZ'); t.put(s.inputs[0], v); return s.outputs


def haze(t, c, P, L=430.0, mist=1.0):
    """air by distance from the middle of the stage: gold toward the sun, violet away; thicker on the water"""
    x, y, z = xyz(t, P); d = t.m('SQRT', t.m('ADD', t.m('MULTIPLY', x, x), t.m('MULTIPLY', y, y)))
    az = t.m('DIVIDE', y, t.m('MAXIMUM', d, 1.0))                # 1 toward the sun, -1 away
    a = t.m('SUBTRACT', 1.0, t.m('EXPONENT', t.m('DIVIDE', t.m('MULTIPLY', t.m('MAXIMUM', t.m('SUBTRACT', d, 40.0), 0.0), -1.0), L)))
    lo = t.m('MULTIPLY', t.m('EXPONENT', t.m('DIVIDE', t.m('MULTIPLY', z, -1.0), t.m('ADD', 2.0, t.m('MULTIPLY', d, .018)))), t.m('MULTIPLY', t.step(d, 330.0, 230.0), .60 * mist))
    a = t.m('ADD', a, lo, clamp=True)
    r = t.n('ShaderNodeValToRGB'); t.l(t.m('MULTIPLY_ADD', az, .5, .5), r.inputs[0]); el = r.color_ramp.elements
    while len(el) < 6: el.new(.5)
    for k, (p, h) in enumerate(((0, '#c98096'), (.45, '#b9789c'), (.80, '#cf7f80'), (.94, '#f0a067'), (.978, '#f9b768'), (1, '#ffd078'))): el[k].position = p; el[k].color = lin(h)
    return t.mix(t.m('MULTIPLY', a, .94), c, r.outputs[0])


def painted(name, shade, sun, scale=1.0, vary=.30, stretch=(1, 1, 1), warm='#b8607a', foot=None, local=False, L=430.0, sun_edge=.10, streak=None, gain=1.0, hz=True, trans=None, rim=0, mare=False, cells=0):
    """shade: tones from deep to light, sun: tones of the lit parts. scale: size of the brush, metres per stroke about 1/scale"""
    m, t = new(name); g = t.n('ShaderNodeNewGeometry'); P = g.outputs['Position']
    if local: tc = t.n('ShaderNodeTexCoord'); Q = tc.outputs['Object']
    else: Q = P
    at = t.n('ShaderNodeAttribute', attribute_name='bk'); s = t.n('ShaderNodeSeparateColor'); t.l(at.outputs['Color'], s.inputs[0]); S, G, B = s.outputs
    q = t.v('MULTIPLY', Q, stretch)
    n1 = t.m('SUBTRACT', noise(t, q, .55 * scale, 4, .62, .9), .5); n2 = t.m('SUBTRACT', noise(t, q, 2.6 * scale, 3, .55, .6), .5)
    br = t.m('ADD', t.m('MULTIPLY', n1, vary), t.m('MULTIPLY', n2, vary * .62))
    if cells:      # every column its own tone
        vo = t.n('ShaderNodeTexVoronoi', voronoi_dimensions='2D'); t.l(P, vo.inputs['Vector']); vo.inputs['Scale'].default_value = cells; vs = t.n('ShaderNodeSeparateColor'); t.l(vo.outputs['Color'], vs.inputs[0]); br = t.m('ADD', br, t.m('MULTIPLY', t.m('SUBTRACT', vs.outputs[0], .5), .26))
    v = t.m('ADD', t.m('SUBTRACT', t.m('MULTIPLY', t.m('ADD', G, t.m('MULTIPLY', B, .22)), gain * 1.75), .07), br)
    sk = 0.0
    if streak:
        k = noise(t, t.v('MULTIPLY', Q, streak[0]), 1.0, 2, .5, .3); sk = t.step(k, streak[1], .03); v = t.m('SUBTRACT', v, t.m('MULTIPLY', sk, streak[2]))
    c = tones(t, v, shade)
    # colour moves inside each tone
    hue = noise(t, q, .23 * scale, 2, .5, .4); c = t.mix(t.m('MULTIPLY', t.step(hue, .52, .16), .20), c, t.mix(.5, c, lin(warm)))
    c = t.mix(t.m('MULTIPLY', B, .24, clamp=True), c, lin(warm))
    if mare:       # old seas of the moon and the glow of the horizon on its foot
        mn = noise(t, t.v('ADD', Q, (.35, .1, .62)), 1.25, 5, .55, .5)
    sv = t.m('ADD', S, t.m('MULTIPLY', br, .55)); w = t.step(sv, sun_edge, .035); wg = t.m('MULTIPLY', t.step(sv, sun_edge * .6, .12), .35)
    c = t.mix(wg, c, lin('#cf6d72')); c = t.mix(w, c, tones(t, t.m('SUBTRACT', t.m('MULTIPLY', t.m('SUBTRACT', sv, sun_edge), .92), t.m('MULTIPLY', sk, .30)), sun))
    if mare:
        c = t.mix(t.m('MULTIPLY', t.step(mn, .53, .012), .42), c, lin('#a9bfc6')); c = t.mix(t.m('MULTIPLY', t.step(mn, .60, .010), .35), c, lin('#8fadb9'))
        pz = xyz(t, P); c = t.mix(t.m('MULTIPLY', t.m('SUBTRACT', 1.0, t.step(t.m('DIVIDE', pz[2], t.m('MAXIMUM', pz[1], 1.0)), .27, .10)), .42), c, lin('#f0a98c'))
    if rim:        # the edge that the low sun catches from behind
        nx = t.m('MULTIPLY', t.step(xyz(t, g.outputs['Normal'])[2], -.15, .30), t.step(t.m('MULTIPLY', xyz(t, g.outputs['Incoming'])[1], -1.0), .30, .30)); fc = t.m('ABSOLUTE', t.v('DOT_PRODUCT', g.outputs['Normal'], g.outputs['Incoming'])); rw = t.m('MULTIPLY', t.m('SUBTRACT', 1.0, t.step(t.m('ADD', fc, t.m('MULTIPLY', n1, .10)), rim, .05)), nx); rw = t.m('MULTIPLY', rw, t.step(t.m('ADD', G, S), .17, .06)); c = t.mix(t.m('MULTIPLY', rw, .9), c, lin(sun[1]))
    if foot:
        z = xyz(t, P)[2]; e = t.m('ADD', z, t.m('MULTIPLY', n2, 1.1)); c = t.mix(t.m('SUBTRACT', 1.0, t.step(e, .42, .10)), c, t.mix(.72, c, lin(foot))); c = t.mix(t.m('MULTIPLY', t.m('SUBTRACT', 1.0, t.step(t.m('ADD', z, t.m('MULTIPLY', n1, .5)), .05, .02)), .55), c, lin('#ffd9b0'))
    if hz: c = haze(t, c, P, L)
    al = trans(t, S, G) if trans else None
    finish(t, c, al); return m


def world_mats():
    M = {}
    M['bone'] = painted('E_bone', ['#2c2450', '#45396c', '#635688', '#877ba6', '#b6abc4'], ['#e9906a', '#f7bd80', '#fde2ae', '#fff6da'], scale=.9, vary=.30, warm='#b8709a', L=1000, streak=((2.2, 2.2, .35), .64, .20), gain=.86, rim=.42)
    M['horn'] = painted('E_horn', ['#33254c', '#4c3c68', '#6b5a86', '#9484a4', '#bfb0be'], ['#e08560', '#f3b078', '#fcdca6', '#fff2d2'], scale=1.2, vary=.26, warm='#a8608a', L=1000, rim=.50, gain=.86)
    M['moss'] = painted('E_moss', ['#1f2f44', '#2c4554', '#436468', '#6a8478'], ['#6b7450', '#a09a5c', '#dcbc70'], scale=1.0, vary=.3, warm='#7a5a80', L=520, sun_edge=.45)
    M['rock'] = painted('E_rock', ['#1e1b40', '#302d58', '#484672', '#696a92', '#96a0ba'], ['#b04f60', '#dc7560', '#f3a56c', '#fdd79c'], scale=.8, vary=.34, stretch=(1, 1, .45), warm='#a0567a', foot='#12173a', streak=((1.6, 1.6, .22), .60, .22), L=700, rim=.30, cells=.34)
    M['grass'] = painted('E_grass', ['#152f3c', '#1f4a4c', '#33695c', '#578a6a', '#8bad7c'], ['#4c6c56', '#7d8752', '#b59f5a', '#ecca7c'], scale=1.6, vary=.40, warm='#6a5a74', foot='#101c30', L=700)
    M['trunk'] = painted('E_trunk', ['#20182e', '#3a2a40', '#5c4454', '#80626a'], ['#d57a52', '#f0a868', '#fcd694'], scale=2, vary=.3)
    M['moon'] = painted('E_moon', ['#5f93a6', '#86afb8', '#b4cbc8', '#d6dcd0', '#ece6d4'], ['#eadfc8', '#f5ead2', '#fcf4e0', '#fffbf0'], scale=4.0, vary=.22, warm='#c8c0b8', local=True, sun_edge=.30, hz=False, mare=True, trans=lambda t, S, G: t.m('ADD', .55, t.m('MULTIPLY', t.step(S, .22, .25), .37)))
    return M


# ------------------------------------------------------------------ sky
def dome_mat(name, layer, alpha=True, strength=1.0):
    m, t = new(name); P = t.n('ShaderNodeNewGeometry').outputs['Position']; d = t.v('NORMALIZE', P); x, y, z = xyz(t, d)
    sl = t.n('ShaderNodeValue'); sl.name = sl.label = 'slide'; sl.outputs[0].default_value = 0.0         # degrees to the right
    az = t.m('SUBTRACT', t.m('ARCTAN2', x, y), t.m('MULTIPLY', sl.outputs[0], math.pi / 180)); el = t.m('MULTIPLY', t.m('ARCSINE', z), 180 / math.pi)
    u = t.m('FRACT', t.m('ADD', t.m('DIVIDE', az, 2 * math.pi), .5)); v = t.m('DIVIDE', t.m('ADD', el, 5.0), 60.0)
    cb = t.n('ShaderNodeCombineXYZ'); t.l(u, cb.inputs[0]); t.l(v, cb.inputs[1])
    def tex(f):
        i = t.n('ShaderNodeTexImage', interpolation='Linear', extension='EXTEND'); i.image = bpy.data.images.load(f'{TEX}/{f}.png'); i.image.alpha_mode = 'CHANNEL_PACKED'; return i
    a = tex(f'sky_{layer}'); t.l(cb.outputs[0], a.inputs[0]); c, al = a.outputs['Color'], a.outputs['Alpha']
    if layer != 'far':
        b = tex(f'cap_{layer}'); r = t.m('DIVIDE', t.m('SUBTRACT', 90.0, el), 46.0 * 2); cc = t.n('ShaderNodeCombineXYZ')
        t.l(t.m('ADD', t.m('MULTIPLY', t.m('SINE', az), r), .5), cc.inputs[0]); t.l(t.m('ADD', t.m('MULTIPLY', t.m('COSINE', az), r), .5), cc.inputs[1]); t.l(cc.outputs[0], b.inputs[0])
        k = t.step(el, 50.0, 3.0); c = t.mix(k, c, b.outputs['Color']); mx = t.n('ShaderNodeMix'); t.l(k, mx.inputs[0]); t.l(al, mx.inputs[2]); t.l(b.outputs['Alpha'], mx.inputs[3]); al = mx.outputs[0]
    else: al = t.m('MULTIPLY', al, t.m('LESS_THAN', el, 54.0))
    st = t.n('ShaderNodeValue'); st.name = st.label = 'strength'; st.outputs[0].default_value = strength
    finish(t, c, al if alpha else None, st.outputs[0]); m['layer'] = layer; return m


def sun_mat():
    m, t = new('E_sun'); finish(t, lin('#fff4cc'), None, 1.25); return m


# ------------------------------------------------------------------ lake
NR = 12


def ring_group():
    g = bpy.data.node_groups.new('RING', 'ShaderNodeTree'); t = NT(g)
    for n in ('X', 'Y', 'Start', 'Strength', 'Time'): g.interface.new_socket(n, in_out='INPUT', socket_type='NodeSocketFloat')
    for n, k in (('Tilt', 'NodeSocketVector'), ('Line', 'NodeSocketFloat')): g.interface.new_socket(n, in_out='OUTPUT', socket_type=k)
    i, o = t.n('NodeGroupInput'), t.n('NodeGroupOutput'); P = t.n('ShaderNodeNewGeometry').outputs['Position']; x, y, _ = xyz(t, P)
    dx, dy = t.m('SUBTRACT', x, i.outputs['X']), t.m('SUBTRACT', y, i.outputs['Y']); r = t.m('SQRT', t.m('ADD', t.m('MULTIPLY', dx, dx), t.m('MULTIPLY', dy, dy)))
    age = t.m('MAXIMUM', t.m('SUBTRACT', i.outputs['Time'], i.outputs['Start']), 0.0); on = t.m('GREATER_THAN', age, .001)
    S = i.outputs['Strength']; R = t.m('MULTIPLY', t.m('POWER', age, .72), t.m('ADD', 1.5, t.m('MULTIPLY', S, .7)))          # how far the first ring is
    # a hand-drawn wobble so that no ring is a perfect circle
    wob = t.m('SUBTRACT', noise(t, P, .9, 2, .5, 0), .5); rr = t.m('ADD', r, t.m('MULTIPLY', wob, t.m('ADD', .06, t.m('MULTIPLY', R, .06))))
    back = t.m('DIVIDE', rr, t.m('MAXIMUM', R, .02)); lam = t.m('ADD', .22, t.m('MULTIPLY', R, .085))
    ph = t.m('MULTIPLY', t.m('DIVIDE', t.m('SUBTRACT', R, rr), lam), 2 * math.pi)
    env = t.m('MULTIPLY', t.m('SUBTRACT', 1.0, t.step(back, 1.0, .06)), t.step(back, .30, .30)); fade = t.m('EXPONENT', t.m('MULTIPLY', age, -.85))
    amp = t.m('MULTIPLY', t.m('MULTIPLY', t.m('MULTIPLY', env, fade), t.m('MULTIPLY', S, on)), .16); tl = t.m('MULTIPLY', t.m('SINE', ph), amp)
    q = t.n('ShaderNodeCombineXYZ'); rs = t.m('MAXIMUM', r, .01); t.l(t.m('MULTIPLY', t.m('DIVIDE', dx, rs), tl), q.inputs[0]); t.l(t.m('MULTIPLY', t.m('DIVIDE', dy, rs), tl), q.inputs[1]); t.l(q.outputs[0], o.inputs['Tilt'])
    # white lines on three crests, thin and broken
    vd = t.n('ShaderNodeCameraData').outputs['View Distance']; wd = t.m('ADD', .006, t.m('MULTIPLY', vd, .0013)); brk = noise(t, P, .62, 2, .5, .2); L = 0.0
    for k, (f, th) in enumerate(((1.0, .40), (.74, .50), (.50, .57))):
        d = t.m('ABSOLUTE', t.m('SUBTRACT', rr, t.m('MULTIPLY', R, f))); b = t.step(t.m('ADD', brk, t.m('MULTIPLY', age, -.05)), th, .05); w2 = t.m('MULTIPLY', wd, t.m('MULTIPLY', b, 1.0 - .22 * k))
        L = t.m('MAXIMUM', L, t.m('SUBTRACT', 1.0, t.step(t.m('SUBTRACT', d, w2), 0.0, .004)))
        L = t.m('MULTIPLY', L, 1.0)
    L = t.m('MULTIPLY', L, t.m('MULTIPLY', t.m('MULTIPLY', on, t.step(R, .10, .08)), t.m('MULTIPLY', t.step(t.m('MULTIPLY', fade, S), .14, .10), 1.0)))
    t.l(L, o.inputs['Line']); return g


def sdn(t, r):
    """mirror direction, never into the water"""
    s = xyz(t, r); c = t.n('ShaderNodeCombineXYZ'); t.l(s[0], c.inputs[0]); t.l(s[1], c.inputs[1]); t.l(t.m('MAXIMUM', s[2], .002), c.inputs[2]); return c.outputs[0]


def lake_mat():
    m, t = new('E_lake'); geo = t.n('ShaderNodeNewGeometry'); P = geo.outputs['Position']; I = geo.outputs['Incoming']
    def val(n, v): x = t.n('ShaderNodeValue'); x.name = x.label = n; x.outputs[0].default_value = v; return x.outputs[0]
    T = val('time', 0.0); calm = val('waves', 1.0); teal = val('teal', 1.0); glit = val('gold', 1.0); lin_ = val('lines', 1.0)
    vd = t.n('ShaderNodeCameraData').outputs['View Distance']; tilt = None
    def add(v): nonlocal tilt; tilt = v if tilt is None else t.v('ADD', tilt, v)
    def octave(scale, amp, w, near=None, far=None, steps=0, det=1):
        c = noise(t, t.v('SCALE', P, s=scale), 1.0, det, .5, 0, '4D', t.m('MULTIPLY', T, w), col=True); v = t.v('SUBTRACT', c, (.5, .5, .5))
        if steps:      # stairs: flat pieces of mirror, as a painter breaks up a reflection
            s = t.n('ShaderNodeSeparateXYZ'); t.l(v, s.inputs[0]); q = t.n('ShaderNodeCombineXYZ')
            for k in (0, 1):
                x = t.m('MULTIPLY', s.outputs[k], steps); f = t.m('FLOOR', x); fr = t.m('SUBTRACT', x, f); t.l(t.m('DIVIDE', t.m('ADD', f, t.step(fr, .5, .16)), steps), q.inputs[k])
            v = q.outputs[0]
        a = amp
        if far: a = t.m('MULTIPLY', a, t.m('SUBTRACT', 1.0, t.step(vd, far, far * .6)))
        if near: a = t.m('MULTIPLY', a, t.step(vd, near, near * .7))
        add(t.v('SCALE', v, s=t.m('MULTIPLY', a, calm)))
    octave(.10, .050, .055); octave(.33, .060, .085, far=60, steps=9); octave(1.15, .045, .16, far=16, steps=7); octave(.045, .022, .035, near=60, steps=0, det=2)
    rg = ring_group(); L = 0.0
    for i in range(NR):
        n = t.n('ShaderNodeGroup', node_tree=rg); n.name = f'ring{i:02d}'
        for k, v in (('X', 0), ('Y', 0), ('Start', 1e6), ('Strength', 1)): t.l(val(f'r{i:02d}_{k}', v), n.inputs[k])
        t.l(T, n.inputs['Time']); add(n.outputs['Tilt']); L = t.m('MAXIMUM', L, n.outputs['Line']) if i else n.outputs['Line']
    s = xyz(t, tilt); cb = t.n('ShaderNodeCombineXYZ'); t.l(s[0], cb.inputs[0]); t.l(s[1], cb.inputs[1]); cb.inputs[2].default_value = 1; N = t.v('NORMALIZE', cb.outputs[0])
    gl = t.n('ShaderNodeBsdfAnisotropic'); gl.inputs['Roughness'].default_value = 0.0; t.l(N, gl.inputs['Normal'])
    down = xyz(t, I)[2]                                         # 0 along the water, 1 from straight above
    tint = t.mix(t.m('MULTIPLY', t.step(down, .30, .30), 1.0), lin('#fbeef0'), lin('#a9c6d2')); t.l(tint, gl.inputs['Color'])
    body = t.n('ShaderNodeEmission'); bn2 = noise(t, t.v('MULTIPLY', P, (.42, 1.25, .5)), 1.0, 3, .55, .5); bn = noise(t, t.v('MULTIPLY', P, (.16, .16, .16)), 1.0, 3, .5, .6); t.l(tones(t, t.m('ADD', t.m('ADD', t.m('MULTIPLY', t.m('SUBTRACT', bn, .5), 1.7), t.m('MULTIPLY', t.m('SUBTRACT', bn2, .5), .8)), .5), ['#0b2c4a', '#103c58', '#154e67', '#1d6276'], .22, .6), body.inputs[0]); strk = t.m('MAXIMUM', t.step(noise(t, t.v('MULTIPLY', P, (.50, 3.1, .5)), 1.0, 2, .5, .8), .635, .012), t.m('MULTIPLY', t.step(noise(t, t.v('MULTIPLY', P, (1.3, 8.0, .5)), 1.0, 2, .5, .8), .66, .015), .6)); t.l(t.mix(t.m('MULTIPLY', strk, .42), body.inputs[0].links[0].from_socket, lin('#4f9aa6')), body.inputs[0])
    k = t.m('MULTIPLY', t.m('MULTIPLY', t.step(down, .46, .40), .50), teal); mx = t.n('ShaderNodeMixShader'); t.l(k, mx.inputs[0]); t.l(gl.outputs[0], mx.inputs[1]); t.l(body.outputs[0], mx.inputs[2])
    # gold path: where the mirror looks (nearly) into the sun
    r = t.v('REFLECT', t.v('SCALE', I, s=-1.0), N); sd = (0, math.cos(math.radians(SUN_EL)), math.sin(math.radians(SUN_EL))); c = t.v('DOT_PRODUCT', r, sd)
    ang = t.m('MULTIPLY', t.m('ARCCOSINE', t.m('MINIMUM', c, 1.0)), 180 / math.pi)
    gn = noise(t, t.v('MULTIPLY', P, (.42, .95, .5)), 1.0, 2, .5, .4, '4D', t.m('MULTIPLY', T, .10)); th = t.m('ADD', 1.25, t.m('MULTIPLY', t.step(gn, .60, .17), 3.6))      # flat dashes, wide where the water leans
    g1 = t.m('MULTIPLY', t.m('SUBTRACT', 1.0, t.step(t.m('SUBTRACT', ang, th), 0.0, .10)), glit); rc = t.n('ShaderNodeRaycast'); t.l(t.v('ADD', P, (0, 0, .02)), rc.inputs['Position']); t.l(sdn(t, r), rc.inputs['Direction']); rc.inputs['Length'].default_value = 1500.0; g1 = t.m('MULTIPLY', g1, t.m('SUBTRACT', 1.0, rc.outputs['Is Hit'])); gold = t.n('ShaderNodeEmission'); gold.inputs[0].default_value = lin('#fff0b4'); gold.inputs[1].default_value = 1.12
    m2 = t.n('ShaderNodeMixShader'); t.l(t.m('MULTIPLY', g1, .92), m2.inputs[0]); t.l(mx.outputs[0], m2.inputs[1]); t.l(gold.outputs[0], m2.inputs[2])
    # a few pale lines of light lying on the water
    def field(o): return noise(t, t.v('ADD', t.v('MULTIPLY', P, (.15, .21, .2)), o), 1.0, 1, .5, .5, '4D', t.m('MULTIPLY', T, .05))
    e = .004; f0, fx, fy = field((3.7, 1.3, 0)), field((3.7 + e, 1.3, 0)), field((3.7, 1.3 + e, 0))
    gr = t.m('SQRT', t.m('ADD', t.m('POWER', t.m('SUBTRACT', fx, f0), 2.0), t.m('POWER', t.m('SUBTRACT', fy, f0), 2.0)))
    ds = t.m('DIVIDE', t.m('MULTIPLY', t.m('ABSOLUTE', t.m('SUBTRACT', f0, .47)), e / .18), t.m('MAXIMUM', gr, .0002))          # metres to the line
    msk = noise(t, t.v('MULTIPLY', P, (.23, .33, .3)), 1.0, 2, .5, 0, '4D', t.m('MULTIPLY', T, .06)); taper = t.step(msk, .61, .09)
    w = t.m('MULTIPLY', t.m('ADD', .006, t.m('MULTIPLY', vd, .0024)), taper)
    l2 = t.m('MULTIPLY', t.m('SUBTRACT', 1.0, t.step(t.m('SUBTRACT', ds, w), 0.0, .003)), t.step(taper, .08, .05)); l2 = t.m('MULTIPLY', l2, t.m('MULTIPLY', t.m('MULTIPLY', t.m('SUBTRACT', 1.0, t.step(vd, 40.0, 28.0)), t.m('SUBTRACT', 1.0, t.m('MULTIPLY', t.step(down, .4, .3), .55))), t.m('MULTIPLY', lin_, .85)))
    wl = t.n('ShaderNodeEmission'); wl.inputs[0].default_value = lin('#ffeedd'); wl.inputs[1].default_value = 1.0
    m3 = t.n('ShaderNodeMixShader'); t.l(t.m('MAXIMUM', t.m('MULTIPLY', L, .92), l2), m3.inputs[0]); t.l(m2.outputs[0], m3.inputs[1]); t.l(wl.outputs[0], m3.inputs[2])
    # air over the far water
    x, y, _ = xyz(t, P); d = t.m('SQRT', t.m('ADD', t.m('MULTIPLY', x, x), t.m('MULTIPLY', y, y))); hz = t.n('ShaderNodeEmission'); az = t.m('MULTIPLY_ADD', t.m('DIVIDE', y, t.m('MAXIMUM', d, 1.0)), .5, .5)
    t.l(t.mix(t.step(az, .82, .22), lin('#e2917f'), lin('#ffcd74')), hz.inputs[0]); m4 = t.n('ShaderNodeMixShader'); t.l(t.m('MULTIPLY', t.step(d, 900.0, 760.0), .72), m4.inputs[0]); t.l(m3.outputs[0], m4.inputs[1]); t.l(hz.outputs[0], m4.inputs[2])
    o = t.n('ShaderNodeOutputMaterial'); t.l(m4.outputs[0], o.inputs[0]); return m
