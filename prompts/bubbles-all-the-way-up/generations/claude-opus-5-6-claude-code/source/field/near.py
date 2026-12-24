"""the field seen from near, 12.0 to 14.6 s: stalks of real wax as meshes (light goes into them), glassy heads, the dark water they stand in, dust of still smaller molecules.
Everything hangs on the object "roots": one point for every stalk, moved by lean(). The first point is ours.
  chain()   the beads of every stalk: height, size, sideways offset, all a little different, always the same for the same stalk
  body()    skin round the beads, in four levels of detail
  lean()    geometry nodes: every stalk bends as a whole, its cross-sections turn with it, so round things stay round"""
from world import *
import numpy as np, path, stage
S = stage.smooth
PITCH, THICK = 2.85, 1.85
BEADS = np.array([2, 1, 0, -1, -2, -3])                                       # our atom is number 0, the head comes below number -3
HEAD, HEAD_R = -3 * PITCH - 3.15, 2.22
WATER = HEAD - .55                                                            # the heads stand half out of it
LOW, TOP = HEAD - HEAD_R, 2 * PITCH + THICK
LEVELS = [(44, 80, 13, 12), (27, 44, 8, 7), (17, 27, 6, 5), (0, 17, 4, 4)]      # from how many points round it on (corners()): points round a bead, rings per bead, rings per end

def rnd(q, k): return np.abs(np.sin(q @ np.array([12.9898 + 3.1 * k, 78.233 - 1.7 * k]) + k) * 43758.5453) % 1
def waves(p, seed, f, n=12):
    """smooth random hills, about -1 to 1"""
    g = np.random.default_rng(seed); k = g.normal(size=(n, 3)); k *= f * g.uniform(.6, 1.5, (n, 1)) / np.linalg.norm(k, axis=1, keepdims=True); return np.sin(p @ k.T.astype(np.float32) + g.uniform(0, 6.283, n).astype(np.float32)).sum(-1) / math.sqrt(n / 2)
def chain(q):
    """-> z, r, x, y of the beads (stalks, 7), the last one is the head"""
    N = len(q); n = len(BEADS) + 1; H = np.stack([rnd(q, k) for k in range(4 * n + 4)], 1) * 2 - 1; own = np.hypot(*q.T) < 1e-6; a = H[:, -1:] * np.pi; j = np.r_[BEADS, -4]
    z = np.r_[BEADS * PITCH, HEAD] + H[:, :n] * .17 + H[:, -2:-1] * .75; r = np.r_[np.full(n - 1, .945 * THICK), HEAD_R] * (1 + .14 * H[:, n:2 * n]); side = .30 * np.where(j % 2, 1., -1.); x, y = side * np.cos(a) + .24 * H[:, 2 * n:3 * n], side * np.sin(a) + .24 * H[:, 3 * n:4 * n]
    z[:, -1] = HEAD + H[:, n - 1] * .25; r[own, 2] = THICK; z[own] -= z[own, 2:3]; x[own] -= x[own, 2:3]; y[own] -= y[own, 2:3]; z[own, -1] = HEAD; return z, r, x, y

def profile(Z, R, X, Y, z):
    """z (stalks, n) -> radius of the stalk and x, y of its axis there"""
    d = z[:, :, None] - Z[:, None]; p = 5.; r = (np.clip(R[:, None] ** 2 - d ** 2, 0, None) ** (p / 2)).sum(2) ** (1 / p); w = np.exp(-(d / 1.15) ** 2) + 1e-9; w /= w.sum(2, keepdims=True); return r, (w * X[:, None]).sum(2), (w * Y[:, None]).sum(2)
def tone(q): return rnd(q, 50)
def body(q, ids, ntheta, nb, nc):
    """-> points, axis, rest, stalk number, quads, triangles"""
    Z, R, X, Y = chain(q); N = len(q); f = np.arange(nb) / nb; cap = np.sin(np.linspace(np.pi / 2, 0, nc, endpoint=False)); z = [Z[:, :1] + R[:, :1] * cap]
    for i in range(Z.shape[1] - 1): z.append(Z[:, i:i + 1] * (1 - f) + Z[:, i + 1:i + 2] * f)
    z.append(Z[:, -1:]); z.append(Z[:, -1:] - R[:, -1:] * cap[::-1]); z = np.concatenate(z, 1); nz = z.shape[1]; r, x, y = profile(Z, R, X, Y, z); r[:, 0] = r[:, -1] = 0.; A = np.stack([x, y, z], -1).astype(np.float32)
    a = np.linspace(0, 2 * np.pi, ntheta, endpoint=False); o = np.stack([np.cos(a), np.sin(a), 0 * a], -1).astype(np.float32); u = r[:, :, None, None].astype(np.float32) * o; P = A[:, :, None] + u; rest = P + np.stack([rnd(q, 60) * 90, rnd(q, 61) * 90, rnd(q, 62) * 90], -1)[:, None, None].astype(np.float32)
    k = 1 + .030 * waves(rest, 5, .8) + (.013 * waves(rest, 6, 2.3) if nb > 5 else 0) + (.004 * waves(rest, 7, 6.) if nb > 10 else 0); P = A[:, :, None] + u * k[..., None]; axis = np.broadcast_to(A[:, :, None], P.shape)
    i, j = np.arange(1, nz - 2)[:, None] * ntheta, np.arange(ntheta)[None]; h = (j + 1) % ntheta; Q = np.stack([i + j, i + ntheta + j, i + ntheta + h, i + h], -1).reshape(-1, 4); j = j[0]; h = h[0]; t = (nz - 1) * ntheta
    T = np.concatenate([np.stack([0 * j, ntheta + j, ntheta + h], -1), np.stack([t + 0 * j, t - ntheta + h, t - ntheta + j], -1)]); step = (np.arange(N) * nz * ntheta)[:, None, None]
    return (P + np.c_[q, 0 * q[:, 0]][:, None, None]).reshape(-1, 3).astype(np.float32), axis.reshape(-1, 3), rest.reshape(-1, 3), np.repeat(ids, nz * ntheta), (Q[None] + step).reshape(-1, 4), (T[None] + step).reshape(-1, 3)

def beads(q, n, link, e, T, m):
    """the same stalks as balls, when a bead is narrower than 40 of 2560 pixels: the n top beads and a smaller ball in every neck. Same places, same movement as the meshes"""
    Z, R, X, Y = chain(q); C = [(X[:, i], Y[:, i], Z[:, i], R[:, i]) for i in range(n)]
    for i in range(n - 1): z = (Z[:, i:i + 1] + Z[:, i + 1:i + 2]) / 2; r, x, y = profile(Z, R, X, Y, z); C.append((x[:, 0], y[:, 0], z[:, 0], r[:, 0]))
    C = np.array(C).transpose(2, 0, 1); N, k = C.shape[:2]; c = bpy.data.pointclouds.new("beads"); c.resize(N * k); attr(c, "position", "FLOAT_VECTOR", "POINT", C[:, :, :3] + np.c_[q, 0 * q[:, 0]][:, None]); attr(c, "radius", "FLOAT", "POINT", C[:, :, 3]); attr(c, "axis", "FLOAT_VECTOR", "POINT", C[:, :, :3]); attr(c, "stalk", "INT", "POINT", np.repeat(np.arange(N), k)); attr(c, "rnd", "FLOAT", "POINT", np.repeat(tone(q), k)); c.materials.append(m); return moved(link(bpy.data.objects.new("beads", c), e), T)
def standing(name, q, o, link):
    """one point for every stalk, with the place it has been pushed to by the opening"""
    me = bpy.data.meshes.new(name); me.from_pydata(np.c_[q, 0 * q[:, 0]].tolist(), [], []); attr(me, "opened", "FLOAT_VECTOR", "POINT", np.c_[o, 0 * o[:, 0]]); r = link(bpy.data.objects.new(name, me)); r.hide_render = True; return r

def attr(d, name, ty, dom, v):
    v = np.asarray(v, np.int32 if ty == "INT" else np.float32); a = d.attributes.get(name) or d.attributes.new(name, ty, dom); a.data.foreach_set("vector" if ty == "FLOAT_VECTOR" else "value", v.ravel())
def mesh(name, parts, tone_):
    n = np.cumsum([0] + [len(p[0]) for p in parts]); P, A, C, I = (np.concatenate([p[k] for p in parts]) for k in range(4)); Q, T = (np.concatenate([p[k] + b for p, b in zip(parts, n)]) for k in (4, 5)); me = bpy.data.meshes.new(name); me.vertices.add(len(P)); me.vertices.foreach_set("co", P.ravel())
    L = np.r_[Q.ravel(), T.ravel()].astype(np.int32); me.loops.add(len(L)); me.loops.foreach_set("vertex_index", L); me.polygons.add(len(Q) + len(T)); me.polygons.foreach_set("loop_start", np.r_[np.arange(len(Q)) * 4, len(Q) * 4 + np.arange(len(T)) * 3].astype(np.int32)); me.update(calc_edges=True); me.shade_smooth()
    attr(me, "axis", "FLOAT_VECTOR", "POINT", A); attr(me, "rest", "FLOAT_VECTOR", "POINT", C); attr(me, "stalk", "INT", "POINT", I); attr(me, "rnd", "FLOAT", "POINT", tone_[I]); return me
def corners(q, t0, t1, turned):
    """how many points round a bead of every stalk needs, so that its outline is nowhere more than half a pixel (of 2560) beside the round one, or 3 % of what the lens blurs it (its root is up to 9 units from the bead itself). -> that, and how many pixels a bead is wide, both at their largest"""
    n, w = np.zeros(len(q)), np.zeros(len(q))
    for t in np.linspace(t0, t1, 7):
        M = np.array(stage.camera_matrix("field", t).inverted() @ turned(t).to_matrix().to_4x4()); z = -(np.c_[q, 0 * q[:, 0]] @ M[2, :3] + M[2, 3]); D = path.distance("field", t); near_ = np.maximum(z, .3 * D); px = np.where(z > -4, 2 * THICK * path.lens(t) / 36 * 2560 / near_, 0); blur = path.aperture(t) * np.maximum(np.abs(near_ - D) - 9., 0) / near_ * 2560
        half = 18 / path.lens(t); there = np.zeros(len(q), bool)          # stalks beside the picture only throw light and shadow
        for h in (TOP, 0., LOW): p = np.c_[q, np.full(len(q), h)] @ M[:3, :3].T + M[:3, 3]; d = np.maximum(-p[:, 2], 0); there |= (-p[:, 2] > -4) & (np.abs(p[:, 0]) < 1.1 * half * d + 7) & (np.abs(p[:, 1]) < 1.1 * half * 9 / 16 * d + 7)
        px = px * there; n = np.maximum(n, math.pi * np.sqrt(px / 4 / np.maximum(.5, .03 * blur))); w = np.maximum(w, np.where(blur < .25 * px, px, 0))
    return n, w

# ---------------------------------------------------------------- how it moves
def lean(sway, n4, step, roots):
    """geometry nodes for everything that belongs to a stalk (attributes stalk = its number, axis = the point of its axis it hangs on)"""
    T = bpy.data.node_groups.new("lean " + roots.name, "GeometryNodeTree"); [T.interface.new_socket("Geometry", in_out=d, socket_type="NodeSocketGeometry") for d in ("INPUT", "OUTPUT")]; g = G(T); i, o = g.add("NodeGroupInput"), g.add("NodeGroupOutput")
    named = lambda n, ty: (lambda x: (x.inputs["Name"].__setattr__("default_value", n), x.outputs["Attribute"])[1])(g.add("GeometryNodeInputNamedAttribute", data_type=ty)); t = g.add("GeometryNodeInputSceneTime").outputs["Seconds"]; P = g.add("GeometryNodeInputPosition").outputs[0]
    ob = g.add("GeometryNodeObjectInfo"); ob.inputs["Object"].default_value = roots; src = ob.outputs["Geometry"]; num = named("stalk", "INT")
    def of(v, ty="FLOAT_VECTOR", at=None):
        x = g.add("GeometryNodeSampleIndex", data_type=ty, domain="POINT"); g.l.new(src, x.inputs["Geometry"]); g.put(x.inputs["Value"], v)
        if at is None: g.l.new(num, x.inputs["Index"])
        return x.outputs[0]
    root, op, push = P, named("opened", "FLOAT_VECTOR"), sway(g, P, t); k = step(g, t, 13.3, 14.5, 1., 0., "SMOOTHERSTEP"); up, _ = n4(g, g.v("SCALE", g.v("MULTIPLY", P, (1, 1, 0)), scale=.33), g.m("MULTIPLY_ADD", t, 2.1, 9.)); foot = g.v("ADD", root, g.v("ADD", g.v("SCALE", g.v("SUBTRACT", op, root), scale=k), g.xyz(0, 0, g.m("MULTIPLY", g.m("SUBTRACT", up, .5), 3.4))))
    L = TOP - LOW; u = lambda z: g.m("MAXIMUM", g.m("DIVIDE", g.m("SUBTRACT", z, LOW + 2.), L - 2.), 1e-4)
    def axis(s, f, r, c):
        """where the point c of the axis goes, and the direction of the axis there"""
        z = g.sep(c)[2]; b = g.m("POWER", u(z), 1.7); db = g.m("MULTIPLY", g.m("POWER", u(z), .7), 1.7 / (L - 2.)); drop = g.m("MULTIPLY", g.m("MULTIPLY", g.v("DOT_PRODUCT", s, s), -.5 / L), g.m("MULTIPLY", b, b)); calm = g.m("MULTIPLY", b, 1.)
        _, w = n4(g, g.v("ADD", g.v("SCALE", r, scale=.9), g.xyz(0, 0, g.m("MULTIPLY", z, .30))), g.m("MULTIPLY", t, 2.4), 1., 1.); w = g.v("SCALE", g.v("SUBTRACT", w, (.5, .5, .5)), scale=g.m("MULTIPLY", step(g, z, WATER, WATER + 6.), .9))
        return g.v("ADD", g.v("ADD", f, c), g.v("ADD", g.v("ADD", g.v("SCALE", s, scale=b), g.xyz(0, 0, drop)), w)), g.v("NORMALIZE", g.v("ADD", g.v("SCALE", s, scale=db), (0, 0, 1)))
    c = named("axis", "FLOAT_VECTOR"); s, f, r = of(push), of(foot), of(root); at, d = axis(s, f, r, c); own, _ = axis(of(push, at=0), of(foot, at=0), (0, 0, 0), g.xyz(0, 0, 0)); off = g.v("SUBTRACT", g.v("SUBTRACT", P, r), c)
    dx, dy, dz = g.sep(d); a = g.xyz(g.m("MULTIPLY", dy, -1.), dx, 0.); q = g.v("CROSS_PRODUCT", a, off); q2 = g.v("CROSS_PRODUCT", a, q); off = g.v("ADD", off, g.v("ADD", q, g.v("SCALE", q2, scale=g.m("DIVIDE", 1., g.m("ADD", dz, 1.)))))
    x = g.add("GeometryNodeSetPosition"); g.l.new(i.outputs[0], x.inputs["Geometry"]); g.put(x.inputs["Position"], g.v("SUBTRACT", g.v("ADD", at, off), own)); y = g.add("GeometryNodeStoreNamedAttribute", data_type="FLOAT_VECTOR", domain="POINT"); g.l.new(x.outputs[0], y.inputs["Geometry"]); y.inputs["Name"].default_value = "push"; g.put(y.inputs["Value"], s); g.l.new(y.outputs[0], o.inputs[0]); return T
def moved(o, T): o.modifiers.new(T.name, "NODES").node_group = T; return o

# ---------------------------------------------------------------- what it is made of
FAR = lambda t: S(t, 13.5, 14.0)                                              # real wax -> wax as one sees it from far (no light deep inside any more: it costs most and turns blue and brown into pink and green)
DIM, GLOW = (13.45, 14.35), (.098, .065, .036)                                # light that comes out of the wax again, as a share of its colour; it dies away between these seconds
def matt(g, st, catch, gain):
    """wax from far: matt, a soft shine that dies as the clouds of the planet come. One and the same for meshes and balls. gain(channel, t)"""
    geo = g.add("ShaderNodeNewGeometry"); N = geo.outputs["Normal"]; z = g.sep(g.attr("axis", "Vector"))[2]
    dark = g.add("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); [g.put(dark.inputs[i], v) for i, v in enumerate((z, LOW - 3., TOP, .2, 1.))]
    col = g.v("SCALE", catch(g, g.attr("push", "Vector"), g.mix(g.attr("rnd"), (.85, .65, .41), (.93, .79, .57))), scale=dark.outputs[0]); col = g.v("MULTIPLY", col, g.xyz(*[st.value(g.t, lambda t, i=i: gain(i, t)) for i in range(3)]))
    a = g.shader("ShaderNodeBsdfDiffuse", Color=g.v("SCALE", col, scale=.86), Normal=N)          # nothing that shines through: light goes through balls without meeting their back wall, through meshes it does not, and the change would show
    fr = g.add("ShaderNodeFresnel"); fr.inputs[0].default_value = 1.4; g.put(fr.inputs["Normal"], N); w = g.add("ShaderNodeMixShader"); g.put(w.inputs[0], g.m("MULTIPLY", fr.outputs[0], st.value(g.t, lambda t: .5 * (1 - S(t, 14.4, 15.05))))); g.l.new(a, w.inputs[1]); g.l.new(g.shader("ShaderNodeBsdfGlossy", Color=(1, .97, .92), Roughness=.35, Normal=N), w.inputs[2])
    if st.t0 >= DIM[1]: return w.outputs[0]
    x = g.add("ShaderNodeAddShader"); g.l.new(w.outputs[0], x.inputs[0]); g.l.new(g.shader("ShaderNodeEmission", Color=g.v("MULTIPLY", col, GLOW), Strength=st.value(g.t, lambda t: 1 - S(t, *DIM))), x.inputs[1]); return x.outputs[0]
def far_wax(name, st, catch, gain, through=lambda g, s: s):
    m, g = material(name); g.out(through(g, matt(g, st, catch, gain))); m.cycles.emission_sampling = "NONE"; return m
def wax(name, st, catch, gain, ours=None, words={}):
    """real wax: light goes a few tenths of a bead deep and comes out warmer. The shine is broad and dull, a thin wet film lies on it only here and there. Below the last bead it turns into the glassy, wet head.
    ours = (st, glow(t), tau(t)): our own stalk closes out of haze and is lit by the ember for a moment"""
    m, g = material(name); w = lambda k, d: float(words.get(k, d)); rest = g.attr("rest", "Vector"); ax = g.sep(g.attr("axis", "Vector"))[2]; push = g.attr("push", "Vector"); a, _ = g.noise(rest, .33, 2., .5); b, _ = g.noise(rest, 1.7, 4., .6); c, _ = g.noise(rest, 7.5, 3., .6)
    hue = w("hue", .75); mixed = lambda p, q: tuple(x + (y - x) * hue for x, y in zip(p, q)); base = g.mix(g.m("MULTIPLY_ADD", a, 1.6, -.3, clamp=True), mixed((.86, .74, .55), (.77, .56, .33)), mixed((.93, .87, .74), (.88, .75, .54))); base = g.mix(g.m("MULTIPLY", g.ramp(b, [(.56, 0.), (.72, 1.)], "EASE"), .35), base, mixed((.72, .55, .36), (.60, .38, .20))); col = catch(g, push, base)
    h = g.m("ADD", g.m("MULTIPLY", b, .75), g.m("MULTIPLY", c, .22)); bump = g.add("ShaderNodeBump"); bump.inputs["Strength"].default_value = w("bump", .55); bump.inputs["Distance"].default_value = .11; g.put(bump.inputs["Height"], h); N = bump.outputs[0]; wet = g.ramp(g.m("ADD", g.m("MULTIPLY", a, .55), g.m("MULTIPLY", b, .45)), [(.50, 0.), (.60, 1.)], "EASE")
    p = g.add("ShaderNodeBsdfPrincipled"); p.subsurface_method = "RANDOM_WALK"; q = p.inputs
    for k, v in {"Base Color": col, "Roughness": g.m("MULTIPLY_ADD", b, .25, w("rough", .30)), "IOR": 1.43, "Normal": N, "Subsurface Weight": w("sss", 1.), "Subsurface Radius": (1., .66, .34), "Subsurface Scale": w("deep", .45), "Specular IOR Level": .5, "Coat Weight": g.m("MULTIPLY", wet, w("wet", .55)), "Coat Roughness": .09, "Coat IOR": 1.33}.items(): g.put(q[k], v)
    glass = g.add("ShaderNodeBsdfPrincipled"); r = glass.inputs
    for k, v in {"Base Color": (.93, .93, .88, 1), "Roughness": .05, "IOR": 1.38, "Transmission Weight": 1., "Normal": N}.items(): g.put(r[k], v)
    x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], g.m("MULTIPLY", g.ramp(g.m("MULTIPLY_ADD", ax, -1 / 1.9, (HEAD + 3.4) / 1.9), [(0., 0.), (1., 1.)], "EASE"), w("glass", .78))); g.l.new(p.outputs[0], x.inputs[1]); g.l.new(glass.outputs[0], x.inputs[2]); s = x.outputs[0]
    far = (lambda t: float(words["far"])) if "far" in words else FAR
    if st.t1 > 13.5 or "far" in words: x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], st.value(g.t, far)); g.l.new(s, x.inputs[1]); g.l.new(matt(g, st, catch, gain), x.inputs[2]); s = x.outputs[0]
    if ours:
        glow, tau = ours; lw = g.add("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .5; face = g.m("SUBTRACT", 1., lw.outputs["Facing"]); r = g.v("LENGTH", g.v("SUBTRACT", g.attr("axis", "Vector"), (0, 0, 0))); q = g.m("MULTIPLY", st.value(g.t, glow), g.m("EXPONENT", g.m("MULTIPLY", g.m("POWER", g.m("DIVIDE", r, 1.9), 2.), -1.))); thick = g.m("MULTIPLY", g.m("MULTIPLY_ADD", g.m("POWER", face, 2.6), .92, .08), g.m("MULTIPLY_ADD", h, 1.1, .45))
        y = g.add("ShaderNodeAddShader"); g.l.new(s, y.inputs[0]); g.l.new(g.shader("ShaderNodeEmission", Color=g.mix(g.m("POWER", face, 3.), (1., .40, .10), (1., .62, .27)), Strength=g.m("MULTIPLY", q, thick)), y.inputs[1]); al = g.m("SUBTRACT", 1., g.m("EXPONENT", g.m("MULTIPLY", g.m("MULTIPLY", st.value(g.t, tau), face), -1.))); z = g.add("ShaderNodeMixShader"); g.put(z.inputs[0], al); g.l.new(g.shader("ShaderNodeBsdfTransparent"), z.inputs[1]); g.l.new(y.outputs[0], z.inputs[2]); s = z.outputs[0]
        if st.t0 < 13.8: z = g.add("ShaderNodeMixShader"); g.put(z.inputs[0], g.m("MULTIPLY", g.add("ShaderNodeLightPath").outputs["Is Shadow Ray"], st.value(g.t, lambda t: 1 - S(t, 13.3, 13.8)))); g.l.new(s, z.inputs[1]); g.l.new(g.shader("ShaderNodeBsdfTransparent"), z.inputs[2]); s = z.outputs[0]          # the candle burns inside our own bead: it must get out
    g.out(s); m.cycles.emission_sampling = "NONE"; return m

def dust(q, ids, each, link, e, T):
    """still smaller molecules that cling to the wax"""
    g = np.random.default_rng(11); Z, R, X, Y = chain(q); n = len(q) * each; s = np.repeat(np.arange(len(q)), each); j = g.integers(0, 6, n); v = g.normal(size=(n, 3)); v /= np.linalg.norm(v, axis=1, keepdims=True); v[:, 2] = np.where(j == 0, np.abs(v[:, 2]), v[:, 2] * .55); v /= np.linalg.norm(v, axis=1, keepdims=True); r = .028 + .065 * g.random(n) ** 3
    A = np.stack([X[s, j], Y[s, j], Z[s, j]], 1); P = np.c_[q[s], 0 * j] + A + v * (R[s, j] * .985 + r * .45)[:, None]; c = bpy.data.pointclouds.new("dust"); c.resize(n); attr(c, "position", "FLOAT_VECTOR", "POINT", P); attr(c, "radius", "FLOAT", "POINT", r); attr(c, "axis", "FLOAT_VECTOR", "POINT", A); attr(c, "stalk", "INT", "POINT", np.asarray(ids)[s]); attr(c, "tone", "FLOAT", "POINT", g.random(n))
    m, k = material("dust"); a = k.add("ShaderNodeAddShader"); col = k.mix(k.attr("tone"), (.60, .44, .27), (.84, .70, .48)); k.l.new(k.shader("ShaderNodeBsdfDiffuse", Color=k.v("SCALE", col, scale=.6)), a.inputs[0]); k.l.new(k.shader("ShaderNodeBsdfTranslucent", Color=k.v("SCALE", col, scale=.4)), a.inputs[1]); k.out(a.outputs[0]); c.materials.append(m); return moved(link(bpy.data.objects.new("dust", c), e), T)

def water(link, e, n4, step, lo=(-14., -20.), hi=(40., 20.), cell=.16):
    """the skin of the soap film: dark, clear, never still. It mirrors the stalks and climbs a little up every head"""
    nx, ny = int((hi[0] - lo[0]) / cell), int((hi[1] - lo[1]) / cell); x, y = np.meshgrid(np.linspace(lo[0], hi[0], nx), np.linspace(lo[1], hi[1], ny)); P = np.stack([x.ravel(), y.ravel(), np.full(x.size, WATER)], -1); i = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None]).ravel(); F = np.stack([i, i + 1, i + nx + 1, i + nx], -1)
    me = bpy.data.meshes.new("water"); me.vertices.add(len(P)); me.vertices.foreach_set("co", P.ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel().astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", (np.arange(len(F)) * 4).astype(np.int32)); me.update(calc_edges=True); me.shade_smooth()
    T = bpy.data.node_groups.new("surface", "GeometryNodeTree"); [T.interface.new_socket("Geometry", in_out=d, socket_type="NodeSocketGeometry") for d in ("INPUT", "OUTPUT")]; g = G(T); a, b = g.add("NodeGroupInput"), g.add("NodeGroupOutput"); t = g.add("GeometryNodeInputSceneTime").outputs["Seconds"]; p = g.add("GeometryNodeInputPosition").outputs[0]
    ob = g.add("GeometryNodeObjectInfo"); ob.inputs["Object"].default_value = bpy.data.objects["feet"]; near = g.add("GeometryNodeProximity", target_element="POINTS"); g.l.new(ob.outputs["Geometry"], near.inputs[0]); flat = g.v("MULTIPLY", p, (1, 1, 0)); g.put(near.inputs["Sample Position"], g.v("ADD", flat, (0, 0, WATER))); d = near.outputs["Distance"]
    rim = g.m("MULTIPLY", g.m("EXPONENT", g.m("MULTIPLY", g.m("MAXIMUM", g.m("SUBTRACT", d, 2.02), 0.), -2.1)), .85); w, _ = n4(g, g.v("SCALE", flat, scale=.22), g.m("MULTIPLY", t, 1.3), 1., 2.); w2, _ = n4(g, g.v("SCALE", flat, scale=.75), g.m("MULTIPLY_ADD", t, 2.6, 5.), 1., 2.); h = g.m("ADD", rim, g.m("ADD", g.m("MULTIPLY", g.m("SUBTRACT", w, .5), 1.1), g.m("MULTIPLY", g.m("SUBTRACT", w2, .5), .13)))
    x = g.add("GeometryNodeSetPosition"); g.l.new(a.outputs[0], x.inputs["Geometry"]); g.put(x.inputs["Offset"], g.xyz(0, 0, h)); g.l.new(x.outputs[0], b.inputs[0])
    m, g = material("water"); fr = g.add("ShaderNodeFresnel"); fr.inputs[0].default_value = 1.5; k = g.m("MULTIPLY_ADD", fr.outputs[0], 1.7, .03, clamp=True); s = g.add("ShaderNodeMixShader"); g.put(s.inputs[0], k); g.l.new(g.shader("ShaderNodeBsdfTransparent", Color=(.30, .34, .33)), s.inputs[1]); g.l.new(g.shader("ShaderNodeBsdfGlossy", Color=(1., 1., 1.), Roughness=.02), s.inputs[2]); g.out(s.outputs[0]); me.materials.append(m); o = moved(link(bpy.data.objects.new("water", me), e), T); o.visible_shadow = o.visible_diffuse = False; return o

def build(st, e, q, o, turned, sway, catch, gain, n4, step, link, glow, tau, words={}):
    """q, o = where the stalks stand, closed and opened. q[0] is ours. -> everything that was built (to be put out when the hair takes over)"""
    n = len(q); T = lean(sway, n4, step, standing("roots", q, o, link)); t_ = tone(q)
    need, px = corners(q, st.t0, min(st.t1, 14.05), turned); parts, used, level = [], np.zeros(n, bool), []; used[0] = True
    for lim, *d in LEVELS: k = np.nonzero(~used & (need >= lim))[0]; used[k] = True; level.append(len(k)); len(k) and parts.append(body(q[k], k, *d))
    own = mesh("ours", [body(q[:1], np.zeros(1, int), *LEVELS[0][1:])], t_); own.materials.append(wax("our wax", st, catch, gain, (glow, tau), words)); own = moved(link(bpy.data.objects.new("ours", own), e), T); me = mesh("stalks", parts, t_); me.materials.append(wax("wax", st, catch, gain, None, words)); s = moved(link(bpy.data.objects.new("stalks", me), e), T)
    k = np.nonzero(px > 110)[0]; k = k[k > 0][:260]; k = k if len(k) else np.array([1]); d = dust(q[k], k, 90, link, e, T)
    # where the heads stand in the water right now: the same bending, for one point of every stalk
    me = bpy.data.meshes.new("feet"); near = np.nonzero(np.hypot(*q.T) < 48)[0]; me.from_pydata(np.c_[q[near], np.full(len(near), WATER)].tolist(), [], []); attr(me, "axis", "FLOAT_VECTOR", "POINT", np.tile([0, 0, WATER], (len(near), 1))); attr(me, "stalk", "INT", "POINT", near); f = moved(link(bpy.data.objects.new("feet", me)), T); f.hide_render = True
    w = water(link, e, n4, step); print(f"near: {n} stalks, detail {level}, {len(s.data.vertices) / 1e6:.2f} million points", flush=True); return [own, s, d, w]
