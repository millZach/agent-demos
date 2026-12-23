"""Surfaces of all plants. Inside Blender.

mats.get(name, far=False, night=.12)   the finished material, made once and kept.
mats.colour(k, name)                   only its plain colour as a socket, for slowlight.use(k, colour). k is a slowlight.Nodes for the tree you are in.
mats.lichen(k, colour, rough, height, amount=.5, scale=1.0, where=None)   crusts of bone, black and rust lichen laid over any stone or bark.
RECIPES and FAR list everything. far=True builds the version for the middle and far meshes: sun lamp near us, slow light beyond 100 m, same switch as the land.

A recipe is a function that takes the node helper and returns a dict: c colour, r roughness, h height in metres (bump), t colour of the light that passes
through, tw how much of it, spec, sheen. build() turns that into a shader. Every colour is what the thing would be in white light, never brighter than bone."""
import bpy, math, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
for q in (str(ROOT), str(ROOT / "src")):
    if q not in sys.path: sys.path.insert(0, q)
import world, slowlight as SL
CLAY = (.43, .355, .27); FROST = (.74, .79, .86)

class N(SL.Nodes):
    """slowlight.Nodes plus what plants need."""
    def __init__(s, nt, own=None): super().__init__(nt); s._c = {}; s.own = own
    def once(s, key, f):
        if key not in s._c: s._c[key] = f()
        return s._c[key]
    @property
    def P(s): return s.once("P", lambda: s.new("ShaderNodeTexCoord").outputs["Object"])
    @property
    def rnd(s):
        """A number of its own for every plant. It comes with the plant (api.seed, from its place), so that it stays the same whatever else a section of the film loads; Blender's own number for copies changes with their count. Single objects without a seed use Blender's."""
        def make(): own = s.attr("seed", "Fac", "INSTANCER"); return s.add(own, s.mul(s.new("ShaderNodeObjectInfo").outputs["Random"], s.m("LESS_THAN", own, 1e-6)))
        return s.once("rnd", make)
    @property
    def Q(s): return s.once("Q", lambda: s.v("ADD", s.P, s.v("SCALE", s.xyz(1.0, .61, .37), scale=s.m("MULTIPLY", s.rnd, 53.0))))      # the same place on another plant looks different
    @property
    def uv(s): return s.once("uv", lambda: s.attr("uv", "Vector"))
    def a(s, name): return s.once("a_" + name, lambda: s.attr(name, "Fac"))
    def add(s, *x): o = x[0]; [o := s.m("ADD", o, q) for q in x[1:]]; return o
    def mul(s, *x): o = x[0]; [o := s.m("MULTIPLY", o, q) for q in x[1:]]; return o
    def sub(s, a, b): return s.m("SUBTRACT", a, b)
    def inv(s, a): return s.m("SUBTRACT", 1.0, a)
    def top(s, *x): o = x[0]; [o := s.m("MAXIMUM", o, q) for q in x[1:]]; return o
    def low(s, *x): o = x[0]; [o := s.m("MINIMUM", o, q) for q in x[1:]]; return o
    def clamp(s, a): return s.m("MAXIMUM", s.m("MINIMUM", a, 1.0), 0.0)
    def bell(s, a, c, w): x = s.m("DIVIDE", s.sub(a, c), w); return s.m("EXPONENT", s.mul(x, x, -1.0))
    def scaled(s, v, x, y, z): return s.v("MULTIPLY", v, (x, y, z))
    def n(s, scale, detail=4., rough=.55, vec=None, off=0.0, dist=0.0): return s.noise(s.v("ADD", s.Q if vec is None else vec, (off, off * 1.7, -off)) if off else (s.Q if vec is None else vec), scale, detail, rough, dist)
    def cells(s, vec, scale, feature="F1", rand=1.0, dim="3D", smooth=None):
        n = s.new("ShaderNodeTexVoronoi", voronoi_dimensions=dim, feature=feature); s.put(n.inputs["Vector"], vec); s.put(n.inputs["Scale"], scale); s.put(n.inputs["Randomness"], rand); return n.outputs
    def grey(s, c): n = s.new("ShaderNodeRGBToBW"); s.put(n.inputs[0], c); return n.outputs[0]
    def shade(s, c, f): return s.v("SCALE", c, scale=f)
    @property
    def up(s): return s.once("up_n", lambda: s.sep(s.new("ShaderNodeNewGeometry").outputs["Normal"])[2])

# ---------------------------------------------------------------- lichen
def lichen_group():
    """Crusts that spread as ragged maps, not dots: broken edges at every size, a thin pale growing margin, a cracked middle, older parts worn through. Three kinds: bone, black and rust. A few small round plates sit between them."""
    if "PlantLichen" in bpy.data.node_groups: return bpy.data.node_groups["PlantLichen"]
    g = bpy.data.node_groups.new("PlantLichen", "ShaderNodeTree"); I = g.interface
    for n, t, d in (("Vector", "NodeSocketVector", (0, 0, 0)), ("Amount", "NodeSocketFloat", .5), ("Scale", "NodeSocketFloat", 1.0)): I.new_socket(n, in_out="INPUT", socket_type=t).default_value = d
    for n, t in (("Color", "NodeSocketColor"), ("Mask", "NodeSocketFloat"), ("Height", "NodeSocketFloat")): I.new_socket(n, in_out="OUTPUT", socket_type=t)
    k = N(g); a, o = k.new("NodeGroupInput"), k.new("NodeGroupOutput"); V0 = k.v("SCALE", a.outputs["Vector"], scale=a.outputs["Scale"]); amt = a.outputs["Amount"]; wob = k.new("ShaderNodeTexNoise"); k.put(wob.inputs["Vector"], V0); wob.inputs["Scale"].default_value = 60; wob.inputs["Detail"].default_value = 3; V = k.v("ADD", V0, k.v("SCALE", k.v("SUBTRACT", wob.outputs[1], (.5, .5, .5)), scale=.012)); col, mask, high = (.3, .3, .3), 0.0, 0.0
    # kind: size of the maps (per metre), colour of middle and margin, thickness, how common
    for j, (sc, mid, rim, th, often) in enumerate(((9.0, (.355, .345, .305), (.47, .46, .41), .0008, .03), (17.0, (.034, .029, .028), (.075, .066, .060), .0004, -.02), (13.0, (.165, .090, .050), (.26, .165, .095), .0005, -.05))):
        W = k.v("ADD", V, (j * 5.1, j * 2.3, j * 8.7)); home = k.noise(W, 1.9, 3, .6); edge = k.sub(.655, k.add(k.mul(k.sub(home, .5), .55), k.mul(k.sub(amt, .5), .26), often)); F = k.noise(W, sc, 7, .66); d = k.sub(F, edge); c = k.cells(W, sc * 4.5); w = k.sep(c["Color"]); plate = k.sub(k.mul(k.sub(.34, c["Distance"]), .22), k.mul(k.step(k.add(home, k.mul(k.sub(amt, .5), .3)), .66, .50), .2)); plate = k.sub(plate, k.mul(k.m("GREATER_THAN", w[0], .22), .5)); d = k.top(d, plate)
        m = k.step(d, .0, .016); marg = k.mul(m, k.step(d, .055, .012)); worn = k.mul(k.step(d, .10, .17), k.step(k.noise(W, sc * 6, 4, .65), .50, .60)); m = k.mul(m, k.sub(1.0, k.mul(worn, .85))); cr = k.step(k.cells(V, sc * 24, "DISTANCE_TO_EDGE")["Distance"], .0, .14); shade = k.add(.62, k.mul(k.noise(V, sc * 9, 4, .65), .76)); cc = k.shade(k.mix(k.mul(marg, .75), mid, rim), shade); cc = k.mix(k.mul(k.inv(cr), .45), cc, (.045, .038, .034, 1))
        m = k.mul(m, .90); col = k.mix(m, col, cc); hh = k.mul(m, k.add(.45, k.mul(marg, .45), k.mul(cr, .35)), th); mask = k.top(mask, m) if j else m; high = k.m("MAXIMUM", high, hh) if j else hh
    k.put(o.inputs["Color"], col); k.put(o.inputs["Mask"], mask); k.put(o.inputs["Height"], high); return g
def lichen(k, colour, rough=.85, height=0.0, amount=.5, scale=1.0, where=None, vec=None):
    """Returns (colour, roughness, height). where: 0..1 mask for places it may grow, for example low light or old surfaces. vec: coordinates in metres."""
    n = k.new("ShaderNodeGroup"); n.node_tree = lichen_group(); k.put(n.inputs["Vector"], vec if vec is not None else (k.Q if isinstance(k, N) else k.new("ShaderNodeTexCoord").outputs["Object"])); k.put(n.inputs["Amount"], k.m("MULTIPLY", amount, where) if where is not None else amount); k.put(n.inputs["Scale"], scale); m = n.outputs["Mask"]; lerp = lambda a, b: k.m("ADD", k.m("MULTIPLY", k.m("SUBTRACT", 1.0, m), a), k.m("MULTIPLY", m, b)); return k.mix(m, colour, n.outputs["Color"]), lerp(rough, .92), k.m("ADD", height, k.m("DIVIDE", n.outputs["Height"], scale))

# ---------------------------------------------------------------- shared touches
def dusty(k, d, amount, wet=False):
    """Clay dust over a finished recipe. amount 0..1 is how likely it lies there; grain breaks it up."""
    g = k.n(240, 3, .6, off=3.1); p = k.n(31, 4, .6, off=7.7); m = k.clamp(k.mul(k.step(k.add(amount, k.mul(k.sub(p, .5), .55), k.mul(k.sub(g, .5), .35)), .28, .85), .94)); d["c"] = k.mix(m, d["c"], k.shade(CLAY + (1,), k.add(.84, k.mul(k.n(12, 3, off=2.2), .32)))); d["r"] = k.add(k.mul(d["r"], k.inv(m)), k.mul(m, .95)); d["dust"] = m
    if d.get("tw") is not None: d["tw"] = k.mul(d["tw"], k.sub(1.0, k.mul(m, .6)))
    return d
def splashes(k, y0, few=1.0):
    """Dried drops of mud thrown up from the ground: big and many low down, few above. y0 height in metres where they stop."""
    z = k.sep(k.P)[2]; o = None
    for sc, r, q in ((70, .24, .55), (150, .26, .7)):
        c = k.cells(k.Q, sc); w = k.sep(c["Color"]); s = k.mul(k.step(c["Distance"], r, r * .6), k.m("LESS_THAN", w[0], k.mul(q * few, k.step(k.add(z, k.mul(w[1], y0 * .4)), y0, 0), k.step(k.n(7, 3, off=6.1), .42, .66)))); o = s if o is None else k.top(o, s)
    return o

# ---------------------------------------------------------------- sails
def nets(k, A, Y, sg):
    """Cross veins that ladder from rib to rib, slanting up, and the fine mesh between them."""
    w = k.mul(k.sub(k.noise(k.xyz(k.mul(A, 5.0), k.mul(Y, 6.0), sg), 1.0, 3), .5), 3.2); lad = k.xyz(k.add(k.mul(A, 11.0), k.mul(sg, 40.0)), k.add(k.mul(Y, 58.0), k.mul(A, -21.0), w), 0); fine = k.xyz(k.add(k.mul(A, 74.0), k.mul(sg, 40.0)), k.sub(k.mul(Y, 150.0), k.mul(A, 40.0)), 0); return k.step(k.cells(lad, 1.0, "DISTANCE_TO_EDGE", .72, "2D")["Distance"], .062, .0), k.step(k.cells(fine, 1.0, "DISTANCE_TO_EDGE", .9, "2D")["Distance"], .11, .0)
def sail_front(k, nv=5, big=1.0):
    A, Y, V, W = k.a("side"), k.a("up"), k.a("vein"), k.a("whole"); u = k.sep(k.uv)[0]; sg = k.m("SIGN", k.sub(u, .5)); b = k.n(3.4 / big, 4); m1 = k.n(17 / big, 5, .6); f = k.n(150, 4, .6)
    net1, net2 = nets(k, A, Y, sg)
    rib = k.step(V, .30, .95); mid = k.step(A, .030, .008); c = k.mix(k.step(k.add(b, k.mul(k.sub(m1, .5), .5), k.mul(k.sub(A, .5), .16)), .40, .66), (.0078, .0050, .0082, 1), (.0185, .0108, .0092, 1)); c = k.shade(c, k.add(.72, k.mul(f, .56)))
    c = k.mix(k.mul(net2, .12), c, (.040, .027, .023, 1)); c = k.mix(k.mul(net1, .30), c, (.064, .043, .032, 1)); c = k.mix(k.mul(rib, .62), c, (.185, .135, .095, 1)); c = k.mix(k.mul(mid, .80), c, (.250, .185, .130, 1))
    bloom = k.mul(k.step(k.n(8.5 / big, 5, .62, off=4.4), .46, .66), k.step(k.n(46, 3, .6, off=9.3), .34, .55), .10); c = k.mix(bloom, c, (.120, .108, .125, 1))      # waxy bloom, rubbed off in places
    t = k.mul(A, nv + .75); line = k.step(k.m("ABSOLUTE", k.sub(k.m("FRACT", t), .5)), .13, .05); dash = k.step(k.m("SINE", k.add(k.mul(Y, 52.0), k.mul(A, 17.0))), .15, .55); mark = k.mul(line, dash, k.step(A, .10, .25), k.step(A, .97, .88), .16); c = k.mix(mark, c, (.135, .125, .160, 1))      # what a human would miss: rows of dashes between the veins
    sp = k.cells(k.Q, 24 / big ** .5); sw = k.sep(sp["Color"]); spot = k.mul(k.step(sp["Distance"], .17, .10), k.m("GREATER_THAN", sw[0], .80)); core = k.mul(k.step(sp["Distance"], .07, .04), k.m("GREATER_THAN", sw[0], .80)); c = k.mix(k.mul(spot, .7), c, (.120, .062, .030, 1)); c = k.mix(k.mul(core, .8), c, (.36, .27, .18, 1))
    we = k.add(W, k.mul(k.sub(m1, .5), .5)); we = k.add(we, k.mul(k.sub(f, .5), .35)); brown = k.step(we, .40, .12); seam = k.mul(k.bell(we, .48, .13), k.m("LESS_THAN", W, .995)); c = k.mix(k.mul(seam, .85), c, (.010, .006, .005, 1)); c = k.mix(k.mul(brown, .88), c, k.mix(k.step(we, .22, .02), (.105, .062, .036, 1), (.330, .270, .200, 1))); dry = k.step(A, .950, .992); c = k.mix(k.mul(dry, .8), c, (.30, .245, .190, 1))
    r = k.add(.40, k.mul(f, .13), k.mul(k.step(b, .3, .7), .14), k.mul(bloom, .8), k.mul(rib, -.05), k.mul(brown, .35), k.mul(spot, .25)); fold = k.noise(k.xyz(k.mul(A, 60.0), k.mul(Y, 7.0), sg), 1.0, 4); h = k.add(k.mul(net1, .00013 * big), k.mul(net2, .00004 * big), k.mul(f, .00010), k.mul(fold, .0007 * big), k.mul(spot, .0003), k.mul(mark, .0004))
    tr = k.mix(k.top(k.mul(rib, .85), k.mul(net1, .35), mid), (.56, .33, .175, 1), (.10, .040, .018, 1)); d = dict(c=c, r=r, h=h, t=tr, tw=.17, spec=k.add(.085, k.mul(rib, .30), k.mul(mid, .20), k.mul(net1, .06)), tint=(.94, .84, .98, 1), aniso=.30)
    z = k.sep(k.P)[2]; low = k.step(k.add(Y, k.mul(k.sub(b, .5), .5)), .22, -.14); old = k.add(.55, k.mul(k.rnd, .9)); d = dusty(k, d, k.mul(k.add(k.mul(low, .50 if big < 2 else .13), .05, k.mul(k.step(m1, .55, .8), .10)), old)); s = splashes(k, .42 * big ** .3, .75); d["c"] = k.mix(k.mul(s, .7), d["c"], k.shade(CLAY + (1,), .70)); d["r"] = k.top(d["r"], k.mul(s, .9)); d["h"] = k.add(d["h"], k.mul(s, .0004)); return d
def sail_back(k, nv=5, big=1.0):
    A, Y, V, W = k.a("side"), k.a("up"), k.a("vein"), k.a("whole"); b, m1 = k.n(3.1 / big, 4, off=1.3), k.n(19 / big, 5, .62, off=1.3); sg = k.m("SIGN", k.sub(k.sep(k.uv)[0], .5)); felt = k.noise(k.xyz(k.add(k.mul(A, 90.0), k.mul(sg, 9.0)), k.mul(Y, 26.0), k.rnd), 1.0, 5, .7); fz = k.n(420, 3, .7); net, _ = nets(k, A, Y, sg)
    # grey felt, not white paper: in the full sun next to a black front anything lighter burns out. Ribs stand out brown, rain has run down in streaks
    c = k.mix(k.step(b, .32, .68), (.168, .180, .189, 1), (.292, .312, .326, 1)); c = k.shade(c, k.add(.46, k.mul(felt, .72), k.mul(fz, .36))); streak = k.noise(k.xyz(k.add(k.mul(A, 15.0), k.mul(sg, 9.0)), k.mul(Y, 1.9), k.mul(k.rnd, 7.0)), 1.0, 5, .62); c = k.mix(k.mul(k.step(streak, .50, .70), .58), c, (.112, .086, .064, 1)); worn = k.clamp(k.add(k.mul(k.step(m1, .55, .72), .60), k.mul(net, .42, k.step(b, .66, .40)), k.mul(k.step(A, .03, .005), .5))); c = k.mix(k.mul(worn, k.add(.5, k.mul(fz, .7))), c, (.112, .074, .050, 1)); c = k.mix(k.mul(k.step(V, .22, .85), .74), c, (.088, .060, .043, 1))
    we = k.add(W, k.mul(k.sub(m1, .5), .5)); c = k.mix(k.mul(k.step(we, .55, .10), .8), c, (.15, .085, .045, 1)); r = k.add(.80, k.mul(fz, .18)); h = k.add(k.mul(felt, .0006 * big ** .5), k.mul(fz, .00025), k.mul(net, .0003 * big ** .5)); d = dict(c=c, r=r, h=h, t=k.mix(k.step(V, .3, 1.0), (.66, .50, .345, 1), (.12, .055, .028, 1)), tw=.55, spec=.25, sheen=.30)
    low = k.step(k.add(Y, k.mul(k.sub(b, .5), .5)), .26, -.14); d = dusty(k, d, k.mul(k.add(k.mul(low, .52 if big < 2 else .15), .05), k.add(.6, k.mul(k.rnd, .8)))); s = splashes(k, .40 * big ** .3); d["c"] = k.mix(k.mul(s, .7), d["c"], k.shade(CLAY + (1,), .80)); return d
def sail_rim(k, nv=5, big=1.0):
    W, f = k.a("whole"), k.n(90, 3); return dict(c=k.shade(k.mix(k.step(W, .15, .7), (.17, .095, .048, 1), (.34, .30, .25, 1)), k.add(.6, k.mul(f, .8))), r=.88, h=k.mul(f, .0003), t=(.5, .3, .16, 1), tw=.25, spec=.3)
def sail_stalk(k, nv=5, big=1.0):
    up, node, scar, rib = k.a("up"), k.a("side"), k.a("vein"), k.a("whole"); z = k.sep(k.P)[2]; fib = k.noise(k.scaled(k.Q, 230 / big ** .5, 230 / big ** .5, 13 / big ** .5), 1.0, 4, .65); b = k.n(9 / big, 4, off=2.5); m1 = k.n(60 / big ** .5, 4, off=5.5); high = k.step(z, .02 * big, .30 * big)
    c = k.mix(k.step(k.add(b, k.mul(k.sub(fib, .5), .6)), .36, .68), (.026, .015, .015, 1), (.095, .050, .031, 1)); wear = k.mul(k.step(k.add(rib, k.mul(k.sub(m1, .5), 1.1)), .62, 1.05), k.add(.35, k.mul(k.inv(high), .5))); c = k.mix(k.mul(wear, .85), c, k.shade((.345, .335, .325, 1), k.add(.7, k.mul(fib, .6)))); c = k.mix(k.mul(k.step(rib, .35, .05), .55), c, (.022, .013, .011, 1))
    ring = k.step(node, .35, .9); c = k.mix(k.mul(ring, .30), c, (.24, .185, .14, 1)); c = k.mix(k.mul(k.bell(node, .22, .10), .6), c, (.018, .011, .009, 1)); dots = k.step(k.cells(k.Q, 330 / big ** .75)["Distance"], .30, .18); c = k.mix(k.mul(k.step(scar, .3, .8), .9), c, k.mix(dots, (.31, .215, .135, 1), (.050, .028, .018, 1)))
    d = dict(c=c, r=k.add(.56, k.mul(fib, .22)), h=k.add(k.mul(fib, .0007 * big ** .4), k.mul(m1, .0004 * big ** .5)), spec=.4)
    if big > 1.5: d["c"], d["r"], d["h"] = lichen(k, d["c"], d["r"], d["h"], .42, .75, k.step(z, 5.5, .3)); run = k.noise(k.scaled(k.Q, 26, 26, .9), 1.0, 4, .6); d["c"] = k.mix(k.mul(k.step(run, .56, .72), .55), d["c"], (.030, .020, .018, 1))
    foot = k.step(z, .06 * big ** .75, .0); d = dusty(k, d, k.add(k.mul(foot, .62), .08)); s = splashes(k, .16 * big ** .6); d["c"] = k.mix(k.mul(s, .8), d["c"], k.shade(CLAY + (1,), .85)); return d
def husk(k, nv=5, big=1.0):
    S, Y = k.a("side"), k.a("up"); st = k.noise(k.xyz(k.mul(k.sep(k.uv)[0], 46.0), k.mul(Y, 2.2), k.rnd), 1.0, 4, .6); b = k.n(26 / big ** .7, 4); c = k.mix(k.step(st, .36, .66), (.070, .042, .029, 1), (.275, .205, .140, 1)); c = k.mix(k.mul(k.step(b, .5, .7), .6), c, (.36, .335, .30, 1)); c = k.mix(k.mul(k.step(b, .40, .25), .6), c, (.055, .032, .022, 1)); d = dict(c=c, r=.78, h=k.mul(st, .0006 * big ** .5), t=(.62, .40, .21, 1), tw=.32, spec=.35); return dusty(k, d, k.mul(k.step(k.sep(k.P)[2], .05 * big ** .7, 0), .55))
def dead_leaf(k, nv=5, big=1.0, dust=.7, tone=1.0):
    A, Y, V, W = k.a("side"), k.a("up"), k.a("vein"), k.a("whole"); b, m1 = k.n(9 / big, 5, .62), k.n(48 / big ** .7, 4, .62, off=2.0); st = k.noise(k.xyz(k.mul(A, 70.0), k.mul(Y, 9.0), k.rnd), 1.0, 4, .65); c = k.mix(k.step(b, .36, .62), (.150, .100, .066, 1), (.375, .325, .265, 1)); c = k.shade(c, k.add(.60, k.mul(st, .8))); c = k.mix(k.mul(k.step(m1, .58, .70), .75), c, (.055, .033, .023, 1)); c = k.mix(k.mul(k.step(V, .2, .9), .6), c, (.075, .046, .030, 1)); c = k.mix(k.mul(k.step(W, .5, .05), .5), c, (.50, .46, .40, 1)); d = dict(c=c, r=.82, h=k.add(k.mul(st, .0008 * big ** .5), k.mul(m1, .0005)), t=(.55, .36, .20, 1), tw=.26, spec=.3); d["c"] = k.shade(d["c"], k.mul(tone, k.add(.7, k.mul(k.rnd, .5)))); return dusty(k, d, k.mul(k.step(k.sep(k.P)[2], .10 * big ** .7, 0), dust))

# ---------------------------------------------------------------- clenchers
def finger(k):
    """Two sides. The back: old root, dull grey-brown, cracked skin, pale dust on top. The inside and the soft end: rust to liver, satin."""
    up, cr, vent, rn = k.a("up"), k.a("crease"), k.a("vent"), k.a("rnd"); ar, along = k.sep(k.uv)[0], k.sep(k.uv)[1]; m1, m2, f = k.n(38, 4, .6), k.n(130, 4, .62, off=2.2), k.n(620, 3, .6); one = k.sep(k.new("ShaderNodeTexWhiteNoise", noise_dimensions="1D").outputs["Color"]); k.put(k.nt.nodes[-2].inputs["W"], k.mul(k.rnd, 91.7))
    tip = k.step(k.add(up, k.mul(k.sub(m1, .5), .16)), .90, .985); inn = k.step(k.add(vent, k.mul(k.sub(m2, .5), .16)), .69, .75); soft = k.top(inn, k.mul(tip, .85))
    # the back
    v = k.xyz(k.mul(ar, 7.0), k.mul(along, 26.0), k.mul(rn, 31.0)); warp = k.v("ADD", v, k.v("SCALE", k.xyz(k.sub(m1, .5), k.sub(m2, .5), 0), scale=1.3)); fib = k.noise(k.xyz(k.mul(ar, 30.0), k.mul(along, 34.0), k.mul(rn, 9.0)), 1.0, 5, .68); c1 = k.cells(warp, 1.0, "DISTANCE_TO_EDGE")["Distance"]; c2 = k.cells(k.v("SCALE", warp, scale=2.7), 1.0, "DISTANCE_TO_EDGE")["Distance"]; old = k.n(17, 4, .62, off=5.5); crack = k.top(k.mul(k.step(c1, .075, .0), k.step(old, .36, .54)), k.mul(k.step(c2, .075, .0), k.step(m1, .50, .66), .6)); ringed = k.mul(k.step(k.m("SINE", k.add(k.mul(along, 1450.0), k.mul(m2, 9.0))), .35, .95), k.step(cr, .12, .45))
    bark = k.mix(k.step(k.add(m1, k.mul(k.sub(fib, .5), .8)), .36, .66), (.056, .043, .035, 1), (.172, .139, .112, 1)); bark = k.mix(k.mul(k.step(one[0], .4, 1.0), .55), bark, k.v("MULTIPLY", bark, (.70, .66, .72))); bark = k.shade(bark, k.add(.55, k.mul(fib, .55), k.mul(m2, .35))); worn = k.mul(k.bell(cr, .30, .12), k.step(m2, .46, .60)); bark = k.mix(k.mul(worn, .55), bark, (.235, .195, .155, 1)); bark = k.mix(k.mul(k.top(crack, k.mul(ringed, .7)), .86), bark, (.016, .011, .010, 1)); bark = k.mix(k.mul(k.step(vent, .52, .66), .6), bark, (.030, .019, .016, 1))
    # the inside
    ring = k.noise(k.xyz(k.mul(along, 560.0), k.mul(rn, 9.0), k.mul(ar, 1.5)), 1.0, 3, .6); flesh = k.mix(k.clamp(k.add(rn, k.mul(k.sub(m1, .5), .9), k.mul(k.sub(one[1], .5), .7))), (.098, .031, .022, 1), (.222, .079, .041, 1)); flesh = k.mix(k.mul(k.step(m2, .44, .72), k.step(vent, .80, .98), .42), flesh, (.268, .124, .074, 1)); flesh = k.mix(k.mul(tip, .55), flesh, (.190, .092, .062, 1)); flesh = k.mix(k.mul(k.step(cr, .38, .95), .62), flesh, (.034, .014, .012, 1)); flesh = k.shade(flesh, k.add(.62, k.mul(ring, .40), k.mul(m2, .34)))
    c = k.shade(k.mix(soft, bark, flesh), k.add(.80, k.mul(one[2], .40))); r = k.add(k.mul(k.inv(soft), .86), k.mul(soft, k.add(.42, k.mul(f, .18), k.mul(m1, .10)))); wr = k.noise(k.xyz(k.mul(ar, 34.0), k.mul(along, 60.0), rn), 1.0, 3, .6)
    h = k.add(k.mul(k.inv(soft), k.add(k.mul(fib, .0011), k.mul(crack, -.0013), k.mul(ringed, -.0006), k.mul(m2, .0006))), k.mul(soft, k.add(k.mul(wr, .00022), k.mul(ring, .00020), k.mul(m2, .00025))), k.mul(f, .00008)); d = dict(c=c, r=r, h=h, spec=k.add(.22, k.mul(soft, .20)), sss=.05, sss_c=.003); z = k.sep(k.P)[2]
    return dusty(k, d, k.add(k.mul(k.step(z, .028, -.004), .44), k.mul(k.step(k.up, .30, 1.0), k.add(.08, k.mul(k.inv(soft), .44))), k.mul(k.step(cr, .4, 1), .12), .02))
def crown(k):
    b, f = k.n(46, 5, .65), k.n(260, 4, .6); d = dict(c=k.shade(k.mix(k.step(b, .38, .62), (.045, .022, .016, 1), (.150, .088, .056, 1)), k.add(.6, k.mul(f, .8))), r=.85, h=k.add(k.mul(b, .003), k.mul(f, .0006)), spec=.3); return dusty(k, d, .50)
def hair(k): up = k.a("up"); return dict(c=k.mix(k.n(90, 2), (.20, .145, .105, 1), (.46, .38, .30, 1)), r=.5, t=(.55, .42, .30, 1), tw=.40, spec=.3)
def clay(k):
    """Crust the fist breaks up, in the colour the ground has there (clay, a colour of its own on every plant). Fresh breaks are darker."""
    up = k.a("up"); own = k.attr("clay", "Color", "INSTANCER"); c = k.mix(k.step(k.grey(own), .02, .01), own, CLAY + (1,)); m, g, f = k.n(26, 5, .62), k.n(150, 4, .62, off=1.9), k.n(520, 3, .6); cr = k.step(k.cells(k.Q, 47, "DISTANCE_TO_EDGE")["Distance"], .030, .0); c = k.shade(c, k.add(.52, k.mul(m, .44), k.mul(g, .40))); c = k.mix(k.mul(k.step(up, .92, .55), .62), c, k.v("MULTIPLY", c, (.56, .50, .45))); c = k.mix(k.mul(cr, k.step(m, .46, .62), .55), c, k.v("MULTIPLY", c, (.36, .31, .27)))
    return dict(c=c, r=.95, h=k.add(k.mul(m, .0030), k.mul(g, .0014), k.mul(f, .0004), k.mul(cr, k.step(m, .42, .6), -.0012)), spec=.2)
def pan(k):
    """The fine dust under a scribe's ball, with what it has written there: darker, denser clay at the bottom of every scratch, loose pale crumbs beside it."""
    own, g = k.attr("col", "Color"), k.a("groove"); P = k.new("ShaderNodeNewGeometry").outputs["Position"]; m, f, s = k.noise(P, 5.0, 5, .6), k.noise(P, 240, 3, .65), k.noise(P, 900, 2, .6); c = k.shade(k.mix(.12, own, (.50, .44, .36, 1)), k.add(.80, k.mul(m, .26), k.mul(f, .22))); c = k.mix(k.mul(k.step(g, .30, .95), .72), c, k.v("MULTIPLY", c, (.46, .41, .37))); return dict(c=c, r=.96, h=k.add(k.mul(f, .0010), k.mul(s, .0004)), spec=.18)
def dead_finger(k):
    m1, wr = k.n(60, 5, .65), k.noise(k.xyz(k.mul(k.sep(k.uv)[0], 40.0), k.mul(k.sep(k.uv)[1], 25.0), 0), 1.0, 4, .7); d = dict(c=k.shade(k.mix(k.step(m1, .36, .64), (.075, .046, .034, 1), (.300, .240, .190, 1)), k.add(.5, wr)), r=.86, h=k.add(k.mul(wr, .0012), k.mul(m1, .0008)), spec=.3); return dusty(k, d, .32)

RECIPES = {
    "sail front": (sail_front, {}), "sail back": (sail_back, {}), "sail rim": (sail_rim, {}), "sail stalk": (sail_stalk, {}), "sail husk": (husk, {}), "sail dead": (dead_leaf, {}),
    "tall front": (sail_front, dict(nv=7, big=4.5)), "tall back": (sail_back, dict(nv=7, big=4.5)), "tall rim": (sail_rim, dict(big=4.5)), "tall stalk": (sail_stalk, dict(big=6.0)), "tall husk": (husk, dict(big=6.0)), "tall dead": (dead_leaf, dict(big=4.5)),
}
# ---------------------------------------------------------------- horns
def horn_out(k):
    up, lip, rib, age = k.a("up"), k.a("lip"), k.a("rib"), k.a("age"); sc = k.sep(k.new("ShaderNodeObjectInfo").outputs["Color"])[0]; Q = k.Q; b, m1, m2, f = k.n(1.9, 4), k.n(9, 5, .6, off=1.7), k.n(44, 4, .62, off=4.1), k.n(300, 3, .65); u = k.sep(k.uv)[0]; an = k.mul(u, 6.2832); cy = k.xyz(k.mul(k.m("COSINE", an), 5.0), k.mul(k.m("SINE", an), 5.0), k.mul(up, 5.0)); run = k.noise(k.v("ADD", k.v("MULTIPLY", cy, (2.2, 2.2, .75)), k.xyz(k.mul(k.rnd, 40.0), 0, 0)), 1.6, 6, .68)
    g1 = k.noise(k.xyz(k.add(k.mul(up, 95.0), k.mul(m1, 1.6)), k.mul(k.rnd, 30.0), 0), 1.0, 2, .7); band = k.step(g1, .50, .66); thin = k.step(k.m("ABSOLUTE", k.sub(k.m("FRACT", k.add(k.mul(up, 130.0), k.mul(m1, 1.1), k.mul(rib, .25))), .5)), .10, .0); crest = k.step(k.add(rib, k.mul(k.sub(m2, .5), .6)), .35, .95)
    c = k.mix(k.step(b, .30, .68), (.400, .330, .255, 1), (.600, .535, .440, 1)); c = k.mix(k.mul(band, .42), c, (.300, .215, .145, 1)); c = k.mix(k.mul(thin, .32, k.step(m2, .35, .65)), c, (.150, .100, .070, 1)); c = k.mix(k.mul(k.inv(crest), .55), c, (.205, .155, .112, 1)); c = k.mix(k.mul(crest, k.step(m1, .42, .62), .5), c, (.680, .625, .535, 1))
    c = k.mix(k.mul(age, .62), c, k.mix(m1, (.185, .155, .130, 1), (.330, .290, .240, 1))); stain = k.mul(k.step(run, .47, .62), k.add(.45, k.mul(k.inv(lip), .45))); c = k.mix(k.mul(stain, .72), c, (.082, .058, .048, 1)); rust = k.mul(k.step(run, .43, .33), k.step(m1, .40, .62)); c = k.mix(k.mul(rust, .45), c, (.330, .170, .090, 1)); low = k.step(k.add(up, k.mul(k.sub(m1, .5), .10)), .16, .02); c = k.mix(k.mul(low, .85), c, (.075, .050, .038, 1)); c = k.shade(c, k.add(.74, k.mul(m2, .30), k.mul(f, .22)))
    pit = k.cells(Q, 120); hole = k.mul(k.step(pit["Distance"], .22, .10), k.m("GREATER_THAN", k.sep(pit["Color"])[0], .72)); c = k.mix(k.mul(hole, .8), c, (.050, .035, .028, 1)); h = k.add(k.mul(thin, -.0011), k.mul(band, .0016), k.mul(m2, .0045), k.mul(f, .0005), k.mul(hole, -.0016)); r = k.add(.50, k.mul(k.inv(crest), .25), k.mul(f, .16), k.mul(stain, .1))
    where = k.mul(k.step(k.add(k.mul(k.inv(up), .8), k.mul(age, .7), k.mul(k.sub(m1, .5), .8)), .22, .85), k.sub(1.0, k.mul(k.step(lip, .75, 1.0), .8))); c, r, h = lichen(k, c, r, h, .54, .42, where); thinm = k.step(lip, .45, 1.0); d = dict(c=c, r=r, h=h, t=k.mix(band, (.82, .56, .34, 1), (.55, .30, .16, 1)), tw=k.mul(thinm, .30), spec=.42); return dusty(k, d, k.mul(k.step(k.up, .35, .95), .34))
def horn_in(k):
    up, lip, rib = k.a("up"), k.a("lip"), k.a("rib"); m1, m2 = k.n(9, 5, .6, off=1.7), k.n(60, 4, .6, off=3.3); u = k.sep(k.uv)[0]; st = k.noise(k.xyz(k.mul(u, 70.0), k.mul(up, 7.0), k.rnd), 1.0, 4, .62); deep = k.step(k.add(lip, k.mul(k.sub(m1, .5), .30)), .92, .18); c = k.mix(k.step(st, .3, .7), (.330, .235, .160, 1), (.520, .425, .325, 1)); c = k.mix(k.mul(k.step(rib, .6, .2), .5), c, (.170, .100, .066, 1)); c = k.mix(deep, c, (.026, .017, .014, 1)); c = k.shade(c, k.add(.7, k.mul(m2, .6))); return dict(c=c, r=k.add(.52, k.mul(m2, .3)), h=k.add(k.mul(st, .0022), k.mul(m2, .0018)), t=(.82, .56, .34, 1), tw=k.mul(k.step(lip, .45, 1.0), .30), spec=.4)
def horn_rim(k): m, f = k.n(70, 4, .65), k.n(420, 3, .6); return dict(c=k.shade(k.mix(k.step(m, .4, .64), (.560, .490, .400, 1), (.300, .225, .160, 1)), k.add(.65, k.mul(f, .7))), r=.88, h=k.add(k.mul(m, .003), k.mul(f, .0008)), t=(.82, .56, .34, 1), tw=.18, spec=.3)
def horn_wood(k):
    cav, z = k.a("rib"), k.a("up"); b, m1, m2, f = k.n(5, 4), k.n(26, 5, .62), k.n(110, 4, .62), k.n(420, 3, .6); crest = k.step(k.add(cav, k.mul(k.sub(m1, .5), .9)), .55, .02); c = k.mix(k.step(m1, .36, .66), (.030, .019, .016, 1), (.120, .074, .050, 1)); c = k.mix(k.mul(crest, k.step(m2, .38, .62), .75), c, (.285, .260, .235, 1)); c = k.mix(k.mul(k.step(cav, .35, .9), .80), c, (.013, .009, .008, 1)); c = k.shade(c, k.add(.62, k.mul(f, .76)))
    fib = k.noise(k.xyz(k.mul(k.sep(k.uv)[0], 38.0), k.mul(k.sep(k.uv)[1], 9.0), k.rnd), 1.0, 4, .68); c = k.shade(c, k.add(.52, k.mul(fib, .96))); r = k.add(.68, k.mul(m2, .25)); h = k.add(k.mul(fib, .009), k.mul(m1, .004), k.mul(m2, .0035), k.mul(f, .0008)); c, r, h = lichen(k, c, r, h, .62, .55); d = dict(c=c, r=r, h=h, spec=.35); return dusty(k, d, k.add(k.mul(k.step(cav, .25, .8), k.step(k.up, -.1, .7), .55), k.mul(k.step(z, .10, .0), .50), k.mul(k.step(k.up, .6, 1.0), .22)))
# ---------------------------------------------------------------- beards
def thread(k):
    """Clear silver hair: most light goes straight through and comes out bright on the far side, so a curtain glows softly in front of sunlit ground."""
    up = k.a("up"); n = k.n(7, 3); c = k.mix(k.step(n, .30, .70), (.70, .72, .74, 1), (.90, .915, .93, 1)); c = k.mix(k.mul(k.step(up, .20, .0), .75), c, (.42, .33, .25, 1)); own = k.new("ShaderNodeHairInfo").outputs["Random"]; c = k.mix(k.mul(k.a("tone"), .85), k.shade(c, k.add(.74, k.mul(own, .26))), (.34, .265, .20, 1)); return dict(c=c, hair=(.22, .45))
def drop(k): return dict(glass=1.33)
def beard_wood(k): b, f = k.n(60, 5, .65), k.n(300, 4, .6); d = dict(c=k.shade(k.mix(k.step(b, .38, .62), (.028, .018, .016, 1), (.125, .085, .062, 1)), k.add(.6, k.mul(f, .8))), r=.55, h=k.add(k.mul(b, .003), k.mul(f, .0008)), spec=.45); return dusty(k, d, k.mul(k.step(k.up, .2, 1.0), .30))

# ---------------------------------------------------------------- tremblers, tuners, jacks
def skin(k):
    D, up, sd = k.a("dust"), k.a("up"), k.a("side"); b, m1, f = k.n(7, 4), k.n(42, 4, .6), k.n(380, 3, .62); vein = k.cells(k.v("ADD", k.scaled(k.Q, 1, 1, .3), k.v("SCALE", k.xyz(k.n(24, 4, .65), k.n(24, 4, .65, off=5.0), 0), scale=.09)), 15, "DISTANCE_TO_EDGE")["Distance"]; v2 = k.cells(k.Q, 85, "DISTANCE_TO_EDGE")["Distance"]; line = k.mul(k.step(vein, .035, .0), k.step(m1, .35, .6)); l2 = k.step(v2, .06, .0)
    c = k.mix(k.step(b, .34, .66), (.052, .022, .016, 1), (.120, .050, .028, 1)); c = k.mix(k.mul(k.step(up, .75, 1.0), .55), c, (.190, .105, .062, 1)); c = k.mix(k.mul(line, .55), c, (.024, .010, .009, 1)); c = k.mix(k.mul(l2, .25), c, (.030, .013, .011, 1)); c = k.mix(k.mul(k.step(sd, .5, .0), .5), c, (.235, .150, .095, 1)); d = dict(c=c, r=k.add(.34, k.mul(f, .16)), h=k.add(k.mul(line, .0006), k.mul(l2, .0002), k.mul(m1, .0008)), t=k.mix(k.top(line, k.mul(l2, .4)), (.62, .27, .12, 1), (.18, .06, .03, 1)), tw=.30, spec=.5)
    grain = k.add(k.mul(D, 1.0), k.mul(k.sub(f, .5), .55), k.mul(k.sub(m1, .5), .35)); m = k.mul(k.step(grain, .30, .62), .96); d["c"] = k.mix(m, c, k.shade((.60, .53, .43, 1), k.add(.70, k.mul(f, .5)))); d["r"] = k.add(k.mul(d["r"], k.inv(m)), k.mul(m, .96)); d["h"] = k.add(d["h"], k.mul(m, .0016), k.mul(k.mul(m, f), .0008)); d["tw"] = k.mul(d["tw"], k.inv(k.mul(m, .7))); return d
def skin_under(k): d = skin_plain(k); return d
def skin_plain(k): b, f = k.n(7, 4), k.n(200, 3, .6); vein = k.mul(k.step(k.cells(k.v("ADD", k.Q, k.v("SCALE", k.xyz(k.n(24, 4, .65), k.n(24, 4, .65, off=5.0), 0), scale=.09)), 15, "DISTANCE_TO_EDGE")["Distance"], .035, .0), k.step(k.n(12, 3, off=2.0), .38, .62)); return dict(c=k.mix(k.mul(vein, .5), k.shade(k.mix(k.step(b, .34, .66), (.115, .056, .036, 1), (.215, .120, .075, 1)), k.add(.7, k.mul(f, .6))), (.050, .022, .016, 1)), r=.55, h=k.mul(vein, .0010), t=k.mix(vein, (.62, .27, .12, 1), (.20, .07, .035, 1)), tw=.42, spec=.4)
def spoke(k): up = k.a("up"); b, fib = k.n(40, 4, .6), k.n(330, 4, .6); d = dict(c=k.shade(k.mix(k.step(k.add(up, k.mul(k.sub(b, .5), .5)), .15, .95), (.034, .021, .018, 1), (.330, .260, .190, 1)), k.add(.6, k.mul(fib, .8))), r=.62, h=k.add(k.mul(b, .0015), k.mul(fib, .0004)), spec=.4); return dusty(k, d, k.mul(k.step(k.sep(k.P)[2], .035, .0), .60))
def rod(k):
    up, p = k.a("up"), k.a("pitch"); z = k.sep(k.P)[2]; m1 = k.n(70, 3, .6); ring = k.noise(k.xyz(k.mul(k.sep(k.uv)[1], 150.0), k.mul(p, 90.0), 0), 1.0, 2, .6); c = k.mix(k.step(up, .02, .75), (.050, .026, .021, 1), (.410, .355, .285, 1)); c = k.mix(k.mul(k.step(ring, .54, .66), .75), c, (.040, .019, .016, 1)); old = k.a("old"); c = k.mix(k.mul(k.step(p, .45, 1.0), .6), c, k.v("MULTIPLY", c, (.52, .43, .38))); c = k.mix(k.mul(old, .88), c, k.mix(k.step(k.m("FRACT", k.mul(p, 7.3)), .3, .8), (.125, .108, .094, 1), (.300, .268, .228, 1))); c = k.shade(c, k.add(.62, k.mul(m1, .76))); return dusty(k, dict(c=c, r=k.add(.46, k.mul(old, .36)), h=k.mul(ring, .0004), spec=.4), k.mul(k.step(z, .045, 0), .50))
def weight(k): p = k.a("pitch"); m1, f = k.n(60, 4, .6), k.n(420, 3); c = k.mix(k.step(m1, .40, .62), (.030, .013, .014, 1), (.130, .044, .025, 1)); return dict(c=k.shade(c, k.add(.7, k.mul(f, .6))), r=k.add(.22, k.mul(m1, .30)), h=k.mul(m1, .0008), spec=.55)
def creeper(k): b, f = k.n(55, 5, .65), k.n(300, 4, .6); d = dict(c=k.shade(k.mix(k.step(b, .36, .62), (.036, .021, .018, 1), (.165, .105, .072, 1)), k.add(.6, k.mul(f, .8))), r=.78, h=k.add(k.mul(b, .0035), k.mul(f, .0008)), spec=.35); return dusty(k, d, k.add(.42, k.mul(k.step(k.up, .3, 1.0), .26)))
def jack_stem(k):
    up, dc = k.a("up"), k.a("disc"); b, f = k.n(50, 4, .6), k.n(340, 4, .62); z = k.sep(k.P)[2]; c = k.mix(k.step(b, .36, .64), (.026, .014, .019, 1), (.095, .048, .040, 1)); c = k.mix(k.mul(dc, k.step(f, .35, .65), .60), c, (.255, .215, .185, 1)); c = k.mix(k.mul(k.inv(dc), .55), c, (.012, .007, .008, 1)); return dusty(k, dict(c=c, r=k.add(.45, k.mul(f, .3)), h=k.add(k.mul(f, .0009), k.mul(b, .0010)), spec=.45), k.mul(k.step(z, .06, 0), .62))
def jack_stone(k):
    b, m1, m2, f = k.n(5, 4), k.n(26, 5, .62), k.n(110, 4, .65), k.n(520, 3, .6); z = k.sep(k.P)[2]; bed = k.noise(k.v("ADD", k.scaled(k.Q, 2.0, 2.0, 70.0), k.xyz(m1, m1, 0)), 1.0, 3, .6); c = k.mix(k.step(b, .34, .66), (.260, .225, .195, 1), (.440, .370, .290, 1)); c = k.mix(k.mul(k.step(bed, .55, .68), .5), c, (.150, .118, .100, 1)); c = k.shade(c, k.add(.60, k.mul(m2, .50), k.mul(f, .30))); r = .90; h = k.add(k.mul(m1, .008), k.mul(m2, .0032), k.mul(f, .0007), k.mul(bed, .0020)); c, r, h = lichen(k, c, r, h, .92, .9, k.step(k.up, -.25, .35)); return dusty(k, dict(c=c, r=r, h=h, spec=.3), k.mul(k.step(k.up, .6, 1.0), .30))
def ice(k):
    u, v, _ = k.sep(k.uv); up = k.a("up"); hairs = k.noise(k.xyz(k.mul(u, 1500.0), k.mul(v, 26.0), k.rnd), 1.0, 3, .6); coarse = k.noise(k.xyz(k.mul(u, 330.0), k.mul(v, 9.0), k.rnd), 1.0, 3, .6); return dict(ice=k.mix(hairs, (.70, .80, .86, 1), (.93, .96, .97, 1)), r=k.add(.10, k.mul(coarse, .22)), h=k.add(k.mul(hairs, .00035), k.mul(coarse, .0011)), white=k.add(.30, k.mul(k.step(hairs, .42, .66), .45), k.mul(k.inv(up), .15)))

# ---------------------------------------------------------------- scribes
def quill(k): up, one = k.a("up"), k.a("side"); c = k.shade(k.mix(k.step(up, .02, .34), (.085, .055, .042, 1), (.500, .500, .490, 1)), k.add(.62, k.mul(one, .56))); return dict(c=c, r=.46, t=(.74, .61, .47, 1), tw=k.mul(k.step(up, .0, .5), .38), spec=.45)
def hang(k): b, fib = k.n(46, 4, .6), k.noise(k.scaled(k.Q, 700, 700, 40), 1.0, 4, .65); d = dict(c=k.shade(k.mix(k.step(b, .36, .64), (.038, .022, .018, 1), (.150, .098, .068, 1)), k.add(.55, k.mul(fib, .9))), r=.68, h=k.add(k.mul(fib, .0009), k.mul(b, .0006)), spec=.38); return dusty(k, d, .10)
def ball(k):
    one = k.a("side"); b, m1, f = k.n(13, 4), k.n(62, 5, .64), k.n(430, 3, .62); e = k.cells(k.v("ADD", k.Q, k.v("SCALE", k.xyz(k.n(30, 3, off=1.0), k.n(30, 3, off=4.0), 0), scale=.035)), 27, "DISTANCE_TO_EDGE")["Distance"]; crack = k.mul(k.step(e, .055, .0), k.step(k.n(9, 3, off=6.0), .36, .56), k.m("LESS_THAN", one, 1.0)); c = k.mix(k.step(b, .34, .66), (.285, .222, .160, 1), (.460, .378, .288, 1)); c = k.mix(k.mul(k.step(m1, .54, .72), .55), c, (.150, .108, .078, 1)); grit = k.m("GREATER_THAN", one, .999); q = k.m("FRACT", k.mul(one, 7.3)); c = k.mix(grit, c, k.mix(q, (.095, .070, .062, 1), (.560, .490, .400, 1))); c = k.mix(k.mul(crack, .85), c, (.060, .040, .030, 1)); c = k.shade(c, k.add(.62, k.mul(m1, .45), k.mul(f, .30))); return dict(c=c, r=.92, h=k.add(k.mul(crack, -.0035), k.mul(m1, .0040), k.mul(f, .0009)), spec=.25)
def nib(k): up = k.a("up"); m1, f = k.n(55, 4, .6), k.n(380, 3); c = k.shade(k.mix(k.step(m1, .36, .64), (.420, .340, .245, 1), (.660, .590, .480, 1)), k.add(.70, k.mul(f, .55))); c = k.mix(k.mul(k.step(up, .55, 1.0), .7), c, (.330, .265, .200, 1)); return dict(c=k.mix(k.mul(k.step(up, .30, .0), .8), c, (.060, .038, .028, 1)), r=k.add(.30, k.mul(f, .25)), h=k.mul(m1, .0007), spec=.5)

# ---------------------------------------------------------------- litter
def lit_leaf(k): return dead_leaf(k, big=1.3, dust=.34, tone=.72)
def lit_stalk(k): up = k.a("up"); m, fib = k.n(14, 4, .6), k.noise(k.xyz(k.mul(k.sep(k.uv)[0], 60.0), k.mul(k.sep(k.uv)[1], 3.0), k.rnd), 1.0, 4, .65); d = dict(c=k.shade(k.mix(k.step(m, .36, .64), (.085, .056, .042, 1), (.290, .262, .230, 1)), k.add(.45, k.mul(fib, 1.05))), r=.84, h=k.mul(fib, .0016), spec=.3); d["c"] = k.mix(k.mul(k.step(up, .10, .0), .0), d["c"], (.5, .42, .32, 1)); return dusty(k, d, k.mul(k.step(k.sep(k.P)[2], .05, 0), .36))
RECIPES |= {"beard thread": (thread, {}), "beard drop": (drop, {}), "beard wood": (beard_wood, {}), "skin": (skin, {}), "skin under": (skin_plain, {}), "skin rim": (skin_plain, {}), "spoke": (spoke, {}), "rod": (rod, {}), "weight": (weight, {}), "creeper": (creeper, {}), "jack stem": (jack_stem, {}), "jack stone": (jack_stone, {}), "jack ice": (ice, {}),
            "scribe bark": (sail_stalk, dict(big=2.6)), "scribe quill": (quill, {}), "scribe root": (hang, {}), "scribe ball": (ball, {}), "scribe nib": (nib, {}),
            "dry leaf": (lit_leaf, {}), "dry stalk": (lit_stalk, {}), "dry husk": (husk, dict(big=1.6))}
RECIPES |= {"horn outside": (horn_out, {}), "horn inside": (horn_in, {}), "horn rim": (horn_rim, {}), "horn wood": (horn_wood, {}), "clench finger": (finger, {}), "clench crown": (crown, {}), "clench hair": (hair, {}), "clench dead": (dead_finger, {}), "clench clay": (clay, {}), "scribe pan": (pan, {})}
SETS = {"scribe": ["scribe bark", "scribe quill", "scribe root", "scribe ball", "scribe nib"], "bob": ["scribe bark", "scribe quill", "scribe root", "scribe ball", "scribe nib"], "beard": ["beard thread", "beard drop", "beard wood"], "trembler": ["skin", "skin under", "skin rim", "spoke"], "tuner": ["rod", "weight", "creeper"], "jack": ["jack stem", "jack stone", "jack ice"], "litter": ["dry leaf", "dry stalk", "dry husk", "horn outside", "horn inside"], "horn": ["horn outside", "horn inside", "horn rim", "horn wood"], "clencher": ["clench finger", "clench crown", "clench hair", "clench dead", "clench clay"], "sail": ["sail front", "sail back", "sail rim", "sail stalk", "sail husk", "sail dead"], "tall": ["tall front", "tall back", "tall rim", "tall stalk", "tall husk", "tall dead"]}

# ---------------------------------------------------------------- middle and far: the same colours without the fine print, lit by the slow light beyond 100 m
def _inst(k, name): return k.once("i_" + name, lambda: k.attr(name, "Fac", "INSTANCER"))
def _back(k): return k.once("back", lambda: k.new("ShaderNodeNewGeometry").outputs["Backfacing"])
def _var(k, scale, lo=.70, hi=1.30): return k.add(lo, k.mul(k.noise(k.v("ADD", k.P, k.v("SCALE", (1.0, .61, .37), scale=k.mul(_inst(k, "tone"), 53.0))), scale, 3), hi - lo))
def _frosted(k, d, amount=1.0): f = k.mul(_inst(k, "frost"), amount); d["c"] = k.mix(f, d["c"], FROST + (1,)); d["slow"] = k.mix(f, d.get("slow", d["c"]), FROST + (1,)); return d
def f_leaf(k, big=1.0):
    A, Y, W, t = k.a("side"), k.a("up"), k.a("whole"), _inst(k, "tone"); c = k.shade(k.mix(t, (.0085, .0057, .0082, 1), (.0180, .0112, .0092, 1)), _var(k, 6 / big, .6, 1.4)); st = k.step(k.m("COSINE", k.mul(A, (5.75 if big < 2 else 7.75) * 6.2832)), .55, 1.0); c = k.mix(k.mul(st, .16), c, (.170, .125, .090, 1)); c = k.mix(k.mul(k.step(W, .5, .0), k.step(A, .02, .05), .8), c, (.215, .160, .110, 1)); c = k.mix(k.mul(k.step(Y, .16, -.12), .45 if big < 2 else .10), c, CLAY + (1,)); hem = k.step(A, .885, .93); silver = k.shade((.270, .288, .300, 1), _var(k, 9 / big, .7, 1.3)); on = k.top(hem, _back(k)); return _frosted(k, dict(c=k.mix(on, c, silver), r=k.add(.49, k.mul(on, .35)), spec=k.add(.10, k.mul(st, .08)), tint=(.94, .84, .98, 1), slow=k.mix(on, k.v("ADD", c, (.010, .0088, .0092)), silver)))
def f_back(k): return _frosted(k, dict(c=k.shade((.262, .280, .292, 1), _var(k, 9)), r=.85, spec=.2))
def _flat(c, r=.75, spec=.35, scale=9.0): return lambda k: _frosted(k, dict(c=k.shade(c + (1,), _var(k, scale)), r=r, spec=spec), .8)
def f_finger(k):
    up, vent, t = k.a("up"), k.a("vent"), _inst(k, "tone"); one, two = k.m("FRACT", k.mul(t, 17.3)), k.m("FRACT", k.mul(t, 41.7)); inn = k.top(k.step(vent, .55, .85), k.mul(k.step(up, .80, 1.0), .7)); flesh = k.mix(t, (.086, .029, .022, 1), (.174, .063, .038, 1)); flesh = k.mix(k.mul(k.step(up, .60, 1.0), .40), flesh, (.204, .102, .070, 1)); flesh = k.mix(k.mul(k.step(up, .40, .03), .6), flesh, (.040, .018, .014, 1)); bark = k.mix(one, (.075, .058, .047, 1), (.150, .120, .096, 1)); c = k.mix(inn, bark, flesh); c = k.mix(.10, c, CLAY + (1,)); return _frosted(k, dict(c=k.shade(c, k.mul(_var(k, 30), k.add(.70, k.mul(two, .50)))), r=.62, spec=.3), .9)
def f_horn(k): up, lip = k.a("up"), k.a("lip"); c = k.mix(k.step(k.noise(k.xyz(k.mul(up, 24.0), k.mul(_inst(k, "tone"), 9.0), 0), 1.0, 2), .44, .66), (.485, .410, .320, 1), (.405, .328, .250, 1)); c = k.mix(k.mul(k.step(_var(k, 3.5, 0, 1), .45, .62), k.step(up, .75, .25), .55), c, (.150, .115, .090, 1)); c = k.mix(k.mul(k.step(up, .38, .0), .8), c, (.130, .098, .076, 1)); c = k.mix(_back(k), c, k.mix(k.step(lip, .9, .3), (.36, .27, .19, 1), (.030, .020, .016, 1))); return _frosted(k, dict(c=k.shade(c, k.mul(_var(k, 5), .69)), r=.7, spec=.3), .5)
def f_skin(k): D = k.a("dust"); return _frosted(k, dict(c=k.mix(k.step(D, .10, .55), k.shade((.170, .098, .066, 1), _var(k, 8)), (.52, .45, .36, 1)), r=.6, spec=.4))
FAR = {"scribe bark": _flat((.115, .080, .062), scale=2.0), "scribe quill": _flat((.385, .380, .370)), "scribe root": _flat((.105, .070, .052)), "scribe ball": _flat((.345, .280, .212)), "scribe nib": _flat((.50, .43, .33)), "sail front": f_leaf, "tall front": lambda k: f_leaf(k, 4.5), "sail back": f_back, "tall back": f_back, "sail rim": f_back, "tall rim": f_back, "sail stalk": _flat((.115, .078, .060)), "tall stalk": _flat((.150, .115, .095), scale=2.0), "sail husk": _flat((.20, .15, .105)), "tall husk": _flat((.20, .15, .105)), "sail dead": _flat((.24, .19, .145)), "tall dead": _flat((.24, .19, .145)),
       "clench finger": f_finger, "clench crown": _flat((.09, .055, .04)), "clench hair": _flat((.4, .3, .2)), "clench dead": _flat((.19, .145, .11)), "clench clay": _flat(CLAY, .95), "horn outside": f_horn, "horn inside": _flat((.10, .075, .055)), "horn rim": _flat((.42, .35, .27)), "horn wood": _flat((.085, .060, .046)), "beard thread": _flat((.40, .385, .36), .5), "beard wood": _flat((.08, .055, .045)),
       "skin": f_skin, "skin under": f_skin, "skin rim": f_skin, "spoke": _flat((.12, .085, .065)), "rod": _flat((.25, .205, .16)), "weight": _flat((.07, .028, .02), .4), "creeper": _flat((.12, .08, .06)), "jack stem": _flat((.06, .036, .034)), "jack stone": _flat((.36, .305, .245)), "jack ice": _flat((.66, .73, .78), .4), "dry leaf": _flat((.21, .165, .125)), "dry stalk": _flat((.21, .175, .145)), "dry husk": _flat((.18, .135, .095))}
def shader(k, d):
    """Recipe -> shader socket."""
    nor = None
    if d.get("h") is not None: bp = k.new("ShaderNodeBump"); k.put(bp.inputs["Height"], d["h"]); bp.inputs["Distance"].default_value = 1.0; bp.inputs["Strength"].default_value = d.get("bump", 1.0); nor = bp.outputs[0]
    if "hair" in d:
        b = k.new("ShaderNodeBsdfHairPrincipled", parametrization="COLOR"); k.put(b.inputs["Color"], d["c"]); b.inputs["Roughness"].default_value, b.inputs["Radial Roughness"].default_value = d["hair"]; b.inputs["Coat"].default_value = .4; b.inputs["IOR"].default_value = 1.45; [setattr(q, "default_value", .15) for q in b.inputs if q.name in ("Random Roughness",)]; return b.outputs[0]
    if "glass" in d:      # clear water: light only passes through and glints on the outside. True glass also throws the sun back from inside, which turns every small drop into a white disc
        g = k.new("ShaderNodeBsdfRefraction"); g.inputs["IOR"].default_value = d["glass"]; g.inputs["Roughness"].default_value = 0; g.inputs["Color"].default_value = (.97, .985, 1, 1); s = k.new("ShaderNodeBsdfAnisotropic"); s.inputs["Roughness"].default_value = .16; f = k.new("ShaderNodeFresnel"); f.inputs["IOR"].default_value = d["glass"]; w = k.new("ShaderNodeMixShader"); k.put(w.inputs[0], f.outputs[0]); k.put(w.inputs[1], g.outputs[0]); k.put(w.inputs[2], s.outputs[0])
        l = k.new("ShaderNodeLightPath"); t = k.new("ShaderNodeBsdfTransparent"); t.inputs["Color"].default_value = (.86, .88, .90, 1); e = k.new("ShaderNodeMixShader"); k.put(e.inputs[0], l.outputs["Is Shadow Ray"]); k.put(e.inputs[1], w.outputs[0]); k.put(e.inputs[2], t.outputs[0]); return e.outputs[0]
    if "ice" in d:         # fibres of clear ice: part glass, part white where the fibres scatter
        g = k.new("ShaderNodeBsdfPrincipled"); k.put(g.inputs["Base Color"], d["ice"]); k.put(g.inputs["Roughness"], d["r"]); g.inputs["IOR"].default_value = 1.31; g.inputs["Transmission Weight"].default_value = 1.0; k.put(g.inputs["Normal"], nor); a, t = k.new("ShaderNodeBsdfDiffuse"), k.new("ShaderNodeBsdfTranslucent"); [(k.put(x.inputs[0], (.80, .86, .90, 1)), k.put(x.inputs["Normal"], nor)) for x in (a, t)]; w = k.new("ShaderNodeMixShader"); k.put(w.inputs[1], a.outputs[0]); k.put(w.inputs[2], t.outputs[0]); m = k.new("ShaderNodeMixShader"); k.put(m.inputs[0], d["white"]); k.put(m.inputs[1], g.outputs[0]); k.put(m.inputs[2], w.outputs[0]); return m.outputs[0]
    b = k.new("ShaderNodeBsdfPrincipled"); k.put(b.inputs["Base Color"], d["c"]); k.put(b.inputs["Roughness"], d["r"]); k.put(b.inputs["Specular IOR Level"], d.get("spec", .5)); k.put(b.inputs["Specular Tint"], d.get("tint")); k.put(b.inputs["Normal"], nor)
    if d.get("sheen"): b.inputs["Sheen Weight"].default_value = d["sheen"]; b.inputs["Sheen Roughness"].default_value = .45
    if d.get("aniso"): t = k.new("ShaderNodeTangent", direction_type="UV_MAP", uv_map="uv"); b.inputs["Anisotropic"].default_value = d["aniso"]; k.put(b.inputs["Tangent"], t.outputs[0])
    if d.get("sss"): b.inputs["Subsurface Weight"].default_value = d["sss"]; b.inputs["Subsurface Scale"].default_value = d["sss_c"]; b.inputs["Subsurface Radius"].default_value = (1.0, .38, .20)
    if d.get("coat"): b.inputs["Coat Weight"].default_value = d["coat"]; b.inputs["Coat Roughness"].default_value = d.get("coat_r", .15)
    o = b.outputs[0]
    if d.get("tw") is not None: tl = k.new("ShaderNodeBsdfTranslucent"); k.put(tl.inputs[0], d["t"]); k.put(tl.inputs["Normal"], nor); mx = k.new("ShaderNodeMixShader"); k.put(mx.inputs[0], d["tw"]); k.put(mx.inputs[1], o); k.put(mx.inputs[2], tl.outputs[0]); o = mx.outputs[0]
    return o
def colour(k, name, far=True):
    """Plain colour of a surface as a socket, to feed into slowlight.use(k, colour). far=True: the cheap one made for distance (with a little added for the leaf's shine)."""
    k = k if isinstance(k, N) else N(k.nt)
    if far and name in FAR: d = FAR[name](k); return d.get("slow", d["c"])
    f, a = RECIPES[name]; return f(k, **a)["c"]
def get(name, far=False, night=.12):
    key = f"plant {name}{' far' if far else ''}"
    if key in bpy.data.materials: return bpy.data.materials[key]
    m = bpy.data.materials.new(key); m.use_nodes = True; m.node_tree.nodes.clear(); m.cycles.emission_sampling = "NONE"; k = N(m.node_tree); out = k.new("ShaderNodeOutputMaterial")
    if far and name in FAR:
        d = FAR[name](k); mx = k.new("ShaderNodeMixShader"); k.put(mx.inputs[0], k.step(k.v("DISTANCE", k.new("ShaderNodeNewGeometry").outputs["Position"], tuple(world.EYE)), 84, 116)); k.put(mx.inputs[1], shader(k, d)); k.put(mx.inputs[2], SL.use(k, d.get("slow", d["c"]), night=night)[0]); k.put(out.inputs[0], mx.outputs[0]); return m
    f, a = RECIPES[name]; k.put(out.inputs[0], shader(k, f(k, **a))); return m
def mats(kind, far=False): return [get(n, far) for n in SETS[kind]]
