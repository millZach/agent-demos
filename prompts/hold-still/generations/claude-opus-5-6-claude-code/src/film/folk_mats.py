"""materials of the folk_ parts"""
import folk_lib as L


def horse():
    """short summer coat: nearly black browns with a long soft shine. rest and flow = place on the unposed horse and direction of the hair, so that nothing swims when the legs move"""
    m = L.M("folk_horse"); r, f = m.attr("rest"), m.attr("flow"); V = lambda op, a, b: m.n("ShaderNodeVectorMath", dict(operation=op), i0=a, i1=b); d = V("DOT_PRODUCT", r, f).outputs[1]; sc = m.n("ShaderNodeVectorMath", dict(operation="SCALE")); m.t.links.new(f, sc.inputs[0]); m.t.links.new(m.math("MULTIPLY", d, .90), sc.inputs["Scale"]); p = V("SUBTRACT", r, sc.outputs[0]).outputs[0]
    hair_, lock, big = m.noise(210, 3, .6, co=p), m.noise(52, 4, .6, co=p), m.noise(7, 4, .55, co=r); c = m.mix(m.map(lock, .32, .72, 0, .55), m.attr("col"), m.mix(1., m.attr("col"), (1.7, 1.55, 1.4), "MULTIPLY")); c = m.mix(m.map(big, .35, .7, 0, .45), c, m.mix(1., c, (.55, .55, .58), "MULTIPLY")); dust = m.noise(16, 6, .65, co=r); c = m.mix(m.map(dust, .52, .80, 0, .13), c, (.17, .12, .08)); c = m.mix(m.map(m.math("ADD", m.attr("mark", "Fac"), m.math("MULTIPLY", m.math("SUBTRACT", m.math("ADD", m.math("MULTIPLY", hair_, .5), m.math("MULTIPLY", lock, .5)), .5), 1.7)), .32, .72, 0, .93), c, m.mix(hair_, (.20, .17, .14), (.42, .38, .32)))
    bw = m.n("ShaderNodeRGBToBW", i0=c).outputs[0]; c = m.mix(m.map(bw, .06, .20, 1., 0.), c, m.mix(1., c, (1.38, 1.04, .78), "MULTIPLY")); z = m.n("ShaderNodeSeparateXYZ", i0=r).outputs[2]; ho = m.attr("hoof", "Fac"); horn = m.mix(m.map(m.noise(46, 5, .65, co=r), .35, .70), (.012, .0092, .0070), (.030, .0235, .0180)); horn = m.mix(m.map(bw, .16, .30, 0., .45), horn, (.095, .076, .060)); c = m.mix(ho, c, horn)          # a black coat is a very dark brown; the sky must not paint it blue
    low = m.math("MULTIPLY", m.map(z, .32, .0), m.map(m.noise(34, 6, .65, co=r), .28, .66, .25, 1.)); edge = m.math("MULTIPLY", m.map(z, .034, .004), m.map(m.noise(60, 5, .7, co=r), .30, .62, .2, 1.)); low = m.mix(ho, low, edge); c = m.mix(m.math("MULTIPLY", low, .30), c, (.150, .122, .096))          # grey dust of the road on hooves and pasterns
    ro = m.math("ADD", m.attr("rough", "Fac"), m.math("ADD", m.map(lock, .3, .7, .01, .13), m.map(big, .3, .7, .0, .12))); ro = m.math("ADD", ro, m.math("MULTIPLY", low, .25))
    m.set(Specular_Tint=(1., .74, .52)); m.set(Base_Color=c, Roughness=ro, Specular_IOR_Level=.30, Normal=m.bump(m.math("ADD", m.math("MULTIPLY", hair_, .0007), m.math("ADD", m.math("MULTIPLY", lock, .0022), m.math("MULTIPLY", m.noise(17, 3, .5, co=r), .0060))), 1.)); return m.m


def hair(name="folk_mane", col=(.012, .009, .007), tip=(.035, .022, .014)):
    """lock = 0..1 per strand: every lock has its own brown"""
    m = L.M(name); h = m.n("ShaderNodeHairInfo"); c = m.mix(m.map(h.outputs["Intercept"], .2, 1.), col, tip); c = m.mix(m.math("MULTIPLY", m.attr("lock", "Fac"), .75), c, m.mix(1., c, (2.4, 2.1, 1.8), "MULTIPLY")); m.set(Specular_Tint=(1., .78, .58)); m.set(Base_Color=c, Roughness=.48, Specular_IOR_Level=.36); return m.m


def leather(name="folk_leather", col=(.045, .021, .010), rough=.48, wear=.5, dirt=0.):
    m = L.M(name); n = m.noise(38, 6, .6); f = m.noise(420, 3); c = m.mix(m.map(n, .35, .75, 0, wear), col, tuple(x * 2.1 + .012 for x in col)); c = m.mix(m.map(m.noise(19, 6, .7), .42, .68, 0, dirt), c, (.060, .042, .026)) if dirt else c; m.set(Base_Color=c, Roughness=m.map(n, .3, .7, rough + .12, rough - .06), Specular_IOR_Level=.30, Normal=m.bump(m.math("ADD", m.math("MULTIPLY", n, .0012), m.math("MULTIPLY", f, .0004)), 1.)); return m.m


def metal(name, col, rough=.35):
    m = L.M(name); n = m.noise(60, 5); m.set(Base_Color=m.mix(m.map(n, .4, .7), col, tuple(x * .35 for x in col)), Metallic=1., Roughness=m.map(n, .3, .7, rough, rough + .25)); return m.m


def wool(name, col, edge=None, scale=1.):
    m = L.M(name); n = m.noise(14 * scale, 6, .6); f = m.noise(700, 2); c = m.mix(m.map(n, .3, .75, 0, .5), col, tuple(x * .62 for x in col))
    if edge: c = m.mix(m.attr("shade", "Fac"), edge, c)
    m.set(Base_Color=c, Roughness=.95, Sheen_Weight=.35, Sheen_Roughness=.5, Sheen_Tint=(.8, .75, .65), Normal=m.bump(m.math("ADD", m.math("MULTIPLY", n, .004), m.math("MULTIPLY", f, .0007)), 1.)); return m.m


def eye():
    m = L.M("folk_horse_eye"); m.set(Base_Color=(.010, .006, .004), Roughness=.17, Specular_IOR_Level=.30); return m.m


def tack():
    return dict(leather=leather(), brass=metal("folk_brass", (.27, .175, .070), .50), steel=metal("folk_steel", (.26, .25, .24), .45), blanket=wool("folk_blanket", (.070, .066, .046), (.135, .125, .095)), saddle=leather("folk_saddle", (.050, .024, .011), .45), webbing=wool("folk_webbing", (.16, .13, .085)), hood=leather("folk_hood", (.16, .088, .040), .55, .8), wood=leather("folk_wood", (.12, .07, .035), .7), eye=eye())


def skin(name, img, tan=1., gloss=.46, hair=(.03, .02, .012), spec=.45, mul=(.40, .345, .310), uneven=0.):
    """MakeHuman skin picture, weathered: tan darkens and reddens"""
    m = L.M(name); t = m.img(img, m.uv()); o = m.obj(); n = m.noise(45, 5, .6); hs = m.n("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = .80; m.t.links.new(t.outputs[0], hs.inputs["Color"]); c = m.mix(1., hs.outputs[0], tuple(x / tan for x in mul), "MULTIPLY"); c = m.mix(m.map(n, .35, .75, 0, .22), c, m.mix(1., c, (1.02, .84, .78), "MULTIPLY")); c = m.mix(m.map(m.noise(17, 4, .6), .40, .66, 0, uneven), c, m.mix(1., c, (.80, .62, .52), "MULTIPLY")) if uneven else c; c = m.mix(m.math("MULTIPLY", m.attr("flush", "Fac"), .42 + .35 * uneven), c, m.mix(1., c, (1.12, .66, .58), "MULTIPLY")); c = m.mix(m.math("MULTIPLY", m.attr("stub", "Fac"), .95), c, m.mix(1., c, (.52, .54, .60), "MULTIPLY")); c = m.mix(m.math("MULTIPLY", m.attr("scalp", "Fac"), .85), c, hair); m.set(Base_Color=c, Roughness=m.map(n, .3, .7, gloss + .08, gloss - .04), Specular_IOR_Level=spec, Subsurface_Weight=.06, Subsurface_Radius=(.010, .004, .002), Subsurface_Scale=1., Normal=m.bump(m.math("ADD", m.math("MULTIPLY", m.noise(380, 4, .6), .0007), m.math("MULTIPLY", n, .0012)), 1.)); return m.m


def cloth(name, col, dirt=(.20, .14, .09), dust=.25, fade=.35, weave=900., sheen=.12, rough=.92, crease=1., folds=0., over=None, wear=0.):
    """washed cotton or wool: faded on the ridges, darker in seams, dusty. Needs nothing but object coordinates"""
    m = L.M(name); o = m.obj(); g = m.n("ShaderNodeNewGeometry"); pt = m.map(g.outputs["Pointiness"], .46, .54); big = m.noise(5, 5, .6); mid = m.noise(42, 6, .62); c = m.mix(m.map(big, .32, .72, 0, fade), col, tuple(min(1, x * 1.45 + .008) for x in col)); c = m.mix(m.math("MULTIPLY", m.map(pt, .5, 1.), .30 * crease), c, tuple(min(1, x * 1.7 + .01) for x in col)); c = m.mix(m.math("MULTIPLY", m.map(pt, .45, 0.), .55 * crease), c, tuple(x * .42 for x in col)); c = m.mix(m.math("MULTIPLY", m.map(mid, .45, .8), dust), c, dirt); c = m.mix(m.math("MULTIPLY", m.attr("seam", "Fac"), .85), c, tuple(x * .25 for x in col))
    if wear: c = m.mix(m.math("MULTIPLY", m.map(m.attr("seam", "Fac"), 0., -1.), wear), c, tuple(min(1, x * 2.1 + .02) for x in col))          # seam < 0: rubbed edges of pockets and strip
    if over: c = m.mix(m.map(m.attr("over", "Fac"), -.0012, .0012), c, m.mix(m.map(big, .32, .72, 0, .5), over, tuple(x * 1.5 + .004 for x in over)))
    m.set(Base_Color=c, Roughness=rough, Sheen_Weight=sheen, Sheen_Roughness=.5, Specular_IOR_Level=.25, Normal=m.bump(rel(m, mid, weave, folds), 1.)); return m.m


def rel(m, mid, weave, folds):
    """relief of cloth: weave, wear and (folds, in metres) soft crossing creases"""
    h = m.math("ADD", m.math("MULTIPLY", mid, .0035), m.math("ADD", m.math("MULTIPLY", m.noise(weave, 2), .0005), m.math("MULTIPLY", m.noise(120, 3), .0010)))
    if folds:
        o = m.obj()
        for i, (rx, sc) in enumerate(((.75, (5., 5., 11.)), (-.95, (4.5, 4.5, 13.)))):
            q = m.n("ShaderNodeMapping"); q.inputs["Rotation"].default_value = (rx * .4, rx, .3 * i); q.inputs["Scale"].default_value = sc; m.t.links.new(o, q.inputs["Vector"]); n = m.noise(1., 2, .5, co=q.outputs[0]); r = m.math("ABSOLUTE", m.math("SUBTRACT", n, .5)); h = m.math("ADD", h, m.math("MULTIPLY", m.math("POWER", m.map(r, .16, 0., 0, 1), 1.6), folds))
    return h


def felt(name="folk_felt", col=(.215, .165, .105)):
    """edge = darker where the sweat comes through above the band"""
    m = L.M(name); n = m.noise(22, 6, .6); c = m.mix(m.map(n, .3, .75, 0, .6), col, tuple(x * .66 for x in col)); c = m.mix(m.map(m.noise(8, 3), .55, .8, 0, .35), c, (.10, .07, .045)); c = m.mix(m.math("MULTIPLY", m.map(m.attr("shade", "Fac"), .92, 1.), .6), c, tuple(x * .38 for x in col)); m.set(Base_Color=c, Roughness=.95, Sheen_Weight=.06, Sheen_Roughness=.45, Specular_IOR_Level=.15, Normal=m.bump(m.math("ADD", m.math("MULTIPLY", n, .002), m.math("MULTIPLY", m.noise(600, 2), .0005)), 1.)); return m.m


def eyeball(name="folk_eye", iris=(.06, .035, .018)):
    m = L.M(name); a = m.attr("iris", "Fac"); c = m.mix(m.map(a, 25.5, 28.), tuple(x * .45 for x in iris), (.12, .092, .078)); c = m.mix(m.map(a, 10., 11.5), (.003, .003, .003), c); m.set(Base_Color=c, Roughness=.16, Specular_IOR_Level=.35); return m.m


R = "/root/work/holdstill/folk/mh"


def skin_file(name):
    import glob
    f = [x for x in glob.glob(f"{R}/*/skins/{name}/*") if x.lower().endswith(("png", "jpg", "jpeg")) and not any(k in x.lower() for k in ("nrm", "spec", "norm", "bump"))]; return sorted(f, key=lambda x: "dif" not in x.lower())[0]


FACES = ["middleage_caucasian_male", "young_caucasian_male", "young_caucasian_male2", "young_caucasian_male", "young_caucasian_male2", "middleage_caucasian_male", "young_caucasian_male", "middleage_caucasian_male", "young_caucasian_male2"]


def army(k, man):
    """materials of one rider: every man's things have their own age"""
    import numpy as np
    r = np.random.default_rng(k); j = lambda c, a=.12: tuple(float(x * f) for x, f in zip(c, r.uniform(1 - a, 1 + a) * r.uniform(1 - a * .3, 1 + a * .3, 3))); t = tack(); s = j(man.get("shirt", (.088, .061, .034)), .16); dark = man.get("glove") == "dark"; hc = man.get("hc") or [(.050, .030, .017), (.030, .019, .012), (.085, .050, .026), (.038, .024, .014)][k % 4]
    t.update(horse=horse(), mane=hair(), manhair=hair(f"folk_hair_{k}", hc, tuple(x * 1.8 for x in hc)), browhair=hair(f"folk_brow_{k}", tuple(x * 1.7 + .006 for x in hc), tuple(x * 2.8 + .010 for x in hc)), shirt=cloth(f"folk_shirt_{k}", s, dust=r.uniform(.10, .25), fade=r.uniform(.25, .45), folds=.0034, **(dict(wear=.45, crease=1.5, sheen=.05, rough=.96) if "collar" in man and "face" not in man else {})), button=cloth("folk_button", (.20, .15, .09), dust=0, fade=0), breeches=cloth(f"folk_breeches_{k}", j((.130, .100, .058)), dust=r.uniform(.2, .4), folds=.0045), skin=skin(f"folk_skin_{k}", skin_file(man.get("face") or FACES[k - 1]), tan=man.get("tan") or float(r.uniform(.92, 1.15)), hair=hc, uneven=man.get("uneven", 0.), gloss=.56 if "face" not in man else .46, spec=.24 if "face" not in man else .38, mul=(.44, .325, .26) if "face" not in man else (.62, .56, .52)), eyeball=eyeball(), glove=leather(f"folk_glove_{k}", (.10, .06, .035) if dark else j((.23, .17, .10)), .78, .5, dirt=.65), canvas=cloth(f"folk_canvas_{k}", j((.23, .185, .12)), dirt=(.075, .052, .033), dust=.65), lace=cloth("folk_lace", (.10, .08, .05)), shoe=leather("folk_shoe", (.075, .032, .014), .45), webbelt=cloth("folk_belt", (.13, .11, .07)), felt=felt(f"folk_felt_{k}", j((.140, .100, .060), .12)), band=cloth("folk_band", (.075, .055, .033), dust=.05, fade=.1, sheen=.05), cord=cloth("folk_cord", (.15, .10, .035)), hoodlight=leather("folk_hoodlight", (.30, .25, .18), .6, .4), hood=leather(f"folk_hood_{k}", j((.115, .080, .050), .3), .55, .8)); return t


def plastic(name, col, rough=.32, dirt=.35):
    """scratched painted helmet"""
    m = L.M(name); n = m.noise(30, 6, .65); f = m.noise(9, 4); c = m.mix(m.map(n, .52, .8, 0, dirt), col, tuple(x * .45 + .02 for x in col)); c = m.mix(m.map(f, .55, .85, 0, dirt), c, (.16, .10, .06)); m.set(Base_Color=c, Roughness=m.map(n, .3, .75, rough, rough + .3), Specular_IOR_Level=.5, Normal=m.bump(m.math("MULTIPLY", n, .0005), 1.)); return m.m


def person(tag, seed, shirt, trousers, face="young_caucasian_male", hair_=(.018, .012, .008), helmet=None, glove=(.20, .13, .06), shoe=(.060, .030, .015), tan=1., dust=.25, felt_=(.30, .25, .16), cap=(.05, .06, .09), belt=(.02, .018, .016), braces=(.020, .016, .014), over=None, spec=.45, mul=(.40, .345, .310)):
    """materials of one person of any time"""
    import numpy as np
    r = np.random.default_rng(seed); t = tack(); t = {k: t[k] for k in ("leather", "brass", "steel", "wood")}; t.update(shirt=cloth(f"folk_{tag}_shirt", shirt, dust=dust * float(r.uniform(.8, 1.4)), fade=float(r.uniform(.2, .4)), folds=.003, over=over), trousers=cloth(f"folk_{tag}_trousers", trousers, dust=dust * .45 * float(r.uniform(.8, 1.5))), skin=skin(f"folk_{tag}_skin", skin_file(face), tan=tan, hair=hair_, spec=spec, mul=mul), eyeball=eyeball(), hair=hair(f"folk_{tag}_hair", hair_, tuple(x * 1.8 for x in hair_)), glove=leather(f"folk_{tag}_glove", glove, .72, .6), shoe=leather(f"folk_{tag}_shoe", shoe, .55, .7), belt=leather(f"folk_{tag}_belt", belt, .55), buckle=t["steel"], braces=cloth(f"folk_{tag}_braces", braces, dust=.1), felt=felt(f"folk_{tag}_felt", felt_), band=cloth(f"folk_{tag}_band", (.05, .04, .03), dust=.1), cord=cloth(f"folk_{tag}_cord", (.05, .04, .03), dust=.1), cap=cloth(f"folk_{tag}_cap", cap, dust=.1), goggle=cloth(f"folk_{tag}_goggle", (.30, .22, .12), dust=.3), helmet=plastic(f"folk_{tag}_helmet", helmet or (.6, .35, .03)))
    return t
