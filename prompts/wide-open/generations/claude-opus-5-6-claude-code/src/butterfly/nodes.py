"""Materials of the butterfly. Everything is an ordinary Cycles shader; nothing emits except the galaxies of the giant."""
import os
import bpy

ME = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(ME, "tex")


class Tree:
    """A small helper to write node trees as formulas."""
    def __init__(s, name):
        old = bpy.data.materials.get(name)
        if old:
            bpy.data.materials.remove(old)
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.t.nodes.new("ShaderNodeOutputMaterial")

    def n(s, kind, out=0, _set=None, **ins):
        d = s.t.nodes.new("ShaderNode" + kind)
        for k, v in (_set or {}).items():
            setattr(d, k, v)
        for k, v in ins.items():
            k = int(k[1:]) if k[0] == "i" and k[1:].isdigit() else k.replace("_", " "); s.put(d.inputs[k], v)
        return d if out is None else d.outputs[out]

    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            s.t.links.new(v, sock)
        elif v is not None:
            if sock.type == "RGBA" and not isinstance(v, (int, float)) and len(v) == 3:
                v = tuple(v) + (1,)
            sock.default_value = v

    def f(s, op, a, b=None, c=None, clamp=False):
        d = s.t.nodes.new("ShaderNodeMath"); d.operation = op; d.use_clamp = clamp
        for i, v in enumerate((a, b, c)):
            if v is not None:
                s.put(d.inputs[i], v)
        return d.outputs[0]

    def v(s, op, a, b=None, scale=None, out=0):
        d = s.t.nodes.new("ShaderNodeVectorMath"); d.operation = op; s.put(d.inputs[0], a)
        if b is not None:
            s.put(d.inputs[1], b)
        if scale is not None:
            s.put(d.inputs["Scale"], scale)
        return d.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else d.outputs[0]

    def mix(s, k, a, b, mode="MIX"):
        d = s.t.nodes.new("ShaderNodeMix"); d.data_type = "RGBA"; d.blend_type = mode; s.put(d.inputs[0], k); s.put(d.inputs[6], a); s.put(d.inputs[7], b); return d.outputs[2]

    def ramp(s, x, stops, mode="LINEAR"):
        d = s.t.nodes.new("ShaderNodeValToRGB"); s.put(d.inputs[0], x); c = d.color_ramp; c.interpolation = mode
        while len(c.elements) < len(stops):
            c.elements.new(.5)
        for e, (p, col) in zip(c.elements, sorted(stops)):
            e.position = p; e.color = (tuple(col) + (1,))[:4] if not isinstance(col, (int, float)) else (col, col, col, 1)
        return d.outputs[0]

    def rng(s, x, a, b, c, d, kind="LINEAR"):
        m = s.t.nodes.new("ShaderNodeMapRange"); m.interpolation_type = kind
        for i, v in enumerate((x, a, b, c, d)):
            s.put(m.inputs[i], v)
        return m.outputs[0]

    def xyz(s, v):
        d = s.t.nodes.new("ShaderNodeSeparateXYZ"); s.put(d.inputs[0], v); return d.outputs

    def vec(s, x, y, z):
        d = s.t.nodes.new("ShaderNodeCombineXYZ")
        for i, v in enumerate((x, y, z)):
            s.put(d.inputs[i], v)
        return d.outputs[0]

    def img(s, name, uv, data=False):
        d = s.t.nodes.new("ShaderNodeTexImage"); i = bpy.data.images.get(name) or bpy.data.images.load(f"{TEX}/{name}"); i.alpha_mode = "CHANNEL_PACKED"; i.colorspace_settings.name = "Non-Color" if data else "sRGB"
        d.image = i; d.extension = "EXTEND"; d.interpolation = "Linear"; s.put(d.inputs[0], uv); return d.outputs

    def mixs(s, k, a, b):
        d = s.t.nodes.new("ShaderNodeMixShader"); s.put(d.inputs[0], k); s.put(d.inputs[1], a); s.put(d.inputs[2], b); return d.outputs[0]

    def add(s, a, b):
        d = s.t.nodes.new("ShaderNodeAddShader"); s.put(d.inputs[0], a); s.put(d.inputs[1], b); return d.outputs[0]

    def end(s, shader):
        s.put(s.out.inputs[0], shader); return s.m


# how the blue changes with the angle we see it from: 1 = straight on, 0 = along the wing
BLUE = [(0.0, (.22, .035, .45)), (.14, (.20, .030, .80)), (.30, (.080, .045, 1.0)), (.50, (.010, .120, 1.0)), (.74, (.001, .250, 1.0)), (1.0, (.001, .370, 1.0))]


def blue(T, amount, facing, N, tangent=None, rough=.40):
    """The structural blue: a broad metallic sheen off the ridges of the scales. It needs something bright to mirror, so it flares and dies as the wing turns."""
    col = T.mix(1.0, T.ramp(facing, BLUE), T.vec(amount, amount, amount), "MULTIPLY")
    tight = T.n("BsdfAnisotropic", _set=dict(distribution="MULTI_GGX"), Color=col, Roughness=rough, Anisotropy=.35 if tangent else 0, Normal=N, Tangent=tangent)
    wide = T.n("BsdfAnisotropic", _set=dict(distribution="MULTI_GGX"), Color=col, Roughness=.78, Normal=N); soft = T.n("BsdfDiffuse", Color=T.mix(1.0, col, (.30, .34, .42), "MULTIPLY"), Normal=N)
    return T.mixs(.34, T.mixs(.42, tight, wide), soft)


def wing(name, mirror, giant=None):
    """name FR, FL, HR, HL: both sides of one wing, scale by scale. giant: a function that adds the galaxies."""
    T = Tree(f"butterfly_wing_{name}" + ("_giant" if giant else "")); uv = T.n("UVMap", _set=dict(uv_map="UVMap")); g = T.n("NewGeometry", None); back = g.outputs["Backfacing"]; k = name[0]
    cu, cl, nu, nl = T.img(f"C_{name}u.png", uv), T.img(f"C_{name}l.png", uv), T.img(f"N_{k}u.png", uv, True), T.img(f"N_{k}l.png", uv, True)
    rgb = T.mix(back, cu[0], cl[0]); nm = T.mix(back, nu[0], nl[0]); amount = T.f("MULTIPLY", cu[1], T.f("SUBTRACT", 1.0, back)); r = T.xyz(nm); shade = T.f("MULTIPLY", r[2], 1.085)
    sx = T.f("MULTIPLY", T.f("SUBTRACT", r[0], .5), -1.275 if mirror else 1.275); sy = T.f("MULTIPLY", T.f("SUBTRACT", r[1], .5), 1.275)
    bump = T.n("VectorTransform", _set=dict(vector_type="VECTOR", convert_from="OBJECT", convert_to="WORLD"), Vector=T.vec(sx, sy, 0.0)); bump = T.v("NORMALIZE", bump); size = T.f("SQRT", T.f("ADD", T.f("MULTIPLY", sx, sx), T.f("MULTIPLY", sy, sy)))
    N = T.v("NORMALIZE", T.v("ADD", g.outputs["Normal"], T.v("SCALE", bump, scale=T.f("MULTIPLY", size, 1.0))))
    Nb = T.v("NORMALIZE", T.v("ADD", g.outputs["Normal"], T.v("SCALE", bump, scale=T.f("MULTIPLY", size, .75)))); facing = T.f("ABSOLUTE", T.v("DOT_PRODUCT", g.outputs["Incoming"], Nb))
    pig = T.n("BsdfPrincipled", Base_Color=T.mix(1.0, rgb, T.vec(shade, shade, shade), "MULTIPLY"), Roughness=T.mix(back, (.74,) * 3, (.66,) * 3), Specular_IOR_Level=T.mix(back, (.10,) * 3, (.20,) * 3), Normal=N)
    tang = T.n("VectorTransform", _set=dict(vector_type="VECTOR", convert_from="OBJECT", convert_to="WORLD"), Vector=T.n("Attribute", 1, _set=dict(attribute_name="flow")))
    b = blue(T, T.f("MULTIPLY", 1.0, T.f("POWER", shade, .7)), facing, Nb, tang)
    front = T.mixs(T.f("MULTIPLY", amount, 1.0), pig, b)
    # sunlight through the wing: warm brown, stopped by the black border, whichever side we are on
    thin = T.f("ADD", T.f("MULTIPLY", cu[1], .75), .22); through = T.mix(1.0, T.mix(.5, cl[0], (.42, .22, .085)), T.vec(thin, thin, thin), "MULTIPLY"); trans = T.n("BsdfTranslucent", Color=T.mix(1.0, through, (2.0, 2.0, 2.0), "MULTIPLY"), Normal=N)
    s = T.mixs(T.f("ADD", T.f("MULTIPLY", back, .18), T.f("MULTIPLY", T.f("SUBTRACT", 1.0, back), T.f("SUBTRACT", .13, T.f("MULTIPLY", amount, .085)))), front, trans)
    if not giant:
        # lit = 1 (keyed by api.animate for the moment over our eyes): the light of the opening stands behind the wing. The brown turns to amber and honey, the blue of the other side comes through where the
        # brown is dark, and the eye spots are small lit windows: gold rings round blue panes
        lit = T.t.nodes.new("ShaderNodeValue"); lit.name = "lit"; lit.outputs[0].default_value = 0.0; lit = lit.outputs[0]; luma = T.v("DOT_PRODUCT", cl[0], (.35, .50, .15)); pane = T.rng(luma, .006, .018, 1.0, 0.0); ground = T.f("MULTIPLY", cu[1], T.rng(luma, .018, .045, .28, 0.0))
        amber = T.v("MINIMUM", T.v("ADD", T.v("MULTIPLY", cl[0], (2.9, 1.80, .36)), (.22, .062, .001)), (.98, .78, .20)); window = T.mix(T.f("MAXIMUM", pane, ground), amber, (.010, .20, .95)); rimdark = T.f("SUBTRACT", .95, T.f("MULTIPLY", cu[1], .20))
        glow = T.n("BsdfTranslucent", Color=T.v("SCALE", window, scale=rimdark), Normal=N); s = T.mixs(T.f("MULTIPLY", T.f("MULTIPLY", lit, back), .80), s, glow)
        s = T.mixs(T.f("MULTIPLY", T.f("MULTIPLY", lit, amount), .40), s, T.n("BsdfTranslucent", Color=(.008, .20, 1.0), Normal=N))          # and from the other side the blue is stained glass
    if giant:
        s = giant(T, s, uv, cu, amount, facing, g, mirror, k)
    return T.end(s)


def light(name="butterfly_light", glass=False, atlas="atlas.png"):
    """One cheap material for the thousands: atlas.png, both sides, wings and body (the body uses a dark corner of the atlas)."""
    T = Tree(name); uv = T.n("UVMap", _set=dict(uv_map="UVMap")); g = T.n("NewGeometry", None); back = g.outputs["Backfacing"]; body = T.n("Attribute", 2, _set=dict(attribute_name="body"))
    c = T.img(atlas, uv); d = T.img(atlas, T.v("ADD", uv, (.5, 0, 0))); u = T.mix(back, c[0], d[0]); amount = T.f("MULTIPLY", T.f("MULTIPLY", c[1], T.f("SUBTRACT", 1.0, back)), T.f("SUBTRACT", 1.0, body))
    u = T.mix(T.f("MULTIPLY", back, .62), u, (.004, .008, .03)) if glass else u; col = T.mix(body, u, (.012, .009, .008)); facing = T.f("ABSOLUTE", T.v("DOT_PRODUCT", g.outputs["Incoming"], g.outputs["Normal"])); pig = T.n("BsdfPrincipled", Base_Color=col, Roughness=.55, Specular_IOR_Level=.3); b = blue(T, 1.0, facing, None)
    s = T.mixs(amount, pig, b); wings = T.f("SUBTRACT", 1.0, body); warm = T.mix(1.0, T.mix(.5, d[0], (.42, .22, .085)), T.f("ADD", T.f("MULTIPLY", c[1], 1.5), .4), "MULTIPLY")
    if glass:    # the flock of the trip: sunlight and lamplight come through in blue, and the brown side has a blue breath over it
        warm = T.mix(c[1], T.mix(1.0, c[0], (1.4, 1.3, 1.2), "MULTIPLY"), (.035, .38, 1.0)); s = T.mixs(T.f("MULTIPLY", T.f("MULTIPLY", back, c[1]), .74), s, blue(T, 1.0, facing, None))
    trans = T.n("BsdfTranslucent", Color=warm); return T.end(T.mixs(T.f("MULTIPLY", .56 if glass else .20, wings), s, trans))


def plain():
    """The rest of the body."""
    out = {}
    T = Tree("butterfly_vein"); g = T.n("NewGeometry", None); out["vein"] = T.end(T.n("BsdfPrincipled", Base_Color=T.mix(g.outputs["Backfacing"], T.mix(T.rng(T.xyz(T.n("TexCoord", 1))[2], -.4, .4, 0, 1), (.090, .050, .026), (.010, .008, .009)), (.05, .03, .015)), Roughness=.72, Specular_IOR_Level=.12))
    T = Tree("butterfly_fringe"); out["fringe"] = T.end(T.n("BsdfPrincipled", Base_Color=(.012, .009, .008), Roughness=.6, Specular_IOR_Level=.3))
    T = Tree("butterfly_fringe_white"); out["fringe_white"] = T.end(T.n("BsdfPrincipled", Base_Color=(.40, .37, .32), Roughness=.7, Specular_IOR_Level=.3))
    T = Tree("butterfly_body"); o = T.n("TexCoord", None); up = T.xyz(o.outputs["Normal"])[2]; p = T.v("SCALE", o.outputs["Object"], scale=1000.0); sc = T.n("TexVoronoi", None, _set=dict(feature="F1"), Vector=T.v("MULTIPLY", p, (1, .55, 1)), Scale=5.5)
    tone = T.f("ADD", up, T.f("MULTIPLY", T.f("SUBTRACT", T.n("TexNoise", 0, Vector=p, Scale=.9, Detail=3.0), .5), .9)); col = T.ramp(T.rng(tone, -.75, .35, 0, 1), [(0, (.145, .085, .045)), (.45, (.060, .034, .019)), (.8, (.015, .010, .008)), (1, (.011, .009, .010))])
    col = T.mix(T.rng(sc.outputs[1], 0, 1, 0, .35), col, (.05, .035, .024)); h = T.n("Bump", Strength=.5, Distance=.00004, Height=T.f("ADD", T.f("MULTIPLY", sc.outputs[0], -1.0), T.f("MULTIPLY", T.xyz(sc.outputs[1])[0], .5)))
    out["body"] = T.end(T.n("BsdfPrincipled", Base_Color=col, Roughness=.5, Specular_IOR_Level=.4, Sheen_Weight=.15, Normal=h))
    T = Tree("butterfly_fur"); info = T.n("HairInfo", None); r = info.outputs["Random"]; along = info.outputs["Intercept"]; col = T.mix(along, T.ramp(r, [(0, (.006, .005, .005)), (.6, (.016, .011, .009)), (1, (.045, .030, .020))]), T.ramp(r, [(0, (.018, .016, .018)), (.7, (.050, .038, .030)), (1, (.13, .095, .065))]))
    out["fur"] = T.end(T.n("BsdfPrincipled", Base_Color=col, Roughness=.42, Specular_IOR_Level=.55))
    T = Tree("butterfly_eye"); p = T.v("SCALE", T.n("TexCoord", 3), scale=1000.0); vo = T.n("TexVoronoi", None, _set=dict(feature="F1"), Vector=p, Scale=11.0, Randomness=.25); lw = T.n("LayerWeight", 1, Blend=.4)
    out["eye"] = T.end(T.n("BsdfPrincipled", Base_Color=T.mix(lw, (.012, .005, .003), (.060, .026, .012)), Roughness=.22, Specular_IOR_Level=.6, Coat_Weight=.3, Coat_Roughness=.08, Normal=T.n("Bump", Strength=.6, Distance=.00002, Height=T.f("MULTIPLY", vo.outputs[0], -1.0))))
    T = Tree("butterfly_antenna"); y = T.xyz(T.n("TexCoord", 3))[1]; ring = T.f("PINGPONG", T.f("MULTIPLY", y, 1000.0), .35); club = T.rng(y, .021, .027, 0, 1)
    out["antenna"] = T.end(T.n("BsdfPrincipled", Base_Color=T.mix(club, T.mix(T.rng(ring, .24, .31, 0, 1), (.013, .009, .007), (.075, .058, .042)), (.030, .012, .006)), Roughness=.40))
    T = Tree("butterfly_leg"); o = T.n("TexCoord", None); up = T.xyz(o.outputs["Normal"])[2]; p = T.v("SCALE", o.outputs["Object"], scale=1000.0); no = T.n("TexNoise", 0, Vector=p, Scale=5.0, Detail=3.0)
    out["leg"] = T.end(T.n("BsdfPrincipled", Base_Color=T.mix(T.rng(T.f("ADD", up, T.f("SUBTRACT", no, .5)), -.6, .5, 0, 1), (.17, .105, .058), (.024, .015, .010)), Roughness=.38, Normal=T.n("Bump", Strength=.4, Distance=.00004, Height=no)))
    T = Tree("butterfly_tongue"); out["tongue"] = T.end(T.n("BsdfPrincipled", Base_Color=(.24, .085, .022), Roughness=.3, Subsurface_Weight=.2, Subsurface_Scale=.0004))
    return out
