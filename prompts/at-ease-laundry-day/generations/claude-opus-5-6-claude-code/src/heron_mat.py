"""Materials of the Heron. All read the rest position, so dirt stays on the steel when a joint turns.
scene['wet'] = 0..1 wets everything (0 = dry)."""
import bpy

import kit
from kit import Nodes, srgb


def wetness(N, up=None):
    a = N.new('ShaderNodeAttribute', attribute_name='wet', attribute_type='VIEW_LAYER')
    return a.outputs['Fac']


def finish(N, col, rough, metal, nrm, wet_dark=.45, wet_rough=.16, spec=.4, P=None, **kw):
    """Darker and glossier with scene['wet'], with a broken film of water."""
    w = wetness(N)
    if P is not None:
        film = N.step(N.noise(P, 3.2, 5, .6, stretch=(1., 1., .25)), .30, .62, .45, 1.)
        w = N.math('MULTIPLY', w, film)
    col = N.mix(N.math('MULTIPLY', w, wet_dark), col, (0., 0., 0., 1.))
    r = N.math('ADD', N.math('MULTIPLY', rough, N.math('SUBTRACT', 1., w)), N.math('MULTIPLY', w, wet_rough))
    b = N.bsdf(col, r, metal, nrm, Specular_IOR_Level=spec, **kw)
    N.out(b)
    return b


def ao(N, dist, inside=False, samples=4):
    a = N.new('ShaderNodeAmbientOcclusion', samples=samples, inside=inside, only_local=False)
    a.inputs['Distance'].default_value = dist
    return a.outputs['AO']


def voro(N, vec, scale, feature='F1', rnd=1.):
    v = N.new('ShaderNodeTexVoronoi', feature=feature)
    N.put(v.inputs['Vector'], vec)
    v.inputs['Scale'].default_value = scale
    v.inputs['Randomness'].default_value = rnd
    return v


def warp(N, P, scale, amount):
    n = N.new('ShaderNodeTexNoise')
    N.put(n.inputs['Vector'], P)
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = 3
    a = N.new('ShaderNodeVectorMath', operation='SUBTRACT')
    N.put(a.inputs[0], n.outputs['Color'])
    a.inputs[1].default_value = (.5, .5, .5)
    b = N.new('ShaderNodeVectorMath', operation='SCALE')
    N.put(b.inputs[0], a.outputs[0])
    b.inputs['Scale'].default_value = amount
    c = N.new('ShaderNodeVectorMath', operation='ADD')
    N.put(c.inputs[0], P)
    N.put(c.inputs[1], b.outputs[0])
    return c.outputs[0]


RUST = srgb(55, 41, 33), srgb(99, 73, 54)


def turned(N, P, x, y, z):
    """P turned about its axes (degrees): for scratches that run in another direction."""
    m = N.new('ShaderNodeVectorRotate', rotation_type='EULER_XYZ')
    N.put(m.inputs['Vector'], P)
    m.inputs['Rotation'].default_value = tuple(q * .0174533 for q in (x, y, z))
    return m.outputs[0]


def paint(name, c1, c2, rust=1., moss=1., wear=1., lichen=1., close=False, chalk=srgb(214, 212, 202), chips=0.):
    """Marine paint after forty years outside, built up like the real thing: steel, brown rust, old primer, a chalky top
    coat that cracks and flakes, stains under every bare spot, runs, scratches, algae."""
    m = bpy.data.materials.new(name)
    N = Nodes(m)
    M = lambda op, a, b=0., c=None, clamp=False: N.math(op, a, b, c, clamp)
    P, up = N.attr('rest'), N.xyz(N.attr('restn'))[2]
    big, mid, fine = N.noise(P, .19, 5), N.noise(P, 1.5, 9, .62), N.noise(P, 17., 7, .62)
    grit = N.noise(P, 120., 4, .6)
    run = N.noise(P, 1.7, 8, .62, stretch=(1., 1., .055))        # broad runs
    thin = N.noise(P, 8.5, 6, .6, stretch=(1., 1., .035))        # thin tear lines
    isl = N.new('ShaderNodeNewGeometry').outputs['Random Per Island']
    near, far = ao(N, .07 if close else .12), ao(N, .9)
    seam = N.step(M('MULTIPLY_ADD', M('SUBTRACT', fine, .5), .8, near), .80, .40)       # beside bolts, in joints
    e = kit.edge_wear(N, .022 if close else .035, P, 3.4)
    # ---- where the coat has gone: crisp islands, more of them at edges, bolts and in some areas
    area = N.step(M('MULTIPLY_ADD', N.noise(P, .55, 4, .6), .65, M('MULTIPLY', mid, .35)), .46, .62)
    odds = M('MULTIPLY_ADD', e, .085 * wear, M('MULTIPLY_ADD', seam, .055 * rust, M('MULTIPLY_ADD', area, .125 if close else .135, chips - (.052 if close else .092))))
    odds = M('MULTIPLY_ADD', isl, .022, odds)
    fl = N.noise(warp(N, P, 6., .05), 6.5 if close else 2.3, 13 if close else 11, .62)
    f = M('ADD', fl, odds)
    bare = N.step(f, .640, .647)
    prim = N.step(f, .622, .629)
    stain = N.step(f, .47, .66)
    # ---- the skin of cracks in the top coat, only where it is about to go
    w1 = warp(N, P, 11., .035)
    k1, k2 = voro(N, w1, 15. if close else 8., 'DISTANCE_TO_EDGE'), voro(N, w1, 47. if close else 22., 'DISTANCE_TO_EDGE')
    zone = N.step(M('ADD', f, M('MULTIPLY', M('SUBTRACT', fine, .5), .12)), .52, .60)
    crack = M('MULTIPLY', M('MAXIMUM', N.step(k1.outputs['Distance'], .030, .008), M('MULTIPLY', N.step(k2.outputs['Distance'], .040, .012), N.step(f, .56, .62))), zone, clamp=True)
    crack = M('MULTIPLY', crack, M('SUBTRACT', 1., prim))
    # ---- scratches: bundles in three directions
    sc = None
    for x, y, z, th in ((0, 0, 25, .700), (70, 20, -35, .705), (20, 80, 60, .71)):
        q = N.noise(turned(N, P, x, y, z), 38. if close else 16., 2, .5, stretch=(1., .018, 1.))
        q = N.step(q, th, th + .02)
        sc = q if sc is None else M('MAXIMUM', sc, q)
    sc = M('MULTIPLY', M('MULTIPLY', sc, N.step(N.noise(P, .9, 3, .5), .48, .62)), M('SUBTRACT', 1., prim))
    # ---- colour of the coat: every plate has aged a little differently, sun side chalked white
    col = N.mix(N.step(big, .32, .70), c1, c2)
    col = N.mix(M('MULTIPLY', isl, .32), col, tuple(x * .74 for x in c2[:3]) + (1,))
    col = N.mix(M('MULTIPLY', N.step(M('MULTIPLY_ADD', mid, .7, M('MULTIPLY', fine, .3)), .46, .70), .50), col, chalk)
    col = N.mix(M('MULTIPLY', N.step(up, .2, 1.), .25), col, chalk)
    col = N.mix(M('MULTIPLY', N.step(fine, .54, .72), .22), col, srgb(120, 120, 112))
    # grime: runs, tear lines and everything the rain does not reach
    dirt = srgb(88, 84, 72)
    col = N.mix(M('MULTIPLY', N.step(run, .50, .74), .50), col, dirt)
    col = N.mix(M('MULTIPLY', N.step(thin, .56, .74), .40), col, dirt)
    col = N.mix(M('MULTIPLY', N.step(M('MULTIPLY_ADD', mid, .5, far), 1.12, .62), .45), col, srgb(74, 69, 58))
    col = N.mix(M('MULTIPLY', seam, .55), col, srgb(74, 62, 48))
    # rust that bled into the coat, and ran down from there
    bleed = M('MULTIPLY', M('MULTIPLY', stain, N.step(run, .40, .60)), .75 * rust, clamp=True)
    bleed = M('MAXIMUM', bleed, M('MULTIPLY', M('MULTIPLY', N.step(thin, .53, .66), N.step(M('MULTIPLY_ADD', run, .5, M('MULTIPLY', f, .5)), .44, .58)), .75 * rust), clamp=True)
    col = N.mix(bleed, col, N.mix(N.step(fine, .35, .7), srgb(126, 98, 72), srgb(92, 70, 52)))
    col = N.mix(M('MULTIPLY', sc, .75), col, N.mix(N.step(fine, .4, .6), srgb(120, 112, 98), srgb(210, 208, 200)))
    col = N.mix(M('MULTIPLY', crack, .85), col, srgb(62, 48, 38))
    # ---- bare spots: a rim of grey-green primer, then rust in two tones with darker pits
    col = N.mix(prim, col, N.mix(N.step(fine, .3, .7), srgb(120, 118, 102), srgb(148, 144, 126)))
    rc = N.mix(N.step(M('MULTIPLY_ADD', fine, .6, M('MULTIPLY', mid, .4)), .36, .62), RUST[0], RUST[1])
    rc = N.mix(M('MULTIPLY', N.step(grit, .48, .68), .45), rc, srgb(36, 29, 25))
    rc = N.mix(M('MULTIPLY', N.step(fine, .60, .76), .5), rc, srgb(132, 100, 72))
    col = N.mix(bare, col, rc)
    # ---- lichen: small grey-green crusts with a ragged edge, in colonies
    PW = warp(N, P, 24., .045)
    v2, v3 = voro(N, PW, 21.), voro(N, PW, 55.)
    rag = M('MULTIPLY', M('SUBTRACT', fine, .5), .55)
    where = N.step(N.noise(P, .8, 6, .62), .54, .64)
    l2 = M('MULTIPLY', N.step(M('ADD', v2.outputs['Distance'], rag), .30, .24), N.step(N.xyz(v2.outputs['Color'])[1], .55, .60))
    l3 = M('MULTIPLY', N.step(M('ADD', v3.outputs['Distance'], rag), .34, .26), N.step(N.xyz(v3.outputs['Color'])[0], .50, .55))
    li = M('MULTIPLY', M('MULTIPLY', M('MAXIMUM', l2, l3), where), lichen * .8, clamp=True)
    col = N.mix(li, col, N.mix(N.step(fine, .35, .7), srgb(118, 122, 100), srgb(160, 162, 142)))
    # thin moss film and algae where water stands
    mo = M('MULTIPLY', N.step(up, .30, .88), N.step(M('MULTIPLY_ADD', big, .45, M('MULTIPLY', mid, .55)), .42, .58))
    mo = M('MAXIMUM', mo, M('MULTIPLY', N.step(M('MULTIPLY_ADD', mid, .55, far), .98, .60), .50))
    mo = M('MULTIPLY', mo, M('MULTIPLY', N.step(M('MULTIPLY_ADD', fine, .8, M('MULTIPLY', grit, .2)), .36, .58), moss), clamp=True)
    mc = N.mix(N.step(fine, .3, .72), srgb(52, 54, 32), srgb(98, 102, 58))
    col = N.mix(M('MULTIPLY', mo, .85), col, mc)
    col = N.mix(M('MULTIPLY', M('SUBTRACT', grit, .5), .5, clamp=True), col, srgb(48, 46, 42))
    ro = M('MULTIPLY_ADD', fine, .20, .58)
    ro = M('MAXIMUM', ro, M('MULTIPLY', M('MAXIMUM', bare, M('MAXIMUM', mo, li)), .90))
    # ---- relief: slow dents of thin plate, brush marks, the step at the edge of the coat, lifted flakes, pits, crusts
    nrm = N.bump(N.noise(P, .9, 2, .5), .05, .5)
    lift = N.step(f, .585, .622)                                 # the coat curls up before it breaks off
    h = M('MULTIPLY_ADD', M('SUBTRACT', 1., prim), .55, M('MULTIPLY', M('SUBTRACT', 1., bare), .45))
    h = M('MULTIPLY_ADD', M('MULTIPLY', lift, M('SUBTRACT', 1., prim)), .8, h)
    h = M('SUBTRACT', h, M('MULTIPLY', crack, .6))
    h = M('SUBTRACT', h, M('MULTIPLY', sc, .3))
    nrm = N.bump(h, .0028 if close else .005, 1., nrm)
    nrm = N.bump(M('MULTIPLY', bare, M('MULTIPLY_ADD', grit, .4, fine)), .006 if close else .011, .9, nrm)
    nrm = N.bump(M('MULTIPLY', M('MAXIMUM', li, mo), M('MULTIPLY_ADD', fine, .8, .2)), .007 if close else .016, .9, nrm)
    if close:
        nrm = N.bump(M('MULTIPLY_ADD', grit, .7, fine), .0022, .7, nrm)
    finish(N, col, ro, 0., nrm, P=P, wet_dark=.26, wet_rough=.24)
    return m


def metal(name, tone, rust, rough, pits=1., crisp=False):
    """Machine steel: dark, oxidised, bright only where things rub. crisp = machined parts seen from close by:
    thin even rust in the corners, tool scratches, sharp edges."""
    m = bpy.data.materials.new(name)
    N = Nodes(m)
    M = N.math
    P = N.attr('rest')
    mid, fine, grit = N.noise(P, 2.2, 9, .64), N.noise(P, 21., 6, .62), N.noise(P, 130., 3, .6)
    near = ao(N, .05 if crisp else .12)
    e = kit.edge_wear(N, .0035 if crisp else .012, P, 9. if crisp else 6.)
    r = N.step(M('MULTIPLY_ADD', mid, .72, M('MULTIPLY', fine, .28)), .64 - .34 * rust, .72 - .30 * rust)
    r = M('MAXIMUM', r, N.step(M('MULTIPLY_ADD', fine, .5, near), 1.02, .62), clamp=True)
    r = M('MULTIPLY', r, M('SUBTRACT', 1., M('MULTIPLY', e, .55)), clamp=True)
    rc = N.mix(N.step(fine, .28, .74), RUST[0], RUST[1])
    rc = N.mix(M('MULTIPLY', N.step(grit, .42, .7), .4), rc, srgb(36, 30, 27))
    col = N.mix(r, tone, rc)
    if crisp:
        col = N.mix(M('MULTIPLY', N.step(mid, .40, .66), .45), col, srgb(70, 62, 54))
        q = M('MAXIMUM', N.step(N.noise(turned(N, P, 20, 40, 25), 60., 2, .5, stretch=(1., .02, 1.)), .66, .69), N.step(N.noise(turned(N, P, -50, 10, -40), 45., 2, .5, stretch=(1., .02, 1.)), .67, .70))
        col = N.mix(M('MULTIPLY', q, .6), col, srgb(178, 174, 166))
        col = N.mix(M('MULTIPLY', e, .55), col, srgb(168, 162, 152))
    col = N.mix(M('MULTIPLY', N.step(near, .75, .25), .6), col, srgb(26, 24, 21))
    if crisp:
        nrm = N.bump(M('SUBTRACT', M('MULTIPLY', fine, M('MULTIPLY_ADD', r, .5, .15)), M('MULTIPLY', q, .35)), .0012 * pits, .6)
        nrm = N.bump(grit, .0007 * pits, .5, nrm)
    else:
        nrm = N.bump(M('MULTIPLY_ADD', r, .8, fine), .005 * pits, .7)
        nrm = N.bump(grit, .0015 * pits, .5, nrm)
    ro = M('ADD', M('MULTIPLY', r, .34 if crisp else .42), M('MULTIPLY_ADD', fine, .22, rough))
    finish(N, col, ro, M('MULTIPLY', M('SUBTRACT', 1., r), .95), nrm, P=P, wet_dark=.22, wet_rough=.30)
    return m


def rubber():
    """Old moulded rubber: matt grey-black, a net of fine cracks, bleached and scuffed light on top, dust in the seam."""
    m = bpy.data.materials.new('her_rubber')
    N = Nodes(m)
    M = lambda op, a, b=0., c=None, clamp=False: N.math(op, a, b, c, clamp)
    P, up = N.attr('rest'), N.attr('restn')
    mid, fine, grit = N.noise(P, 4.5, 7, .62), N.noise(P, 38., 6, .62), N.noise(P, 210., 3, .6)
    near = ao(N, .03)
    e = kit.edge_wear(N, .010, P, 7.)
    w = warp(N, P, 14., .03)
    c1, c2 = voro(N, w, 30., 'DISTANCE_TO_EDGE'), voro(N, w, 74., 'DISTANCE_TO_EDGE')
    crack = M('MULTIPLY', N.step(c1.outputs['Distance'], .024, .006), N.step(mid, .50, .62))
    crack = M('MAXIMUM', crack, M('MULTIPLY', M('MULTIPLY', N.step(c2.outputs['Distance'], .050, .014), N.step(mid, .50, .64)), .7))
    # 'back' = the side of the finger that lay in the sun at rest (its nail side, away from the machine)
    d = N.new('ShaderNodeVectorMath', operation='DOT_PRODUCT')
    N.put(d.inputs[0], up)
    d.inputs[1].default_value = (.45, -.78, .43)
    sun = N.step(d.outputs['Value'], -.1, .95)
    sc = N.noise(turned(N, P, 10, 30, 40), 42., 2, .5, stretch=(1., .03, 1.))
    sc2 = N.noise(turned(N, P, 80, -20, 10), 30., 2, .5, stretch=(1., .03, 1.))
    sc = M('MAXIMUM', N.step(sc, .67, .70), N.step(sc2, .68, .71))
    col = N.mix(N.step(mid, .3, .72), srgb(56, 56, 54), srgb(80, 78, 74))
    col = N.mix(M('MULTIPLY', sun, M('MULTIPLY_ADD', N.step(M('MULTIPLY_ADD', fine, .4, M('MULTIPLY', mid, .6)), .38, .62), .55, .15)), col, srgb(118, 116, 110))
    col = N.mix(M('MULTIPLY', N.step(fine, .52, .72), .30), col, srgb(104, 101, 94))
    col = N.mix(M('MULTIPLY', e, .40), col, srgb(116, 113, 106))
    col = N.mix(M('MULTIPLY', sc, .55), col, srgb(132, 129, 122))
    col = N.mix(M('MULTIPLY', N.step(near, .82, .40), .70), col, N.mix(N.step(mid, .4, .62), srgb(98, 92, 78), srgb(70, 74, 48)))
    col = N.mix(crack, col, srgb(20, 20, 19))
    h = M('SUBTRACT', M('MULTIPLY', fine, .35), crack)
    h = M('SUBTRACT', h, M('MULTIPLY', sc, .25))
    nrm = N.bump(h, .0035, .9)
    nrm = N.bump(grit, .0016, .7, nrm)
    finish(N, col, M('MULTIPLY_ADD', fine, .14, .76), 0., nrm, wet_dark=.18, wet_rough=.46, spec=.3, P=P)
    return m


def hose_mat():
    """For curves (no rest attribute there): object coordinates."""
    m = bpy.data.materials.new('her_hose')
    N = Nodes(m)
    P = N.new('ShaderNodeTexCoord').outputs['Object']
    f, g = N.noise(P, 6., 6, .6), N.noise(P, 60., 4, .6)
    col = N.mix(N.step(f, .35, .7), srgb(34, 33, 31), srgb(70, 67, 60))
    col = N.mix(N.math('MULTIPLY', N.step(g, .5, .7), .3), col, srgb(104, 99, 88))
    finish(N, col, N.math('MULTIPLY_ADD', g, .2, .62), 0., N.bump(g, .003, .6), wet_dark=.3)
    return m


def black():
    """Inside of the machine: soot, dust, never fully black."""
    m = bpy.data.materials.new('her_black')
    N = Nodes(m)
    P, up = N.attr('rest'), N.xyz(N.attr('restn'))[2]
    f = N.noise(P, 5., 7, .62)
    col = N.mix(N.step(f, .3, .75), srgb(26, 26, 25), srgb(52, 47, 40))
    col = N.mix(N.math('MULTIPLY', N.step(up, .3, .9), .5), col, srgb(84, 78, 62))
    finish(N, col, .88, 0., N.bump(f, .01, .6), wet_dark=.25)
    return m


def velvet():
    m = bpy.data.materials.new('her_velvet')
    N = Nodes(m)
    N.out(N.bsdf(srgb(16, 17, 18), .75, 0., None, Specular_IOR_Level=.25))
    return m


def blade(name='her_blade', c1=srgb(232, 222, 202), c2=srgb(200, 188, 168), metallic=.10):
    """Iris leaves: worn grey-brown metal, half matt so that they show in soft light. Every leaf has its own tone."""
    m = bpy.data.materials.new(name)
    N = Nodes(m)
    M = N.math
    P = N.attr('rest')
    r = N.new('ShaderNodeObjectInfo').outputs['Random']
    f, s = N.noise(P, 9., 6, .6), N.noise(P, 30., 5, .7)
    col = N.mix(N.step(M('MULTIPLY_ADD', f, .6, M('MULTIPLY', r, .4)), .28, .72), c1, c2)
    col = N.mix(M('MULTIPLY', N.step(s, .56, .74), .45), col, srgb(82, 68, 54))
    q = N.step(N.noise(turned(N, P, 80, 0, 15), 50., 2, .5, stretch=(1., .03, 1.)), .66, .69)
    col = N.mix(M('MULTIPLY', q, .5), col, srgb(196, 188, 174))
    near = ao(N, .05)
    col = N.mix(M('MULTIPLY', N.step(near, .9, .45), .7), col, srgb(40, 34, 28))
    N.out(N.bsdf(col, M('MULTIPLY_ADD', f, .20, .38), metallic, N.bump(s, .001, .4)))
    return m


def lens(name, dirt=1., tint=srgb(238, 240, 235)):
    """Old optical glass with dust, dried drops and water runs on it."""
    m = bpy.data.materials.new(name)
    N = Nodes(m)
    P = N.attr('rest')
    g = N.new('ShaderNodeNewGeometry')
    n1, n2, n3 = N.noise(P, 3., 8, .66), N.noise(P, 6., 7, .62, stretch=(1., 1., .10)), N.noise(P, 40., 5, .6)
    rings = voro(N, warp(N, P, 20., .02), 13.)
    ring = N.math('MULTIPLY', N.step(rings.outputs['Distance'], .22, .27), N.step(rings.outputs['Distance'], .34, .29))
    ring = N.math('MULTIPLY', ring, N.step(N.xyz(rings.outputs['Color'])[2], .55, .6))
    low = N.step(N.xyz(P)[2], 26.3, 25.4)
    d = N.math('MULTIPLY', N.step(n1, .46, .80), .10)
    d = N.math('ADD', d, N.math('MULTIPLY', N.step(n2, .54, .74), .12))
    d = N.math('ADD', d, N.math('MULTIPLY', ring, .12))
    d = N.math('ADD', d, N.math('MULTIPLY', N.math('MULTIPLY', low, N.step(n1, .3, .6)), .30))
    d = N.math('MULTIPLY', d, N.math('MULTIPLY_ADD', n3, .8, .55))
    w = wetness(N)
    d = N.math('MULTIPLY', d, N.math('MULTIPLY_ADD', w, -.6, dirt), clamp=True)
    # what the camera sees: clear refraction under a strong soft reflection (old coated optics). Light on its way to the
    # iris passes straight through, otherwise Cycles leaves everything behind the glass black.
    refr = N.new('ShaderNodeBsdfRefraction')
    refr.inputs['Color'].default_value, refr.inputs['Roughness'].default_value, refr.inputs['IOR'].default_value = tint, 0., 1.35
    glo = N.new('ShaderNodeBsdfGlossy')
    glo.inputs['Color'].default_value = srgb(226, 232, 236)
    N.put(glo.inputs['Roughness'], N.math('MULTIPLY_ADD', n1, .06, .015))
    fr = N.new('ShaderNodeFresnel')
    fr.inputs['IOR'].default_value = 2.25
    seen = N.new('ShaderNodeMixShader')
    N.put(seen.inputs[0], fr.outputs[0])
    N.t.links.new(refr.outputs[0], seen.inputs[1])
    N.t.links.new(glo.outputs[0], seen.inputs[2])
    free = N.new('ShaderNodeBsdfTransparent')
    free.inputs[0].default_value = tint
    lp = N.new('ShaderNodeLightPath')
    clear = N.new('ShaderNodeMixShader')
    N.put(clear.inputs[0], N.math('MAXIMUM', lp.outputs['Is Shadow Ray'], lp.outputs['Is Diffuse Ray']))
    N.t.links.new(seen.outputs[0], clear.inputs[1])
    N.t.links.new(free.outputs[0], clear.inputs[2])
    dust = N.new('ShaderNodeBsdfDiffuse')
    dust.inputs[0].default_value = srgb(150, 146, 132)
    x = N.new('ShaderNodeMixShader')
    N.put(x.inputs[0], d)
    N.t.links.new(clear.outputs[0], x.inputs[1])
    N.t.links.new(dust.outputs[0], x.inputs[2])
    N.out(x)
    return m


def coated():
    """Inner lens element: dark glass with a faint blue-green coating."""
    m = bpy.data.materials.new('her_lens2')
    N = Nodes(m)
    N.out(N.bsdf(srgb(12, 18, 20), .04, 0., None, Coat_Weight=1., Coat_Roughness=.02, Coat_IOR=1.45, Coat_Tint=srgb(150, 200, 205)))
    return m


def soil():
    m = bpy.data.materials.new('her_soil')
    N = Nodes(m)
    P = N.attr('rest')
    f, g = N.noise(P, 12., 8, .65), N.noise(P, 70., 5, .65)
    col = N.mix(N.step(f, .3, .7), srgb(38, 31, 24), srgb(78, 66, 50))
    col = N.mix(N.math('MULTIPLY', N.step(g, .55, .7), .5), col, srgb(112, 100, 80))
    finish(N, col, .92, 0., N.bump(N.math('MULTIPLY_ADD', g, .4, f), .03, .9), P=P)
    return m


def moss_ground():
    """The felt under the moss stems and thin moss skins."""
    m = bpy.data.materials.new('her_moss')
    N = Nodes(m)
    P = N.attr('rest')
    b, f, g = N.noise(P, 2.4, 5, .6), N.noise(P, 26., 7, .66), N.noise(P, 130., 4, .65)
    col = N.mix(N.step(b, .35, .68), srgb(70, 74, 32), srgb(104, 104, 48))
    col = N.mix(N.step(f, .42, .72), col, srgb(134, 130, 66))
    col = N.mix(N.math('MULTIPLY', N.step(f, .48, .26), .7), col, srgb(48, 44, 24))
    nrm = N.bump(N.math('MULTIPLY_ADD', g, .5, f), .022, 1.)
    finish(N, col, .92, 0., nrm, wet_dark=.35, wet_rough=.45, spec=.25, Sheen_Weight=.25)
    return m


def drip():
    """Rust that ran down from a rivet: strips just above the paint. duv = across -1..1, along 0..1, seed."""
    m = bpy.data.materials.new('her_drip')
    N = Nodes(m)
    q, P = N.xyz(N.attr('duv')), N.attr('rest')
    f, g = N.noise(P, 16., 6, .65, stretch=(1., 1., .16)), N.noise(P, 60., 5, .6, stretch=(1., 1., .2))
    a = N.step(N.math('MULTIPLY_ADD', N.math('SUBTRACT', f, .5), 1.3, N.math('SUBTRACT', 1., N.math('ABSOLUTE', q[0]))), .05, .75)
    fade = N.math('POWER', N.math('SUBTRACT', 1., q[1], clamp=True), 1.1)
    st = N.math('MULTIPLY_ADD', N.math('FRACT', N.math('MULTIPLY', q[2], 7.31)), .6, .35)
    a = N.math('MULTIPLY', N.math('MULTIPLY', a, fade), N.math('MULTIPLY', st, N.math('MULTIPLY_ADD', g, 1.1, .4)), clamp=True)
    col = N.mix(N.step(q[1], 0., .45), srgb(58, 42, 32), srgb(112, 86, 64))
    b = N.bsdf(col, .85, 0., None, Specular_IOR_Level=.2)
    t = N.new('ShaderNodeBsdfTransparent')
    x = N.new('ShaderNodeMixShader')
    N.put(x.inputs[0], a)
    N.t.links.new(t.outputs[0], x.inputs[1])
    N.t.links.new(b.outputs[0], x.inputs[2])
    N.out(x)
    return m


def leafy(name, a, b, c, rough=.5, trans=.35, vary=.6, vein=None):
    """Leaves and moss stems: every leaf or copy has its own tone, light shines through. vein = colour of the veins
    (needs the attribute luv = place on the leaf)."""
    m = bpy.data.materials.new(name)
    N = Nodes(m)
    M = N.math
    r = M('FRACT', M('ADD', N.new('ShaderNodeObjectInfo').outputs['Random'], N.new('ShaderNodeNewGeometry').outputs['Random Per Island']))
    P = N.new('ShaderNodeTexCoord').outputs['Object']
    f = N.noise(P, 8., 4, .6)
    col = N.mix(N.step(r, .1, .9), a, b)
    col = N.mix(M('MULTIPLY', N.step(M('MULTIPLY_ADD', f, .4, r), .85, 1.15), vary), col, c)
    nrm = None
    if vein:
        x, y, q = N.xyz(N.attr('luv'))
        ax = M('ABSOLUTE', x)
        d = ax                                                    # midrib, then one vein into every lobe
        for ox, oy, dx, dy in ((0, 0, .77, .64), (0, 0, .97, -.03), (0, .35, .55, .83)):
            q1 = M('ABSOLUTE', M('SUBTRACT', M('MULTIPLY', ax, dy), M('MULTIPLY', M('SUBTRACT', y, oy), dx)))
            ahead = N.step(M('ADD', M('MULTIPLY', ax, dx), M('MULTIPLY', M('SUBTRACT', y, oy), dy)), .0, .03)
            d = M('MINIMUM', d, M('ADD', q1, M('MULTIPLY', M('SUBTRACT', 1., ahead), .3)))
        v = N.step(d, .024, .004)
        net = N.noise(N.attr('luv'), 7., 3, .6)
        col = N.mix(M('MULTIPLY', N.step(net, .4, .7), .35), col, tuple(k * .55 for k in a[:3]) + (1,))
        col = N.mix(M('MULTIPLY', v, .28), col, vein)
        nrm = N.bump(M('MULTIPLY', v, -1.), .0008, .6)
    w = wetness(N)
    col = N.mix(M('MULTIPLY', w, .22), col, (0, 0, 0, 1))
    bs = N.bsdf(col, M('MULTIPLY_ADD', w, -.5 * rough, rough), 0., nrm, Specular_IOR_Level=.4)
    t = N.new('ShaderNodeBsdfTranslucent')
    N.put(t.inputs[0], N.mix(.45, col, srgb(150, 156, 66)))
    x = N.new('ShaderNodeMixShader')
    x.inputs[0].default_value = trans
    N.t.links.new(bs.outputs[0], x.inputs[1])
    N.t.links.new(t.outputs[0], x.inputs[2])
    N.out(x)
    return m


def root():
    m = bpy.data.materials.new('her_root')
    N = Nodes(m)
    P = N.new('ShaderNodeTexCoord').outputs['Object']
    f = N.noise(P, 24., 6, .6)
    finish(N, N.mix(N.step(f, .3, .7), srgb(58, 46, 34), srgb(112, 96, 74)), .85, 0., N.bump(f, .004, .8), wet_dark=.4)
    return m


C1, C2 = srgb(190, 188, 177), srgb(155, 164, 169)             # chalky off-white to pale grey-blue (SPEC: Look)
D1, D2 = srgb(84, 80, 72), srgb(104, 102, 96)
kit.MAKERS.update({
    'her_paint': lambda: paint('her_paint', C1, C2),
    'her_close': lambda: paint('her_close', C1, C2, close=True),          # hand and head, seen from a few metres
    'her_dark': lambda: paint('her_dark', D1, D2, rust=1.05, chips=.02, chalk=srgb(128, 124, 114)),
    'her_steel': lambda: metal('her_steel', srgb(112, 110, 106), .72, .34),
    'her_mach': lambda: metal('her_mach', srgb(126, 122, 114), .45, .30, 1., True),
    'her_bezel': lambda: metal('her_bezel', srgb(206, 202, 192), .12, .26, .7, True),
    'her_blade_edge': lambda: blade('her_blade_edge', srgb(236, 230, 216), srgb(214, 205, 188), .25),
    'her_chrome': lambda: metal('her_chrome', srgb(176, 176, 172), .10, .12, .4),
    'her_bore': lambda: metal('her_bore', srgb(96, 92, 86), .85, .40),
    'her_iron': lambda: metal('her_iron', srgb(78, 76, 73), .85, .45),
    'her_drip': drip, 'her_black': black, 'her_velvet': velvet, 'her_rubber': rubber, 'her_hose': hose_mat, 'her_blade': blade,
    'her_glass': lambda: lens('her_glass'), 'her_lens2': coated, 'her_soil': soil, 'her_moss': moss_ground, 'her_root': root,
    'her_ivy': lambda: leafy('her_ivy', srgb(56, 76, 36), srgb(88, 106, 50), srgb(124, 122, 62), .42, .28, vein=srgb(150, 162, 108)),
    'her_ivy_dry': lambda: leafy('her_ivy_dry', srgb(98, 82, 58), srgb(124, 106, 76), srgb(80, 64, 46), .7, .25, vein=srgb(140, 122, 92)),
    'her_sprig': lambda: leafy('her_sprig', srgb(112, 118, 46), srgb(156, 154, 66), srgb(182, 168, 92), .6, .50),
    'her_grass': lambda: leafy('her_grass', srgb(86, 98, 44), srgb(122, 124, 64), srgb(150, 136, 90), .5, .4),
    'her_stone': lambda: kit.plain('her_stone', srgb(120, 116, 106), .9, bump=.03, scale=3.),
})
REMAP = {'paint': 'her_paint', 'paint_dark': 'her_dark', 'steel': 'her_steel', 'chrome': 'her_chrome', 'dark': 'her_black', 'rubber': 'her_rubber'}
