"""Blocks of ice, the plain, the grooves, the ring, the giant (30.0 to 37.0 s). Unit = radius of the giant, origin = the ship. How it works: ring/NOTES.md. Before the first picture: bash ring/all.sh
Only the blocks are lit by lamps. Plain and giant are computed in their own shaders (light, shadows, haze), so they need one sample and never sparkle.
extra words: only=blocks|sheet|giant (for looking at one part)   near=1 (blocks without the plain fading in)   maps=old|test (other clouds)"""
from world import *
import numpy as np, path, stage
from ringnum import *
from ringnum import _s
PLACE = "ring"; SPP = 96; BOUNCES = 4; KEEP = True
def EXPOSURE(t): return -.45 + .35 * float(_s(t, 31.2, 33.4))
ICE = .46                                                      # how much light a block throws back, on average
K_RING = .816                                                  # brightness of the plain, so that it equals that of the blocks: measured with ring/measure.py
TURN = 0.                                                      # how far the globe is turned at 34.2 s (radians): 0 = the same side as in still 2
GONE = 36.35, 36.65                                            # seconds: the last grain of planet and ring goes out
SUNC = (1., .955, .89); O = f"{ROOT}/out/ring"

# ---------------------------------------------------------------- small helpers for shaders
def sm(g, x, a, b, lo=0., hi=1.):
    n = g.add("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); g.put(n.inputs["Value"], x)
    for k, v in (("From Min", a), ("From Max", b), ("To Min", lo), ("To Max", hi)): g.put(n.inputs[k], v)
    return n.outputs["Result"]
def many(g, op, *v):
    r = v[0]
    for x in v[1:]: r = g.m(op, r, x)
    return r
def pic(g, name, u, v, how="Linear", srgb=False, ext="REPEAT"):
    i = bpy.data.images.load(f"{O}/{name}.png", check_existing=True); i.colorspace_settings.name = "sRGB" if srgb else "Non-Color"; t = g.add("ShaderNodeTexImage", image=i, interpolation=how, extension=ext); g.put(t.inputs[0], g.xyz(u, v, 0)); return t.outputs[0]
def depth_at(g, r, width):
    """optical depth of the ring at distance r, seen through a pixel that is `width` wide; and its two shades"""
    k = g.m("MINIMUM", g.m("LOGARITHM", g.m("MAXIMUM", g.m("DIVIDE", width, .0022), 1.), 2.), 8.); c = pic(g, "profile", g.m("DIVIDE", g.m("SUBTRACT", r, RIN), ROUT - RIN), g.m("DIVIDE", g.m("ADD", k, .5), 9.), ext="EXTEND"); a, b, d = g.sep(c); return g.m("MULTIPLY", a, 2.5), b, d
def behind(g, P, c, rad, edge):
    """0 where the ball (centre c, radius rad) hides the sun from P, else 1. All in local axes"""
    q = g.v("SUBTRACT", P, tuple(c)); a = g.v("DOT_PRODUCT", q, tuple(SUN_L)); b = g.m("SQRT", g.m("MAXIMUM", g.m("SUBTRACT", g.v("DOT_PRODUCT", q, q), g.m("MULTIPLY", a, a)), 0.)); return g.m("MAXIMUM", g.m("GREATER_THAN", a, 0.), sm(g, b, rad * (1 - edge), rad * (1 + edge)))
def free(o): o.visible_shadow = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False; return o
def mesh(name, V, F, mat=None, smooth=True):
    V = np.asarray(V, np.float32); F = np.asarray(F, np.int32); k = F.shape[1]; me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, k, dtype=np.int32)); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.full(len(F), smooth))
    if mat: me.materials.append(mat)
    return me
def put(name, data, M4=None):
    o = bpy.data.objects.new(name, data); bpy.context.scene.collection.objects.link(o)
    if M4 is not None: o.matrix_world = M4
    return o
AXES = Matrix([[*r, 0] for r in FRAME.tolist()] + [[0, 0, 0, 1]])                                       # local axes of the ring -> film
GIANT_L = to_local(G_)                                                                                  # the giant's middle in local axes: (-R0, 0, 0)

# ---------------------------------------------------------------- the ring as one thin sheet
def share_gone(px):
    """at which distance (log10) the blocks have shrunk away: the share of their area that the sheet has to take over"""
    d = np.geomspace(DMIN, DMAX, 200); x = np.linspace(-3, 1, 400); s = np.array([(1 - shrink(d / (10 ** a * px)) ** 2).mean() for a in x]); return np.interp([.06, .94], s, x)
def shrink(p): return _s(p, .55, 1.5)                          # p = size of a block in pixels
def sheet(st, px, **kw):
    m, g = material("sheet"); P = g.coord(); x, y, _ = g.sep(P); I = g.add("ShaderNodeNewGeometry").outputs["Incoming"]; dist = g.add("ShaderNodeCameraData").outputs["View Distance"]; ix, iy, iz = (g.v("DOT_PRODUCT", I, tuple(a)) for a in (ER, ET, N_)); M_ = g.m
    mu = M_("MAXIMUM", M_("ABSOLUTE", iz), .0004); rx = M_("ADD", x, R0); y2 = M_("MULTIPLY", y, y); r = M_("SQRT", M_("MULTIPLY_ADD", rx, rx, y2)); dr = M_("DIVIDE", M_("ADD", M_("MULTIPLY", x, M_("ADD", x, 2 * R0)), y2), M_("ADD", r, R0)); s = M_("MULTIPLY", M_("ARCSINE", M_("DIVIDE", y, r)), R0)
    h2 = M_("MAXIMUM", M_("ADD", M_("MULTIPLY", ix, ix), M_("MULTIPLY", iy, iy)), 1e-6); c2 = M_("DIVIDE", M_("POWER", M_("DIVIDE", M_("ADD", M_("MULTIPLY", ix, rx), M_("MULTIPLY", iy, y)), r), 2.), h2); im2 = M_("DIVIDE", 1., M_("MULTIPLY", mu, mu)); w = M_("MULTIPLY", dist, px); one = lambda a: M_("SUBTRACT", 1., a)
    fr = M_("MULTIPLY", w, M_("SQRT", M_("ADD", M_("MULTIPLY", c2, im2), one(c2)))); fs = M_("MULTIPLY", w, M_("SQRT", M_("ADD", M_("MULTIPLY", one(c2), im2), c2)))          # width of a pixel on the ring, across and along the grooves
    sm_ = st.value(g.t, lambda t: .75 * abs(math.log(np.linalg.norm(cam_at(t + .25 / st.fps)) / np.linalg.norm(cam_at(t - .25 / st.fps))))); far_ = lambda f, d: M_("SQRT", M_("MULTIPLY_ADD", f, f, M_("POWER", M_("MULTIPLY", d, sm_), 2.))); fr, fs = far_(fr, dr), far_(fs, s)          # the zoom drags every point away from the ship while the shutter is open: waves shorter than that are left out, or they come back as ripples
    # waves at the gap of the small moon
    a, b = M_("SUBTRACT", dr, GAP[0] - R0), M_("SUBTRACT", s, MOON[1]); k = M_("MULTIPLY", b, M_("SUBTRACT", M_("MULTIPLY", M_("LESS_THAN", a, 0.), 2.), 1.)); wv = many(g, "MULTIPLY", .0026, sm(g, k, 0., .006), M_("EXPONENT", M_("DIVIDE", M_("MAXIMUM", k, 0.), -.11)), M_("SINE", M_("MULTIPLY", k, 2 * math.pi / .021)), M_("EXPONENT", M_("DIVIDE", M_("ABSOLUTE", M_("SUBTRACT", M_("ABSOLUTE", a), GAP[1])), -.006)), sm(g, fs, .003, .010, 1., 0.))
    t0, c1, c3 = depth_at(g, M_("SUBTRACT", r, wv), fr); L = 0.
    for (l, q, k_), (o1, o2) in zip(OCT, SHIFT):
        on = M_("MULTIPLY", sm(g, M_("DIVIDE", l, fr), 1.7, 4.5), sm(g, M_("DIVIDE", l * q, fs), 1.7, 4.5)); z = M_("MULTIPLY", M_("SUBTRACT", pic(g, "noise", M_("MULTIPLY_ADD", dr, 1 / (WAVES * l), o1), M_("MULTIPLY_ADD", s, 1 / (WAVES * l * q), o2)), .5), 7 * k_); L = M_("ADD", L, M_("MULTIPLY", on, M_("SUBTRACT", z, k_ * k_ / 2)))
    hole = sm(g, M_("LOGARITHM", M_("MAXIMUM", M_("SQRT", M_("MULTIPLY_ADD", dr, dr, M_("POWER", M_("DIVIDE", s, HOLE[2]), 2.))), 1e-9), 10.), math.log10(HOLE[0]), math.log10(HOLE[1]), .03, 1.)
    tau = many(g, "MULTIPLY", t0, M_("EXPONENT", L), hole); im = M_("DIVIDE", 1., mu); sun_in = one(M_("EXPONENT", M_("MULTIPLY", tau, M_("MULTIPLY", -1., M_("ADD", im, 1 / MU0))))); full = M_("ADD", one(M_("EXPONENT", M_("MULTIPLY", tau, M_("MULTIPLY", im, -1.)))), 1e-6)
    B = many(g, "MULTIPLY", M_("DIVIDE", MU0, M_("ADD", mu, MU0)), M_("DIVIDE", sun_in, full), behind(g, P, GIANT_L, 1., .008), behind(g, P, (math.sqrt(MOON[0] ** 2 - MOON[1] ** 2) - R0, MOON[1], 0), MOON[2], .15)); B = M_("ADD", M_("MULTIPLY", B, M_("EXPONENT", many(g, "ADD", M_("MULTIPLY", L, .45), M_("MULTIPLY", M_("SUBTRACT", c1, .5), 1.5), M_("MULTIPLY", M_("SUBTRACT", c3, .5), 1.7)))), .006)
    ca = M_("MINIMUM", M_("MAXIMUM", g.v("DOT_PRODUCT", I, tuple(S_)), -.9999), .9999); B = M_("MULTIPLY", B, M_("POWER", M_("DIVIDE", M_("ADD", M_("SQRT", one(M_("MULTIPLY", ca, ca))), M_("MULTIPLY", M_("SUBTRACT", math.pi, M_("ARCCOSINE", ca)), ca)), math.pi), .86))          # blocks show their dark sides the more, the further the sun stands from behind the lens: the law of a ball, measured on the blocks
    # seen from out here a splinter of lit ring would stick out behind the night side: the shadow is widened on that side until the giant hides it
    sh = SUN_L[:2] / np.linalg.norm(SUN_L[:2]); q = g.v("SUBTRACT", P, tuple(GIANT_L)); away, side = g.v("DOT_PRODUCT", q, (-sh[0], -sh[1], 0)), g.v("DOT_PRODUCT", q, (-sh[1], sh[0], 0)); edge = M_("MULTIPLY_ADD", M_("MAXIMUM", M_("SUBTRACT", r, 1.78), 0.), 1.25, 1.); B = M_("MULTIPLY", B, one(many(g, "MULTIPLY", M_("GREATER_THAN", away, 0.), M_("GREATER_THAN", side, 0.), sm(g, M_("SUBTRACT", side, edge), -.03, .03, 1., 0.))))
    # what is still there as blocks is left out here
    rho = g.v("LENGTH", P); lo, hi = share_gone(px); ld = M_("LOGARITHM", dist, 10.); there = many(g, "MULTIPLY", sm(g, rho, *RHO, 1., 0.), sm(g, ld, float(lo), float(hi), 1., 0.), 1 - FINE); near = sm(g, ld, math.log10(2500 * M), math.log10(13000 * M)); al = one(M_("EXPONENT", many(g, "MULTIPLY", tau, one(there), near, im, -1.)))
    far = sm(g, M_("LOGARITHM", M_("MAXIMUM", rho, 1e-6), 10.), -1.6, -.3); col = g.mix(sm(g, c1, .30, .70), (.80, .66, .50), (.98, .90, .77)); col = g.mix(sm(g, c3, .45, .85, 0., .6), col, (.72, .73, .76)); col = g.mix(far, (.86, .87, .88), col)
    e = g.shader("ShaderNodeEmission", Color=g.mix(1., col, SUNC, "MULTIPLY"), Strength=many(g, "MULTIPLY", B, al, SUN / math.pi * ICE * K_RING)); hides = al if st.t1 < 33 else M_("ADD", al, M_("MULTIPLY", M_("SUBTRACT", M_("MINIMUM", M_("MAXIMUM", M_("MULTIPLY_ADD", al, 1.6, -.12), 0.), 1.), al), st.value(g.t, lambda t: float(_s(t, 33., 33.6))))); T = one(hides)          # the ice lies in clumps: dense ringlets hide the globe completely, thin ones let it through sharply. The ring's own light stays as it was
    mx = g.add("ShaderNodeAddShader"); g.l.new(g.shader("ShaderNodeBsdfTransparent", Color=g.xyz(T, T, T)), mx.inputs[0]); g.l.new(e, mx.inputs[1]); g.out(mx.outputs[0]); m.cycles.emission_sampling = "NONE"
    n = 2048; f = np.arange(n) * 2 * np.pi / n; c, s_ = np.cos(f), np.sin(f); ring = [np.stack([q * c - R0, q * s_, 0 * c], 1) for q in (1.2, 1.75, R0, 2.36)]; i = np.arange(n); j = (i + 1) % n; return free(put("sheet", mesh("sheet", np.concatenate(ring), np.concatenate([np.stack([a * n + i, (a + 1) * n + i, (a + 1) * n + j, a * n + j], 1) for a in range(3)]), m), AXES))

def ball_(n):
    k = n // 2; th = np.linspace(0, np.pi, k + 1)[:, None]; ph = np.linspace(0, 2 * np.pi, n, endpoint=False)[None]; V = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th) * np.ones_like(ph)], -1).reshape(-1, 3); i = np.arange(k)[:, None] * n; j = np.arange(n)[None]; j2 = (j + 1) % n; return V, np.stack([i + j, i + n + j, i + n + j2, i + j2], -1).reshape(-1, 4)
# ---------------------------------------------------------------- the giant
def giant_at(st, px, maps=None):
    """the same planet with the same light as everywhere in the film: giant_look/look.py. Seen from here it lies as in the soap film (still 2)"""
    sys.path.append(ROOT); from giant_look import look as light
    c = cam_at(34.2) - G_; ax = c - c.dot(N_) * N_; ax /= np.linalg.norm(ax); ay = np.cross(N_, ax); place = Matrix([[*r, t] for r, t in zip(np.stack([ax, ay, N_], 1).tolist(), G_.tolist())] + [[0, 0, 0, 1]])
    q = light.Giant(place, S_, px=px, st=st, turn=lambda t: (TURN - .085 * (t - 34.2)) / (2 * math.pi), maps=getattr(light, maps.upper()) if maps else None); q.globe(seg=1024); q.air()
    for o in q.objects.values(): free(o)
def vanish(st):
    """at the end planet and ring are one last grain: it goes out softly"""
    for m in bpy.data.materials:
        o = next((n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.inputs[0].links), None) if m.users and m.node_tree else None
        if o: g = G(m); l = o.inputs[0].links[0].from_socket; x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], st.value(g.t, lambda t: 1 - float(_s(t, *GONE)))); g.l.new(g.shader("ShaderNodeBsdfTransparent"), x.inputs[1]); g.l.new(l, x.inputs[2]); g.l.new(x.outputs[0], o.inputs[0])

# ---------------------------------------------------------------- blocks of ice
def ice(name, how="GEOMETRY"):
    """dirty ice: clean and blue-grey where it broke, dust in every hollow, stains, fine frost that glitters in the sun. how = where tone and shade come from: the mesh, the object or the copy"""
    m, g = material(name); M_ = g.m; at = g.add("ShaderNodeAttribute"); at.attribute_name = "tone"; at.attribute_type = how; tone = at.outputs["Fac"]; sh = g.add("ShaderNodeAttribute"); sh.attribute_name = "shade"; sh.attribute_type = at.attribute_type; shade = sh.outputs["Fac"]; cav = g.attr("cav"); p = g.v("ADD", g.coord(), g.v("SCALE", (31., 17., 23.), scale=tone))
    a, _ = g.noise(p, 2.6, 7, .60); b, _ = g.noise(p, 11., 6, .62); c, _ = g.noise(p, 60., 4, .6)
    base = g.ramp(tone, [(0., (.15, .148, .145)), (.30, (.34, .345, .35)), (.70, (.50, .525, .55)), (1., (.66, .70, .735))]); dust = g.ramp(M_("ADD", M_("MULTIPLY", a, .8), M_("MULTIPLY", M_("SUBTRACT", .5, cav), .55)), [(.36, 0.), (.60, .9)]); base = g.mix(dust, base, (.27, .235, .195)); clean = g.ramp(M_("ADD", M_("MULTIPLY", b, .6), M_("MULTIPLY", M_("SUBTRACT", cav, .5), .9)), [(.42, 0.), (.66, .75)]); base = g.mix(clean, base, (.76, .81, .86)); base = g.mix(M_("MULTIPLY", sm(g, cav, .30, .05), .75), base, (.06, .058, .06))
    bump = g.add("ShaderNodeBump"); bump.inputs["Strength"].default_value = .5; bump.inputs["Distance"].default_value = .02; g.put(bump.inputs["Height"], M_("ADD", M_("MULTIPLY", b, .6), M_("MULTIPLY", c, .35)))
    s = g.add("ShaderNodeBsdfPrincipled"); g.put(s.inputs["Base Color"], creamy(g, base, shade)); g.put(s.inputs["Roughness"], M_("SUBTRACT", .62, M_("MULTIPLY", clean, .22))); s.inputs["Specular IOR Level"].default_value = .4; g.l.new(bump.outputs[0], s.inputs["Normal"]); g.out(s.outputs[0]); return m
def ice_far(name):
    m, g = material(name); c = g.ramp(g.attr("tone"), [(0., (.15, .145, .14)), (.30, (.31, .305, .30)), (.70, (.47, .48, .49)), (1., (.62, .65, .68))]); g.out(g.shader("ShaderNodeBsdfDiffuse", Color=creamy(g, c, g.attr("shade")))); return m
def creamy(g, c, shade=None):
    """close to the ship the ice is blue-grey, further out it takes on the cream of the whole ring, as the sheet does"""
    rho = g.v("LENGTH", g.add("ShaderNodeNewGeometry").outputs["Position"]); c = g.mix(sm(g, g.m("LOGARITHM", g.m("MAXIMUM", rho, 1e-6), 10.), -1.9, -.5), c, g.mix(1., c, (1.08, .985, .83), "MULTIPLY")); return c if shade is None else g.v("MINIMUM", g.v("SCALE", c, scale=shade), (.90, .90, .90))          # shade: light and dark grooves, as in the plain
BIG = 4.                                                       # blocks larger than so many pixels are real rocks, smaller ones balls (every block changes at its own moment, 3 to 5)
class Ice:
    """all blocks. What lies outside the picture is left out. The largest ones are objects of their own and tumble; before a block is smaller than a pixel it shrinks away and the sheet takes over"""
    def __init__(s, st, px):
        b = np.load(f"{O}/blocks.npz"); r = np.linalg.norm(b["P"], axis=1); ok = ~s.early(b["P"], b["d"], r); s.P, s.d, s.q, s.tone, s.shape, s.shade = (b[k][ok] for k in ("P", "d", "q", "tone", "shape", "shade")); g = np.random.default_rng(21); n = len(ok); ax = g.standard_normal((n, 3)); ax /= np.linalg.norm(ax, axis=1)[:, None]; s.ax, s.turn, s.ph = (v[ok].astype(np.float32) for v in (ax, np.radians(g.uniform(9, 26, n)) * np.minimum(1.6, (20 * M / b["d"]) ** .5) * g.choice([-1, 1], n), g.uniform(0, 6.28, n)))          # every block tumbles by one law of time, so it does not matter where a piece of film begins
        s.st, s.px = st, px; s.Pf = to_film(s.P).astype(np.float32); s.far = np.linalg.norm(s.P, axis=1); s.o = {}; big = s.d / np.maximum(.36 * s.far, 45 * M) / px; s.jit = (np.random.default_rng(4).random(len(s.d)) * .5 + .75).astype(np.float32); s.balls = ice_far("ice_far"); s.back = (_s(s.Pf[:, 1] / np.maximum(s.far, 1e-9), .0, .25) * _s(s.far, 250 * M, 700 * M)).astype(np.float32); s.unit = st.size[0] / 960
        r = np.load(f"{O}/rocks.npz"); s.m, s.mi = ice("ice", "OBJECT"), ice("ice_copies", "INSTANCER"); s.col = bpy.data.collections.new("rocks"); s.rocks = {}
        for k in range(12):
            for mat, name in ((s.m, "hero"), (s.mi, "rock")):
                me = mesh(f"{name}{k:02d}", r["V"][k], r["F"], mat); me.attributes.new("cav", "FLOAT", "POINT").data.foreach_set("value", r["cav"][k])
                if name == "hero": s.rocks[k] = me
                else: s.col.objects.link(bpy.data.objects.new(f"rock{k:02d}", me))
        s.tree = s.nodes(); s.big = np.flatnonzero(big > 60 * max(1., st.size[0] / 960 * .7)); s.hero = np.zeros(len(s.d), bool); D0 = np.linalg.norm(s.Pf[s.big] - cam_at(st.t0).astype(np.float32), axis=1); use = s.big[(s.d[s.big] / np.maximum(D0, 40 * M) / px > 14) | (s.far[s.big] > st.dist(st.t0))]; use = use[s.back[use] < .1]; s.hero[use] = True
        for i in use:
            o = put(f"ice{i}", s.rocks[int(s.shape[i]) % 12]); o.location = s.Pf[i].tolist(); o.scale = (float(s.d[i]),) * 3; o["tone"], o["shade"] = float(s.tone[i]), float(s.shade[i]); o.rotation_mode = "AXIS_ANGLE"
            for t in (st.t0 - .1, st.t1 + .1): o.rotation_axis_angle = (float(s.ph[i] + s.turn[i] * t), *s.ax[i].tolist()); o.keyframe_insert("rotation_axis_angle", frame=t * st.fps)
            for c in o.animation_data.action.layers[0].strips[0].channelbag(o.animation_data.action_slot).fcurves:
                for q in c.keyframe_points: q.interpolation = "LINEAR"
        print("blocks", len(s.d), "of them tumbling", len(use), flush=True)
    def early(s, P, d, r):
        """blocks that would be seen as single blocks before 30 s: until then there is only the thin line"""
        i = np.flatnonzero(r < 1500 * M); F, d = to_film(P[i]), d[i]; bad = np.zeros(len(i), bool)
        for t in np.arange(27.6, 29.99, .1): v = (F - cam_at(t)) @ np.array(stage.camera_matrix("ring", t).to_3x3()); z = np.maximum(-v[:, 2], 1e-9); L = path.lens(t) / 36; bad |= (v[:, 2] < 0) & (np.abs(v[:, 0]) * L < .5 * z + d) & (np.abs(v[:, 1]) * L < .29 * z + d) & (r[i] > np.linalg.norm(cam_at(t)) * .5) & (d * L / z > 3.5 / 960) & (F[:, 1] > 0)
        r = np.zeros(len(P), bool); r[i[bad]] = True; print("left out before 30 s:", bad.sum()); return r
    def turned(s, i, t):
        """how the blocks i are turned at time t, in the ring's own axes (w x y z)"""
        a = (s.ph[i] + s.turn[i] * t)[:, None] / 2; w, v = np.cos(a), s.ax[i] * np.sin(a); q = AXES.to_quaternion().conjugated(); w1, v1 = q.w, np.array([q.x, q.y, q.z], np.float32); return np.concatenate([w1 * w - (v @ v1)[:, None], w1 * v + w * v1 + np.cross(np.broadcast_to(v1, v.shape), v)], 1).astype(np.float32)
    def nodes(s):
        t = bpy.data.node_groups.new("strew", "GeometryNodeTree"); t.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); t.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); n, l = t.nodes, t.links; a, z, c, i = n.new("NodeGroupInput"), n.new("NodeGroupOutput"), n.new("GeometryNodeCollectionInfo"), n.new("GeometryNodeInstanceOnPoints"); c.inputs["Collection"].default_value = s.col; c.inputs["Separate Children"].default_value = c.inputs["Reset Children"].default_value = i.inputs["Pick Instance"].default_value = True; l.new(a.outputs[0], i.inputs["Points"]); l.new(c.outputs[0], i.inputs["Instance"]); l.new(i.outputs[0], z.inputs[0])
        for nm, ty, so in (("shape", "INT", "Instance Index"), ("rot", "QUATERNION", "Rotation"), ("scl", "FLOAT", "Scale")): x = n.new("GeometryNodeInputNamedAttribute"); x.data_type = ty; x.inputs["Name"].default_value = nm; l.new(next(o for o in x.outputs if o.enabled and o.name == "Attribute"), i.inputs[so])
        return t
    def draw(s, t):
        c = cam_at(t).astype(np.float32); Mx = np.array(stage.camera_matrix("ring", t).to_3x3(), np.float32); v = (s.Pf - c) @ Mx; z = -v[:, 2]; r = np.linalg.norm(v, axis=1); p = s.d / (np.maximum(r, 1e-9) * s.px); cap = s.unit * (1.8 + 2.4 * float(_s(t, 30., 31.6))); q = np.where(p > cap, 1 / (1 + s.back * (p / cap - 1)), 1).astype(np.float32); p = p * q; d = s.d * q; P = s.P * np.stack([np.ones_like(q), np.ones_like(q), q * q], 1); k = shrink(p);          # q: behind the ship no block is larger than a few pixels, so the far ring is a thin line at first
        L = path.lens(t) / 36; pad = 260 * M + s.d; see = ~s.hero & (k > 0) & (z > -pad) & (np.abs(v[:, 0]) * L < .52 * np.maximum(z, 0) + pad) & (np.abs(v[:, 1]) * L < .30 * np.maximum(z, 0) + pad); rock = p > BIG * s.jit
        i = np.flatnonzero(see & rock); me = None
        if len(i):
            me = bpy.data.meshes.new("strewn"); me.vertices.add(len(i)); me.vertices.foreach_set("co", P[i].ravel()); at = me.attributes
            for nm, ty, val in (("shape", "INT", s.shape[i].astype(np.int32)), ("rot", "QUATERNION", s.turned(i, t)), ("scl", "FLOAT", d[i]), ("tone", "FLOAT", s.tone[i]), ("shade", "FLOAT", s.shade[i]), ("id", "INT", i.astype(np.int32))): at.new(nm, ty, "POINT").data.foreach_set("value", np.ascontiguousarray(val).ravel())
        o = s.swap("strewn", me); o and o.modifiers.new("strew", "NODES").__setattr__("node_group", s.tree)
        j = np.flatnonzero(see & ~rock); pc = None
        if len(j): pc = bpy.data.pointclouds.new("balls"); pc.resize(len(j)); pc.attributes["position"].data.foreach_set("vector", P[j].ravel()); (pc.attributes.get("radius") or pc.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", (d[j] * k[j] * .40).astype(np.float32)); pc.attributes.new("tone", "FLOAT", "POINT").data.foreach_set("value", s.tone[j]); pc.attributes.new("shade", "FLOAT", "POINT").data.foreach_set("value", s.shade[j]); pc.materials.append(s.balls)
        s.swap("balls", pc); return len(i), len(j)
    def swap(s, name, data):
        o = s.o.pop(name, None)
        if o: old = o.data; bpy.data.objects.remove(o); (bpy.data.meshes if isinstance(old, bpy.types.Mesh) else bpy.data.pointclouds).remove(old)
        if data: s.o[name] = put(name, data, AXES); return s.o[name]

def lamps(st):
    for n, d, e, c, a in (("sun", S_, SUN, SUNC, .12), ("giant_light", G_ / np.linalg.norm(G_), .42, (1., .90, .74), 58.)):
        l = bpy.data.lights.new(n, "SUN"); l.energy = e; l.color = c; l.angle = math.radians(a); o = put(n, l); o.rotation_euler = (-Vector(d)).to_track_quat("-Z", "Y").to_euler()
def moon():
    """the small moon in its gap: a worn lump, longer than wide"""
    r = np.load(f"{O}/rocks.npz"); me = mesh("moon", r["V"][4] * np.array([.86, 1.25, .80], np.float32) * 2 * MOON[2], r["F"], ice("moon")); me.attributes.new("cav", "FLOAT", "POINT").data.foreach_set("value", r["cav"][4]); me.attributes.new("tone", "FLOAT", "POINT").data.foreach_set("value", np.full(len(r["V"][4]), .62, np.float32)); me.attributes.new("shade", "FLOAT", "POINT").data.foreach_set("value", np.ones(len(r["V"][4]), np.float32)); x = math.sqrt(MOON[0] ** 2 - MOON[1] ** 2) - R0; o = put("moon", me, AXES @ Matrix.Translation((x, MOON[1], 0))); return o
def spark(st, px):
    """the ship, once it is only a few pixels wide: one bright grain that grows fainter and is gone at 35.8 s"""
    m, g = material("spark"); v = st.value(g.t, lambda t: 4.5 * float(_s(t, 33.5, 33.9)) * (1 - float(_s(t, 34.6, 35.8))) * SUN / math.pi * .235); g.out(g.shader("ShaderNodeEmission", Color=(1., .96, .90), Strength=v)); m.cycles.emission_sampling = "NONE"; V, F = ball_(24); o = free(put("spark", mesh("spark", V, F, m))); st.key(o, "scale", lambda t: (max(.62 * st.dist(t) * px * min(1.6, max(1., (3.4 / st.dist(t)) ** .5)), 1e-9),) * 3)

def build(st, only="", mem="", maps=None, **kw):
    global ICE_
    if mem: import watch; watch.start()
    px = 36 / path.lens(33.) / st.size[0]; lamps(st); ICE_ = None
    if only in ("", "sheet"): sheet(st, px)
    if only in ("", "giant") and st.t1 > 33.2: giant_at(st, px, maps)
    if only in ("", "blocks") and st.t0 < 33.4: ICE_ = Ice(st, px)
    if only == "" and st.t0 < 35: moon()          # from the start: it sits on the thin line right behind the ship
    if only == "" and st.t1 > 33.5: spark(st, px)
    if st.t1 > GONE[0]: vanish(st)
def update(st, f):
    if ICE_: n = ICE_.draw(f / st.fps); print("rocks and balls in the picture:", *n, flush=True)
