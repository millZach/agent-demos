"""Galaxies seen deep inside the blue of the giant's wings: pictures from sky.py laid at several depths under the scales, shifted by the angle we look from, so that they slide behind the wing like something far away."""


def inside(T, s, uv, cu, amount, facing, g, mirror, kind):
    P = T.v("SCALE", T.n("TexCoord", 3), scale=1000.0); I = T.v("NORMALIZE", T.n("VectorTransform", _set=dict(vector_type="VECTOR", convert_from="WORLD", convert_to="OBJECT"), Vector=g.outputs["Incoming"])); i = T.xyz(I); down = T.f("MAXIMUM", T.f("ABSOLUTE", i[2]), .22); shift = T.vec(T.f("DIVIDE", i[0], down), T.f("DIVIDE", i[1], down), 0.0)
    seed = {("F", False): (.10, .16), ("F", True): (.58, .33), ("H", False): (.30, .74), ("H", True): (.79, .87)}[(kind, mirror)]

    def layer(name, depth, size, off=(0, 0)):
        q = T.v("SUBTRACT", P, T.v("SCALE", shift, scale=depth)); q = T.v("ADD", T.v("SCALE", q, scale=1 / size), (seed[0] + off[0], seed[1] + off[1], 0)); d = T.img(name, q, True); d[0].node.extension = "REPEAT"; c = d[0]; return T.mix(1.0, c, c, "MULTIPLY")
    clouds = layer("deep_clouds.png", 26.0, 118.0); far = layer("deep_stars.png", 15.0, 96.0); near = layer("deep_stars.png", 5.0, 74.0, (.37, .21))
    light = T.v("ADD", T.v("MULTIPLY", clouds, (.95, 1.25, 1.75)), T.v("ADD", T.v("SCALE", far, scale=2.2), T.v("SCALE", near, scale=.55)))
    light = T.v("ADD", light, T.v("SCALE", (.006, .055, .42), scale=T.rng(facing, .15, .85, 1.0, .17, "SMOOTHSTEP")))          # the morpho's own blue glows behind the galaxies, most where we look along the wing
    # it fades towards the rim of the blue, shines through the scales (each a tiny window of its own brightness) and dies along the wing like the blue does
    scale = T.xyz(T.img(f"N_{kind}u.png", uv, True)[0])[2]; k = T.f("MULTIPLY", T.f("MULTIPLY", amount, T.rng(facing, .10, .55, .25, 1.0, "SMOOTHSTEP")), T.f("ADD", .35, T.f("MULTIPLY", scale, .75))); em = T.n("Emission", Color=light, Strength=T.f("MULTIPLY", k, 1.35)); T.m.cycles.emission_sampling = "NONE"
    deep = T.mixs(T.f("MULTIPLY", amount, .42), s, T.n("BsdfDiffuse", Color=(.001, .004, .03))); return T.add(deep, em)
