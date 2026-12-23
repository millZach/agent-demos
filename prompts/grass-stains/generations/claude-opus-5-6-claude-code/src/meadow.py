"""Grass Stains: the hill, the seeds, the valley and the light.
light(scene)                                     sun, sky and thin cloud. Call it alone for robot pictures.
build(scene, cam_path, frames=None, quality=)    everything else, once
update(frame)                                    one frame
"""
import bpy, math, os, sys
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

SUN_EL, SUN_AZ = 9.0, 20.0                        # degrees; azimuth from +Y (down the hill) towards +X
def _dir(az, el):
    a, e = math.radians(az), math.radians(el); return np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])
SUN_DIR = _dir(SUN_AZ, SUN_EL)                    # points AT the sun
SKY = 0.08                                        # the sky model's numbers are large; everything here is scaled so that exposure 0 is about right
SUN_E = np.array([95.7, 60.9, 24.7]) * SKY        # sun on a surface facing it, same scale (measured by meadow_probe.py at aerosol 2)

class N:
    """Tiny helper for writing node trees."""
    def __init__(s, tree): s.t = tree
    def __call__(s, kind, *inp, out=0, **props):
        n = s.t.nodes.new(kind)
        for k, v in props.items():
            if k.startswith("i_"): s.put(n.inputs[k[2:].replace("_", " ")], v)
            else: setattr(n, k, v)
        for i, v in enumerate(inp):
            if v is not None: s.put(n.inputs[i], v)
        return n.outputs[out]
    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        else:
            if hasattr(v, "__len__") and hasattr(sock.default_value, "__len__"): k = len(sock.default_value); v = (tuple(v) + (1.0,) * k)[:k]
            sock.default_value = v
    def m(s, op, a, b=None, c=None, clamp=False):
        n = s.t.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b, c)):
            if v is not None: s.put(n.inputs[i], v)
        return n.outputs[0]
    def v(s, op, a, b=None, out=0, scale=None):
        n = s.t.nodes.new("ShaderNodeVectorMath"); n.operation = op; s.put(n.inputs[0], a)
        if b is not None: s.put(n.inputs[1], b)
        if scale is not None: s.put(n.inputs["Scale"], scale)
        return n.outputs["Value" if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else 0]
    def ramp(s, x, a, b, lo=0.0, hi=1.0, smooth=True):
        n = s.t.nodes.new("ShaderNodeMapRange"); n.interpolation_type = "SMOOTHSTEP" if smooth else "LINEAR"
        for i, v in enumerate((x, a, b, lo, hi)): s.put(n.inputs[i], v)
        return n.outputs[0]
    def mix(s, f, a, b, mode="MIX"):
        n = s.t.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = mode; n.clamp_factor = True
        s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return n.outputs[2]
    def noise(s, vec, scale, detail=4.0, rough=0.5, dist=0.0, out=0):
        n = s.t.nodes.new("ShaderNodeTexNoise"); s.put(n.inputs["Vector"], vec)
        for k, v in (("Scale", scale), ("Detail", detail), ("Roughness", rough), ("Distortion", dist)): s.put(n.inputs[k], v)
        return n.outputs[out]
    def map(s, vec, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
        n = s.t.nodes.new("ShaderNodeMapping"); s.put(n.inputs[0], vec); n.inputs[1].default_value = loc; n.inputs[2].default_value = rot; n.inputs[3].default_value = scale
        return n.outputs[0]

def light(scene, clouds=True, view=True):
    """Sun lamp + physical sky + thin high cloud. Returns the sun object. view=True also sets a phone-like view transform and white balance."""
    w = bpy.data.worlds.new("meadow_sky"); w.use_nodes = True; t = w.node_tree; t.nodes.clear(); n = N(t)
    d = n.v("NORMALIZE", n("ShaderNodeTexCoord"))
    sky = t.nodes.new("ShaderNodeTexSky"); sky.sky_type = "MULTIPLE_SCATTERING"; sky.sun_disc = False
    sky.sun_elevation = math.radians(SUN_EL); sky.sun_rotation = math.radians(SUN_AZ); sky.altitude = 120; sky.aerosol_density = 2.0
    col = n.v("SCALE", sky.outputs[0], scale=SKY); lum0 = n.v("DOT_PRODUCT", col, (.25, .60, .15)); col = n.mix(.52, col, n.v("SCALE", (1.02, 1.0, .93), scale=n.m("MULTIPLY", lum0, 1.10)))   # damp southern air: paler than the model's sky
    mu = n.v("DOT_PRODUCT", d, tuple(SUN_DIR))                                       # cosine to the sun
    if clouds:                                                                       # high ice cloud: long combed streaks, a soft sheet and small ripples
        xyz = t.nodes.new("ShaderNodeSeparateXYZ"); n.put(xyz.inputs[0], d); z = xyz.outputs[2]
        iz = n.m("DIVIDE", 1.0, n.m("ADD", n.m("MAXIMUM", z, 0.0), 0.045))
        c = t.nodes.new("ShaderNodeCombineXYZ"); n.put(c.inputs[0], n.m("MULTIPLY", xyz.outputs[0], iz)); n.put(c.inputs[1], n.m("MULTIPLY", xyz.outputs[1], iz)); p = c.outputs[0]
        warp = n.v("SCALE", n.v("SUBTRACT", n.noise(p, 0.35, 3, out=1), (0.5, 0.5, 0.5)), scale=1.0)
        q = n.v("ADD", p, warp)
        streak = n.noise(n.map(q, (3.1, 7.7, 0), (0, 0, 0.62), (0.20, 1.5, 1)), 1.0, 12, 0.70)
        sheet = n.noise(n.map(p, (11.0, 2.0, 0)), 0.21, 5, 0.55)
        ripple = n.noise(n.map(q, (1.0, 5.0, 3), (0, 0, -0.5), (1.5, 5.0, 1)), 1.6, 4, 0.5)
        where = n.ramp(sheet, 0.36, 0.60)
        dens = n.m("MULTIPLY", n.ramp(streak, 0.40, 0.72), where)
        dens = n.m("ADD", dens, n.m("MULTIPLY", n.m("MULTIPLY", n.ramp(ripple, 0.5, 0.75), n.ramp(sheet, 0.55, 0.72)), 0.22))
        dens = n.m("ADD", dens, n.m("MULTIPLY", where, 0.10))
        dens = n.m("MULTIPLY", dens, n.ramp(z, 0.01, 0.16)); dens = n.m("MULTIPLY", dens, 0.80, clamp=True)
        fwd = n.m("POWER", n.m("MAXIMUM", mu, 0.0), 14.0); halo = n.m("POWER", n.m("MAXIMUM", mu, 0.0), 260.0)
        lum = n.m("ADD", n.m("ADD", CLOUD[0], n.m("MULTIPLY", fwd, CLOUD[1])), n.m("MULTIPLY", halo, CLOUD[2]))   # ice cloud throws light forwards
        cc = n.v("SCALE", n.mix(n.ramp(mu, -0.2, 0.97), (0.93, 0.90, 0.92, 1), (1.0, 0.83, 0.62, 1)), scale=lum)
        col = n.mix(dens, col, cc)
    # opposite the sun an hour before sunset the damp air is pale: milky blue above, a little warm near the ground, never violet
    zz = t.nodes.new("ShaderNodeSeparateXYZ"); n.put(zz.inputs[0], d); anti = n.m("MULTIPLY", n.ramp(mu, .72, -.15), .88); lum1 = n.v("DOT_PRODUCT", col, (.25, .60, .15)); pale = n.mix(n.ramp(zz.outputs[2], .02, .42), (1.10, 1.03, .84, 1), (.81, 1.05, 1.24, 1)); col = n.mix(anti, col, n.v("SCALE", pale, scale=n.m("ADD", n.m("MULTIPLY", lum1, 2.0), .11 * SKY / .08)))
    # haze under the horizon, so that nothing black shows between far hills
    bg = t.nodes.new("ShaderNodeBackground"); n.put(bg.inputs[0], col); bg.inputs[1].default_value = 1.0
    disc = t.nodes.new("ShaderNodeBackground"); n.put(disc.inputs[0], tuple(SUN_E / SUN_E.max()) + (1,))
    cam = n("ShaderNodeLightPath")                                                   # Is Camera Ray: the lamp gives the light, this disc only the picture of the sun
    r = math.radians(0.2665); sr = math.pi * r * r
    th = n.m("MULTIPLY", n.m("ARCCOSINE", n.m("MINIMUM", mu, 1.0)), 180 / math.pi); soft = n.m("ADD", n.m("MULTIPLY", n.m("EXPONENT", n.m("MULTIPLY", th, -1 / .42)), 260.0 * SKY / .08), n.m("MULTIPLY", n.m("EXPONENT", n.m("MULTIPLY", th, -1 / 1.7)), 9.0 * SKY / .08))
    n.put(disc.inputs[1], n.m("MULTIPLY", n.m("ADD", n.m("MULTIPLY", n.ramp(mu, math.cos(r * 1.5), math.cos(r * 0.4)), SUN_E.max() / sr), soft), cam))
    add = t.nodes.new("ShaderNodeAddShader"); n.put(add.inputs[0], bg.outputs[0]); n.put(add.inputs[1], disc.outputs[0])
    out = t.nodes.new("ShaderNodeOutputWorld"); n.put(out.inputs[0], add.outputs[0])
    if hasattr(w, "cycles"): w.cycles.sampling_method = "MANUAL"; w.cycles.sample_map_resolution = 512
    if scene.world is not w: scene.world = w
    L = bpy.data.lights.new("meadow_sun", "SUN"); L.angle = math.radians(0.533); L.energy = float(SUN_E.max()); L.color = tuple(SUN_E * (1, .985, .86) / SUN_E.max())
    o = bpy.data.objects.new("meadow_sun", L); o.rotation_euler = Vector(SUN_DIR).to_track_quat("Z", "Y").to_euler(); scene.collection.objects.link(o)
    if view:
        vs = scene.view_settings; vs.view_transform = "AgX"; vs.look = "AgX - Medium High Contrast"; vs.exposure = EXPOSURE; vs.gamma = 1.0
        vs.use_white_balance = True; vs.white_balance_temperature = WB; vs.white_balance_tint = 10
    return o
CLOUD = (0.80, 2.4, 6.4)                         # brightness of thin cloud: away from the sun, around it, right at it
EXPOSURE = 0.0
WB = 5500

# ------------------------------------------------------------------------------------------------ building
import terrain, wind
import meadow_geo as geo, meadow_field as field
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = "/work/grass"; CACHE = ROOT + "/cache"; TEX = ROOT + "/tex"
BMAX, NDIR, LEVELS = 1.45, 8, (.45, .75, 1.0)
G = {}                                            # everything update() needs

def attr_mat(name): return bpy.data.materials[name]

def image(path, data=False):
    im = bpy.data.images.load(path, check_existing=True); im.colorspace_settings.name = "Non-Color" if data else "sRGB"; return im

def materials():
    """All plant materials. Vertex colour Col = (random of the blade, height along it, dryness, across); instance colour tint = (hue, brightness, extra dryness, bruise)."""
    out = {}
    def begin(nm):
        m = bpy.data.materials.new("meadow_" + nm); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); n = N(t)
        a = t.nodes.new("ShaderNodeAttribute"); a.attribute_name = "Col"; s = t.nodes.new("ShaderNodeSeparateColor"); n.put(s.inputs[0], a.outputs["Color"])
        b = t.nodes.new("ShaderNodeAttribute"); b.attribute_type = "INSTANCER"; b.attribute_name = "tint"; q = t.nodes.new("ShaderNodeSeparateColor"); n.put(q.inputs[0], b.outputs["Color"])
        out[nm] = m; return n, s.outputs[0], s.outputs[1], s.outputs[2], a.outputs["Alpha"], q.outputs[0], q.outputs[1], q.outputs[2], b.outputs["Alpha"]
    def leafy(n, refl, trans, gloss=.05, rough=.45, sheen=.18):
        t = n.t; d = t.nodes.new("ShaderNodeBsdfDiffuse"); n.put(d.inputs[0], refl); l = t.nodes.new("ShaderNodeBsdfTranslucent"); n.put(l.inputs[0], trans)
        a = t.nodes.new("ShaderNodeAddShader"); n.put(a.inputs[0], d.outputs[0]); n.put(a.inputs[1], l.outputs[0])
        g = t.nodes.new("ShaderNodeBsdfAnisotropic"); n.put(g.inputs["Roughness"], rough); n.put(g.inputs[0], (1, 1, 1, 1))
        f = t.nodes.new("ShaderNodeLayerWeight"); f.inputs[0].default_value = .5; fr = n.m("ADD", gloss, n.m("MULTIPLY", n.m("POWER", f.outputs[1], 4.0), sheen))
        x = t.nodes.new("ShaderNodeMixShader"); n.put(x.inputs[0], fr); n.put(x.inputs[1], a.outputs[0]); n.put(x.inputs[2], g.outputs[0])
        o = t.nodes.new("ShaderNodeOutputMaterial"); n.put(o.inputs[0], haze(n, x.outputs[0]))
    def scale(n, c, f): return n.v("SCALE", c, scale=f)
    def ramp(n, x, stops):
        r = n.t.nodes.new("ShaderNodeValToRGB"); n.put(r.inputs[0], x); e = r.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for k, (p, c) in zip(e, stops): k.position = p; k.color = (*c, 1)
        return r.outputs[0]
    for nm in ("blade", "leaf"):
        n, r, s, dry, ac, hue, val, dadd, bru = begin(nm)
        h = n.m("ADD", n.m("MULTIPLY", r, .55), n.m("MULTIPLY", hue, .45))
        if nm == "blade": g = ramp(n, h, [(0, (.030, .080, .022)), (.30, (.050, .112, .020)), (.62, (.088, .150, .022)), (1, (.150, .185, .034))])
        else: g = ramp(n, h, [(0, (.026, .072, .016)), (.5, (.045, .108, .020)), (1, (.085, .150, .026))])
        straw = ramp(n, r, [(0, (.22, .155, .070)), (.5, (.34, .26, .13)), (1, (.46, .37, .21))])
        tipdry = n.m("MULTIPLY", n.ramp(s, .72, 1.0), n.m("MULTIPLY", n.ramp(r, .45, .9), .75))        # many blades have a dead tip
        dd = n.m("MAXIMUM", n.m("ADD", n.m("MULTIPLY", dry, n.ramp(dry, .3, .55)), dadd), tipdry, clamp=True)
        c = n.mix(dd, g, straw)
        c = n.mix(n.m("MULTIPLY", n.ramp(s, .34, 0.0), .55), c, (.105, .100, .035, 1))                 # pale sheath and shade at the foot
        c = n.mix(n.m("MULTIPLY", bru, .35), c, (.030, .055, .012, 1))                                 # crushed and wet
        vein = n.m("MULTIPLY_ADD", n.m("SINE", n.m("MULTIPLY", ac, 15.0 if nm == "blade" else 9.0)), .10, 1.0)
        c = scale(n, c, n.m("MULTIPLY", vein, val))
        trans = n.v("MULTIPLY", c, n.mix(dd, (1.75, 1.95, .62, 1), (.75, .62, .40, 1)))
        leafy(n, c, trans, .028 if nm == "blade" else .010, n.m("ADD", .36 if nm == "blade" else .52, n.m("MULTIPLY", r, .18)), .30 if nm == "blade" else .05)
    for nm, stops, tr, gl in (("straw", [(0, (.33, .25, .12)), (1, (.50, .41, .23))], (.7, .6, .4, 1), .03),
                              ("head", [(0, (.30, .20, .165)), (.35, (.27, .22, .115)), (.6, (.33, .29, .15)), (1, (.22, .23, .10))], (.95, .80, .55, 1), .03),
                              ("yellow", [(0, (.74, .60, .006)), (1, (.82, .70, .014))], (.62, .55, .05, 1), .04),
                              ("white", [(0, (.60, .57, .46)), (1, (.76, .74, .66))], (.6, .58, .5, 1), .02),
                              ("pink", [(0, (.50, .15, .26)), (.6, (.40, .085, .19)), (1, (.30, .12, .10))], (.7, .5, .6, 1), .02),
                              ("red", [(0, (.30, .070, .045)), (.6, (.36, .12, .060)), (1, (.26, .17, .060))], (.9, .6, .4, 1), .03),
                              ("stem", [(0, (.085, .13, .035)), (1, (.15, .17, .055))], (.45, .5, .2, 1), .05),
                              ("dark", [(0, (.045, .030, .018)), (1, (.10, .065, .035))], (.2, .15, .1, 1), .03)):
        n, r, s, dry, ac, hue, val, dadd, bru = begin(nm); c = ramp(n, r, stops)
        if nm == "stem": c = n.mix(dry, c, (.36, .29, .15, 1))
        c = scale(n, c, n.m("MULTIPLY", n.ramp(r, 0, 1, .85, 1.12, False), val)); leafy(n, c, n.v("MULTIPLY", c, tr), gl, .25 if nm == "yellow" else .45)
    return out

def to_mesh(g, name, mats):
    me = bpy.data.meshes.new(name); nq, nt = len(g["Q"]), len(g["T"]); me.vertices.add(len(g["V"])); me.vertices.foreach_set("co", g["V"].ravel())
    me.loops.add(nq * 4 + nt * 3); me.loops.foreach_set("vertex_index", np.concatenate([g["Q"].ravel(), g["T"].ravel()]).astype(np.int32)); me.polygons.add(nq + nt)
    me.polygons.foreach_set("loop_start", np.concatenate([np.arange(nq) * 4, nq * 4 + np.arange(nt) * 3]).astype(np.int32))
    used = np.concatenate([g["MQ"], g["MT"]]).astype(int); u = np.unique(used); rank = np.zeros(u.max() + 1, np.int32); rank[u] = np.arange(len(u))
    for k in u: me.materials.append(mats[geo.MATS[k]])
    me.polygons.foreach_set("material_index", rank[used]); me.polygons.foreach_set("use_smooth", np.ones(nq + nt, bool))
    a = me.attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", g["C"].ravel()); me.update(calc_edges=True); return me

def fit(a, b):
    """The 3 x 3 stretch E with a + a E = b as nearly as can be; what is high up on the plant counts most, its foot stays where it is."""
    a, b = a.astype(float), b.astype(float); w = (a[:, 2] / max(a[:, 2].max(), 1e-6)).clip(0, 1) ** 2 + .01; w /= w.sum(); return np.linalg.solve((a * w[:, None]).T @ a + np.diag([1, 1, .01]) * .012 ** 2, (a * w[:, None]).T @ (b - a))

class Lib:
    """Shapes of one layer in a collection that is never in the scene; index = order of adding."""
    def __init__(s, name, mats): s.c = bpy.data.collections.new("lib_" + name); s.name, s.mats, s.n, s.first, s.pts, s.E = name, mats, 0, [], 0, {}; G.setdefault("libs", []).append(s)
    def put(s, data):
        o = bpy.data.objects.new(f"{s.name}_{s.n:05d}", data); s.c.objects.link(o); s.n += 1; return s.n - 1
    def meet(s, n, a, b):
        """a and b are the points of the shapes n - 1 and n, two neighbouring bends of a plant. Finds the stretch that takes each one over to the other, so that they meet half way and nothing jumps when a plant changes shape."""
        if a is not None: s.E[n - 1, 0] = fit(a, b); s.E[n, 1] = fit(b, a)
    def table(s):
        """(items, 2, 3, 3): stretch towards the next bend, stretch towards the one before. At the ends the only one there is, turned round."""
        T = np.zeros((s.n, 2, 3, 3))
        for (n, k), e in s.E.items(): T[n, k] = e
        for n in range(s.n):
            for k in (0, 1):
                if (n, k) not in s.E and (n, 1 - k) in s.E: T[n, k] = -s.E[n, 1 - k]
        return T
    def shape(s, make, steps, press=(8, LEVELS)):
        """One plant in all its bends, then flattened. make(bend=, press=, pdir=) -> geo"""
        nd, lv = press or (0, ()); s.first.append((s.n, steps, nd, len(lv))); Bs = np.arange(steps) / max(steps - 1, 1) * BMAX if steps > 1 else [.35]
        last = None
        for b in Bs:
            g = make(bend=float(b)); s.pts += len(g["V"]); n = s.put(to_mesh(g, s.name, s.mats)); s.meet(n, last, g["V"]); last = g["V"]
        if press:
            for d in range(nd):
                a = d * 2 * np.pi / nd
                for l in lv: g = make(bend=.35 * (1 - l), press=l, pdir=(math.sin(a), math.cos(a))); s.pts += len(g["V"]); s.put(to_mesh(g, s.name, s.mats))

class Cloud:
    """Points that carry the instances of one layer: attributes m (matrix), idx, vis, tint."""
    def __init__(s, name, lib, n, coll):
        me = bpy.data.meshes.new(name); me.vertices.add(n); s.me = me; s.n = n
        for a, t in (("m", "FLOAT4X4"), ("idx", "INT"), ("vis", "BOOLEAN"), ("tint", "FLOAT_COLOR")): me.attributes.new(a, t, "POINT")
        s.o = bpy.data.objects.new(name, me); coll.objects.link(s.o)
        ng = bpy.data.node_groups.new(name, "GeometryNodeTree"); ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        def node(k, **p):
            x = ng.nodes.new(k)
            for a, v in p.items(): setattr(x, a, v)
            return x
        def named(nm, t): x = node("GeometryNodeInputNamedAttribute", data_type=t); x.inputs["Name"].default_value = nm; return x.outputs["Attribute"]
        i, o, c, p, tr = node("NodeGroupInput"), node("NodeGroupOutput"), node("GeometryNodeCollectionInfo"), node("GeometryNodeInstanceOnPoints"), node("GeometryNodeSetInstanceTransform")
        c.inputs["Collection"].default_value = lib.c; c.inputs["Separate Children"].default_value = True; c.inputs["Reset Children"].default_value = True; L = ng.links.new
        L(i.outputs[0], p.inputs["Points"]); L(c.outputs[0], p.inputs["Instance"]); p.inputs["Pick Instance"].default_value = True; L(named("idx", "INT"), p.inputs["Instance Index"]); L(named("vis", "BOOLEAN"), p.inputs["Selection"])
        L(p.outputs[0], tr.inputs["Instances"]); L(named("m", "FLOAT4X4"), tr.inputs["Transform"]); L(tr.outputs[0], o.inputs[0])
        s.o.modifiers.new("i", "NODES").node_group = ng
    def set(s, M=None, idx=None, vis=None, tint=None):
        A = s.me.attributes
        if M is not None: A["m"].data.foreach_set("value", M.astype(np.float32).ravel())
        if idx is not None: A["idx"].data.foreach_set("value", idx.astype(np.int32))
        if vis is not None: A["vis"].data.foreach_set("value", vis.astype(bool))
        if tint is not None: A["tint"].data.foreach_set("color", tint.astype(np.float32).ravel())
        s.me.update_tag()

def matrices(L, kx, ky, hz=None, E=None):
    """(n, 4, 4) column by column: stretch E of the shape itself, turn, scale, lean by (kx, ky) and follow the slope of the ground."""
    c, q = np.cos(L.yaw), np.sin(L.yaw); hz = L.hs if hz is None else hz; M = np.zeros((L.n, 4, 4))
    M[:, 0, 0], M[:, 0, 1] = c * L.mir * L.size, q * L.mir * L.size; M[:, 1, 0], M[:, 1, 1] = -q * L.size, c * L.size; M[:, 2, 0], M[:, 2, 1] = kx * hz, ky * hz
    M[:, :3, 2] = L.gx[:, None] * M[:, :3, 0] + L.gy[:, None] * M[:, :3, 1]; M[:, 2, 2] += hz
    if E is not None: M[:, :3, :3] += np.einsum("nij,njk->nik", E, M[:, :3, :3])
    M[:, 3, 0], M[:, 3, 1], M[:, 3, 2], M[:, 3, 3] = L.x, L.y, L.z, 1; return M

def seen(x, y, z, cam, d, margin=1.0):
    d = d / np.linalg.norm(d); r = np.cross(d, (0, 0, 1.0)); r /= np.linalg.norm(r); u = np.cross(r, d); X, Y, Z = x - cam[0], y - cam[1], z + .15 - cam[2]
    f = X * d[0] + Y * d[1] + Z * d[2]; a = X * r[0] + Y * r[1]; b = X * u[0] + Y * u[1] + Z * u[2]; f2 = np.maximum(f, 0)
    return (f > -margin) & (np.abs(a) < .80 * f2 + margin) & (np.abs(b) < .56 * f2 + margin)

class Sub:
    """The visible plants of a layer."""
    def __init__(s, L, k):
        for a in ("x", "y", "z", "gx", "gy", "rnd", "shape", "size", "hs", "yaw", "mir", "flex"): setattr(s, a, getattr(L, a)[k])
        s.n = len(k)

class Legs:
    """Grass parts around whatever of the robot moves through it, and swings back within half a second."""
    PARTS = (("shin_R", "foot_R"), ("shin_L", "foot_L"), ("foot_R", "toes_R"), ("foot_L", "toes_L"), ("thigh_R", "shin_R"), ("thigh_L", "shin_L"), ("forearm_R", "hand_R"), ("forearm_L", "hand_L"), ("pelvis", "chest"), ("chest", "head"))
    def __init__(s):
        import skeleton as S; p = CACHE + "/motion.npz"; s.P = None
        if not os.path.exists(p): return
        M = np.load(p)["M"][:, :, :, 3].astype(float); s.P = np.stack([M[:, S.INDEX[a]] * (1 - u) + M[:, S.INDEX[b]] * u for a, b in s.PARTS for u in (.1, .5, .9)], 1); s.r = np.repeat([.05, .05, .05, .05, .07, .07, .045, .045, .13, .14], 3); s.V = np.gradient(s.P, axis=0) * 30
        s.h = s.P[..., 2] - terrain.height(s.P[..., 0], s.P[..., 1])
    def push(s, x, y, tall, frame):
        """Extra bend (n, 2) in radians for plants at x, y that are tall metres high."""
        out = np.zeros((len(x), 2))
        if s.P is None: return out
        c = s.P[frame].mean(0); k = np.nonzero((np.abs(x - c[0]) < 2.6) & (np.abs(y - c[1]) < 3.2))[0]
        if not len(k): return out
        best = np.zeros(len(k)); o = np.zeros((len(k), 2))
        for f in range(max(frame - 12, 0), min(frame + 2, len(s.P))):
            a = (frame - f) / 30; w = math.exp(-max(a, 0) / .13) * math.cos(min(max(a, 0) * 9, 3.1)) if a >= 0 else .5
            for q in np.nonzero(s.h[f] < .42)[0]:
                dx, dy = x[k] - s.P[f, q, 0], y[k] - s.P[f, q, 1]; d = np.sqrt(dx * dx + dy * dy); v = s.V[f, q, :2]; m = min(np.hypot(*v) / 3, 1); e = w * (1.05 * np.exp(-(np.maximum(d - s.r[q], 0) / .075) ** 2)) * np.clip((tall[k] - s.h[f, q] + .12) / .15, 0, 1)
                n = np.stack([dx, dy], -1) / np.maximum(d, .02)[:, None] * (1 - .4 * m) + v[None] / max(np.hypot(*v), .3) * m * .8; t = np.abs(e) > np.abs(best); best[t] = e[t]; o[t] = n[t]
        out[k] = o * best[:, None]; return out

def bend_state(L, k, lib, breeze, press, frame, flutter=1.0):
    """Library index, lean, height, shine and stretch of the plants k of a layer (L = Sub(layer, k)) for one frame. Everything here must change little from frame to frame and depend on nothing but the frame."""
    B, u = breeze.get(L.x, L.y); w = L.rnd[:, 0:1]; b = (B[:, 0] * w + B[:, 1] * (1 - w)) * L.flex[:, None]; t = frame / 30.0
    a = L.rnd[:, 1] * 6.283; f = 1.3 + 1.3 * L.rnd[:, 2]; amp = flutter * (.012 + .0085 * u) * np.minimum(1.9 / f, 1.2)      # trembling: at most 3 times a second, faster looks like flicker at 30 pictures a second
    own = np.stack([np.sin(6.283 * f * t + a) * .8, np.sin(6.283 * f * 1.17 * t + a * 1.7)], -1) * amp[:, None]; lie = .22 * (own + .10 * b); b = b + own
    if G.get("legs") and flutter > .3: b = b + G["legs"].push(L.x, L.y, .30 * L.hs, frame)
    dx, dy = np.sin(L.yaw), -np.cos(L.yaw); m = b[:, 0] * dx + b[:, 1] * dy; first, steps = lib.F[L.shape, 0], lib.F[L.shape, 1]; dB = BMAX / np.maximum(steps - 1, 1)
    m1 = np.where(m > 1.35, 1.35 + .35 * np.tanh((m - 1.35) / .35), m); j = np.clip(np.rint(m1 / dB), 0, steps - 1).astype(int); r = np.where(steps > 1, m1 / dB - j, 0.0); idx = first + j; E = lib.T[idx, (r < 0).astype(int)] * np.abs(r)[:, None, None]      # the nearest bend, stretched towards its neighbour by the rest
    one = np.where(steps > 1, 0.0, m - .35); kx = .62 * (one * dx + (b[:, 0] - m * dx)); ky = .62 * (one * dy + (b[:, 1] - m * dy)); hz = L.hs; shine = .68 * field.ss(np.hypot(B[:, 0, 0], B[:, 0, 1]) * .5 + np.hypot(B[:, 1, 0], B[:, 1, 1]) * .5, .46, 1.04) * np.clip(L.flex, 0, 1.2); shine = np.stack([shine, .36 * shine], -1)
    if press is not None and hasattr(press, "pale"): w = press.pale[k] * np.clip((frame - press.palef[k]) / 4.0, 0, 1); q = G.get("uphill", 0.0) * (1 - field.ss(L.y, 50, 60)); shine = shine + np.stack([(.44 * (1 - q) - .52 * q) * w * (.45 + 1.1 * L.rnd[:, 6 % L.rnd.shape[1]]), (.20 * (1 - q) - .40 * q) * w], -1)      # lying grass: pale towards the sun and in the seed belt, dark green when one looks up the golden slope with the sun behind
    if press is not None and press.any.any():
        i = np.nonzero(press.any[k] & (lib.F[L.shape, 2] > 0))[0]
        if len(i):
            lv, d, since = press.now(frame, k[i]); on = lv > .2; i, lv, d, since = i[on], lv[on], d[on], since[on]
            c, q = np.cos(L.yaw[i]), np.sin(L.yaw[i]); lx = (c * d[:, 0] + q * d[:, 1]) * L.mir[i]; ly = -q * d[:, 0] + c * d[:, 1]
            nd, nl = lib.F[L.shape[i], 2], lib.F[L.shape[i], 3]; o = np.rint(np.arctan2(lx, ly) / (2 * np.pi / nd)).astype(int) % nd; l = np.where(nl == 3, np.where(lv > .87, 2, np.where(lv > .6, 1, 0)), np.where(lv > .75, 1, 0)); idx[i] = first[i] + steps[i] + o * nl + l
            hz = hz.copy(); hz[i] *= 1 + .30 * (1 - np.exp(-since / 9.0)); kx[i] = lie[i, 0]; ky[i] = lie[i, 1]; E[i] = 0
    return idx.astype(np.int32), kx, ky, hz, shine, E

def pose(e, S, k, frame):
    """Shape, matrix and shine of the plants k (S = Sub(layer, k)) of the layer entry e."""
    i, kx, ky, hz, sh, E = bend_state(S, k, e["lib"], G["breeze"], e["press"], frame, e["flutter"]); return i, matrices(S, kx, ky, hz, E), sh

dress = field.dress

def hair_mat(name="meadow_pappus", glow=1.0, share=.50):
    """Seed parachutes: white hairs that throw the low sun forwards, brown seeds."""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); n = N(t)
    a = t.nodes.new("ShaderNodeAttribute"); a.attribute_name = "white"; w = a.outputs["Fac"]; c = n.mix(w, (.14, .085, .045, 1), (.90, .885, .85, 1))
    d = t.nodes.new("ShaderNodeBsdfDiffuse"); n.put(d.inputs[0], n.v("SCALE", c, scale=.42)); l = t.nodes.new("ShaderNodeBsdfTranslucent"); n.put(l.inputs[0], n.v("SCALE", c, scale=.52)); s = t.nodes.new("ShaderNodeAddShader"); n.put(s.inputs[0], d.outputs[0]); n.put(s.inputs[1], l.outputs[0])
    h = t.nodes.new("ShaderNodeBsdfHair"); h.component = "Transmission"; n.put(h.inputs[0], n.v("SCALE", c, scale=glow)); h.inputs["RoughnessU"].default_value = .26; h.inputs["RoughnessV"].default_value = .45
    x = t.nodes.new("ShaderNodeMixShader"); n.put(x.inputs[0], n.m("MULTIPLY", w, share)); n.put(x.inputs[1], s.outputs[0]); n.put(x.inputs[2], h.outputs[0]); o = t.nodes.new("ShaderNodeOutputMaterial"); n.put(o.inputs[0], x.outputs[0]); return m

def to_hair(c, name, mat):
    h = bpy.data.hair_curves.new(name); h.add_curves(c["N"].tolist()); h.attributes["position"].data.foreach_set("vector", c["P"].ravel())
    r = h.attributes.get("radius") or h.attributes.new("radius", "FLOAT", "POINT"); r.data.foreach_set("value", c["R"]); w = h.attributes.new("white", "FLOAT", "POINT"); w.data.foreach_set("value", c["W"]); h.materials.append(mat); return h

def ground(coll):
    """Soil and thatch under the grass, fine near the route."""
    def axis(a, b, lo, hi, fine, grow=1.09, top=6.0):
        v = list(np.arange(lo, hi + 1e-6, fine)); s = fine
        while v[-1] < b: s = min(s * grow, top); v.append(v[-1] + s)
        s = fine; w = []
        x = lo
        while x > a: s = min(s * grow, top); x -= s; w.append(x)
        return np.array(w[::-1] + v)
    xs, ys = axis(-112, 112, -3.4, 3.4, .07), axis(-60, 152, -3, 80, .08); X, Y = np.meshgrid(xs, ys); Z = terrain.height(X, Y); n, k = len(xs), len(ys)
    th = field.thin(X, Y); mole = np.zeros_like(X)
    for mx, my, mr, mh in terrain.MOLES: mole = np.maximum(mole, 1 - field.ss(np.hypot(X - mx, Y - my) + .05 * (field.vnoise(X, Y, .08, 5) - .5), mr * .95, mr * 1.45))
    f = (np.arange(k - 1)[:, None] * n + np.arange(n - 1)[None]).ravel(); Q = np.stack([f, f + 1, f + n + 1, f + n], -1)
    me = bpy.data.meshes.new("ground"); me.vertices.add(n * k); me.vertices.foreach_set("co", np.stack([X, Y, Z], -1).astype(np.float32).ravel()); me.loops.add(len(Q) * 4); me.loops.foreach_set("vertex_index", Q.ravel().astype(np.int32)); me.polygons.add(len(Q)); me.polygons.foreach_set("loop_start", (np.arange(len(Q)) * 4).astype(np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(Q), bool))
    a = me.attributes.new("g", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.stack([th, mole, field.fbm(X, Y, 1.1, 41), np.ones_like(X)], -1).astype(np.float32).ravel()); me.update(calc_edges=True)
    m = bpy.data.materials.new("meadow_ground"); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N_ = N(t); gp = t.nodes.new("ShaderNodeNewGeometry"); pos = gp.outputs["Position"]
    a = t.nodes.new("ShaderNodeAttribute"); a.attribute_name = "g"; s = t.nodes.new("ShaderNodeSeparateColor"); N_.put(s.inputs[0], a.outputs["Color"]); th, mo, nz = s.outputs
    def tex(folder, L, rot, f="Diffuse.jpg", data=False): i = t.nodes.new("ShaderNodeTexImage"); i.image = image(f"{TEX}/{folder}/{f}", data); N_.put(i.inputs[0], N_.map(pos, rot=(0, 0, rot), scale=(1 / L, 1 / L, 1 / L))); return i.outputs[0]
    thatch = N_.mix(N_.ramp(nz, .35, .6), tex("forest_ground_04", 1.7, .3), tex("grass_path_2", 1.4, 1.2)); thatch = N_.v("MULTIPLY", thatch, (.42, .46, .30)); soil = N_.v("MULTIPLY", tex("brown_mud_dry", 1.1, .7), (.36, .33, .27))
    c = N_.mix(N_.ramp(th, .45, .9), thatch, soil); c = N_.mix(mo, c, N_.v("MULTIPLY", tex("brown_mud_leaves_01", .8, 2.0), (.36, .31, .27)))
    hgt = N_.mix(mo, tex("forest_ground_04", 1.7, .3, "Displacement.jpg", True), tex("brown_mud_dry", 1.1, .7, "Displacement.jpg", True)); b = t.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value = .8; b.inputs["Distance"].default_value = .02; N_.put(b.inputs["Height"], N_.m("ADD", hgt, N_.m("MULTIPLY", N_.noise(pos, 90, 5, .6), N_.m("MULTIPLY", mo, .7))))
    # far away the ground takes the colour of the sward that stands on it
    cd = t.nodes.new("ShaderNodeCameraData"); far = N_.ramp(cd.outputs["View Distance"], 22, 60); c = N_.mix(far, c, sward(N_, pos))
    d = t.nodes.new("ShaderNodeBsdfDiffuse"); N_.put(d.inputs[0], c); N_.put(d.inputs["Normal"], b.outputs[0]); o = t.nodes.new("ShaderNodeOutputMaterial"); N_.put(o.inputs[0], haze(N_, d.outputs[0])); me.materials.append(m)
    ob = bpy.data.objects.new("ground", me); coll.objects.link(ob); return ob

FOOT = 168.0                                      # our field ends at a hedge here
SWARD = ((.090, .145, .028), (.200, .205, .060), (.335, .305, .160))   # what standing grass looks like from far away: brighter than its blades, because it is lit from the side and through
HAZE_L = 2300.0                                   # metres for two thirds of the light to be lost
def sward(n, pos):
    """Colour of the standing grass from far away: green and yellower drifts, pale dry patches, darker tussocks and old droppings of cattle."""
    c = n.mix(n.ramp(n.noise(pos, .16, 6, .62), .36, .64), SWARD[0], SWARD[1]); dry = n.m("MULTIPLY", n.ramp(n.noise(n.map(pos, (31, 7, 0)), .075, 7, .66), .50, .66), .62); c = n.mix(dry, c, SWARD[2])
    tus = n.ramp(n.noise(n.map(pos, (5, 17, 0)), .55, 4, .6), .60, .70); return n.mix(n.m("MULTIPLY", tus, .55), c, (.040, .072, .016, 1))

def haze(n, shader):
    """Air between the camera and far things: colour from the direction to the sun, like the sky just above the horizon."""
    t = n.t; cd = t.nodes.new("ShaderNodeCameraData"); g = t.nodes.new("ShaderNodeNewGeometry"); lp = t.nodes.new("ShaderNodeLightPath"); mu = n.v("DOT_PRODUCT", g.outputs["Incoming"], tuple(-SUN_DIR)); f = n.m("MAXIMUM", mu, 0.0)
    q = n.m("SUBTRACT", 1.0, n.m("EXPONENT", n.m("MULTIPLY", n.m("MAXIMUM", n.m("SUBTRACT", cd.outputs["View Distance"], 25.0), 0.0), -1 / HAZE_L))); q = n.m("MULTIPLY", q, lp.outputs[0])
    col = n.v("ADD", n.v("ADD", n.v("ADD", (.33, .39, .41), n.v("SCALE", (.62, .50, .34), scale=n.m("POWER", f, 2.2))), n.v("SCALE", (1.05, .78, .46), scale=n.m("POWER", f, 7.0))), n.v("SCALE", (3.2, 2.2, 1.05), scale=n.m("POWER", f, 48.0)))
    e = t.nodes.new("ShaderNodeEmission"); n.put(e.inputs[0], col); e.inputs[1].default_value = SKY / .05; x = t.nodes.new("ShaderNodeMixShader"); n.put(x.inputs[0], q); n.put(x.inputs[1], shader); n.put(x.inputs[2], e.outputs[0]); return x.outputs[0]

QUALITY = dict(final=(1.0, 1.0), preview=(1.0, .85), draft=(.6, .5))
def build(scene, cam_path, frames=None, quality="final", parts=("grass", "clocks", "valley")):
    """cam_path = (positions (F, 3), view directions (F, 3)) for the WHOLE film. frames = the frames this Blender will render."""
    cam, view = (np.asarray(a, float) for a in cam_path); fr = list(range(len(cam))) if frames is None else list(frames); q = QUALITY[quality]; import time; t0 = time.time(); g = np.random.default_rng(3)
    coll = bpy.data.collections.new("meadow"); scene.collection.children.link(coll); mats = materials(); D = field.CamDistance(cam); G.update(cam=cam, view=view, layers=[], scene=scene, last=None)
    G["libs"] = []; G["ground"] = ground(coll); ss = field.ss; pts = 0
    press = [CACHE + "/stamps_robot.npy", CACHE + "/stamps_friend.npy"]
    look = fr if len(fr) <= 150 else fr[::2] + [fr[-1]]; furrow = field.leg_stamps(CACHE)
    def layer(L, lib, flutter=1.0, pressed=True, name=None):
        lib.F = np.array([(*a, 0, 0)[:4] for a in lib.first]); lib.T = lib.table(); k = np.zeros(L.n, bool)
        for f in look: k |= seen(L.x, L.y, L.z, cam[f], view[f], 1.6)
        L.id = np.nonzero(k)[0]; L.cut(k); P = None
        if pressed and L.n: P = field.Press(press, furrow); P.bind(L.x, L.y)
        if not L.n: return None
        c = Cloud(name or lib.name, lib, L.n, coll); c.set(tint=L.tint); e = dict(L=L, lib=lib, cloud=c, press=P, flutter=flutter); G["layers"].append(e); return e
    def lib(name, press=True): l = Lib(name, mats); l.pressed = press; return l
    tufts, tuss, near_h, herbs, flow = lib("tuft"), lib("tussock"), lib("heads"), lib("herb"), lib("flower")
    st = np.concatenate([np.load(f)[:, 1:3] for f in press if os.path.exists(f)] or [np.zeros((0, 2))]); DS = field.CamDistance(np.concatenate([cam[:, :2], st[::3]]))
    few = (4, (.55, 1.0)); mid8 = (8, (.55, 1.0))
    if "grass" in parts:
        # within 3 m of the route and of every pressed place: single tufts
        nk = [(0, 7, 24), (1, 6, 24), (2, 3, 20), (4, 3, 10)]; start = {}
        for k, c, n in nk:
            start[k] = (len(tufts.first), c)
            for s in range(c): tufts.shape(lambda s=s, k=k, **kw: geo.tuft(s, k, **kw), n)
        near = lambda x, y: 1 - ss(DS(x, y), 2.4, 3.6)
        L = field.Layer("tuft", (-9, 9, -6, 86), .083 / q[0] ** .5, 11, lambda x, y: near(x, y) * (1 - .34 * field.thin(x, y))); dress(L, 12)
        th, u = field.thin(L.x, L.y), L.rnd[:, 3]; fine = field.vnoise(L.x, L.y, 1.7, 15); kind = np.where(u < .11 + .25 * th, 2, np.where(u < .11 + .75 * th, 4, np.where(L.rnd[:, 4] < .25 + .6 * fine, 0, 1))); L.shape = np.array([start[k][0] + int(r * start[k][1]) for k, r in zip(kind, L.rnd[:, 5])]); layer(L, tufts)
        # straw lying on the soil
        fl = lib("litter"); [fl.put(to_mesh(geo.tuft(s % 3, 2, press=1.0, pdir=(math.sin(s * 1.3), math.cos(s * 1.3))), "litter", mats)) for s in range(9)]; fl.first = [(i, 1) for i in range(9)]
        L = field.Layer("litter", (-8, 8, -6, 86), .14, 21, lambda x, y: .55 * (1 - ss(D(x, y), 3, 5.5))); dress(L, 22, yaw=3.14); L.tint[:, 1] *= np.random.default_rng(23).uniform(.34, .80, L.n); L.shape = (L.rnd[:, 5] * 9).astype(int); L.hs[:] = .45; L.flex[:] = 0; layer(L, fl, 0, False)
        # tussocks
        for s in range(4): tuss.shape(lambda s=s, **kw: geo.tuft(s, 3, **kw), 40, mid8)
        L = field.Layer("tussock", (-84, 84, -30, 150), .42, 31, lambda x, y: .75 * (1 - ss(np.abs(x), 58, 82)) * ss(field.fbm(x, y, 4.0, 901), .50, .68) * (1 - field.thin(x, y)) * (1 - .72 * ss(D(x, y), 10, 24)) * (1 - ss(D(x, y), 84, 120))); dress(L, 32, size=(.8, 1.35), hs=(.85, 1.25)); L.size *= 1 + .5 * ss(D(L.x, L.y), 12, 40); L.shape = (L.rnd[:, 5] * 4).astype(int); L.tint[:, 0] = np.clip(L.tint[:, 0] - .2, 0, 1); layer(L, tuss)
        # low leaves
        for s in range(12): herbs.shape(lambda s=s, **kw: geo.herb(s, **kw), 6, few)
        L = field.Layer("herb", (-9, 9, -6, 86), .125, 41, lambda x, y: (1 - ss(D(x, y), 3.2, 6)) * (.30 + .55 * field.vnoise(x, y, 1.9, 43)) * (1 - .75 * field.thin(x, y))); dress(L, 42, yaw=3.14, hs=(.8, 1.3)); cl = field.vnoise(L.x, L.y, 1.4, 47); dn = field.belt(L.x, L.y) > .2; u = L.rnd[:, 5]
        L.shape = np.where(dn & (L.rnd[:, 4] < .6), 7 + (u * 3).astype(int), np.where(cl > .58, (u * 3).astype(int), np.where(L.rnd[:, 4] < .35, 3 + (u * 2).astype(int), np.where(L.rnd[:, 4] < .7, 5 + (u * 2).astype(int), 10 + (u * 2).astype(int))))); layer(L, herbs, .4)
        # flowering grasses, near and far versions of the same plants
        for lod in (0, 1):
            for s in range(10): near_h.shape(lambda s=s, lod=lod, **kw: geo.heads(s, lod, **kw), 24 if lod == 0 else 20, few if lod == 0 else None)
        def far(L, n, d=5.0): return np.where(DS(L.x, L.y) < d, 0, n)
        L = field.Layer("heads", (-38, 38, -12, 112), .20, 51, lambda x, y: (.16 + .75 * ss(field.fbm(x, y, 3.0, 53), .36, .64)) * (1 - .8 * field.thin(x, y)) * (1 - .55 * ss(D(x, y), 10, 34))); dress(L, 52, flex=1.12, hs=(.8, 1.12)); sp = np.floor(field.vnoise(L.x, L.y, 2.6, 57) * 3 + L.rnd[:, 4] * 2.4).astype(int) % 5; L.shape = sp + 5 * (L.rnd[:, 5] < .5) + far(L, 10); layer(L, near_h)
        # flowers in drifts
        for lod in (0, 1):
            for s in range(12): flow.shape(lambda s=s, lod=lod, **kw: geo.flower(s, lod, **kw), 16 if lod == 0 else 12, few if lod == 0 else None)
        L = field.Layer("flowers", (-38, 38, -12, 112), .19, 61, lambda x, y: (.04 + .62 * ss(field.fbm(x, y, 4.6, 63), .47, .70) + .18 * ss(field.fbm(x, y, 2.1, 67), .55, .7)) * (1 - .5 * ss(D(x, y), 12, 36))); dress(L, 62, hs=(.92, 1.2)); b = field.fbm(L.x, L.y, 4.6, 63) + .25 * (L.rnd[:, 4] - .5); u = L.rnd[:, 5]
        L.shape = np.where(b > .50, (u * 5).astype(int), np.where(L.rnd[:, 3] < .45, 5 + (u * 3).astype(int), np.where(L.rnd[:, 3] < .72, 8 + (u * 2).astype(int), 10 + (u * 2).astype(int)))) + far(L, 12); layer(L, flow)
        # further off: bigger and bigger pieces of sward. shape count, radius, blades, width, rows, bends, spacing, where it starts and ends, box
        for i, (c, R, n, wide, K, steps, sp, d0, d1, d2, d3, box, vary) in enumerate(((8, .14, 80, 1.15, 5, 32, .140, 2.4, 3.6, 8, 11, (-15, 15, -12, 90), 0), (8, .20, 130, 1.7, 4, 32, .200, 8, 11, 22, 28, (-32, 32, -18, 112), 0), (7, .55, 380, 3.0, 3, 28, .500, 22, 28, 50, 72, (-75, 75, -40, 145), .5), (6, 1.15, 250, 6.5, 2, 28, .860, 50, 72, 1e4, 2e4, (-190, 190, -70, 236), 1.0))):
            l = lib(f"patch{i}"); [l.shape(lambda s=s, **kw: geo.patch(20 * i + s, R, n, wide, K, **kw), steps, None) for s in range(c)]; dist = DS if i == 0 else D
            L = field.Layer(f"patch{i}", box, sp / q[1] ** .5, 71 + i, lambda x, y: ss(dist(x, y), d0, d1) * (1 - ss(D(x, y), d2, d3)) * (1 - .4 * field.thin(x, y)) * (y + .25 * np.abs(x) < FOOT - 1)); dress(L, 75 + i, yaw=.6, hs=(.9, 1.2 + .3 * vary)); L.shape = (L.rnd[:, 5] * c).astype(int)
            if vary: big = field.fbm(L.x, L.y, 26, 811); L.tint[:, 0] = np.clip(L.tint[:, 0] * (1 - .4 * vary) + vary * 1.1 * (big - .3), 0, 1); L.tint[:, 1] *= 1 + vary * (.90 * field.fbm(L.x, L.y, 11, 815) - .42); L.tint[:, 2] += vary * .60 * ss(field.fbm(L.x, L.y, 15, 817), .50, .68)
            layer(L, l, 1.0 if i < 2 else .6, False)
        crumbs(coll, mats, D, layer, lib)
    def safe(f):                                  # in tests (SAFE=1) one broken part does not stop the picture
        try: return f()
        except Exception:
            if not os.environ.get("SAFE"): raise
            import traceback; traceback.print_exc()
    if "clocks" in parts: safe(lambda: clocks(coll, mats, D, layer, lib)); G["burst"] = safe(lambda: Burst(coll, fr)) or (lambda *a: None)
    G["breeze"] = field.Breeze(); G["legs"] = Legs()
    if "valley" in parts:
        import meadow_valley; G["valley"] = safe(lambda: meadow_valley.build(scene, coll, cam, view, fr, sys.modules[__name__]))
    if os.environ.get("KEEP_SHAPES", "1") not in ("", "0"): keep_shapes(coll)      # KEEP_SHAPES=0 only to compare
    for m in bpy.data.materials:                   # the air in front of far things is written as emission: it must not count as a lamp
        if m.name.startswith(("meadow_", "valley_")) and m.cycles.emission_sampling != "NONE": m.cycles.emission_sampling = "NONE"
    cnt = {}
    for m in bpy.data.meshes: k = m.name.split('.')[0]; cnt[k] = cnt.get(k, 0) + len(m.vertices)
    n = sum(e["L"].n for e in G["layers"]); print(f"meadow built in {time.time() - t0:.1f} s: {n} plants in {len(G['layers'])} layers, " + ", ".join(f"{e['cloud'].o.name} {e['L'].n}" for e in G["layers"]) + f"; {sum(len(m.vertices) for m in bpy.data.meshes) / 1e6:.2f} M mesh points, {sum(len(h.points) for h in bpy.data.hair_curves) / 1e6:.2f} M hair points: " + ", ".join(f"{k} {v / 1e3:.0f}k" for k, v in sorted(cnt.items(), key=lambda a: -a[1])[:14]), flush=True)

def keep_shapes(coll):
    """Every plant shape stays in the scene all the time, once, as a speck five metres under the hill. Otherwise shapes come and go from frame to frame, the places of all others in the card's memory shift, and Cycles builds all of them anew for every picture."""
    z = float(terrain.height(0.0, 40.0)) - 5
    for l in G["libs"]:
        if not l.n: continue
        M = np.tile(np.eye(4), (l.n, 1, 1)); M[:, :3, :3] *= 1e-3; M[:, 3, :3] = (0, 40, z); M[:, 3, 0] = np.arange(l.n) * 1e-3; c = Cloud("keep_" + l.name, l, l.n, coll); c.set(M=M, idx=np.arange(l.n), vis=np.ones(l.n, bool), tint=np.ones((l.n, 4)))

def crumbs(coll, mats, D, layer, lib):
    """Loose soil on the molehills."""
    l = lib("crumb", False); g = np.random.default_rng(91); ico = np.array([[0, 0, 1], [.894, 0, .447], [.276, .851, .447], [-.724, .526, .447], [-.724, -.526, .447], [.276, -.851, .447], [.724, .526, -.447], [-.276, .851, -.447], [-.894, 0, -.447], [-.276, -.851, -.447], [.724, -.526, -.447], [0, 0, -1]])
    T = np.array([[0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 5], [0, 5, 1], [1, 6, 2], [2, 7, 3], [3, 8, 4], [4, 9, 5], [5, 10, 1], [6, 7, 2], [7, 8, 3], [8, 9, 4], [9, 10, 5], [10, 6, 1], [6, 11, 7], [7, 11, 8], [8, 11, 9], [9, 11, 10], [10, 11, 6]])
    m = bpy.data.materials.new("meadow_soil"); b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.052, .034, .021, 1); b.inputs["Roughness"].default_value = .95; b.inputs["Specular IOR Level"].default_value = .2; mm = {**mats, "soil": m}; l.mats = mm
    for s in range(8):
        q = geo.Geo(); q.add(ico * g.uniform(.6, 1.15, (12, 1)) * g.uniform(.7, 1.2, 3), np.zeros((12, 4)), None, T, geo.SOIL); l.put(to_mesh(q.done(), "crumb", mm)); l.first.append((s, 1))
    P = []
    for i, (mx, my, mr, mh) in enumerate(terrain.MOLES):
        n = int(900 * (mr / .2) ** 2); a = g.uniform(0, 6.283, n); r = mr * 1.35 * np.sqrt(g.uniform(0, 1, n)) * (1 + .35 * (g.uniform(0, 1, n) > .93)); P.append(np.stack([mx + r * np.cos(a), my + r * np.sin(a)], -1))
    L = field.Layer.__new__(field.Layer); L.name = "crumb"; P = np.concatenate(P); L.x, L.y = P[:, 0], P[:, 1]; L.n = len(P); L.rnd = g.uniform(0, 1, (L.n, 6)); L.cut(D(L.x, L.y) < 14); dress(L, 92, yaw=3.14); s = .0022 * np.exp(g.exponential(.62, L.n)); L.size = np.minimum(s, .02); L.hs = L.size * g.uniform(.6, 1, L.n); L.flex[:] = 0; L.gx[:] = 0; L.gy[:] = 0; L.shape = (L.rnd[:, 5] * 8).astype(int); layer(L, l, 0, False)

clock_layers, CLOCKS, CSTEPS = field.clock_layers, field.CLOCKS, field.CSTEPS

def clocks(coll, mats, D, layer, lib):
    st = lib("clockstem"); tips = []
    for s in range(CLOCKS): st.shape(lambda s=s, **kw: geo.clockstem(s, tip=tips, **kw), CSTEPS)
    G["tips"] = np.array([[np.concatenate(a).ravel() for a in [t]] for t in tips]).reshape(-1, 3, 3)
    L = clock_layers(); full = L.id; bare = L.bare; e = layer(L, st, .6, name="clockstem")
    hm = hair_mat(); hl = Lib("clock", mats); H = G["clock_heads"] = {}
    for lod in range(3):
        for v in range(3): hl.put(to_hair(geo.clock(v, lod), "clock", hm))
        hl.put(to_hair(geo.clock(5, lod, .55, gap=(1, .2, .5)), "clock", hm)); hl.put(to_hair(geo.clock(6, lod, .22), "clock", hm))
    if e:
        dd = D(L.x, L.y); L.lod = np.where(dd < 2.6, 0, np.where(dd < 7.5, 1, 2)); H.update(e=e, cloud=Cloud("clock", hl, L.n, coll)); r = os.path.join(CACHE, "burst_heads.npz"); L.gone = np.full(L.n, 1e9); L.left = np.ones(L.n)
        if os.path.exists(r): z = np.load(r); L.gone = z["frame"][L.id]; L.left = z["left"][L.id]
    # further to the sides: groups of stems with their balls
    cs, ch = lib("clockgroup", False), Lib("clockgroup_heads", mats)
    for s in range(4):
        far = [geo.clock(v, 3) for v in range(3)]
        for b in np.arange(14) / 13 * BMAX:
            tp = []; g = geo.clockstem(50 + s, bend=float(b), n=11, R=.26, tip=tp); n = cs.put(to_mesh(g, "cg", mats)); c, t, sd = tp[0]; cs.meet(n, None if b == 0 else was, c); was = c; y = np.cross(t, sd); parts = []
            for i in range(11): f = far[i % 3]; parts.append(((f["P"][:, :1] * sd[i] + f["P"][:, 1:2] * y[i] + f["P"][:, 2:] * t[i] + c[i]).reshape(-1, 2, 3), f["R"].reshape(-1, 2), f["W"].reshape(-1, 2)))
            ch.put(to_hair(geo.pack(parts), "cg", hm))
        cs.first.append((s * 14, 14))
    B = field.Layer("clockgroup", (-60, 60, 46, 90), .52, 111, lambda x, y: np.clip(field.belt(x, y) * .92, 0, 1) * (np.abs(x) >= 10.3)); dress(B, 112, flex=.78, hs=(.9, 1.2)); B.shape = (B.rnd[:, 5] * 4).astype(int); e2 = layer(B, cs, .6, False)
    if e2: H["group"] = (e2, Cloud("clockgroup_heads", ch, B.n, coll))

def heads_now(L, idx, M, tips):
    """Matrices of the seed balls that sit on the stems' tips."""
    t = tips[idx - 0]; c = np.einsum("nij,ni->nj", M[:, :3, :3], t[:, 0]) + M[:, 3, :3]; a = np.einsum("nij,ni->nj", M[:, :3, :3], t[:, 1]); a = geo.unit(a); s = np.einsum("nij,ni->nj", M[:, :3, :3], t[:, 2]); s = geo.unit(s - (s * a).sum(-1, keepdims=True) * a); q = L.rnd[:, 3] * 6.283
    x = s * np.cos(q)[:, None] + np.cross(a, s) * np.sin(q)[:, None]; y = np.cross(a, x); k = (.86 + .3 * L.rnd[:, 4])[:, None]; H = np.zeros((L.n, 4, 4)); H[:, 0, :3], H[:, 1, :3], H[:, 2, :3], H[:, 3, :3], H[:, 3, 3] = x * k, y * k, a * k, c, 1; return H

def update(frame, cam=None, view=None):
    """Everything as it is in this frame. cam and view replace the route's camera for a test picture."""
    if not G["layers"] and "burst" not in G: return
    c = G["cam"][frame] if cam is None else np.asarray(cam, float); d = G["view"][frame] if view is None else np.asarray(view, float); B = G["breeze"]; G["uphill"] = float(field.ss(-d[1], .15, .75)); B.go(frame); tot = 0; H = G.get("clock_heads", {})
    for e in G["layers"]:
        L = e["L"]; vis = seen(L.x, L.y, L.z, c, d); k = np.nonzero(vis)[0]; tot += len(k); S = Sub(L, k); i, m, sh = pose(e, S, k, frame); tn = e.setdefault("tn", L.tint.astype(np.float32).copy()); tn[k, 1] = L.tint[k, 1] * (1 + sh[:, 0]); tn[k, 2] = L.tint[k, 2] + sh[:, 1]
        M = e.setdefault("M", np.tile(np.eye(4, dtype=np.float32), (L.n, 1, 1))); idx = e.setdefault("idx", np.zeros(L.n, np.int32)); M[k] = m; idx[k] = i; e["cloud"].set(M=M, idx=idx, vis=vis, tint=tn)
        if H.get("e") is e:
            gone = frame >= L.gone; v = np.where(L.bare < .10, 4, np.where(L.bare < .22, 3, (L.rnd[:, 4] * 3).astype(int))); v = np.where(gone, np.where(L.left > .4, 3, 4), v) + 5 * L.lod; hm = e.setdefault("HM", np.tile(np.eye(4, dtype=np.float32), (L.n, 1, 1))); hm[k] = heads_now(S, i, m, G["tips"]); H["cloud"].set(M=hm, idx=v, vis=vis & (L.bare > .035) & ~(gone & (L.left < .06)))
        if "group" in H and H["group"][0] is e: H["group"][1].set(M=M, idx=idx, vis=vis)
    if "burst" in G: G["burst"](frame, c, d)
    G["last"] = frame; G["seen"] = tot

class Burst:
    """Seeds in the air, from the simulation's file of each frame."""
    def __init__(s, coll, fr):
        s.dir = CACHE + "/burst"; n = 0
        for f in list(fr)[::8] + [fr[-1]]:
            p = f"{s.dir}/{f:04d}.npz"
            if os.path.exists(p): n = max(n, len(np.load(p)["id"]))
        s.n = int(n * 1.25) + 500 if n else 0; s.c = None
        if not s.n: return
        l = Lib("seed", {}); hm = hair_mat("meadow_pappus_air", 2.9, .74); [l.put(to_hair(geo.flying_seed(v, lod), "seed", hm)) for lod in range(3) for v in range(4)]; s.c = Cloud("burst", l, s.n, coll); s.c.set(tint=np.ones((s.n, 4)))
    def __call__(s, frame, cam, view):
        if s.c is None: return
        p = f"{s.dir}/{frame:04d}.npz"; M = np.zeros((s.n, 4, 4)); M[:, 3, 3] = 1; idx = np.zeros(s.n, int); vis = np.zeros(s.n, bool)
        if os.path.exists(p):
            z = np.load(p); n = min(len(z["id"]), s.n); i = z["id"][:n]; P = z["p"][:n].astype(float); a = geo.unit(z["a"][:n].astype(float)); x = z["x"][:n].astype(float); x = geo.unit(x - (x * a).sum(1, keepdims=True) * a); k = (.82 + .36 * ((i * .7548) % 1))[:, None]
            M[:n, 0, :3], M[:n, 1, :3], M[:n, 2, :3], M[:n, 3, :3] = x * k, np.cross(a, x) * k, a * k, P; d = np.linalg.norm(P - cam, axis=1) * (.85 + .3 * ((i * .5698) % 1)); idx[:n] = np.where(d < 1.2, 0, np.where(d < 3.6, 4, 8)) + i % 4; vis[:n] = seen(P[:, 0], P[:, 1], P[:, 2] - .15, cam, view, .25) & (d > .05)
        s.c.set(M=M, idx=idx, vis=vis)

def stuck_seeds(scene, path):
    """Seeds caught in the robot's coat. Returns f(frame, M) with M (P, 3, 4) the part matrices of that frame. Call it after the robot is posed: every seed hangs on a hair of the coat and moves with it."""
    import skeleton as S
    z = dict(np.load(path)); n = len(z["part"]); hm = bpy.data.materials.get("meadow_pappus") or hair_mat(); l = Lib("stuck", {}); [l.put(to_hair(geo.flying_seed(20 + v, 0), "stuck", hm)) for v in range(5)]; c = Cloud("stuck_seeds", l, n, scene.collection); c.set(tint=np.ones((n, 4)), idx=np.arange(n) % 5)
    r = np.random.default_rng(5); side, turn = r.normal(0, 1, (n, 3)), z["spin"].astype(float); base, nor = z["pos"].astype(float), geo.unit(z["normal"].astype(float)); tilt = z["tilt"][:, None]; hang = []
    def points(cu): a = np.empty(len(cu.points) * 3, np.float32); cu.attributes["position"].data.foreach_get("vector", a); return a.reshape(-1, 5, 3)
    name = {i: p for i, p in enumerate(S.PARTS)}; done = np.zeros(n, bool); ears = np.nonzero(np.array([name[i] == "head" for i in z["part"]]))[0][::3]                  # a third of the head's seeds sit on the ears
    groups = [(o, np.nonzero((z["part"] == i) & ~np.isin(np.arange(n), ears))[0]) for i, p in name.items() for o in [bpy.data.objects.get("coat " + p)] if o is not None] + [(o, ears[k::2]) for k, sd in enumerate("RL") for o in [bpy.data.objects.get("coat ear out " + sd)] if o is not None]
    for o, k in groups:
        if not len(k): continue
        P = points(o.data)
        if "ear" in o.name: j = (np.linspace(.08, .92, len(k)) * len(P)).astype(int); q = P[:, 0]; box = q.min(0), q.max(0); g = np.random.default_rng(len(o.name)).uniform(0, 1, (len(k), 3)); w = box[0] + g * (box[1] - box[0]); j = np.array([((q - a) ** 2).sum(1).argmin() for a in w])
        else: j = np.array([((P[:, 0] - a) ** 2).sum(1).argmin() for a in base[k]])
        hang.append((o, k, j)); done[k] = True
    free = np.nonzero(~done)[0]
    def put(frame, M):
        M = np.asarray(M, float); W, D = np.zeros((n, 3)), np.zeros((n, 3))
        Q = M[z["part"][free]]; D[free] = np.einsum("nij,nj->ni", Q[:, :, :3], nor[free]); W[free] = np.einsum("nij,nj->ni", Q[:, :, :3], base[free]) + Q[:, :, 3] + D[free] * .004
        for o, k, j in hang: X = np.array(o.matrix_world); P = points(o.data)[j]; W[k] = (P[:, 2] * .5 + P[:, 3] * .5) @ X[:3, :3].T + X[:3, 3]; D[k] = geo.unit((P[:, 3] - P[:, 0]) @ X[:3, :3].T)
        ax = geo.unit(D * (.5 + .7 * tilt) + geo.unit(side) * .75); x = geo.unit(np.cross(ax, np.stack([np.cos(turn), np.sin(turn), .3 + 0 * turn], -1))); A = np.zeros((n, 4, 4)); A[:, 0, :3], A[:, 1, :3], A[:, 2, :3], A[:, 3, :3], A[:, 3, 3] = x, np.cross(ax, x), ax, W + ax * .013, 1
        c.set(M=A, vis=z["frame"] <= frame)
    return put
