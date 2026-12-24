"""The finished surfaces of core. Molten glass: every bead has a hot core. How bright it is along the bent ray of sight is worked out exactly in the shader (a bell-shaped glow has a formula for that), so it looks like
light from inside, with depth and without any grain, and costs nothing. Attributes from core/place.py: b0..b4 = way from the surface to the middle of each bead, in bead radii; warmth; girth."""
import bpy, math
from world import *
def cosine(g): n = g.add("ShaderNodeNewGeometry"); return g.m("ABSOLUTE", g.v("DOT_PRODUCT", n.outputs["Normal"], n.outputs["Incoming"])), n
def mixs(g, f, a, b): x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], f); g.l.new(a, x.inputs[1]); g.l.new(b, x.inputs[2]); return x.outputs[0]
def adds(g, a, b): x = g.add("ShaderNodeAddShader"); g.l.new(a, x.inputs[0]); g.l.new(b, x.inputs[1]); return x.outputs[0]
def schlick(g, c, f0): return g.m("ADD", f0, g.m("MULTIPLY", g.m("SUBTRACT", 1., f0), g.m("POWER", g.m("SUBTRACT", 1., c), 5.)))
def span(g, x, a, b, u=0., v=1.): n = g.add("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); g.put(n.inputs[0], x); [g.put(n.inputs[i + 1], q) for i, q in enumerate((a, b, u, v))]; return n.outputs[0]
def refracted(g, geo, ior):
    r = g.add("ShaderNodeVectorMath", operation="REFRACT"); g.put(r.inputs[0], g.v("SCALE", geo.outputs["Incoming"], scale=-1.)); g.put(r.inputs[1], geo.outputs["Normal"]); r.inputs["Scale"].default_value = 1 / ior; return r.outputs[0]
def vattr(g, name): a = g.add("ShaderNodeAttribute"); a.attribute_name = name; return a.outputs["Vector"]
def bell(g, q, s): return g.m("EXPONENT", g.m("MULTIPLY", q, -.5 / (s * s)))

def glass(st, sm):
    m, g = material("glass"); c, geo = cosine(g); warm, girth = g.attr("warmth"), g.attr("girth"); T = refracted(g, geo, 1.46); r = g.v("LENGTH", g.coord()); clock = st.value(g.t, lambda t: t); own = g.v("SCALE", (5.3, 2.9, 7.1), scale=g.attr("seed"))                    # every bubble has its own streaks
    # ---- the hot cores. In the cluster (from 7.4 s) a bead has a smaller, paler core and a darker edge: a candle behind honey, not a lamp
    light = four = None; far_ = lambda a, b: st.value(g.t, lambda t: a + (b - a) * sm(t, 7.4, 8.15)); core_, body_, wide_, skin_ = far_(.30, .46), far_(.24, .185), far_(.15, .060), far_(1., .50); lit_ = g.m("MULTIPLY_ADD", far_(0., 1.), g.m("SUBTRACT", g.m("MULTIPLY_ADD", g.attr("side"), 11., .20), 1.), 1.); pale = g.xyz(1., far_(.46, .56), far_(.060, .125))
    for j in range(5):
        d = vattr(g, f"b{j}"); s = g.v("DOT_PRODUCT", d, T); near = g.v("SUBTRACT", g.v("SCALE", T, scale=s), d); q = g.v("DOT_PRODUCT", near, near)                                    # near = the point of the ray that comes closest to the middle
        w = g.add("ShaderNodeTexNoise", noise_dimensions="4D"); g.put(w.inputs["Vector"], g.v("ADD", g.v("ADD", g.v("MULTIPLY", near, (1., 1., .55)), (3.7 * j, 1.3 * j, 0)), own)); g.put(w.inputs["W"], g.m("MULTIPLY", clock, .55)); w.inputs["Scale"].default_value = 1.9; w.inputs["Detail"].default_value = 4.; w.inputs["Roughness"].default_value = .55; w.inputs["Distortion"].default_value = 1.1
        q = g.m("MULTIPLY", q, g.m("MULTIPLY_ADD", w.outputs[0], 2.1, .05)); on = span(g, s, -.25, .35); e = g.v("SCALE", pale, scale=g.m("MULTIPLY", bell(g, q, .25), core_)); e = g.v("ADD", e, g.v("SCALE", (1., .27, .018), scale=g.m("MULTIPLY", bell(g, q, .45), body_))); e = g.v("ADD", e, g.v("SCALE", (.90, .095, .003), scale=g.m("MULTIPLY", bell(g, q, .85), wide_)))
        e = g.v("SCALE", e, scale=on); light = e if light is None else g.v("ADD", light, e); e = g.v("MULTIPLY", e, e); e = g.v("MULTIPLY", e, e); four = e if four is None else g.v("ADD", four, e)
    light = g.mix(st.value(g.t, lambda t: sm(t, 7.2, 7.5) * (1 - sm(t, 8.3, 8.7))), light, g.xyz(*[g.m("POWER", x, .25) for x in g.sep(four)]))          # while the pair runs into its new bead (7.5 to 8.1 s) the strongest glow counts, not the sum
    # ---- small things one only sees from near: threads in the glass, a slightly cooler crust with fine cracks, a few tiny bubbles
    onb = vattr(g, "onb"); at = g.v("ADD", onb, own); near_by = st.value(g.t, lambda t: sm(t, 4.35, 4.9) * (1 + .9 * sm(t, 7.3, 8.1)) * (1 - sm(t, 8.5, 9.0))); bend_ = g.v("ADD", at, g.v("SCALE", g.noise(at, 1.3, 2, .5)[1], scale=.9))
    thread = g.noise(g.v("MULTIPLY", g.v("ADD", bend_, g.v("SCALE", T, scale=.45)), (3.4, 3.4, .55)), 1.6, 3, .55, .6)[0]
    v = g.add("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE"); g.put(v.inputs["Vector"], bend_); v.inputs["Scale"].default_value = 2.1; crack = span(g, v.outputs["Distance"], .0, .045, 1., 0.); crust = g.m("MULTIPLY_ADD", crack, .05, g.m("MULTIPLY_ADD", g.noise(at, 3.1, 4, .6)[0], .22, far_(.80, .89)))
    pearls = None
    for depth, size in ((.50, 2.7), (.95, 2.1)):
        v = g.add("ShaderNodeTexVoronoi", feature="F1"); g.put(v.inputs["Vector"], g.v("ADD", g.v("ADD", at, g.v("SCALE", T, scale=depth)), (4.1 * size, 0, 1.7 * size))); v.inputs["Scale"].default_value = size; few, big, _ = g.sep(v.outputs["Color"]); u = g.m("DIVIDE", v.outputs["Distance"], g.m("MULTIPLY", g.m("MULTIPLY_ADD", big, .055, .045), far_(1.5, 2.7))); x = g.m("MULTIPLY", g.m("GREATER_THAN", few, .70), g.m("SUBTRACT", g.m("MULTIPLY", span(g, u, .0, .55, 1., 0.), .55), g.m("MULTIPLY", g.m("MULTIPLY", span(g, u, .5, .85), span(g, u, .85, 1.1, 1., 0.)), .42))); pearls = x if pearls is None else g.m("ADD", pearls, x)                      # bright in the middle, a dark ring round it
    detail = g.m("MULTIPLY", g.m("MULTIPLY", crust, g.m("MULTIPLY_ADD", thread, far_(.60, .62), far_(.72, .72))), g.m("ADD", 1., pearls)); detail = g.m("ADD", 1., g.m("MULTIPLY", g.m("MULTIPLY", g.m("SUBTRACT", detail, 1.), g.m("MULTIPLY", near_by, span(g, g.sep(light)[1], .24, .62, 1., .55))), g.m("POWER", warm, 2.))); light = g.v("MULTIPLY", light, g.xyz(g.m("POWER", detail, .8), detail, g.m("POWER", detail, 1.25)))
    # ---- honey: light creeps along the strands
    chord = g.m("MULTIPLY", g.m("MULTIPLY", girth, 2.), g.m("SQRT", g.m("SUBTRACT", 1., g.m("DIVIDE", g.m("SUBTRACT", 1., g.m("MULTIPLY", c, c)), 2.13)))); thick = g.m("SUBTRACT", 1., g.m("EXPONENT", g.m("MULTIPLY", chord, -7.)))
    cool = g.m("SUBTRACT", 1., warm); creep = g.v("SCALE", g.mix(warm, (.70, .095, .006), (1., .26, .020)), scale=g.m("MULTIPLY", g.m("MULTIPLY", thick, span(g, girth, .07, .20, 1., .42)), g.m("ADD", g.m("MULTIPLY", g.m("MULTIPLY", g.m("POWER", warm, 1.3), .30), skin_), g.m("MULTIPLY", .17, g.mix(warm, g.xyz(lit_, lit_, lit_), g.xyz(skin_, skin_, skin_)))))) ; light = g.v("SCALE", g.v("ADD", light, creep), scale=g.attr("wake"))
    k = g.m("MULTIPLY", span(g, r, .115, .225, 1., 0.), st.value(g.t, lambda t: 1 - sm(t, 5.55, 6.5)))                                              # 1 = in front of the froth of nest: stay see-through
    glow = g.shader("ShaderNodeEmission", Color=light, Strength=g.m("SUBTRACT", 1., g.m("MULTIPLY", k, .72)))
    tr = g.m("EXPONENT", g.m("MULTIPLY", chord, -1.)); milk = g.m("SUBTRACT", 1., g.m("MULTIPLY", g.m("POWER", warm, 1.5), far_(0., .60))); up = span(g, g.attr("wake"), .06, .48); tint = g.v("SCALE", g.xyz(g.m("POWER", tr, .5), g.m("POWER", tr, 3.2), g.m("POWER", tr, 9.)), scale=g.m("MULTIPLY", milk, up)); honey_ = g.m("MULTIPLY", g.m("SUBTRACT", 1., span(g, warm, .25, .75)), far_(0., 1.)); through = mixs(g, g.m("MAXIMUM", g.m("MAXIMUM", k, honey_), st.value(g.t, lambda t: sm(t, 8.4, 9.05))), g.shader("ShaderNodeBsdfRefraction", Color=tint, Roughness=0., IOR=1.46), g.shader("ShaderNodeBsdfTransparent", Color=g.mix(far_(0., 1.), (.90, .84, .72), tint)))
    wet = g.shader("ShaderNodeBsdfGlossy", Color=g.xyz(up, up, up), Roughness=.025)                                                # a neighbour that still sleeps has no reflections either: they come up with its light
    front = adds(g, mixs(g, g.m("MULTIPLY", schlick(g, c, .035), g.m("SUBTRACT", 1., g.m("MULTIPLY", k, .4))), through, wet), glow)
    out = g.shader("ShaderNodeBsdfRefraction", Color=(1, 1, 1), Roughness=0., IOR=1.46); back = mixs(g, k, out, mixs(g, .6, g.shader("ShaderNodeBsdfTransparent"), g.shader("ShaderNodeEmission", Color=(.85, .27, .040), Strength=g.m("MULTIPLY", up, g.m("MULTIPLY_ADD", g.m("POWER", c, 1.5), .75, .12))))); back = mixs(g, g.m("MAXIMUM", honey_, st.value(g.t, lambda t: sm(t, 8.4, 9.05))), back, g.shader("ShaderNodeBsdfTransparent"))                     # what goes in straight must come out straight
    far = g.m("DIVIDE", g.add("ShaderNodeLightPath").outputs["Ray Length"], st.value(g.t, lambda t: max(st.dist(t), 1e-4))); near = g.m("MULTIPLY", span(g, far, .15, .72, 1., 0.), g.m("MULTIPLY", span(g, r, .25, .40, 1., 0.), st.value(g.t, lambda t: 1. if t < 5. else 0.)))      # the lens comes out of the honey at about 3.55 s: right at the lens its surface is only a breath, it comes in from the edges while we back away
    asleep = g.m("SUBTRACT", 1., span(g, g.attr("wake"), .0, .40)); soft = g.m("MULTIPLY", st.value(g.t, lambda t: sm(t, 8.4, 9.05)), g.m("SUBTRACT", 1., g.m("POWER", c, 1.6))); asleep = g.m("MAXIMUM", asleep, soft); g.out(mixs(g, asleep, mixs(g, geo.outputs["Backfacing"], mixs(g, near, front, g.shader("ShaderNodeBsdfTransparent")), back), g.shader("ShaderNodeBsdfTransparent"))); m.cycles.emission_sampling = "NONE"; return m

def membrane(st, sm):
    """our own skin until 8.1 s: clear, wet and as thick as a fingertip on glass (two sheets that bend the light). From 7.35 to 8.05 s it turns into the thin clear skin that all bubbles of the cluster have"""
    m, g = material("skin"); c, geo = cosine(g); L, E, mur = g.sep(vattr(g, "light")); L2, flat, edge = g.sep(vattr(g, "film")); rest = vattr(g, "rest"); bend = g.attr("bend"); c_ = g.m("MAXIMUM", c, .035); x = st.value(g.t, lambda t: sm(t, 7.35, 8.05)); old = g.m("SUBTRACT", 1., x)
    much, see2, tint, wob, fine = recipe(g, c, L2, flat, edge, rest); patch = span(g, g.noise(wob, 1.5, 3, .5, .3)[0], .30, .70); fine_ = g.noise(wob, 11., 5, .62, .4)[0]; k = st.value(g.t, lambda t: sm(t, 5.6, 6.4))
    glass_ = g.m("MULTIPLY", bend, st.value(g.t, lambda t: sm(t, 5.6, 6.4) * (1 - .25 * sm(t, 6.7, 7.4)))); way = g.m("MULTIPLY", g.m("MULTIPLY", geo.outputs["Backfacing"], glass_), g.m("MAXIMUM", g.m("SUBTRACT", g.add("ShaderNodeLightPath").outputs["Ray Length"], .055), 0.))                                   # the thick glass comes gently after 5.6 s
    tau = g.m("MULTIPLY_ADD", g.m("MULTIPLY", g.m("POWER", mur, 1.5), g.m("MULTIPLY_ADD", patch, 2.4, 3.0)), 1., g.m("MULTIPLY", g.m("MULTIPLY_ADD", fine_, .036, .022), g.m("SUBTRACT", 1., g.m("MULTIPLY", bend, g.m("MULTIPLY_ADD", k, .5, .5)))))          # how much of the light is caught in the skin, looking straight through
    rim = g.m("MULTIPLY", g.m("POWER", g.m("SUBTRACT", 1., c), 3.6), g.m("MULTIPLY", glass_, g.m("MULTIPLY_ADD", patch, .55, .35))); glassy = g.m("ADD", g.m("MULTIPLY", way, g.m("MULTIPLY_ADD", fine_, .8, .5)), rim)
    limb = g.m("MULTIPLY_ADD", mur, .28, .62); see = g.m("MULTIPLY", L, g.m("ADD", g.m("MULTIPLY", c, limb), g.m("SUBTRACT", 1., limb))); see = g.m("ADD", g.m("MULTIPLY", see, 1.25), g.m("MULTIPLY", E, .22)); see = g.m("ADD", see, g.m("MULTIPLY", veil(g, g.m("MULTIPLY", glassy, 3.)), g.m("MULTIPLY_ADD", L, 1.1, .34)))
    outer = g.m("MULTIPLY", x, g.m("SUBTRACT", 1., g.attr("inner"))); alpha = veil(g, g.m("ADD", g.m("MULTIPLY", g.m("ADD", g.m("DIVIDE", tau, c_), glassy), old), g.m("MULTIPLY", much, outer))); see = g.m("ADD", g.m("MULTIPLY", see, old), g.m("MULTIPLY", see2, x)); clear_tint = g.mix(outer, (1., 1., 1.), tint)
    ior = st.value(g.t, lambda t: 1.0 + .20 * sm(t, 5.6, 6.35) * (1 - sm(t, 7.35, 8.05))); clear = mixs(g, bend, g.shader("ShaderNodeBsdfTransparent", Color=clear_tint), g.shader("ShaderNodeBsdfRefraction", Color=clear_tint, Roughness=0., IOR=ior)); body = mixs(g, alpha, clear, g.shader("ShaderNodeEmission", Color=colour(g, see), Strength=see))
    shine = g.m("ADD", old, g.m("MULTIPLY", outer, g.m("ADD", flat, g.m("MULTIPLY", g.m("SUBTRACT", 1., flat), span(g, g.noise(wob, 5.5, 3, .6)[0], .40, .56))))); wet = g.shader("ShaderNodeBsdfGlossy", Color=g.v("SCALE", g.mix(g.m("MULTIPLY", x, g.m("MAXIMUM", flat, geo.outputs["Backfacing"])), (1., 1., 1.), (.80, .34, .085)), scale=shine), Roughness=g.m("MULTIPLY_ADD", mur, .10, .045), Normal=mirror(g, wob, fine, None, g.m("MULTIPLY_ADD", x, .09, .07)))
    g.out(mixs(g, g.m("MINIMUM", schlick(g, c, st.value(g.t, lambda t: .022 + .013 * sm(t, 7.35, 8.05))), g.m("MULTIPLY_ADD", old, .78, .22)), body, wet)); m.cycles.emission_sampling = "NONE"; return m

def edge(st, sm):
    """the wet edge of the hole in front of the lens: thick clear honey-glass"""
    m, g = material("edge"); c, geo = cosine(g); th = g.attr("girth"); chord = g.m("MULTIPLY", g.m("MULTIPLY", th, 2.), g.m("MULTIPLY_ADD", c, .7, .3)); tr = g.m("EXPONENT", g.m("MULTIPLY", chord, -60.)); tint = g.xyz(g.m("POWER", tr, .30), g.m("POWER", tr, .8), g.m("POWER", tr, 1.7))
    body = adds(g, g.shader("ShaderNodeBsdfRefraction", Color=tint, Roughness=0., IOR=1.36), g.shader("ShaderNodeEmission", Color=(1., .17, .014), Strength=g.m("MULTIPLY", g.m("SUBTRACT", 1., tr), .085))); g.out(mixs(g, schlick(g, c, .03), body, g.shader("ShaderNodeBsdfGlossy", Color=(1, 1, 1), Roughness=.03))); m.cycles.emission_sampling = "NONE"; return m

# ---------------------------------------------------------------- the cluster of bubbles
SHELL = .027                                                     # a clear skin looks as if it were a shell this thick (parts of the radius)
RAMP = [(0., (.50, .030, .003)), (.35, (.95, .100, .009)), (.62, (1., .24, .030)), (1., (1., .50, .13))]
def recipe(g, c, L, flat, edge, rest):
    """a thin clear skin: from the front almost nothing, towards its edge a thin bright rim, near a seam a little light. -> how much of it one sees, how bright, what it does to the light behind it, and two patterns"""
    cap = g.m("SUBTRACT", 1., flat); wob = g.v("ADD", rest, g.v("SCALE", g.noise(rest, 1.6, 3, .5)[1], scale=.35)); patch = span(g, g.noise(wob, 1.5, 3, .5, .3)[0], .30, .70); fine = g.noise(wob, 9., 4, .6, .4)[0]; lo = 2 * SHELL - SHELL ** 2
    way = g.m("SUBTRACT", c, g.m("SQRT", g.m("MAXIMUM", g.m("SUBTRACT", g.m("MULTIPLY", c, c), lo), 0.))); way = g.m("MAXIMUM", g.m("SUBTRACT", way, 1.4 * SHELL), 0.)                            # how far the look goes through the shell
    rim = g.m("MULTIPLY", g.m("MULTIPLY", way, cap), g.m("MULTIPLY_ADD", patch, 2.9, 2.2)); tau = g.m("DIVIDE", g.m("MULTIPLY_ADD", fine, .010, .0015), g.m("MAXIMUM", c, .10)); near = g.m("MULTIPLY", edge, g.m("MULTIPLY_ADD", patch, .12, .05))
    k = g.m("ADD", 1., g.m("MULTIPLY", .5, g.m("SUBTRACT", g.m("DIVIDE", 1., g.m("MAXIMUM", c, .4)), 1.))); tint = g.xyz(*[g.m("EXPONENT", g.m("MULTIPLY", k, -x)) for x in (.050, .21, .56)])
    return g.m("ADD", g.m("ADD", rim, tau), near), g.m("MULTIPLY_ADD", L, 2.2, .20), tint, wob, fine
def colour(g, see): return g.ramp(g.m("DIVIDE", see, g.m("ADD", see, .75)), RAMP)
def veil(g, much): return g.m("SUBTRACT", 1., g.m("EXPONENT", g.m("MULTIPLY", much, -1.)))
def mirror(g, wob, fine, tilt=None, strength=.16):
    b = g.add("ShaderNodeBump"); g.put(b.inputs["Strength"], strength); b.inputs["Distance"].default_value = .05; g.put(b.inputs["Height"], g.m("ADD", g.noise(wob, 2.6, 2, .5)[0], g.m("MULTIPLY", fine, .07)))
    if tilt is not None: g.put(b.inputs["Normal"], tilt)
    return b.outputs[0]

def film(st, sm):
    """the skins of the cluster, one thin clear sheet each"""
    m, g = material("film"); c, geo = cosine(g); L, flat, edge = g.sep(vattr(g, "light")); cap = g.m("SUBTRACT", 1., flat); much, see, tint, wob, fine = recipe(g, c, L, flat, edge, vattr(g, "rest"))
    body = mixs(g, veil(g, much), g.shader("ShaderNodeBsdfTransparent", Color=tint), g.shader("ShaderNodeEmission", Color=colour(g, see), Strength=see))
    tilt = g.add("ShaderNodeVectorMath", operation="NORMALIZE"); g.put(tilt.inputs[0], g.v("ADD", geo.outputs["Normal"], g.v("SCALE", vattr(g, "lean"), scale=cap)))
    broken = g.mix(geo.outputs["Backfacing"], g.xyz(*[g.m("MULTIPLY", span(g, g.noise(wob, 5.5, 3, .6)[0], .36, .52), g.attr("glint"))] * 3), (.10, .10, .10)); broken = g.sep(broken)[0]; shine = g.m("ADD", flat, g.m("MULTIPLY", cap, broken)); inside = g.m("MAXIMUM", flat, geo.outputs["Backfacing"]); wet = g.shader("ShaderNodeBsdfGlossy", Color=g.v("SCALE", g.mix(inside, (1., 1., 1.), (.80, .34, .085)), scale=shine), Roughness=.03, Normal=mirror(g, wob, fine, tilt.outputs[0], g.m("MULTIPLY_ADD", flat, -.03, .05)))
    g.out(mixs(g, st.value(g.t, lambda t: sm(t, 10.15, 10.62)), mixs(g, g.m("MINIMUM", schlick(g, c, g.m("MULTIPLY_ADD", flat, .025, .075)), .30), body, wet), g.shader("ShaderNodeBsdfTransparent"))); m.cycles.emission_sampling = "NONE"; return m

def seam(st, sm):
    """where walls meet the skin is thick and wet: a thin bright cord that carries the light of the beads beside it"""
    m, g = material("seam"); c, geo = cosine(g); L = g.attr("light"); core = g.m("POWER", c, 1.4); flow = g.noise(g.coord(), 2.3, 2, .5, .4)[0]; see = g.m("MULTIPLY_ADD", g.m("POWER", L, 1.4), g.m("MULTIPLY_ADD", flow, 3.8, 1.7), .022); f = g.m("DIVIDE", see, g.m("ADD", see, .75)); col = g.ramp(f, [(0., (.60, .045, .004)), (.35, (1., .135, .012)), (.62, (1., .30, .040)), (1., (1., .56, .16))])
    body = mixs(g, g.m("MULTIPLY", core, g.m("MULTIPLY_ADD", span(g, see, .0, .62), .56, .20)), g.shader("ShaderNodeBsdfTransparent", Color=(.92, .62, .34)), g.shader("ShaderNodeEmission", Color=col, Strength=see)); g.out(mixs(g, st.value(g.t, lambda t: sm(t, 10.0, 10.5)), mixs(g, schlick(g, c, g.m("MULTIPLY_ADD", span(g, flow, .53, .63), .42, .012)), body, g.shader("ShaderNodeBsdfGlossy", Color=(1, 1, 1), Roughness=.06)), g.shader("ShaderNodeBsdfTransparent"))); m.cycles.emission_sampling = "NONE"; return m

def halo(st, sm):
    """the air in a bubble glows softly round its beads. A bell-shaped glow can be summed up exactly along the line of sight, so there is no grain"""
    m, g = material("halo"); c, geo = cosine(g); I = geo.outputs["Incoming"]; e = None; k = g.m("MULTIPLY", g.attr("wake"), st.value(g.t, lambda t: sm(t, 6.6, 7.8) * (1.35 + 3.4 * sm(t, 8.35, 9.1))))
    for j in range(5):
        d = vattr(g, f"b{j}"); s = g.v("DOT_PRODUCT", d, I); near = g.v("SUBTRACT", d, g.v("SCALE", I, scale=s)); q = g.v("DOT_PRODUCT", near, near); x = g.v("ADD", g.v("SCALE", (1., .36, .045), scale=g.m("MULTIPLY", bell(g, q, 1.05), .022)), g.v("SCALE", (1., .17, .010), scale=g.m("MULTIPLY", bell(g, q, 2.1), .020))); e = x if e is None else g.v("ADD", e, x)
    on = g.m("MULTIPLY", g.m("MULTIPLY", g.m("POWER", c, 2.6), g.m("SUBTRACT", 1., geo.outputs["Backfacing"])), k); on = g.m("MULTIPLY", on, st.value(g.t, lambda t: 1 - sm(t, 10.15, 10.62)))
    g.out(adds(g, g.shader("ShaderNodeBsdfTransparent"), g.shader("ShaderNodeEmission", Color=e, Strength=on))); m.cycles.emission_sampling = "NONE"; return m

def haze(st, sm):
    """a very weak brown haze far behind everything, a little denser round the cluster: the ground field grows out of"""
    m, g = material("haze behind"); p = g.coord(); r = g.v("LENGTH", g.v("MULTIPLY", p, (1., 1., 0.))); clock = st.value(g.t, lambda t: .05 * t); n = g.noise(g.v("ADD", g.v("SCALE", p, scale=1.), g.xyz(clock, 0., clock)), 1.7, 3, .5, .4)[0]
    a = g.m("MULTIPLY", g.m("ADD", g.m("MULTIPLY", g.m("EXPONENT", g.m("MULTIPLY", g.m("POWER", r, 1.5), -4.2)), .0340), .0042), g.m("MULTIPLY_ADD", n, 1.5, .25)); g.out(adds(g, g.shader("ShaderNodeBsdfTransparent"), g.shader("ShaderNodeEmission", Color=(1., .47, .20), Strength=g.m("MULTIPLY", a, st.value(g.t, lambda t: sm(t, 6.2, 7.8) * (1 - sm(t, 9.5, 10.6))))))); m.cycles.emission_sampling = "NONE"
    bpy.ops.mesh.primitive_plane_add(size=2.6); o = bpy.context.object; o.name = "haze behind"; o.data.materials.append(m); o.parent = st.cam; o.visible_glossy = o.visible_shadow = False; z = lambda t: 1.6 * st.dist(t) + 6; st.key(o, "location", lambda t: (0, 0, -z(t))); st.key(o, "scale", lambda t: (st.width(t) / 2 * z(t) / st.dist(t),) * 3); return o
