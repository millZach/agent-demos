"""Materials of the cabin. Object coordinates are the room's own metres, so patterns run on from part to part. Point numbers used: edge (rubbed roundings), seam (sewn lines), id (0..1 per part), wear, dirt."""
import bpy, math
from kit import G, material

MADE = {}
def once(f):
    def w(name, *a, **k):
        if name not in MADE: MADE[name] = f(name, *a, **k)
        return MADE[name]
    return w


def principled(g, **kw):
    x = g.add("ShaderNodeBsdfPrincipled")
    for k, v in kw.items(): k = k.replace("_", " "); g.put(x.inputs[k], (*v, 1) if isinstance(v, tuple) and len(v) == 3 and x.inputs[k].type == "RGBA" else v)
    return x


def bump(g, h, dist=.001, strength=1., normal=None):
    x = g.add("ShaderNodeBump"); g.put(x.inputs["Height"], h); x.inputs["Distance"].default_value = dist; x.inputs["Strength"].default_value = strength
    if normal is not None: g.put(x.inputs["Normal"], normal)
    return x.outputs[0]


def grime(g, p, big=2.3, fine=17.):
    """0 clean .. 1 dirty: large stains, small smudges"""
    a, _ = g.noise(p, big, 6, .62, .4); b, _ = g.noise(p, fine, 5, .6, .8); return g.ramp(g.m("ADD", g.m("MULTIPLY", a, .65), g.m("MULTIPLY", b, .35)), [(.40, 0.), (.68, 1.)])


def cavity(g, dist=.038, lo=.10, hi=.62):
    """0 on open walls .. 1 in corners and gaps"""
    a = g.add("ShaderNodeAmbientOcclusion", samples=6); a.inputs["Distance"].default_value = dist; return g.ramp(g.m("SUBTRACT", 1., a.outputs["AO"]), [(lo, 0.), (hi, 1.)])


def scratch(g, p, scale, eps, seed, lo=.70, hi=.75, patch=.56):
    """long thin scratches, a few together, on any wall: a noise that changes fast in one direction only"""
    r = g.add("ShaderNodeVectorRotate", rotation_type="EULER_XYZ"); g.put(r.inputs["Vector"], p); r.inputs["Rotation"].default_value = seed; x, y, z = g.sep(r.outputs[0]); x = g.m("ADD", x, g.m("MULTIPLY", g.noise(p, 2.2, 1)[0], .10)); a, _ = g.noise(g.xyz(x, g.m("MULTIPLY", y, eps), g.m("MULTIPLY", z, eps)), scale, 1, .4); b, _ = g.noise(g.v("ADD", p, (seed[0] * 9, seed[1] * 7, 0)), 3.6, 3, .6); return g.m("MULTIPLY", g.ramp(a, [(lo, 0.), (hi, 1.)]), g.ramp(b, [(patch, 0.), (patch + .10, 1.)]))


def lines(g, p, scale, stretch, seed, lo=.70, hi=.76):
    """thin scratches: a very long noise in a turned direction"""
    r = g.add("ShaderNodeVectorRotate", rotation_type="EULER_XYZ"); g.put(r.inputs["Vector"], p); r.inputs["Rotation"].default_value = seed; q = g.v("MULTIPLY", r.outputs[0], (stretch, 1, 1)); a, _ = g.noise(q, scale, 3, .5); b, _ = g.noise(p, 5.5, 2); return g.m("MULTIPLY", g.ramp(a, [(lo, 0.), (hi, 1.)]), g.ramp(b, [(.45, 0.), (.6, 1.)]))


@once
def paint(name, col, under=(.33, .33, .32), fade=.22, chips=.5, rough=.42, primer=(.36, .20, .13), old=None, bands=None, touched=None):
    """painted sheet metal: faded, rubbed bare at the edges, scratched, touched"""
    m, g = material(name); p = g.coord(); i = g.attr("id"); q = g.v("ADD", p, g.xyz(g.m("MULTIPLY", i, 37.), g.m("MULTIPLY", i, 11.), 0)); d = grime(g, q); e = g.attr("edge"); w = g.attr("wear"); n, _ = g.noise(q, 38., 7, .68); n2, _ = g.noise(q, 6., 4, .6)
    c = g.mix(g.m("MULTIPLY", g.ramp(g.noise(q, 1.7, 4, .6)[0], [(.35, 0.), (.7, 1.)]), fade), col, tuple(min(1, x * 1.32 + .05) for x in col)); hsv = g.add("ShaderNodeHueSaturation"); g.put(hsv.inputs["Color"], c); g.put(hsv.inputs["Value"], g.m("MULTIPLY_ADD", i, .22, .89)); c = hsv.outputs[0]
    if bands:                                                    # old painted stripes along the room: (from z, to z, colour)
        zz = g.m("ADD", g.sep(p)[2], g.m("MULTIPLY", g.m("SUBTRACT", g.noise(q, 14., 3)[0], .5), .002))
        for z0, z1, bc, *op in bands: op = op or (.85, .15); k_ = g.m("MULTIPLY", g.m("MULTIPLY", g.m("GREATER_THAN", zz, z0), g.m("LESS_THAN", zz, z1)), g.ramp(g.m("ADD", n2, g.m("MULTIPLY", n, .35)), [(.52, op[0]), (.80, op[1])])); c = g.mix(k_, c, bc)
    if old: c = g.mix(g.ramp(g.m("ADD", n2, g.m("MULTIPLY", n, .25)), [(.775, 0.), (.79, 1.)]), c, old)
    c = g.mix(g.m("MULTIPLY", d, .42), c, tuple(x * .42 for x in col))
    sm = None
    if touched:                                                  # where hands go: (x, y, z, radius)
        for x_, y_, z_, r_ in touched: t_ = g.m("MULTIPLY", g.ramp(g.m("DIVIDE", g.v("DISTANCE", p, (x_, y_, z_)), r_), [(0, 1.), (.45, .6), (1, 0.)], "EASE"), g.ramp(g.noise(p, 26., 5, .65, .6)[0], [(.36, .1), (.62, 1.)])); sm = t_ if sm is None else g.m("MAXIMUM", sm, t_)
        c = g.mix(g.m("MULTIPLY", sm, .55), c, tuple(x * .33 + .012 for x in col))
    s = g.m("ADD", g.m("ADD", scratch(g, q, 150., .020, (.3, .9, .5)), scratch(g, q, 190., .030, (.2, -.6, 2.0))), scratch(g, q, 120., .012, (1.2, .35, -.8)), clamp=True)
    c = g.mix(g.m("MULTIPLY", scratch(g, q, 60., .05, (.5, 1.2, 1.1), .66, .80, .54), .40), c, tuple(x * .32 + .008 for x in col))             # dark rubbed streaks
    occ = cavity(g); du = g.m("MULTIPLY", occ, g.m("MULTIPLY_ADD", n, .95, .30), clamp=True); c = g.mix(g.m("MULTIPLY", du, .66), c, (.052, .043, .034))             # dirt that nobody reaches: along edges, round screws, under tape
    k = g.m("ADD", g.m("MULTIPLY", e, chips), g.m("MULTIPLY", w, .9)); bare = g.ramp(g.m("ADD", k, g.m("MULTIPLY", g.m("SUBTRACT", n, .5), 1.5)), [(.53, 0.), (.57, 1.)]); prim = g.ramp(g.m("ADD", k, g.m("MULTIPLY", g.m("SUBTRACT", n, .5), 1.5)), [(.43, 0.), (.47, 1.)]); c = g.mix(prim, c, primer); c = g.mix(bare, c, under); c = g.mix(g.m("MULTIPLY", s, .60), c, tuple(min(1, x * 1.55 + .10) for x in col))
    ro = g.m("ADD", g.m("ADD", g.m("MULTIPLY_ADD", d, .25, rough), g.m("MULTIPLY", du, .2)), g.m("MULTIPLY", g.m("SUBTRACT", g.noise(q, 60., 3)[0], .5), .16)); ro = g.mix(bare, g.xyz(ro, ro, ro), (.34, .34, .34)); peel, _ = g.noise(q, 420., 2); h = g.m("ADD", g.m("MULTIPLY", peel, .05), g.m("ADD", g.m("MULTIPLY", prim, -.5), g.m("MULTIPLY", s, -.25)))
    b = principled(g, Base_Color=c, Roughness=g.sep(ro)[0], Metallic=g.m("MULTIPLY", bare, .9), Normal=bump(g, h, .0006, .6, bump(g, g.noise(q, 3.1, 3, .45)[0], .012, .35))); g.out(b.outputs[0]); return m


@once
def metal(name, col=(.46, .45, .43), rough=.34, dirt=.5, brush=0.):
    m, g = material(name); p = g.coord(); d = grime(g, p, 4., 40.); s = g.m("ADD", lines(g, p, 150., .01, (.4, 1.2, .2)), lines(g, p, 150., .01, (2., .3, 1.)), clamp=True); n, _ = g.noise(p, 90., 4); c = g.mix(g.m("MULTIPLY", d, dirt), col, tuple(x * .35 for x in col))
    b = principled(g, Base_Color=c, Metallic=.95, Roughness=g.m("ADD", g.m("MULTIPLY_ADD", d, .28, rough), g.m("MULTIPLY", g.m("SUBTRACT", n, .5), .2)), Normal=bump(g, g.m("ADD", g.m("MULTIPLY", s, -.4), g.m("MULTIPLY", n, .1)), .0004, .5)); g.out(b.outputs[0]); return m


@once
def cloth(name, col, col2=None, weave=1150., sheen=.35, dirt=.4, seamcol=None, thick=.0, rough=.92, back=None, fuzz=0., stripes=None, pucker=0., crumple=0., stitch=None):
    """woven stuff. seam = 1 on sewn lines: darker, with stitches"""
    m, g = material(name); u = g.add("ShaderNodeUVMap", uv_map="uv").outputs[0]; p = g.coord(); d = grime(g, p, 3.1, 22.); e = g.attr("seam"); i = g.attr("id"); x, y, _ = g.sep(u); wx = g.m("SINE", g.m("MULTIPLY", x, weave)); wy = g.m("SINE", g.m("MULTIPLY", y, weave)); w = g.m("MAXIMUM", g.m("MULTIPLY", wx, g.m("SIGN", wy)), g.m("MULTIPLY", wy, -.8)); slub, _ = g.noise(g.v("MULTIPLY", u, (90, 9, 1)), 6., 4, .6)
    c = g.mix(g.ramp(g.noise(p, 2.1, 5, .6)[0], [(.3, 0.), (.7, 1.)]), col, col2 or tuple(min(1, a * 1.22 + .02) for a in col)); hsv = g.add("ShaderNodeHueSaturation"); g.put(hsv.inputs["Color"], c); g.put(hsv.inputs["Value"], g.m("MULTIPLY_ADD", i, .24, .88)); c = g.mix(g.m("MULTIPLY", d, dirt), hsv.outputs[0], tuple(a * .40 + .01 for a in col)); c = g.mix(.25, c, g.ramp(slub, [(.3, .35), (.7, .65)]), "SOFT_LIGHT"); c = g.mix(g.m("MULTIPLY", e, .55), c, seamcol or tuple(a * .32 for a in col))
    if stripes: per, sw, sc = stripes; fr = g.m("FRACT", g.m("DIVIDE", y, per)); c = g.mix(g.m("MULTIPLY", g.m("LESS_THAN", fr, sw), .8), c, sc); c = g.mix(g.m("MULTIPLY", g.m("LESS_THAN", g.m("ABSOLUTE", g.m("SUBTRACT", fr, sw + .10)), .022), .7), c, sc)
    if back: c = g.mix(g.add("ShaderNodeNewGeometry").outputs["Backfacing"], c, back)
    if stitch:                                                   # thread along the sewn line, every 4 mm
        on_ = g.m("MULTIPLY", g.m("GREATER_THAN", g.attr("near"), .90), g.m("LESS_THAN", g.m("FRACT", g.m("DIVIDE", y, .0046)), .62)); c = g.mix(g.m("MULTIPLY", on_, .75), c, stitch)
    big = None
    if pucker:                                                   # gathers that run away from the seams
        q = g.xyz(g.m("MULTIPLY", x, 11.), g.m("MULTIPLY", y, 78.), 0.); a, _ = g.noise(q, 1., 3, .55, .3); b, _ = g.noise(g.xyz(g.m("MULTIPLY", x, 7.), g.m("MULTIPLY", y, 34.), 5.), 1., 2, .5); big = g.m("MULTIPLY", g.m("ADD", g.m("MULTIPLY", a, .6), b), g.m("MULTIPLY", g.attr("near"), pucker))
    if crumple:
        a, _ = g.noise(p, 15., 2, .5, .4); b, _ = g.noise(p, 38., 2, .5, .3); r = lambda v: g.m("SUBTRACT", 1., g.m("MULTIPLY", g.m("ABSOLUTE", g.m("SUBTRACT", v, .5)), 5.), clamp=True); k = g.m("MULTIPLY", g.m("ADD", g.m("MULTIPLY", g.m("POWER", r(a), 2.), .8), g.m("MULTIPLY", g.m("POWER", r(b), 2.), .2)), crumple); big = k if big is None else g.m("ADD", big, k)
    f, _ = g.noise(p, 700., 3, .7); h = g.m("ADD", g.m("MULTIPLY", w, .5), g.m("ADD", g.m("MULTIPLY", slub, .5), g.m("MULTIPLY", f, fuzz))); b = principled(g, Base_Color=c, Roughness=rough, Sheen_Weight=sheen, Sheen_Roughness=.45, Sheen_Tint=tuple(min(1, a * .6 + .4) for a in col), Normal=bump(g, h, .0005 + .002 * fuzz, .7, None if big is None else bump(g, big, .006, .9)), Specular_IOR_Level=.25)
    if thick:
        t = g.shader("ShaderNodeBsdfTranslucent", Color=c); x = g.add("ShaderNodeMixShader"); x.inputs[0].default_value = thick; g.l.new(b.outputs[0], x.inputs[1]); g.l.new(t, x.inputs[2]); g.out(x.outputs[0])
    else: g.out(b.outputs[0])
    return m


@once
def knit(name, stripes, st=.0068, rows=.0052):
    """knitted wool from its uv in metres: real V stitches as height. stripes: (position in metres, colour)"""
    m, g = material(name); u = g.add("ShaderNodeUVMap", uv_map="uv").outputs[0]; y, x, _ = g.sep(u); p = g.coord(); wob, _ = g.noise(g.v("SCALE", u, scale=1.), 30., 3); x = g.m("ADD", x, g.m("MULTIPLY", g.m("SUBTRACT", wob, .5), .004)); fx = g.m("FRACT", g.m("DIVIDE", x, st)); a = g.m("ABSOLUTE", g.m("SUBTRACT", fx, .5)); v = g.m("ADD", g.m("DIVIDE", y, rows), g.m("MULTIPLY", a, 1.5)); fy = g.m("FRACT", v); r = g.m("SQRT", g.m("MAXIMUM", g.m("SUBTRACT", 1., g.m("POWER", g.m("MULTIPLY", g.m("SUBTRACT", fy, .5), 2.), 2.)), 0.)); q = g.m("SQRT", g.m("MAXIMUM", g.m("SUBTRACT", 1., g.m("POWER", g.m("MULTIPLY", g.m("SUBTRACT", a, .25), 4.), 2.)), 0.)); h = g.m("MULTIPLY", g.m("POWER", r, .7), q); fib, _ = g.noise(p, 900., 4, .7)
    stops = []; T = stripes[-1][0]
    for (p0, c) in stripes: stops.append((min(1, p0 / T), c))
    c = g.ramp(g.m("DIVIDE", g.m("MULTIPLY", g.m("FLOOR", g.m("DIVIDE", y, rows)), rows), T), stops[:30], "CONSTANT"); c = g.mix(g.m("MULTIPLY", g.m("SUBTRACT", 1., h), .62), c, (.05, .035, .03)); c = g.mix(.35, c, g.ramp(g.noise(p, 9., 5)[0], [(.3, .32), (.7, .66)]), "SOFT_LIGHT")
    b = principled(g, Base_Color=c, Roughness=1., Sheen_Weight=.12, Sheen_Roughness=.9, Specular_IOR_Level=.03, Normal=bump(g, g.m("ADD", h, g.m("MULTIPLY", fib, .25)), .0018, .7)); t = g.shader("ShaderNodeBsdfTranslucent", Color=c); x = g.add("ShaderNodeMixShader"); x.inputs[0].default_value = .12; g.l.new(b.outputs[0], x.inputs[1]); g.l.new(t, x.inputs[2]); g.out(x.outputs[0]); return m


@once
def plastic(name, col, rough=.38, dirt=.35, clear=0.):
    m, g = material(name); p = g.coord(); d = grime(g, p, 6., 45.); s = lines(g, p, 170., .012, (.7, .3, 1.4)); e = g.attr("edge"); c = g.mix(g.m("MULTIPLY", d, dirt), col, tuple(x * .5 + .01 for x in col)); c = g.mix(g.m("MULTIPLY", e, .18), c, tuple(min(1, x * 1.4 + .06) for x in col))
    b = principled(g, Base_Color=c, Roughness=g.m("MULTIPLY_ADD", d, .3, rough), Transmission_Weight=clear, Normal=bump(g, g.m("ADD", g.m("MULTIPLY", s, -.5), g.m("MULTIPLY", g.noise(p, 300., 2)[0], .12)), .0004, .5)); g.out(b.outputs[0]); return m


@once
def wood(name, light=(.44, .25, .13), dark=(.20, .095, .045), axis=1, rough=.42):
    """varnished board, grain along x (0), y (1) or z (2)"""
    m, g = material(name); p = g.coord(); st = [9., 9., 9.]; st[axis] = .55; i = g.attr("id"); q = g.v("ADD", g.v("MULTIPLY", p, tuple(st)), g.xyz(g.m("MULTIPLY", i, 7.3), g.m("MULTIPLY", i, 3.1), g.m("MULTIPLY", i, 5.))); w, wc = g.noise(q, .9, 4, .5); q2 = g.v("ADD", q, g.v("SCALE", wc, scale=1.1)); ring = g.m("FRACT", g.m("MULTIPLY", g.noise(q2, .8, 2, .4)[0], 11.)); st2 = [70., 70., 70.]; st2[axis] = 2.5; por, _ = g.noise(g.v("MULTIPLY", p, tuple(st2)), 5., 4, .65); c = g.mix(g.ramp(ring, [(0, 0.), (.55, .55), (.93, 1.), (1, .1)]), light, dark); c = g.mix(.45, c, g.ramp(por, [(.35, .12), (.55, .6)]), "SOFT_LIGHT"); d = grime(g, p, 5., 30.); e = g.attr("edge"); c = g.mix(g.m("MULTIPLY", d, .35), c, tuple(x * .5 for x in dark)); worn = g.ramp(g.m("ADD", e, g.m("MULTIPLY", g.m("SUBTRACT", g.noise(p, 30., 5)[0], .5), 1.2)), [(.55, 0.), (.75, 1.)]); c = g.mix(g.m("MULTIPLY", worn, .6), c, tuple(min(1, x * 1.35 + .06) for x in light))
    b = principled(g, Base_Color=c, Roughness=g.m("ADD", g.m("MULTIPLY_ADD", d, .2, rough), g.m("MULTIPLY", worn, .25)), Coat_Weight=.25, Coat_Roughness=.25, Normal=bump(g, por, .0004, .4)); g.out(b.outputs[0]); return m


@once
def paper(name, image=None, col=(.78, .74, .66)):
    """paper lets light through. uv 0..1"""
    m, g = material(name); u = g.add("ShaderNodeUVMap", uv_map="uv").outputs[0]; p = g.coord(); n, _ = g.noise(p, 500., 4, .7); big, _ = g.noise(p, 9., 4)
    if image is not None: t = g.add("ShaderNodeTexImage"); t.image = image; g.put(t.inputs[0], u); c = t.outputs[0]
    else: c = g.mix(g.ramp(big, [(.3, 0.), (.7, .5)]), col, tuple(x * .82 for x in col))
    b = principled(g, Base_Color=c, Roughness=.86, Specular_IOR_Level=.2, Normal=bump(g, g.m("ADD", g.m("MULTIPLY", n, .3), big), .0012, .35)); t = g.shader("ShaderNodeBsdfTranslucent", Color=c); x = g.add("ShaderNodeMixShader"); x.inputs[0].default_value = .28; g.l.new(b.outputs[0], x.inputs[1]); g.l.new(t, x.inputs[2]); g.out(x.outputs[0]); return m


@once
def tape(name, col=(.62, .58, .48), clear=.45):
    m, g = material(name); p = g.coord(); n, _ = g.noise(p, 60., 5); b = principled(g, Base_Color=g.mix(g.ramp(n, [(.4, 0.), (.65, .5)]), col, tuple(x * .6 for x in col)), Roughness=.32, Normal=bump(g, g.noise(p, 130., 3)[0], .0006, .5)); t = g.shader("ShaderNodeBsdfTransparent"); x = g.add("ShaderNodeMixShader"); x.inputs[0].default_value = clear; g.l.new(b.outputs[0], x.inputs[1]); g.l.new(t, x.inputs[2]); g.out(x.outputs[0]); return m


@once
def leaf(name, col=(.075, .155, .045), col2=(.16, .24, .06)):
    """uv: x across (0..1, midrib at .5), y along"""
    m, g = material(name); u = g.add("ShaderNodeUVMap", uv_map="uv").outputs[0]; x, y, _ = g.sep(u); a = g.m("ABSOLUTE", g.m("SUBTRACT", x, .5)); rib = g.ramp(a, [(0, 1.), (.018, .8), (.05, 0.)]); v = g.m("FRACT", g.m("MULTIPLY", g.m("SUBTRACT", y, g.m("MULTIPLY", a, .55)), 9.)); vein = g.ramp(g.m("ABSOLUTE", g.m("SUBTRACT", v, .5)), [(0, .75), (.07, 0.)]); vv = g.m("MAXIMUM", rib, g.m("MULTIPLY", vein, .55)); p = g.coord(); i = g.attr("id"); n, _ = g.noise(p, 26., 5); c = g.mix(g.ramp(g.m("ADD", g.m("MULTIPLY", n, .5), g.m("MULTIPLY", i, .5)), [(.3, 0.), (.75, 1.)]), col, col2); c = g.mix(g.m("MULTIPLY", vv, .6), c, tuple(min(1, k * 1.6 + .05) for k in col2)); br = g.ramp(g.m("ADD", g.m("MULTIPLY", a, 1.2), g.m("ADD", g.m("MULTIPLY", n, .45), g.m("MULTIPLY", i, .28))), [(.98, 0.), (1.04, 1.)]); c = g.mix(br, c, (.22, .12, .05))
    b = principled(g, Base_Color=c, Roughness=.36, Specular_IOR_Level=.5, Normal=bump(g, g.m("ADD", g.m("MULTIPLY", vv, -.6), g.m("MULTIPLY", n, .3)), .0012, .7)); t = g.shader("ShaderNodeBsdfTranslucent", Color=g.mix(.5, c, (.125, .165, .075))); s = g.add("ShaderNodeMixShader"); s.inputs[0].default_value = .34; g.l.new(b.outputs[0], s.inputs[1]); g.l.new(t, s.inputs[2]); g.out(s.outputs[0]); return m


@once
def glow(name, col, seen, other=0.):
    """a hot thing: `seen` = how bright the lens sees it, `other` = what it gives to everything else (its light comes from the lamp object)"""
    m, g = material(name); l = g.add("ShaderNodeLightPath"); e = g.add("ShaderNodeEmission"); e.inputs[0].default_value = (*col, 1); g.put(e.inputs[1], g.m("ADD", g.m("MULTIPLY", l.outputs["Is Camera Ray"], seen - other), other)); g.out(e.outputs[0]); return m


@once
def shade(name, col, warm, seen):
    """the white inside of the lamp: real for all light, but the lens sees only a warm disc, brighter in the middle (point number `mid`)"""
    m, g = material(name); l = g.add("ShaderNodeLightPath"); e = g.add("ShaderNodeEmission"); e.inputs[0].default_value = (*warm, 1); g.put(e.inputs[1], g.m("MULTIPLY", g.m("ADD", .30, g.m("MULTIPLY", g.attr("mid"), .70)), seen)); x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], l.outputs["Is Camera Ray"]); g.l.new(principled(g, Base_Color=col, Roughness=.4).outputs[0], x.inputs[1]); g.l.new(e.outputs[0], x.inputs[2]); g.out(x.outputs[0]); return m


@once
def flat(name, col, rough=.8):
    m, g = material(name); g.out(principled(g, Base_Color=col, Roughness=rough).outputs[0]); return m
