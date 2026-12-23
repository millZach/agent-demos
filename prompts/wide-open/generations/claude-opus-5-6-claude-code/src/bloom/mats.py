"""Materials. Every one ends in a Principled BSDF. Textures come from tex.py and are packed."""
import bpy
from nodes import material

TEX = "/root/work/wideopen/bloom/tex"


def img(name):
    i = bpy.data.images.get(f"bloom_{name}") or bpy.data.images.load(f"{TEX}/{name}.png"); i.name = f"bloom_{name}"
    if not i.packed_file: i.pack()
    return i


def petal(name="bloom_petal", light=.68):
    m, n, put = material(name, Roughness=.42, IOR=1.42, Thin_Wall=True); uv, tint = n.attr("st_", "v"), n.attr("tint", "v"); h, s, v = tint.xyz
    c, _ = n.image(img("petals_c"), uv); ht, _ = n.image(img("petals_h"), uv, "Non-Color"); p = n.node("ShaderNodeNewGeometry"); sparkle = n.noise(uv, 900, 1)
    put(Base_Color=n.hsv(c, h + .5, s * 1.12, v), Subsurface_Weight=light, Subsurface_Radius=(1.0, 1.0, 1.0), Normal=n.bump(ht, .55, .0009), Sheen_Weight=.25, Sheen_Roughness=.45, Specular_IOR_Level=.38 + sparkle * .25, Roughness=.36 + sparkle * .18); return m


def leaf():
    m, n, put = material("bloom_leaf", IOR=1.45, Thin_Wall=True); q, tint = n.attr("st_", "v"), n.attr("tint", "v"); h, s, v = tint.xyz; x, y, k = q.xyz; uv = n.vec((k + .02 + x * .96) / 4, y * .98 + .01, 0)
    c, _ = n.image(img("leaves_c"), uv); ht, _ = n.image(img("leaves_h"), uv, "Non-Color"); put(Base_Color=n.hsv(c, h + .5, s * 1.1, v), Subsurface_Weight=.66, Subsurface_Radius=(1.0, 1.0, 1.0), Normal=n.bump(ht, .6, .0016), Roughness=.30 + ht * .16, Specular_IOR_Level=.5); return m


def stalk():
    m, n, put = material("bloom_stalk", Roughness=.40); q = n.attr("st_", "v"); f = n.noise(q, 60, 3); put(Base_Color=n.mix((.10, .20, .035), (.24, .16, .07), f.smooth(.42, .68)), Subsurface_Weight=.25, Subsurface_Scale=.003, Subsurface_Radius=(.6, 1.0, .3)); return m


def bark():
    from nodes import S
    m, n, put = material("bloom_bark"); uv, thin = n.attr("st_", "v"), n.attr("thin"); c, _ = n.image(img("bark_c"), uv); h, _ = n.image(img("bark_h"), uv, "Non-Color"); g = n.node("ShaderNodeNewGeometry"); P, Nn = S(n, g.outputs["Position"], "v"), S(n, g.outputs["Normal"], "v")
    fine, grain = n.noise(uv, 46, 4, .62), n.noise(uv * (90, 9, 1), 1.0, 4, .68); mossy = (n.noise(P, 5.5, 3, .6) + Nn.xyz[2] * .16 + h * -.10 + (n.attr("age") * .55).clamp(0, 1) * .34 - .34 - n.attr("bare") * .15).smooth(.48, .62) * (1 - thin * .7); young = n.mix((.060, .080, .022), (.13, .066, .034), n.noise(uv, 14, 3).smooth(.4, .6))
    crack = 1 - h.smooth(.05, .30); wet = n.noise(P * (1, 1, .35), 3.1, 3).smooth(.45, .7)
    col = c * (.40 + grain * .75) * (1 - wet * .35); col = n.mix(col, (.012, .008, .005), crack * .72); col = n.mix(col, young, thin * .75); col = n.mix(col, n.mix((.030, .060, .008), (.13, .19, .030), fine), mossy * .85 * (1 - crack * .6))
    put(Base_Color=col, Roughness=.60 + fine * .30 - wet * .22 + mossy * .15, Specular_IOR_Level=.36, Normal=n.bump(h * 1.0 + grain * .34 + mossy * fine * .5, 1.0, (1 - thin * .85) * .016)); return m


def moss():
    m, n, put = material("bloom_moss", Roughness=.55, Thin_Wall=True, Subsurface_Weight=.6, Subsurface_Radius=(1.0, 1.0, 1.0)); k = n.attr("tip"); r = n.node("ShaderNodeObjectInfo"); from nodes import S; w = S(n, r.outputs["Random"], "f"); put(Base_Color=n.hsv(n.mix((.060, .110, .012), (.30, .42, .055), k), .5 + (w - .5) * .05, 1.0, .75 + w * .5)); return m


def pollen():
    m, n, put = material("bloom_pollen", Base_Color=(.95, .62, .12), Roughness=.6, Subsurface_Weight=.6, Subsurface_Radius=(1, .7, .3), Subsurface_Scale=.002, Emission_Color=(1.0, .62, .16)); v = n.node("ShaderNodeValue"); v.name = "glow"; v.outputs[0].default_value = .25; put(Emission_Strength=v.outputs[0]); return m


def seed():
    m, n, put = material("bloom_seed", Roughness=.28, Specular_IOR_Level=.8, Thin_Wall=True, Subsurface_Weight=.55, Subsurface_Radius=(1, 1, 1), Emission_Color=(1.0, .88, .62)); k = n.attr("tip"); put(Base_Color=n.mix((.30, .14, .05), (.98, .95, .88), k.smooth(.2, .6))); v = n.node("ShaderNodeValue"); v.name = "glow"; v.outputs[0].default_value = .35; put(Emission_Strength=S_(n, v) * k); return m


def S_(n, node):
    from nodes import S
    return S(n, node.outputs[0], "f")


def scale():
    """A scale of the morpho: blue by its build, not by pigment: brighter and greener or more violet as it turns."""
    from nodes import S
    m, n, put = material("bloom_scale", Roughness=.26, Metallic=.85, Thin_Film_Thickness=0.0); x, y, _ = n.attr("st_", "v").xyz; w = n.node("ShaderNodeLayerWeight"); f = S(n, w.outputs["Facing"], "f"); rib = (x * 34).sin() * .5 + .5; put(Base_Color=n.mix(n.mix((.02, .22, .95), (.05, .62, .95), rib * .5), (.20, .07, .80), f.smooth(.25, .85)), Normal=n.bump(rib, .5, .0002), Emission_Color=(.02, .16, .9), Emission_Strength=.12); return m


def gold(): return material("bloom_drop", Base_Color=(1.0, .72, .28), Metallic=1.0, Roughness=.12, Emission_Color=(1.0, .55, .12), Emission_Strength=.35)[0]


def ray():
    """A shaft of sunlit dust: only light, no body. It spills over the rim of the opening (Value "hole" = tangent of the opening's half angle seen from our eyes), is
    brightest there and fades on its way down; soft to both sides, with grains of dust that drift down in it. Nothing in front of the open sky itself."""
    from nodes import S
    m, n, put = material("bloom_ray", Base_Color=(0, 0, 0), Roughness=1.0, Specular_IOR_Level=0.0); x, y, i = n.attr("st_", "v").xyz; amp, skip = n.attr("amp"), n.attr("air_skip")
    def val(name, v): q = n.node("ShaderNodeValue"); q.name = name; q.outputs[0].default_value = v; return S_(n, q)
    front, power, hole = val("front", 1.2), val("power", 1.0), val("hole", .2); g = n.node("ShaderNodeNewGeometry"); ix, iy, iz = S(n, g.outputs["Incoming"], "v").xyz
    off = (ix * ix + iy * iy).sqrt() / iz.abs().max(.05); past = off - hole; rim = past.smooth(-.02, .11); near = (past.max(0) * -3.0).exp()
    side = (x * x * -3.5).exp() * (1 - x * x).max(0) ** 1.5; lead = 1 - (past / (front.max(.01) * .9)).smooth(.35, 1.0); even = .75 + .5 * n.noise(n.vec(i, off * 3.0 - front * 1.2, i), 1.0, 1)
    dust = n.noise(n.vec(x * 9 + i * 3, y * 60 - front * 40, i), 1.0, 1).smooth(.66, .78) * 1.4; k = side * rim * (.10 + near) * lead * even * amp * power * (1 + dust) * skip.max(1)
    put(Emission_Color=n.mix((1.0, .40, .050), (1.0, .58, .15), near), Alpha=(k * .012).clamp(0, .05), Emission_Strength=48.0); return m


def straw():
    """Split straw like the maloca's mats, dyed with madder, indigo, turmeric, leaves and cochineal."""
    m, n, put = material("bloom_straw", Specular_IOR_Level=.5); x, y, i = n.attr("st", "v").xyz; d = n.attr("dye"); a = n.noise(n.vec(x * 5 + i * 200, y * 14, i * 9), 1.0, 3, .6); f = n.noise(n.vec(x * 22 + i * 90, y * 7, 0), 1.0, 2)
    raw = n.mix(n.mix((.33, .205, .085), (.60, .44, .225), (i * .5 + a * .6).smooth(.25, .7)), (.46, .33, .14), i * .4); pick = lambda at: 1 - n.ramp((d - at).abs(), .04, .06); col = raw
    for at, c in ((.2, (.42, .040, .018)), (.4, (.020, .060, .30)), (.6, (.80, .40, .030)), (.8, (.10, .23, .035)), (1.0, (.55, .025, .20))): col = n.mix(col, n.wrap(c) * (.62 + a * .5 + i * .3), pick(at))
    col = col * n.ramp(f, .3, .7, .74, 1.2, "LINEAR"); put(Base_Color=col, Roughness=.40 + a * .24, Normal=n.bump(f + a * .5, .5, .0004)); return m


def thread(): return material("bloom_thread", Base_Color=(.95, .55, .06), Roughness=.45, Subsurface_Weight=.3, Subsurface_Scale=.001)[0]


def silk():
    """A thread of light, warm like sun on spider silk: gold, a little rose, a breath of teal. kind_: 0 the soft glow round it, 1 the fine core, 2 stray hairs that catch the light here and there.
    Only light, no body; both ends dissolve (attribute fade). Value "run" = beats: on every beat a pulse leaves the heart."""
    m, n, put = material("bloom_silk", Base_Color=(0, 0, 0), Roughness=1.0, Specular_IOR_Level=0.0); u, x, kind, hue, own, fade = n.attr("u"), n.attr("side"), n.attr("kind_"), n.attr("hue"), n.attr("own"), n.attr("fade"); v = n.node("ShaderNodeValue"); v.name = "run"; b = S_(n, v)
    glow, core = (1 - kind).clamp(), 1 - (kind - 1).abs().min(1); hair = (1 - glow - core).max(0); tone = (u * .8 + hue - b * .03).fract()
    rosy, teal = tone.smooth(.20, .45) * (1 - tone.smooth(.55, .78)), tone.smooth(.80, .88) * (1 - tone.smooth(.90, .99)); col = n.mix(n.mix((1.0, .56, .15), (1.0, .30, .27), rosy * .75), (.50, .74, .50), teal * .45)
    d = (u * 2 - b).fract(); pulse = ((1 - d) * -13).exp() + (d * -45).exp(); soft = (x * x * -4.5).exp() * (1 - x * x).max(0) ** 2; ends = u.smooth(0, .16) * (1 - u.smooth(.84, 1.0)) * fade; flick = ((u * 7 + own * 5 - b * .4).sin() * .5 + .5) ** 3
    k = glow * soft * (.20 + pulse * .85) + core * (2.0 + pulse * 9.0) + hair * flick * (1.5 + pulse * 4.0); a = glow * soft * .03 + core * .16 + hair * flick * .12          # hardly any alpha: light adds to what is behind it and hides nothing, also when motion blur spreads it
    put(Emission_Color=n.mix(col, (1.0, .84, .56), core * (.10 + pulse * .60)), Alpha=(a * (.12 + ends * .88) * n.ramp(fade, 0, .3)).clamp(0, 1), Emission_Strength=(k / a.max(.0005)).min(90.0)); return m


def make(): return dict(petal=petal(), leaf=leaf(), stalk=stalk(), bark=bark(), moss=moss(), pollen=pollen(), seed=seed(), scale=scale(), gold=gold(), ray=ray(), straw=straw(), thread=thread(), silk=silk())
