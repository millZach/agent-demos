"""Materials of the hands, the cup, the brew, the sleeve and the thread. All procedural, driven by data painted on the points (see sculpt.py).
Skin, sleeve and wood end in one Principled BSDF named "Principled BSDF", so that `air` can lay its pattern on top."""
import os
import bpy


class G:
    """Short hand for wiring nodes."""

    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.n = 0

    def node(s, kind, inputs=None, name=None, **props):
        n = s.t.nodes.new(kind); n.location = (-1800 + 190 * (s.n % 9), 700 - 260 * (s.n // 9)); s.n += 1
        for k, v in props.items():
            setattr(n, k, v)
        for k, v in (inputs or {}).items():
            s.put(n.inputs[k], v)
        if name:
            n.name = n.label = name
        return n

    def put(s, i, v):
        if isinstance(v, bpy.types.NodeSocket):
            s.t.links.new(v, i)
        elif v is not None:
            if hasattr(i.default_value, "__len__"):
                v = tuple(v) if hasattr(v, "__len__") else (v,) * len(i.default_value); v = v + (1,) * (len(i.default_value) - len(v))
            i.default_value = v

    def attr(s, name):
        return s.node("ShaderNodeAttribute", attribute_name=name).outputs["Vector"]

    def split(s, v):
        return s.node("ShaderNodeSeparateXYZ", {0: v}).outputs[:]

    def join(s, *v):
        return s.node("ShaderNodeCombineXYZ", dict(enumerate(v))).outputs[0]

    def f(s, op, a, b=None, c=None, clamp=False):
        n = s.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                s.put(n.inputs[i], v)
        return n.outputs[0]

    def mul(s, *a):
        r = a[0]
        for b in a[1:]:
            r = s.f("MULTIPLY", r, b)
        return r

    def add(s, *a):
        r = a[0]
        for b in a[1:]:
            r = s.f("ADD", r, b)
        return r

    def sub(s, a, b):
        return s.f("SUBTRACT", a, b)

    def v(s, op, a, b=None, scale=None):
        n = s.node("ShaderNodeVectorMath", operation=op); s.put(n.inputs[0], a)
        if b is not None:
            s.put(n.inputs[1], b)
        if scale is not None:
            s.put(n.inputs["Scale"], scale)
        return n.outputs["Value"] if op in ("LENGTH", "DOT_PRODUCT", "DISTANCE") else n.outputs[0]

    def gauss(s, x, w):
        q = s.f("DIVIDE", x, w); return s.f("EXPONENT", s.f("MULTIPLY", s.f("MULTIPLY", q, q), -.5))

    def ramp(s, x, a, b, lo=0.0, hi=1.0, smooth=True):
        return s.node("ShaderNodeMapRange", {0: x, 1: a, 2: b, 3: lo, 4: hi}, interpolation_type="SMOOTHSTEP" if smooth else "LINEAR").outputs[0]

    def noise(s, vec, scale, detail=2.0, rough=.5, w=None, dist=0.0):
        n = s.node("ShaderNodeTexNoise", {"Vector": vec, "Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": dist}, noise_dimensions="4D" if w is not None else "3D")
        if w is not None:
            s.put(n.inputs["W"], w)
        return n.outputs[0]

    def cells(s, vec, scale, feature="F1", rand=1.0):
        return s.node("ShaderNodeTexVoronoi", {"Vector": vec, "Scale": scale, "Randomness": rand}, feature=feature).outputs[0]

    def mix(s, k, a, b, mode="MIX"):
        n = s.node("ShaderNodeMix", data_type="RGBA", blend_type=mode, clamp_factor=True); s.put(n.inputs[0], k); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return n.outputs[2]

    def value(s, name, v=0.0):
        n = s.node("ShaderNodeValue", name=name); n.outputs[0].default_value = v; return n.outputs[0]

    def bump(s, h, normal=None, strength=1.0):
        """h in metres."""
        n = s.node("ShaderNodeBump", {"Height": h, "Distance": 1.0, "Strength": strength}); n.inputs["Filter Width"].default_value = .1
        if normal is not None:
            s.put(n.inputs["Normal"], normal)
        return n.outputs[0]

    def done(s, shader):
        o = s.node("ShaderNodeOutputMaterial"); s.t.links.new(shader, o.inputs[0]); return s.m

    def principled(s, **k):
        n = s.node("ShaderNodeBsdfPrincipled", {a.replace("_", " "): b for a, b in k.items()}, name="Principled BSDF"); return n


TONE = {
    "woman": dict(back=(.455, .262, .172), palm=(.560, .325, .232), flush=(.545, .205, .140), vein=(.300, .232, .190), spot=(.230, .105, .055), rough=.42, dirt=.0, hair=.4, spots=.16, soft=.62, oil=.08, deep=.00115),          # a pale-olive woman of thirty in winter
   # back of the hand, palm, flushed, vein, freckle
    "us": dict(back=(.420, .228, .138), palm=(.590, .325, .225), flush=(.560, .180, .115), vein=(.215, .180, .165), spot=(.20, .080, .038), rough=.41, dirt=.34, hair=.7, spots=.30),
    "him": dict(back=(.410, .208, .130), palm=(.560, .300, .200), flush=(.500, .190, .122), vein=(.270, .185, .145), spot=(.205, .088, .044), rough=.50, dirt=.60, hair=1.0, spots=.62)}


TONE["woman_fine"] = dict(TONE["woman"], soft=.95, top=.30, fine=1.0)      # the same hands for the final at 2560x1440: a share of the light from the very surface, small relief and gloss uneven


def skin(name, tone):
    k = TONE[tone]; g = G(name); p = g.attr("rest"); dor, red, tint = g.split(g.attr("m1"))[:3]; vein, deep, flow = g.split(g.attr("m2"))[:3]; cr, crd, pamp = g.split(g.attr("m3"))[:3]; pph, wph, wamp = g.split(g.attr("m4"))[:3]
    mm = g.v("SCALE", p, scale=1000.0)
    big = g.noise(mm, .055, 3); mid = g.noise(mm, .22, 3); fine = g.noise(mm, 1.4, 2); wobb = g.noise(mm, .6, 2)
    # colour: palm to back, blood under it, sun on top
    c = g.mix(dor, k["palm"], k["back"]); c = g.mix(g.ramp(big, .42, .66, 0, .38), c, k["flush"]); c = g.mix(g.ramp(mid, .30, .72, .24, 0), c, (.70, .42, .28))
    c = g.mix(g.mul(g.ramp(g.noise(g.v("ADD", mm, (31, 7, 3)), .035, 2), .46, .64), .42), c, tuple(a * b for a, b in zip(k["back"], (.98, 1.12, .98))))                                    # olive patches between the red ones
    c = g.mix(g.f("MULTIPLY", red, .80, clamp=True), c, k["flush"]); c = g.mix(g.f("MULTIPLY", red, -.60, clamp=True), c, tuple(min(1, a * b) for a, b in zip(k["palm"], (1.08, 1.25, 1.30))))           # below 0: skin stretched pale over a knuckle
    c = g.mix(g.mul(g.add(g.mul(g.gauss(g.add(vein, g.mul(g.sub(wobb, .5), 1.6)), 1.7), .34), g.mul(g.gauss(vein, 3.6), .12)), g.ramp(big, .36, .60, .25, 1.0), dor), c, k["vein"])          # some stretches lie deeper than others
    sp = g.cells(g.v("ADD", mm, g.v("SCALE", g.join(wobb, fine, mid), scale=2.2)), .30); sz = g.noise(mm, .09, 1); c = g.mix(g.mul(g.ramp(sp, g.mul(sz, .52), g.mul(sz, .22)), dor, k["spots"]), c, k["spot"])
    c = g.mix(g.mul(tint, .40), c, tuple(a * .62 for a in k['flush'])); line = g.mul(g.gauss(cr, .20), crd); c = g.mix(g.f("MULTIPLY", line, .28, clamp=True), c, tuple(a * .46 for a in k['flush']))
    wr = g.f("ABSOLUTE", g.f("SINE", g.mul(wph, 3.14159))); fold = g.mul(g.f("POWER", g.sub(1.0, wr), 5.0), wamp); c = g.mix(g.f("MULTIPLY", fold, .30, clamp=True), c, tuple(a * .50 for a in k['back']))
    dirt = g.mul(g.ramp(g.noise(mm, .35, 4, .62), .50, .74), g.f("ADD", g.mul(tint, .8), g.mul(fold, .7), clamp=True), k["dirt"]); c = g.mix(dirt, c, (.060, .034, .020))
    c = g.mix(g.ramp(fine, .35, .70, .20 * k.get("soft", 1.0), 0), c, (.16, .060, .032), "MULTIPLY")
    # relief: net of tiny furrows, pores, fold lines, ridges of the finger prints
    warp = g.v("ADD", mm, g.v("SCALE", g.join(fine, wobb, mid), scale=.9)); net = g.cells(warp, .92, "DISTANCE_TO_EDGE"); net2 = g.cells(g.v("MULTIPLY", warp, (1.0, .55, 1.0)), 1.9, "DISTANCE_TO_EDGE")
    dn = g.ramp(dor, 0, 1, .28, 1.0); soft = k.get("soft", 1.0); furrow = g.mul(g.add(g.mul(g.ramp(net, 0, .20), .000085 * soft), g.mul(g.ramp(net2, 0, .22), .000040)), dn); pore = g.mul(g.ramp(g.cells(g.v("ADD", mm, (3.3, 1.1, 7.0)), .62), .16, .05), dn)
    c = g.mix(g.mul(g.sub(1.0, g.ramp(net, 0, .16)), dn, .30 * soft), c, tuple(a * .60 for a in k["flush"])); c = g.mix(g.mul(g.sub(1.0, g.ramp(net2, 0, .18)), dn, .16 * soft), c, tuple(a * .62 for a in k["flush"])); c = g.mix(g.mul(pore, .42 * soft), c, tuple(a * .45 for a in k["flush"]))
    ridge = g.mul(g.f("SINE", g.mul(pph, 6.28318)), pamp, g.ramp(mid, .28, .5, .35, 1), .0000125)
    h = g.add(furrow, g.mul(pore, -.00007), ridge, g.mul(line, -.00013), g.mul(fold, -.00016), g.mul(g.noise(mm, 3.2, 2), .000022 * soft), g.mul(mid, .00010))
    if k.get("fine"): two = g.noise(g.v("ADD", mm, (13, 5, 41)), .5, 2); h = g.add(h, g.mul(g.add(g.mul(two, .00006), g.mul(mid, .00005)), k["fine"])); c = g.mix(1.0, c, g.mix(g.ramp(g.add(two, g.mul(g.sub(mid, .5), .5)), .30, .70), (.985, .950, .950), (1.115, 1.210, 1.250)), "MULTIPLY")
    n = g.bump(h, strength=.9)
    rough = g.add(g.mul(g.sub(two, .5), .3) if k.get("fine") else 0., k["rough"], g.mul(g.sub(mid, .5), .26), g.mul(g.sub(fine, .5), .14), g.mul(dor, .05), g.mul(tint, .10)); damp = g.ramp(g.noise(mm, .13, 4, .6), .47, .66)
    # light under the skin, as from a torch behind the hand: it comes through where the flesh is thin (fingertips, webs, edges); the veins are only a little brighter and blurred.
    # Each pulse is a short stretch of light that leaves the wrist on the beat and reaches the fingertips just before the next; dark skin between pulses.
    on, beat = g.value("Vein light", 0), g.value("Beat", 0); ph = g.f("FRACT", g.add(g.sub(beat, g.mul(flow, .92)), .5)); wave = g.add(g.gauss(g.sub(ph, .5), .15), .035)
    thin = g.node("ShaderNodeAttribute", attribute_name="thin").outputs["Fac"]; near = g.f("MINIMUM", g.add(vein, g.mul(g.sub(1.0, dor), 3.0)), g.add(g.add(deep, .6), g.mul(dor, 3.0))); near = g.add(near, g.mul(g.sub(mid, .5), 1.4))
    side = g.f("POWER", g.node("ShaderNodeLayerWeight", {"Blend": .5}).outputs[1], 2.0); flesh = g.mul(g.add(.21, g.mul(g.f("EXPONENT", g.f("DIVIDE", thin, -10.0)), 1.75)), g.add(.75, g.mul(side, .9)))
    shade = g.sub(1.0, g.mul(g.add(g.mul(g.gauss(near, 2.4), .20), g.mul(g.gauss(near, 6.0), .15)), g.ramp(dor, .2, .8, .35, 1)))       # blood lets less light through: soft darker branches in front of the glow
    lit = g.mul(flesh, shade, g.ramp(big, .3, .7, .75, 1.15), g.sub(1.0, g.f("MULTIPLY", g.add(g.mul(line, .5), g.mul(fold, .3), g.mul(g.ramp(fine, .35, .7, .22, 0), 1.0)), 1.0, clamp=True)))
    glow = g.mix(g.ramp(g.mul(lit, wave), .05, .85), (1.0, .085, .022), (1.0, .360, .095)); on = g.mul(on, lit)
    b = g.principled(Base_Color=c, Roughness=rough, Normal=n, IOR=1.42, Subsurface_Weight=1.0 - k.get("top", 0.), Subsurface_Radius=(2.9, 1.05, .52), Subsurface_Scale=k.get("deep", .00105), Subsurface_Anisotropy=.75, Coat_Weight=g.mul(g.add(k.get("oil0", 0.), damp), k.get("oil", .10)), Coat_Roughness=.28, Coat_IOR=k.get("film", 1.36), Coat_Normal=n, Emission_Color=glow, Emission_Strength=g.mul(on, wave), Sheen_Weight=.0)
    b.subsurface_method = "RANDOM_WALK_SKIN"; g.put(b.inputs["Specular IOR Level"], .46); m = g.done(b.outputs[0]); m.cycles.emission_sampling = "NONE"; return m


def nail(name, tone):
    g = G(name); lun, ac, free = g.split(g.attr("m1"))[:3]; p = g.v("SCALE", g.attr("rest"), scale=1000.0); a2 = g.mul(ac, ac); n1 = g.noise(p, .7, 3); streak = g.noise(g.join(g.mul(ac, 9.0), 0, g.v("DOT_PRODUCT", p, (.05, .05, .05))), 1.0, 3)
    kid = tone == "girl"; c = g.mix(g.ramp(n1, .3, .7), (.640, .372, .318) if kid else (.58, .225, .155), (.675, .425, .368) if kid else (.62, .290, .205)); moon = g.mul(g.ramp(g.add(lun, g.mul(a2, .36)), .33, .15), .46); c = g.mix(moon, c, (.74, .56, .47) if kid else (.72, .49, .39)); c = g.mix(g.ramp(lun, .76, .93, 0, .45), c, (.66, .27, .19))
    c = g.mix(g.ramp(free, -.10, .12), c, (.43, .30, .195) if tone == "us" else (.62, .50, .38) if tone == "girl" else (.50, .39, .26)); grime = g.mul(g.gauss(g.sub(free, .02), .24), g.ramp(n1, .30, .62, .25, 1), .85 if tone == "us" else .30 if tone == "girl" else 1.0); c = g.mix(grime, c, (.045, .026, .016))
    c = g.mix(g.f("MULTIPLY", g.add(g.ramp(g.f("ABSOLUTE", ac), .86, 1.0), g.ramp(lun, .02, -.08)), .6, clamp=True), c, (.16, .062, .036)); h = g.add(g.mul(streak, .00007), g.mul(g.noise(p, 1.2, 3), .000035))
    b = g.principled(Base_Color=c, Roughness=g.add(.24, g.mul(g.sub(streak, .5), .22), g.mul(grime, .3)), Normal=g.bump(h, strength=.8), IOR=1.5, Subsurface_Weight=.8, Subsurface_Radius=(2.4, .9, .5), Subsurface_Scale=.0007, Coat_Weight=.10, Coat_Roughness=.15); return g.done(b.outputs[0])


def hair(name):
    g = G(name); b = g.principled(Base_Color=(.030, .014, .008), Roughness=.38, IOR=1.55); return g.done(b.outputs[0])


def linen(name, col=(.600, .500, .365), seam=False, weave=1.0, yarn=1.0, weft=None):
    """Attribute `cloth`: x round the arm, y along it, in metres; z = how worn or creased the place is. yarn: how coarse; weft: colour of the threads across, if it is another one."""
    g = G(name); q = g.v("MULTIPLY", g.attr("cloth"), (1000.0 / yarn, 1000.0 / yarn, 1000.0)); x, y, z = g.split(q)[:3]; e = g.mul(z, .001); warp = g.noise(q, .06, 2); x1 = g.add(x, g.mul(warp, 1.6)); y1 = g.add(y, g.mul(g.noise(q, .05, 2), 1.6))
    sx, sy = g.f("SINE", g.mul(x1, 6.28318 / .62)), g.f("SINE", g.mul(y1, 6.28318 / .66)); half = g.f("SINE", g.mul(g.add(x1, 0.0), 3.14159 / .62)); over = g.mul(half, g.f("SINE", g.mul(y1, 3.14159 / .66)))
    sl1 = g.noise(g.join(g.mul(x1, 1.6 * weave), g.mul(y1, .035), 0), 1.0, 3); sl2 = g.noise(g.join(g.mul(x1, .035), g.mul(y1, 1.6 * weave), 7.7), 1.0, 3)                       # thick and thin yarns
    h = g.add(g.mul(over, .00006), g.mul(sx, .00003), g.mul(sy, .00003), g.mul(sl1, .00016), g.mul(sl2, .00016), g.mul(g.noise(q, .22, 4), .0005))
    c = g.mix(g.mul(g.ramp(sl1, .52, .74), .5), col, tuple(a * 1.25 for a in col)); c = g.mix(g.mul(g.ramp(sl2, .30, .52, 1, 0), .45), c, tuple(a * .70 for a in col)); dk = lambda k_: tuple(a * b for a, b in zip(col, k_)); c = g.mix(g.ramp(over, -.2, -1.0, 0, .30), c, dk((.43, .38, .315))); c = g.mix(g.mul(g.ramp(g.noise(q, .03, 4), .45, .75), .32), c, dk((.73, .66, .575))); c = g.mix(g.mul(z, .35), c, dk((.60, .54, .465)))
    if weft:
        c = g.mix(g.mul(g.ramp(over, -.15, .45), g.ramp(sl2, .25, .65, .45, .85)), c, weft); h = g.mul(h, 1.5)
    if seam:                                                               # attribute `seam`: distance to the seam in mm. A ridge of doubled cloth, a groove, one row of stitches
        sm = g.add(g.node("ShaderNodeAttribute", attribute_name="seam").outputs["Fac"], g.mul(g.sub(1.0, g.ramp(g.node("ShaderNodeAttribute", attribute_name="seamon").outputs["Fac"], .3, .6)), 40.0)); st = g.mul(g.gauss(g.sub(sm, 3.2), .45), g.ramp(g.f("SINE", g.mul(y, 6.28318 / 3.4 * yarn)), -.35, .1)); h = g.add(h, g.mul(g.ramp(sm, 5.2, 4.2), g.ramp(sm, -.6, .2), .0009), g.mul(g.gauss(sm, .5), -.0011), g.mul(st, .00045)); c = g.mix(g.mul(g.gauss(sm, .7), .6), c, tuple(a * .35 for a in col)); c = g.mix(g.mul(st, .8), c, (.55, .48, .36))
    b = g.principled(Base_Color=c, Roughness=.86, Normal=g.bump(h, strength=.8), Sheen_Weight=.25, Sheen_Roughness=.45, Subsurface_Weight=.35, Subsurface_Radius=(1.4, 1.0, .7), Subsurface_Scale=.0016); return g.done(b.outputs[0])


def cotton(name):
    """Attribute `cloth`: x along the thread, y round it (0 to 1), in metres and turns."""
    g = G(name); x, y, _ = g.split(g.attr("cloth"))[:3]; ply = g.f("SINE", g.mul(g.add(g.mul(x, 1 / .0024), y), 6.28318 * 2)); fib = g.noise(g.join(g.mul(x, 900.0), g.mul(y, 9.0), 0), 1.0, 3)
    c = g.mix(g.ramp(ply, -1, .6), (.150, .008, .010), (.440, .020, .022)); c = g.mix(g.ramp(fib, .5, .8, 0, .4), c, (.55, .060, .050)); b = g.principled(Base_Color=c, Roughness=.82, Normal=g.bump(g.add(g.mul(ply, .00009), g.mul(fib, .00007)), strength=.9), Sheen_Weight=.5, Sheen_Tint=(.9, .25, .2)); return g.done(b.outputs[0])


def wood(name):
    """Attributes: `rest` place in the cup frame, `cup`: x = along the profile (mm), y = signed distance to the crack (mm), z = 0 outside .. 1 inside; `wear`: x rim wear, y wetness, z damp stain line."""
    g = G(name); p = g.v("SCALE", g.attr("rest"), scale=1000.0); x, y, z = g.split(p)[:3]; s, crack, ins = g.split(g.attr("cup"))[:3]; wear, wet, stain = g.split(g.attr("wear"))[:3]
    bend = g.noise(g.v("MULTIPLY", p, (.35, 1, 1)), .018, 3); yy, zz = g.add(y, g.mul(bend, 22.0)), g.add(z, g.mul(g.noise(p, .011, 2), 16.0)); rad = g.f("SQRT", g.add(g.mul(g.add(yy, 26.0), g.add(yy, 26.0)), g.mul(g.add(zz, 88.0), g.add(zz, 88.0))))
    ring = g.f("FRACT", g.f("DIVIDE", g.add(rad, g.mul(g.noise(p, .09, 3), 2.4)), 3.4)); late = g.mul(g.ramp(ring, .35, .93), g.ramp(ring, .94, 1.0, 1, 0)); fib = g.noise(g.v("MULTIPLY", p, (.045, 1.5, 1.5)), 1.0, 4, .6); pore = g.ramp(g.noise(g.v("MULTIPLY", p, (.10, 2.6, 2.6)), 1.0, 2), .64, .74)
    c = g.mix(late, (.135, .058, .024), (.060, .024, .011)); c = g.mix(g.ramp(fib, .3, .72, .55, 0), c, (.036, .015, .008)); c = g.mix(g.mul(pore, .75), c, (.012, .006, .004)); c = g.mix(g.mul(g.ramp(g.noise(p, .05, 4), .42, .7), .45), c, (.030, .013, .008))
    w1 = g.f("MULTIPLY", wear, g.ramp(g.noise(p, .16, 4, .6), .28, .62, .15, 1.0), clamp=True); c = g.mix(g.mul(w1, .72), c, (.255, .128, .056)); c = g.mix(g.mul(wet, .80), c, (.016, .0065, .0035)); c = g.mix(g.mul(stain, .75), c, (.010, .0045, .003))
    ck = g.gauss(crack, .17); edge = g.gauss(crack, .75); c = g.mix(g.mul(edge, .55), c, (.022, .010, .006)); c = g.mix(ck, c, (.002, .001, .001))
    tool = g.f("SINE", g.add(g.mul(s, 6.28318 / 1.55), g.mul(g.noise(p, .10, 2), 7.0))); tool2 = g.noise(g.join(g.mul(s, 1.3), 0, g.mul(g.noise(p, .02, 1), 3.0)), 1.0, 3); h = g.add(g.mul(tool, g.ramp(ins, 0, 1, .000030, .000018)), g.mul(tool2, .00016), g.mul(fib, .00007), g.mul(pore, -.00010), g.mul(ck, -.0011), g.mul(g.noise(p, .3, 3), .00008))
    # greasy fingers have polished it in patches, with the ridges of a print here and there
    grease = g.ramp(g.noise(p, .075, 3, .55), .44, .62); pc = g.node("ShaderNodeTexVoronoi", {"Vector": p, "Scale": .042}); dist = g.mul(pc.outputs[0], 24.0); prints = g.mul(g.ramp(dist, 7.5, 5.0), g.f("SINE", g.mul(g.add(dist, g.mul(g.noise(p, .2, 1), 3.0)), 6.28318 / .55)), g.ramp(ins, .4, .1)); r = g.add(.50, g.mul(grease, -.17), g.mul(prints, .085), g.mul(g.sub(fib, .5), .22), g.mul(w1, -.10)); r = g.mix(wet, r, .16)
    b = g.principled(Base_Color=c, Roughness=r, Normal=g.bump(h, strength=g.ramp(wet, 0, 1, .9, .18)), IOR=1.5, Coat_Weight=g.f("ADD", g.mul(wet, .8), g.mul(grease, .12), clamp=True), Coat_Roughness=g.ramp(wet, 0, 1, .22, .10)); return g.done(b.outputs[0])


def brew(name):
    """The surface of the brew. Attribute `rest`: x, y of the point as shares of the radius (-1 to 1). Values to key:
    Dish (1 = its normals bend so far that it mirrors the whole roof round our head, 0 = flat liquid), Time (seconds), Stir (strength of the ripples), Mirror."""
    g = G(name); dish, time, stir, mirror = g.value("Dish", 0), g.value("Time", 0), g.value("Stir", 1), g.value("Mirror", 1); p = g.attr("rest"); x, y, bub = g.split(p)[:3]; q = g.join(x, y, 0); r = g.v("LENGTH", q); d = g.v("NORMALIZE", g.v("ADD", q, (1e-5, 0, 0)))
    bend = g.mul(dish, g.f("POWER", g.f("MINIMUM", r, 1.0), 1.30, name) if False else g.f("POWER", g.f("MINIMUM", r, 1.0), 1.30), .600)
    # two sets of slow rings and a wandering unevenness
    r2 = g.v("LENGTH", g.v("SUBTRACT", q, (.35, -.22, 0))); w1 = g.mul(g.f("SINE", g.sub(g.mul(r, 21.0), g.mul(time, 4.2))), g.ramp(r, .05, .5)); w2 = g.f("SINE", g.sub(g.mul(r2, 15.0), g.mul(time, 3.1))); lum = g.noise(q, 2.1, 1.0, w=g.mul(time, .22)); lum2 = g.noise(g.v("ADD", q, (5.3, 1.7, 0)), 2.1, 1.0, w=g.mul(time, .19))
    # on every beat one soft ring leaves the middle and runs to the wall; the one before it still dies away there
    ph = g.f("FRACT", g.value("Beat", 0)); beat = None
    for k, kick in enumerate((g.value("Kick", 0), g.value("Kick2", 0))):
        age = g.add(ph, float(k)); u = g.sub(r, g.mul(age, .78)); one = g.mul(kick, g.f("SINE", g.mul(u, 6.28318 / .28)), g.gauss(u, .150), g.f("EXPONENT", g.mul(age, -1.0)), g.ramp(age, .02, .20), g.ramp(r, .25, .47), .040); beat = one if beat is None else g.add(beat, one)
    tilt = g.add(bend, beat, g.mul(stir, g.add(g.mul(w1, .0085), g.mul(w2, .0045)))); side = g.join(g.mul(g.sub(lum, .5), stir, .060), g.mul(g.sub(lum2, .5), stir, .060), 0); n = g.v("ADD", g.v("SCALE", d, scale=g.f("SINE", tilt)), g.join(0, 0, g.f("COSINE", tilt))); n = g.v("NORMALIZE", g.v("ADD", n, side)); tr = g.node("ShaderNodeVectorTransform", {0: n}, vector_type="NORMAL", convert_from="OBJECT", convert_to="WORLD").outputs[0]
    geo = g.node("ShaderNodeNewGeometry").outputs["Normal"]; rim = g.f("MAXIMUM", g.ramp(r, .945, .985), bub); nn = g.node("ShaderNodeMix", data_type="VECTOR"); g.put(nn.inputs[0], rim); g.put(nn.inputs[4], tr); g.put(nn.inputs[5], geo); nn = g.v("NORMALIZE", nn.outputs[1])
    mm = g.v("SCALE", q, scale=52.0); drift = g.v("ADD", mm, g.v("SCALE", g.join(g.noise(mm, .05, 1, w=g.mul(time, .05)), g.noise(g.v("ADD", mm, (9, 9, 0)), .05, 1, w=g.mul(time, .05)), 0), scale=26.0)); oil = g.ramp(g.noise(drift, .070, 4, .55), .47, .60); isl = g.ramp(g.cells(drift, .24), .30, .24); film = g.f("MAXIMUM", g.mul(oil, .8), g.mul(isl, g.ramp(r, .55, .9)))
    silt = g.noise(drift, .5, 4, .6); c = g.mix(silt, (.0050, .0022, .0012), (.0160, .0066, .0030)); c = g.mix(g.mul(film, .30), c, (.040, .019, .009)); c = g.mix(g.mul(g.ramp(r, .90, 1.0), .7), c, (.050, .020, .008))
    b = g.principled(Base_Color=c, Roughness=g.add(.018, g.mul(film, .028)), Normal=nn, IOR=1.40, Coat_Weight=.0); gl = g.node("ShaderNodeBsdfAnisotropic", {"Color": g.mix(film, (.92, .74, .50), (.98, .80, .56)), "Roughness": g.add(.012, g.mul(film, .045), g.mul(g.f("POWER", dish, 6.0), g.ramp(r, .60, .47), g.ramp(r, .16, .27, .016, .050))), "Normal": nn}); dn = g.v("SCALE", d, scale=17.0); fibre = g.noise(g.v("ADD", dn, g.join(0, 0, g.mul(r, 2.2))), 1.0, 3, .6); fibre = g.ramp(fibre, .32, .66, .45, 1.5); band = g.mul(g.ramp(r, .36, .74, .50, 1.05), g.ramp(r, .74, .95, 1.0, .45)); fibre = g.add(1.0, g.mul(g.sub(fibre, 1.0), g.ramp(g.sub(r, g.mul(g.sub(1.0, dish), 2.6)), .34, .48))); eye = g.mul(g.add(g.sub(1.0, dish), g.mul(dish, fibre, band)), g.add(1.0, g.mul(beat, 10.0))); tint = g.mix(dish, g.mix(film, (.92, .74, .50), (.98, .80, .56)), g.mix(g.ramp(r, .13, .29), (1.0, .600, .265), g.mix(g.ramp(r, .42, .95), (1.0, .520, .165), (.90, .41, .105)))); g.put(gl.inputs["Color"], g.v("SCALE", tint, scale=eye)); k = g.f("MINIMUM", g.mul(mirror, g.add(.34, g.mul(film, .05)), g.ramp(r, .90, 1.0, 1.0, .25)), .92); mx = g.node("ShaderNodeMixShader", {0: k, 1: b.outputs[0], 2: gl.outputs[0]}); return g.done(mx.outputs[0])


def bubble(name):
    g = G(name); lw = g.node("ShaderNodeLayerWeight", {"Blend": .30}).outputs[1]; t = g.node("ShaderNodeBsdfTransparent", {"Color": (.90, .78, .62, 1)}); gl = g.node("ShaderNodeBsdfAnisotropic", {"Color": (1, .92, .80, 1), "Roughness": .02}); return g.done(g.node("ShaderNodeMixShader", {0: g.ramp(lw, 0, 1, .06, .75), 1: t.outputs[0], 2: gl.outputs[0]}).outputs[0])


def curls(name):
    g = G(name); p = g.v("SCALE", g.node("ShaderNodeTexCoord").outputs["Object"], scale=100.0); b = g.principled(Base_Color=g.mix(g.noise(p, .8, 3), (.0035, .0018, .0012), (.012, .0055, .003)), Roughness=.75); g.put(b.inputs["Specular IOR Level"], .12); return g.done(b.outputs[0])


def shade(name):
    """Our own face, only as a hint inside the pupil."""
    g = G(name); b = g.principled(Base_Color=(.070, .034, .020), Roughness=.6); g.put(b.inputs["Specular IOR Level"], .2); return g.done(b.outputs[0])


def portrait(name):
    """Our face as the brew sees it (portrait.py). Attribute `rest`: place in the photograph, share of the way to the edge. Values: Face = how bright, Laugh = 0 soft smile, 1 open smile."""
    g = G(name); u, v, e = g.split(g.attr("rest"))[:3]; im = []
    for k in ("smile", "laugh"):
        i = bpy.data.images.load(f"{os.path.dirname(os.path.abspath(__file__))}/tex/face_{k}.png", check_existing=True); i.pack(); t = g.node("ShaderNodeTexImage", {"Vector": g.join(u, v, 0)}, extension="CLIP"); t.image = i; im.append(t)
    lau = g.value("Laugh", 0.0); c = g.mix(lau, im[0].outputs[0], im[1].outputs[0]); al = g.add(g.mul(im[0].outputs[1], g.sub(1.0, lau)), g.mul(im[1].outputs[1], lau)); x, z = g.mul(g.sub(u, .5), .40), g.sub(g.mul(g.sub(v, .5), .40), .012); ax = g.f("ABSOLUTE", x)
    scalp = g.mul(g.ramp(z, .074, .088), g.ramp(z, .126, .112), g.ramp(ax, .075, .055)); c = g.mix(g.mul(scalp, .85), c, (.012, .006, .004))                                                 # no bare skin between the fringe and the curls behind it
    ell = g.f("SQRT", g.add(g.f("POWER", g.f("DIVIDE", x, .064), 2.0), g.f("POWER", g.f("DIVIDE", g.add(z, .020), .101), 2.0))); body = g.f("MAXIMUM", g.ramp(z, -.078, -.058), g.ramp(ell, 1.06, .94))                   # throat and shoulders sink into the dark
    r_, _, b_ = g.split(c); w = g.mul(g.ramp(g.f("DIVIDE", b_, g.f("MAXIMUM", r_, .02)), .18, .29), g.ramp(r_, .10, .20)); c = g.mix(w, c, g.mix(1.0, c, (.84, .80, 1.10), "MULTIPLY"))      # eyes and teeth: the amber brew would make them yellow
    c = g.mix(g.mul(w, g.ramp(g.f("ABSOLUTE", z), .022, .013)), c, g.mix(1.0, c, (.80, .70, .60), "MULTIPLY"))                                                          # the whites of the eyes a stop darker than the teeth: the smile comes first
    k = g.mul(al, body, g.ramp(e, 1.32, 1.02)); # the brew tints what it mirrors amber: some green and blue in advance, so that lips, skin and the white of the eyes stay apart
    c = g.node("ShaderNodeGamma", {"Color": c, "Gamma": 1.35}).outputs[0]; em = g.node("ShaderNodeEmission", {"Color": g.mix(1.0, c, (1.0, 1.42, 2.30), "MULTIPLY"), "Strength": g.mul(g.value("Face", 1.0), 1.45)}); return g.done(g.node("ShaderNodeMixShader", {0: k, 1: g.node("ShaderNodeBsdfTransparent").outputs[0], 2: em.outputs[0]}).outputs[0])


def glint(name):
    g = G(name); v = g.value("Glint", 0.0); e = g.node("ShaderNodeEmission", {"Color": (1.0, .74, .40), "Strength": g.mul(v, 24.0)}); return g.done(g.node("ShaderNodeMixShader", {0: g.ramp(v, .0, .005), 1: g.node("ShaderNodeBsdfTransparent").outputs[0], 2: e.outputs[0]}).outputs[0])


def halo(name):
    """The sky in the smoke hole, a thin bright ring past our head. Attribute `rest`: x = 0 inside to 1 outside, y = angle."""
    g = G(name); x, a, _ = g.split(g.attr("rest"))[:3]; n = g.noise(g.join(g.mul(g.f("COSINE", a), 3.0), g.mul(g.f("SINE", a), 3.0), 0), 1.0, 3); n2 = g.noise(g.join(g.mul(g.f("COSINE", a), 22.0), g.mul(g.f("SINE", a), 22.0), 4), 1.0, 2); k = g.mul(g.ramp(g.add(x, g.mul(g.sub(n2, .5), .9)), 1.0, .30), g.ramp(n, .30, .62, .35, 1.0), g.add(.72, g.mul(g.f("SINE", a), -.28)))
    e = g.node("ShaderNodeEmission", {"Color": (1.0, .80, .52), "Strength": g.mul(g.value("Halo", 1.0), .7)}); t = g.node("ShaderNodeBsdfTransparent"); return g.done(g.node("ShaderNodeMixShader", {0: k, 1: t.outputs[0], 2: e.outputs[0]}).outputs[0])


def steam(name):
    """A wisp over the brew: flat cards, almost nothing. Attribute `rest`: x, y in metres from the middle, z = number of the card."""
    g = G(name); p = g.attr("rest"); x, y, z = g.split(p)[:3]; t = g.value("Time", 0); r = g.v("LENGTH", g.join(x, y, 0)); q = g.v("SCALE", g.join(g.add(x, g.mul(t, .021)), g.sub(y, g.mul(t, .034)), g.mul(z, .37)), scale=17.0); w = g.join(g.noise(q, .9, 2, w=g.mul(t, .35)), g.noise(g.v("ADD", q, (7, 3, 1)), .9, 2, w=g.mul(t, .35)), 0); n = g.noise(g.v("ADD", q, g.v("SCALE", w, scale=2.6)), 1.0, 3, .5, w=g.mul(t, .30))
    a = g.mul(g.ramp(n, .47, .74), g.ramp(r, .062, .020), g.value("Steam", 0.0), g.ramp(r, .013, .026, .0, 1), .100); tr = g.node("ShaderNodeBsdfTransparent"); d = g.node("ShaderNodeEmission", {"Color": (1.0, .80, .56), "Strength": .42}); return g.done(g.node("ShaderNodeMixShader", {0: a, 1: tr.outputs[0], 2: d.outputs[0]}).outputs[0])


def mote(name):
    g = G(name); e = g.node("ShaderNodeEmission", {"Color": (1.0, .74, .40), "Strength": 22.0}); return g.done(g.node("ShaderNodeMixShader", {0: g.ramp(g.value("Mote", 1.0), .5, 1.0), 1: g.node("ShaderNodeBsdfTransparent").outputs[0], 2: e.outputs[0]}).outputs[0])          # gone, not black, when it does not shine
