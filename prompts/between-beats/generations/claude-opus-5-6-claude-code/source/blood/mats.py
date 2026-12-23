"""Materials for the blood stretch. Every material ends in haze(): with distance things sink into the glow of the tissue, brighter towards the window."""
import bpy
import numpy as np
import zoom


class T:
    """A few words for building node trees."""
    def __init__(s, tree):
        s.t = tree; s.n = tree.nodes; s.l = tree.links

    def node(s, kind, ins=(), out=0, **kw):
        n = s.n.new(kind)
        for k, v in kw.items():
            setattr(n, k, v)
        for k, v in (ins.items() if isinstance(ins, dict) else enumerate(ins)):
            s.put(n.inputs[k], v)
        return n if out is None else n.outputs[out]

    def put(s, sock, v):
        if v is None:
            return
        if isinstance(v, bpy.types.NodeSocket):
            s.l.new(v, sock)
        elif isinstance(v, (tuple, list)) and sock.type == "RGBA" and len(v) == 3:
            sock.default_value = (*v, 1)
        else:
            sock.default_value = v

    def m(s, op, a, b=None, c=None, clamp=False):
        return s.node("ShaderNodeMath", [a, b, c], operation=op, use_clamp=clamp)

    def v(s, op, a, b=None, out=0):
        return s.node("ShaderNodeVectorMath", [a, b], out=out, operation=op)

    def dot(s, a, b):
        return s.v("DOT_PRODUCT", a, b, out=1)

    def val(s, name, v):
        n = s.n.new("ShaderNodeValue"); n.name = n.label = name; n.outputs[0].default_value = v; return n.outputs[0]

    def att(s, name, out=2):
        return s.node("ShaderNodeAttribute", attribute_name=name, out=out)

    def ss(s, a, b, x):
        n = s.node("ShaderNodeMapRange", out=None, interpolation_type="SMOOTHSTEP", clamp=True); s.put(n.inputs[0], x); s.put(n.inputs[1], a); s.put(n.inputs[2], b); n.inputs[3].default_value = 0; n.inputs[4].default_value = 1; return n.outputs[0]

    def mix(s, f, a, b):
        n = s.n.new("ShaderNodeMix"); n.data_type = "RGBA"; s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return n.outputs[2]

    def mul(s, a, b):
        n = s.n.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = "MULTIPLY"; n.inputs[0].default_value = 1; s.put(n.inputs[6], a); s.put(n.inputs[7], b); return n.outputs[2]

    def msh(s, f, a, b):
        return s.node("ShaderNodeMixShader", [f, a, b])

    def add(s, a, b):
        return s.node("ShaderNodeAddShader", [a, b])

    def noise(s, p, scale, detail=2, out=0, rough=.5):
        return s.node("ShaderNodeTexNoise", {"Vector": p, "Scale": scale, "Detail": detail, "Roughness": rough}, out=out)

    def rgb(s, r, g, b):
        n = s.n.new("ShaderNodeCombineColor"); s.put(n.inputs[0], r); s.put(n.inputs[1], g); s.put(n.inputs[2], b); return n.outputs[0]


HAZE = dict(k=.006, dark=(.026, .004, .006), light=(.66, .25, .19))


def haze_group():
    g = bpy.data.node_groups.get("Haze")
    if g:
        return g
    g = bpy.data.node_groups.new("Haze", "ShaderNodeTree"); g.interface.new_socket("Shader", in_out="INPUT", socket_type="NodeSocketShader"); g.interface.new_socket("More", in_out="INPUT", socket_type="NodeSocketFloat"); g.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    t = T(g); i = t.node("NodeGroupInput", out=None); o = t.node("NodeGroupOutput", out=None); k = t.val("k", HAZE["k"]); far = t.m("MULTIPLY", t.node("ShaderNodeCameraData", out=1), k); f = t.m("SUBTRACT", 1, t.m("EXPONENT", t.m("MULTIPLY", far, -1)))
    d = t.v("SCALE", t.node("ShaderNodeNewGeometry", out=4)); d.node.inputs[3].default_value = -1; side = plainside = t.dot(d, (-.95, .50, 0)); soft = t.noise(d, 2.1, 2); side = t.m("ADD", side, t.m("MULTIPLY", t.m("SUBTRACT", soft, .5), .55))
    a, b = t.node("ShaderNodeRGB", out=None), t.node("ShaderNodeRGB", out=None); a.name, b.name = "dark", "light"; a.outputs[0].default_value = (*HAZE["dark"], 1); b.outputs[0].default_value = (*HAZE["light"], 1); col = t.mix(t.ss(-.75, .85, side), a.outputs[0], b.outputs[0]); col2 = t.mix(t.ss(-.75, .85, plainside), a.outputs[0], b.outputs[0])
    cam = t.node("ShaderNodeLightPath", out=0); amb = t.val("ambient", 1.0); dry = t.val("dry", 0.0); col2 = t.mix(dry, col2, (.40, .275, .195)); e = t.msh(cam, t.node("ShaderNodeEmission", [col2, amb]), t.node("ShaderNodeEmission", [col, 1.0])); lp = t.node("ShaderNodeLightPath", out=1);        # ambient: how much the haze lights other things
    f = t.m("MULTIPLY", t.m("MAXIMUM", f, i.outputs[1]), t.m("SUBTRACT", 1, lp)); z = t.node("ShaderNodeSeparateXYZ", [t.node("ShaderNodeNewGeometry", out=0)], out=2); clear = t.val("clear", 1.0); see = t.m("ADD", clear, t.m("MULTIPLY", t.m("SUBTRACT", 1, clear), t.ss(232, 352, z)))        # clear: how much of the light down in the shaft reaches us; the deeper, the darker
    t.put(o.inputs[0], t.msh(t.m("MULTIPLY", cam, t.m("SUBTRACT", 1, see)), t.msh(f, i.outputs[0], e), t.node("ShaderNodeEmission", [(.011, .0058, .0038), 1]))); return g


def new(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); m.cycles.emission_sampling = "NONE"; return m, T(m.node_tree)


def hz(t, sh, more=0.0):
    """Only on what we really see, never on the clear part of a surface: else every clear layer adds the whole haze again."""
    n = t.node("ShaderNodeGroup", out=None); n.node_tree = haze_group(); t.put(n.inputs[0], sh); t.put(n.inputs[1], more); return n.outputs[0]


def done(m, t, sh, haze=True, more=0.0):
    if haze:
        sh = hz(t, sh, more)
    t.put(t.node("ShaderNodeOutputMaterial", out=None).inputs[0], sh); return m


def quick(t, cheap, full):
    """The whole material only for what the camera sees; every ray that has bounced takes the cheap one, and a factor of exactly 0 or 1 skips the other side."""
    if "quick" in __import__("os").environ.get("BLOOD_OFF", ""):
        return full
    return t.msh(t.node("ShaderNodeLightPath", out=0), cheap, full)


def backdrop():
    m, t = new("backdrop"); return done(m, t, t.node("ShaderNodeEmission", [(0, 0, 0), 0]), more=1.0)


def red(deep=1.0, ruby=False):
    """A red cell: a soft matt disc, skin like fine wet suede. Dark at the thick rim; in the thin middle light passes through. 'thick' is the way through the cell along its axis.
    ruby: the cells in the thin tube lie in the brown shade of the tissue; there they need a clearer, deeper red of their own ('ruby' 0..1, faded out by the frame)."""
    m, t = new("ruby cell" if ruby else "red cell"); geo = t.node("ShaderNodeNewGeometry", out=None); cosv = t.m("ABSOLUTE", t.dot(t.att("axis", 1), geo.outputs[4])); thick = t.att("thick"); way = t.m("DIVIDE", thick, t.m("MAXIMUM", cosv, .5)); tone = t.att("tone"); q = t.att("rest", 1); full = t.ss(.85, 2.6, t.m("ADD", t.m("MULTIPLY", thick, .75), t.m("MULTIPLY", way, .25)))
    col = t.mix(full, t.mix(tone, (.375, .072, .070), (.465, .100, .096)), t.mix(tone, (.170, .009, .013), (.245, .014, .018))); back_ = t.mix(full, (.40, .078, .080), (.24, .011, .016))
    if ruby:
        u = t.val("ruby", 1.0); col = t.mix(u, col, t.mix(full, t.mix(tone, (.64, .15, .17), (.74, .19, .20)), t.mix(tone, (.47, .036, .066), (.59, .046, .078)))); back_ = t.mix(u, back_, t.mix(full, (.84, .19, .21), (.60, .043, .072)))
    col = t.mix(t.m("MULTIPLY", t.noise(q, 1.3, 5, rough=.7), .55), col, t.mul(col, (.62, .55, .55)))
    bump = t.node("ShaderNodeBump", {"Strength": .60, "Distance": .11, "Height": t.m("ADD", t.noise(q, 7, 4, rough=.65), t.m("MULTIPLY", t.noise(q, 1.6, 2), 1.4))})
    a = t.node("ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": .50, "IOR": 1.38, "Subsurface Weight": .35, "Subsurface Radius": (.8, .17, .14), "Subsurface Scale": .55, "Sheen Weight": .10, "Sheen Roughness": .4, "Normal": bump}); b = t.node("ShaderNodeBsdfTranslucent", [back_, bump])
    sh = hz(t, t.msh(.40, a, b)); ab = lambda s: t.m("EXPONENT", t.m("MULTIPLY", way, -s)); half = t.rgb(ab(.04), ab(.45), ab(.50)); sh = t.msh(t.m("MULTIPLY", t.m("SUBTRACT", 1, full), .22), sh, t.node("ShaderNodeBsdfTransparent", [half])); lp = t.node("ShaderNodeLightPath", out=1); return done(m, t, t.msh(lp, sh, t.node("ShaderNodeBsdfTransparent", [(.82, .75, .72)])), haze=False)


def fibre(name, col, thin):
    """Collagen: pale, wet, light passes through. A strand used to let 42 percent of the light through to what lies behind it, and every shadow ray had to go on through the whole felt.
    Now 60 percent of the strands stop the light and the others cast no shadow (scene.tissue): the same shade on average, but a shadow ray ends at the first strand."""
    m, t = new(name); p = t.node("ShaderNodeNewGeometry", out=0); c = t.mix(t.m("MULTIPLY", t.noise(p, .03, 2), 1.0), tuple(x * .72 for x in col), col); a = t.node("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .26, "IOR": 1.42, "Coat Weight": .5, "Coat Roughness": .14})
    b = t.node("ShaderNodeBsdfTranslucent", [t.mul(c, (1, .82, .74))]); sh = hz(t, t.msh(.5, a, b)); lp = t.node("ShaderNodeLightPath", out=1); tr = t.node("ShaderNodeBsdfTransparent", [(1, .93, .9)])
    return done(m, t, t.msh(lp, t.msh(thin, sh, tr), t.node("ShaderNodeBsdfTransparent", [(0, 0, 0)])), haze=False)


def film(name, col, clear, edge, cells=None, rough=.22, hole=False, wet_=.8, ruby=False):
    """Thin living walls (capillary, vessel, spindle cells): clear in the middle, denser where we look along them."""
    m, t = new(name); geo = t.node("ShaderNodeNewGeometry", out=None); face = t.m("ABSOLUTE", t.dot(geo.outputs[1], geo.outputs[4])); rim = t.m("POWER", t.m("SUBTRACT", 1, face), 2.2); q = t.att("rest", 1); n1 = t.noise(q, .22, 4); n2 = t.noise(q, 1.6, 3); nuc = t.att("nuc")
    bump = t.node("ShaderNodeBump", {"Strength": .35, "Distance": .5, "Height": t.m("ADD", n1, t.m("MULTIPLY", n2, .25))}); c = t.mix(t.ss(.35, .7, n1), tuple(x * .8 for x in col), col); c = t.mix(t.m("MULTIPLY", nuc, .55), c, (.50, .16, .17))
    if ruby:                                                       # less yellow while the cells inside are ruby
        c = t.mix(t.val("ruby", 1.0), c, t.mul(c, (.79, .73, .81)))
    a = t.node("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": rough, "IOR": 1.38, "Coat Weight": .4, "Coat Roughness": .1, "Normal": bump}); b = t.node("ShaderNodeBsdfTranslucent", [t.mul(c, (1, .74, .66)), bump]); sh = t.msh(.55, a, b)
    d = t.m("ADD", t.m("ADD", clear, t.m("MULTIPLY", rim, edge)), t.m("ADD", t.m("MULTIPLY", nuc, .35), t.m("MULTIPLY", t.m("SUBTRACT", n1, .5), .5)), clamp=True)
    if cells:
        a.node.inputs["Coat Weight"].default_value = 0; a.node.inputs["Specular IOR Level"].default_value = .15
        d = t.m("ADD", d, t.m("MULTIPLY", t.att("seam"), .45), clamp=True)
    lp = t.node("ShaderNodeLightPath", out=1); d = t.m("MULTIPLY", d, t.m("SUBTRACT", 1, t.m("MULTIPLY", lp, .7))); sh = t.msh(d, t.node("ShaderNodeBsdfTransparent", [(1, .95, .93)]), hz(t, sh)); wet = t.m("MULTIPLY", t.m("MULTIPLY", t.node("ShaderNodeFresnel", {"IOR": 1.45, "Normal": bump}), wet_), t.m("SUBTRACT", 1, lp)); gl = .13
    if cells:                                                      # the wide vessel: the window lies on its wet skin soft and broken up by the fine relief, never as a patch with an edge
        fine = t.noise(q, 1.1, 5, rough=.6); wet = t.m("MULTIPLY", wet, t.ss(.34, .68, t.m("ADD", t.m("MULTIPLY", fine, .6), t.m("MULTIPLY", t.noise(q, .32, 3), .4)))); gl = .32; bump = t.node("ShaderNodeBump", {"Strength": .55, "Distance": .30, "Height": t.m("ADD", fine, t.m("MULTIPLY", n1, .5))})
    return done(m, t, t.msh(wet, sh, hz(t, t.node("ShaderNodeBsdfAnisotropic", {"Color": (1, .95, .90), "Roughness": gl, "Normal": bump}))), haze=False)


def far_wall():
    m, t = new("far wall"); q = t.att("rest", 1); n1 = t.noise(q, .16, 4); n2 = t.noise(q, .9, 4); seam = t.att("seam"); c = t.mix(t.ss(.3, .72, n1), (.20, .030, .036), (.36, .085, .085)); c = t.mix(t.m("MULTIPLY", seam, .6), c, (.62, .26, .24)); c = t.mix(t.m("MULTIPLY", t.att("nuc"), .5), c, (.32, .07, .08))
    bump = t.node("ShaderNodeBump", {"Strength": .5, "Distance": .6, "Height": t.m("ADD", n1, t.m("MULTIPLY", n2, .3))}); sh = t.node("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .5, "Subsurface Weight": 1.0, "Subsurface Radius": (1.6, .5, .35), "Subsurface Scale": 1.0, "IOR": 1.36, "Coat Weight": .0, "Normal": bump}); c2 = t.mix(t.m("MULTIPLY", t.att("nuc"), .5), t.mix(t.m("MULTIPLY", seam, .6), (.28, .057, .060), (.62, .26, .24)), (.32, .07, .08)); return done(m, t, quick(t, t.node("ShaderNodeBsdfPrincipled", {"Base Color": c2, "Roughness": .5, "Subsurface Weight": 1.0, "Subsurface Radius": (1.6, .5, .35), "Subsurface Scale": 1.0, "IOR": 1.36}), sh))


def plate():
    """Dead cells of the skin's top: flat, dry, pale and a little yellow, light comes through them. The edge of every cell is darker, so each stays readable in the shade too."""
    m, t = new("dry plate"); q = t.att("rest", 1); tone = t.att("tone"); n1 = t.noise(q, .16, 4, rough=.6); c = t.mix(tone, (.55, .385, .28), (.86, .69, .54)); c = t.mix(t.ss(.35, .75, n1), c, t.mul(c, (.90, .84, .76))); c = t.mix(t.ss(.74, 1.0, t.att("edge")), c, t.mul(c, (.70, .61, .53)))
    bump = t.node("ShaderNodeBump", {"Strength": .45, "Distance": .8, "Height": t.noise(q, .45, 5, rough=.65)}); a = t.node("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .42, "IOR": 1.45, "Normal": bump}); b = t.node("ShaderNodeBsdfTranslucent", [t.mul(c, (1.0, .94, .84)), bump]); return done(m, t, t.msh(.42, a, b))


def stone():
    """Living cells of the skin: plump, wet, see-through, a soft darker kernel inside. Amber ivory above, rosier further down."""
    m, t = new("living cell"); geo = t.node("ShaderNodeNewGeometry", out=None); q = t.att("rest", 1); tone = t.att("tone"); down = t.att("down"); d = t.v("LENGTH", t.v("CROSS_PRODUCT", t.v("SUBTRACT", geo.outputs[0], t.att("mid", 1)), geo.outputs[4]), out=1); ker = t.m("SUBTRACT", 1, t.ss(1.6, 4.2, d))
    c = t.mix(down, t.mix(tone, (.68, .43, .30), (.80, .56, .42)), t.mix(tone, (.62, .27, .21), (.76, .39, .32))); c = t.mix(t.m("MULTIPLY", ker, .55), c, (.42, .13, .10)); c = t.mix(t.m("MULTIPLY", t.ss(.5, .72, t.noise(q, .5, 3)), .30), c, (.95, .74, .60))
    bump = t.node("ShaderNodeBump", {"Strength": .30, "Distance": .6, "Height": t.noise(q, .5, 4)}); a = t.node("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .30, "Subsurface Weight": 1.0, "Subsurface Radius": (1.0, .60, .44), "Subsurface Scale": 3.6, "IOR": 1.36, "Coat Weight": .28, "Coat Roughness": .12, "Normal": bump}); c2 = t.mix(down, t.mix(tone, (.68, .43, .30), (.80, .56, .42)), t.mix(tone, (.62, .27, .21), (.76, .39, .32))); return done(m, t, quick(t, t.node("ShaderNodeBsdfPrincipled", {"Base Color": c2, "Roughness": .30, "Subsurface Weight": 1.0, "Subsurface Radius": (1.0, .60, .44), "Subsurface Scale": 3.6, "IOR": 1.36, "Coat Weight": .28, "Coat Roughness": .12}), a))


def bed():
    """What lies behind the plates and cells of the shaft."""
    m, t = new("bed"); n = t.noise(t.att("rest", 1), .05, 4); return done(m, t, t.node("ShaderNodeBsdfPrincipled", {"Base Color": t.mix(n, (.22, .105, .065), (.46, .27, .175)), "Roughness": .5, "Subsurface Weight": .5, "Subsurface Radius": (1, .45, .3), "Subsurface Scale": 8.0}))


def white(blobs):
    """The white cell: warm ivory, wet, see-through. Its nucleus and grains are inside the shading: the look goes on along the line of sight through soft bodies in there."""
    m, t = new("white cell"); geo = t.node("ShaderNodeNewGeometry", out=None); P, I = geo.outputs[0], geo.outputs[4]; at = t.node("ShaderNodeAttribute", attribute_name="skin", out=None); sep = t.node("ShaderNodeSeparateColor", [at.outputs[0]], out=None); tip, r, ang = sep.outputs[0], sep.outputs[1], sep.outputs[2]; total = None
    for i, (c, s, k) in enumerate(blobs):
        o = t.node("ShaderNodeCombineXYZ", list(c), out=None); o.name = f"blob{i}"; d = t.v("LENGTH", t.v("CROSS_PRODUCT", t.v("SUBTRACT", P, o.outputs[0]), I), out=1); g = t.m("MULTIPLY", t.m("EXPONENT", t.m("MULTIPLY", t.m("POWER", t.m("DIVIDE", d, s), 2.6), -.7)), k); total = g if total is None else t.m("ADD", total, g)
    nuc = t.ss(.10, .85, total); grains = None; drift = t.node("ShaderNodeCombineXYZ", [0, 0, 0], out=None); drift.name = "drift"
    for depth, sc, lo, k in ((.45, 1.7, .20, .8), (1.0, 1.15, .24, 1.0), (1.9, .8, .30, .7)):
        q = t.v("SCALE", I); q.node.inputs[3].default_value = -depth; q = t.v("ADD", t.v("ADD", P, q), t.v("SCALE", drift.outputs[0])); q.node.inputs[1].links[0].from_node.inputs[3].default_value = 1 / (.6 + depth); vo = t.node("ShaderNodeTexVoronoi", {"Vector": q, "Scale": sc, "Randomness": 1.0}, out=None); size = t.node("ShaderNodeSeparateColor", [vo.outputs[1]], out=0)
        g = t.m("MULTIPLY", t.m("SUBTRACT", 1, t.ss(t.m("MULTIPLY", size, lo * .5), t.m("ADD", t.m("MULTIPLY", size, lo), .03), vo.outputs[0])), k); grains = g if grains is None else t.m("MAXIMUM", grains, g)
    n1 = t.noise(P, .55, 3); base = t.mix(t.ss(.3, .7, n1), (.71, .59, .46), (.85, .76, .63)); base = t.mix(t.m("MULTIPLY", nuc, .66), base, (.47, .38, .40)); inside = t.m("MULTIPLY", grains, t.m("SUBTRACT", 1, tip)); base = t.mix(t.m("MULTIPLY", inside, .30), base, (.60, .47, .36)); base = t.mix(t.m("MULTIPLY", tip, .75), base, (.97, .93, .85))
    bump = t.node("ShaderNodeBump", {"Strength": .32, "Distance": .06, "Height": t.m("ADD", t.noise(P, 5, 5, rough=.62), t.m("MULTIPLY", t.noise(P, 22, 4, rough=.6), .35))})
    a = t.node("ShaderNodeBsdfPrincipled", {"Base Color": base, "Roughness": .30, "Subsurface Weight": 1.0, "Subsurface Radius": (1.0, .84, .66), "Subsurface Scale": .36, "IOR": 1.38, "Coat Weight": .5, "Coat Roughness": .10, "Normal": bump}); b = t.node("ShaderNodeBsdfTranslucent", [t.mul(base, (1.0, .92, .82)), bump]); sh = t.msh(t.m("MULTIPLY", tip, .32), a, b)
    sh = hz(t, sh); thin = at.outputs[3]; band = t.m("MULTIPLY", t.m("ADD", t.m("SINE", t.m("MULTIPLY", t.noise(P, 1.6, 3), 34)), 1), .5)        # the film: clear, a wet gleam, the faintest bands where it is thicker
    veil = t.msh(t.m("ADD", .05, t.m("MULTIPLY", band, .09)), t.node("ShaderNodeBsdfTransparent", [(1, .985, .965)]), b); veil = t.msh(t.m("MULTIPLY", t.node("ShaderNodeFresnel", {"IOR": 1.34, "Normal": bump}), .9), veil, t.node("ShaderNodeBsdfAnisotropic", {"Color": (1, .95, .90), "Roughness": .09, "Normal": bump}))
    c2 = t.mix(t.m("MULTIPLY", tip, .75), (.765, .66, .53), (.97, .93, .85)); a2 = t.node("ShaderNodeBsdfPrincipled", {"Base Color": c2, "Roughness": .30, "Subsurface Weight": 1.0, "Subsurface Radius": (1.0, .84, .66), "Subsurface Scale": .36, "IOR": 1.38, "Coat Weight": .5, "Coat Roughness": .10}); b2 = t.node("ShaderNodeBsdfTranslucent", [t.mul(c2, (1.0, .92, .82))])
    low = t.msh(t.m("MULTIPLY", thin, .97), hz(t, t.msh(t.m("MULTIPLY", tip, .32), a2, b2)), t.msh(.10, t.node("ShaderNodeBsdfTransparent", [(.97, .955, .935)]), b2))          # the same soft body for rays that have bounced, only without grains, nucleus and relief
    return done(m, t, quick(t, low, t.msh(t.m("MULTIPLY", thin, .97), sh, veil)), haze=False)


def void():
    """Lies inside the white cell. Where we see it, the picture is empty, and the next place shows."""
    m, t = new("void"); return done(m, t, t.node("ShaderNodeHoldout"), haze=False)


def bubble():
    m, t = new("bubble"); f = t.node("ShaderNodeLayerWeight", {"Blend": .35}, out=1); a = t.node("ShaderNodeBsdfPrincipled", {"Base Color": (.93, .84, .73), "Roughness": .22, "Coat Weight": .6, "Coat Roughness": .08}); b = t.node("ShaderNodeBsdfTranslucent", [(.96, .86, .74)]); return done(m, t, t.msh(t.m("ADD", .22, t.m("MULTIPLY", f, .75), clamp=True), t.node("ShaderNodeBsdfTransparent", [(1, .97, .93)]), t.msh(.4, a, b)), haze=False)


def bead():
    m, t = new("protein"); c = t.mix(t.att("tone"), (.92, .76, .64), (.98, .91, .80)); a = t.node("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .28, "IOR": 1.4, "Coat Weight": .4, "Coat Roughness": .1}); return done(m, t, t.msh(.35, a, t.node("ShaderNodeBsdfTranslucent", [c])), haze=False)


def hairs():
    m, t = new("fine hairs"); a = t.node("ShaderNodeBsdfPrincipled", {"Base Color": (.96, .91, .84), "Roughness": .35, "IOR": 1.38}); b = t.node("ShaderNodeBsdfTranslucent", [(.97, .91, .82)]); return done(m, t, t.msh(.5, a, b))


def pale():
    m, t = new("platelet"); a = t.node("ShaderNodeBsdfPrincipled", {"Base Color": t.mix(t.ss(.4, .7, t.noise(t.att("rest", 1), .9, 4)), (.52, .27, .22), (.74, .50, .42)), "Roughness": .42, "Subsurface Weight": 1.0, "Subsurface Radius": (1, .5, .35), "Subsurface Scale": .4, "Coat Weight": .15, "Coat Roughness": .12}); return done(m, t, a)
