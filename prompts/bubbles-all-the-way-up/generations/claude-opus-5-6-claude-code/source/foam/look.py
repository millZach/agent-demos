"""How the moving foam looks in Blender. The look is that of still 1 (lead/foam.py), with two changes: its patterns stick to the film instead of to the room, and it can be dry (0 = not there) or wet (1 = soap) from place to place."""
import sys, os
from stage import smooth
from foam import *                                          # lead/foam.py: water(), cards(), keyed(), surroundings(), behind() ...

# From far away the sheet must be the same thing as nest's wall: one skin that one can see through, with a spark in every bubble. Each line: begins at this second in the middle, takes so long, comes so many seconds earlier for every metre from the middle
CLEAR = 59.15, .45, 3.                                      # the film stops being glass and becomes a skin that lets the layers behind it through (looks the same)
QUIET = 59.40, .70, 4.                                      # what it mirrors gets fainter, down to FAINT, and a trace of MILK comes: as bright as nest's wall
FAINT, MILK = .40, .004
LAMPS = ((-.43, -.87, -.24), 1.), ((-.357, .19, -.914), .5); SPARK = .024; WIDE = .27, .07          # the same sparks as in nest/place.py: where the planet and the light strip of the cabin are, seen from here, how bright the brightest is, and how large (radians: edge, core). nest's bubbles are balls (.42, .15), my fronts are flatter, so the same angle would make larger spots
LINE = .11, .07, .26                                        # how pale the film is where walls meet: near by, from far away, and how wide that is (mm)
DRAIN = 59.55, .40, 0.                                      # the water in the seams goes: they are thinner than a pixel now
LEAVE = 60.35, .70                                          # the whole sheet goes while nest's wall closes under it (the same curve as there)
left = lambda t: 1 - smooth(t, LEAVE[0], LEAVE[0] + LEAVE[1])
def since(st, g, k, soft=True):
    """0 before, 1 after one of the changes above, here"""
    x = g.m("DIVIDE", g.m("ADD", g.m("SUBTRACT", st.value(g.t, lambda t: t), k[0]), g.m("MULTIPLY", g.attr("far"), k[2])), k[1], clamp=True); return g.m("MULTIPLY", g.m("MULTIPLY", x, x), g.m("SUBTRACT", 3., g.m("MULTIPLY", x, 2.)))
def over(g, k, a, b): x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], k); g.l.new(a, x.inputs[1]); g.l.new(b, x.inputs[2]); return x.outputs[0]
def pale(g): return over(g, .5, g.shader("ShaderNodeBsdfDiffuse", Color=(.70, .79, .88)), g.shader("ShaderNodeBsdfTranslucent", Color=(.70, .79, .88)))
def sparks(g, much):
    """the lamps in the front of every bubble, worked out from the direction of the film and not found by chance: so they cannot flicker, however small they are"""
    e = g.add("ShaderNodeNewGeometry"); s = 0.
    for l, k in LAMPS:
        n = g.add("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); g.put(n.inputs[0], g.v("DOT_PRODUCT", e.outputs["Normal"], g.v("NORMALIZE", g.v("ADD", e.outputs["Incoming"], l))))
        for i, v in enumerate((math.cos(WIDE[0]), math.cos(WIDE[1]), 0., 1.)): n.inputs[i + 1].default_value = v
        s = g.m("ADD", s, g.m("MULTIPLY", n.outputs[0], k))
    x = g.shader("ShaderNodeEmission", Color=g.ramp(g.attr("tone"), [(0., (.62, .76, 1.)), (.28, (1., .97, .90)), (.50, (1., .95, .86)), (.60, (1., .66, .26)), (.70, (1., .80, .55)), (.80, (.80, .74, .98)), (.90, (.56, .78, 1.)), (1., (.95, .97, 1.))])); g.put(x.node.inputs["Strength"], g.m("MULTIPLY", g.m("MULTIPLY", s, g.m("MULTIPLY", g.attr("spark"), SPARK)), g.m("MULTIPLY", much, g.add("ShaderNodeLightPath").outputs["Is Camera Ray"]))); return x
def plus(g, a, b): x = g.add("ShaderNodeAddShader"); g.l.new(a, x.inputs[0]); g.l.new(b, x.inputs[1]); return x.outputs[0]
def thin(g, t, much, milk):
    """the same film without glass: light goes straight on, so that one can see what other layers have behind it. What its two faces mirror together is worked out for red, green and blue; t = nanometres"""
    e = g.add("ShaderNodeNewGeometry"); c = g.m("ABSOLUTE", g.v("DOT_PRODUCT", e.outputs["Normal"], e.outputs["Incoming"])); r = g.m("ADD", .0201, g.m("MULTIPLY", g.m("POWER", g.m("SUBTRACT", 1., c, clamp=True), 5.), .9799)); way = g.m("MULTIPLY", g.m("MULTIPLY", t, g.m("SQRT", g.m("SUBTRACT", 1., g.m("DIVIDE", g.m("SUBTRACT", 1., g.m("MULTIPLY", c, c)), 1.7689)))), 2 * math.pi * 1.33); w = g.m("SUBTRACT", 1., r); w = g.m("MULTIPLY", w, w); x = g.add("ShaderNodeCombineXYZ")
    for i, l in enumerate((612., 549., 465.)): s = g.m("SINE", g.m("DIVIDE", way, l)); q = g.m("MULTIPLY", g.m("MULTIPLY", r, 4.), g.m("MULTIPLY", s, s)); g.put(x.inputs[i], g.m("MULTIPLY", g.m("DIVIDE", q, g.m("ADD", q, w)), much))
    a = g.add("ShaderNodeAddShader"); g.l.new(g.shader("ShaderNodeBsdfGlossy", Color=x.outputs[0], Roughness=0.), a.inputs[0]); g.l.new(g.shader("ShaderNodeBsdfTransparent", Color=g.v("SUBTRACT", (1, 1, 1), x.outputs[0])), a.inputs[1]); return over(g, milk, a.outputs[0], pale(g))
def film(name="film", rim=False, plain=False, st=None):
    """thickness: every wall drains by itself (thin at its top, thicker at its bottom), stirred, a few nearly gone and silver-black. p = where this bit of film was in still 1"""
    m, g = material(name); p = g.attr("rest", "Vector"); base = g.attr("base"); h = g.attr("height")
    _, a = g.noise(p, 220., 3, .5); w = g.v("ADD", p, g.v("SCALE", g.v("SUBTRACT", a, (.5, .5, .5)), scale=.0045)); _, b = g.noise(w, 700., 5, .55); w = g.v("ADD", w, g.v("SCALE", g.v("SUBTRACT", b, (.5, .5, .5)), scale=.0011)); f, _ = g.noise(g.v("MULTIPLY", w, (1, 1, 2.6)), 430., 7, .6)
    t = g.m("ADD", base, g.m("MULTIPLY", g.attr("live"), g.m("ADD", g.m("MULTIPLY", h, -44.), g.m("MULTIPLY", g.m("SUBTRACT", f, .5), 150.))))
    if plain: t = g.m("ADD", base, g.m("MULTIPLY", h, -30.))
    gone = g.m("GREATER_THAN", g.attr("inw"), 1.)
    if rim: gone = g.m("MULTIPLY", gone, g.m("SUBTRACT", 1., since(st, g, DRAIN))); gone = g.m("SUBTRACT", 1., g.m("MULTIPLY", g.m("SUBTRACT", 1., gone), g.m("MULTIPLY", g.attr("there"), st.value(g.t, left)), clamp=True))
    t = g.m("MAXIMUM", t, 12.); skin = principled(g, t)
    if rim:
        k = since(st, g, QUIET); d = st.value(g.t, lambda t: smooth(t, DRAIN[0], DRAIN[0] + DRAIN[1])); skin = over(g, since(st, g, CLEAR), skin, thin(g, t, g.m("SUBTRACT", 1., g.m("MULTIPLY", k, 1 - FAINT)), g.m("MULTIPLY", k, MILK)))
        skin = plus(g, over(g, g.m("MULTIPLY", g.m("MULTIPLY", g.m("MULTIPLY", g.attr("line"), st.value(g.t, lambda t: smooth(t, 58.4, 59.))), g.m("ADD", LINE[0], g.m("MULTIPLY", k, LINE[1] - LINE[0]))), g.m("MAXIMUM", g.attr("dry"), d)), skin, pale(g)), sparks(g, k)); m.cycles.emission_sampling = "NONE"          # dry: here is no water that draws the seam. Nothing of all this before 58.4 s: a picture must be the same whether its piece ends before or after that
    x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], gone); g.l.new(skin, x.inputs[1]); g.l.new(g.shader("ShaderNodeBsdfTransparent"), x.inputs[2]); g.out(x.outputs[0]); return m

def floats(me, name, v): (me.attributes.get(name) or me.attributes.new(name, "FLOAT", "POINT")).data.foreach_set("value", np.ascontiguousarray(v, np.float32))
def vectors(me, name, v): (me.attributes.get(name) or me.attributes.new(name, "FLOAT_VECTOR", "POINT")).data.foreach_set("vector", np.ascontiguousarray(v, np.float32).ravel())

def colours(uk, seed=1):
    """nanometres of every wall in the middle; depends only on the two bubbles it parts, so it never changes"""
    d = lambda k: keyed(uk, seed, k); return np.array([84., 106., 128., 146., 166., 46.])[np.searchsorted(np.cumsum([.22, .28, .24, .14, .06]), d(0), side="right")] + 9 * np.sqrt(-2 * np.log(d(1) + 1e-12)) * np.cos(2 * np.pi * d(2))

def plain_planet():
    """the same planet and ring without their clouds: quicker, for sketches"""
    for n, c in (("giant", (.62, .50, .37)), ("ring", (.60, .54, .46))):
        m = bpy.data.materials[n]; g = G(m); s = g.shader("ShaderNodeBsdfDiffuse", Color=c)
        if n == "ring": x = g.add("ShaderNodeMixShader"); x.inputs[0].default_value = .55; a = g.add("ShaderNodeAddShader"); g.l.new(s, a.inputs[0]); g.l.new(g.shader("ShaderNodeBsdfTranslucent", Color=(.45, .40, .34)), a.inputs[1]); g.l.new(g.shader("ShaderNodeBsdfTransparent"), x.inputs[1]); g.l.new(a.outputs[0], x.inputs[2]); s = x.outputs[0]
        o = next(q for q in m.node_tree.nodes if q.type == "OUTPUT_MATERIAL"); g.l.new(s, o.inputs[0])
