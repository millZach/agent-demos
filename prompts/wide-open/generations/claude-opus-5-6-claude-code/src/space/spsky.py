"""Sky, stars and the river (one ribbon: water on the land, stars in the sky). Scene coordinates (see sppath.O)."""
import math, os
import bpy
import numpy as np
import spkit as kit
import sppath as P
from spkit import N
from sppath import R, O, B, smooth

HERE = os.path.dirname(os.path.abspath(__file__))
SUN_AZ = math.radians(-14); SUN = np.array([math.sin(SUN_AZ), math.cos(SUN_AZ), 0])
BLOOM = (29.12, 30.12)                                                     # until the first moment our sky is exactly the room's, then the Milky Way blooms out of itself until the second
BEATS = [P.M_(k) for k in (2, 6, 10, 14)]                               # on every second beat of the music (28.61, 29.78, 30.95, 32.12 s) a soft swell of light starts out over the jungle


def clock_group():
    """All numbers of the shaders that change with time sit in one group: t (film seconds), F (metres the star river has flowed), up (0 on the land, 1 among the stars)."""
    g = bpy.data.node_groups.get("space clock")
    if g: return g
    g = bpy.data.node_groups.new("space clock", "ShaderNodeTree"); o = g.nodes.new("NodeGroupOutput")
    for i, k in enumerate(("t", "F", "up", "drop", "join", "pace")):
        g.interface.new_socket(k, in_out="OUTPUT", socket_type="NodeSocketFloat"); v = g.nodes.new("ShaderNodeValue"); v.name = k; g.links.new(v.outputs[0], o.inputs[i])
    g.use_fake_user = True; return g


def clock(n):
    q = n.t.nodes.new("ShaderNodeGroup"); q.node_tree = clock_group(); return q.outputs


def set_clock(frames):
    """pace = metres we fly from one frame to the next."""
    g = clock_group()
    for k, fn in (("t", lambda t: t), ("F", flow), ("up", lambda t: smooth(33.25, 34.5, t)), ("drop", lambda t: 1 - smooth(31.0, 32.0, t)), ("join", lambda t: 1 - smooth(*BLOOM, t)), ("pace", lambda t: float(np.linalg.norm(P.eye(t + 1 / 120)["pos"] - P.eye(t - 1 / 120)["pos"])))): kit.fast_keys(g, f'nodes["{k}"].outputs[0].default_value', frames, [fn(f / 60) for f in frames])


# metres a second that we are faster than the stream of stars round us
_g = P._g; _rv = P.eyes._pchip([29.0, 32.6, 33.4, 33.9, 34.3, 34.6, 34.82, 35.02, 36.03, 36.38, 37.13, 38.6], [8, 200, 1300, 1000, 480, 150, 26, .50, .50, 12, 30, 34])(_g); _RV = np.r_[0, np.cumsum((_rv[1:] + _rv[:-1]) / 2 / 480)]; _RV -= np.interp(33.3 + P.LATE, _g, _RV)


def flow(t):
    """How far the stream has run (0 at 35.63 s, when stream metres = river metres)."""
    return P.along(t) - P.along(33.3 + P.LATE) - float(np.interp(t, _g, _RV))


def rings(n, r, t, w=45.0, high=1.0):
    """Swells of light (and of lifted canopy) that roll out from the maloca, one on every second beat, slow enough to follow with the eyes: 105 m out after 1 s, 300 m after 2, 585 m after 3. A place takes about half a second to brighten and as long to calm down.
    They are gone before we race over the land (32.3 to 32.9 s), else we would fly through them and they would flicker. Works in shaders and in geometry nodes."""
    s = 0.0
    for b in BEATS:
        a = n.max(n.sub(t, b), 0.0); d = n.div(n.sub(r, n.add(n.mul(a, 60.0), n.mul(a, a, 45.0))), n.add(w, n.mul(a, w, .75))); s = n.add(s, n.mul(n.math("EXPONENT", n.mul(d, d, -1.0)), n.ramp(a, 0, .45), n.inv(n.ramp(a, 3.0, 4.2))))
    return n.mul(s, n.inv(n.ramp(t, 32.3, 32.9)), high * float(os.environ.get("RINGS", 1)))          # RINGS=0: without them, for comparing


# the river of stars runs through this plane of the sky
POLE = np.array((-.806187, -.013840, -.591499))            # as painted into tex/dome.png (spdome.py)


OVERHEAD = np.stack([(lambda a, e: np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)]))(math.radians(142), math.radians(33))] * 3)      # filled in just below
_z = OVERHEAD[0]; _y = P.unit(np.cross(_z, POLE)); OVERHEAD = np.stack([np.cross(_y, _z), _y, _z], 1)            # turns straight up into the brightest stretch of the painted river
ROOM_BELT = P.unit(np.array((.986, .131, .105))); _z = P.unit(np.array((0, 0, 1.)) - ROOM_BELT * ROOM_BELT[2]); OVERHEAD = OVERHEAD @ np.stack([ROOM_BELT, np.cross(_z, ROOM_BELT), _z], 1).T          # and lays that river along the belt of the room's sky


def dome():
    """The sky among the stars, all round, as a node group: give it a world direction, get the light of the painted gas clouds and that of the stars (add them). Shared with `time`.
    q = nodes.new("ShaderNodeGroup"); q.node_tree = spsky.dome()     then dome_sharp(width of the picture in pixels, horizontal view in degrees)"""
    t = bpy.data.node_groups.get("space dome")
    if t: return t
    t = bpy.data.node_groups.new("space dome", "ShaderNodeTree"); t.interface.new_socket("Direction", in_out="INPUT", socket_type="NodeSocketVector"); t.interface.new_socket("Gas", in_out="OUTPUT", socket_type="NodeSocketColor"); t.interface.new_socket("Stars", in_out="OUTPUT", socket_type="NodeSocketColor"); n = N(t); i = t.nodes.new("NodeGroupInput"); o = t.nodes.new("NodeGroupOutput"); d = n.vec("NORMALIZE", i.outputs[0])
    e = t.nodes.new("ShaderNodeTexEnvironment"); e.image = picture("dome"); e.interpolation = "Cubic"; n.set(e.inputs[0], d); gas = n.vscale(n.vec("MULTIPLY", e.outputs[0], e.outputs[0]), 4.0 * .85); hb = n.dot(d, tuple(POLE)); band = n.math("EXPONENT", n.mul(hb, hb, -9.0))
    # stars as a camera sees them: very many faint ones under a pixel, few middle ones, some thirty bright ones; in loose crowds, more of them along the river of stars
    pix = n.value("pixel", .0006); dens = n.mul(n.add(.55, n.mul(band, 1.9)), n.ramp(n.noise(d, 5.0, 4, .6), .34, .70, .30, 2.0)); st = None
    for k, (sc, a0, top) in enumerate(((31., .026, 9.0), (110., .015, .90), (290., .011, .45), (560., .012, .16))):
        v = t.nodes.new("ShaderNodeTexVoronoi"); n.set(v.inputs["Vector"], n.vec("ADD", d, (k * 3.1, k * 1.7, 0))); v.inputs["Scale"].default_value = sc; r1, r2, r3 = n.xyz(v.outputs["Color"]); L = n.min(n.div(n.mul(dens if k else n.pow(dens, .4), a0), n.max(r1, .0005)), top)
        u = n.div(v.outputs["Distance"], n.mul(pix, sc, n.add(.56, n.mul(n.math("SQRT", L), .30)))); b = n.math("EXPONENT", n.mul(u, u, -1.0)); tint = n.cramp(r2, [(0, (1, .70, .48)), (.25, (1, .86, .72)), (.55, (1, .97, .94)), (1, (.80, .88, 1))]); a = n.vscale(tint, n.mul(b, L, 1.6)); st = a if st is None else n.vec("ADD", st, a)
    t.links.new(gas, o.inputs[0]); t.links.new(st, o.inputs[1]); t.use_fake_user = True; return t


def shared_world(eye, join=2102, name="shared sky", gas=1.0, stars=1.0):
    """The same sky for another part, turned so that at film frame `join` it stands exactly where it stands in ours. eye: the other part's camera matrix (4x4 or 3x3, world) at that frame. Makes and sets a new world; returns it."""
    S_ = np.asarray(P.eye(join / 60 + P.LATE)["m"])[:3, :3]; T_ = np.asarray(eye, float)[:3, :3]; T_ = T_ / np.linalg.norm(T_, axis=0); M = S_ @ T_.T; w = bpy.data.worlds.new(name); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes.clear(); n = N(w.node_tree); d = n("ShaderNodeTexCoord", out="Generated")
    q = n.t.nodes.new("ShaderNodeGroup"); q.node_tree = dome(); n.set(q.inputs[0], n.join(*(n.dot(d, tuple(r)) for r in M))); b = n("ShaderNodeBackground", n.vec("ADD", n.vscale(q.outputs[0], gas), n.vscale(q.outputs[1], stars)), 1.0); o = n.t.nodes.new("ShaderNodeOutputWorld"); n.t.links.new(b, o.inputs[0]); w.cycles.sampling_method = "NONE"; return w


def dome_sharp(width, hfov=75.0): dome().nodes["pixel"].outputs[0].default_value = 2 * math.tan(math.radians(hfov) / 2) / max(1700, width)


def grown(n, c, r):
    """How far the bloom has come at a place: 0 all along at the start, 1 everywhere at the end. r = 0 where it begins, about 1.3 where it arrives last. Things grow outwards, nothing fades in as a whole."""
    k = n.inv(c[4]); return n.max(n.ramp(n.sub(n.mul(k, 1.95), r), 0.0, .42), n.ramp(k, .80, 1.0))


def unwound(n, d, off):
    """Where the bloom of the sky comes first (0) and last: it begins where the golden heart stood in the open roof, at the zenith, and runs outwards along three arms wound like those of the gold, soonest along the belt of the Milky Way."""
    x, y, z = n.xyz(d); a = n.math("ARCCOSINE", n.math("MINIMUM", n.max(z, 0.0), .99999)); arm = n.add(.5, n.mul(.5, n.sin(n.mul(3.0, n.sub(n.math("ARCTAN2", n.mul(y, -1.0), x), n.mul(1.45, n.math("LOGARITHM", n.add(a, .03), math.e)))))))
    return n.max(n.add(n.add(n.mul(a, .62), n.mul(off, .55)), n.add(n.mul(n.inv(arm), n.mul(n.ramp(a, .02, .30), .26)), n.mul(n.sub(n.noise(d, 3.0, 5, .6), .36), .45))), 0.0)


def room_sky(tree, d):
    """The sky over the room, exactly as river/env.py makes it from 28.5 s on (numbers from river/sky.py): plain sky, light of the stars, light of the Milky Way, how far from the middle of its belt (0..1)."""
    import parts
    m = parts.get("river", "nodes"); G, X = m.G, m.X; g = G(tree); d = X(g, d, True); S = parts.get("river", "sky").state(29.7); x, y, z = g.sep(d); e = {}
    for k, v in S.items():
        if isinstance(v, (tuple, list, np.ndarray)) and len(v) == 3: e[k] = g.xyz(*(float(q) for q in v))
        elif isinstance(v, (int, float, np.floating)): o = g.node("ShaderNodeValue"); o.outputs[0].default_value = float(v); e[k] = X(g, o.outputs[0])
    base = parts.get("river", "env")._base(g, e, d)[1]
    # lower than 54 degrees, where the room never shows it, the belt bends over to the place where our river comes up
    low = (y - z * .72).max(0.0); low = low * low / (low + .1) * .45
    stars = None; lat = d.dot((.986, .131, .105)) - low; wob = lat + (g.noise(d, 2.6, 3) - .5) * .10; belt = ((wob * wob) * -34.0).exp()
    for sc, rad, pw, br in ((26.0, 1.70, .62, 15.0), (62.0, 1.10, .55, 3.6), (150.0, .90, .45, 1.15), (290.0, .80, .30, .34)):
        dist, rnd = g.voronoi(d, sc, out=("Distance", "Color")); r1, r2, _ = g.sep(rnd); u = dist / (.00080 * sc * rad); core = (u * u * -1.0).exp(); q = ((r1 - pw) / (1 - pw)).max(0.0)
        tint = g.ramp(r2, [(0, (1, .52, .28)), (.25, (1, .78, .55)), (.55, (1, .95, .90)), (1, (.62, .76, 1))], "LINEAR"); one = tint * tint * ((core + (u * -1.1).exp() * .035) * (q ** 5.0) * br * g.step(1.0 - float(S["stars"]), 1.18 - float(S["stars"]), q) * (.50 + belt * 1.3)); stars = one if stars is None else stars + one
    cl = g.noise(d + (g.noise(d, 3.0, 3, color=True) - (.5, .5, .5)) * .22, 4.2, 8, .60); lane = g.noise(d * (1.0, .55, 1.0) + (g.noise(d, 5.0, 4, color=True) - (.5, .5, .5)) * .16 + (3, 1, 2), 5.0, 8, .62); core = (wob * wob * -210.0).exp()
    dust = g.step(.475, .60, lane) * g.step(.05, .55, core) * .86; cloud = belt * g.step(.22, .80, cl) * .60 + core * (g.step(.26, .74, cl) * .95 + .30); grain = g.lerp(g.noise(d, 150.0, 5, .80), .05, 1.95)
    col = g.mix(core, (.24, .28, 1.0), (1.0, .56, .27)); col = g.mix(g.step(.52, .72, g.noise(d + (7, 7, 7), 3.4, 5, .6)) * .55, col, (1.0, .16, .52)); milk = col * (cloud * grain * (1.0 - dust) * float(S["milk"]) * .175)
    clear = g.step(.02, .25, z) * g.light("Is Camera Ray"); return base.s, (stars * clear).s, (milk * clear).s, wob.abs().s




def rosy(n, col, k, lo=.48, hi=.74):
    """Turns beige and pale yellow light into rose of the same brightness, where k is 1. Everything that is not yellowish stays as it is."""
    r, g, b = n.xyz(col); lum = n.add(n.mul(r, .3), n.mul(g, .5), n.mul(b, .2)); y = n.mul(n.ramp(n.div(r, n.max(b, .0001)), .72, 1.05), n.ramp(n.div(g, n.max(r, .0001)), lo, hi)); return n.mix(n.mul(y, k), col, n.vscale((1.30, .56, 1.16), lum))


def around(n, d, at, deg): return n.math("EXPONENT", n.mul(n.div(n.sub(1.0, n.dot(d, tuple(P.unit(np.array(at, float))))), 1 - math.cos(math.radians(deg))), -1.0))


BEIGE = [((-.443, .420, .792), 10.0), ((-.500, .065, .863), 11.0)]          # two beige clouds in the painted sky: beside the river in the bloom (1812 to 1860) and over the last star (2196 to 2214). Only our own sky is changed, not dome() that `time` uses, and at 37.25 s nothing of it is left


def world():
    w = bpy.data.worlds.new("space sky"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes.clear(); n = N(w.node_tree); d = n.vec("NORMALIZE", n("ShaderNodeTexCoord", out="Generated")); x, y, z = n.xyz(d); c = clock(n); up = c[2]
    az = n.dot(n.vec("NORMALIZE", n.join(x, y, 0.0)), tuple(SUN)); side = n.pow(n.add(n.mul(az, .5), .5), 2.0); h = n.max(z, 0.0); low = n.math("EXPONENT", n.mul(h, -9.0)); mid = n.math("EXPONENT", n.mul(h, -2.6))
    zen = (.0075, .0155, .050); col = n.mix(mid, zen, n.mix(side, (.030, .034, .100), (.085, .070, .165))); col = n.mix(low, col, n.mix(side, (.120, .085, .160), (.95, .36, .23)))
    fire = n.mul(n.pow(side, 6.0), n.math("EXPONENT", n.mul(h, -24.0))); col = n.mix(1.0, col, n.mix(fire, (0, 0, 0), (1.9, .78, .26)), "ADD")
    # long thin clouds lit from under the horizon
    q = n.join(n.div(x, n.add(h, .10)), n.div(y, n.add(h, .10)), 0.0); cl = n.noise(n.vec("MULTIPLY", q, (.55, 1.7, 1)), 1.0, 7, .58, .5); cl = n.mul(n.ramp(cl, .52, .74), n.ramp(h, .015, .07), n.inv(n.ramp(h, .22, .55))); col = n.mix(n.mul(cl, .8), col, n.mix(side, (.13, .10, .20), (1.05, .40, .32)))
    # up among the stars the glow of the land is gone. Straight after the drop we look up through the dusk: overhead it is night already (there the richest part of the sky stands over us)
    over = n.mul(n.ramp(h, .30, .85), c[3], .92); up = n.max(n.max(up, over), n.mul(n("ShaderNodeLightPath", out="Is Glossy Ray"), n.ramp(c[2], .03, .50)));          # what the star river mirrors and bends leaves the evening glow behind sooner than we do, else its rim shines pale
    turn = n.math("GREATER_THAN", c[3], 0.0); q = n.t.nodes.new("ShaderNodeGroup"); q.node_tree = dome(); n.set(q.inputs[0], n.vec("ADD", n.vscale(d, n.inv(turn)), n.vscale(n.join(*(n.dot(d, tuple(r)) for r in OVERHEAD)), turn)))
    early_, late_ = (around(n, d, *v) for v in BEIGE); gas = rosy(n, q.outputs[0], n.max(n.mul(early_, turn), n.mul(late_, n.inv(turn), n.inv(n.ramp(c[0], 37.0, 37.25)))))
    col = n.mix(up, col, gas); col = n.vec("ADD", col, n.vscale(q.outputs[1], n.mul(n.max(n.mul(n.ramp(h, .10, .7), .7), up), n.inv(c[3]))))
    # until BLOOM our sky is the one over the room (river/env.py), number for number. Then the Milky Way blooms: our colours spread from the middle of its belt outwards and from overhead downwards; its own light first swells, then gives way. The room's stars stay until we look down
    base, rstars, milk, off = room_sky(w.node_tree, d); k = n.inv(c[4]); g = grown(n, c, unwound(n, d, off))
    ours = col; room = n.vec("ADD", n.mix(g, base, col), n.vec("ADD", n.vscale(rstars, c[3]), n.vscale(milk, n.mul(n.add(1.0, n.mul(n.ramp(k, 0.0, .40), .7)), n.inv(n.ramp(k, .30, .95))))))
    col = n.mix(n.math("GREATER_THAN", c[3], 0.0), ours, room)
    # below the horizon: dark land (mirrors and bounced light see it)
    col = n.mix(n.mul(n.ramp(z, -.03, -.75), n.inv(up)), col, (.060, .060, .085)); gls = n.mul(n("ShaderNodeLightPath", out="Is Glossy Ray"), n.inv(c[2])); r_, g_, b_ = n.xyz(col); g_ = n.min(g_, n.add(n.mul(b_, .9), .004)); lum = n.add(n.mul(r_, .3), n.mul(g_, .5), n.mul(b_, .2)); col = n.mix(gls, col, n.join(*(n.max(n.add(lum, n.mul(n.sub(v, lum), 1.45)), 0.0) for v in (r_, g_, b_)))); sunk = n.dot(d, (float(SUN[0]) * math.cos(math.radians(15)), float(SUN[1]) * math.cos(math.radians(15)), math.sin(math.radians(15)))); col = n.vec("ADD", col, n.vscale((3.4, 1.95, 1.75), n.mul(gls, n.math("EXPONENT", n.mul(n.sub(sunk, 1.0), 19.0)), n.mul(n.inv(n.mul(c[3], .72)), n.pow(n.inv(c[2]), 2.0)))))        # what the water mirrors: rose instead of gold, and a long soft glint from where the sun went down
    b = n("ShaderNodeBackground", col, 1.0); o = w.node_tree.nodes.new("ShaderNodeOutputWorld"); n.t.links.new(b, o.inputs[0]); w.cycles.sampling_method = "NONE"; return w


# ------------------------------------------------------------------ star points
def star_material():
    def fn(n):
        k = n.math("ABSOLUTE", n.dot(n("ShaderNodeNewGeometry", out="Normal"), n("ShaderNodeNewGeometry", out="Incoming"))); g = n.pow(k, 3.0); return n.shadd(n.clear(), n.emit(n.attr("col", "Color"), n.mul(g, n.attr("pow"), n.inv(clock(n)[4]))))
    return kit.material("space star", fn, shadow=False)


def star_colors(g, n):
    """Natural star colours: most near white, some orange, a few blue."""
    t = g.random(n); c = np.array([(1, .60, .36), (1, .76, .56), (1, .88, .74), (1, .96, .91), (.96, .98, 1), (.82, .89, 1), (.70, .81, 1)]); x = np.array([0, .10, .28, .5, .7, .88, 1]); return np.stack([np.interp(t, x, c[:, k]) for k in range(3)] + [np.ones(n)], 1)


def still_eye():
    """Where our eyes are in the middle of the frame. It stands still while the shutter is open (scene.animate), so that star_nodes keeps the same stars the whole time. Without it one star more and one less inside the shutter
    shift the numbering: Blender pairs the wrong ones and drags thousands of stars up to 5 km across the sky (1791, 1793), minutes a frame."""
    o = bpy.data.objects.get("space still eye")
    if o is None: o = bpy.data.objects.new("space still eye", None); bpy.context.scene.collection.objects.link(o)
    return o


def star_nodes(o, name, cam, stream=False, rail=None):
    """Most stars are finer than a pixel; the brighter ones grow a little, as on film. Every star has the light it would have from here."""
    def build(n, gi):
        g0 = gi.outputs[0]
        if stream: g0 = ride(n, g0, rail, "run0")          # as it lies in the middle of the frame, to choose the stars
        oi = n.t.nodes.new("GeometryNodeObjectInfo"); oi.transform_space = "RELATIVE"; oi.inputs[0].default_value = still_eye(); d = n.vec("DISTANCE", n.t.nodes.new("GeometryNodeInputPosition").outputs[0], oi.outputs["Location"], out="Value")
        rad = n.max(n.mul(d, n.value("pixel", .0009)), kit.named(n, "size")); lum = kit.named(n, "lum"); e = n.math("DIVIDE", lum, n.mul(rad, rad))
        dl = n.t.nodes.new("GeometryNodeDeleteGeometry"); cp = n.t.nodes.new("FunctionNodeCompare"); cp.data_type = "FLOAT"; cp.operation = "LESS_THAN"; n.set(cp.inputs[0], e); cp.inputs[1].default_value = .012; n.set(dl.inputs[0], g0); n.set(dl.inputs[1], cp.outputs[0])
        sr = n.t.nodes.new("GeometryNodeSetPointRadius"); n.set(sr.inputs["Points"], dl.outputs[0]); big = n.mul(rad, n.add(.86, n.mul(n.math("SQRT", n.min(e, 14.0)), .34))); n.set(sr.inputs["Radius"], big if stream else n.min(big, n.mul(d, .0024)))          # a star that we pass close by stays a point
        sa = n.t.nodes.new("GeometryNodeStoreNamedAttribute"); sa.data_type = "FLOAT"; sa.domain = "POINT"; n.set(sa.inputs["Geometry"], sr.outputs[0]); sa.inputs["Name"].default_value = "pow"; n.set(sa.inputs["Value"], n.min(e, 14.0)); sm = n.t.nodes.new("GeometryNodeSetMaterial"); n.set(sm.inputs[0], ride(n, sa.outputs[0], rail) if stream else sa.outputs[0]); sm.inputs["Material"].default_value = o.data.materials[0]; return sm.outputs[0]          # deleting points loses the material
    return kit.geo(o, name, build)


def rail_mesh(c):
    """The river's centre line with its frame as attributes, 1 m a point, for things that ride on the stream."""
    a, b = int(R.fly) - 700, int(R.fly) + 1400; o = kit.mesh("space rail", R.p[a:b], c=c, nn=R.n[a:b], bb=R.b[a:b], tt=R.t[a:b]); o["s0"] = a; return o


def ride(n, g0, rail, name="run"):
    """Points with attributes q (stream metres), lat, hgt are set on the flowing river. The stream has run flow(t) metres."""
    oi = n.t.nodes.new("GeometryNodeObjectInfo"); oi.transform_space = "RELATIVE"; oi.inputs[0].default_value = rail; run = n.t.nodes.new("ShaderNodeValue"); run.name = name; s = n.sub(n.add(kit.named(n, "q"), run.outputs[0]), float(rail["s0"])); i0 = n.math("FLOOR", s); k = n.sub(s, i0)

    def sample(what):
        r = []
        for add in (0.0, 1.0):
            q = n.t.nodes.new("GeometryNodeSampleIndex"); q.data_type = "FLOAT_VECTOR"; q.domain = "POINT"; q.clamp = True; n.set(q.inputs["Geometry"], oi.outputs["Geometry"]); n.set(q.inputs["Value"], what); f = n.t.nodes.new("FunctionNodeFloatToInt"); n.set(f.inputs[0], n.add(i0, add)); n.set(q.inputs["Index"], f.outputs[0]); r.append(q.outputs[0])
        return n.vec("ADD", n.vscale(r[0], n.inv(k)), n.vscale(r[1], k))
    p = sample(n.t.nodes.new("GeometryNodeInputPosition").outputs[0]); p = n.vec("ADD", p, n.vscale(sample(kit.named(n, "bb", "FLOAT_VECTOR")), kit.named(n, "lat"))); p = n.vec("ADD", p, n.vscale(sample(kit.named(n, "nn", "FLOAT_VECTOR")), kit.named(n, "hgt")))
    sp = n.t.nodes.new("GeometryNodeSetPosition"); n.set(sp.inputs["Geometry"], g0); n.set(sp.inputs["Position"], p); return sp.outputs[0]


def on_river(s, lat, hgt):
    i = np.clip(s, 0, len(R.s) - 2); a = i.astype(int); k = (i - a)[:, None]; f = lambda A: A[a] * (1 - k) + A[a + 1] * k; return f(R.p) + f(R.b) * lat[:, None] + f(R.n) * hgt[:, None]


PX = .00056            # width of half a star in the picture at one metre (as set in scene.animate)


def stars(c, cam, rail, q):
    k = 1.0 if q == "final" else .5; m = star_material(); out = []; g = np.random.default_rng(11)
    # 1. the great band, from where it leaves the land to the far end
    n = int(620000 * k); s = R.lift + 150 + (R.s[-1] - R.lift - 200) * g.random(n) ** .8; w = np.interp(s, R.s, R.w); fly = np.exp(-((s - R.fly) / 420) ** 2); up = np.clip((s - R.lift) / 900, 0, 1); lat = g.normal(0, 1, n) * w * (.75 + .5 * up + 1.6 * fly) * np.where(g.random(n) < .3, 2.0, 1); hgt = g.normal(0, 1, n) * w * (.12 + .65 * up)
    p = on_river(s, lat, hgt); lum = .013 * (PX * np.maximum(np.linalg.norm(p, axis=1), 160)) ** 2 * (1 - g.random(n) * .9998) ** -.64 * (.5 / k) ** .6; keep = ~((np.abs(s - R.fly) < 420) & (np.abs(hgt) < 3) & (np.abs(lat) < w))
    out.append(kit.points("space stars band", p[keep], .01, m, c, col=star_colors(g, n)[keep], lum=lum[keep], size=np.full(keep.sum(), .02))); star_nodes(out[-1], "band", cam)
    # 1b. and at its foot, where it leaves the land (its own dice, so that all other stars stay where they are)
    g1 = np.random.default_rng(111); n = int(60000 * k); u = g1.random(n) ** 1.25; s = R.lift - 420 + 1010 * u; w = np.interp(s, R.s, R.w); lat = np.clip(g1.normal(0, .40, n), -1, 1) * w; hgt = .15 + np.abs(g1.normal(0, 1, n)) * (.2 + 18 * np.maximum(0, u - .4)); p = on_river(s, lat, hgt)
    out.append(kit.points("space stars foot", p, .01, m, c, col=star_colors(g1, n), lum=.016 * (PX * np.maximum(np.linalg.norm(p, axis=1), 160)) ** 2 * (1 - g1.random(n) * .9998) ** -.66 * (.5 / k) ** .6, size=np.full(n, .02))); star_nodes(out[-1], "foot", cam)
    # 2. banks of star dust along the flight
    n = int(240000 * k); s = R.fly + g.uniform(-420, 760, n); w = np.interp(s, R.s, R.w); e = np.abs(g.normal(0, 1, n)); lat = np.sign(g.random(n) - .5) * w * (.9 + .38 * e); hgt = np.abs(g.normal(0, 1, n)) * (.5 + 5.5 * e) * np.sin(s / 23 + lat * .05) ** 2 - .4 + g.normal(0, .5, n)
    out.append(kit.points("space stars banks", on_river(s, lat, hgt), .01, m, c, col=star_colors(g, n), lum=.008 * (PX * np.maximum(np.hypot(s - R.fly, lat), 14)) ** 2 * (1 - g.random(n) * .9998) ** -.72 * (.5 / k) ** .6, size=np.full(n, .012))); star_nodes(out[-1], "banks", cam)
    # 3. the stars in the stream itself: in the water, on it, and small ones thrown up from it
    n = int(520000 * k); s = R.fly + np.where(g.random(n) < .62, g.uniform(-60, 90, n), g.uniform(-90, 420, n)); w = np.interp(s, R.s, R.w); lat = np.clip(g.normal(0, .55, n), -1, 1) * w; kind = g.random(n); depth = -g.random(n) ** 1.5 * 7.0 - .015; spray = g.exponential(.16, n) * (.5 + .5 * np.sin(s * 1.9 + lat * .8) * np.sin(s * .53 - lat * 1.3)) ** 2 * 1.6
    hgt = np.where(kind < .76, depth, spray); lum = np.where(kind < .76, 1.0, .5) * .013 * (PX * np.maximum(np.hypot(s + flow(35.0) - P.along(35.0), lat), 2.0)) ** 2 * (1 - g.random(n) * .9998) ** -.74 * (.5 / k) ** .6
    pos = np.zeros((n, 3)); o = kit.points("space stars stream", on_river(s, lat, hgt), .005, m, c, col=star_colors(g, n), lum=lum, size=np.where(kind < .76, .0011, .0007) * np.exp(g.normal(0, .45, n)), q=s, lat=lat, hgt=hgt); star_nodes(o, "stream", cam, True, rail); out.append(o)
    return out


# ------------------------------------------------------------------ the ribbon of water
def river_tint(n, q, k=1.0):
    """The colour of the light in the river at a place, in long drifts: turquoise, deep blue, violet, rose."""
    h = n.noise(n.vec("MULTIPLY", q, (.030 * k, .085 * k, 1)), 1.0, 2, .5); return n.cramp(h, [(.36, (.02, .62, .62)), (.44, (.02, .34, .80)), (.49, (.26, .16, .84)), (.53, (1.0, .16, .36)), (.58, (1.0, .44, .16)), (.66, (.04, .70, .66))])


def glowing(n, tint, i):
    """Light like glowing gas: thin parts keep their colour, dense parts go over into pearl and pale gold."""
    return n.vscale(n.mix(n.mul(n.ramp(i, .26, 1.15), .85), tint, (1.0, .80, .66)), i)


FOOT = 1.15          # light of the threads where the river leaves the land


def ribbon_material():
    def fn(n):
        c = clock(n); F = c[1]; t = c[0]; s, a, sky = n.attr("s"), n.attr("lat"), n.attr("sky"); wet = n.inv(sky); across = n.math("ABSOLUTE", n.attr("rel")); q = n.join(n.sub(s, n.add(n.mul(F, sky), n.mul(t, wet, 1.2))), a, n.mul(t, .55)); dist = n("ShaderNodeCameraData", out="View Distance"); near = n.inv(n.ramp(dist, 3, 60))
        big = n.noise(n.vec("MULTIPLY", q, (.16, .22, 1)), 1.0, 4, .5, .4); small = n.noise(n.vec("MULTIPLY", q, (1.3, 1.9, 1.6)), 1.0, 4, .5, .5); fine = n.noise(n.vec("MULTIPLY", q, (7., 9., 3)), 1.0, 3, .5, .3)
        # rings that run out over the water from the maloca on the beat: real ripples that bend the mirror, with a breath of gold on their crests
        pr = n.vec("SUBTRACT", n("ShaderNodeNewGeometry", out="Position"), tuple(P.EARTH)); x, y, z = n.xyz(pr); rad = n.length(n.join(x, y, 0.0)); ring = n.mul(rings(n, rad, t, 20.0), wet); wave = n.sin(n.add(n.mul(rad, 1.25), n.mul(n.noise(pr, .035, 2), 9.0)))
        nm = n.bump(n.add(n.mul(ring, wave, n.ramp(n.noise(pr, .06, 3), .35, .65), .022), n.mul(big, n.sub(.050, n.mul(sky, .024))), n.add(n.mul(small, n.sub(.0060, n.mul(sky, .0026)), n.add(n.mul(near, .75), n.mul(n.inv(n.ramp(dist, 24, 80)), .25))), n.mul(fine, .00055, n.inv(n.ramp(dist, 2, 16))))), 1.0, 1.0); lw = n("ShaderNodeFresnel", 1.33, nm); lilac = n.mul(wet, n.inv(n.ramp(rad, 90, 260))); gl = n("ShaderNodeBsdfGlossy", n.vscale(n.mix(n.mul(n.ramp(sky, 0.0, .30), n.inv(c[2])), n.mix(lilac, (1, 1, 1), (.90, .78, 1.0)), (.40, .36, .62)), n.inv(n.mul(n.ramp(sky, 0.0, .12), n.ramp(c[2], .02, .5), n.inv(n.ramp(c[2], .75, 1.0)), .80))), n.mix(near, .09, .012), Normal=nm)
        lit = n.ramp(s, float(R.lift - R.fly) - 640, float(R.lift - R.fly) - 60); gl_ = n.inv(n.mul(lit, wet, n.ramp(dist, 60, 400), .90))
        # on the land: dark clear water that mirrors the sky. In the sky: you look deep into it, and the mirror stays
        body = n("ShaderNodeBsdfDiffuse", (.010, .022, .024)); thru = n("ShaderNodeBsdfRefraction", (.80, .90, 1.0), 0.0, 1.07, nm); under = n.shmix(sky, body, thru); f = n.min(n.add(n.mul(lw, .92), n.add(.02, n.mul(wet, .50))), n.sub(.92, n.mul(sky, .54))); water = n.shmix(n.mul(f, gl_), under, gl)
        tint = river_tint(n, q); crest = n.mul(n.pow(n.ramp(small, .56, .74), 2.0), n.ramp(big, .40, .62), sky, .22); far = n.mul(n.ramp(sky, 0.0, .30), n.ramp(dist, 8, 420, .10, 1.0)); broad = n.ramp(dist, 90, 520); st = n.mix(broad, n.noise(n.vec("MULTIPLY", q, (.045, .13, 1)), 1.0, 9, .64, .7), n.noise(n.vec("MULTIPLY", q, (.010, .055, .3)), 1.0, 6, .56, .5)); tint = n.mix(broad, tint, river_tint(n, q, .20))
        em = n.shadd(n.emit((.72, .86, 1.0), crest), n.emit(n.mix(n.mul(n.ramp(st, .50, .78), .6), tint, (1.0, .84, .72)), n.mul(far, n.add(.10, n.ramp(st, .36, .75)), n.inv(n.ramp(across, .25, .95)), .34)))
        rise = n.mul(lit, n.inv(n.ramp(sky, .12, .50)), n.ramp(dist, 60, 400)); foot = n.mul(lit, n.inv(n.ramp(sky, .22, .50)), n.ramp(dist, 60, 400)); thread = n.pow(n.ramp(st, .34, .70), 1.5)          # the foot of the river: over the last 600 m of water the mirror goes down and the light of the stream comes up, so that it is deep blue with threads and drifts of coloured light in it, not an empty pale wedge
        em = n.shadd(em, n.emit(n.mix(n.mul(n.ramp(st, .52, .80), .55), river_tint(n, q, .42), (1.0, .84, .78)), n.mul(rise, n.inv(n.ramp(across, .30, .98)), n.add(.07, n.mul(thread, FOOT)))))
        em = n.shadd(em, n.emit((1.0, .30, .22), n.mul(wet, n.math("EXPONENT", n.mul(n.max(n.sub(rad, 11.0), 0.0), -.13)), n.add(1.0, n.mul(ring, .6)), .11)))        # the house's lamplight on the water round it
        edge = n.math("MULTIPLY", n.ramp(n.add(across, n.mul(n.sub(n.noise(n.vec("MULTIPLY", q, (.09, .22, 1)), 1.0, 6, .65), .5), .9)), n.sub(.52, n.mul(n.ramp(dist, 50, 500), n.ramp(sky, .1, .6), .34)), 1.0), n.ramp(sky, 0, .07)); thin = n.mul(n.ramp(dist, 140, 700), n.ramp(sky, .20, .62), n.inv(n.ramp(st, .36, .58)), .80)
        edge = n.max(edge, n.mul(n.ramp(across, .80, .98), n.ramp(sky, 0.0, .07)))
        return n.shmix(n.max(n.max(edge, thin), n.mul(n.ramp(sky, .0, .02), n.inv(grown(n, c, n.add(n.mul(across, .85), n.add(n.mul(n.ramp(n.math("ABSOLUTE", n.sub(s, 3000.0)), 0.0, 2600.0, ease="LINEAR"), .40), n.mul(big, .25))))))), n.shadd(n.shmix(n.max(n.mul(n.ramp(sky, .0, .10), n.ramp(dist, 90, 420)), n.mul(n("ShaderNodeNewGeometry", out="Backfacing"), n.ramp(sky, .0, .05))), water, n.clear(n.mix(n.mul(foot, n.inv(n.ramp(n.add(across, n.mul(n.sub(st, .5), .5)), .40, .95))), (1, 1, 1), (.16, .19, .44)))), em), n.clear())          # where the rim curls over and we see it from below it must not mirror the evening glow
    return kit.material("space river", fn)


SHEETS = [(.55, 1.0, .55), (1.5, .62, .95), (3.6, .34, 1.4), (7.5, .17, 1.6), (11.0, .10, 0.0)]              # depth in metres, size of the pattern, strength


def sheet_material(i):
    """Rivers of rose, gold and teal light inside the water, drawn out along the stream."""
    _, k, power = SHEETS[i]
    def fn(n):
        c = clock(n); s, a = n.attr("s"), n.attr("lat"); across = n.math("ABSOLUTE", n.attr("rel")); q = n.join(n.sub(s, n.mul(c[1], 1 - .012 * i)), a, n.add(n.mul(c[0], .10), 13.7 * i)); w = n.noise(n.vec("MULTIPLY", q, (.10 * k, .22 * k, 1)), 1.0, 3, .5, out="Color"); q2 = n.vec("ADD", n.vec("MULTIPLY", q, (.42 * k, .78 * k, 1)), n.vscale(n.vec("SUBTRACT", w, (.5, .5, .5)), 3.0))
        th = n.math("ABSOLUTE", n.sub(n.noise(q2, 1.0, 8, .58, .5), .5)); th = n.pow(n.inv(n.ramp(th, 0.0, .12, ease="LINEAR")), 2.2); veil = n.ramp(n.noise(q2, .60, 7, .60, .35), .43, .80); where = n.ramp(n.noise(n.vec("MULTIPLY", q, (.060 * k, .12 * k, 1)), 1.0, 3, .55), .36, .62)
        tint = river_tint(n, q, k); come = grown(n, c, n.add(n.mul(across, .85), .45)); light = n.mul(come, where, n.add(n.mul(n.pow(veil, 1.5), .62), n.mul(th, n.add(.10, n.mul(veil, .80)))), n.inv(n.ramp(across, .45, .95)), n.ramp(s, -900, -420), n.inv(n.ramp(s, 1100, 1650)))
        if power == 0: return n.shmix(n.inv(n.mul(come, n.inv(n.ramp(n.add(across, n.mul(n.sub(veil, .5), .3)), .40, .92)), n.ramp(s, -900, -420), n.inv(n.ramp(s, 1100, 1650)))), n.emit(n.vec("ADD", n.vscale(n.mix(.55, river_tint(n, q, .8), (.03, .22, .50)), n.add(.022, n.mul(n.pow(n.ramp(n.noise(q2, .7, 7, .6, .6), .30, .78), 1.6), .24))), (.006, .014, .038)), 1.0), n.clear())        # the bed: light everywhere, so that no part of the river is black
        sand = n.math("EXPONENT", n.mul(n.add(n.pow(n.div(n.add(n.sub(s, c[1]), 30.0), 13.0), 2.0), n.pow(n.div(n.add(a, 5.0), 7.0), 2.0)), -1.0))          # one drift of the stream, close to us at 2064 to 2070, shone beige
        return n.shadd(n.emit(rosy(n, glowing(n, tint, light), n.min(n.mul(sand, 1.8), 1.0), .24, .42), power * .90), n.clear(n.mix(n.mul(where, .10), (1, 1, 1), (.5, .6, .8))))
    return kit.material(f"space water light {i}", fn, shadow=False)


def sheets(c):
    s = np.unique(np.r_[np.arange(R.fly - 950, R.fly - 150, 5.), np.arange(R.fly - 150, R.fly + 260, 2.), np.arange(R.fly + 260, R.fly + 1700, 5.)]); v = np.linspace(-1, 1, 21); w = np.interp(s, R.s, R.w); i = s.astype(int); out = []
    for k, (depth, _, _) in enumerate(SHEETS):
        lat = v * w[:, None] * 1.05; h = -depth * (1 - np.abs(v) ** 4 * .8); p = R.p[i][:, None] + R.b[i][:, None] * lat[..., None] + R.n[i][:, None] * h[None, :, None]; out.append(kit.mesh(f"space water light {k}", p.reshape(-1, 3), kit.grid(len(s), len(v)), sheet_material(k), c=c, s=np.repeat(s - R.fly, len(v)), lat=lat.ravel(), rel=np.tile(v, len(s))))
    return out


def ribbon(c):
    s = np.unique(np.r_[np.arange(300, R.lift, 6.), np.arange(R.lift, R.fly - 420, 5.), np.arange(R.fly - 420, R.fly + 700, 1.), np.arange(R.fly + 700, R.s[-1] - 5, 8.)]); w = np.interp(s, R.s, R.w); v = np.linspace(-1, 1, 41); sky = P.smoothv(R.lift + 60, R.lift + 1000, s); i = s.astype(int)
    shore = 1 + .22 * np.stack([kit_noise(s / 60, k) for k in (1, 2)], 1) * (1 - sky)[:, None]; W = w[:, None] * (1 + .34 * (1 - sky)[:, None]); lat = v * W * (1 + .12 * sky[:, None]); fly = P.smoothv(R.fly - 420, R.fly - 250, s) * (1 - P.smoothv(R.fly + 500, R.fly + 700, s))
    hgt = (np.abs(v) ** 3 * .30)[None] * fly[:, None] + sky[:, None] * .006 * np.sin(s[:, None] * .21 + lat * .33) * fly[:, None]; p = R.p[i][:, None] + R.b[i][:, None] * lat[..., None] + R.n[i][:, None] * hgt[..., None]
    return kit.mesh("space river", p.reshape(-1, 3), kit.grid(len(s), len(v))[:, ::-1], ribbon_material(), c=c, s=np.repeat(s - R.fly, len(v)), lat=lat.ravel(), rel=np.tile(v, len(s)), sky=np.repeat(sky, len(v)))


def lamps(c, frames):
    """Dusk on the land: a wide soft rose light low from the sunset and a wide blue one from above. Off among the stars."""
    out = []
    for name, d, ang, col, e in (("space dusk", (*(SUN[:2] * math.cos(math.radians(17))), math.sin(math.radians(17))), 40, (1.0, .58, .42), 2.4), ("space sky fill", (0, -.35, 1), 150, (.50, .68, 1.0), 2.8)):
        L = bpy.data.lights.new(name, "SUN"); L.angle = math.radians(ang); L.color = col; o = bpy.data.objects.new(name, L); kit.put(o, c); import mathutils; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = mathutils.Vector(d).to_track_quat("Z", "Y"); o["full"] = e; o.visible_glossy = o.visible_transmission = False; out.append(o)          # the water shows the stars, not the discs of the lamps, neither mirrored nor bent (that was the pale wedge at 2040 to 2060)
    return out


def kit_noise(x, seed):
    import look
    return look.noise(np.stack([x, np.full_like(x, seed * 17.3), np.zeros_like(x)], 1), seed)


# ------------------------------------------------------------------ gas and star dust: soft pictures at many depths, each turned to us
PASS = (3.5, 10.0)          # a cloud is full until this many frames before we would reach it (second), gone at the first


def cloud_material(name, files, strength, cover):
    def fn(n):
        uv = n("ShaderNodeTexCoord", out="UV"); im = n.t.nodes.new("ShaderNodeTexImage"); im.image = files; im.extension = "CLIP"; im.interpolation = "Cubic"; n.set(im.inputs[0], uv); c = im.outputs[0]; light = n.vec("MULTIPLY", c, c); r_, g_, b_ = n.xyz(light); lum = n.add(n.mul(r_, .3), n.mul(g_, .5), n.mul(b_, .2)); r_, g_, b_ = (n.max(n.add(lum, n.mul(n.sub(v, lum), 1.5)), 0.0) for v in (r_, g_, b_)); tan = n.max(n.sub(n.min(r_, g_), b_), 0.0); light = n.join(r_, n.sub(g_, n.mul(tan, .62)), n.add(b_, n.mul(tan, .62)))        # real colours: no grey or beige gas
        tint = instance_attr(n, "tint", "Color"); amount = instance_attr(n, "amount"); cov = instance_attr(n, "tint", "Alpha"); late = instance_attr(n, "late"); size = instance_attr(n, "size"); far = instance_attr(n, "far"); d = n("ShaderNodeCameraData", out="View Distance"); fast = n.mul(n.ramp(clock(n)[0], 33.0, 33.4), n.inv(n.ramp(clock(n)[0], 34.55, 34.95))); near = n.mul(n.ramp(n.div(d, size), n.add(.22, n.mul(fast, .20)), n.add(1.0, n.mul(fast, 1.1))), n.ramp(d, n.sub(n.mul(far, .5), .01), far), n.inv(n.mul(late, n.inv(clock(n)[2]))), n.ramp(d, n.mul(clock(n)[5], PASS[0]), n.add(n.mul(clock(n)[5], PASS[1]), .01)))          # the last: a cloud thins out in the frames before we reach it, else it flashes past in one to four frames (check_flash.py)
        px, py, _ = n.xyz(uv); rr = n.mul(n.length(n.join(n.sub(px, .5), n.sub(py, .5), 0.0)), 2.0); _, _, down = n.xyz(n("ShaderNodeNewGeometry", out="Incoming")); near = n.mul(near, grown(n, clock(n), n.add(n.mul(rr, .62), n.add(n.mul(n("ShaderNodeObjectInfo", out="Random"), .30), n.mul(n.add(1.0, down), .55)))))          # in the bloom every cloud swells from its own middle, the ones overhead first
        e = n.emit(n.vec("MULTIPLY", light, tint), n.mul(4.0 * strength, n.mul(amount, near))); return n.shadd(e, n.clear(n.mix(n.mul(im.outputs[1], n.mul(n.ramp(amount, 0.0, .45, .25, 1.0), cover), n.mul(near, cov)), (1, 1, 1), (.0, .010, .045))))
    return kit.material(name, fn, shadow=False)


def instance_attr(n, name, out="Fac"):
    q = n.t.nodes.new("ShaderNodeAttribute"); q.attribute_name = name; q.attribute_type = "INSTANCER"; return q.outputs[out]


def picture(name):
    im = bpy.data.images.load(f"{HERE}/tex/{name}.png", check_existing=True); im.colorspace_settings.name = "Non-Color"; im.alpha_mode = "CHANNEL_PACKED"; return im


def cards(name, c, cam, sources, p, size, roll, which, tint, amount, far, cov, late):
    """Square cards that turn to face our eyes."""
    o = kit.mesh(name, p, c=c, size=size, roll=roll, idx=np.asarray(which, float), tint=np.c_[tint, cov], amount=amount, far=far, late=late)

    def build(n, gi):
        oi = n.t.nodes.new("GeometryNodeObjectInfo"); oi.transform_space = "RELATIVE"; oi.inputs[0].default_value = cam; to = n.vec("SUBTRACT", oi.outputs["Location"], n.t.nodes.new("GeometryNodeInputPosition").outputs[0]); al = n.t.nodes.new("FunctionNodeAlignRotationToVector"); al.axis = "Z"; n.set(al.inputs["Vector"], to)
        ax = n.t.nodes.new("FunctionNodeAxisAngleToRotation"); ax.inputs[0].default_value = (0, 0, 1); n.set(ax.inputs[1], kit.named(n, "roll")); ro = n.t.nodes.new("FunctionNodeRotateRotation"); ro.rotation_space = "LOCAL"; n.set(ro.inputs[0], al.outputs[0]); n.set(ro.inputs[1], ax.outputs[0])
        ci = n.t.nodes.new("GeometryNodeCollectionInfo"); ci.inputs[0].default_value = sources; ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True; q = n.t.nodes.new("GeometryNodeInstanceOnPoints"); n.set(q.inputs["Points"], gi.outputs[0]); n.set(q.inputs["Instance"], ci.outputs[0]); q.inputs["Pick Instance"].default_value = True
        i = n.t.nodes.new("FunctionNodeFloatToInt"); n.set(i.inputs[0], kit.named(n, "idx")); n.set(q.inputs["Instance Index"], i.outputs[0]); n.set(q.inputs["Rotation"], ro.outputs[0]); n.set(q.inputs["Scale"], kit.named(n, "size")); return q.outputs[0]
    kit.geo(o, name, build); return o


def clouds(c, cam, q):
    g = np.random.default_rng(5); names = sorted(f[:-4] for f in os.listdir(f"{HERE}/tex") if f.endswith(".png")); gas = [x for x in names if x.startswith("gas")]; haze = [x for x in names if x.startswith("haze")]; src = kit.hidden("space cards"); sq = np.array([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], float)
    for i, x in enumerate(gas + haze):
        o = kit.mesh(f"space card {i:02d}", sq, np.array([[0, 1, 2, 3]]), cloud_material("space " + x, picture(x), 1.0, .92 if x in gas else .85), c=src, smooth=False); uv = o.data.uv_layers.new(name="UV"); uv.data.foreach_set("uv", np.array([0, 0, 1, 0, 1, 1, 0, 1], np.float32))
    p, z, w, ti, am, fr, co, la = [], [], [], [], [], [], [], []

    def hue(): return [(1.25, .34, .62), (1.35, .74, .30), (.24, .95, 1.10), (.66, .42, 1.60), (.36, .60, 1.70)][g.choice(5, p=[.28, .22, .24, .14, .12])]

    def add(s, lat, hgt, size, which, tint, amount, far=.02, cov=1.0, late=1.0):
        if abs(s - R.fly) < 520 and hgt < -3 and far < 1: hgt = -hgt                # keep the depth of the water clear
        if which >= len(gas): tint = hue() if tint == (1, 1, 1) else tint; tint = (1.25, .40, .56) if tint == (1.35, .74, .30) else tint; cov = min(cov, .14)          # star dust is always coloured light and hides little
        co.append(cov); la.append(late); fr.append(far); p.append(on_river(np.array([s]), np.array([lat]), np.array([hgt]))[0]); z.append(size); w.append(which); ti.append(tint); am.append(amount)
    # the band seen from far: star dust all along it
    for s in np.arange(R.lift + 420, R.s[-1] - 300, 62):
        W = np.interp(s, R.s, R.w); fl = 900. if abs(s - R.fly) < 620 else .02; W = max(W, 46.); u = min(1, (s - R.lift - 300) / 1300); add(s + g.uniform(-30, 30), g.normal(0, .45) * W, g.normal(0, .4) * W, W * g.uniform(1.3, 2.7) * (.6 + .5 * u), len(gas) + g.integers(len(haze)), hue(), g.uniform(.16, .46) * (.25 + .75 * u), fl, .30 * u ** 1.3, 0.0)
        if g.random() < .42: add(s, g.normal(0, 1.0) * W, g.normal(0, .8) * W, W * g.uniform(.5, 1.5), g.integers(len(gas)), (1, 1, 1), g.uniform(.25, .7) * (.3 + .7 * u), fl, .10 + .35 * u, 0.0)
    # along the flight: near small wisps on the banks, bigger ones behind, great clouds far out
    for s in np.arange(R.fly - 380, R.fly + 760, 9):
        W = np.interp(s, R.s, R.w); sd = 1 if g.random() < .5 else -1; add(s, sd * W * g.uniform(1.25, 2.3), g.uniform(-3, 7), g.uniform(6, 16), g.integers(len(gas)) if g.random() < .93 else len(gas) + g.integers(len(haze)), hue() if g.random() < .35 else (1, 1, 1), g.uniform(.05, .34), cov=.45)
    for s in np.arange(R.fly - 300, R.fly + 1100, 26):
        sd = 1 if g.random() < .5 else -1; add(s, sd * g.uniform(60, 190), g.uniform(-60, 90), g.uniform(34, 95), g.integers(len(gas)) if g.random() < .9 else len(gas) + g.integers(len(haze)), hue() if g.random() < .5 else (1, 1, 1), g.uniform(.08, .50), cov=.45)
    for s in np.arange(R.fly - 100, R.fly + 2600, 120):
        a = g.uniform(0, 6.28); r = g.uniform(330, 900); add(s, math.cos(a) * r, math.sin(a) * r, g.uniform(180, 480), g.integers(len(gas)) if g.random() < .7 else len(gas) + g.integers(len(haze)), hue() if g.random() < .5 else (1, 1, 1), g.uniform(.06, .30), cov=.45)
    return cards("space clouds", c, cam, src, np.array(p), np.array(z), g.uniform(0, 6.28, len(p)), w, np.array(ti), np.array(am), np.array(fr), np.array(co), np.array(la))
