from tl import *
TX = "/root/work/christmas/tex/"
def haze(n, sh, far=None):
    """air: far things sink into cold blue haze (y runs away from the viewer)"""
    if far is None: far = n("SeparateXYZ", None, Vector=n("TexCoord").outputs["Object"]).outputs[1]
    f = n("MapRange", dict(interpolation_type="SMOOTHSTEP"), i0=far, i1=.12, i2=.80, i3=0.0, i4=.58).outputs[0]
    return n("MixShader", None, Fac=f, i1=sh, i2=n("Emission", None, Color=(.20, .32, .58), Strength=.105))
def rock_col(n, v, sc, dark=1.0):
    im = n.image(TX + "rock_face_diffuse.jpg"); im.projection = "BOX"; im.projection_blend = .3; mp = n("Mapping", None, Vector=v, Scale=(sc, sc, sc)); n.put(im, "Vector", mp)
    hh = n.image(TX + "rock_face_displacement.jpg", "Non-Color"); hh.projection = "BOX"; hh.projection_blend = .3; n.put(hh, "Vector", mp)
    c = n("HueSaturation", None, Color=im.outputs[0], Saturation=.22, Value=1.0 * dark).outputs[0]; return c, hh.outputs[0]
SNOW = (.80, .85, .93)
def snow_nodes(n, v, sc=1.0):
    a = n("TexNoise", None, Vector=v, Scale=45 * sc, Detail=5, Roughness=.6).outputs[0]; b = n("TexNoise", None, Vector=v, Scale=420 * sc, Detail=2).outputs[0]; sp = n("TexVoronoi", None, Vector=v, Scale=900 * sc)
    h = n.math("ADD", n.math("MULTIPLY", a, 1.0), n.math("MULTIPLY", b, .10)); gl = n.math("GREATER_THAN", n("SeparateColor", None, Color=sp.outputs["Color"]).outputs[0], .93); return h, n.math("SUBTRACT", .62, n.math("MULTIPLY", gl, .42))
def make():
    M = {}
    # ---- snow on things
    n = N("t snow"); v = n("TexCoord").outputs["Object"]; h, ro = snow_nodes(n, v); M["snow"] = n.out(haze(n, n("BsdfPrincipled", None, Base_Color=SNOW, Roughness=ro, Normal=n("Bump", None, Height=h, Strength=.35, Distance=.004).outputs[0])))
    # ---- land: rock where it is steep, snow where it can lie
    n = N("t land"); v = n("TexCoord").outputs["Object"]; c, hh = rock_col(n, v, 5.5); bd = n("VectorMath", dict(operation="DOT_PRODUCT"), i0=v, i1=(.20, -.10, 1.0)).outputs["Value"]; bd = n.math("ADD", bd, n.math("MULTIPLY", n("TexNoise", None, Vector=v, Scale=7, Detail=3).outputs[0], .016)); by = n("TexNoise", dict(noise_dimensions="1D"), W=bd, Scale=27, Detail=5, Roughness=.62).outputs[0]
    c = n("Mix", dict(data_type="RGBA", blend_type="MULTIPLY"), Factor=.62, i6=c, i7=n.ramp(by, [(.28, (.42, .43, .47)), (.42, (.95, .90, .84)), (.52, (.60, .58, .58)), (.62, (1.28, 1.26, 1.22)), (.74, (.68, .72, .80))])).outputs[2]; hh = n.math("ADD", n.math("MULTIPLY", hh, 1.5), n.math("MULTIPLY", by, .6)); h, ro = snow_nodes(n, v); nz = n("SeparateXYZ", None, Vector=n("NewGeometry").outputs["Normal"]).outputs[2]
    k = n("TexNoise", None, Vector=v, Scale=38, Detail=6, Roughness=.65).outputs[0]; m = n.math("ADD", nz, n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", k, .5), .70), n.math("MULTIPLY", n.math("SUBTRACT", hh, .8), .15))); m = n.math("ADD", m, n.math("MULTIPLY", n("Attribute", dict(attribute_name="bank")).outputs["Fac"], .27)); m = n.ramp(m, [(.54, 0.0), (.66, 1.0)])
    fr = n("Mix", dict(data_type="RGBA"), Factor=n.math("MULTIPLY", n.ramp(k, [(.45, 0.0), (.75, 1.0)]), .30), i6=c, i7=(.45, .52, .62)).outputs[2]
    H = n("Mix", dict(data_type="FLOAT"), i0=m, i2=n.math("MULTIPLY", hh, 3.0), i3=n.math("ADD", 2.0, n.math("MULTIPLY", h, .5))).outputs[0]
    M["land"] = n.out(haze(n, n("BsdfPrincipled", None, Base_Color=n("Mix", dict(data_type="RGBA"), Factor=m, i6=fr, i7=SNOW).outputs[2], Roughness=n("Mix", dict(data_type="FLOAT"), i0=m, i2=.75, i3=ro).outputs[0], Normal=n("Bump", None, Height=H, Strength=.8, Distance=.006).outputs[0])))
    # ---- behind the glass: drifted snow, then ice with stones in it, dark water where the river ends
    n = N("t cut"); v = n("TexCoord").outputs["Object"]; c, hh = rock_col(n, v, 6.0, 1.0); dep = n("Attribute", dict(attribute_name="dep")).outputs["Fac"]; wet = n("Attribute", dict(attribute_name="wet")).outputs["Fac"]; k = n("TexNoise", None, Vector=v, Scale=13, Detail=8, Roughness=.62).outputs[0]
    d = n.math("ADD", dep, n.math("MULTIPLY", n.math("SUBTRACT", k, .5), .16)); vo = n("TexVoronoi", None, Vector=v, Scale=26); st = n.math("MULTIPLY", n.math("LESS_THAN", vo.outputs["Distance"], .36), n.ramp(d, [(.06, 0.0), (.13, 1.0)])); ic = n.ramp(k, [(.28, (.20, .31, .41)), (.52, (.42, .54, .64)), (.75, (.74, .81, .87))])
    b = n("Mix", dict(data_type="RGBA"), Factor=n.ramp(d, [(.045, 0.0), (.12, 1.0)]), i6=SNOW, i7=ic).outputs[2]; b = n("Mix", dict(data_type="RGBA"), Factor=n.math("MULTIPLY", st, .22), i6=b, i7=c).outputs[2]; w = n.math("MULTIPLY", wet, n.ramp(dep, [(.0, 1.0), (.07, 0.0)])); b = n("Mix", dict(data_type="RGBA"), Factor=w, i6=b, i7=(.035, .085, .11)).outputs[2]
    M["cut"] = n.out(n("BsdfPrincipled", None, Base_Color=b, Roughness=n("Mix", dict(data_type="FLOAT"), i0=n.ramp(d, [(.045, 0.0), (.12, 1.0)]), i2=.62, i3=.24).outputs[0], Normal=n("Bump", None, Height=n.math("ADD", n.math("MULTIPLY", hh, st), k), Strength=.7, Distance=.010).outputs[0]))
    # ---- cut stone of the viaduct
    n = N("t stone"); v = n("TexCoord").outputs["Object"]; c, hh = rock_col(n, v, 11, 1.0); t = n("Attribute", dict(attribute_name="tone")).outputs["Fac"]; nz = n("SeparateXYZ", None, Vector=n("NewGeometry").outputs["Normal"]).outputs[2]
    c = n("Mix", dict(data_type="RGBA", blend_type="MULTIPLY"), Factor=1.0, i6=n("Mix", dict(data_type="RGBA"), Factor=.55, i6=c, i7=(.21, .185, .16)).outputs[2], i7=n.ramp(t, [(0, (.55, .55, .60)), (.5, (1.0, .96, .90)), (1, (1.45, 1.32, 1.15))])).outputs[2]
    k = n("TexNoise", None, Vector=v, Scale=60, Detail=6, Roughness=.7).outputs[0]; st = n("TexNoise", None, Vector=n("Mapping", None, Vector=v, Scale=(40, 40, 3)), Scale=1.6, Detail=5).outputs[0]
    c = n("Mix", dict(data_type="RGBA"), Factor=n.ramp(st, [(.52, 0.0), (.68, .55)]), i6=c, i7=(.035, .034, .036)).outputs[2]; m = n.ramp(n.math("ADD", nz, n.math("MULTIPLY", n.math("SUBTRACT", k, .5), 1.6)), [(.70, 0.0), (1.05, .45)])
    M["stone"] = n.out(haze(n, n("BsdfPrincipled", None, Base_Color=n("Mix", dict(data_type="RGBA"), Factor=m, i6=c, i7=SNOW).outputs[2], Roughness=.78, Normal=n("Bump", None, Height=n.math("ADD", hh, n.math("MULTIPLY", k, .7)), Strength=.6, Distance=.0022).outputs[0])))
    # ---- metal and paint, dirtied and with frost on what looks up
    def paint(name, col, rough, metal, dirt=.5, frost=.5, sc=1.0, coat=0.0, stone=False):
        n = N(name); v = n("TexCoord").outputs["Object"]; k = n("TexNoise", None, Vector=v, Scale=70 * sc, Detail=7, Roughness=.68).outputs[0]; q = n("TexNoise", None, Vector=n("Mapping", None, Vector=v, Scale=(1, 1, .22)), Scale=230 * sc, Detail=4).outputs[0]; nz = n("SeparateXYZ", None, Vector=n("NewGeometry").outputs["Normal"]).outputs[2]; t = n("Attribute", dict(attribute_name="tone")).outputs["Fac"]
        c = n("Mix", dict(data_type="RGBA"), Factor=n.math("MULTIPLY", n.ramp(k, [(.42, 0.0), (.70, 1.0)]), dirt), i6=n("HueSaturation", None, Color=(*col, 1), Value=n.math("ADD", .85, n.math("MULTIPLY", t, .3))).outputs[0], i7=(.040, .034, .030)).outputs[2]
        f = n.math("MULTIPLY", n.ramp(n.math("ADD", n.math("MULTIPLY", nz, .62), n.math("MULTIPLY", q, .75)), [(.60, 0.0), (1.02, 1.0)]), frost)
        return n.out(n("BsdfPrincipled", None, Base_Color=n("Mix", dict(data_type="RGBA"), Factor=f, i6=c, i7=(.72, .78, .86)).outputs[2], Metallic=n.math("MULTIPLY", metal, n.math("SUBTRACT", 1.0, f)), Roughness=n.math("ADD", rough, n.math("MULTIPLY", n.math("ADD", n.math("SUBTRACT", k, .5), n.math("MULTIPLY", f, .8)), .5)), Coat_Weight=coat, Coat_Roughness=.12, Normal=n("Bump", None, Height=n.math("ADD", k, n.math("MULTIPLY", f, 2.0)), Strength=.12, Distance=.0008).outputs[0]))
    M["black"] = paint("t black", (.022, .024, .029), .30, .0, .35, .60, 1, .8); M["soot"] = paint("t soot", (.028, .027, .027), .50, 0, .6, .45); M["brass"] = paint("t brass", (.83, .55, .20), .24, 1, .25, .10); M["steel"] = paint("t steel", (.52, .52, .53), .28, 1, .35, .10)
    M["red"] = paint("t red", (.42, .022, .016), .36, 0, .30, .25, 1, .3); M["wine"] = paint("t wine", (.235, .016, .020), .30, 0, .28, .28, 1, .6); M["green"] = paint("t green", (.018, .085, .042), .30, 0, .28, .28, 1, .6); M["cream"] = paint("t cream", (.62, .50, .30), .4, 0, .35, .15)
    M["wood"] = paint("t wood", (.16, .085, .042), .7, 0, .55, .45); M["coal"] = paint("t coal", (.02, .02, .022), .35, 0, .1, .5); M["dark"] = paint("t dark", (.012, .012, .014), .8, 0, .3, .1); M["wool"] = paint("t wool", (.030, .024, .026), .95, 0, .3, 0.0); M["curtain"] = paint("t curtain", (.32, .035, .03), .9, 0, .1, 0.0); M["fur"] = paint("t fur", (.13, .075, .040), .95, 0, .4, .35)
    n = N("t pane"); fz = n("TexNoise", None, Vector=n("TexCoord").outputs["Object"], Scale=260, Detail=5, Roughness=.7).outputs[0]; fm = n.ramp(fz, [(.54, 0.0), (.72, .55)])
    M["pane"] = n.out(n("MixShader", None, Fac=fm, i1=n("MixShader", None, Fac=.10, i1=n("BsdfTransparent"), i2=n("BsdfGlossy", None, Roughness=.05)), i2=n("BsdfTranslucent", None, Color=(.75, .78, .82))))
    # light inside the coaches: a warm panelled wall
    n = N("t cabin"); v = n("TexCoord").outputs["Object"]; z = n("SeparateXYZ", None, Vector=v).outputs[2]; g = n("MapRange", None, i0=z, i1=1.7 * U, i2=3.3 * U, i3=.35, i4=1.25).outputs[0]; w = n("TexNoise", None, Vector=n("Mapping", None, Vector=v, Scale=(75, 1, 4)), Scale=2.0, Detail=3).outputs[0]
    lamps = n("TexWave", dict(bands_direction="X", wave_profile="SIN"), Vector=v, Scale=.314159 / (1.32 * U) * 1.0, Distortion=0.0).outputs["Fac"]
    M["cabin"] = n.out(n("Emission", None, Color=n.ramp(w, [(.3, (1.0, .42, .13)), (.7, (1.0, .60, .26))]), Strength=n.math("MULTIPLY", n.math("MULTIPLY", g, n.math("ADD", .55, n.math("MULTIPLY", lamps, .9))), 3.4)))
    n = N("t window"); M["window"] = n.out(n("Emission", None, Color=(1.0, .52, .18), Strength=n.math("ADD", .9, n.math("MULTIPLY", n("Attribute", dict(attribute_name="tone")).outputs["Fac"], 3.5))))
    n = N("t fire"); M["fire"] = n.out(n("Emission", None, Color=(1.0, .26, .05), Strength=6.0))
    n = N("t ice"); v = n("TexCoord").outputs["Object"]; k = n("TexNoise", None, Vector=n("Mapping", None, Vector=v, Scale=(1, 1, .15)), Scale=150, Detail=4).outputs[0]
    M["ice"] = n.out(haze(n, n("BsdfPrincipled", None, Base_Color=n.ramp(k, [(.3, (.26, .42, .55)), (.7, (.72, .82, .90))]), Roughness=.16, Specular_IOR_Level=.8, Normal=n("Bump", None, Height=k, Strength=.5, Distance=.003).outputs[0])))
    n = N("t river"); v = n("TexCoord").outputs["Object"]; t = n("Attribute", dict(attribute_name="tone")).outputs["Fac"]; k = n("TexNoise", None, Vector=v, Scale=70, Detail=6, Roughness=.65).outputs[0]; ice = n("Mix", dict(data_type="RGBA"), Factor=n.ramp(n.math("ADD", t, n.math("MULTIPLY", n.math("SUBTRACT", k, .5), .9)), [(.30, 0.0), (.62, 1.0)]), i6=(.20, .34, .42), i7=SNOW).outputs[2]
    m = n.ramp(t, [(.05, 0.0), (.25, 1.0)]); M["river"] = n.out(haze(n, n("BsdfPrincipled", None, Base_Color=n("Mix", dict(data_type="RGBA"), Factor=m, i6=(.004, .013, .018), i7=ice).outputs[2], Roughness=n("Mix", dict(data_type="FLOAT"), i0=m, i2=.035, i3=.42).outputs[0], Normal=n("Bump", None, Height=n("TexNoise", None, Vector=v, Scale=120, Detail=2).outputs[0], Strength=.10, Distance=.002).outputs[0])))
    # firs: needles with their own tone per tree, snow; the haze comes with the tree
    far = lambda n: n("Attribute", dict(attribute_name="far", attribute_type="INSTANCER")).outputs["Fac"]
    n = N("t needles"); v = n("TexCoord").outputs["Object"]; t = n("ObjectInfo").outputs["Random"]; k = n("TexNoise", None, Vector=v, Scale=40, Detail=3).outputs[0]
    M["needles"] = n.out(haze(n, n("BsdfPrincipled", None, Base_Color=n("HueSaturation", None, Color=n.ramp(k, [(.3, (.008, .022, .014)), (.7, (.030, .066, .034))]), Hue=n.math("ADD", .47, n.math("MULTIPLY", t, .05)), Value=n.math("ADD", .7, n.math("MULTIPLY", t, .7))).outputs[0], Roughness=.62), far(n)))
    n = N("t firsnow"); v = n("TexCoord").outputs["Object"]; k = n("TexNoise", None, Vector=v, Scale=60, Detail=4).outputs[0]; M["firsnow"] = n.out(haze(n, n("BsdfPrincipled", None, Base_Color=SNOW, Roughness=.6, Normal=n("Bump", None, Height=k, Strength=.5, Distance=.004).outputs[0]), far(n)))
    n = N("t flake"); M["flake"] = n.out(n("AddShader", None, i0=n("BsdfDiffuse", None, Color=(.9, .93, 1.0)), i1=n("Emission", None, Color=(.6, .75, 1.0), Strength=.05)))
    n = N("t crystal"); v = n("TexCoord").outputs["Object"]; t = n("Attribute", dict(attribute_name="tone")).outputs["Fac"]; M["crystal"] = n.out(n("BsdfPrincipled", None, Base_Color=n.ramp(t, [(0, (.55, .72, .88)), (1, (.82, .80, .95))]), Roughness=.08, Transmission_Weight=.35, Emission_Color=n.ramp(t, [(0, (.10, .40, 1.0)), (1, (.55, .25, 1.0))]), Emission_Strength=.06))
    return M
