"""Thousands of morphos in the room, 58.3 to 64.5 s: out past our own head, round the laughing people, up under the roof, away. One table of paths (numpy), one geometry-nodes object
that reads it at the scene's time, body and wings as rigid instances, so motion blur is right and nothing is keyed."""
import math
import numpy as np
import bpy
import clock

T0, T1, RATE = 57.75, 64.8, 20; K = int((T1 - T0) * RATE) + 4
CENTRE = np.array([0, 1.85]); EYE = np.array([0, .05, .835])


def roof(x, y):
    return 8.4 - (np.maximum(np.hypot(x, y), .75) - .75) * (6.2 / 7.45)


# faces we must be able to see: the people on their feet (people/cast.py, STAND) and the stranger beside us
FACES = [(0, 3.55, 1.50), (1.10, 3.30, 1.60), (1.86, 2.50, 1.60), (2.02, 1.42, 1.60), (-.98, 3.30, 1.60), (-1.48, 2.92, 1.60), (-1.90, 1.55, 1.60), (-1.30, .20, 1.55), (.73, 1.28, 1.52)]        # the last: the stranger, dancing beside us (butterfly/manhead.py prints it)


def soft(x, lo, k):
    """x, but never under lo, with a soft knee."""
    return lo + np.logaddexp(0, (x - lo) * k) / k


def clear(P, shy):
    """Bends paths round the people, round the lines from our eyes to their faces (only for the shy ones, which is nearly all), and out of the space right in front of our eyes."""
    for x, y, z in FACES:                                                # bodies
        d = P[..., :2] - (x, y); l = np.linalg.norm(d, axis=-1) + 1e-6; w = 1 - clock_step(1.75, 2.2, P[..., 2]); P = np.concatenate([P[..., :2] + d * ((soft(l, .42, 9) / l - 1) * w)[..., None], P[..., 2:]], -1)
    for f in FACES:
        h = np.array(f) - EYE; far = np.linalg.norm(h); h = h / far; r = P - EYE; p = r @ h; d = r - p[..., None] * h; l = np.linalg.norm(d, axis=-1) + 1e-6; w = clock_step(.15, .6, p) * (1 - clock_step(far, far + .5, p)) * shy; P = P + d * ((soft(l, .10 + .22 * np.clip(p, 0, far) / far, 14) / l - 1) * w)[..., None]
    r = P - EYE; l = np.linalg.norm(r, axis=-1) + 1e-6; ahead = r[..., 1] / l; lo = .50 + .50 * clock_step(.30, .85, ahead); return EYE + r * (soft(l, lo, 7) / l)[..., None]


def clock_step(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


FIRST = 420             # so many come in the first half second; a third of them are in view at once


def paths(n, seed=3):
    """pos, ahead, back (n, K, 3), wing phase, glide, size (n, K)."""
    r = np.random.default_rng(seed); t = T0 + (np.arange(K) - 1) / RATE; u = lambda a, b: r.uniform(a, b, n)[:, None]; early = np.arange(n) < FIRST
    born = np.where(early, 57.80 + .62 * np.linspace(0, 1, n) * n / FIRST, 58.30 + 1.25 * r.uniform(0, 1, n)); born = np.where(early, np.minimum(born, 58.42), born)
    kind = r.uniform(0, 1, n); inner = kind < .19; mid = (kind > .19) & (kind < .47); rad = np.where(inner, r.uniform(.25, 1.15, n), np.where(mid, r.uniform(1.15, 2.5, n), 2.5 + 3.2 * r.uniform(0, 1, n) ** 1.2))[:, None]; w = (np.where(r.uniform(0, 1, n) < .86, 1, -1) * r.uniform(1.5, 2.5, n) / np.maximum(rad[:, 0], .9))[:, None]
    th0, z0, rise = u(0, 2 * math.pi), np.where(inner[:, None], u(1.9, 3.1), np.where(mid[:, None], u(1.35, 2.7), u(1.2, 3.1))), np.where((inner | mid)[:, None], u(-.05, .38), u(.05, 1.05)); f1, f2, f3, a1, a2, a3 = u(.25, .8), u(.25, .8), u(.3, .9), u(0, 6.3), u(0, 6.3), u(0, 6.3)

    def swirl(t):
        th = th0 + w * (t - 58.4); q = rad * (1 + .10 * np.sin(2 * math.pi * f1 * .5 * t + a1)); x = CENTRE[0] + q * np.cos(th) + .13 * np.sin(2 * math.pi * f1 * t + a1); y = CENTRE[1] + q * np.sin(th) + .13 * np.sin(2 * math.pi * f2 * t + a2)
        z = z0 + rise * (t - 58.6) + .16 * np.sin(2 * math.pi * f3 * t + a3); top = roof(x, y) - .45; return np.stack([x, y, soft(top - np.logaddexp(0, (top - z) * 3) / 3, .55, 5)], -1)

    def bridge(a, va, b, vb, x, d):
        x = x[..., None]; h = (2 * x**3 - 3 * x**2 + 1, x**3 - 2 * x**2 + x, 3 * x**2 - 2 * x**3, x**3 - x**2); return h[0] * a + h[1] * va * d + h[2] * b + h[3] * vb * d
    B = born[:, None]; T = np.broadcast_to(t, (n, K)); S = swirl(T); dur = np.clip(np.linalg.norm(swirl(B + 1.3)[:, 0] - EYE, axis=1) / r.uniform(3.0, 4.3, n), .85, 1.7)[:, None]; e = 1e-3; pb = swirl(B + dur); vb = (swirl(B + dur + e) - swirl(B + dur - e)) / (2 * e)
    # they come from beside and behind our head: the first in a ring close about us, the many from further back, past both sides and over us
    a = np.where(early, r.uniform(-.55, math.pi + .55, n), np.where(r.uniform(0, 1, n) < .62, r.uniform(.45, math.pi - .45, n), np.where(r.uniform(0, 1, n) < .5, r.uniform(-.25, .5, n), math.pi - r.uniform(-.25, .5, n)))); q = np.where(early, r.uniform(.55, 1.05, n), .95 + 1.35 * r.uniform(0, 1, n) ** .8)
    p0 = EYE + np.stack([np.cos(a) * q * 1.15, np.where(early, -r.uniform(.05, .35, n), -r.uniform(.45, 1.5, n)), np.sin(a) * q * .9], -1); p0[:, 2] = np.maximum(p0[:, 2], .32); v0 = np.stack([np.cos(a) * .8 + r.normal(0, .4, n), r.uniform(3.0, 4.6, n), np.sin(a) * .7 + .55 + r.normal(0, .35, n)], -1)
    x = np.clip((T - B) / dur, 0, 1); P = np.where((T < B + dur)[..., None], bridge(p0[:, None], v0[:, None], pb, vb, x, dur[..., None]), S); P = np.where((T < B)[..., None], p0[:, None] + v0[:, None] * np.maximum(T - B, -.15)[..., None], P)
    # and away: through the open sides, most of them towards the sunrise, some up through the smoke hole
    leave = np.maximum(60.85 + 1.25 * r.uniform(0, 1, n)[:, None] ** .8, B + dur + .12); up = r.uniform(0, 1, n) < .26; az = np.where(r.uniform(0, 1, n) < .62, np.radians(55) + r.normal(0, .42, n), r.uniform(0, 2 * math.pi, n)); far = 8.6; pe = np.where(up[:, None], np.stack([r.normal(0, .22, n), r.normal(0, .22, n), np.full(n, 8.7)], -1), np.stack([np.sin(az) * far, np.cos(az) * far, r.uniform(.9, 1.8, n)], -1))
    ve = np.where(up[:, None], np.stack([r.normal(0, .5, n), r.normal(0, .5, n), np.full(n, 3.6)], -1), np.stack([np.sin(az) * 4.2, np.cos(az) * 4.2, r.uniform(.1, .9, n)], -1)); ps = swirl(leave); vs = (swirl(leave + e) - swirl(leave - e)) / (2 * e); dl = np.clip(np.linalg.norm(pe[:, None] - ps, axis=2) / 5.0, .75, 1.5)
    x = np.clip((T - leave) / dl, 0, 1); G = bridge(ps, vs, pe[:, None], ve[:, None], x, dl[..., None]); G = np.where((T > leave + dl)[..., None], pe[:, None] + ve[:, None] * (T - leave - dl)[..., None], G); P = np.where((T > leave)[..., None], G, P)
    shy = (r.uniform(0, 1, n) < .95)[:, None] * 1.0; P = clear(P, shy); Q = np.pad(P, ((0, 0), (3, 3), (0, 0)), 'edge'); P = sum(c * Q[:, i:i + K] for i, c in enumerate((.04, .11, .20, .30, .20, .11, .04)))      # no sudden darts
    # how they hold themselves: climbing away from us, and most of them with their open backs turned to our eyes, so that we see the blue
    V = np.gradient(P, 1 / RATE, axis=1); A = np.gradient(V, 1 / RATE, axis=1); unit = lambda v: v / (np.linalg.norm(v, axis=-1)[..., None] + 1e-6); H = unit(V * [1, 1, .55]); side = unit(np.cross(H, [0, 0, 1.0])); lat = np.sum(A * side, 2) / 9.8 * 1.3; age = np.clip(T - B, 0, 9)
    U = unit(np.array([0, 0, 1.0]) + side * np.clip(lat, -1.4, 1.4)[..., None] + np.stack([np.sin(T * f1 * 6 + a2), np.cos(T * f2 * 6 + a3), 0 * T], -1) * .16); D = unit(EYE - P); D[..., 2] = np.maximum(D[..., 2], -.38); D = unit(D)
    show = np.where(r.uniform(0, 1, n) < .84, r.uniform(.50, .92, n), r.uniform(0, .25, n))[:, None, None]; U = unit(U * (1 - show) + D * show * 1.35); H = unit(H + np.array([0, 0, 1.0]) * (.30 + .35 * np.exp(-age * 1.2))[..., None] - .25 * show * D)
    freq = u(3.9, 6.2); ph = r.uniform(0, 1, n)[:, None] + freq * (T - T0); g = np.clip((np.sin(2 * math.pi * u(.35, .7) * T + a1) - .72) / .23, 0, 1)
    size = np.broadcast_to(r.uniform(.78, 1.08, n)[:, None], (n, K)) * (T > B - .06) * np.clip((64.55 - T) / .45, 0, 1); 
    # whoever would still cross a face in front of our eyes stays away altogether
    cross = np.zeros(n, bool)
    for i, f in enumerate(FACES):
        h = np.array(f) - EYE; far = np.linalg.norm(h); d = P - EYE; q = d @ (h / far); off = np.linalg.norm(d - q[..., None] * h / far, axis=-1); wide = .19 if i == len(FACES) - 1 else .10
        cross |= ((off < wide * q / far + .055) & (q > .1) & (q < far + .05) & (size > 0) & (t < 63.0)).any(1)
    return P, H, U, ph, g, size * ~cross[:, None]


class G:
    """Short words for geometry nodes."""
    def __init__(s, name):
        s.t = bpy.data.node_groups.new(name, "GeometryNodeTree"); s.t.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); s.t.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); s.i = s.t.nodes.new("NodeGroupInput").outputs[0]; s.o = s.t.nodes.new("NodeGroupOutput").inputs[0]

    def n(s, kind, _set=None, **ins):
        d = s.t.nodes.new(kind)
        for k, v in (_set or {}).items():
            setattr(d, k, v)
        for k, v in ins.items():
            s.put(d.inputs[k.replace("_", " ")], v)
        return d

    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            s.t.links.new(v, sock)
        else:
            sock.default_value = v

    def f(s, op, a, b=None, c=None):
        d = s.t.nodes.new("ShaderNodeMath"); d.operation = op
        for i, v in enumerate((a, b, c)):
            if v is not None:
                s.put(d.inputs[i], v)
        return d.outputs[0]

    def v(s, op, a, b=None, scale=None):
        d = s.t.nodes.new("ShaderNodeVectorMath"); d.operation = op; s.put(d.inputs[0], a)
        if b is not None:
            s.put(d.inputs[1], b)
        if scale is not None:
            s.put(d.inputs["Scale"], scale)
        return d.outputs[0]


def make(src, n=3000):
    old = bpy.data.objects.get("butterfly_flock")
    if old:
        return old
    import nodes
    mat = nodes.light("butterfly_flock", glass=True, atlas="atlas_1k.png"); parts = {}
    for part in ("body", "wing_R", "wing_L"):                            # own copies, whose wings let the light through in blue, like stained glass
        me = src.objects[f"butterfly_1_{part}"].data.copy(); me.materials[0] = mat; parts[part] = bpy.data.objects.new(f"butterfly_flock_{part}", me)
    P, H, U, ph, gl, size = paths(n); m = bpy.data.meshes.new("butterfly_flock"); m.vertices.add(n * K); m.vertices.foreach_set("co", P.astype(np.float32).ravel())
    for k, v in (("ahead", H), ("back", U)):
        m.attributes.new(k, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v.astype(np.float32).ravel())
    for k, v in (("ph", ph), ("gl", gl), ("size", size)):
        m.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", np.asarray(v, np.float32).ravel())
    g = G("butterfly_flock"); time = g.n("GeometryNodeInputSceneTime").outputs["Frame"]; x = g.f("MULTIPLY", g.f("SUBTRACT", g.f("DIVIDE", time, 60.0), T0 - 1 / RATE), float(RATE)); x = g.f("MINIMUM", g.f("MAXIMUM", x, 1.0), K - 3.001); k = g.f("FLOOR", x); u = g.f("SUBTRACT", x, k)
    pts = g.n("GeometryNodePoints", Count=n); base = g.f("ADD", g.f("MULTIPLY", g.n("GeometryNodeInputIndex").outputs[0], float(K)), k)

    def at(name, off, vec=True):
        kind = "FLOAT_VECTOR" if vec else "FLOAT"; a = g.n("GeometryNodeInputPosition").outputs[0] if name == "position" else g.n("GeometryNodeInputNamedAttribute", dict(data_type=kind), Name=name).outputs[0]
        d = g.n("GeometryNodeSampleIndex", dict(data_type=kind, domain="POINT")); g.put(d.inputs["Geometry"], g.i); g.put(d.inputs["Value"], a); g.put(d.inputs["Index"], g.f("ADD", base, float(off))); return d.outputs[0]

    def lerp(name, vec=True):
        d = g.t.nodes.new("ShaderNodeMix"); d.data_type = "VECTOR" if vec else "FLOAT"; i = (4, 5) if vec else (2, 3); g.put(d.inputs[0], u); g.put(d.inputs[i[0]], at(name, 0, vec)); g.put(d.inputs[i[1]], at(name, 1, vec)); return d.outputs[1 if vec else 0]
    u2 = g.f("MULTIPLY", u, u); u3 = g.f("MULTIPLY", u2, u); lin = lambda *c: g.f("ADD", g.f("ADD", g.f("MULTIPLY", u3, c[0]), g.f("MULTIPLY", u2, c[1])), g.f("ADD", g.f("MULTIPLY", u, c[2]), c[3])); pos = None
    for off, c in ((-1, (-.5, 1., -.5, 0.)), (0, (1.5, -2.5, 0., 1.)), (1, (-1.5, 2., .5, 0.)), (2, (.5, -.5, 0., 0.))):
        q = g.v("SCALE", at("position", off), scale=lin(*c)); pos = q if pos is None else g.v("ADD", pos, q)
    ph = g.f("MULTIPLY", lerp("ph", False), 2 * math.pi); glide = lerp("gl", False); size = lerp("size", False); wave = g.f("SUBTRACT", ph, g.f("MULTIPLY", g.f("SINE", ph), .30)); beat = g.f("ADD", 13.0, g.f("MULTIPLY", g.f("COSINE", wave), 50.0))
    phi = g.f("RADIANS", g.f("ADD", g.f("MULTIPLY", beat, g.f("SUBTRACT", 1.0, glide)), g.f("MULTIPLY", glide, 9.0))); back = lerp("back"); pos = g.v("ADD", pos, g.v("SCALE", back, scale=g.f("MULTIPLY", g.f("COSINE", g.f("SUBTRACT", ph, 1.5 * math.pi)), g.f("MULTIPLY", .018, g.f("SUBTRACT", 1.0, glide)))))
    rot = g.n("FunctionNodeAxesToRotation", dict(primary_axis="Y", secondary_axis="Z")); g.put(rot.inputs[0], lerp("ahead")); g.put(rot.inputs[1], back); rot = rot.outputs[0]; out = g.n("GeometryNodeJoinGeometry")
    for part, sg in (("body", 0), ("wing_R", 1), ("wing_L", -1)):
        r, p = rot, pos
        if sg:
            aa = g.n("FunctionNodeAxisAngleToRotation"); aa.inputs[0].default_value = (0, 1, 0); g.put(aa.inputs[1], g.f("MULTIPLY", phi, float(-sg))); rr = g.n("FunctionNodeRotateRotation", dict(rotation_space="LOCAL")); g.put(rr.inputs[0], rot); g.put(rr.inputs[1], aa.outputs[0]); r = rr.outputs[0]
            h = g.n("FunctionNodeRotateVector"); h.inputs[0].default_value = (.0026 * sg, 0, .0012); g.put(h.inputs[1], rot); p = g.v("ADD", pos, g.v("SCALE", h.outputs[0], scale=size))
        sp = g.n("GeometryNodeSetPosition"); g.put(sp.inputs["Geometry"], pts.outputs[0]); g.put(sp.inputs["Position"], p); o = g.n("GeometryNodeObjectInfo", dict(transform_space="ORIGINAL")); o.inputs["Object"].default_value = parts[part]; o.inputs["As Instance"].default_value = True
        ins = g.n("GeometryNodeInstanceOnPoints"); g.put(ins.inputs["Points"], sp.outputs[0]); g.put(ins.inputs["Instance"], o.outputs["Geometry"]); g.put(ins.inputs["Rotation"], r); g.put(ins.inputs["Scale"], g.v("SCALE", (1, 1, 1), scale=size)); g.t.links.new(ins.outputs[0], out.inputs[0])
    g.t.links.new(out.outputs[0], g.o); ob = bpy.data.objects.new("butterfly_flock", m); bpy.context.scene.collection.objects.link(ob); ob.modifiers.new("flock", "NODES").node_group = g.t; glow(ob); return ob


def glow(ob):
    """What bursts out with them: warm light from where we sit, felt only by the flock. Keyed once for the whole stretch."""
    import look
    c = bpy.data.collections.new("butterfly_flock_only"); c.objects.link(ob)
    for name, at, to, size, col, top in (("butterfly_flock_light", (0, -.9, 1.5), (0, 3.2, 2.6), 1.6, (1.0, .90, .74), 170), ("butterfly_flock_high", (0, 1.85, .25), (0, 1.85, 6), 2.6, (.80, .90, 1.0), 46)):
        l = bpy.data.lights.new(name, "AREA"); l.shape = "DISK"; l.size = size; l.color = col; o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = at; d = np.array(to) - np.array(at); o.rotation_euler = (math.atan2(math.hypot(d[0], d[1]), -d[2]), 0, math.atan2(-d[0], d[1]) if d[1] else 0); o.visible_camera = False      # the wings must see it in their gloss: that is where the blue flash comes from
        o.light_linking.receiver_collection = c; f0 = 3458; look.keys(l, "energy", f0, [top * clock.smooth(57.7, 57.95, f / 60) * (1 - .25 * clock.smooth(59.2, 61.5, f / 60)) * (1 - clock.smooth(62.6, 64.2, f / 60)) for f in range(f0, 3900)])
