"""finish.py - what a studio does to the picture after it is painted: soft background in close-ups, light that bleeds, warm and dark
gradients, impact frames, flashes between places, grain. Everything in Blender's compositor, all numbers per picture.

  build(scene, f0, f1)   after camera and effects are in the scene"""
import bpy, math, sys
import numpy as np
sys.path.insert(0, '/root/work/anime/src')
import look, fx, fight
from look import NT, lin
FPS = 24.0
SUN_EL = 1.9                                   # degrees above the horizon, straight at +Y

# (second, spot of the blow = index in fx.HITS, first picture white or black, pictures of each)
IMPACT = [(9.21, 0, 'w'), (14.92, 4, 'b'), (19.68, 6, 'w'), (25.50, 7, 'w'), (29.12, 10, 'b'), (31.58, 11, 'w')]
# (second, height, seconds up, seconds down, colour at full height, colour it fades through, where it comes from): white-hot first, then a coloured glow round the blow, never a grey veil
GOLD, MINT = '#ff9a3c', '#3fe2c4'
FLASH = [(9.21, .42, .0, .20, '#f2fff4', MINT, 0), (14.92, .46, .0, .26, '#fff4da', GOLD, 4), (19.68, .62, .02, .38, '#dcfff4', MINT, 6), (20.90, .86, .16, .28, '#d9fff2', MINT, None), (24.50, .94, .10, .30, '#f2fff2', MINT, None),
         (25.50, .52, .0, .32, '#f4ffee', MINT, 7), (27.20, .92, .12, .28, '#fff6dc', GOLD, None), (29.88, .90, .02, .32, '#fff6e6', GOLD, ('h', 'pelvis')), (31.58, .48, .0, .26, '#f2fff4', MINT, 11), (33.12, .70, .0, .18, '#fff8ea', GOLD, ('m', 'head'))]
# (second, blur of the background in parts of the picture width)
SOFT = [(0, 0), (3.05, 0), (3.55, .0042), (4.55, .0042), (4.85, 0), (17.9, 0), (18.4, .0040), (20.3, .0034), (20.85, .0012), (21.0, 0), (26.6, 0), (27.0, .0042), (27.18, .0042), (27.21, 0), (32.5, 0), (32.9, .0030), (35.15, .0038), (35.42, 0), (41, 0)]

# (second, how much deeper the painted world gets, how strong the dark runs in from above and below): wide pictures deep, faces light
GRADE = [(0, .42, 1.), (2.9, .42, 1.), (3.7, .10, .35), (4.6, .10, .35), (5.2, .18, .6), (6.3, .18, .6), (6.86, .32, .8), (7.3, .32, .8), (7.8, .24, .6), (9.2, .24, .6), (10.9, .26, .6), (14.0, .24, .6), (14.5, .14, .4), (15.0, .16, .5), (15.8, .32, .8), (17.0, .28, .7),
         (17.7, .14, .4), (19.6, .14, .4), (20.1, .18, .5), (20.9, .18, .5), (21.8, .22, .6), (22.4, .32, .8), (22.8, .32, .8), (23.3, .38, .8), (24.2, .38, .8), (24.6, .24, .6), (25.5, .20, .5), (27.0, .18, .4), (27.4, .28, .6), (29.0, .28, .6), (29.9, .22, .6),
         (32.0, .24, .6), (32.8, .12, .4), (35.2, .12, .4), (35.9, .32, .8), (36.8, .40, 1.), (41, .42, 1.)]


class CT(NT):
    """compositor flavour of the little node writer"""
    def mixc(s, f, a, b, mode='MIX', clamp=False):
        n = s.n('ShaderNodeMix', data_type='RGBA', blend_type=mode)
        n.clamp_factor = True
        n.clamp_result = clamp
        s.put(n.inputs[0], f)
        s.put(n.inputs[6], a)
        s.put(n.inputs[7], b)
        return n.outputs[2]

    def val(s, name, v=0.):
        n = s.n('ShaderNodeValue')
        n.name = n.label = name
        n.outputs[0].default_value = v
        return n.outputs[0]

    def blur(s, img, size_px):
        n = s.n('CompositorNodeBlur')
        s.put(n.inputs['Image'], img)
        c = s.n('ShaderNodeCombineXYZ')
        s.put(c.inputs[0], size_px)
        s.put(c.inputs[1], size_px)
        s.l(c.outputs[0], n.inputs['Size'])
        try:
            n.inputs['Type'].default_value = 'Gaussian'
        except Exception:
            pass
        return n.outputs[0]


def project(p, t, cam=None):
    """where a place in the world is in the picture: x, y in 0..1, in front?"""
    e, a, roll, lens = cam or fx.cam(t)
    z = fx.nz(a - e)
    x = fx.nz(np.cross(z, fx.UP))
    y = np.cross(x, z)
    c, s = math.cos(math.radians(roll)), math.sin(math.radians(roll))
    x, y = x * c + y * s, y * c - x * s
    d = np.asarray(p, float) - e
    k = d @ z
    if k <= 1e-6:
        return .5, .5, False
    return .5 + (d @ x) / k * lens / 36, .5 + (d @ y) / k * lens / 36 * 16 / 9, True


def aov(scene):
    """figures and effects write 1 into the pass `fig`, the painted world nothing"""
    vl = scene.view_layers[0]
    if 'fig' not in [a.name for a in vl.aovs]:
        a = vl.aovs.add()
        a.name = 'fig'
        a.type = 'VALUE'
    n = 0
    for m in bpy.data.materials:
        if not m.use_nodes or m.name.startswith('E_') or 'lake' in m.name:
            continue
        if any(x.bl_idname == 'ShaderNodeOutputAOV' for x in m.node_tree.nodes):
            continue
        o = m.node_tree.nodes.new('ShaderNodeOutputAOV')
        o.aov_name = 'fig'
        o.inputs['Value'].default_value = 1.
        out = next((x for x in m.node_tree.nodes if x.bl_idname == 'ShaderNodeOutputMaterial' and x.inputs[0].is_linked), None)
        mx = out.inputs[0].links[0].from_node if out else None
        if mx is not None and mx.type == 'MIX_SHADER':                     # what is half clear counts half
            t = NT(m.node_tree)
            fac = mx.inputs[0].links[0].from_socket if mx.inputs[0].is_linked else mx.inputs[0].default_value
            clear = [mx.inputs[i].is_linked and mx.inputs[i].links[0].from_node.type == 'BSDF_TRANSPARENT' for i in (1, 2)]
            if clear[0]:
                t.put(o.inputs['Value'], fac)
            elif clear[1]:
                t.l(t.m('SUBTRACT', 1.0, fac), o.inputs['Value'])
        n += 1
    return n


def numbers(f0, f1):
    F = np.arange(f0, f1 + 1)
    V = {k: np.zeros(len(F)) for k in ('sx', 'sy', 'sun', 'soft', 'white', 'black', 'cx', 'cy', 'flash', 'fr', 'fg', 'fb', 'tr', 'tg', 'tb', 'ca', 'seed', 'fade', 'deep', 'run', 'ball')}
    for i, f in enumerate(F):
        t = f / FPS
        c = fx.cam(t)
        d = np.array([0, math.cos(math.radians(SUN_EL)), math.sin(math.radians(SUN_EL))])
        x, y, ok = project(c[0] + d * 1000, t, c)
        V['sx'][i], V['sy'][i] = np.clip(x, -2, 3), np.clip(y, -2, 3)
        V['sun'][i] = 0 if not ok else float(np.clip(1.25 - max(abs(x - .5) - .5, abs(y - .5) - .5, 0) / .55, 0, 1))
        V['soft'][i] = np.interp(t, *np.array(SOFT).T)
        G = np.array(GRADE).T
        V['deep'][i], V['run'][i] = np.interp(t, G[0], G[1]), np.interp(t, G[0], G[2])
        V['seed'][i] = (f * 7.31) % 97
        V['fade'][i] = 1 - fx.ease((t - 40.42) / .54)          # the film ends softly
        V['cx'][i] = V['cy'][i] = .5
        V['ball'][i] = .055
        for tb, h, first in IMPACT:
            fh = int(math.ceil(tb * FPS - .01))
            if fh <= f <= fh + 1:
                V['white' if (first == 'w') == (f == fh) else 'black'][i] = 1
                hit = fx.HITS[h]
                V['ball'][i] = .016 if hit[0] == fx.LAST else .055          # the last blow: fist and mask must be seen
                p = fx.spot(hit)
                V['cx'][i], V['cy'][i], _ = project(p, t, c)
            if fh <= f < fh + 6:
                V['ca'][i] = max(V['ca'][i], .022 * (1 - (f - fh) / 6) ** 1.5)
        rgb, tint, at = np.array([1., 1, 1]), np.array([1., 1, 1]), None
        for tb, amp, up, down, col, tn, wh in FLASH:
            v = amp * (float(np.clip(1 - (tb - t) / up, 0, 1)) if t < tb and up > 0 else 0. if t < tb - 1e-6 else float(np.clip(1 - (t - tb) / down, 0, 1)) ** 1.6)
            if v > V['flash'][i]:
                V['flash'][i], rgb, tint, at = v, np.array(lin(col)[:3]), np.array(lin(tn)[:3]), wh
        V['fr'][i], V['fg'][i], V['fb'][i] = rgb
        V['tr'][i], V['tg'][i], V['tb'][i] = tint
        if at is not None and not V['white'][i] and not V['black'][i]:
            p = fx.spot(fx.HITS[at]) if isinstance(at, int) else (fx.HERO if at[0] == 'h' else fx.MAST).at(at[1], t)
            x, y, ok = project(p, t, c)
            if ok:
                V['cx'][i], V['cy'][i] = np.clip(x, -.3, 1.3), np.clip(y, -.3, 1.3)
    return F, V


def shutter(t):
    """how long the lens stays open (parts of a picture): only where the camera whips round or races over the lake, not where it shakes"""
    c = next((c for n, a, b, c in fx.SHOTS if a - 1e-6 <= t < b - 1e-6), fx.SHOTS[-1][3])
    lo, hi = c.span
    a, b = c.at(max(t - .5 / FPS, lo), True), c.at(min(t + .5 / FPS, hi - 1e-4), True)
    u, v = fx.nz(a[1] - a[0]), fx.nz(b[1] - b[0])
    turn = math.degrees(math.acos(float(np.clip(u @ v, -1, 1)))) + math.degrees(np.linalg.norm(b[0] - a[0]) / 11)
    return .5 * float(fx.ease((turn - 3.2) / 3.5))          # degrees per picture


def smear(scene, f):
    """what runs past is drawn along its way, as in a painted whip pan. Needs the pass of movement, which costs two more looks at the whole
    scene, so it is switched on only for the fast pictures"""
    g = bpy.data.node_groups['FINISH']
    vb, rl = g.nodes['SMEAR'], g.nodes['PICTURE']
    k = shutter(f / FPS)
    if any(0 <= f - int(math.ceil(tb * FPS - .01)) <= 1 for tb, _, _ in IMPACT):          # ink is sharp
        k = 0.
    on = k > .02
    vl = scene.view_layers[0]
    vl.use_pass_vector = vl.use_pass_z = on
    pick = lambda S, *names: next(x for x in S if x.name in names)
    for b in (vb, g.nodes['SMEAR_MASK']):
        b.mute = not on
        if not on:
            continue
        g.links.new(pick(rl.outputs, 'Vector'), pick(b.inputs, 'Speed', 'Vector', 'Velocity'))
        g.links.new(pick(rl.outputs, 'Depth', 'Z'), pick(b.inputs, 'Z', 'Depth'))
        for n, v in (('Shutter', k), ('Samples', 48)):
            x = next((x for x in b.inputs if x.name == n), None)
            if x is not None:
                x.default_value = v
    return k


def build(scene, f0, f1, soft=True, grain=.030):
    fx.ready()
    import stage
    aov(scene)
    old = bpy.data.node_groups.get('FINISH')
    if old:
        bpy.data.node_groups.remove(old)
    g = bpy.data.node_groups.new('FINISH', 'CompositorNodeTree')
    g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    t = CT(g)
    rl = t.n('CompositorNodeRLayers')
    rl.scene = scene
    rl.name = 'PICTURE'
    vb = t.n('CompositorNodeVecBlur')
    vb.name = 'SMEAR'
    vb.mute = True
    t.l(rl.outputs['Image'], vb.inputs[0])
    img = vb.outputs[0]
    vm = t.n('CompositorNodeVecBlur')               # the mask of the figures runs along with them, or their sharp shape would stay behind like a ghost
    vm.name = 'SMEAR_MASK'
    vm.mute = True
    t.l(rl.outputs['fig'], vm.inputs[0])
    fig = t.m('MINIMUM', vm.outputs[0], 1.0)
    N = {k: t.val(k, v) for k, v in dict(ball=.055, sx=.5, sy=.5, sun=0, soft=0, white=0, black=0, cx=.5, cy=.5, flash=0, fr=1, fg=1, fb=1, tr=1, tg=1, tb=1, ca=0, seed=0, fade=1, deep=.2, run=.5).items()}
    W = scene.render.resolution_x * scene.render.resolution_percentage / 100
    co = t.n('CompositorNodeImageCoordinates')
    t.l(img, co.inputs[0])
    sp = t.n('ShaderNodeSeparateXYZ')
    t.l(co.outputs['Normalized'], sp.inputs[0])
    X, Y = sp.outputs[0], sp.outputs[1]

    # ---- soft background in close-ups; nothing of the figure bleeds into it
    size = t.m('MULTIPLY', N['soft'], W)
    inv = t.m('SUBTRACT', 1.0, fig)
    part = t.v('SCALE', img, s=inv)
    b, w = t.blur(part, size), t.blur(inv, size)
    far = t.v('SCALE', b, s=t.m('DIVIDE', 1.0, t.m('MAXIMUM', w, .004)))
    pic = t.mixc(t.m('MULTIPLY', t.m('GREATER_THAN', N['soft'], .0001), inv), img, far)

    # ---- light that bleeds: a tight one round everything bright, a wide one from what glows
    d1 = t.blur(pic, W * .0052)
    pic = t.mixc(.34, pic, t.v('MAXIMUM', pic, d1))
    bw = t.n('CompositorNodeRGBToBW')
    t.l(img, bw.inputs[0])
    hot = t.step(bw.outputs[0], .80, .22)
    src = t.v('SCALE', img, s=hot)
    b1, b2 = t.blur(src, W * .011), t.blur(src, W * .045)
    pic = t.v('ADD', pic, t.v('ADD', t.v('SCALE', b1, s=.10), t.v('SCALE', b2, s=.11)))

    # ---- warm light round the sun, darker and cooler towards the upper corners
    dx = t.m('MULTIPLY', t.m('SUBTRACT', X, N['sx']), 16 / 9)
    dy = t.m('MULTIPLY', t.m('SUBTRACT', Y, N['sy']), 1.25)
    r2 = t.m('ADD', t.m('MULTIPLY', dx, dx), t.m('MULTIPLY', dy, dy))
    g1 = t.m('EXPONENT', t.m('MULTIPLY', r2, -1 / .11))
    g2 = t.m('EXPONENT', t.m('MULTIPLY', r2, -1 / .62))
    warm = t.m('MULTIPLY', t.m('ADD', t.m('MULTIPLY', g1, .22), t.m('MULTIPLY', g2, .13)), N['sun'])
    warm = t.m('MULTIPLY', warm, t.m('SUBTRACT', 1.0, t.m('MULTIPLY', fig, .55)))          # the figures stand in front of the light
    pic = t.mixc(1.0, pic, t.v('SCALE', tuple(lin('#ff9a4a')[:3]), s=warm), 'SCREEN')
    top = t.step(Y, .86, .30)
    pic = t.mixc(t.m('MULTIPLY', top, .85), pic, t.v('MULTIPLY', pic, (.74, .86, .94)))
    vx, vy = t.m('MULTIPLY', t.m('SUBTRACT', X, .5), 1.55), t.m('MULTIPLY', t.m('SUBTRACT', Y, .5), 1.30)
    vr = t.m('SQRT', t.m('ADD', t.m('MULTIPLY', vx, vx), t.m('MULTIPLY', vy, vy)))
    pic = t.mixc(t.m('MULTIPLY', t.step(vr, .86, .36), .55), pic, t.v('MULTIPLY', pic, (.52, .44, .62)))

    # ---- deeper: the world goes down more than the figures, so they stand out; dusk runs in from above and below
    ex = t.m('ADD', 1.0, t.m('MULTIPLY', N['deep'], t.m('SUBTRACT', 1.0, t.m('MULTIPLY', fig, .72))))
    q = t.n('ShaderNodeSeparateXYZ')
    t.l(t.v('MAXIMUM', pic, (0, 0, 0)), q.inputs[0])
    w = t.n('ShaderNodeCombineXYZ')
    for i in range(3):
        t.l(t.m('POWER', q.outputs[i], ex), w.inputs[i])
    pic = w.outputs[0]
    run = t.m('MULTIPLY', N['run'], t.m('SUBTRACT', 1.0, t.m('MULTIPLY', fig, .65)))
    pic = t.mixc(t.m('MULTIPLY', run, t.step(Y, .95, .45)), pic, t.v('MULTIPLY', pic, (.36, .64, .78)))
    pic = t.mixc(t.m('MULTIPLY', run, t.step(t.m('SUBTRACT', 1.0, Y), 1.0, .42)), pic, t.v('MULTIPLY', pic, (.50, .46, .70)))

    # ---- impact frames: ink and paper, lines out of the blow
    hx, hy = t.m('MULTIPLY', t.m('SUBTRACT', X, N['cx']), 16 / 9), t.m('SUBTRACT', Y, N['cy'])
    hr = t.m('SQRT', t.m('ADD', t.m('ADD', t.m('MULTIPLY', hx, hx), t.m('MULTIPLY', hy, hy)), 1e-5))
    c = t.n('ShaderNodeCombineXYZ')
    t.l(t.m('MULTIPLY', t.m('DIVIDE', hx, hr), 9.0), c.inputs[0])
    t.l(t.m('MULTIPLY', t.m('DIVIDE', hy, hr), 9.0), c.inputs[1])
    t.l(N['seed'], c.inputs[2])
    no = t.n('ShaderNodeTexNoise')
    t.l(c.outputs[0], no.inputs['Vector'])
    no.inputs['Scale'].default_value = 1.7
    no.inputs['Detail'].default_value = 3
    ray = t.step(t.m('SUBTRACT', no.outputs[0], t.m('SUBTRACT', .66, t.m('MULTIPLY', hr, .22))), .0, .012)
    ray = t.m('MULTIPLY', ray, t.step(hr, .24, .05))
    L = bw.outputs[0]
    ink_f = t.m('SUBTRACT', 1.0, t.step(L, .46, .05))                      # figures: nearly all ink, light only on the brightest parts
    ink_b = t.m('MULTIPLY', t.m('SUBTRACT', 1.0, t.step(L, .045, .012)), .8)
    ink = t.m('ADD', t.m('MULTIPLY', ink_f, fig), t.m('MULTIPLY', t.m('MAXIMUM', ink_b, ray), inv))
    star = t.m('SUBTRACT', 1.0, t.step(hr, N['ball'], .02))
    paper, black = lin('#fbf4e6'), lin('#120e1c')
    whi = t.mixc(t.m('MULTIPLY', ink, t.m('SUBTRACT', 1.0, star)), paper, black)
    bla = t.mixc(t.m('MAXIMUM', t.m('MULTIPLY', t.m('SUBTRACT', 1.0, ink_f), fig), t.m('MAXIMUM', t.m('MULTIPLY', ray, inv), star)), black, paper)
    # in the black one the figures keep a light edge, so they do not drown
    e = t.blur(fig, W * .0016)
    rim = t.m('MULTIPLY', t.m('MULTIPLY', t.m('MULTIPLY', e, t.m('SUBTRACT', 1.0, e)), 4.0), 1.0)
    bla = t.mixc(t.step(rim, .55, .15), bla, paper)
    pic = t.mixc(N['white'], pic, whi)
    pic = t.mixc(N['black'], pic, bla)

    # ---- flashes, a breath of colour error in the blows, grain
    fc = t.n('ShaderNodeCombineXYZ')
    for i, k in enumerate(('fr', 'fg', 'fb')):
        t.l(N[k], fc.inputs[i])
    calm = t.m('SUBTRACT', 1.0, t.m('MAXIMUM', N['white'], N['black']))
    tc = t.n('ShaderNodeCombineXYZ')
    for i, k in enumerate(('tr', 'tg', 'tb')):
        t.l(N[k], tc.inputs[i])
    k = t.m('MULTIPLY', N['flash'], calm)
    big = t.step(k, .66, .34)
    glow = t.m('EXPONENT', t.m('MULTIPLY', t.m('MULTIPLY', hr, hr), -1 / .30))
    k = t.m('MINIMUM', 1.0, t.m('MULTIPLY', k, t.m('ADD', big, t.m('MULTIPLY', t.m('SUBTRACT', 1.0, big), t.m('ADD', .35, t.m('MULTIPLY', glow, 1.25))))))
    col = t.mixc(t.step(k, .52, .40), tc.outputs[0], fc.outputs[0])
    pic = t.v('ADD', t.v('SCALE', pic, s=t.m('SUBTRACT', 1.0, t.m('MINIMUM', 1.0, t.m('MULTIPLY', k, t.m('ADD', .80, t.m('MULTIPLY', big, .26)))))), t.v('SCALE', col, s=k))
    ld = t.n('CompositorNodeLensdist')
    t.l(pic, ld.inputs['Image'])
    t.l(N['ca'], ld.inputs['Dispersion'])
    pic = ld.outputs[0]
    px = t.n('ShaderNodeVectorMath', operation='SCALE')
    t.l(co.outputs['Pixel'], px.inputs[0])
    px.inputs['Scale'].default_value = .55 * 2560 / max(W, 1) if W < 1300 else .55
    s3 = t.n('ShaderNodeSeparateXYZ')
    t.l(px.outputs[0], s3.inputs[0])
    c3 = t.n('ShaderNodeCombineXYZ')
    t.l(s3.outputs[0], c3.inputs[0])
    t.l(s3.outputs[1], c3.inputs[1])
    t.l(N['seed'], c3.inputs[2])
    gn = t.n('ShaderNodeTexNoise')
    t.l(c3.outputs[0], gn.inputs['Vector'])
    gn.inputs['Scale'].default_value = 1.0
    gn.inputs['Detail'].default_value = 1.0
    pic = t.v('SCALE', pic, s=t.m('ADD', 1.0, t.m('MULTIPLY', t.m('SUBTRACT', gn.outputs[0], .5), grain * 3.2)))
    pic = t.mixc(N['fade'], lin('#0c0915'), pic)
    out = t.n('NodeGroupOutput')
    t.l(pic, out.inputs[0])
    scene.compositing_node_group = g
    scene.render.use_compositing = True
    F, V = numbers(f0, f1)
    if not soft:
        V['soft'] *= 0
    B = stage.Bag(g, 'finish', 'NODETREE')
    for k, v in V.items():
        B.fc(f'nodes["{k}"].outputs[0].default_value', 0, F, v, interp=0 if k in ('white', 'black', 'ball', 'cx', 'cy', 'seed', 'fr', 'fg', 'fb') else 1)
    return g
