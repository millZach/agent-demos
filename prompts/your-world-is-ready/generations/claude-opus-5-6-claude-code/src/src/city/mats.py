"""All surfaces of the square. get("name") builds a material once. Tint of a whole object: ob.color. UV are metres."""
from city.nodes import mat

_have = {}


def get(name, *a):
    k = (name, *a)
    if k not in _have:
        _have[k] = globals()["m_" + name](*a)
    return _have[k]


def reset():
    _have.clear()


def _dirt(g, amount=1.0):
    """rain streaks and soot: 0 clean to 1 black"""
    uv = g.uv
    st = g.noise(g.vec(uv.x * 3.1, uv.y * .16, g.rnd * 20), 1.0, 5, .62)
    big = g.noise(g.vec(uv.x * .22, uv.y * .12, g.rnd * 31), 1.0, 3)
    low = uv.y.map(0.0, 2.2, .35, 0.0)
    return ((st.ss(.50, .78) * .55 + big.ss(.42, .75) * .5 + low) * amount).sat()


def m_brick(tint=(.20, .075, .045), tint2=(.12, .045, .03), mortar=(.16, .14, .12), painted=0.0, fresh=.5):
    m, g = mat("brick")
    n = g.n("ShaderNodeTexBrick", offset=.5, squash=1.0)
    for k, v in (("Vector", g.uv), ("Color1", tint), ("Color2", tint2), ("Mortar", mortar), ("Scale", 1.0), ("Mortar Size", .0055), ("Mortar Smooth", .25),
                 ("Bias", -.1), ("Brick Width", .213), ("Row Height", .0745)):
        g.put(n.inputs[k], v)
    from city.nodes import S
    col, fac = S(g, n.outputs[0]), S(g, n.outputs[1])
    v = g.noise(g.uv, .7, 5, .6)
    fine = g.noise(g.uv, 38, 3, .6)
    col = col * v.map(.3, .7, .65, 1.3) * fine.map(.3, .7, .8, 1.2)
    if painted:
        p = g.noise(g.uv, 1.7, 7, .68)
        col = g.mix(col, (.30, .27, .22), (p.ss(.36, .46)) * painted)
    # white salt bloom and repairs
    col = g.mix(col, (.32, .29, .26), g.noise(g.uv, .9, 8, .7).ss(.62, .80) * .35)
    d = _dirt(g)
    col = g.mix(col, (.018, .016, .015), d * .8)
    wet = g.noise(g.vec(g.uv.x * .5, g.uv.y * .1, 3.0), 1, 4).ss(.45, .62)
    h = fac * -1.0 + fine * .35
    g.out(g.principled(color=col * g.obcol, rough=g.mix(.88, .42, wet * .8), normal=g.bump(h, .006, .9)))
    return m


def m_stone(tint=(.34, .30, .24), jw=1.05, jh=.52, joint=.55):
    m, g = mat("stone")
    n = g.n("ShaderNodeTexBrick", offset=.5)
    for k, v in (("Vector", g.uv), ("Color1", (1, 1, 1)), ("Color2", (.8, .8, .8)), ("Mortar", (joint,) * 3), ("Scale", 1.0), ("Mortar Size", .007), ("Mortar Smooth", .4),
                 ("Bias", .2), ("Brick Width", jw), ("Row Height", jh)):
        g.put(n.inputs[k], v)
    from city.nodes import S
    v = g.noise(g.uv, 1.3, 7, .62)
    fine = g.noise(g.uv, 55, 3, .65)
    col = S(g, n.outputs[0]) * g.rgb(tint) * v.map(.3, .7, .72, 1.22) * fine.map(.3, .7, .9, 1.1)
    col = g.mix(col, (.035, .032, .028), _dirt(g, 1.05) * .78)
    g.out(g.principled(color=col * g.obcol, rough=v.map(.3, .7, .55, .85), normal=g.bump(fine * .3 + S(g, n.outputs[1]) * -1.0 + v * .5, .007, .8)))
    return m


def m_concrete(tint=(.22, .21, .20)):
    m, g = mat("concrete")
    v = g.noise(g.uv, .8, 8, .65)
    fine = g.noise(g.uv, 60, 4, .7)
    seam = ((g.uv.y / 3.6).frac() - .5).abs().ss(.488, .497).max(((g.uv.x / 2.4).frac() - .5).abs().ss(.490, .498))
    col = g.rgb(tint) * v.map(.3, .7, .7, 1.25) * fine.map(.3, .7, .88, 1.12) * seam.map(0, 1, 1, .55)
    col = g.mix(col, (.03, .028, .026), _dirt(g, 1.1) * .75)
    g.out(g.principled(color=col * g.obcol, rough=v.map(.35, .65, .5, .85), normal=g.bump(fine * .4 + v - seam, .006, .7)))
    return m


def m_plaster(tint=(.40, .36, .30)):
    m, g = mat("plaster")
    v = g.noise(g.uv, .6, 8, .66)
    fine = g.noise(g.uv, 25, 4, .7)
    fl = g.noise(g.uv, 1.4, 9, .7).ss(.60, .63)
    col = g.mix(g.rgb(tint) * v.map(.3, .7, .75, 1.2), (.13, .10, .085), fl)
    col = g.mix(col, (.03, .028, .026), _dirt(g, 1.0) * .8)
    g.out(g.principled(color=col * g.obcol, rough=.75, normal=g.bump(fine * .3 + fl * -1.0, .005, .8)))
    return m


def m_paint(col=(.05, .05, .055), rough=.35, rust=.25, metal=0.0):
    """painted metal, chipped and wet"""
    m, g = mat("paint")
    p = g.obco
    v = g.noise(p, 2.2, 6, .65)
    f = g.noise(p, 40, 3, .6)
    r = (v.ss(.60, .70) * rust * 2.4).sat() * f.ss(.35, .6)
    c = g.mix(g.rgb(col) * v.map(.3, .7, .75, 1.25), (.10, .042, .018), r)
    drops = g.voronoi(p, 120, "SMOOTH_F1", smooth=.3).ss(.05, .35)
    g.out(g.principled(color=c, rough=g.mix(v.map(.3, .7, rough * .55, rough * 1.35), .85, r), metal=metal, normal=g.bump(drops * .3 + f * .2 + r, .0016, .8)))
    return m


def m_steel(col=(.45, .46, .47), rough=.42, old=1.0):
    """galvanised steel; old < 1: aluminium profiles, more even"""
    m, g = mat("steel")
    p = g.obco
    v = g.voronoi(p, 9, "F1", "Color")
    n = g.noise(p, 3, 6, .6)
    g.out(g.principled(color=g.rgb(col) * v.x.map(0, 1, 1 - .25 * old, 1 + .1 * old) * n.map(.3, .7, 1 - .45 * old, 1 + .15 * old), rough=n.map(.3, .7, rough * (1 - .3 * old), rough * (1 + .4 * old)), metal=.9, normal=g.bump(n, .002, .4)))
    return m


def m_glass(rough=.012, tint=(.80, .86, .86), wave=1.0, wet=0.0):
    """window pane: one thin sheet, slightly wavy, every pane tilted a little differently"""
    m, g = mat("pane")
    p = g.obco
    cell = g.noise(p + g.oloc * 3.7, .55, 2)
    h = cell * .010 * wave
    if wet:
        h = h + g.voronoi(p, 55, "SMOOTH_F1", smooth=.2).ss(.0, .28) * -.0006 * wet
    n = g.bump(h, 1.0, 1.0)
    f = g.fresnel(1.55, n)
    d = g.noise(p + g.oloc, 1.6, 5, .6)
    sh = g.mixs(g.clear(g.rgb(tint) * d.map(.35, .7, 1.0, .88)), g.glossy((1, 1, 1), d.map(.3, .7, rough, rough * 5), n), (f * 1.5 + .02).sat())
    g.out(sh, haze=False)
    return m


def m_room(gain=1.0):
    """everything behind a window: the light in it is painted into the colours (Col), how bright and which lamp: ob.color. Two gradients keep it alive."""
    m, g = mat("room")
    c = g.attr("Col")
    v = g.noise(g.uv + g.oloc, 1.4, 4, .6)
    g.out(g.emit(c * g.obcol * v.map(.3, .7, .92, 1.06), g.obalpha * gain), haze=True)
    return m


def m_flat(col, rough=.6, metal=0.0, spec=.5):
    m, g = mat("flat")
    n = g.noise(g.obco, 6, 6, .65)
    f = g.noise(g.obco, 90, 3, .6)
    g.out(g.principled(color=g.rgb(col) * n.map(.3, .7, .7, 1.25), rough=n.map(.3, .7, rough * .7, min(1, rough * 1.25)), metal=metal, spec=spec, normal=g.bump(f, .0012, .5)))
    return m


def m_tint(rough=.55, metal=0.0):
    """colour from ob.color"""
    m, g = mat("tint")
    n = g.noise(g.obco, 5, 6, .65)
    g.out(g.principled(color=g.obcol * n.map(.3, .7, .7, 1.2), rough=n.map(.3, .7, rough * .7, min(1, rough * 1.25)), metal=metal))
    return m


def m_col(rough=.5, metal=0.0, coat=0.0):
    """colour from the mesh (Col)"""
    m, g = mat("col")
    n = g.noise(g.obco, 7, 5, .65)
    g.out(g.principled(color=g.attr("Col") * n.map(.3, .7, .8, 1.15), rough=n.map(.3, .7, rough * .7, min(1, rough * 1.25)), metal=metal, coat=coat))
    return m


def m_plank():
    m, g = mat("plank")
    uv = g.uv
    row = (uv.y / .23).floor()
    rn = g.white(g.vec(row, (uv.x / 3.9 + row * .37).floor(), 1.0))
    grain = g.noise(g.vec(uv.x * 1.3, uv.y * 38, row), 1, 5, .6)
    gap = ((uv.y / .23).frac() - .5).abs().ss(.46, .49)
    c = g.mix((.23, .15, .08), (.12, .095, .075), rn) * grain.map(.3, .7, .6, 1.25)
    c = g.mix(c, (.01, .008, .007), gap)
    g.out(g.principled(color=c, rough=grain.map(.3, .7, .35, .7), normal=g.bump(grain - gap * 2.0, .004, .8)))
    return m


def m_net():
    """green building net: woven, half open, darker where it is folded"""
    m, g = mat("net")
    uv = g.uv
    big = g.noise(g.vec(uv.x * .8, uv.y * .35), 1, 5, .6)
    cov = big.map(.3, .7, .66, .92)
    c = g.mix((.018, .085, .045), (.05, .17, .095), g.noise(uv, 2.3, 5))
    sh = g.mixs(g.principled(color=c, rough=.6), g.translucent(c * 1.4), .45)
    g.out(g.mixs(g.clear(), sh, cov))
    return m


def m_canvas(col=(.12, .02, .02), stripe=None):
    m, g = mat("canvas")
    uv = g.uv
    n = g.noise(uv, 2.5, 6, .65)
    c = g.rgb(col)
    if stripe:
        c = g.mix(col, stripe, ((uv.x / .5).frac() > .5))
    c = c * n.map(.3, .7, .55, 1.2)
    sh = g.mixs(g.principled(color=c, rough=n.map(.3, .7, .25, .6)), g.translucent(c), .35)
    g.out(sh)
    return m


def m_bulb(col=(1.0, .62, .28), power=9.0):
    m, g = mat("bulb")
    g.out(g.emit(col, power), haze=False)
    return m


def m_lamp(col=(1.0, .72, .42), power=6.0):
    m, g = mat("lamp")
    g.out(g.emit(col, power), haze=False)
    return m


def m_far():
    """houses more than 130 m away: windows are drawn, one in three is lit"""
    m, g = mat("far house")
    uv = g.uv
    bw, bh = 2.3, 3.35
    iu, iv = (uv.x / bw).floor(), (uv.y / bh).floor()
    fu, fv = (uv.x / bw).frac(), (uv.y / bh).frac()
    r1 = g.white(g.vec(iu, iv, g.rnd * 91))
    r2 = g.white(g.vec(iu + 17, iv + 5, g.rnd * 47))
    rf = g.white(g.vec(3.0, iv, g.rnd * 13))
    flat = g.normal.z.abs().map(.3, .5, 1.0, 0.0)
    w = (fu > .27) * (fu < .73) * (fv > .26) * (fv < .74) * flat
    ground = (uv.y < 4.0) * flat
    lit = ((r1 * .75 + rf * .25) > .52) * 1.0
    wall = g.obcol * g.noise(uv, .5, 7, .66).map(.3, .7, .6, 1.3)
    wall = g.mix(wall, (.02, .018, .016), _dirt(g, 1.0) * .7)
    lamp = g.ramp(r2, [(0, (1.0, .56, .24)), (.55, (1.0, .70, .40)), (.75, (.85, .86, .80)), (1, (.55, .75, 1.0))], "CONSTANT")
    inside = (fv.map(.3, .74, .35, 1.0) * r2.map(0, 1, .25, 1.0)) * g.noise(uv, 3, 2).map(.3, .7, .5, 1.2)
    shop = g.noise(g.vec(uv.x * .35, uv.y * .6, g.rnd * 9), 1, 4, .7).ss(.42, .66)
    em = lamp * (w * lit * inside * 2.0) + g.mix((1.0, .62, .32), (.9, .9, .85), r2) * (ground * shop * (uv.y > .6) * 2.0)
    b = g.principled(color=g.mix(wall, (.012, .014, .018), w), rough=g.mix(.8, .06, w), emit=em, power=1.0)
    g.out(b)
    return m


def m_glowing(col, power):
    m, g = mat("glowing")
    g.out(g.emit(col, power))
    return m


def m_lightbox(col):
    """tubes behind acrylic: brighter where the tubes are, yellowed, one end weaker"""
    m, g = mat("light box")
    uv = g.uv
    tub = ((uv.x * 7).sin().abs()).map(0, 1, .86, 1.05) * uv.y.map(0, 1, .92, 1.05)
    n = g.noise(g.vec(uv.x * 3, uv.y * 1.2, g.rnd * 9), 1, 4, .6)
    g.out(g.emit(g.rgb(col) * tub * n.map(.3, .7, .7, 1.1), 2.1))
    return m
