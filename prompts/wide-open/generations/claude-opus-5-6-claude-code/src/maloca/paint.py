"""All materials of the maloca. Colours are linear. Every one ends in a Principled BSDF."""
import math
from nodes import Graph, S

TAU = 2 * math.pi


def turn(G, st, r=1.0):
    """Seamless coordinates round a tube: (cos, sin) of the angle, and the length."""
    x, y, z = G.xyz(st); return (x * TAU).cos() * r, (x * TAU).sin() * r, y, z


def sooty(G, col, s, amount=1.0, reach=1.5):
    """Smoke has blackened everything near the hole; it thins out further down, unevenly. s = metres from the ring along the slope (mk.x)."""
    P = G.pos(); n = G.noise(P, 1.7, 3); px, py, pz = G.xyz(P); s = s * (G.noise(G.vec(py * 7.0, px * .30, pz * .30), 1.0, 3, .6).lin(.28, .72, .45, 1.9)); f = ((1.0 / (1.0 + ((s.max(0.0) / reach) ** 2.2))) * (.72 + n * .56)).clamp() * amount
    return G.mix(col, (.0085, .0062, .0048), f * .93), f


def rafter():
    G = Graph("maloca_rafter"); st, mk = G.attr("st"), G.attr("mk"); c, s, al, i = turn(G, st); sl, knot, tone = G.xyz(mk)
    long = G.noise(G.vec(c * 3.0 + i * 37, s * 3.0, al * 1.1), 3.0, 4, .6); fine = G.noise(G.vec(c * 11 + i * 91, s * 11, al * 1.6), 4.0, 3, .65)
    blot = G.noise(G.vec(c * .8 + i * 17, s * .8, al * 2.2), 2.0, 3)
    col = G.ramp(long * .65 + blot * .35, (.28, (.13, .072, .034)), (.43, (.35, .220, .110)), (.56, (.47, .325, .180)), (.74, (.57, .43, .265)))
    col = G.mix(col, (.23, .20, .165), G.noise(G.vec(c + i * 5, s, al * .5), 1.6, 2).smooth(.5, .75) * .55)               # greyed by the years
    left = G.noise(G.vec(c * 1.3 + i * 29, s * 1.3, al * .9), 1.7, 5, .66).smooth(.60, .635) * (i * 71.7).frac().smooth(.25, .5); col = G.mix(col, G.ramp(fine, (.3, (.045, .024, .013)), (.7, (.15, .085, .048))), left * .85)      # strips of bark that the knife left
    crack = (G.noise(G.vec(c * 4 + i * 53, s * 4, al * .55), 3.4, 2, .5) - .5).abs().smooth(0, .018, 1, 0) * G.noise(G.vec(c * 1.2 + i * 7, s, al * .9), 1.3, 1).smooth(.5, .62)
    col = G.mul(col, G.grey(fine.lin(.3, .7, .62, 1.18))); col = G.mix(col, (.012, .007, .004), crack * .85); col = G.mix(col, (.035, .016, .007), knot * .8)
    col = G.mul(col, G.grey(tone * 1.2 + .4)); col, so = sooty(G, col, sl, .82, .42)
    return G.out(col, (.62 - so * .22) + fine * .2, height=long * .7 + fine * .5 - crack * 1.6 + left * .8, dist=.0022, Specular_IOR_Level=.42)


def cord():
    G = Graph("maloca_cord"); st, mk = G.attr("st"), G.attr("mk"); c, s, al, i = turn(G, st); sl, *_ = G.xyz(mk)
    f = G.noise(G.vec(c * 2 + i * 31, s * 2, al * 26), 2.0, 2); col = G.ramp(f * .6 + i * .4, (.25, (.045, .022, .010)), (.5, (.14, .078, .036)), (.8, (.33, .21, .11)))
    col, so = sooty(G, col, sl, .85, .8); return G.out(col, .72, height=f, dist=.0012)


def leaf(name="maloca_leaf", soot=.95):
    """Dry palm leaf. st = across -1..1, metres along, id.  mk = slope position, kind (0 woven, 1 hanging, 2 backing), 0..1 along the piece."""
    G = Graph(name); st, mk = G.attr("st"), G.attr("mk"); x, y, i = G.xyz(st); sl, kind, v = G.xyz(mk); r2 = (i * 917.3).frac(); r3 = (i * 331.7).frac()
    base = G.ramp(i, (0, (.085, .048, .022)), (.18, (.20, .122, .056)), (.40, (.285, .185, .084)), (.62, (.40, .285, .142)), (.80, (.235, .190, .125)), (.90, (.18, .165, .085)), (1, (.20, .100, .042)))
    q = G.vec(x * 1.0 + i * 71, y * 9 + r2 * 50, r3 * 9); stain = G.noise(q, 1.2, 4, .62)
    col = G.mul(base, G.grey(stain.lin(.28, .72, .38, 1.34)))
    vein = G.noise(G.vec(x * 17 + i * 300, y * 2.2, 0), 1.0, 2, .6); col = G.mul(col, G.grey(vein.lin(.3, .7, .70, 1.22)))
    rib = x.abs().smooth(.06, .15, 1, 0); col = G.mix(col, (.62, .47, .27), rib * (.25 + r2 * .6))
    spots = G.noise(G.vec(x * .7 + i * 11, y * 34, r2 * 31), 1.0, 3, .7).smooth(.60, .72); col = G.mix(col, (.030, .017, .009), spots * .7)
    col = G.mix(col, (.05, .028, .014), v.smooth(.72, 1.0) * kind.smooth(.7, .9) * r3 * .7)                                       # dry brown tips
    col = G.mix(col, (.030, .017, .008), (kind.smooth(1.4, 1.6) * .9).max(kind.lin(0, .5) * kind.smooth(.55, .65, 1, 0) * .74)); dust = G.noise(G.vec(i * 40, y * 5, x * .3), 3.0, 3).smooth(.42, .72) * sl.smooth(1.0, 4.5); col = G.mix(col, (.50, .42, .31), dust * .30)
    col, so = sooty(G, col, sl, soot, .85)
    return G.out(col, .58 + stain * .25 - so * .15, height=vein * .7 + stain * .5, dist=.0010, Specular_IOR_Level=.40, Transmission_Weight=(1 - so) * .16, Thin_Wall=True)


def plank():
    """Old floor boards. st = metres across the board, metres along, id.  mk = foot polish, dirt near edges and gaps, nail."""
    G = Graph("maloca_plank"); st, mk = G.attr("st"), G.attr("mk"); x, y, i = G.xyz(st); wear, edge, nail = G.xyz(mk); r2 = (i * 517.3).frac(); r3 = (i * 131.7).frac()
    w1 = G.noise(G.vec(x * 2.5 + i * 41, y * .42, r2 * 20), 1.6, 3, .55); w2 = G.noise(G.vec(x * 9 + i * 13, y * .9, r3 * 20), 2.4, 3, .6)
    k = G.cells(G.vec(x * 1.1 + i * 19, y * .42 + r2 * 40, i * 7), 2.1, rand=1.0); knot = k.smooth(.035, .085, 1, 0); near = k.smooth(.04, .42, 1, 0)
    ring = ((x + (r2 - .5) * .24) * (x + (r2 - .5) * .24) + .0009 + r3 * .003).sqrt() + (w1 - .5) * .085 + near * near * .05
    grain = ((ring * (150 + r3 * 90)).sin() * .5 + .5) ** 1.6
    fibre = G.noise(G.vec(x * 260 + i * 70, y * 5.5, 0), 1.0, 3, .65); pores = G.noise(G.vec(x * 600 + i * 30, y * 26, 3), 1.0, 1).smooth(.62, .74)
    light = G.mix(G.mix((.27, .160, .082), (.205, .135, .083), r2), (.33, .215, .122), r3 * .7); dark = G.mix((.098, .048, .023), (.080, .049, .030), r3)
    col = G.mix(light, dark, (grain * .62 + w2 * .3).clamp()); col = G.mul(col, G.grey(fibre.lin(.3, .7, .74, 1.2))); col = G.mul(col, G.grey(.72 + i * .5))
    col = G.mix(col, (.040, .018, .008), knot * .88); col = G.mix(col, (.03, .015, .008), pores * .5)
    P = G.pos(); big = G.noise(P, .9, 3); dusty = G.noise(P, 3.1, 5, .66)
    col = G.mix(col, (.30, .265, .22), (big.smooth(.40, .72) * .34 + dusty.smooth(.5, .72) * .22) * (1 - wear * .75))              # grey, dusty where nobody walks
    col = G.mul(col, (.74, .66, .60), wear * .55); scr = (G.noise(G.vec(G.xyz(P)[0] * 1.0 + G.xyz(P)[1] * .3, G.xyz(P)[1] * .07, 0), 90, 1) - .5).abs().smooth(0, .012, 1, 0) * G.noise(P, 5, 2).smooth(.52, .66)
    col = G.mix(col, (.42, .31, .20), scr * .22); check = (G.noise(G.vec(x * 24 + i * 77, y * .5, 9), 1.5, 2) - .5).abs().smooth(0, .010, 1, 0) * G.noise(G.vec(x * 3 + i * 9, y * .8, 4), 1.2, 1).smooth(.55, .64)
    col = G.mix(col, (.010, .006, .004), (check * .9).max(edge * .80)); grit = G.noise(P, 170, 2).smooth(.68, .76) * (1 - wear); col = G.mix(col, (.42, .36, .28), grit * .5)
    rough = .62 - wear * .27 + dusty * .18 + edge * .2 - grain * .06
    return G.out(col, rough, height=grain * .55 + fibre * .5 - pores * .6 - check * 3 - knot * .6 + scr * -.4 + grit * .8, dist=.0007, Specular_IOR_Level=.45)


def post():
    """Debarked trunk, handled for years. st as a tube, mk = (height above floor, hand polish, crack)."""
    G = Graph("maloca_post"); st, mk = G.attr("st"), G.attr("mk"); c, s, al, i = turn(G, st); h, polish, crack = G.xyz(mk)
    a = G.noise(G.vec(c * 2.2 + i * 37, s * 2.2, al * .55), 2.6, 4, .6); b = G.noise(G.vec(c * 9 + i * 91, s * 9, al * .8), 4.0, 3, .65); blot = G.noise(G.vec(c + i * 17, s, al * 1.4), 1.7, 4, .6)
    col = G.ramp(a * .6 + blot * .4, (.3, (.050, .028, .015)), (.46, (.120, .073, .040)), (.6, (.205, .135, .078)), (.76, (.30, .215, .135))); col = G.mul(col, G.grey(b.lin(.3, .7, .66, 1.2)))
    k = G.cells(G.vec(c * .55 + i * 23, s * .55, al * .75), 1.8); knot = k.smooth(.05, .12, 1, 0); col = G.mix(col, (.05, .023, .010), knot * .8)
    col = G.mix(col, (.27, .245, .205), G.noise(G.vec(c * .7 + i * 5, s * .7, al * .4), 1.6, 4).smooth(.42, .66) * .62 * (1 - polish)); lich = G.noise(G.vec(c * 1.4 + i * 3, s * 1.4, al * 3.2), 2.2, 5, .72).smooth(.60, .67) * h.smooth(.6, 2.2); col = G.mix(col, (.30, .33, .25), lich * .45); drip = G.noise(G.vec(c * 5 + i * 61, s * 5, al * .16), 1.7, 3).smooth(.54, .68); col = G.mul(col, (.42, .38, .34), drip * .55); col = G.mul(col, (.70, .55, .42), polish * .6)
    chk = (G.noise(G.vec(c * 3.4 + i * 53, s * 3.4, al * .22), 3.0, 2, .5) - .5).abs().smooth(0, .013, 1, 0) * G.noise(G.vec(c * 1.3 + i * 7, s * 1.3, al * .5), 1.3, 1).smooth(.47, .60)
    col = G.mix(col, (.010, .006, .003), chk.max(crack) * .9); foot = h.smooth(.0, .28, 1, 0); col = G.mix(col, (.055, .034, .019), foot * .55)
    return G.out(col, .66 - polish * .24 + b * .12, height=a * .8 + b * .45 - chk * 2.2 + knot * .5, dist=.0030, Specular_IOR_Level=.42)


def straw(name, tones, dyed):
    """Mat strands. st = across -1..1, metres along, id.  mk = (dye 0..1 picks the colour, how sunk it is, wear)."""
    G = Graph(name); st, mk = G.attr("st"), G.attr("mk"); x, y, i = G.xyz(st); _, deep, wear = G.xyz(mk); dn = G.node("Attribute", attribute_name="dye"); dye = S(G, dn.outputs["Factor"]); r2 = (i * 517.3).frac()
    n = G.noise(G.vec(x * 5 + i * 200, y * 14, r2 * 9), 1.0, 3, .6); f = G.noise(G.vec(x * 15 + i * 90, y * 9, 0), 1.0, 3, .7)
    raw = G.ramp(i * .5 + n * .5, *tones); d = G.ramp(dye, *dyed); d = G.mul(d, G.grey(.6 + n * .5 + i * .3)); col = G.mix(raw, d, dye.smooth(.02, .06))
    col = G.mul(col, G.grey(f.lin(.3, .7, .52, 1.25))); col = G.mul(col, G.grey(deep.lin(0, 1, 1, .42))); node = ((y * 5.1 + i * 13).frac() - .5).abs().smooth(0, .022, 1, 0); col = G.mix(col, (.12, .065, .03), node * .35)
    P = G.pos(); g = G.noise(P, 3.2, 4, .65); col = G.mix(col, (.19, .145, .10), g.smooth(.5, .75) * .35); col = G.mul(col, (.86, .76, .64), wear * .6)
    return G.out(col, .46 + n * .24 - wear * .08 + deep * .2, height=f + n * .5, dist=.0003, Specular_IOR_Level=.5)


STRAW = [(0.2, (.33, .205, .085)), (.45, (.50, .345, .160)), (.65, (.60, .44, .225)), (.85, (.42, .30, .15))]


def mats():
    a = straw("maloca_straw", STRAW, [(0, (.05, .02, .012)), (.3, (.060, .022, .014)), (.5, (.30, .055, .022)), (.75, (.42, .19, .035)), (1, (.045, .070, .090))])
    b = straw("maloca_straw_red", STRAW, [(0, (.28, .045, .02)), (.4, (.34, .055, .022)), (.7, (.055, .02, .012)), (1, (.48, .24, .05))])
    c = straw("maloca_straw_green", STRAW, [(0, (.075, .105, .040)), (.5, (.11, .14, .05)), (.8, (.05, .02, .012)), (1, (.40, .18, .04))])
    return [a, b, c]


def solid(name, col, rough=.6, noise=(8, .3), height=0.0, dist=.001, hs=40, **more):
    G = Graph(name); P = G.pos(); n = G.noise(P, noise[0], 4, .6); c = G.mul(col, G.grey(n.lin(.3, .7, 1 - noise[1], 1 + noise[1])))
    return G.out(c, rough, height=G.noise(P, hs, 3) if height else None, dist=dist * height if height else 0, **more)


def bark():
    """The vine. st as a tube, mk = (flake height, lobes groove, 0)."""
    G = Graph("maloca_vine_bark"); st, mk = G.attr("st"), G.attr("mk"); c, s, al, i = turn(G, st); fl, groove, _ = G.xyz(mk)
    a = G.noise(G.vec(c * 2.5 + i * 9, s * 2.5, al * 4), 1.6, 5, .65); b = G.noise(G.vec(c * 7 + i * 31, s * 7, al * 3.2), 2.2, 4, .7); plate = G.cells(G.vec(c * 2.4 + i * 3, s * 2.4, al * 7 + a * 1.2), 1.7, feature="DISTANCE_TO_EDGE")
    col = G.ramp(a, (.28, (.045, .030, .020)), (.45, (.125, .092, .066)), (.6, (.235, .19, .145)), (.78, (.36, .32, .265))); col = G.mul(col, G.grey(b.lin(.3, .7, .55, 1.25)))
    red = G.noise(G.vec(c + i, s, al * 3), 1.1, 2).smooth(.55, .7); col = G.mix(col, (.17, .068, .032), red * .55); edge = plate.smooth(0, .055, 1, 0); col = G.mix(col, (.022, .013, .008), (edge * .65).max(groove * .75))
    lich = G.noise(G.vec(c * 1.6 + i * 4, s * 1.6, al * 6), 2.6, 4, .7).smooth(.60, .68); col = G.mix(col, (.33, .38, .27), lich * .6); col = G.mix(col, (.30, .225, .155), fl * .5)
    return G.out(col, .84, height=a * 1.2 + b * .7 - edge * 1.4 + lich * .4, dist=.0032, Specular_IOR_Level=.3)


def green():
    """Living leaf. st = across, metres along, id.  mk = (age, wet, 0..1 along)."""
    G = Graph("maloca_green"); st, mk = G.attr("st"), G.attr("mk"); x, y, i = G.xyz(st); age, wax, v = G.xyz(mk)
    n = G.noise(G.vec(x * 3 + i * 90, y * 20, i * 7), 1.2, 3); side = (((v * 9 + x.abs() * 1.9 + i).frac() - .5).abs() * 2).smooth(.80, 1.0); rib = x.abs().smooth(.02, .07, 1, 0)
    col = G.ramp(i * .4 + n * .6, (.2, (.018, .052, .010)), (.5, (.045, .115, .020)), (.8, (.105, .19, .034))); col = G.mix(col, (.30, .24, .05), age * .8); col = G.mix(col, (.17, .27, .08), (rib * .75).max(side * .28))
    col = G.mix(col, (.10, .05, .02), G.noise(G.vec(x * 2 + i * 13, y * 30, 1), 1.0, 4, .7).smooth(.66, .74) * .8)
    return G.out(col, .40 - wax * .1 + n * .15, height=side * -.7 - rib * 1.2 + n * .4, dist=.0008, Transmission_Weight=.30, Thin_Wall=True, Specular_IOR_Level=.5)


def petal(name, inner, mid, outer, vein, throat):
    """Orchid petal. st = across, metres along, id.  mk = (0..1 from the heart out, lip 0/1, 0)."""
    G = Graph(name); st, mk = G.attr("st"), G.attr("mk"); x, y, i = G.xyz(st); v, lip, _ = G.xyz(mk); n = G.noise(G.vec(x * 2 + i * 40, v * 3, i), 1.6, 3)
    col = G.ramp(v + (n - .5) * .22, (0, inner), (.38, mid), (1, outer)); line = (((x * (5.5 + lip * 3) + (n - .5) * .5).frac() - .5).abs() * 2).smooth(.72, 1.0) * v.smooth(.75, .95, 1, 0)
    col = G.mix(col, vein, line * .55); col = G.mix(col, throat, lip * v.smooth(.18, .5, 1, 0) * .9); cell = G.noise(G.vec(x * 60, v * 90, i * 5), 1.0, 1)
    return G.out(col, .46, height=cell * .5 - line * .7, dist=.0004, Transmission_Weight=.34, Thin_Wall=True, Sheen_Weight=.25, Sheen_Roughness=.4, Specular_IOR_Level=.42)


def moss():
    G = Graph("maloca_moss"); st, mk = G.attr("st"), G.attr("mk"); x, y, i = G.xyz(st); v = G.xyz(mk)[0]
    col = G.ramp(i, (0, (.030, .050, .008)), (.4, (.085, .13, .020)), (.75, (.19, .235, .040)), (1, (.26, .22, .07))); col = G.mul(col, G.grey(v * .9 + .25))
    return G.out(col, .8, Transmission_Weight=.25, Thin_Wall=True)


def cloth(name, a, b, c, stripe=9.0, thread=900.0, fuzz=.5):
    """Woven wool or cotton. st = metres across, metres along, id.  mk = (band pattern 0..1, fold dirt, 0)."""
    G = Graph(name); st, mk = G.attr("st"), G.attr("mk"); x, y, i = G.xyz(st); band, dirt, _ = G.xyz(mk); n = G.noise(G.pos(), 14, 4, .6)
    wx, wy = (x * thread).sin(), (y * thread).sin(); wv = wx * wy; lin = G.noise(G.vec(x * 6, y * 260, i * 3), 1.0, 2)
    col = G.ramp(band, (.0, a), (.32, a), (.36, b), (.62, b), (.66, c), (1, c)); col = G.mul(col, G.grey(lin.lin(.3, .7, .78, 1.18))); col = G.mul(col, G.grey(n.lin(.3, .7, .8, 1.12))); col = G.mul(col, G.grey(1 - dirt * .5))
    return G.out(col, .88, height=wv * .5 + lin + n * .6, dist=.0008, Sheen_Weight=fuzz, Sheen_Roughness=.45, Specular_IOR_Level=.25)


def wicker():
    G = Graph("maloca_wicker"); st = G.attr("st"); x, y, i = G.xyz(st); dye = G.xyz(G.attr("mk"))[0]; n = G.noise(G.vec(x * 4 + i * 80, y * 16, i), 1.0, 3)
    col = G.ramp(i * .5 + n * .5, (.2, (.13, .068, .028)), (.5, (.29, .175, .075)), (.8, (.43, .29, .14))); col = G.mix(col, (.075, .024, .014), dye); return G.out(col, .55 + n * .2, height=n, dist=.0008)


def clay():
    G = Graph("maloca_clay"); P = G.pos(); y = G.xyz(G.attr("st"))[1]; a = G.noise(P, 7, 5, .65); w = G.noise(G.vec(0, 0, y), 160, 2)
    col = G.ramp(a, (.3, (.16, .058, .026)), (.5, (.30, .125, .058)), (.7, (.40, .19, .095))); soot = G.xyz(G.attr("mk"))[0]; col = G.mix(col, (.014, .010, .008), (soot * (.6 + a * .8)).clamp() * .93)
    return G.out(col, .74 - soot * .15, height=w * .6 + a * 1.2 + G.noise(P, 300, 2) * .3, dist=.0016)


def flame():
    G = Graph("maloca_flame"); v = G.xyz(G.attr("mk"))[0]
    col = G.ramp(v, (0, (.08, .18, 1.0)), (.10, (.45, .28, .25)), (.25, (1, .42, .08)), (.6, (1, .62, .20)), (1, (1, .33, .04))); lw = G.node("LayerWeight"); lw.inputs[0].default_value = .35; f = S(G, lw.outputs["Facing"])
    G.mat.cycles.emission_sampling = "NONE"
    return G.out((0, 0, 0), 1.0, Emission_Color=col, Emission_Strength=v.smooth(0, .3, 4, 26), Alpha=f.smooth(.45, 1.0, .95, 0) * v.smooth(.0, .16, .25, 1) * v.smooth(.82, 1.0, 1, .15), Specular_IOR_Level=0)


def everything():
    m = {f.__name__: f() for f in (rafter, cord, leaf, plank, post, bark, green, moss, wicker, clay, flame)}
    m["straw"], m["straw_red"], m["straw_green"] = mats()
    m["petal_rose"] = petal("maloca_petal_rose", (.62, .30, .42), (.60, .085, .30), (.70, .22, .48), (.36, .012, .14), (.86, .52, .05))
    m["petal_gold"] = petal("maloca_petal_gold", (.60, .42, .06), (.80, .47, .045), (.86, .56, .10), (.42, .10, .02), (.45, .03, .05))
    m["petal_white"] = petal("maloca_petal_white", (.60, .66, .38), (.80, .76, .72), (.84, .74, .78), (.55, .20, .42), (.66, .09, .36))
    m["cloth_low"] = cloth("maloca_cloth_low", (.36, .045, .035), (.62, .50, .34), (.035, .055, .12), thread=1500)
    m["blanket_a"] = cloth("maloca_blanket_a", (.50, .40, .27), (.075, .11, .16), (.34, .07, .035)); m["blanket_b"] = cloth("maloca_blanket_b", (.10, .15, .075), (.55, .42, .24), (.42, .16, .03))
    m["blanket_c"] = cloth("maloca_blanket_c", (.28, .045, .06), (.58, .46, .33), (.055, .035, .05)); m["hammock"] = cloth("maloca_hammock", (.55, .43, .28), (.40, .10, .045), (.10, .17, .19), thread=700)
    m["wax"] = solid("maloca_wax", (.72, .60, .40), .38, (20, .10), Subsurface_Weight=.8, Subsurface_Radius=(.012, .006, .003), Subsurface_Scale=1.0)
    m["glass"] = solid("maloca_glass", (.93, .97, .94), .03, (5, .02), Transmission_Weight=1.0, IOR=1.48); m["brew"] = solid("maloca_brew", (.050, .017, .006), .06, (9, .3), Specular_IOR_Level=.6)
    m["brass"] = solid("maloca_brass", (.52, .33, .12), .36, (30, .35), .5, Metallic=1.0); m["iron"] = solid("maloca_iron", (.050, .028, .018), .72, (60, .5), .8, Metallic=.15)
    m["skin"] = solid("maloca_drumskin", (.52, .39, .24), .55, (9, .25), .6, Subsurface_Weight=.2, Subsurface_Radius=(.004, .002, .001)); m["leather"] = solid("maloca_leather", (.15, .070, .032), .50, (25, .4), 1.0, hs=260, dist=.0006)
    m["sole"] = solid("maloca_sole", (.030, .024, .020), .72, (40, .3), 1.0); m["bottle_steel"] = solid("maloca_bottle_steel", (.06, .16, .18), .34, (6, .08), Coat_Weight=.3); m["bottle_blue"] = solid("maloca_bottle_plastic", (.62, .84, .93), .10, (4, .05), Transmission_Weight=.85, IOR=1.2)
    m["cap"] = solid("maloca_cap", (.03, .03, .032), .5, (40, .1)); m["water"] = solid("maloca_water", (.9, .97, 1), .02, (4, .01), Transmission_Weight=1.0, IOR=1.33); m["wick"] = solid("maloca_wick", (.010, .008, .007), .9)
    m["bowl"] = solid("maloca_bowl", (.17, .080, .035), .42, (14, .45), .7, hs=70); m["seed"] = solid("maloca_seed", (.22, .035, .018), .3, (30, .3)); m["earthpaint"] = solid("maloca_earthpaint", (.26, .055, .028), .7, (24, .4))
    return m
