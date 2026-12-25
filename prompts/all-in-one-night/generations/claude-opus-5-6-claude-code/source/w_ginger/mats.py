import sys; sys.path.insert(0, "/root/work/christmas/common"); from kit import *
bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
TON = T_ON[2]
def linear(tree):
    for l in tree.animation_data.action.layers:
        for st in l.strips:
            for cb in st.channelbags:
                for fc in cb.fcurves:
                    for k in fc.keyframe_points: k.interpolation = "LINEAR"
class G(N):
    def __init__(s, name):
        super().__init__(name); s.P = s("TexCoord").outputs["Object"]; s.geo = s("NewGeometry"); s._a = {}
    def at(s, name, out="Fac"):
        if name not in s._a: s._a[name] = s("Attribute", dict(attribute_name=name, attribute_type="GEOMETRY"))
        return s._a[name].outputs[out]
    def col(s): return s.at("col", "Color")
    def rgb(s):
        if not hasattr(s, "_rgb"): s._rgb = s("SeparateColor", None, i0=s.col()).outputs
        return s._rgb
    def off(s, k, vec=None): return s("VectorMath", dict(operation="ADD"), i0=s.P if vec is None else vec, i1=(k * 3.17, k * 1.31, k * 2.23)).outputs[0]
    def noise(s, w, detail=2.0, rough=.5, k=0, vec=None, dist=0.0): return s("TexNoise", None, Vector=s.off(k, vec), Scale=1 / w, Detail=detail, Roughness=rough, Distortion=dist).outputs[0]
    def vor(s, w, k=0, feature="F1", vec=None, rnd=1.0): return s("TexVoronoi", dict(feature=feature), Vector=s.off(k, vec), Scale=1 / w, Randomness=rnd)
    def warp(s, w, amt, k=0): nz = s("TexNoise", None, Vector=s.off(k), Scale=1 / w, Detail=2.0).outputs[1]; return s("VectorMath", dict(operation="MULTIPLY_ADD"), i0=s("VectorMath", dict(operation="SUBTRACT"), i0=nz, i1=(.5, .5, .5)).outputs[0], i1=(amt, amt, amt), i2=s.P).outputs[0]
    def ss(s, a, b, x, lo=0.0, hi=1.0): return s("MapRange", dict(interpolation_type="SMOOTHSTEP"), Value=x, From_Min=a, From_Max=b, To_Min=lo, To_Max=hi).outputs[0]
    def mul(s, *a):
        x = a[0]
        for b in a[1:]: x = s.math("MULTIPLY", x, b)
        return x
    def add(s, *a):
        x = a[0]
        for b in a[1:]: x = s.math("ADD", x, b)
        return x
    def mix(s, f, a, b, mode="MIX"):
        q = s("Mix", dict(data_type="RGBA", blend_type=mode)); s.put(q, "i0", f)
        for i, v in ((6, a), (7, b)): s.put(q, f"i{i}", v)
        return q.outputs[2]
    def scale(s, colr, f): return s("VectorMath", dict(operation="SCALE"), i0=colr, Scale=f).outputs[0]
    def bump(s, h, st=1.0, nrm=None):
        q = s("Bump", None, Height=h, Strength=st, Distance=1.0)
        if nrm is not None: s.put(q, "Normal", nrm)
        return q.outputs[0]
    def time(s):
        if not hasattr(s, "_t"):
            q = s("Value"); s._t = q.outputs[0]
            for f in (0, NF): q.outputs[0].default_value = f / FPS; q.outputs[0].keyframe_insert("default_value", frame=f)
            linear(s.t)
        return s._t
    def flick(s, k=0.0, rate=2.2, amt=.16): nz = s("TexNoise", dict(noise_dimensions="1D"), W=s.add(s.mul(s.time(), rate), k), Scale=1.0, Detail=2.0).outputs[0]; return s.add(1 - amt * .5, s.mul(nz, amt))
    def lights(s):
        """directions and strengths of the two lights we see mirrored: the moon and the church. The film's lamps are hidden from mirrors, so the shine is worked out here"""
        if not hasattr(s, "_l"):
            V = s.geo.outputs["Incoming"]; vm = lambda op, a, b: s("VectorMath", dict(operation=op), i0=a, i1=b); nz = lambda a: vm("NORMALIZE", a, (0, 0, 0)).outputs[0]; L1 = tuple(Vector((-.80, -.42, .52)).normalized()); E1 = s.ss(36.2, 43.0, s.time(), 1.25, .40)
            d = vm("SUBTRACT", LAMP, s.P).outputs[0]; dw = s("VectorTransform", dict(vector_type="VECTOR", convert_from="OBJECT", convert_to="WORLD"), i0=d).outputs[0]; r2 = s.math("MAXIMUM", vm("DOT_PRODUCT", d, d).outputs[1], .012); front = s.ss(-.02, .06, vm("DOT_PRODUCT", s.scale(d, -1.0), LDIR).outputs[1]); E2 = s.mul(s.math("DIVIDE", .15, r2), front, s.ss(TON + .10, TON + .50, s.time()), s.flick(9.1, 2.4, .12)); L2 = nz(dw)
            s._l = [(L1, E1, (.62, .76, 1.0), nz(vm("ADD", V, L1).outputs[0])), (L2, E2, (1.0, .10, .05), nz(vm("ADD", V, L2).outputs[0]))]
        return s._l
    def shine(s, sh, rough, f0, nrm, lim=9.0):
        """round highlight of a smooth skin (GGX), added on top"""
        a = s.math("MAXIMUM", s.math("MULTIPLY", rough, rough), .012); a2 = s.math("MULTIPLY", a, a); dot = lambda x, y: s("VectorMath", dict(operation="DOT_PRODUCT"), i0=x, i1=y).outputs[1]
        for L, E, colr, H in s.lights():
            d = s.math("MAXIMUM", dot(nrm, H), 0.0); q = s.add(s.mul(d, d, s.math("SUBTRACT", a2, 1.0)), 1.0); D = s.math("DIVIDE", a2, s.mul(q, q, 12.566)); k = s.math("MINIMUM", s.mul(D, E, f0, s.ss(.02, .30, dot(s.geo.outputs["Normal"], L))), lim); sh = s("AddShader", None, i0=sh, i1=s("Emission", None, Color=colr, Strength=k))
        return sh
    def glitter(s, sh, w, part, st, k=40):
        """flat faces of sugar grains: each cell has its own tilt and flashes when it mirrors a light into the eye"""
        v = s.vor(w, k); vm = lambda op, a, b: s("VectorMath", dict(operation=op), i0=a, i1=b); t = vm("SUBTRACT", v.outputs[1], (.5, .5, .5)).outputs[0]; n_ = vm("NORMALIZE", vm("ADD", s.geo.outputs["Normal"], s.scale(t, 1.7)).outputs[0], (0, 0, 0)).outputs[0]; dot_ = s.ss(.40, .26, s.add(v.outputs[0], s.mul(s.math("SUBTRACT", s.noise(w * .45, 1, .5, k + 3), .5), .5))); pk = s("TexWhiteNoise", None, Vector=v.outputs[1]).outputs[0]; on = s.mul(s.math("LESS_THAN", pk, part), s.add(.25, s.mul(pk, .75 / part)))
        for L, E, colr, H in s.lights(): sh = s("AddShader", None, i0=sh, i1=s("Emission", None, Color=[min(c * .7 + .3, 1) for c in colr], Strength=s.mul(s.ss(.978, .996, vm("DOT_PRODUCT", n_, H).outputs[1]), dot_, on, s.math("MINIMUM", E, 2.0), st)))
        return sh
    def fin(s, sh, dust=0.0, haze=.5, lo=.30, dcol=(.78, .78, .80), kdust=3, raw=False):
        """icing sugar on what looks up, then a little night air in front of far things"""
        if dust:
            z = s("SeparateXYZ", None, Vector=s.geo.outputs["Normal"]).outputs[2]; a = s.noise(.022, 3, .6, kdust); b = s.noise(.0035, 2, .7, kdust + 1)
            m = s.mul(s.ss(lo, lo + .55, s.add(z, s.mul(s.math("SUBTRACT", a, .5), .9))), s.ss(.30, .62, s.add(s.mul(b, .75), s.mul(a, .25)))); d = s("BsdfDiffuse", None, Color=dcol, Roughness=.8)
            sh = s("MixShader", None, Fac=s.mul(m, dust), i1=sh, i2=d)
        if raw: return sh
        if haze:
            y = s("SeparateXYZ", None, Vector=s.P).outputs[1]; h = s.ss(.05, .80, y, 0.0, haze * 1.2); sh = s("MixShader", None, Fac=h, i1=sh, i2=s("Emission", None, Color=(.10, .19, .48), Strength=.060))
        return s.out(sh)
LAMP, LDIR = (0, 0, 0), (0, -1, 0)
def lampat(p, d): global LAMP, LDIR; LAMP, LDIR = tuple(map(float, p)), tuple(map(float, d))
def P_(n, **kw): return n("BsdfPrincipled", None, **kw)
def PS(n, f0=.045, k=1.0, **kw):
    sh = P_(n, **kw); return n.shine(sh, kw["Roughness"], f0 * k, kw["Normal"])
def make():
    M = {}
    # ---- gingerbread
    n = G("gingerbread"); r = n.at("rnd"); e = n.at("e"); a = n.noise(.030, 4, .62, 1); f = n.noise(.0045, 3, .65, 2)
    base = n.ramp(n.add(n.mul(a, .75), n.mul(f, .25)), [(.30, (.20, .072, .021)), (.47, (.36, .150, .046)), (.64, (.54, .265, .095))])
    base = n.scale(base, n.add(.52, n.mul(r, .72))); toast = n.ss(.52, .74, n.noise(.055, 2, .5, 5)); base = n.mix(n.mul(toast, .60), base, (.115, .036, .012))
    en = n.add(e, n.mul(n.math("SUBTRACT", n.noise(.012, 3, .6, 4), .5), .007)); burn = n.ss(.0075, .0002, en); base = n.mix(n.mul(burn, .80), base, (.040, .0125, .0050))
    w = n.warp(.02, .010, 3); v1 = n.vor(.0088, 1).outputs[0]; pm = n.ss(.40, .55, n.noise(.016, 2, .5, 7)); pore = n.mul(n.ss(.30, .14, v1), pm); v2 = n.vor(.0042, 2).outputs[0]; pore2 = n.ss(.34, .12, v2)
    cr = n.vor(.034, 4, "DISTANCE_TO_EDGE", w).outputs[0]; cm = n.ss(.56, .64, n.noise(.05, 1, .5, 9)); crack = n.mul(n.ss(.028, .004, cr), cm)
    base = n.mix(n.mul(n.math("MAXIMUM", pore, crack), .78), base, (.030, .0095, .004)); base = n.mix(n.mul(pore2, .50), base, (.05, .017, .007))
    spk = n.ss(.71, .80, n.noise(.0028, 1, .5, 12)); base = n.mix(n.mul(spk, .5), base, (.50, .27, .11))
    h = n.add(n.mul(f, .0034), n.mul(n.noise(.0014, 2, .6, 11), .0005), n.mul(pore, -.0026), n.mul(pore2, -.0011), n.mul(crack, -.0022))
    M["ginger"] = n.fin(PS(n, Base_Color=base, Roughness=n.add(.62, n.mul(f, .3)), Specular_IOR_Level=.28, Normal=n.bump(h, .9)), dust=.62, lo=.42)
    # ---- royal icing
    def icing_mat(name, c0, c1, dust, sss=.55, rough=.36, useattr=False, lo=.35, vary=None):
        n = G(name); a = n.noise(.02, 3, .6, 2); c = n.mix(a, c0, c1); c = n.mix(n.ss(.35, 1.0, n.at("rnd")), c, vary) if vary else c; c = n.mix(1.0, c, n.col(), "MULTIPLY") if useattr else c; h = n.add(n.mul(n.noise(.005, 2, .5, 1), .0007), n.mul(n.noise(.0016, 2, .6, 5), .00022), n.mul(n.ss(.26, .10, n.vor(.007, 3).outputs[0]), n.ss(.55, .65, n.noise(.02, 1, .5, 8)), -.0010))
        sh = n.fin(PS(n, Base_Color=c, Roughness=n.add(rough - .06, n.mul(n.noise(.004, 2, .6, 9), .25)), Specular_IOR_Level=.42, Subsurface_Weight=sss, Subsurface_Radius=(1.0, .75, .6), Subsurface_Scale=.007, Normal=n.bump(h, .8)), dust=dust, lo=lo, dcol=(.84, .84, .86), raw=True); return n.fin(n.glitter(sh, .0030, .30, 1.5))
    M["icing"] = icing_mat("royal icing", (.80, .77, .71), (.88, .87, .85), .45)
    M["green"] = icing_mat("green icing", (.030, .105, .030), (.050, .140, .040), .95, .3, .42, lo=.05, vary=(.10, .19, .095))
    M["tint"] = icing_mat("coloured icing", (.90, .90, .90), (1, 1, 1), .25, .4, .34, True)
    # ---- icing sugar on the ground
    n = G("icing sugar"); st = n.at("e"); a = n.noise(.05, 4, .6, 1); f = n.noise(.006, 4, .7, 2); g = n.noise(.0016, 2, .7, 3); c = n.mix(a, (.74, .74, .75), (.86, .86, .87)); c = n.mix(n.mul(n.at("rnd"), .75), c, (.30, .15, .06))
    h = n.add(n.mul(f, n.math("SUBTRACT", .0042, n.mul(st, .0020))), n.mul(g, .0011), n.mul(n.ss(.35, .1, n.vor(.010, 6).outputs[0]), .0016)); body = P_(n, Base_Color=c, Roughness=.62, Specular_IOR_Level=.3, Subsurface_Weight=.35, Subsurface_Radius=(1.0, .8, .7), Subsurface_Scale=.006, Normal=n.bump(h, .85))
    M["sugar"] = n.fin(n.glitter(n.glitter(body, .0026, .60, 2.4), .0042, .30, 3.2, 51), haze=.5)
    # ---- sugar crystals, coarse
    n = G("sugar crystals"); M["crystal"] = n.fin(n("MixShader", None, Fac=.10, i1=n("MixShader", None, Fac=.45, i1=n("BsdfDiffuse", None, Color=n.col()), i2=n("BsdfTranslucent", None, Color=n.col())), i2=n("BsdfGlossy", None, Color=(1, 1, 1), Roughness=.12)), haze=.4)
    # ---- almonds: e is the distance from the rim
    n = G("almond"); e = n.at("e"); rim = n.ss(.0016, .0003, e); c = n.mix(n.noise(.006, 3, .6, 1), (.62, .42, .22), (.74, .57, .36)); c = n.scale(c, n.add(.62, n.mul(n.at("rnd"), .5))); c = n.mix(n.mul(rim, .9), c, (.16, .055, .018)); c = n.mix(n.mul(n.ss(.55, .8, n.noise(.013, 2, .5, 4)), .55), c, (.30, .125, .038))
    M["almond"] = n.fin(PS(n, Base_Color=c, Roughness=.45, Subsurface_Weight=.15, Subsurface_Scale=.003, Normal=n.bump(n.mul(n.noise(.0022, 2, .6, 5), .0006), .7)), dust=.55)
    # ---- butter biscuit
    n = G("biscuit"); e = n.at("e"); f = n.noise(.004, 3, .65, 2); c = n.mix(f, (.44, .24, .085), (.66, .43, .19)); c = n.mix(1.0, c, n.col(), "MULTIPLY"); c = n.mix(n.mul(n.ss(.0040, .0004, n.add(e, n.mul(n.math("SUBTRACT", n.noise(.009, 2, .6, 4), .5), .004))), .85), c, (.17, .062, .018)); po = n.ss(.32, .14, n.vor(.0045, 1).outputs[0])
    c = n.mix(n.mul(po, .5), c, (.12, .045, .014)); M["biscuit"] = n.fin(P_(n, Base_Color=c, Roughness=.68, Specular_IOR_Level=.3, Normal=n.bump(n.add(n.mul(f, .0013), n.mul(po, -.0010)), .9)), dust=.55)
    # ---- hard candy, liquorice, pretzel: colour from the mesh
    n = G("candy"); M["candy"] = n.fin(PS(n, Base_Color=n.col(), Roughness=n.add(.13, n.mul(n.noise(.02, 3, .6, 2), .28)), Specular_IOR_Level=.55, Subsurface_Weight=.25, Subsurface_Scale=.004, Coat_Weight=.35, Coat_Roughness=.12, Normal=n.bump(n.mul(n.noise(.009, 2, .5, 1), .0008), .6)), dust=.55, lo=.5)
    # ---- matt coloured things (chocolate, fondant, cloth of fruit leather)
    n = G("matt"); f = n.noise(.004, 3, .6, 1); M["matt"] = n.fin(PS(n, Base_Color=n.scale(n.col(), n.add(.65, n.mul(f, .7))), Roughness=n.add(.38, n.mul(f, .3)), Specular_IOR_Level=.4, Normal=n.bump(n.add(n.mul(f, .0010), n.mul(n.noise(.03, 1, .5, 6), .002)), .7)), dust=.60)
    # ---- gumdrops: clear jelly under coarse sugar
    n = G("gumdrop"); v = n.vor(.0021, 1); cc = n("SeparateColor", None, i0=v.outputs[1]).outputs; grain = n.ss(.45, .25, v.outputs[0]); cov = n.mul(grain, n.ss(.25, .35, cc[1])); c = n.mix(n.mul(cov, .62), n.col(), (.85, .85, .87)); M["gum"] = n.fin(PS(n, Base_Color=c, Roughness=.28, Subsurface_Weight=.6, Subsurface_Scale=.008, Subsurface_Radius=(1, .8, .6), Normal=n.bump(n.mul(grain, .0011), 1.0)), dust=.35)
    # ---- cinnamon bark
    n = G("cinnamon"); f = n.noise(.006, 4, .7, 1); c = n.ramp(n.add(n.mul(f, .7), n.mul(n.at("rnd"), .3)), [(.25, (.065, .018, .006)), (.5, (.19, .062, .018)), (.75, (.34, .14, .048))]); M["cinnamon"] = n.fin(P_(n, Base_Color=c, Roughness=.75, Specular_IOR_Level=.25, Normal=n.bump(n.mul(f, .0024), .9)), dust=.5)
    # ---- baker's tin things
    n = G("tin"); f = n.noise(.012, 5, .7, 1); M["tin"] = n.fin(PS(n, .6, Base_Color=(.62, .61, .58), Metallic=1.0, Roughness=n.add(.16, n.mul(f, .35)), Normal=n.bump(n.mul(n.noise(.03, 2, .5, 3), .0015), .6)), dust=.5)
    n = G("gold leaf"); f = n.noise(.006, 4, .7, 1); M["gold"] = n.fin(PS(n, .5, Base_Color=(.78, .50, .16), Metallic=1.0, Roughness=n.add(.18, n.mul(f, .4)), Normal=n.bump(n.mul(f, .0012), .7)), dust=.3)
    # ---- boiled sugar windows. col = level, delay after the candle, heat of the spot; e = distance from the frame
    def pane(name, dark, glow, hot, k0, k1):
        n = G(name); lv, dl, ht = n.rgb()[0], n.rgb()[1], n.rgb()[2]; t = n.math("SUBTRACT", n.time(), n.add(dl, TON)); on = n.ss(0.0, .42, t); fl = n.flick(5.3, 2.6, .30); b = n.vor(.0085, 1); bd = b.outputs[0]; ring = n.mul(n.ss(.20, .27, bd), n.ss(.36, .28, bd)); inn = n.ss(.24, .16, bd); keep = n.ss(.50, .56, n("SeparateColor", None, i0=b.outputs[1]).outputs[0]); b2 = n.ss(.26, .12, n.vor(.0036, 7).outputs[0])
        sw = n.noise(.016, 3, .55, 3, dist=1.6); thick = n.add(.45, n.mul(sw, 1.1)); edge = n.ss(0.0, .0045, n.at("e"), .35, 1.0); pat = n.mul(thick, edge, n.add(1.0, n.mul(inn, keep, .65), n.mul(ring, keep, -.55), n.mul(b2, .28)))
        c = n.mix(n.ss(.15, 1.0, n.mul(ht, n.add(.5, sw))), glow, hot); em = n.mul(lv, on, fl, pat, n.add(k0, n.mul(ht, ht, k1))); hh = n.add(n.mul(sw, .0035), n.mul(inn, keep, .0012), n.mul(n.noise(.005, 1, .5, 6), .0004))
        return n.fin(PS(n, .05, .5, Base_Color=dark, Roughness=.16, Specular_IOR_Level=.7, Coat_Weight=.6, Coat_Roughness=.04, Subsurface_Weight=.2, Subsurface_Scale=.004, Emission_Color=c, Emission_Strength=em, Normal=n.bump(hh, .8)), haze=.3)
    M["red"] = pane("red boiled sugar", (.16, .004, .003), (1.0, .0035, .0015), (1.0, .050, .005), 0.21, 0.52); M["amber"] = pane("amber boiled sugar", (.10, .035, .006), (1.0, .185, .016), (1.0, .30, .040), 1.0, 1.9)
    # ---- frozen pond of clear sugar
    n = G("clear sugar ice"); v = n.vor(.012, 1); bub = n.mul(n.ss(.30, .20, v.outputs[0]), n.ss(.55, .6, n("SeparateColor", None, i0=v.outputs[1]).outputs[0])); cr = n.vor(.075, 2, "DISTANCE_TO_EDGE", n.warp(.03, .02, 5)).outputs[0]; ck = n.ss(.020, .002, cr); a = n.noise(.05, 4, .6, 3); c = n.mix(a, (.06, .16, .25), (.18, .34, .44)); c = n.mix(n.mul(bub, .55), c, (.55, .66, .72)); c = n.mix(n.mul(ck, .6), c, (.62, .72, .78)); fr = n.ss(.52, .72, n.noise(.03, 4, .65, 8)); c = n.mix(n.mul(fr, .55), c, (.70, .74, .78)); c = n.mix(n.mul(n.at("rnd"), .85), c, (.80, .82, .85))
    M["ice"] = n.fin(PS(n, Base_Color=c, Roughness=n.add(.05, n.mul(fr, .32), n.mul(n.at("rnd"), .4)), Specular_IOR_Level=.7, Subsurface_Weight=.4, Subsurface_Scale=.012, Subsurface_Radius=(.6, .9, 1.0), Normal=n.bump(n.add(n.mul(a, .0025), n.mul(ck, -.0010), n.mul(n.noise(.02, 2, .5, 4), .0010)), .5)), haze=.2)
    # ---- the cut cake. col = sponge, cream, chocolate; rnd = jam
    n = G("cake"); sp, cream, ch = n.rgb()[0], n.rgb()[1], n.rgb()[2]; f = n.noise(.007, 4, .7, 1); big = n.noise(.055, 3, .55, 11); jam, dry = n.math("MAXIMUM", n.at("rnd"), 0.0), n.math("MAXIMUM", n.mul(n.at("rnd"), -1.0), 0.0); vv = n.vor(.0072, 2); sz = n("SeparateColor", None, i0=vv.outputs[1]).outputs[0]; v2 = n.vor(.0040, 4).outputs[0]
    hol = n.math("MAXIMUM", n.ss(0.0, .10, n.math("SUBTRACT", n.mul(sz, .44), vv.outputs[0])), n.mul(n.ss(.34, .16, v2), .7)); up = n.mul(cream, n.math("SUBTRACT", 1.0, dry))
    c = n.mix(n.add(n.mul(f, .55), n.mul(big, .45)), (.70, .37, .11), (.97, .74, .38)); c = n.mix(n.mul(hol, .72), c, (.30, .125, .032)); c = n.mix(n.at("e"), c, (.105, .036, .013)); cr = n.mix(n.noise(.03, 3, .5, 7), (.80, .72, .56), (.90, .86, .77)); c = n.mix(cream, c, cr); gr = n.noise(.0034, 3, .7, 21); cl = n.vor(.011, 22).outputs[0]; c = n.mix(n.mul(dry, .85), c, n.mix(gr, (.80, .80, .82), (.93, .93, .93)))
    crumb = n.ss(.655, .70, n.noise(.0062, 1, .5, 24)); c = n.mix(n.mul(n.add(n.mul(dry, .9), n.mul(up, .8)), crumb), c, (.42, .22, .075)); nut = n.vor(.019, 31, vec=n.warp(.012, .004, 32)); nk = n.mul(n.ss(.34, .29, nut.outputs[0]), n.ss(.62, .66, n("SeparateColor", None, i0=nut.outputs[1]).outputs[1])); chc = n.mix(f, (.075, .027, .011), (.200, .080, .034)); c = n.mix(ch, c, chc); c = n.mix(n.mul(ch, nk), c, (.62, .40, .20)); c = n.mix(n.mul(n.ss(.8, 1.0, n.at("e")), nk, .8), c, (.60, .38, .18)); c = n.mix(jam, c, (.42, .006, .012))
    h = n.add(n.mul(sp, n.add(n.mul(f, .0016), n.mul(hol, -.0028))), n.mul(cream, n.noise(.02, 2, .5, 8), .003), n.mul(ch, n.noise(.012, 3, .6, 9), .002), n.mul(dry, n.add(n.mul(gr, .0016), n.mul(n.ss(.45, .05, cl), .0018)))); M["cake"] = n.out(P_(n, Base_Color=c, Roughness=n.add(n.mul(sp, .38), .34, n.mul(ch, -.10), n.mul(jam, -.26), n.mul(dry, .3)), Specular_IOR_Level=.4, Subsurface_Weight=n.add(.30, n.mul(cream, .35), n.mul(jam, .4)), Subsurface_Scale=.009, Subsurface_Radius=(1, .7, .45), Normal=n.bump(h, .8)))
    # ---- clear sugar icicles
    n = G("clear sugar"); f = n.noise(.006, 2, .5, 1); M["clear"] = n.fin(PS(n, .05, .8, Base_Color=(.93, .96, 1.0), Roughness=n.add(.04, n.mul(f, .12)), IOR=1.45, Transmission_Weight=.92, Specular_IOR_Level=.8, Normal=n.bump(n.mul(f, .0009), .6)), haze=.2)
    # ---- falling sugar
    n = G("falling sugar"); M["flake"] = n.out(n("MixShader", None, Fac=.35, i1=n("BsdfDiffuse", None, Color=(.88, .88, .9)), i2=n("BsdfTranslucent", None, Color=(.9, .9, .92)))); return M
def night(n, d):
    """out of focus: a dark kitchen with a window. d = direction from the centre"""
    x = n("SeparateXYZ", None, Vector=d).outputs; n_ = lambda op, a, b=0.0, c=False: n.math(op, a, b, c); ss = lambda a, b, v: n("MapRange", dict(interpolation_type="SMOOTHSTEP"), Value=v, From_Min=a, From_Max=b).outputs[0]
    az_ = n_("ARCTAN2", x[0], x[1]); el = n_("ARCSINE", x[2]); mul = lambda a, *b: a if not b else mul(n_("MULTIPLY", a, b[0]), *b[1:])
    up = n.ramp(x[2], [(.0, (.0075, .0130, .0300)), (.16, (.0078, .0145, .036)), (.45, (.0030, .0062, .0185)), (.9, (.0012, .0026, .0090))]); cur = [up]
    def plus(colr, f):
        q = n("Mix", dict(data_type="RGBA", blend_type="ADD")); n.put(q, "i0", 1.0); n.put(q, "i6", cur[0]); n.put(q, "i7", n("VectorMath", dict(operation="SCALE"), i0=colr, Scale=f).outputs[0]); cur[0] = q.outputs[2]
    def box(a0, a1, e0, e1, sft): return mul(ss(a0 - sft, a0 + sft, az_), ss(a1 + sft, a1 - sft, az_), ss(e0 - sft, e0 + sft, el), ss(e1 + sft, e1 - sft, el))
    sil = n_("SUBTRACT", 1.0, n_("MULTIPLY", n_("MAXIMUM", box(-.93, -.86, .0, .245, .016), n_("MAXIMUM", box(-.905, -.885, .2, .30, .012), box(-.64, -.55, .0, .205, .016))), .80))
    for i in range(2):
        for j in range(3): plus((.022, .046, .115), mul(box(-1.02 + i * .30, -.78 + i * .30, .13 + j * .235, .315 + j * .235, .042), .62 - .10 * j + .14 * i, sil))
    plus((.020, .040, .10), mul(ss(1.1, .1, n_("ABSOLUTE", n_("ADD", az_, .75))), ss(.9, .1, n_("ABSOLUTE", n_("SUBTRACT", el, .35))), .22))
    flat = n("CombineXYZ", None, i0=x[0], i1=0.0, i2=x[2]).outputs[0]      # seen from the front the discs stay round
    for a, e, r, cc, k in [(.62, .30, .052, (1, .50, .16), .10), (.80, .36, .060, (1, .42, .11), .075), (.47, .245, .040, (1, .60, .25), .055), (.98, .27, .066, (1, .36, .09), .060), (.70, .62, .046, (1, .55, .2), .035), (.30, .42, .034, (.75, .8, 1), .022), (1.12, .52, .055, (1, .5, .16), .040), (-.16, .50, .036, (1, .55, .22), .024), (.88, .165, .048, (1, .30, .07), .070), (-1.22, .28, .05, (1, .5, .2), .03), (.12, .235, .030, (1, .62, .3), .030)]:
        v = (math.sin(a) * math.cos(e), 0.0, math.sin(e)); dd = n("VectorMath", dict(operation="DISTANCE"), i0=n("VectorMath", dict(operation="MULTIPLY"), i0=n("VectorMath", dict(operation="SUBTRACT"), i0=flat, i1=v).outputs[0], i1=(1 + .75 * v[0] ** 2, 1.0, 1.0)).outputs[0], i1=(0, 0, 0)).outputs[1]; disc = ss(r * 1.55, r * .45, dd); ring = n_("ADD", .92, mul(ss(r * .55, r * .97, dd), .15)); plus(cc, mul(disc, ring, k))
    return cur[0], 1.0
