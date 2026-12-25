"""the smallest ornament: Earth at night in blown glass"""
from deer import *
RE = .0552
def regions(t0=53.0):
    """light comes on region by region: longitude, latitude, radius (deg), second"""
    return [(10, 50, 26, t0), (35, 30, 24, t0 + .35), (78, 22, 26, t0 + .7), (115, 32, 26, t0 + 1.05), (-80, 38, 30, t0 + .5), (-55, -20, 32, t0 + .9), (25, -15, 34, t0 + 1.2), (138, 5, 40, t0 + 1.3)]
def material(tex, T):
    n = N("little earth"); tc = n("TexCoord").outputs["Object"]; d = n("VectorMath", dict(operation="NORMALIZE"), i0=tc).outputs[0]; s = n("SeparateXYZ", None, Vector=d)
    u = n.math("ADD", n.math("DIVIDE", n.math("ARCTAN2", s.outputs[1], s.outputs[0]), 2 * math.pi), .5); v = n.math("ADD", n.math("DIVIDE", n.math("ARCSINE", s.outputs[2]), math.pi), .5); uv = n("CombineXYZ", None, X=u, Y=v)
    day = n.image(tex + "day4k.jpg", vec=uv); ng = n.image(tex + "lights8k.png", "Non-Color", vec=uv); cl = n.image(tex + "cloud4k.jpg", "Non-Color", vec=n("VectorMath", dict(operation="ADD"), i0=uv, i1=(.012, .0, 0)))
    f = 0.0; tm = n("Value"); tm.outputs[0].default_value = 0; dr = tm.outputs[0].driver_add("default_value").driver; dr.expression = "frame/60"
    for lo, la, r, t in regions():
        a, b = math.radians(lo), math.radians(la); c = (math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b)); dot = n("VectorMath", dict(operation="DOT_PRODUCT"), i0=d, i1=c).outputs["Value"]; rad = math.cos(math.radians(r))
        reg = n("MapRange", dict(interpolation_type="SMOOTHSTEP"), Value=dot, From_Min=rad - .10, From_Max=min(rad + .05, .999)).outputs[0]; on = n("MapRange", dict(interpolation_type="SMOOTHSTEP"), Value=n.math("ADD", n.math("SUBTRACT", tm.outputs[0], t), n.math("MULTIPLY", n("TexNoise", None, Vector=d, Scale=9).outputs[0], -.5)), From_Min=-.35, From_Max=.45).outputs[0]
        f = n.math("MAXIMUM", f, n.math("MULTIPLY", reg, on))
    # its own sun: one third of the globe in cold light, painted into the glow so that no lamp of the film can grey the night side
    wn = n("NewGeometry").outputs["Normal"]; sun = (-.86, .02, .50); k = sum(x * x for x in sun) ** .5; lam = n("VectorMath", dict(operation="DOT_PRODUCT"), i0=wn, i1=tuple(x / k for x in sun)).outputs["Value"]
    dayf = n("MapRange", dict(interpolation_type="SMOOTHSTEP"), Value=lam, From_Min=.02, From_Max=.66).outputs[0]; dark = n("MapRange", dict(interpolation_type="SMOOTHSTEP"), Value=lam, From_Min=.38, From_Max=.10).outputs[0]
    br = n("SeparateColor", None, Color=ng.outputs[0]).outputs[0]; br = n.math("POWER", br, 1.55)
    c_ = n("SeparateColor", None, Color=cl.outputs[0]).outputs[0]; cm = n.math("MULTIPLY", n.math("POWER", c_, 1.25), .92, True); sh = n("SeparateColor", None, Color=n.image(tex + "cloud4k.jpg", "Non-Color", vec=n("VectorMath", dict(operation="ADD"), i0=uv, i1=(.0145, -.002, 0))).outputs[0]).outputs[0]
    hot = n.ramp(br, [(.0, (1.0, .42, .10)), (.25, (1.0, .58, .22)), (.8, (1.0, .80, .52))]); em = n("Emission", None, Color=hot, Strength=n.math("MULTIPLY", n.math("MULTIPLY", n.math("MULTIPLY", br, f), dark), n.math("MULTIPLY", n.math("SUBTRACT", 1.0, n.math("MULTIPLY", cm, .7)), 15.0)))
    land = n("HueSaturation", None, Saturation=.92, Value=1.25, Color=day.outputs[0]); surf = n("MixRGB", dict(blend_type="MULTIPLY"), Fac=1.0, Color1=land, Color2=(.72, .88, 1.15)); surf = n("MixRGB", dict(blend_type="MULTIPLY"), Fac=n.math("MULTIPLY", sh, .45), Color1=surf, Color2=(.25, .3, .4)); base = n("MixRGB", None, Fac=cm, Color1=surf, Color2=(.72, .82, .95))
    lit = n("Emission", None, Color=base, Strength=n.math("ADD", n.math("MULTIPLY", n.math("MULTIPLY", dayf, n.math("ADD", .25, n.math("MAXIMUM", lam, 0.0))), .50), .012))
    gl = n("BsdfGlossy", None, Color=(.05, .06, .08), Roughness=.35)
    bl = n("SeparateColor", None, Color=n.image(tex + "glow1k.png", "Non-Color", vec=uv).outputs[0]).outputs[0]; cg = n("Emission", None, Color=(1.0, .58, .28), Strength=n.math("MULTIPLY", n.math("MULTIPLY", n.math("MULTIPLY", bl, f), dark), n.math("ADD", .06, n.math("MULTIPLY", cm, .55)))); em = n("AddShader", None, i0=em, i1=cg)
    return n.out(n("AddShader", None, i0=n("AddShader", None, i0=lit, i1=em), i1=gl))
def air():
    n = N("little air"); lw = n("LayerWeight", None, Blend=.5).outputs["Facing"]; g = n("NewGeometry"); a = n.ramp(lw, [(.55, 0.0), (.86, .55), (.955, 1.0), (1.0, 0.0)]); f = n.math("MULTIPLY", a, n.math("SUBTRACT", 1.0, g.outputs["Backfacing"])); lam = n("VectorMath", dict(operation="DOT_PRODUCT"), i0=g.outputs["Normal"], i1=(-.80, -.30, .52)).outputs["Value"]; e = n("Emission", None, Color=(.16, .42, 1.0), Strength=n.math("MULTIPLY", f, n("MapRange", dict(interpolation_type="SMOOTHSTEP"), Value=lam, From_Min=-.75, From_Max=.45, To_Min=.10, To_Max=1.15).outputs[0])); gr = n("Emission", None, Color=(.30, 1.0, .38), Strength=n.math("MULTIPLY", n.math("MULTIPLY", n.ramp(lw, [(.905, 0.0), (.930, 1.0), (.950, 0.0)]), n.math("SUBTRACT", 1.0, g.outputs["Backfacing"])), n("MapRange", dict(interpolation_type="SMOOTHSTEP"), Value=lam, From_Min=.25, From_Max=-.25, To_Min=0.0, To_Max=.16).outputs[0])); return n.out(n("AddShader", None, i0=n("BsdfTransparent"), i1=n("AddShader", None, i0=e, i1=gr)))
def make(c, tex):
    """returns the empty to animate (its origin is the top of the hook, where the mitten holds)"""
    h = bpy.data.objects.new("ornament hang", None); c.objects.link(h); sh = globe_shell("last ornament", c, (0, 0, -HANG), EARTH_R); sh.parent = h; T = None
    ax = bpy.data.objects.new("earth axis", None); c.objects.link(ax); ax.parent = sh; ax.rotation_euler = (math.radians(22), math.radians(-16), 0)
    b = ball("little earth", RE, c, material(tex, T), 160, 100); b.parent = ax; a = ball("little air", RE * 1.022, c, air(), 128, 80); a.parent = sh
    lon0 = 15.0; b.rotation_mode = "XYZ"
    # facing the camera (-y) at second 53.6: longitude lon0; turns 9 degrees a second eastward
    for t in (44, 57): b.rotation_euler[2] = math.radians(-90.0 - lon0 + 9.0 * (t - 54.4)); b.keyframe_insert("rotation_euler", index=2, frame=t * 60)
    for f in fcurves(b): 
        for k in f.keyframe_points: k.interpolation = "LINEAR"
    s = EARTH_R / .8; br = bpy.data.materials["globe brass"]; zt = (.955 + .085) * s - HANG; hk = [(0, 0, zt - .012), (.003, 0, zt - .004), (.0045, 0, zt + .006), (.003, 0, zt + .016), (-.001, 0, zt + .022), (-.004, 0, zt + .030), (0, 0, .004), (.004, 0, .010)]
    k = tube("last hook", spline(hk, 40), .0008, c, br, 8); k.parent = h; return h
HANG = EARTH_R / .8 * 1.04 + .036
