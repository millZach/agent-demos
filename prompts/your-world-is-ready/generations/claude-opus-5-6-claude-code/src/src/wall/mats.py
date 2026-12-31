"""Surfaces for the rooms of `wall`. Every function makes a new material; coordinates come from the attribute "g" (own coordinates of every piece, see bl.Bag)
or from the room (obj=True). All depths are real metres."""
from wall.bl import N, material


def _co(n, obj):
    return n.node("ShaderNodeTexCoord").outputs["Object"] if obj else n.attr("g", "Vector")


def _dust(n, col, rough, dust, co, colour=(.30, .27, .23)):
    """dust lies on what looks upwards"""
    if not dust:
        return col, rough
    up = n.sep(n.node("ShaderNodeNewGeometry").outputs["Normal"])[2]
    f = n.math("MULTIPLY", n.ramp(up, .35, 1.0), n.ramp(n.noise(co, 9, 4, .6), .25, .75, dust * .4, dust), clamp=True)
    return n.mix(col, colour, f), n.math("ADD", rough, n.math("MULTIPLY", f, .3), clamp=True)


def wood(name, dark=(.05, .022, .010), light=(.17, .085, .040), gloss=.45, ring=1.0, dust=.25, obj=False, wear=.3, coat=0.0):
    m, n = material(name)
    co, tone = _co(n, obj), n.attr("tone")
    q = n.vec("MULTIPLY", co, (.42, 11 * ring, 11 * ring))
    w = n.noise(q, 1.0, 3, .42, .25)
    saw = n.math("FRACT", n.math("MULTIPLY", w, 21))                # a year: light wood slowly gets darker and ends at once
    ringy = n.math("SUBTRACT", 1, n.math("MULTIPLY", n.math("POWER", saw, 2.6), n.ramp(n.noise(n.vec("MULTIPLY", co, (1.1, 5, 5)), 1.0, 3, .6), .3, .7, .35, 1.0)))
    pores = n.noise(n.vec("MULTIPLY", co, (14, 420, 420)), 1.0, 2, .6)
    f = n.math("ADD", n.math("MULTIPLY", ringy, .55), n.math("MULTIPLY", w, .55))
    col = n.mix(dark, light, n.ramp(f, .1, 1.05))
    col = n.mix(col, (.0, .0, .0), n.ramp(pores, .60, .72, 0, .45))
    col = n.mix(col, n.mix((.45, .45, .45), (1.25, 1.2, 1.15), tone), 1.0, "MULTIPLY")
    big = n.noise(co, 1.7, 4, .6)
    col = n.mix(col, (.02, .013, .009), n.ramp(big, .52, .80, 0, .55))
    scr = n.ramp(n.noise(n.vec("MULTIPLY", co, (3, 60, 60)), 1.0, 5, .75), .62, .70, 0, wear)
    col = n.mix(col, n.mix(light, (.5, .42, .33), .35), scr)
    rough = n.ramp(n.noise(co, 23, 4, .65), .2, .8, gloss - .12, gloss + .16)
    col, rough = _dust(n, col, rough, dust, co)
    h = n.math("ADD", n.math("MULTIPLY", pores, -.6), n.math("MULTIPLY", ringy, .5))
    p = n.principled(Base_Color=col, Roughness=rough, Normal=n.bump(h, .0006, .8), Coat_Weight=coat, Coat_Roughness=.2)
    n.out(p)
    return m


def metal(name, col=(.70, .52, .28), rough=.32, tarnish=(.10, .055, .025), amount=.5, dust=.15, obj=False, rust=None):
    """old metal: bright where it was touched, dark in the rest"""
    m, n = material(name)
    co = _co(n, obj)
    a, b = n.noise(co, 8, 5, .65), n.noise(co, 60, 4, .7)
    f = n.ramp(n.math("ADD", n.math("MULTIPLY", a, .7), n.math("MULTIPLY", b, .3)), .62 - .35 * amount, .80 - .35 * amount)
    c = n.mix(col, tarnish, f)
    r = n.math("ADD", n.ramp(b, .2, .8, rough - .08, rough + .12), n.math("MULTIPLY", f, .22))
    c, r = _dust(n, c, r, dust, co)
    me = n.math("SUBTRACT", 1, n.math("MULTIPLY", f, .35))
    if rust:
        g = n.ramp(n.noise(co, 5, 7, .72), .5, .6)
        rc = n.mix((.22, .075, .022), (.055, .020, .010), n.noise(co, 34, 5, .7))
        c, r, me = n.mix(c, rc, n.math("MULTIPLY", g, rust)), n.math("ADD", r, n.math("MULTIPLY", g, .4 * rust), clamp=True), n.math("SUBTRACT", me, n.math("MULTIPLY", g, rust), clamp=True)
    n.out(n.principled(Base_Color=c, Metallic=me, Roughness=r, Normal=n.bump(n.math("ADD", a, n.math("MULTIPLY", b, .2)), .0012, .5)))
    return m


def enamel(name, col=(.16, .19, .17), rough=.42, chips=.4, dust=.25, obj=False, wet=None):
    """painted steel with chipped edges and rust. wet = height (z) below which it is stained by water"""
    m, n = material(name)
    co = _co(n, obj)
    a, b = n.noise(co, 4, 7, .72), n.noise(co, 40, 4, .7)
    tone = n.attr("tone")
    c = n.mix(n.mix(col, (0, 0, 0), .25), n.mix(col, (.6, .6, .55), .18), n.ramp(n.noise(co, 2.2, 5, .65), .25, .75))
    c = n.mix(c, n.mix((.8, .8, .8), (1.15, 1.15, 1.15), tone), 1, "MULTIPLY")
    ch = n.ramp(n.math("ADD", n.math("MULTIPLY", a, .8), n.math("MULTIPLY", b, .25)), .74 - .12 * chips, .77 - .12 * chips)
    rc = n.mix((.20, .07, .022), (.045, .018, .010), b)
    c = n.mix(c, rc, ch)
    r = n.math("ADD", n.ramp(b, .2, .8, rough - .1, rough + .12), n.math("MULTIPLY", ch, .35), clamp=True)
    if wet is not None:
        z = n.sep(n.node("ShaderNodeTexCoord").outputs["Object"])[2]
        e = n.math("ADD", z, n.math("MULTIPLY", n.math("SUBTRACT", n.noise(co, 7, 5, .7), .5), .16))
        w = n.ramp(e, wet + .10, wet - .02)
        c = n.mix(c, (.030, .028, .014), n.math("MULTIPLY", w, .8))
        r = n.math("SUBTRACT", r, n.math("MULTIPLY", w, .2), clamp=True)
    c, r = _dust(n, c, r, dust, co)
    n.out(n.principled(Base_Color=c, Roughness=r, Normal=n.bump(n.math("SUBTRACT", n.math("MULTIPLY", b, .15), ch), .0005, .9)))
    return m


def plaster(name, col=(.42, .40, .34), stain=(.12, .09, .05), amount=.5, rough=.85, wet=None, bump=.002, obj=True, dark_low=0.0):
    m, n = material(name)
    co = _co(n, obj)
    a, b, d = n.noise(co, 1.3, 6, .62), n.noise(co, 9, 6, .7), n.noise(co, 90, 4, .6)
    c = n.mix(n.mix(col, (0, 0, 0), .18), col, n.ramp(b, .3, .7))
    drip = n.noise(n.vec("MULTIPLY", co, (7, 7, .8)), 1.0, 5, .7)
    f = n.ramp(n.math("ADD", n.math("MULTIPLY", a, .6), n.math("MULTIPLY", drip, .4)), .60 - .16 * amount, .86 - .16 * amount)
    c = n.mix(c, stain, n.math("MULTIPLY", f, .8))
    r = rough
    if wet is not None:
        z = n.sep(n.node("ShaderNodeTexCoord").outputs["Object"])[2]
        e = n.math("ADD", z, n.math("MULTIPLY", n.math("SUBTRACT", n.noise(co, 5, 6, .7), .5), .35))
        w = n.ramp(e, wet + .30, wet - .05)
        c = n.mix(c, (.035, .034, .018), n.math("MULTIPLY", w, .82))
        r = n.ramp(e, wet + .12, wet, rough, .35)
    h = n.math("ADD", n.math("MULTIPLY", b, .6), n.math("MULTIPLY", d, .16))
    n.out(n.principled(Base_Color=c, Roughness=r, Normal=n.bump(h, bump * 3, .7)))
    return m


def paint(name, col, rough=.5, spec=.5, dust=.1, var=.25, bump=.0004, obj=False, trans=0.0):
    """plain coloured thing (paper, leather, cloth spines): colour varies per piece"""
    m, n = material(name)
    co = _co(n, obj)
    tone = n.attr("tone")
    b = n.noise(co, 35, 5, .65)
    c = n.mix(n.mix(col, (0, 0, 0), .3), n.mix(col, (1, 1, 1), .06), n.ramp(b, .2, .8))
    c = n.mix(c, n.mix((1 - var,) * 3, (1 + var,) * 3, tone), 1, "MULTIPLY")
    c, r = _dust(n, c, n.ramp(b, .2, .8, rough - .1, rough + .1), dust, co)
    p = n.principled(Base_Color=c, Roughness=r, Specular_IOR_Level=spec, Normal=n.bump(b, bump * 6, .6))
    if trans:
        t = n.node("ShaderNodeBsdfTranslucent", {0: c})
        p = n.node("ShaderNodeMixShader", {0: trans, 1: p.outputs[0], 2: t.outputs[0]})
    n.out(p)
    return m


def books(name):
    """spines: every book its own muted colour, gold lines, worn edges"""
    m, n = material(name)
    co, tone = n.attr("g", "Vector"), n.attr("tone")
    c = n.curve(tone, [(0, (.10, .018, .014)), (.16, (.035, .055, .035)), (.30, (.13, .075, .035)), (.45, (.030, .035, .060)), (.58, (.20, .15, .085)), (.72, (.060, .025, .016)), (.86, (.055, .050, .040)), (1, (.16, .05, .025))])
    n.nt.nodes[-1].color_ramp.interpolation = "CONSTANT"
    b = n.noise(co, 30, 5, .7)
    c = n.mix(c, (.26, .19, .12), n.ramp(b, .58, .75, 0, .55))
    n.out(n.principled(Base_Color=c, Roughness=n.ramp(b, .2, .8, .38, .7), Normal=n.bump(b, .001, .5)))
    return m


def glow(name, col, strength=1.0, sampling="NONE", camera_only=False):
    m, n = material(name)
    n.out(n.node("ShaderNodeEmission", {0: col, 1: strength}))
    m.cycles.emission_sampling = sampling
    return m


def glass(name, col=(1, 1, 1), rough=.03, dirt=.25):
    """thin pane: lets light through without refraction, mirrors, dirty"""
    m, n = material(name)
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    fr = n.node("ShaderNodeFresnel", {0: 1.45}).outputs[0]
    t, g = n.node("ShaderNodeBsdfTransparent", {0: col}), n.node("ShaderNodeBsdfGlossy", {0: (1, 1, 1), 1: rough})
    a = n.node("ShaderNodeMixShader", {0: fr, 1: t.outputs[0], 2: g.outputs[0]})
    d = n.node("ShaderNodeBsdfDiffuse", {0: (.35, .33, .28)})
    f = n.ramp(n.noise(co, 6, 6, .7), .4, .8, dirt * .15, dirt)
    n.out(n.node("ShaderNodeMixShader", {0: f, 1: a.outputs[0], 2: d.outputs[0]}))
    return m


def doll(name, cloth=(.34, .05, .035), skin=(.45, .30, .18), dark=(.02, .02, .02), ground=(.05, .10, .06), eyes=(.02, .02, .02)):
    """nesting doll. Coordinates g: z 0..1 height, face towards -y"""
    m, n = material(name)
    x, y, z = n.sep(n.attr("p", "Vector"))
    a = n.math("ARCTAN2", x, n.math("MULTIPLY", y, -1))
    ang = n.math("ABSOLUTE", a)
    e = n.math("SQRT", n.math("ADD", n.math("POWER", n.math("DIVIDE", a, .62), 2), n.math("POWER", n.math("DIVIDE", n.math("SUBTRACT", z, .765), .115), 2)))
    face = n.ramp(e, 1.04, .98)
    hem = n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", z, .50)), .035, .03)
    fl = n.voro(n.comb(n.math("MULTIPLY", a, 1.2), n.math("MULTIPLY", z, 5.0), 0), 1.6)
    flower = n.math("MULTIPLY", n.ramp(fl, .30, .26), n.ramp(z, .46, .44))
    c = n.mix(ground, cloth, n.ramp(z, .47, .49))
    c = n.mix(c, n.mix((.50, .36, .10), cloth, n.ramp(fl, .13, .11)), flower)
    c = n.mix(c, (.42, .28, .08), hem)
    c = n.mix(c, skin, face)
    ex = n.math("SUBTRACT", ang, .27)
    ed = n.math("SQRT", n.math("ADD", n.math("POWER", n.math("DIVIDE", ex, .10), 2), n.math("POWER", n.math("DIVIDE", n.math("SUBTRACT", z, .785), .022), 2)))
    c = n.mix(c, eyes, n.ramp(ed, 1.05, .95))
    seam = n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", z, .455)), .004, .002)
    c = n.mix(c, (.03, .015, .008), seam)
    c = n.mix(c, (.38, .24, .12), n.ramp(n.noise(n.attr("p", "Vector"), 6, 6, .75), .62, .68, 0, .7))
    n.out(n.principled(Base_Color=c, Roughness=.30, Coat_Weight=.5, Coat_Roughness=.12))
    return m
