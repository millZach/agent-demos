"""Eyes, tear line and small helpers for Blender, taken from our own head kit (wide-open/face/build.py) and tuned for her."""
import bpy
import numpy as np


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


SHINE = .085


def white(who):
    """eyeball: white with fine vessels and a wet film, going over into a clear cornea"""
    K = 6.5 / 5.9 if who == "stranger" else 1.                               # his iris is a little larger (inside.LIMB)
    m, g, b = material(f"face_{who}_eye"); g.n["out"]; tc = g.node("ShaderNodeTexCoord"); s = g.node("ShaderNodeSeparateXYZ"); p = tc.outputs["Object"]; g.l.new(p, s.inputs[0]); x, y, z = s.outputs; rad = g.math("SQRT", g.math("ADD", g.math("MULTIPLY", x, x), g.math("MULTIPLY", z, z)))
    wob = g.math("MULTIPLY", g.math("SUBTRACT", g.noise(p, 420, 2), .5), .0006); clear = g.math("MULTIPLY", g.ramp(g.math("ADD", rad, wob), .00625 * K, .00535 * K), g.ramp(y, .002, .004))
    # vessels: thin wandering lines, thicker and redder towards the corners
    w = g.node("ShaderNodeVectorMath", operation="ADD"); nz = g.node("ShaderNodeTexNoise"); g.l.new(p, nz.inputs["Vector"]); nz.inputs["Scale"].default_value = 260; nz.inputs["Detail"].default_value = 4; sc = g.node("ShaderNodeVectorMath", operation="SCALE"); g.l.new(nz.outputs[1], sc.inputs[0]); sc.inputs[3].default_value = .0036; g.l.new(p, w.inputs[0]); g.l.new(sc.outputs[0], w.inputs[1])
    st = g.node("ShaderNodeVectorMath", operation="MULTIPLY"); g.l.new(w.outputs[0], st.inputs[0]); st.inputs[1].default_value = (.42, .42, 1.25); v = g.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE"); g.l.new(st.outputs[0], v.inputs["Vector"]); v.inputs["Scale"].default_value = 330
    side = g.ramp(rad, .0062, .0116); thin = g.ramp(v.outputs[0], .055, .0); patch = g.ramp(g.noise(p, 190, 2), .36, .62); vein = g.math("MULTIPLY", g.math("MULTIPLY", thin, patch), g.math("MULTIPLY", side, .62 if who == "us" else .85))
    edge = lambda k: g.math("ADD", g.math("ADD", g.attr(f"lid_{k}0", "OBJECT").outputs["Fac"], g.math("MULTIPLY", g.attr(f"lid_{k}1", "OBJECT").outputs["Fac"], x)), g.math("MULTIPLY", g.attr(f"lid_{k}2", "OBJECT").outputs["Fac"], g.math("MULTIPLY", x, x)))
    shade = g.ramp(g.math("SUBTRACT", edge("u"), z), .0029, .0001); shade_l = g.ramp(g.math("SUBTRACT", z, edge("d")), .0013, .0)                                             # the soft shade of lid and lashes on the upper third of the ball, a trace over the lower lid. It follows the lids (custom properties of the ball, build.py)
    corner = g.ramp(rad, .0050, .0112); base = g.mix(corner, (.588, .556, .524, 1), (.350, .200, .165, 1)); base = g.mix(g.math("MULTIPLY", shade, .84), base, (.105, .064, .052, 1)); base = g.mix(g.math("MULTIPLY", shade_l, .40), base, (.26, .160, .135, 1)); base = g.mix(g.math("MULTIPLY", g.noise(p, 130, 2), .35), base, (.62, .52, .38, 1)); base = g.mix(vein, base, (.40, .055, .04, 1)); base = g.mix(g.ramp(rad, .0076 * K, .0056 * K), base, (.16, .125, .115, 1)); g.l.new(base, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .28; b.inputs["Subsurface Weight"].default_value = .25; b.inputs["Subsurface Radius"].default_value = (1, .5, .35); b.inputs["Subsurface Scale"].default_value = .0012; b.inputs["Coat Weight"].default_value = 1; b.inputs["Coat Roughness"].default_value = .02; b.inputs["Coat IOR"].default_value = 1.36
    bm = g.node("ShaderNodeBump"); bm.inputs["Distance"].default_value = .00012; bm.inputs["Strength"].default_value = .5; g.l.new(g.noise(p, 520, 3), bm.inputs["Height"]); g.l.new(bm.outputs[0], b.inputs["Normal"]); bc = g.node("ShaderNodeBump"); bc.inputs["Distance"].default_value = .00004; bc.inputs["Strength"].default_value = .5; g.l.new(g.noise(p, 300, 2), bc.inputs["Height"]); g.l.new(bc.outputs[0], b.inputs["Coat Normal"])
    gl = g.node("ShaderNodeBsdfPrincipled", "cornea"); g.l.new(g.mix(g.math("MULTIPLY", shade, .82), (1, 1, 1, 1), (.10, .072, .058, 1)), gl.inputs["Base Color"]); gl.inputs["Transmission Weight"].default_value = 1; gl.inputs["Roughness"].default_value = .0; gl.inputs["IOR"].default_value = 1.12 if False else 1.30 if who == "stranger" else 1.376; tr = g.node("ShaderNodeBsdfTransparent"); lp = g.node("ShaderNodeLightPath"); a = g.node("ShaderNodeMixShader"); g.l.new(g.math("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"]), a.inputs[0]); wet = g.node("ShaderNodeBsdfAnisotropic", "wet"); wet.inputs["Color"].default_value = (1, 1, 1, 1); wet.inputs["Roughness"].default_value = .0; ws = g.node("ShaderNodeMixShader", "shine"); ws.inputs[0].default_value = SHINE; g.l.new(gl.outputs[0], ws.inputs[1]); g.l.new(wet.outputs[0], ws.inputs[2]); g.l.new(ws.outputs[0], a.inputs[1]); g.l.new(tr.outputs[0], a.inputs[2])                    # the wet eye mirrors the planet a little more than it should: the small light in her eyes
    # who looks across the clear dome from the side meets the inner rim of the white, not the skin behind it
    ib = g.node("ShaderNodeBsdfDiffuse"); ib.inputs[0].default_value = (.27, .205, .175, 1); ge = g.node("ShaderNodeNewGeometry"); k = g.math("MULTIPLY", g.math("MULTIPLY", ge.outputs["Backfacing"], g.ramp(rad, .0028, .0046)), g.math("SUBTRACT", 1., g.math("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"]))); a2 = g.node("ShaderNodeMixShader"); g.l.new(k, a2.inputs[0]); g.l.new(a.outputs[0], a2.inputs[1]); g.l.new(ib.outputs[0], a2.inputs[2]); a = a2
    e = g.node("ShaderNodeMixShader"); g.l.new(clear, e.inputs[0]); g.l.new(b.outputs[0], e.inputs[1]); g.l.new(a.outputs[0], e.inputs[2]); g.l.new(e.outputs[0], g.n["out"].inputs[0]); return m


def iris(who):
    m, g, b = material(f"face_{who}_iris"); t = g.attr("tone").outputs["Fac"]; n = g.node("ShaderNodeValToRGB"); g.l.new(t, n.inputs[0]); e = n.color_ramp.elements
    C = [(0, (.006, .003, .002)), (.25, (.022, .0080, .0030)), (.5, (.066, .0235, .0066)), (.75, (.165, .064, .0155)), (1, (.36, .155, .036))] if who == "us" else [(0, (.003, .002, .002)), (.25, (.034, .016, .006)), (.5, (.105, .050, .017)), (.75, (.21, .105, .036)), (1, (.34, .18, .065))] if False else [(0, (.004, .003, .003)), (.25, (.026, .014, .006)), (.5, (.084, .044, .016)), (.75, (.180, .098, .034)), (1, (.30, .175, .066))]
    e[0].position, e[0].color = C[0][0], (*C[0][1], 1); e[1].position, e[1].color = 1, (*C[-1][1], 1)
    for q, c in C[1:-1]:
        e.new(q).color = (*c, 1)
    c = n.outputs[0]
    if who == "us":                                                          # an amber ring round the pupil, a dark rim
        u = g.attr("out").outputs["Fac"]; ring = g.math("MULTIPLY", g.ramp(u, .10, .30), g.ramp(u, .56, .32)); c = g.mix(g.math("MULTIPLY", ring, .60), c, (.310, .140, .038, 1)); c = g.mix(g.math("MULTIPLY", ring, g.math("SUBTRACT", 1, t)), c, (.05, .018, .005, 1)); c = g.mix(g.ramp(u, .80, .97, 0, .93), c, (.010, .005, .004, 1))
    else:
        c = g.mix(g.ramp(g.attr("out").outputs["Fac"], *((.78, .96, 0, .92) if False else (.76, .96, 0, .92))), c, (.010, .006, .005, 1))
    g.l.new(c, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .55; b.inputs["Specular IOR Level"].default_value = .04; b.inputs["Subsurface Weight"].default_value = .15; b.inputs["Subsurface Scale"].default_value = .0004
    if False:                                                                    # under the lid it is dark; from 1.6 m his brown eyes read as black
        g.l.new(c, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = .22
    return m


def simple(name, col, rough, sss=0, scale=.002, coat=0, extra=None):
    m, g, b = material(name); b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Scale"].default_value = scale; b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .05
    if extra:
        extra(g, b)
    return m


def tears(g, b):
    b.inputs["Transmission Weight"].default_value = 1; b.inputs["IOR"].default_value = 1.336; b.inputs["Roughness"].default_value = 0; tr = g.node("ShaderNodeBsdfTransparent"); lp = g.node("ShaderNodeLightPath"); a = g.node("ShaderNodeMixShader"); wet = g.node("ShaderNodeBsdfAnisotropic"); wet.inputs["Roughness"].default_value = .04; ws = g.node("ShaderNodeMixShader"); ws.inputs[0].default_value = .10; g.l.new(b.outputs[0], ws.inputs[1]); g.l.new(wet.outputs[0], ws.inputs[2]); g.l.new(g.math("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"]), a.inputs[0]); g.l.new(ws.outputs[0], a.inputs[1]); g.l.new(tr.outputs[0], a.inputs[2]); g.l.new(a.outputs[0], g.n["out"].inputs[0])


def mesh(name, v, f, mats, col, parent, smooth=True):
    me = bpy.data.meshes.new(name); v = np.asarray(v, "f4") / 1000; f = np.asarray(f); tri = f[:, 2] == f[:, 3]; n = np.where(tri, 3, 4); start = np.r_[0, np.cumsum(n)[:-1]]; loops = f.ravel()[~np.stack([0 * tri, 0 * tri, 0 * tri, tri], 1).astype(bool).ravel()]
    me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel()); me.loops.add(len(loops)); me.loops.foreach_set("vertex_index", loops.astype("i4")); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", start.astype("i4")); me.polygons.foreach_set("use_smooth", np.full(len(f), smooth)); me.update(calc_edges=True)
    for m in mats:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me); col.objects.link(o); o.parent = parent; return o


def attribute(o, name, val, kind="FLOAT", domain="POINT"):
    a = o.data.attributes.new(name, kind, domain); a.data.foreach_set("vector" if kind == "FLOAT_VECTOR" else "value", np.asarray(val).ravel())
