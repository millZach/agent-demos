"""Blender half of the build: skin, eyes, mouth, hairs, materials, muscles as shape keys. Saves assets/face_<who>.blend with the collection "face_<who>".
  tools/b light face/build.py -- us
Everything hangs on the empty "face_<who>_root": origin = the middle between the eyes, x = the person's right, y = where the face looks, z = up."""
import os, sys
HERE = "/root/work/wideopen"; sys.path[:0] = [f"{HERE}/src", f"{HERE}/face"]
import bpy
import numpy as np
import mathutils
import look


class G:
    """a small helper to write shader nodes"""
    def __init__(s, tree):
        s.t = tree; s.n = tree.nodes; s.l = tree.links

    def node(s, kind, name=None, **k):
        n = s.n.new(kind)
        if name:
            n.name = n.label = name
        for a, b in k.items():
            setattr(n, a, b)
        return n

    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            s.l.new(v, sock)
        elif v is not None:
            sock.default_value = v

    def math(s, op, a, b=None, c=None, clamp=False):
        n = s.node("ShaderNodeMath", operation=op, use_clamp=clamp); s.put(n.inputs[0], a); s.put(n.inputs[1], b); s.put(n.inputs[2], c); return n.outputs[0]

    def mix(s, f, a, b, mode="MIX"):
        n = s.node("ShaderNodeMix", data_type="RGBA", blend_type=mode); s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return n.outputs[2]

    def ramp(s, f, a, b, c=0., d=1.):
        n = s.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); s.put(n.inputs[0], f); n.inputs[1].default_value, n.inputs[2].default_value, n.inputs[3].default_value, n.inputs[4].default_value = a, b, c, d; return n.outputs[0]

    def noise(s, vec, scale, detail=3, rough=.55):
        n = s.node("ShaderNodeTexNoise"); s.put(n.inputs["Vector"], vec); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail; n.inputs["Roughness"].default_value = rough; return n.outputs[0]

    def attr(s, name, kind="GEOMETRY"):
        return s.node("ShaderNodeAttribute", attribute_name=name, attribute_type=kind)


def material(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); g = G(m.node_tree); o = g.node("ShaderNodeOutputMaterial", "out"); b = g.node("ShaderNodeBsdfPrincipled", "Principled BSDF"); g.l.new(b.outputs[0], o.inputs[0]); return m, g, b


def picture(g, path, data=False, name=None):
    i = bpy.data.images.load(path, check_existing=True); i.colorspace_settings.name = "Non-Color" if data else "sRGB"; n = g.node("ShaderNodeTexImage", name, image=i, interpolation="Cubic" if data else "Linear"); return n


FAR = False                                                                 # True: for 1.6 m away. Coarser skin, maps of 2048, half the hairs (each thicker), no down


def skin(who):
    m, g, b = material(f"face_{who}_skin"); d = f"{HERE}/out/face/{who}" + ("_far" if FAR else ""); old = who == "stranger"
    c, r, k = picture(g, f"{d}_colour.png"), picture(g, f"{d}_relief.png", True), picture(g, f"{d}_mask.png", True); sr = g.node("ShaderNodeSeparateColor"); g.l.new(r.outputs[0], sr.inputs[0]); sk = g.node("ShaderNodeSeparateColor"); g.l.new(k.outputs[0], sk.inputs[0])
    ws = g.node("ShaderNodeValue", "smile_lines"); wb = g.node("ShaderNodeValue", "brow_lines"); ws.outputs[0].default_value = wb.outputs[0].default_value = 0
    h = g.math("SUBTRACT", sr.outputs[0], .5); h = g.math("ADD", h, g.math("MULTIPLY", g.math("SUBTRACT", sr.outputs[1], .5), ws.outputs[0])); h = g.math("ADD", h, g.math("MULTIPLY", g.math("SUBTRACT", sr.outputs[2], .5), wb.outputs[0]))
    rest = g.attr("rest"); vor = g.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE"); g.l.new(rest.outputs["Vector"], vor.inputs["Vector"]); vor.inputs["Scale"].default_value = 3.1; micro = g.math("MULTIPLY", g.math("MINIMUM", vor.outputs[0], .22), .012); micro = g.math("MULTIPLY", micro, g.math("SUBTRACT", 1, g.math("MULTIPLY", sk.outputs[1], .7)))
    h = g.math("ADD", g.math("MULTIPLY", h, 3.2 if who == "us" else 3.0 if FAR else 2.2), micro); bump = g.node("ShaderNodeBump"); bump.inputs["Strength"].default_value = 1.0; bump.inputs["Distance"].default_value = .001; g.l.new(h, bump.inputs["Height"]); g.l.new(bump.outputs[0], b.inputs["Normal"])
    ins = g.attr("inside").outputs["Fac"]; g.l.new(g.mix(ins, c.outputs[0], (.46, .115, .095, 1) if who == "us" else (.40, .105, .085, 1)), b.inputs["Base Color"]); ro = g.math("ADD", sk.outputs[0], g.math("MULTIPLY", g.math("SUBTRACT", g.noise(rest.outputs["Vector"], 1.3, 2), .5), .16)); g.l.new(ro, b.inputs["Roughness"])
    b.inputs["IOR"].default_value = 1.42; b.inputs["Specular IOR Level"].default_value = .72 if who == "us" else .5; b.subsurface_method = "RANDOM_WALK_SKIN"; b.inputs["Subsurface Weight"].default_value = 1.0; b.inputs["Subsurface Radius"].default_value = (1.0, .36, .17); g.l.new(g.math("MULTIPLY", g.math("ADD", sk.outputs[2], .45), .0012 if who == "us" else .0024), b.inputs["Subsurface Scale"]); b.inputs["Subsurface Anisotropy"].default_value = .75; b.inputs["Subsurface IOR"].default_value = 1.4
    g.l.new(g.math("MULTIPLY", sk.outputs[1], .75), b.inputs["Coat Weight"]); b.inputs["Coat Roughness"].default_value = .22; b.inputs["Coat IOR"].default_value = 1.38; g.l.new(bump.outputs[0], b.inputs["Coat Normal"]); return m


def white(who):
    """eyeball: white with fine vessels and a wet film, going over into a clear cornea"""
    K = 6.5 / 5.9 if who == "stranger" else 1.                               # his iris is a little larger (inside.LIMB)
    m, g, b = material(f"face_{who}_eye"); g.n["out"]; tc = g.node("ShaderNodeTexCoord"); s = g.node("ShaderNodeSeparateXYZ"); p = tc.outputs["Object"]; g.l.new(p, s.inputs[0]); x, y, z = s.outputs; rad = g.math("SQRT", g.math("ADD", g.math("MULTIPLY", x, x), g.math("MULTIPLY", z, z)))
    wob = g.math("MULTIPLY", g.math("SUBTRACT", g.noise(p, 420, 2), .5), .0006); clear = g.math("MULTIPLY", g.ramp(g.math("ADD", rad, wob), .00625 * K, .00535 * K), g.ramp(y, .002, .004))
    # vessels: thin wandering lines, thicker and redder towards the corners
    w = g.node("ShaderNodeVectorMath", operation="ADD"); nz = g.node("ShaderNodeTexNoise"); g.l.new(p, nz.inputs["Vector"]); nz.inputs["Scale"].default_value = 260; nz.inputs["Detail"].default_value = 4; sc = g.node("ShaderNodeVectorMath", operation="SCALE"); g.l.new(nz.outputs[1], sc.inputs[0]); sc.inputs[3].default_value = .0036; g.l.new(p, w.inputs[0]); g.l.new(sc.outputs[0], w.inputs[1])
    st = g.node("ShaderNodeVectorMath", operation="MULTIPLY"); g.l.new(w.outputs[0], st.inputs[0]); st.inputs[1].default_value = (.42, .42, 1.25); v = g.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE"); g.l.new(st.outputs[0], v.inputs["Vector"]); v.inputs["Scale"].default_value = 330
    side = g.ramp(rad, .0062, .0118); thin = g.ramp(v.outputs[0], .055, .0); patch = g.ramp(g.noise(p, 190, 2), .42, .68); vein = g.math("MULTIPLY", g.math("MULTIPLY", thin, patch), g.math("MULTIPLY", side, .62 if who == "us" else .85))
    base = g.mix(side, (.66, .63, .60, 1), (.63, .47, .41, 1)); base = g.mix(g.math("MULTIPLY", g.noise(p, 130, 2), .35), base, (.62, .52, .38, 1)); base = g.mix(vein, base, (.40, .055, .04, 1)); base = g.mix(g.ramp(rad, .0069 * K, .0058 * K), base, (.17, .14, .13, 1)); g.l.new(base, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .28; b.inputs["Subsurface Weight"].default_value = .5; b.inputs["Subsurface Radius"].default_value = (1, .5, .35); b.inputs["Subsurface Scale"].default_value = .0012; b.inputs["Coat Weight"].default_value = 1; b.inputs["Coat Roughness"].default_value = .02; b.inputs["Coat IOR"].default_value = 1.36
    bm = g.node("ShaderNodeBump"); bm.inputs["Distance"].default_value = .00012; bm.inputs["Strength"].default_value = .5; g.l.new(g.noise(p, 520, 3), bm.inputs["Height"]); g.l.new(bm.outputs[0], b.inputs["Normal"]); bc = g.node("ShaderNodeBump"); bc.inputs["Distance"].default_value = .00004; bc.inputs["Strength"].default_value = .5; g.l.new(g.noise(p, 300, 2), bc.inputs["Height"]); g.l.new(bc.outputs[0], b.inputs["Coat Normal"])
    gl = g.node("ShaderNodeBsdfPrincipled", "cornea"); gl.inputs["Base Color"].default_value = (1, 1, 1, 1); gl.inputs["Transmission Weight"].default_value = 1; gl.inputs["Roughness"].default_value = .0; gl.inputs["IOR"].default_value = 1.12 if FAR else 1.30 if who == "stranger" else 1.376; tr = g.node("ShaderNodeBsdfTransparent"); lp = g.node("ShaderNodeLightPath"); a = g.node("ShaderNodeMixShader"); g.l.new(g.math("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"]), a.inputs[0]); g.l.new(gl.outputs[0], a.inputs[1]); g.l.new(tr.outputs[0], a.inputs[2])
    e = g.node("ShaderNodeMixShader"); g.l.new(clear, e.inputs[0]); g.l.new(b.outputs[0], e.inputs[1]); g.l.new(a.outputs[0], e.inputs[2]); g.l.new(e.outputs[0], g.n["out"].inputs[0]); return m


def iris(who):
    m, g, b = material(f"face_{who}_iris"); t = g.attr("tone").outputs["Fac"]; n = g.node("ShaderNodeValToRGB"); g.l.new(t, n.inputs[0]); e = n.color_ramp.elements
    C = [(0, (.006, .003, .002)), (.25, (.022, .0080, .0030)), (.5, (.066, .0235, .0066)), (.75, (.165, .064, .0155)), (1, (.36, .155, .036))] if who == "us" else [(0, (.003, .002, .002)), (.25, (.034, .016, .006)), (.5, (.105, .050, .017)), (.75, (.21, .105, .036)), (1, (.34, .18, .065))] if FAR else [(0, (.004, .003, .003)), (.25, (.026, .014, .006)), (.5, (.084, .044, .016)), (.75, (.180, .098, .034)), (1, (.30, .175, .066))]
    e[0].position, e[0].color = C[0][0], (*C[0][1], 1); e[1].position, e[1].color = 1, (*C[-1][1], 1)
    for q, c in C[1:-1]:
        e.new(q).color = (*c, 1)
    c = n.outputs[0]
    if who == "us":                                                          # an amber ring round the pupil, a dark rim
        u = g.attr("out").outputs["Fac"]; ring = g.math("MULTIPLY", g.ramp(u, .10, .30), g.ramp(u, .56, .32)); c = g.mix(g.math("MULTIPLY", ring, .60), c, (.40, .165, .030, 1)); c = g.mix(g.math("MULTIPLY", ring, g.math("SUBTRACT", 1, t)), c, (.05, .018, .005, 1)); c = g.mix(g.ramp(u, .80, .97, 0, .93), c, (.010, .005, .004, 1))
    else:
        c = g.mix(g.ramp(g.attr("out").outputs["Fac"], *((.78, .96, 0, .92) if FAR else (.76, .96, 0, .92))), c, (.010, .006, .005, 1))
    g.l.new(c, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .55; b.inputs["Specular IOR Level"].default_value = .04; b.inputs["Subsurface Weight"].default_value = .15; b.inputs["Subsurface Scale"].default_value = .0004
    if FAR:                                                                    # under the lid it is dark; from 1.6 m his brown eyes read as black
        g.l.new(c, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = .22
    return m


def glint():
    m = bpy.data.materials.get("face_glint")
    if not m:
        m, g, b = material("face_glint"); lu = g.attr("lum").outputs["Fac"]; em = g.node("ShaderNodeEmission"); em.inputs[0].default_value = (1., .90, .74, 1); em.inputs[1].default_value = 3.0 if FAR else 1.8; tr = g.node("ShaderNodeBsdfTransparent"); x = g.node("ShaderNodeMixShader"); g.l.new(lu, x.inputs[0]); g.l.new(tr.outputs[0], x.inputs[1]); g.l.new(em.outputs[0], x.inputs[2]); g.l.new(x.outputs[0], g.n["out"].inputs[0])
    return m


def simple(name, col, rough, sss=0, scale=.002, coat=0, extra=None):
    m, g, b = material(name); b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Scale"].default_value = scale; b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .05
    if extra:
        extra(g, b)
    return m


def tooth(g, b):
    t = g.attr("tone").outputs["Fac"]; own = g.math("DIVIDE", g.math("FLOOR", t), 64.); t = g.math("FRACT", t); p = g.attr("rest").outputs["Vector"]; n = g.noise(p, .55, 3); c = g.mix(g.ramp(t, .0, .30), (.52, .50, .46, 1), (.63, .56, .44, 1)); c = g.mix(g.ramp(t, .45, 1.0), c, (.56, .43, .27, 1)); c = g.mix(g.math("MULTIPLY", n, .30), c, (.50, .42, .30, 1)); c = g.mix(g.math("MULTIPLY", own, .40), c, (.46, .37, .24, 1)); g.l.new(c, b.inputs["Base Color"]); b.inputs["Subsurface Radius"].default_value = (.8, .7, .55)
    if True:                                                               # his upper teeth stand in the shade of the lip and the smile read as a dark slit, most of all from 1.6 m
        c = g.mix(.55 if FAR else .40, c, (.80, .77, .70, 1)); sx = g.node("ShaderNodeSeparateXYZ"); g.l.new(p, sx.inputs[0]); c = g.mix(g.ramp(g.math("ABSOLUTE", sx.outputs[0]), 11., 24., 0, .70), c, (.20, .11, .08, 1)); c = g.mix(g.ramp(t, .35, .95, 0, .55), c, (.30, .16, .11, 1)); g.l.new(c, b.inputs["Base Color"]); g.l.new(c, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = .14 if FAR else .07
    bm = g.node("ShaderNodeBump"); bm.inputs["Distance"].default_value = .0001; bm.inputs["Strength"].default_value = .6; g.l.new(g.noise(p, 1.6, 3), bm.inputs["Height"]); g.l.new(bm.outputs[0], b.inputs["Normal"])


def young(g, b):
    """our teeth: whiter, each its own, glassy at the biting edge, warmer towards the gum"""
    t = g.attr("tone").outputs["Fac"]; own = g.math("DIVIDE", g.math("FLOOR", t), 64.); t = g.math("FRACT", t); p = g.attr("rest").outputs["Vector"]; n = g.noise(p, .55, 3); streak = g.noise(p, 1.7, 2); c = g.mix(g.ramp(t, .02, .26), (.53, .57, .61, 1), (.74, .74, .72, 1)); c = g.mix(g.ramp(t, .45, 1.0), c, (.66, .57, .45, 1)); c = g.mix(g.math("MULTIPLY", g.ramp(own, .15, .9), .42), c, (.60, .53, .43, 1)); c = g.mix(g.math("MULTIPLY", g.ramp(streak, .5, .8), .22), c, (.84, .84, .82, 1)); c = g.mix(g.math("MULTIPLY", n, .15), c, (.55, .48, .38, 1)); g.l.new(c, b.inputs["Base Color"]); b.inputs["Subsurface Radius"].default_value = (.8, .7, .55)
    g.l.new(g.ramp(t, .16, .0, 0, .45), b.inputs["Transmission Weight"]); b.inputs["IOR"].default_value = 1.6; bm = g.node("ShaderNodeBump"); bm.inputs["Distance"].default_value = .00012; bm.inputs["Strength"].default_value = .7; g.l.new(g.noise(p, 1.6, 3), bm.inputs["Height"]); g.l.new(bm.outputs[0], b.inputs["Normal"])


def gum(g, b):
    t = g.attr("tone").outputs["Fac"]; p = g.attr("rest").outputs["Vector"]; n = g.noise(p, .5, 3); c = g.mix(g.ramp(t, .0, .30), (.58, .25, .22, 1), (.46, .125, .11, 1)); c = g.mix(g.math("MULTIPLY", n, .5), c, (.36, .07, .07, 1)); g.l.new(c, b.inputs["Base Color"]); bm = g.node("ShaderNodeBump"); bm.inputs["Distance"].default_value = .0003; bm.inputs["Strength"].default_value = .5; g.l.new(g.noise(p, 1.5, 3), bm.inputs["Height"]); g.l.new(bm.outputs[0], b.inputs["Normal"]); g.l.new(bm.outputs[0], b.inputs["Coat Normal"])


def linen(who):
    """cream linen: threads of uneven thickness, thin enough for light to come through"""
    m, g, b = material(f"face_{who}_linen"); p = g.attr("rest").outputs["Vector"]; s = g.node("ShaderNodeSeparateXYZ"); g.l.new(p, s.inputs[0]); wob = g.math("MULTIPLY", g.math("SUBTRACT", g.noise(p, .25, 2), .5), 1.6); x = g.math("ADD", s.outputs[0], wob); y = g.math("ADD", s.outputs[1], g.math("MULTIPLY", s.outputs[2], .3))
    wx, wy = g.math("SINE", g.math("MULTIPLY", x, 9.0)), g.math("SINE", g.math("MULTIPLY", y, 9.0)); slub = g.noise(p, .9, 3); weave = g.math("ADD", g.math("MULTIPLY", g.math("MULTIPLY", wx, wy), .5), g.math("MULTIPLY", slub, 1.2)); bm = g.node("ShaderNodeBump"); bm.inputs["Distance"].default_value = .00022; bm.inputs["Strength"].default_value = .8; g.l.new(weave, bm.inputs["Height"]); g.l.new(bm.outputs[0], b.inputs["Normal"])
    c = g.mix(g.ramp(slub, .3, .75), (.66, .57, .43, 1), (.80, .73, .60, 1)); c = g.mix(g.math("MULTIPLY", g.noise(p, .02, 3), .35), c, (.58, .47, .33, 1)); g.l.new(c, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .85; b.inputs["Sheen Weight"].default_value = .25; b.inputs["Sheen Roughness"].default_value = .5; b.inputs["Subsurface Weight"].default_value = .35; b.inputs["Subsurface Radius"].default_value = (1, .85, .6); b.inputs["Subsurface Scale"].default_value = .004; return m


def wet(g, b):
    """the bead of water on our lower lid. Mirror light does not reach us through the brew, so the line of light on it is painted: where the bead faces us"""
    tears(g, b); o = g.n["out"].inputs[0]; geo = g.node("ShaderNodeNewGeometry"); vt = g.node("ShaderNodeVectorTransform", vector_type="NORMAL", convert_from="WORLD", convert_to="OBJECT"); g.l.new(geo.outputs["Normal"], vt.inputs[0]); dt = g.node("ShaderNodeVectorMath", operation="DOT_PRODUCT"); g.l.new(vt.outputs[0], dt.inputs[0]); dt.inputs[1].default_value = (0., .94, .34); p = g.node("ShaderNodeTexCoord").outputs["Object"]; k = g.math("MULTIPLY", g.ramp(dt.outputs["Value"], .78, .95), g.ramp(g.noise(p, 330, 2), .36, .62, .12, 1)); em = g.node("ShaderNodeEmission"); em.inputs[0].default_value = (1., .80, .52, 1); em.inputs[1].default_value = 1.5; m = g.node("ShaderNodeMixShader"); lp = g.node("ShaderNodeLightPath"); sz = g.node("ShaderNodeSeparateXYZ"); g.l.new(p, sz.inputs[0]); k = g.math("MULTIPLY", k, g.ramp(sz.outputs[2], .0002, -.0014)); k = g.math("MULTIPLY", k, g.math("SUBTRACT", 1, g.math("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"]))); g.l.new(k, m.inputs[0]); g.l.new(o.links[0].from_socket, m.inputs[1]); g.l.new(em.outputs[0], m.inputs[2]); g.l.new(m.outputs[0], o)


def tears(g, b):
    b.inputs["Transmission Weight"].default_value = 1; b.inputs["IOR"].default_value = 1.336; b.inputs["Roughness"].default_value = 0; tr = g.node("ShaderNodeBsdfTransparent"); lp = g.node("ShaderNodeLightPath"); a = g.node("ShaderNodeMixShader"); g.l.new(g.math("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"]), a.inputs[0]); g.l.new(b.outputs[0], a.inputs[1]); g.l.new(tr.outputs[0], a.inputs[2]); g.l.new(a.outputs[0], g.n["out"].inputs[0])


# how much light a hair swallows (red, green, blue) for tone 0 to 1
HAIR = {"us": dict(hair=[(0, (2.0, 3.2, 5.2)), (.55, (1.3, 2.2, 3.8)), (1, (.55, 1.05, 2.0))], brows=[(0, (4.0, 5.6, 7.5)), (1, (1.6, 2.6, 4.2))], lashes=[(0, (8, 10, 12)), (1, (6, 8, 10))], down=[(0, (.10, .17, .30)), (1, (.03, .06, .12))]),
        "stranger": dict(hair=[(0, (.84, 1.32, 2.25)), (.52, (.38, .64, 1.20)), (.66, (.12, .145, .18)), (1, (.05, .058, .07))], brows=[(0, (1.5, 2.2, 3.4)), (.7, (.80, 1.28, 2.1)), (1, (.08, .10, .13))], lashes=[(0, (5, 6.5, 8.5)), (1, (3.5, 5, 7))], down=[(0, (.10, .17, .30)), (1, (.03, .06, .12))], beard=[(0, (1.15, 1.75, 2.8)), (.42, (.55, .92, 1.6)), (.56, (.11, .135, .17)), (1, (.03, .036, .045))])}


def hairs(who, kind):
    m = bpy.data.materials.new(f"face_{who}_{kind}"); m.use_nodes = True; m.node_tree.nodes.clear(); g = G(m.node_tree); o = g.node("ShaderNodeOutputMaterial", "out"); b = g.node("ShaderNodeBsdfHairPrincipled", "hair", model="CHIANG", parametrization="COLOR"); t = g.attr("tone").outputs["Fac"]; n = g.node("ShaderNodeValToRGB"); g.l.new(t, n.inputs[0]); e = n.color_ramp.elements; C = [(q, tuple(float(np.exp(-5.87 * np.sqrt(v))) for v in c)) for q, c in HAIR[who][kind]]
    e[0].position, e[0].color = C[0][0], (*C[0][1], 1); e[1].position, e[1].color = C[-1][0], (*C[-1][1], 1)
    for q, c in C[1:-1]:
        e.new(q).color = (*c, 1)
    g.l.new(n.outputs[0], b.inputs["Color"]); b.inputs["Roughness"].default_value, b.inputs["Radial Roughness"].default_value = (.22, .26) if who == "stranger" and kind == "hair" else (.30, .32); b.inputs["Coat"].default_value = 0; b.inputs["IOR"].default_value = 1.45; b.inputs["Offset"].default_value = np.radians(2.5); b.inputs["Random Roughness"].default_value = .2; g.l.new(b.outputs[0], o.inputs[0]); return m


# ---------------------------------------------------------------- geometry
def mesh(name, v, f, mats, col, parent, smooth=True):
    me = bpy.data.meshes.new(name); v = np.asarray(v, "f4") / 1000; f = np.asarray(f); tri = f[:, 2] == f[:, 3]; n = np.where(tri, 3, 4); start = np.r_[0, np.cumsum(n)[:-1]]; loops = f.ravel()[~np.stack([0 * tri, 0 * tri, 0 * tri, tri], 1).astype(bool).ravel()]
    me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel()); me.loops.add(len(loops)); me.loops.foreach_set("vertex_index", loops.astype("i4")); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", start.astype("i4")); me.polygons.foreach_set("use_smooth", np.full(len(f), smooth)); me.update(calc_edges=True)
    for m in mats:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me); col.objects.link(o); o.parent = parent; return o


def attribute(o, name, val, kind="FLOAT", domain="POINT"):
    a = o.data.attributes.new(name, kind, domain); a.data.foreach_set("vector" if kind == "FLOAT_VECTOR" else "value", np.asarray(val).ravel())


def muscles(o, names, F, base):
    o.shape_key_add(name="Basis", from_mix=False)
    for k, d in zip(names, F):
        if np.abs(d).max() < .02:
            continue
        s = o.shape_key_add(name=str(k), from_mix=False); s.slider_min, s.slider_max = -1, 2; s.data.foreach_set("co", ((base + d) / 1000).astype("f4").ravel()); s.value = 0


def follow(skin):
    """node group: every hair goes where its point of the skin goes"""
    t = bpy.data.node_groups.new(skin.name + "_follow", "GeometryNodeTree"); t.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); t.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); N, L = t.nodes, t.links; i, o = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    ob = N.new("GeometryNodeObjectInfo"); ob.inputs[0].default_value = skin; ob.transform_space = "ORIGINAL"; at = N.new("GeometryNodeInputNamedAttribute"); at.data_type = "INT"; at.inputs[0].default_value = "on"; ps = N.new("GeometryNodeInputPosition"); sa = N.new("GeometryNodeSampleIndex"); sa.data_type = "FLOAT_VECTOR"; sa.domain = "POINT"; L.new(ob.outputs["Geometry"], sa.inputs["Geometry"]); L.new(ps.outputs[0], sa.inputs["Value"]); L.new(at.outputs[0], sa.inputs["Index"])
    rs = N.new("GeometryNodeInputNamedAttribute"); rs.data_type = "FLOAT_VECTOR"; rs.inputs[0].default_value = "from"; su = N.new("ShaderNodeVectorMath"); su.operation = "SUBTRACT"; L.new(sa.outputs[0], su.inputs[0]); L.new(rs.outputs[0], su.inputs[1]); se = N.new("GeometryNodeSetPosition"); L.new(i.outputs[0], se.inputs["Geometry"]); L.new(su.outputs[0], se.inputs["Offset"]); L.new(se.outputs[0], o.inputs[0]); return t


def curves(name, d, kind, mat, col, parent, skin, base, group):
    P, r, t, near = [d[f"h_{kind}_{q}"][::2 if FAR and kind in ("hair", "beard") else 1] for q in "prti"]; r = r * ((1.62 if kind == "hair" else 1.85) if FAR and kind in ("hair", "beard") else 1); n, k = P.shape[:2]; c = bpy.data.hair_curves.new(name); c.add_curves([k] * n); c.points.foreach_set("position", (P / 1000).astype("f4").ravel()); c.points.foreach_set("radius", (r / 1000).astype("f4").ravel()); c.materials.append(mat); o = bpy.data.objects.new(name, c); col.objects.link(o); o.parent = parent
    attribute(o, "tone", t.astype("f4"), "FLOAT", "CURVE"); attribute(o, "on", near.astype("i4"), "INT", "CURVE"); attribute(o, "from", (base[near] / 1000).astype("f4"), "FLOAT_VECTOR", "CURVE"); m = o.modifiers.new("follow", "NODES"); m.node_group = group; return o


def build(who):
    d = np.load(f"{HERE}/out/face/{who}{'_far' if FAR else ''}.npz"); s = bpy.context.scene; col = bpy.data.collections.new(f"face_{who}"); s.collection.children.link(col); root = bpy.data.objects.new(f"face_{who}_root", None); root.empty_display_size = .05; col.objects.link(root); pre = f"face_{who}_"; names = [str(k) for k in d["keys"]]
    V = d["skin_v"]; F = d["skin_f"]; sk = mesh(pre + "skin", V, F, [skin(who)], col, root); uv = sk.data.uv_layers.new(name="map"); uv.data.foreach_set("uv", d["skin_uv"].astype("f4").ravel()); attribute(sk, "rest", V, "FLOAT_VECTOR"); attribute(sk, "inside", d["skin_in"]); muscles(sk, names, d["skin_k"].astype("f4"), V)
    te = mesh(pre + "tears", d["tears_v"], d["tears_f"], [simple(pre + "tears", (1, 1, 1), 0, extra=wet if who == "us" else tears)], col, root); muscles(te, names, d["tears_k"].astype("f4"), d["tears_v"])
    wm, im, bk = white(who), iris(who), simple(pre + "dark", (.002, .001, .001), .9)
    for i, side in enumerate(("r", "l")):
        e = bpy.data.objects.new(pre + "eye_" + side, None); e.empty_display_size = .01; col.objects.link(e); e.parent = root; e.location = (d["eyes"][i] / 1000).tolist(); e.rotation_mode = "XYZ"
        mesh(pre + "ball_" + side, d["ball_v"], d["ball_f"], [wm], col, e); o = mesh(pre + "iris_" + side, d["iris_v"] * ([1, 1, 1] if i == 0 else [-1, 1, 1]), d["iris_f"] if i == 0 else d["iris_f"][:, ::-1], [im], col, e); attribute(o, "tone", d["iris_t"]); attribute(o, "out", d["iris_u"]); mesh(pre + "back_" + side, d["back_v"], d["back_f"], [bk], col, e)
        if who == "stranger":                                                # a light in his eyes: the bright river, laid on the clear cornea
            b_ = d["ball_v"].astype("f8"); rad = np.hypot(b_[:, 0], b_[:, 2]); q = (b_[:, 1] > 0) & (rad < 6); od = np.argsort(rad[q]); cv, cf, L, off = [], [], [], 0
            for cx, cz, rx, rz, lum in (((-1.5, 1.85, .34, .46, 1.0),) if FAR else ((-1.4, 1.7, .52, .70, 1.0), (1.6, -1.45, .30, .22, .25))):
                k = np.linspace(0, 1, 7); th = np.linspace(0, 2 * np.pi, 40, endpoint=False); X, Z = cx + rx * np.outer(k, np.cos(th)), cz + rz * np.outer(k, np.sin(th)); Y = np.interp(np.hypot(X, Z), rad[q][od], b_[q][od, 1]) + .07; cv.append(np.stack([X, Y, Z], -1).reshape(-1, 3)); I = np.arange(280).reshape(7, 40); cf.append(np.stack([I[:-1], np.roll(I, -1, 1)[:-1], np.roll(I, -1, 1)[1:], I[1:]], -1).reshape(-1, 4) + off); off += 280; L.append(np.repeat(lum * (1 - k ** 3), 40))
            o = mesh(pre + "catch_" + side, np.concatenate(cv), np.concatenate(cf), [glint()], col, e); attribute(o, "lum", np.concatenate(L)); o.visible_shadow = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False
    jaw = bpy.data.objects.new(pre + "jaw", None); jaw.empty_display_size = .02; col.objects.link(jaw); jaw.parent = root; jaw.location = (d["hinge"] / 1000).tolist(); jaw.rotation_mode = "XYZ"
    M = dict(teeth=simple(pre + "teeth", (.6, .55, .45), .24, .55, .0016, .28, young if who == "us" else tooth), gum=simple(pre + "gum", (.5, .15, .13), .3, .6, .002, .8, gum), tongue=simple(pre + "tongue", (.42, .13, .12), .38, .6, .003, .5, gum))
    for k in d.files:
        if k.startswith("m_") and k.endswith("_v"):
            up = k.startswith("m_up"); n = k[2:-2]; v = d[k]; o = mesh(pre + n, v if up else v - d["hinge"], d[k[:-1] + "f"], [M[n.split("_")[1]]], col, root if up else jaw); attribute(o, "tone", d[k[:-1] + "t"]); attribute(o, "rest", v, "FLOAT_VECTOR")
    if "shirt_v" in d.files:
        o = mesh(pre + "shirt", d["shirt_v"], d["shirt_f"], [linen(who)], col, root); attribute(o, "rest", d["shirt_o"], "FLOAT_VECTOR")
    gr = follow(sk); kinds = [k[2:-2] for k in d.files if k.startswith("h_") and k.endswith("_p")]
    for k in [k for k in kinds if not (FAR and k == "down")]:
        curves(pre + k, d, k, hairs(who, k), col, root, sk, V, gr)
    s["points"] = int(len(V)); print(f"{who}: skin {len(V)} points, hairs " + ", ".join(f"{k} {d[f'h_{k}_p'].shape[0]}" for k in kinds) + f", all points {len(V) + sum(int(np.prod(d[f'h_{k}_p'].shape[:2])) for k in kinds)}", flush=True); return col, root


if __name__ == "__main__":
    who = look.args()[0]; FAR = "far" in look.args(); name = f"face_{who}" + ("_far" if FAR else "") + os.environ.get("FACE_TRY", ""); look.empty()
    build(who); os.makedirs(f"{HERE}/assets", exist_ok=True); t = f"{HERE}/assets/.{name}.tmp.blend"
    for i in bpy.data.images:
        i.pack()
    bpy.ops.wm.save_as_mainfile(filepath=t, compress=False); os.replace(t, f"{HERE}/assets/{name}.blend"); print("saved", os.path.getsize(f"{HERE}/assets/{name}.blend") // 1000000, "MB")
