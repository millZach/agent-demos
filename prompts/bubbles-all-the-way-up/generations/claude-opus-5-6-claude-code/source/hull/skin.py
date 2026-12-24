"""Materials of the hull and its window: paint worn through to metal, turned metal, rubber, glass. Meshes from parts.py carry the data: edge, pid, tone, loc, wh."""
from world import *
import os, numpy as np
from parts import bend

def soft_step(g, x, a, b): n = g.add("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); g.put(n.inputs[0], x); n.inputs[1].default_value = a; n.inputs[2].default_value = b; return n.outputs[0]
def bump(g, h, dist, strength=1., normal=None): n = g.add("ShaderNodeBump"); g.put(n.inputs["Height"], h); n.inputs["Distance"].default_value = dist; n.inputs["Strength"].default_value = strength; g.put(n.inputs["Normal"], normal); return n.outputs[0]

def painted(name, col=(.20, .20, .19), bare=(.36, .35, .33), rough=.55, wear=.5, dust=.35, metal=0., fine=1., vary=.35):
    """paint or oxide over metal. wear 0 to 1 = how much of the edges is rubbed bright, metal = 1 for parts that were never painted"""
    m, g = material(name); p = g.coord(); e, tone, pid = g.attr("edge"), g.attr("tone"), g.attr("pid"); q = g.v("ADD", p, g.v("SCALE", g.xyz(pid, g.m("MULTIPLY", pid, 7.3), g.m("MULTIPLY", pid, 3.1)), scale=20.))
    a, _ = g.noise(q, 2.2 * fine, 5, .6); b, _ = g.noise(q, 22. * fine, 6, .62); c, _ = g.noise(q, 170. * fine, 4, .6)
    rub = g.m("ADD", g.m("MULTIPLY", e, .75), g.m("ADD", g.m("MULTIPLY", g.m("SUBTRACT", b, .5), 1.1), g.m("MULTIPLY", g.m("SUBTRACT", a, .5), .6))); w = soft_step(g, rub, .84 - .55 * wear, .97 - .55 * wear)
    lum = g.m("ADD", g.m("ADD", 1. - vary * .5, g.m("MULTIPLY", a, vary)), g.m("ADD", g.m("MULTIPLY", tone, .45), g.m("MULTIPLY", g.m("SUBTRACT", b, .5), .30))); base = g.mix(1., col, g.xyz(lum, lum, lum), "MULTIPLY")
    d = g.m("MULTIPLY", soft_step(g, g.m("ADD", a, g.m("MULTIPLY", c, .25)), .50, .85), g.m("MULTIPLY", g.m("SUBTRACT", 1., e), dust)); base = g.mix(d, base, (.27, .258, .235)); met = g.m("MAXIMUM", g.m("MULTIPLY", w, .9), metal * 1.); met = g.m("MULTIPLY", met, g.m("SUBTRACT", 1., d))
    chip = g.m("MULTIPLY", soft_step(g, g.m("ADD", g.m("ADD", g.m("MULTIPLY", b, .62), g.m("MULTIPLY", c, .42)), g.m("MULTIPLY", a, .25)), .735, .755), 1. - metal); base = g.mix(chip, base, g.mix(soft_step(g, c, .45, .55), tuple(v * .35 for v in col), bare)); stain, _ = g.noise(g.xyz(g.m("MULTIPLY", g.sep(q)[0], .7), g.sep(q)[1], g.m("MULTIPLY", g.sep(q)[2], 3.5)), 2.4, 6, .66); base = g.mix(g.m("MULTIPLY", soft_step(g, stain, .50, .74), .55), base, tuple(v * .33 for v in col))
    colr = g.mix(w, base, bare); rr = g.m("ADD", g.m("ADD", g.m("MULTIPLY", g.m("SUBTRACT", 1., w), rough - .30), .22), g.m("MULTIPLY", c, .20))
    n = bump(g, c, .00012, .5); n = bump(g, b, .0010, .5, n); g.out(g.shader("ShaderNodeBsdfPrincipled", Base_Color=colr, Metallic=met, Roughness=rr, Normal=n)); return m

def turned(name, col=(.40, .39, .37), rough=.30, dust=.3, axis="Y"):
    """metal from the lathe: fine rings, fingerprints and dust, rubbed edges"""
    m, g = material(name); p = g.coord(); x, y, z = g.sep(p); r = g.m("SQRT", g.m("ADD", g.m("MULTIPLY", x, x), g.m("MULTIPLY", z, z))); e = g.attr("edge")
    a, _ = g.noise(p, 9., 6, .62); b, _ = g.noise(p, 60., 5, .6); k, _ = g.noise(g.xyz(g.m("MULTIPLY", r, 1.), g.m("MULTIPLY", y, 1.), 0), 1500., 3, .7); arc, _ = g.noise(g.xyz(g.m("MULTIPLY", r, 40.), g.m("MULTIPLY", y, 40.), g.m("ARCTAN2", x, z)), 3., 5, .6)
    d = g.m("MULTIPLY", soft_step(g, g.m("ADD", g.m("MULTIPLY", a, .8), g.m("MULTIPLY", b, .35)), .52, .80), g.m("MULTIPLY", g.m("SUBTRACT", 1., g.m("MULTIPLY", e, .8)), dust)); lum = g.m("ADD", .72, g.m("MULTIPLY", arc, .55)); c = g.mix(1., col, g.xyz(lum, lum, lum), "MULTIPLY"); c = g.mix(d, c, (.22, .20, .175))
    t = g.add("ShaderNodeTangent", direction_type="RADIAL", axis=axis); n = bump(g, k, .00012, .35); n = bump(g, b, .0006, .25, n)
    g.out(g.shader("ShaderNodeBsdfPrincipled", Base_Color=c, Metallic=g.m("SUBTRACT", 1., d), Roughness=g.m("ADD", rough, g.m("ADD", g.m("MULTIPLY", d, .4), g.m("MULTIPLY", g.m("SUBTRACT", a, .5), .25))), Anisotropic=.6, Normal=n, Tangent=t.outputs[0])); return m

def rubber(name, col=(.022, .021, .020)):
    m, g = material(name); p = g.coord(); a, _ = g.noise(p, 14., 6, .65); b, _ = g.noise(p, 120., 4, .6); v = g.add("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE"); g.put(v.inputs["Vector"], g.v("ADD", p, g.v("SCALE", g.noise(p, 60., 3)[1], scale=.012))); v.inputs["Scale"].default_value = 95.
    crack = g.m("SUBTRACT", 1., soft_step(g, v.outputs[0], .0, .05)); crack = g.m("MULTIPLY", crack, soft_step(g, a, .48, .60)); d = g.m("MULTIPLY", soft_step(g, g.m("ADD", a, g.m("MULTIPLY", b, .3)), .55, .85), .55); c = g.mix(d, col, (.16, .145, .125)); c = g.mix(g.m("MULTIPLY", crack, .8), c, (.004, .004, .004))
    n = bump(g, g.m("SUBTRACT", g.m("MULTIPLY", b, .3), crack), .0012, .6); g.out(g.shader("ShaderNodeBsdfPrincipled", Base_Color=c, Roughness=g.m("ADD", .55, g.m("MULTIPLY", d, .35)), Normal=n)); return m

LAMP = (.238, 2.419, .22)                                                          # the reading lamp in cabin.blend
MIRROR = .08                                                                      # the pane's mirror until 26.2 s, see glass() in ship/ship.py
GREASE, VEIL, HAIR, HAZE, BASE = map(float, os.environ.get("GLASS", ".04,.45,.24,.05,.3").split(","))      # how strong: prints, dust and scratches, hairlines round the lamp, dust and prints lit from behind by the lamp, the even film of dust. The glass of the first stills was .035,1,0,0,1
def pane(name, side, tex=None, hair=None):
    """a thin sheet of old glass: clear, a weak mirror, plus a veil of scratches, dust, prints and frost (all faint). side = +1 inner sheet, -1 outer sheet. tex = image: R veil, G grease, B frost (made by tex.py). hair = image: hairlines with their direction"""
    m, g = material(name); p = g.coord(); x, y, z = g.sep(p); r = g.m("SQRT", g.m("ADD", g.m("MULTIPLY", x, x), g.m("MULTIPLY", z, z))); a, _ = g.noise(p, 5., 5, .6); b, _ = g.noise(p, 420., 3, .7); edge = soft_step(g, r, .30, .43)
    if tex is None:
        s = None
        for k, (ang, sc) in enumerate(((.5, 1.), (2.1, 1.3), (1.2, .8))): q = g.xyz(g.m("ADD", g.m("MULTIPLY", x, math.cos(ang)), g.m("MULTIPLY", z, math.sin(ang))), g.m("MULTIPLY", g.m("SUBTRACT", g.m("MULTIPLY", z, math.cos(ang)), g.m("MULTIPLY", x, math.sin(ang))), 90.), k); t = soft_step(g, g.noise(q, 7. * sc, 2, .5)[0], .715, .735); s = t if s is None else g.m("ADD", s, t)
        veil = g.m("ADD", g.m("MULTIPLY", s, .10), g.m("MULTIPLY", soft_step(g, b, .66, .78), .10)); grease = g.m("MULTIPLY", soft_step(g, a, .5, .75), .25); ice = g.m("MULTIPLY", g.m("POWER", edge, 3.), g.m("MULTIPLY", soft_step(g, g.noise(p, 38., 8, .72, 1.6)[0], .47, .62), .55))
    else:
        i = g.add("ShaderNodeTexImage", interpolation="Linear", extension="CLIP"); i.image = tex; g.put(i.inputs[0], g.xyz(g.m("ADD", g.m("DIVIDE", x, .88), .5), g.m("ADD", g.m("DIVIDE", z, .88), .5), 0)); veil, grease, ice = g.sep(i.outputs[0])
    # the film's camera backs out through this glass. Everything the glass does therefore grows with the distance from the lens: nothing at the lens itself, so no picture jumps when a sheet passes it
    far = g.add("ShaderNodeCameraData").outputs["View Distance"]; soft, quick = soft_step(g, far, .0, .26), soft_step(g, far, .002, .06)
    film = g.m("MULTIPLY", g.m("ADD", g.m("ADD", g.m("MULTIPLY", veil, VEIL), g.m("MULTIPLY", grease, GREASE)), g.m("MULTIPLY", g.m("ADD", .004, g.m("MULTIPLY", edge, .012)), BASE), clamp=True), quick); ice = g.m("MULTIPLY", ice, quick); lw = g.add("ShaderNodeFresnel"); lw.inputs[0].default_value = 1.38; mv = g.add("ShaderNodeValue"); mv.name = mv.label = "mirror"; mv.outputs[0].default_value = MIRROR; mir = g.m("MULTIPLY", g.m("MULTIPLY", g.m("MULTIPLY", lw.outputs[0], .14), soft), mv.outputs[0])      # coated: a quarter of plain glass. "mirror": how much of that; the planet outside lies as a grey disc over her hair while we back out (25.2 to 26.4 s), so it is nearly off then. ship.py moves it
    A = g.add("ShaderNodeMixShader"); g.put(A.inputs[0], mir); g.l.new(g.shader("ShaderNodeBsdfTransparent", Color=g.mix(soft, (1., 1., 1.), (.962, .978, .968))), A.inputs[1]); g.l.new(g.shader("ShaderNodeBsdfAnisotropic", Color=(.95, .97, 1.), Roughness=g.m("ADD", .004, g.m("MULTIPLY", grease, .22))), A.inputs[2])
    D = g.add("ShaderNodeAddShader"); g.l.new(g.shader("ShaderNodeBsdfDiffuse", Color=(.42, .42, .41)), D.inputs[0]); g.l.new(g.shader("ShaderNodeBsdfTranslucent", Color=(.42, .42, .41)), D.inputs[1])
    B = g.add("ShaderNodeMixShader"); g.put(B.inputs[0], g.m("ADD", film, ice, clamp=True)); g.l.new(A.outputs[0], B.inputs[1]); g.l.new(D.outputs[0], B.inputs[2])
    if hair is None: g.out(B.outputs[0]); return m
    # light of the lamp behind the glass: a hairline sends it on in a flat fan across its own direction, so one sees only those that lie across the way from here to the lamp: broken rings round it. Dust and prints glow a little near the lamp
    e = g.add("ShaderNodeNewGeometry"); to = g.v("NORMALIZE", g.v("SUBTRACT", LAMP, e.outputs["Position"])); dx, _, dz = g.sep(g.v("ADD", to, e.outputs["Incoming"])); xx, zz = g.m("MULTIPLY", dx, dx), g.m("MULTIPLY", dz, dz); q2 = g.m("ADD", g.m("ADD", xx, zz), 1e-7)
    u, w = g.m("ADD", g.m("DIVIDE", x, .88 * side), .5), g.m("ADD", g.m("DIVIDE", z, .88), .5); j = g.add("ShaderNodeTexImage", interpolation="Linear", extension="CLIP"); j.image = hair; g.put(j.inputs[0], g.xyz(u, w, 0)); deep, c2, s2 = g.sep(j.outputs[0]); c2, s2 = g.m("MULTIPLY_ADD", c2, 2., -1.), g.m("MULTIPLY", g.m("MULTIPLY_ADD", s2, 2., -1.), float(side))
    along = g.m("MULTIPLY_ADD", g.m("DIVIDE", g.m("ADD", g.m("MULTIPLY", c2, g.m("SUBTRACT", xx, zz)), g.m("MULTIPLY", s2, g.m("MULTIPLY", g.m("MULTIPLY", dx, dz), 2.))), q2), .5, .5)          # 0 = lies across, 1 = points at the lamp
    ring = g.m("MULTIPLY", g.m("MULTIPLY", deep, g.m("EXPONENT", g.m("MULTIPLY", along, -1 / .014))), g.m("POWER", g.m("ADD", 1., g.m("DIVIDE", q2, .012)), -1.1)); haze = g.m("MULTIPLY", g.m("ADD", g.m("MULTIPLY", veil, 2.), g.m("MULTIPLY", grease, .35)), g.m("POWER", g.m("ADD", 1., g.m("DIVIDE", q2, .010)), -1.4)); lamp = g.add("ShaderNodeValue"); lamp.name = lamp.label = "lamp"; lamp.outputs[0].default_value = 1.          # "lamp": how much brighter the cabin's lamps are than built. ship.py moves it
    E = g.add("ShaderNodeEmission"); E.inputs[0].default_value = (1., .70, .43, 1); g.put(E.inputs[1], g.m("MULTIPLY", g.m("MULTIPLY", g.m("ADD", g.m("MULTIPLY", ring, HAIR), g.m("MULTIPLY", haze, HAZE)), quick), lamp.outputs[0])); Z = g.add("ShaderNodeAddShader"); g.l.new(B.outputs[0], Z.inputs[0]); g.l.new(E.outputs[0], Z.inputs[1]); g.out(Z.outputs[0]); m.cycles.emission_sampling = "NONE"; return m

# ---------------------------------------------------------------- the plates of the hull
SOOT = [(-5.35 + .30, 4.62, 1, 3.4, 1.05, .96), (-5.35 - .30, 4.62, 179, 3.8, 1.05, .96), (-5.35, 4.75, 90, 1.4, 1.1, .9), (-5.35, 4.40, -90, 2.3, .95, .92)]      # x, z, direction in degrees, length, width, strength: thrusters
RUN = [(-4.75, -2.04, 184, 3.9, 1.35, .85), (3.2, 2.2, 183, 3.4, .30, .5), (.98, -2.50, 181, 2.3, .55, .6), (6.15, -2.36, 184, 3.4, 1.0, .75), (-4.0, -2.55, 183, 1.8, .35, .55), (-9.4, 1.3, 182, 2.2, .5, .6), (-6.6, -3.55, 183, 1.7, .9, .4), (6.4, -3.5, 184, 2.4, .9, .45)]                       # dark streaks from vents and leaks, blown aft

SCARS = [(3.15, -3.42, 7.95, -2.86, .020), (3.4, -3.36, 7.2, -2.98, .008), (3.0, -3.50, 6.4, -3.16, .006), (-7.9, -.62, -4.1, -1.34, .012), (-7.6, -.60, -4.9, -1.12, .005), (-1.9, 3.55, 1.6, 4.30, .012)]      # x, z from and to, half width

HITS = [(.35, 4.35, .044), (3.55, -2.92, .027), (-10.2, -1.75, .030), (-4.0, -.40, .017), (-1.44, .56, .013), (-6.30, -3.25, .023), (4.60, 4.70, .021), (-2.42, -3.18, .015), (-8.9, 4.6, .026), (1.55, -3.55, .018), (12.9, 1.3, .03), (-15.2, -2.6, .035), (15.4, -5.2, .04)]      # craters of fast dust that somebody would remember: x, z (flat), radius
WALK = [(-10.6, 6.4, -3.0, -1.10), (-8.5, -7.2, -14., 1.7), (4.2, 7.7, -1.35, -.55), (-1.1, 2.6, -4.6, -2.9), (-3.6, 9.4, 3.35, 4.2), (7.5, 8.3, -.7, 1.4)]      # x0, x1, z0, z1: where boots drag along

def plume(g, x, z, wob, c):
    """soft tongue of soot starting at x, z"""
    cx, cz, deg, L, W, k = c; ca, sa = math.cos(math.radians(deg)), math.sin(math.radians(deg)); u = g.m("ADD", g.m("MULTIPLY", g.m("SUBTRACT", x, cx), ca), g.m("MULTIPLY", g.m("SUBTRACT", z, cz), sa)); v = g.m("SUBTRACT", g.m("MULTIPLY", g.m("SUBTRACT", z, cz), ca), g.m("MULTIPLY", g.m("SUBTRACT", x, cx), sa)); t = g.m("DIVIDE", u, L)
    v = g.m("ADD", v, g.m("MULTIPLY", g.m("SUBTRACT", wob, .5), W * .9)); wide = g.m("MULTIPLY", g.m("ADD", .30, g.m("MAXIMUM", t, 0.)), W); s = g.m("EXPONENT", g.m("MULTIPLY", g.m("POWER", g.m("DIVIDE", v, wide), 2.), -1.)); return g.m("MULTIPLY", g.m("MULTIPLY", s, g.m("MULTIPLY", soft_step(g, t, -.04, .05), soft_step(g, t, 1.15, .18))), k)

def plates(name):
    """sheet metal: three generations of paint, dents and waves of thin sheet, craters, grime in the seams, streaks, soot, an old stripe. All in metres"""
    m, g = material(name); p = g.coord(); e, tone, pid = g.attr("edge"), g.attr("tone"), g.attr("pid"); lx, lz, _ = g.sep(g.attr("loc", "Vector")); w, d, gen = g.sep(g.attr("wh", "Vector")); x, y, z = g.sep(p); q = g.v("ADD", p, g.v("SCALE", g.xyz(pid, g.m("MULTIPLY", pid, 7.3), g.m("MULTIPLY", pid, 3.1)), scale=23.)); inv = lambda a: g.m("SUBTRACT", 1., a); mul = lambda *a: a[0] if len(a) == 1 else g.m("MULTIPLY", a[0], mul(*a[1:])); add = lambda *a: a[0] if len(a) == 1 else g.m("ADD", a[0], add(*a[1:]))
    de = g.m("MINIMUM", g.m("MINIMUM", lx, g.m("SUBTRACT", w, lx)), g.m("MINIMUM", lz, g.m("SUBTRACT", d, lz))); g1 = g.m("COMPARE", gen, 1., .3); g2 = g.m("COMPARE", gen, 2., .3); g3 = g.m("COMPARE", gen, 3., .3); g0 = g.m("COMPARE", gen, 0., .3)
    A, Ac = g.noise(q, 1.5, 5, .58); N, _ = g.noise(q, 9., 6, .62); F, _ = g.noise(q, 70., 5, .65); S, _ = g.noise(g.xyz(g.m("MULTIPLY", x, .55), g.m("MULTIPLY", z, 7.5), g.m("MULTIPLY", pid, 9.)), 1., 5, .58); wide, _ = g.noise(p, .28, 3, .5)
    # height in metres
    o = g.add("ShaderNodeTexVoronoi", voronoi_dimensions="2D"); g.put(o.inputs["Vector"], g.xyz(x, z, 0)); o.inputs["Scale"].default_value = 1.05; cr, cg, _ = g.sep(o.outputs["Color"]); R = add(.003, mul(.048, g.m("POWER", cr, 7.))); rr = g.m("DIVIDE", g.m("ADD", g.m("DIVIDE", o.outputs["Distance"], 1.05), mul(g.m("SUBTRACT", N, .5), .012)), R); pit = mul(g.m("MAXIMUM", inv(mul(rr, rr)), 0.), R, -.27); rim = mul(g.m("EXPONENT", mul(g.m("POWER", g.m("SUBTRACT", rr, 1.10), 2.), -11.)), R, .030)
    o2 = g.add("ShaderNodeTexVoronoi", voronoi_dimensions="2D"); g.put(o2.inputs["Vector"], g.xyz(x, z, 0)); o2.inputs["Scale"].default_value = 5.; c2 = g.sep(o2.outputs["Color"])[0]; R2 = mul(.013, g.m("POWER", c2, 4.)); r2 = g.m("DIVIDE", g.m("DIVIDE", o2.outputs["Distance"], 5.), g.m("ADD", R2, 1e-4)); pit2 = mul(g.m("MAXIMUM", inv(mul(r2, r2)), 0.), R2, -.5)
    wave, _ = g.noise(q, 2.7, 2, .42); dent, _ = g.noise(q, 2.3, 1, .4); inside = soft_step(g, de, .0, .10); thin = add(.55, mul(g2, .55), mul(g1, -.15))
    scar = None
    for x0, z0, x1, z1, wd in SCARS:
        L = math.hypot(x1 - x0, z1 - z0); ca, sa = (x1 - x0) / L, (z1 - z0) / L; u = add(mul(g.m("SUBTRACT", x, x0), ca), mul(g.m("SUBTRACT", z, z0), sa)); v = g.m("SUBTRACT", mul(g.m("SUBTRACT", z, z0), ca), mul(g.m("SUBTRACT", x, x0), sa)); slow, _ = g.noise(g.xyz(mul(u, .8), z0, 0), 1., 2, .5); v = add(v, mul(g.m("SUBTRACT", slow, .5), .16)); skip, _ = g.noise(g.xyz(mul(u, 2.6), mul(v, 60.), x0), 1., 4, .7); r_ = mul(soft_step(g, g.m("ABSOLUTE", v), wd, wd * .55), soft_step(g, u, 0., L * .12), soft_step(g, u, L, L * .7), soft_step(g, skip, .40, .52)); scar = r_ if scar is None else g.m("MAXIMUM", scar, r_)
    scar_h = mul(scar, -.0022)
    hx = g.m("POWER", g.m("ABSOLUTE", g.m("COSINE", mul(x, math.pi / .70))), 6.); hz = g.m("POWER", g.m("ABSOLUTE", g.m("COSINE", mul(z, math.pi / .59))), 8.); hungry = mul(g.m("MAXIMUM", hx, mul(hz, .8)), add(.0010, mul(g0, .0030), mul(g.m("SUBTRACT", A, .4), .006)), inside)      # thin old sheet sags between the ribs behind it
    hurt = g.m("FRACT", mul(pid, 31.7)); hurt = add(.16, mul(g.m("POWER", hurt, 2.2), 1.75))
    H = add(mul(hungry, add(.5, mul(hurt, .6))), mul(g.m("SUBTRACT", wave, .5), .0120, inside, thin, hurt), mul(soft_step(g, dent, .60, .82), -.0085, inside, hurt), scar_h, mul(g.m("EXPONENT", mul(de, -34.)), -.0012), pit, rim, pit2, mul(N, .00042), mul(F, .00005))
    # colour
    warm = g.m("MULTIPLY", g.m("FRACT", mul(pid, 17.3)), .55); col = g.mix(warm, (.205, .219, .224), (.232, .226, .205)); col = g.mix(g1, col, (.262, .283, .290)); col = g.mix(g2, col, (.315, .325, .330)); col = g.mix(g3, col, (.170, .182, .138)); fade = soft_step(g, add(mul(A, .55), mul(N, .42), mul(S, .25), mul(F, .12)), .635, .685)
    band = mul(g.m("MULTIPLY", soft_step(g, z, -1.86, -1.855), soft_step(g, z, -1.315, -1.32)), g0); thinb = mul(soft_step(g, z, -2.02, -2.017), soft_step(g, z, -1.947, -1.95), g0); col = g.mix(mul(band, add(.80, mul(fade, -.72))), col, (.205, .078, .046)); col = g.mix(mul(thinb, add(.75, mul(fade, -.7))), col, (.205, .078, .046))
    glyph = None
    for x0, x1, z0, z1 in ((-8.10, -7.72, -4.75, -2.75), (-7.72, -6.95, -3.12, -2.75), (-7.35, -6.98, -4.75, -3.6), (-6.55, -6.17, -4.75, -2.75), (-6.17, -5.40, -4.75, -4.38), (-5.80, -5.42, -4.0, -2.75), (2.9, 3.05, -2.4, -1.35), (3.25, 3.4, -2.4, -1.35)): r = mul(soft_step(g, x, x0, x0 + .004), soft_step(g, x, x1, x1 - .004), soft_step(g, z, z0, z0 + .004), soft_step(g, z, z1, z1 - .004)); glyph = r if glyph is None else g.m("MAXIMUM", glyph, r)
    col = g.mix(mul(glyph, g0, add(.62, mul(fade, -.60))), col, (.045, .045, .044))
    lum = add(.60, mul(A, .52), mul(g.m("SUBTRACT", N, .5), .32), mul(g.m("SUBTRACT", S, .5), .52), mul(tone, .34), mul(g.m("SUBTRACT", wide, .5), .55), mul(g.m("SUBTRACT", F, .5), .25)); col = g.mix(1., col, g.xyz(lum, lum, mul(lum, .985)), "MULTIPLY")
    chip = mul(soft_step(g, add(mul(N, .62), mul(F, .42), mul(g.m("EXPONENT", mul(de, -26.)), .20), mul(A, .22)), .755, .775), inv(g2)); under = g.mix(soft_step(g, F, .46, .54), (.085, .078, .068), (.33, .32, .30)); col = g.mix(chip, col, under)
    rub = soft_step(g, add(mul(e, .75), mul(g.m("SUBTRACT", N, .5), 1.3), mul(g.m("SUBTRACT", F, .5), .8)), .52, .70); col = g.mix(rub, col, (.42, .41, .39)); grime = mul(g.m("EXPONENT", mul(de, -55.)), inv(rub), .62); col = g.mix(grime, col, (.030, .026, .021)); dust = mul(soft_step(g, add(A, mul(F, .3)), .60, .95), .35); col = g.mix(dust, col, (.255, .245, .225))
    col = g.mix(mul(scar, .85), col, g.mix(soft_step(g, F, .42, .58), (.10, .092, .08), (.40, .405, .40)))
    line = None
    for k, (an, sc, long) in enumerate(((.12, 2.6, 60.), (1.35, 2.1, 70.), (-.65, 3.1, 48.))):                 # long hair-fine scratches from tools and tethers, in three habits
        ca, sa = math.cos(an), math.sin(an); v_ = g.xyz(mul(g.m("ADD", mul(x, ca), mul(z, sa)), sc), mul(g.m("SUBTRACT", mul(z, ca), mul(x, sa)), sc * long), mul(k * 3.7 + 1., 1.)); r_ = soft_step(g, g.noise(v_, 1., 1, .4)[0], .735, .765); line = r_ if line is None else g.m("MAXIMUM", line, r_)
    col = g.mix(mul(line, soft_step(g, A, .42, .60), .55), col, (.40, .41, .41))
    walk = None
    for x0, x1, z0, z1 in WALK: r_ = mul(soft_step(g, x, x0 - .3, x0 + .3), soft_step(g, x, x1 + .3, x1 - .3), soft_step(g, z, z0 - .3, z0 + .3), soft_step(g, z, z1 + .1, z1 - .3)); walk = r_ if walk is None else g.m("MAXIMUM", walk, r_)
    kick = None; _, bent = g.noise(p, 1.35, 2, .5); P_ = g.v("ADD", p, g.v("SCALE", g.v("SUBTRACT", bent, (.5, .5, .5)), scale=.30)); X_, _, Z_ = g.sep(P_)
    for k, (an, sc, lo) in enumerate(((.30, 3.4, .655), (-.80, 4.4, .670), (1.25, 3.8, .675))):                # short bent black marks of rubber soles. Every place has its own habit of direction, most places have none
        ca, sa = math.cos(an), math.sin(an); v_ = g.xyz(mul(g.m("ADD", mul(X_, ca), mul(Z_, sa)), sc), mul(g.m("SUBTRACT", mul(Z_, ca), mul(X_, sa)), sc * 11.), k * 5.3 + 2.); here, _ = g.noise(g.v("ADD", p, (k * 7.7, 3.1, k * 2.9)), 1.05, 2, .5); r_ = mul(soft_step(g, g.noise(v_, 1., 2, .5)[0], lo, lo + .05), soft_step(g, here, .52, .64)); kick = r_ if kick is None else g.m("MAXIMUM", kick, r_)
    col = g.mix(mul(kick, walk, soft_step(g, F, .34, .54), .58), col, (.034, .031, .029))
    V, W_ = None, None                                                                                        # craters: vector to the nearest one in units of its radius
    for hx_, hz_, r_ in HITS: c_ = tuple(float(q) for q in bend(np.array([[hx_, hz_, 0.]]))[0]); D_ = g.v("SCALE", g.v("SUBTRACT", p, c_), scale=1. / r_); w_ = g.m("LESS_THAN", g.v("LENGTH", D_), 9.); D_ = g.v("SCALE", D_, scale=w_); V = D_ if V is None else g.v("ADD", V, D_); W_ = w_ if W_ is None else g.m("ADD", W_, w_)
    t0 = add(g.v("LENGTH", V), mul(inv(W_), 99.)); ray, _ = g.noise(g.v("ADD", g.v("NORMALIZE", V), g.v("SCALE", p, scale=.4)), 3.1, 3, .6); t1 = mul(t0, add(.78, mul(N, .44))); H = add(H, mul(g.m("MAXIMUM", inv(mul(t1, t1)), 0.), -.013), mul(g.m("EXPONENT", mul(g.m("POWER", g.m("SUBTRACT", t1, 1.15), 2.), -9.)), .0042))
    halo = mul(g.m("EXPONENT", mul(t0, t0, -.075)), soft_step(g, ray, .40, .60), .60); col = g.mix(halo, col, (.050, .046, .042)); spall = soft_step(g, add(t0, mul(g.m("SUBTRACT", N, .5), 2.6), mul(g.m("SUBTRACT", ray, .5), 3.2)), 2.5, 2.25); col = g.mix(spall, col, g.mix(soft_step(g, t1, .75, 1.2), (.085, .080, .075), g.mix(soft_step(g, F, .42, .58), (.27, .265, .255), (.44, .435, .42)))); rub = g.m("MAXIMUM", rub, mul(spall, .8))
    ao = g.add("ShaderNodeAmbientOcclusion", samples=4); ao.inputs["Distance"].default_value = .32; corner = g.m("SUBTRACT", 1., soft_step(g, ao.outputs["AO"], .25, .95)); col = g.mix(mul(corner, add(.35, mul(N, .55)), .85), col, (.034, .030, .025))
    wob, _ = g.noise(p, 3.2, 6, .62); s = None
    for c in SOOT + RUN: t = plume(g, x, z, wob, c); s = t if s is None else g.m("MAXIMUM", s, t)
    s = g.m("MULTIPLY", s, add(.55, mul(wob, .9)), clamp=True); col = g.mix(s, col, (.016, .0135, .011)); met = mul(g.m("MAXIMUM", mul(g2, .72), g.m("MAXIMUM", mul(rub, .9), mul(chip, soft_step(g, F, .46, .54), .8))), inv(dust), inv(s)); ro = add(.52, mul(g1, -.10), mul(g2, -.08), mul(rub, -.18), mul(g.m("SUBTRACT", N, .5), .22), mul(s, .25))
    g.out(g.shader("ShaderNodeBsdfPrincipled", Base_Color=col, Metallic=met, Roughness=ro, Normal=bump(g, H, 1.))); return m

def foil(name, col=(.70, .69, .655)):
    """old crinkled insulation: bright metal foil in many small flat facets, dulled here and there, a few warm stains"""
    m, g = material(name); p = g.coord(); a, _ = g.noise(p, 1.7, 5, .6); b, _ = g.noise(p, 45., 4, .6); wob = g.v("SCALE", g.v("SUBTRACT", g.noise(p, 5., 3)[1], (.5, .5, .5)), scale=.16); h = None
    for s, k in ((4.2, .036), (9.5, .0125), (24., .0022)):                             # facets: distance to the nearest crease, a tent over every cell
        v = g.add("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE"); g.put(v.inputs["Vector"], g.v("ADD", p, wob)); v.inputs["Scale"].default_value = s; w = g.m("MULTIPLY", v.outputs[0], k); h = w if h is None else g.m("ADD", h, w)
    c = g.mix(soft_step(g, a, .50, .80), col, (.46, .40, .31)); c = g.mix(g.m("MULTIPLY", soft_step(g, b, .55, .8), .30), c, (.17, .155, .13)); g.out(g.shader("ShaderNodeBsdfPrincipled", Base_Color=c, Metallic=.96, Roughness=g.m("ADD", .10, g.m("MULTIPLY", soft_step(g, a, .35, .8), .22)), Normal=bump(g, h, 1.))); return m

def wrap(name, col=(.255, .245, .215)):
    """woven tape wound round a pipe, sun-bleached and dirty. The pipe runs along x"""
    m, g = material(name); p = g.coord(); x, y, z = g.sep(p); a, _ = g.noise(p, 2.4, 6, .62); b, _ = g.noise(p, 40., 5, .65); run = g.m("ADD", g.m("MULTIPLY", g.m("ADD", x, g.m("MULTIPLY", g.noise(g.xyz(x, 0, 0), .9, 2, .5)[0], .35)), 8.5), g.m("MULTIPLY", g.m("ARCTAN2", g.m("SUBTRACT", z, 3.06), g.m("ADD", y, .92)), .159)); turn = g.m("FRACT", run); own = g.add("ShaderNodeTexWhiteNoise", noise_dimensions="1D"); g.put(own.inputs["W"], g.m("FLOOR", run)); own = own.outputs["Value"]; lap = soft_step(g, turn, .0, .07); d = soft_step(g, g.m("ADD", a, g.m("MULTIPLY", b, .3)), .48, .85); lum = g.m("ADD", .74, g.m("MULTIPLY", own, .48)); c = g.mix(1., col, g.xyz(lum, lum, lum), "MULTIPLY"); c = g.mix(g.m("GREATER_THAN", own, .94), c, (.36, .36, .345)); c = g.mix(g.m("MULTIPLY", d, .75), c, (.085, .075, .06)); c = g.mix(g.m("MULTIPLY", g.m("SUBTRACT", 1., soft_step(g, turn, .02, .16)), .55), c, (.05, .045, .038))
    g.out(g.shader("ShaderNodeBsdfPrincipled", Base_Color=c, Roughness=.86, Normal=bump(g, g.m("ADD", g.m("MULTIPLY", lap, .006), g.m("MULTIPLY", b, .0014)), 1.))); return m

def cloth(name, col):
    """old woven cloth, bleached by the sun, light shines through a little"""
    m, g = material(name); p = g.coord(); a, _ = g.noise(p, 22., 5, .6); u, v, _ = g.sep(g.attr("loc", "Vector")); L, W, _ = g.sep(g.attr("wh", "Vector")); warp = g.m("SINE", g.m("MULTIPLY", v, 2 * math.pi / .0016)); weft = g.m("SINE", g.m("MULTIPLY", u, 2 * math.pi / .0016)); weave = g.m("ADD", .5, g.m("MULTIPLY", g.m("MULTIPLY", warp, weft), .5)); slub, _ = g.noise(g.xyz(g.m("MULTIPLY", u, 9.), g.m("MULTIPLY", v, 700.), 0), 1., 3, .6)
    c = g.mix(soft_step(g, a, .44, .72), col, tuple(.40 * k + .13 for k in col)); lum = g.m("ADD", .55, g.m("ADD", g.m("MULTIPLY", weave, .35), g.m("MULTIPLY", slub, .45))); c = g.mix(1., c, g.xyz(lum, lum, lum), "MULTIPLY"); s = g.add("ShaderNodeMixShader"); s.inputs[0].default_value = .30; g.l.new(g.shader("ShaderNodeBsdfDiffuse", Color=c, Roughness=.9, Normal=bump(g, weave, .00025)), s.inputs[1]); g.l.new(g.shader("ShaderNodeBsdfTranslucent", Color=c), s.inputs[2])
    end = g.m("SUBTRACT", L, u); th, _ = g.noise(g.xyz(g.m("MULTIPLY", v, 520.), g.m("MULTIPLY", u, 14.), 1.), 1., 2, .5); gone = g.m("MULTIPLY", g.m("GREATER_THAN", g.m("MULTIPLY", th, .055), end), g.m("GREATER_THAN", L, .1)); o = g.add("ShaderNodeMixShader"); g.put(o.inputs[0], gone); g.l.new(s.outputs[0], o.inputs[1]); g.l.new(g.shader("ShaderNodeBsdfTransparent"), o.inputs[2]); g.out(o.outputs[0]); return m      # frayed end: single threads stand out

def blackglass(name):
    m, g = material(name); p = g.coord(); a, _ = g.noise(p, 3., 6, .65); b, _ = g.noise(p, 160., 3, .7); f = g.m("ADD", g.m("MULTIPLY", soft_step(g, a, .45, .85), .035), g.m("MULTIPLY", soft_step(g, b, .68, .75), .10)); g.out(g.shader("ShaderNodeBsdfPrincipled", Base_Color=g.mix(f, (.003, .003, .0035), (.35, .34, .32)), Roughness=g.m("ADD", .02, g.m("MULTIPLY", a, .05)), Specular_IOR_Level=.42)); return m

def dimglass(name, col, strength):
    """a room behind it where one weak lamp is on: soft light and dark shapes, no detail"""
    m, g = material(name); p = g.coord(); a, _ = g.noise(p, 1.9, 2, .4); b, _ = g.noise(p, 4.5, 3, .5); l = g.m("MULTIPLY", g.m("ADD", soft_step(g, a, .36, .66), g.m("MULTIPLY", soft_step(g, b, .5, .7), .35)), strength); e = g.add("ShaderNodeEmission"); e.inputs[0].default_value = (*col, 1); g.put(e.inputs[1], l); m.cycles.emission_sampling = "NONE"
    s = g.add("ShaderNodeAddShader"); g.l.new(e.outputs[0], s.inputs[0]); g.l.new(g.shader("ShaderNodeBsdfPrincipled", Base_Color=(.003, .003, .0035), Roughness=.03, Specular_IOR_Level=.22), s.inputs[1]); g.out(s.outputs[0]); return m

def shade(name):
    """a window that somebody has covered from inside with crinkled foil"""
    m, g = material(name); p = g.coord(); a, _ = g.noise(p, 3.5, 5, .6); v = g.add("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE"); g.put(v.inputs["Vector"], g.v("ADD", p, g.v("SCALE", g.noise(p, 6., 3)[1], scale=.16))); v.inputs["Scale"].default_value = 8.5
    g.out(g.shader("ShaderNodeBsdfPrincipled", Base_Color=g.mix(soft_step(g, a, .4, .7), (.42, .40, .35), (.20, .175, .14)), Metallic=.85, Roughness=.34, Coat_Weight=.6, Coat_Roughness=.03, Normal=bump(g, g.m("ADD", g.m("MULTIPLY", v.outputs[0], .05), g.m("MULTIPLY", a, .05)), 1.), Coat_Normal=g.add("ShaderNodeNewGeometry").outputs["Normal"])); return m
