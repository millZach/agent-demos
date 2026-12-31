"""Her materials. Everything from nodes and from numbers painted on the points."""
import bpy, math, os, sys
import numpy as np
sys.path.insert(0, "/root/worlds/src/woman/handkit")
import kitmats
from kitmats import G
CACHE = "/root/worlds/cache/woman"


FINE = os.environ.get("WOMAN_SKIN", "fine") == "fine"       # the surface for the final at 2560x1440 (30 December): see NOTES.md, "finer skin"


def skin_hands(fine=FINE): return kitmats.skin("W_skin_hand" + "_fine" * fine, "woman_fine" if fine else "woman")
def nails(): return kitmats.nail("W_nailm", "girl")


def skin_face(fine=FINE, **o):
    """attributes: rest (mm in head space), z1 = (blood, lips, hair shadow), z2 = (oil, dark ring, inside of the mouth)
    fine: o = top (share of the light that comes back from the very surface instead of from inside: it keeps small shadows sharp), rel (unevenness of 1 to 5 mm), tone (blotches of 1 to 3 mm), glo (uneven gloss), scale (how deep light goes)"""
    k = dict(dict(top=.30, rel=1., tone=1., glo=1., scale=.00125) if fine else dict(top=0., rel=0., tone=0., glo=0., scale=.00125), **o)
    fine_ = bool(fine) and k["tone"] > 0; g = G("W_skin_face" + "_fine" * bool(fine)); mm = g.attr("rest"); red, lip, scalp = g.split(g.attr("z1"))[:3]; oil, ring, wet = g.split(g.attr("z2"))[:3]
    big, mid, fine = g.noise(mm, .045, 3), g.noise(mm, .19, 3), g.noise(mm, 1.3, 2); c = g.mix(g.ramp(big, .36, .66), (.500, .298, .205), (.440, .248, .165)); c = g.mix(g.ramp(mid, .32, .70, .30, 0), c, (.60, .36, .26)); c = g.mix(g.f("MULTIPLY", red, g.ramp(mid, .25, .7, .55, 1.0), clamp=True), c, (.545, .200, .140))
    c = g.mix(g.mul(ring, .55), c, (.30, .165, .13)); sp = g.cells(g.v("ADD", mm, g.v("SCALE", g.join(fine, mid, big), scale=1.6)), .16); c = g.mix(g.mul(g.ramp(sp, .20, .11), g.ramp(g.noise(mm, .07, 1), .48, .62), .55), c, (.205, .092, .050)); c = g.mix(g.ramp(fine, .35, .70, .14, 0), c, (.18, .070, .040), "MULTIPLY"); lipc = g.mix(g.ramp(fine, .3, .7), (.420, .135, .105), (.360, .100, .080)); c = g.mix(lip, c, lipc); c = g.mix(wet, c, (.210, .038, .030)); c = g.mix(g.mul(scalp, .90), c, (.040, .022, .015))
    warp = g.v("ADD", mm, g.v("SCALE", g.join(fine, mid, big), scale=1.2)); net = g.cells(warp, .85, "DISTANCE_TO_EDGE"); pore = g.ramp(g.cells(mm, .95), .17, .05); lines = g.noise(g.v("MULTIPLY", mm, (1.7, .5, .35)), 1.0, 3); h = g.add(g.mul(g.ramp(net, 0, .2), .000032), g.mul(pore, -.000055), g.mul(mid, .00008), g.mul(g.noise(mm, 3., 2), .000016), g.mul(g.sub(lines, .5), lip, .00035)); two = g.noise(g.v("ADD", mm, (13, 5, 41)), .46, 2)
    if k["rel"]: h = g.add(h, g.mul(g.sub(1.0, scalp), g.sub(1.0, lip), g.add(g.mul(mid, .00006), g.mul(two, .00006), g.mul(g.noise(g.v("ADD", mm, (3, 77, 9)), 1.1, 2), .000028)), k["rel"]))
    n = g.bump(h, strength=.9)
    if k["tone"]:                                          # pigment in soft clouds of 1 to 6 mm (stronger in some places), blood in small patches where there is much of it anyway, tiny freckles of uneven strength
        q1, q2, q3 = g.noise(g.v("ADD", mm, (61, 5, 23)), .16, 3), g.noise(g.v("ADD", mm, (7, 43, 11)), .42, 2), g.noise(g.v("ADD", mm, (29, 3, 71)), .95, 2); place = g.ramp(g.noise(g.v("ADD", mm, (5, 19, 2)), .05, 2), .36, .62, .45, 1.0)
        cloud = g.add(g.mul(q1, .50), g.mul(q2, .32), g.mul(q3, .18)); t_ = k["tone"]; c = g.mix(g.mul(g.ramp(cloud, .47, .66), place, t_), c, (.80, .66, .55), "MULTIPLY"); c = g.mix(g.mul(g.ramp(cloud, .50, .34), t_), c, (1.10, 1.16, 1.20), "MULTIPLY")
        c = g.mix(g.f("MULTIPLY", g.mul(g.ramp(g.add(g.mul(q2, .6), g.mul(q1, .4)), .60, .42), g.add(.16, g.mul(red, .75))), t_, clamp=True), c, (1.02, .78, .74), "MULTIPLY")
        s2 = g.cells(g.v("ADD", mm, g.v("SCALE", g.join(q3, q2, q1), scale=2.4)), .31); size = g.noise(g.v("ADD", mm, (3, 1, 88)), .13, 1); c = g.mix(g.mul(g.ramp(s2, g.mul(size, .50), g.mul(size, .14)), g.ramp(g.noise(g.v("ADD", mm, (17, 2, 9)), .06, 2), .46, .60), g.ramp(size, .38, .60, .15, .62), t_), c, (.66, .46, .34), "MULTIPLY")
    if fine_: c = g.mix(1.0, c, (1.035, 1.085, 1.13), "MULTIPLY")          # clouds and down take a little light, this gives it back: she keeps her tone
    c = g.mix(g.mul(pore, .25), c, (.26, .11, .07)); r = g.add(.47, g.mul(oil, -.13), g.mul(g.sub(mid, .5), .22), g.mul(g.sub(fine, .5), .12), g.mul(lip, -.08), g.mul(wet, -.26), g.mul(scalp, .2))
    if k["glo"]: r = g.add(r, g.mul(g.add(g.mul(g.sub(two, .5), .34), g.mul(g.sub(g.noise(mm, 2.1, 2), .5), .22)), k["glo"]))
    b = g.principled(Base_Color=c, Roughness=r, Normal=n, IOR=1.42, Subsurface_Weight=1.0 - k["top"], Subsurface_Radius=(2.9, 1.05, .52), Subsurface_Scale=k["scale"], Subsurface_Anisotropy=.75, Coat_Weight=g.f("ADD", g.mul(oil, .16), g.mul(wet, .8), clamp=True), Coat_Roughness=g.ramp(wet, 0, 1, .28, .08), Coat_IOR=1.38, Coat_Normal=n); b.subsurface_method = "RANDOM_WALK_SKIN"; g.put(b.inputs["Specular IOR Level"], g.ramp(scalp, 0, 1, .46, .15)); return g.done(b.outputs[0])


def _tile():
    i = bpy.data.images.get("W_jersey")
    if not i:
        a = np.load(f"{CACHE}/jersey.npy"); i = bpy.data.images.new("W_jersey", a.shape[1], a.shape[0], float_buffer=True, is_data=True); q = np.ones((*a.shape[:2], 4), np.float32); q[..., :3] = a; i.pixels.foreach_set(q.ravel()); i.pack()
    return i


WALE, ROW = .00098, .00072          # one stitch across and one row, metres


def jersey(base=(.205, .208, .214), name="W_jersey", spec=.03, sheen=.13, soft=.75, mott=1.0, lump=1.0):
    """mott, lump: what is still seen from two metres in a small picture: clouds of 3 to 8 mm in the colour, and the uneven raised surface of brushed cotton. spec, sheen: nearly no mirror, only a soft edge (satin before: .18, .32, .42, 0, 0)
    washed-out grey melange. Corner attribute UVMap in metres on the cut piece, points: worn (pilled places), rib (1 on cuffs and hem), seam (m to the nearest seam), stain"""
    g = G(name); uv = g.node("ShaderNodeUVMap", uv_map="UVMap").outputs[0]; u, v, _ = g.split(uv)[:3]; at = lambda k: g.node("ShaderNodeAttribute", attribute_name=k).outputs["Fac"]; seam, rib, worn, stain = at("seam"), at("rib"), at("worn"), at("stain"); mm = g.v("SCALE", uv, scale=1000.0)
    wob = g.v("SCALE", g.v("SUBTRACT", g.node("ShaderNodeTexNoise", {"Vector": mm, "Scale": .11, "Detail": 2.0}).outputs[1], (.5, .5, .5)), scale=.00075); q = g.v("ADD", uv, wob); t = g.node("ShaderNodeTexImage", {"Vector": g.v("MULTIPLY", q, (1 / (8 * WALE), 1 / (11 * ROW), 0))}, interpolation="Cubic"); t.image = _tile(); hgt, ins, num = g.split(t.outputs[0])[:3]
    # melange: single dark and light fibres that were spun in. They run with the yarn, that is across
    st = g.noise(g.v("MULTIPLY", mm, (.62, 2.5, 1)), 1.0, 3, .62); st2 = g.noise(g.v("MULTIPLY", g.v("ADD", mm, (31, 17, 0)), (.20, 1.9, 1)), 1.0, 2, .5); fl = g.noise(g.v("MULTIPLY", mm, (3.2, 7.5, 1)), 1.0, 2); big = g.noise(mm, .014, 3)
    k = g.add(.5, g.mul(g.sub(st, .5), 1.65), g.mul(g.sub(st2, .5), .95), g.mul(g.sub(fl, .5), .75), g.mul(g.sub(num, .5), .14), g.mul(g.sub(big, .5), .5)); lo, hi = tuple(a * .52 for a in base), tuple(a * 1.62 for a in base); c = g.mix(g.ramp(k, .12, .90, smooth=False), lo, hi); c = g.mix(g.mul(g.ramp(ins, .55, .0), .55), c, tuple(a * .22 for a in base)); c = g.mix(g.mul(worn, .35), c, tuple(a * 1.45 for a in base)); c = g.mix(g.mul(stain, .55), c, (.085, .060, .040))
    m1, m2 = g.noise(g.v("MULTIPLY", g.v("ADD", mm, (7, 91, 0)), (.17, .40, 1)), 1.0, 2, .6), g.noise(g.v("MULTIPLY", g.v("ADD", mm, (57, 13, 0)), (.42, .55, 1)), 1.0, 2, .55); cl = g.add(g.mul(g.sub(m1, .5), 1.5 * mott), g.mul(g.sub(m2, .5), 1.3 * mott)); c = g.mix(1.0, c, g.mix(g.ramp(cl, -.42, .42), (.66, .66, .66), (1.34, 1.34, 1.34)), "MULTIPLY")
    ph = g.f("SINE", g.mul(u, 6.28318 / .0052)); rb = g.mul(rib, g.ramp(ph, -.55, .45)); c = g.mix(g.mul(rib, g.ramp(ph, -.2, -.9, 0, .55)), c, tuple(a * .30 for a in base))
    sm = g.mul(seam, 1000.0); groove = g.gauss(sm, .55); band = g.mul(g.ramp(sm, 6.5, 5.4), g.ramp(sm, 0, .8)); vv = g.add(u, v); stitch = g.mul(g.add(g.gauss(g.sub(sm, 5.0), .32), g.gauss(g.sub(sm, 2.2), .32)), g.ramp(g.f("SINE", g.mul(vv, 6.28318 / .0029)), -.55, .0)); c = g.mix(g.mul(groove, .75), c, tuple(a * .18 for a in base)); c = g.mix(g.mul(stitch, .55, g.sub(1.0, rib)), c, tuple(a * 1.5 for a in base))
    pl = g.cells(g.v("ADD", mm, g.v("SCALE", g.join(fl, st, 0), scale=1.0)), .11); pill = g.mul(g.ramp(pl, .10, .045), g.ramp(g.noise(mm, .035, 2), .50, .64)); c = g.mix(g.mul(pill, .5), c, tuple(a * 1.7 for a in base))
    h = g.add(g.mul(hgt, .00026), g.mul(rb, .00085), g.mul(band, .00075, g.sub(1.0, rib)), g.mul(groove, -.0010), g.mul(stitch, .00035), g.mul(pill, .0005), g.mul(g.noise(mm, .09, 3), .0012), g.mul(fl, .00006), g.mul(m1, .00125 * lump), g.mul(m2, .00095 * lump)); b = g.principled(Base_Color=c, Roughness=1.0, Normal=g.bump(h, strength=.85), Sheen_Weight=sheen, Sheen_Roughness=soft, Sheen_Tint=(.9, .92, 1.0)); g.put(b.inputs["Specular IOR Level"], spec)
    if "Diffuse Roughness" in b.inputs: b.inputs["Diffuse Roughness"].default_value = .9          # wool and fleece throw light back flatly, not like chalk
    return g.done(b.outputs[0])


def fuzz(base=(.30, .30, .31)):
    g = G("W_fuzz"); b = g.node("ShaderNodeBsdfHairPrincipled", model="CHIANG", parametrization="COLOR"); g.put(b.inputs["Color"], base); b.inputs["Roughness"].default_value = .5; b.inputs["Radial Roughness"].default_value = .6; return g.done(b.outputs[0])


# her brown hair (melanin, red, roughness along and around, coat, how much lighter every fourth hair is). In the shadow it was a black hole at 8.3 s (lead, 30 December, 16:42); WOMAN_TONE=0 = as before
BROWN = (.46, .32, .34, .50, .2, .25) if os.environ.get("WOMAN_TONE", "1") == "1" else (.61, .32, .21, .34, .2, 0.)
def hair(name="W_hair", melanin=.61, red=.32, rough=.21, radial=.34, coat=.2, few=0.):
    """dark brown, from melanin; every hair a little different, locks lighter or darker, ends dry"""
    g = G(name); I = g.node("ShaderNodeHairInfo"); ran, s = I.outputs["Random"], I.outputs["Intercept"]; p = g.node("ShaderNodeNewGeometry").outputs["Position"]; n = g.noise(p, 90., 2); b = g.node("ShaderNodeBsdfHairPrincipled", model="CHIANG", parametrization="MELANIN"); g.put(b.inputs["Melanin"], g.add(melanin, g.mul(g.sub(ran, .5), .16), g.mul(g.sub(n, .5), -.22), g.mul(g.ramp(s, .45, 1.0), -.11), g.mul(g.ramp(g.f("FRACT", g.mul(ran, 7.31)), .62, .95), -few))); b.inputs["Melanin Redness"].default_value = red; g.put(b.inputs["Roughness"], g.add(rough, g.mul(ran, .10), g.mul(g.ramp(s, .4, 1), .08))); b.inputs["Radial Roughness"].default_value = radial; b.inputs["IOR"].default_value = 1.55; b.inputs["Coat"].default_value = coat; b.inputs["Offset"].default_value = math.radians(2.5); b.inputs["Random Roughness"].default_value = .25; return g.done(b.outputs[0])


def down(name="W_down", melanin=.07):
    """short pale hair of the skin: hardly any pigment, no gloss of its own"""
    g = G(name); b = g.node("ShaderNodeBsdfHairPrincipled", model="CHIANG", parametrization="MELANIN"); b.inputs["Melanin"].default_value = melanin; b.inputs["Melanin Redness"].default_value = .45; b.inputs["Roughness"].default_value = .38; b.inputs["Radial Roughness"].default_value = .5; b.inputs["IOR"].default_value = 1.55; b.inputs["Coat"].default_value = 0.; b.inputs["Random Roughness"].default_value = .3; return g.done(b.outputs[0])


def plain(name, col, rough=.5, metal=0., spec=.5, bump=None, **k):
    g = G(name); p = g.v("SCALE", g.node("ShaderNodeTexCoord").outputs["Object"], scale=1000.0); n = g.noise(p, .12, 4); f = g.noise(p, 1.1, 2); c = g.mix(g.ramp(n, .3, .7), tuple(a * .82 for a in col), tuple(a * 1.12 for a in col)); b = g.principled(Base_Color=c, Roughness=g.add(rough, g.mul(g.sub(n, .5), .25), g.mul(g.sub(f, .5), .10)), Metallic=metal, **k); g.put(b.inputs["Specular IOR Level"], spec)
    if bump: g.put(b.inputs["Normal"], g.bump(g.mul(f, bump), strength=.8))
    return g.done(b.outputs[0])


LENS = float(os.environ.get("WOMAN_LENS", ".10"))     # coated glasses: most light one side of a lens throws back, at any angle. 0 = plain glass as before 16:00 on 30 December
def glass():
    """her lenses. Plain glass seen from the side (7.7 to 8.3 s) mirrors her bright cheek almost completely and reads as a swollen nose; the coating of real glasses prevents that. Seen from the front both look the same"""
    g = G("W_glass"); lp = g.node("ShaderNodeLightPath"); k = g.f("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"]); tr = g.node("ShaderNodeBsdfTransparent", {"Color": (.97, .98, .975)})
    if LENS: fr = g.node("ShaderNodeFresnel", {"IOR": 1.5}); gl = g.node("ShaderNodeBsdfGlossy", {"Color": (1., 1., 1.), "Roughness": .0}); r = g.f("MULTIPLY", g.f("MINIMUM", fr.outputs[0], LENS), g.f("SUBTRACT", 1.0, k)); return g.done(g.node("ShaderNodeMixShader", {0: r, 1: tr.outputs[0], 2: gl.outputs[0]}).outputs[0])
    gl = g.node("ShaderNodeBsdfGlass", {"Color": (.985, .99, .985), "Roughness": .0, "IOR": 1.5})
    return g.done(g.node("ShaderNodeMixShader", {0: k, 1: gl.outputs[0], 2: tr.outputs[0]}).outputs[0])


def wood_chair():
    """beech under old grey-green paint, rubbed through on the edges and where one touches it"""
    g = G("W_chairm"); o = g.node("ShaderNodeTexCoord").outputs["Object"]; p = g.v("SCALE", o, scale=1000.0); pt = g.node("ShaderNodeNewGeometry").outputs["Pointiness"]; gr = g.noise(g.v("MULTIPLY", p, (.30, .30, .012)), 1.0, 4, .6); w = g.mix(g.ramp(gr, .3, .7), (.235, .125, .060), (.360, .215, .115)); n = g.noise(p, .035, 5, .62); n2 = g.noise(p, .4, 3); wear = g.ramp(g.add(g.mul(pt, 3.2), g.mul(n, .75), g.mul(n2, .22)), 2.10, 2.22); paint = g.mix(g.ramp(n, .3, .7), (.115, .135, .118), (.150, .170, .148)); c = g.mix(wear, paint, w); c = g.mix(g.mul(g.ramp(n2, .55, .75), .35), c, (.04, .035, .028)); b = g.principled(Base_Color=c, Roughness=g.add(.42, g.mul(g.sub(n, .5), .35), g.mul(wear, .12)), Normal=g.bump(g.add(g.mul(wear, -.00018), g.mul(gr, .00006), g.mul(n2, .00005)), strength=.9)); return g.done(b.outputs[0])


def knit_dark(name, col, scale=1.0, rough=.85, ribs=0.0):
    """leggings and socks: fine dark knit by place in space (they stay out of focus or in the dark)"""
    g = G(name); p = g.v("SCALE", g.attr("rest"), scale=1000.0 / scale); n = g.noise(p, .05, 3); f = g.noise(p, 1.6, 2); x, y, z = g.split(p)[:3]; c = g.mix(g.ramp(n, .3, .7), tuple(a * .8 for a in col), tuple(a * 1.25 for a in col)); c = g.mix(g.ramp(f, .55, .8, 0, .4), c, tuple(a * 1.9 for a in col)); h = g.add(g.mul(f, .00016), g.mul(n, .0010)); b = g.principled(Base_Color=c, Roughness=rough, Normal=g.bump(h, strength=.7), Sheen_Weight=.25, Sheen_Roughness=.4); return g.done(b.outputs[0])
