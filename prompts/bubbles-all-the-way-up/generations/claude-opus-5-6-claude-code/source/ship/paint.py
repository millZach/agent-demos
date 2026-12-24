"""Materials of the ship as seen from 60 m and further: whatever is finer than a hand has melted into its average. Meshes carry edge, pid, tone, loc, wh as in hull/parts.py."""
from world import *
from skin import painted, foil, wrap, soft_step, bump
COLS = ((.205, .219, .224), (.262, .283, .290), (.330, .335, .330), (.165, .172, .134), (.170, .088, .062))      # old grey, newer grey, bare metal, olive, primer: the hull's own colours

def far_skin(name, cols=COLS, dark=1., rough=.56, big=1.):
    """plates: age by wh.z, seams full of grime, streaks along the ship, dents that catch the low sun"""
    m, g = material(name); p = g.coord(); tone, pid = g.attr("tone"), g.attr("pid"); lx, lz, _ = g.sep(g.attr("loc", "Vector")); w, d, gen = g.sep(g.attr("wh", "Vector")); x, y, z = g.sep(p)
    mul = lambda *a: a[0] if len(a) == 1 else g.m("MULTIPLY", a[0], mul(*a[1:])); add = lambda *a: a[0] if len(a) == 1 else g.m("ADD", a[0], add(*a[1:])); mid = lambda q, k: mul(g.m("SUBTRACT", q, .5), k)
    de = g.m("MINIMUM", g.m("MINIMUM", lx, g.m("SUBTRACT", w, lx)), g.m("MINIMUM", lz, g.m("SUBTRACT", d, lz))); de = g.m("ADD", g.m("MAXIMUM", de, 0.), g.m("MULTIPLY", g.m("LESS_THAN", de, -.3), 50.))      # far outside its own rectangle = a piece without seams
    q = g.v("ADD", p, g.v("SCALE", g.xyz(pid, mul(pid, 7.3), mul(pid, 3.1)), scale=90.))
    A, _ = g.noise(q, .22 / big, 4, .58); N, _ = g.noise(q, 1.3 / big, 5, .62); S, _ = g.noise(g.xyz(mul(x, .045), mul(z, .75), add(mul(y, .75), mul(pid, 9.))), 1., 5, .60); wide, _ = g.noise(p, .011, 3, .5)
    col = cols[0]
    for k, c in enumerate(cols[1:], 1): col = g.mix(g.m("COMPARE", gen, float(k), .3), col, c)
    lum = add(.58, mul(A, .52), mid(N, .42), mid(S, .75), mul(tone, .34), mid(wide, .75)); lum = mul(g.m("MAXIMUM", lum, .12), dark); col = g.mix(1., col, g.xyz(lum, lum, mul(lum, .985)), "MULTIPLY")
    flake = soft_step(g, add(mul(N, .62), mul(A, .40), mul(g.m("EXPONENT", mul(de, -2.4)), .13)), .665, .70); col = g.mix(mul(flake, .75), col, g.mix(soft_step(g, S, .44, .58), (.085, .070, .055), (.31, .30, .28))); grime = mul(g.m("EXPONENT", mul(de, -6.)), .50); col = g.mix(grime, col, (.030, .026, .021))
    soot = soft_step(g, S, .60, .78); col = g.mix(mul(soot, .55), col, (.045, .040, .034)); g2 = g.m("COMPARE", gen, 2., .3); H = add(mul(A, .16 * big), mul(N, .018 * big))
    g.out(g.shader("ShaderNodeBsdfPrincipled", Base_Color=col, Metallic=mul(g2, .6), Roughness=add(rough, mid(N, .25)), Normal=bump(g, H, 1.))); return m

def crate(name):
    """freight boxes of many owners, bleached"""
    m, g = material(name); p = g.coord(); pid, tone = g.attr("pid"), g.attr("tone"); N, _ = g.noise(g.v("ADD", p, g.v("SCALE", g.xyz(pid, pid, pid), scale=70.)), .7, 5, .62); S, _ = g.noise(g.v("MULTIPLY", p, (.12, 1.2, 1.2)), 1., 4, .6)
    c = g.ramp(g.m("FRACT", g.m("MULTIPLY", pid, 13.7)), [(0, (.150, .098, .078)), (.17, (.205, .202, .192)), (.40, (.118, .126, .130)), (.57, (.172, .150, .118)), (.68, (.235, .232, .225)), (.84, (.108, .114, .104)), (.94, (.080, .078, .076))], "CONSTANT")
    lum = g.m("ADD", .55, g.m("ADD", g.m("MULTIPLY", N, .75), g.m("ADD", g.m("MULTIPLY", tone, .25), g.m("MULTIPLY", g.m("SUBTRACT", S, .5), .5)))); g.out(g.shader("ShaderNodeBsdfPrincipled", Base_Color=g.mix(1., c, g.xyz(lum, lum, lum), "MULTIPLY"), Roughness=.62)); return m

def plain(name, col, rough=.6, metal=0., vary=.6, scale=.6):
    m, g = material(name); p = g.coord(); tone = g.attr("tone"); N, _ = g.noise(p, scale, 5, .62); lum = g.m("ADD", 1. - vary * .5, g.m("ADD", g.m("MULTIPLY", N, vary), g.m("MULTIPLY", tone, .30))); g.out(g.shader("ShaderNodeBsdfPrincipled", Base_Color=g.mix(1., col, g.xyz(lum, lum, lum), "MULTIPLY"), Roughness=rough, Metallic=metal)); return m

def burnt(name):
    """the engine bells: heat-stained metal, sooty towards the rim and inside"""
    m, g = material(name); x, y, z = g.sep(g.coord()); N, _ = g.noise(g.coord(), .35, 5, .62); S, _ = g.noise(g.xyz(g.m("MULTIPLY", x, .05), y, z), .6, 5, .6); t = g.m("ADD", g.m("DIVIDE", g.m("SUBTRACT", x, 392.), 42.), g.m("MULTIPLY", g.m("SUBTRACT", S, .5), .55)); c = g.ramp(t, [(0., (.30, .295, .28)), (.28, (.29, .262, .225)), (.52, (.225, .196, .175)), (.78, (.140, .130, .124)), (1., (.080, .076, .073))]); lum = g.m("ADD", .6, g.m("MULTIPLY", N, .8))
    g.out(g.shader("ShaderNodeBsdfPrincipled", Base_Color=g.mix(1., c, g.xyz(lum, lum, lum), "MULTIPLY"), Metallic=.25, Roughness=.52)); return m

def lamp(name, strength=1.05):
    """a window with somebody behind it: a lamp somewhere in the upper half of the room, darker towards the edges and the floor. tone = how bright"""
    m, g = material(name); e = g.add("ShaderNodeEmission"); pid = g.attr("pid"); x, y, _ = g.sep(g.attr("loc", "Vector")); fr = lambda k: g.m("FRACT", g.m("MULTIPLY", pid, k)); dx = g.m("SUBTRACT", x, g.m("MULTIPLY_ADD", fr(17.3), 1.1, -.55)); dy = g.m("SUBTRACT", y, g.m("MULTIPLY_ADD", fr(31.7), .7, .0)); d2 = g.m("ADD", g.m("MULTIPLY", dx, dx), g.m("MULTIPLY", dy, dy))
    f = g.m("ADD", .20, g.m("MULTIPLY", 1.15, g.m("EXPONENT", g.m("MULTIPLY", d2, -1.9)))); n, _ = g.noise(g.v("ADD", g.attr("loc", "Vector"), g.xyz(g.m("MULTIPLY", pid, 90.), 0., 0.)), 1.7, 3, .5); f = g.m("MULTIPLY", f, g.m("MULTIPLY_ADD", n, 1.3, .35)); warm = g.ramp(fr(5.3), [(0, (1., .42, .13)), (.6, (1., .52, .21)), (1, (1., .68, .40))])
    g.put(e.inputs[0], g.mix(g.m("MINIMUM", f, 1.), g.mix(1., warm, (1., .72, .50), "MULTIPLY"), warm)); g.put(e.inputs[1], g.m("MULTIPLY", g.m("MULTIPLY", g.m("MAXIMUM", g.m("ADD", .8, g.attr("tone")), .25), strength), f)); g.out(e.outputs[0]); m.cycles.emission_sampling = "NONE"; return m

def all_of_them():
    return dict(far=far_skin("ship_far"), old=far_skin("ship_old", ((.175, .170, .155), (.215, .200, .170), (.30, .295, .28), (.120, .118, .100), (.190, .095, .060)), dark=.92, rough=.64), white=far_skin("ship_white", ((.345, .342, .325), (.40, .40, .385), (.36, .36, .35), (.30, .285, .24), (.27, .20, .11)), rough=.5), part=painted("ship_part", (.196, .204, .204), wear=.62, dust=.4, vary=.5),
                lattice=plain("ship_lattice", (.150, .148, .140), .55, .3), dark=plain("ship_dark", (.028, .027, .026), .8), pipe=plain("ship_pipe", (.232, .240, .240), .45, .55), wrap=wrap("ship_wrap"), rail=plain("ship_rail", (.27, .205, .092), .5), foil=foil("ship_foil"), crate=crate("ship_crate"), bell=burnt("ship_bell"), glass=plain("ship_glass", (.006, .006, .007), .08), lit=lamp("ship_lit"), ochre=plain("ship_ochre", (.23, .15, .055), .6))
