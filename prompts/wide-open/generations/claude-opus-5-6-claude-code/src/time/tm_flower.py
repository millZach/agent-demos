"""34.4 to 36.0: the last star-flower of `space`, in exactly the same place before our eyes as in their part, so that the cut (film frame 2102) cannot be seen. We fly through its heart and find the morpho ahead."""
import math
import numpy as np
import bpy
import look, tm_path

T_END = 2162 / 60            # by then the opening has left the picture on all sides
GONE = 2176 / 60             # and by then it has shrunk to nothing, unseen and without a shadow (LEAVE). Not from one frame to the next: that would lie inside an open shutter
JOIN = 2102 / 60
# The heart opens like a pupil: film frame, half the hole's width in the picture (1 = as far to the side as ahead; the picture is .80 wide to each side, its corners lie at .91). A point in the middle of the little sun just before the beat at 2114, then it grows evenly; the sun stays round it as a ring of light until the hole reaches its edge (SUN; at about 2127), from then on it is the gold rim that grows out of the picture
HOLE = [(2100, 0), (2108, 0), (2110, .005), (2112, .016), (2114, .034), (2116, .056), (2118, .081), (2120, .111), (2124, .176), (2128, .256), (2134, .386), (2140, .528), (2146, .706), (2152, .932), (2158, 1.25), (2166, 1.80), (2200, 4.0)]
SUN = .0635                   # radius of the little sun in the flower's own size
PAST = 1.35                  # from 2110 to 2127 we get faster by so much (parts a second), so that the petals stream outwards past us while the light opens
BALL = .12                   # where the little sun hangs in the flower, along its axis, in the flower's own size


def hole(t):
    f, r = np.array(HOLE, float).T; g = np.arange(f[0] - 20, f[-1], .25); w = np.exp(-.5 * (np.arange(-12, 13) * .25 / 1.2) ** 2); w /= w.sum(); return float(np.interp(t * 60, g[12:-12], np.convolve(np.interp(g, f, r), w, "valid")))


_near = {}


def approach(sp, t):
    """The last flower before our eyes. At the join exactly as `space` hands it over, with the same speed; then it drifts ahead with us, so that it grows evenly instead of rushing at us, and its little sun comes into the middle of our view.
    Returns matrix in the camera's frame, scale, how far it is open, where the sun stands in the picture (x, y as in HOLE)."""
    import clock
    def sun(c): m = np.array(c["m"], float); return m[:3, 3] + m[:3, 2] * BALL * c["scale"]
    if "u" not in _near:
        u = np.arange(JOIN - .4, JOIN + .36, 1 / 480); d = np.array([-sun(sp.crossing(x))[2] for x in u]); i = int(np.argmin(np.abs(u - JOIN))); rate = -(d[i + 4] - d[i - 4]) / (u[i + 4] - u[i - 4]) / d[i]; tt = np.arange(0, 1.6, 1 / 480); r = np.array([rate + (2.15 - rate) * clock.smooth(0, .40, x) + PAST * clock.smoother(.12, .42, x) for x in tt]); q = np.array([rate + (2.15 - rate) * clock.smooth(0, .40, x) for x in tt]); D = d[i] * np.exp(-np.r_[0, np.cumsum((r[1:] + r[:-1]) / 2 / 480)]); _near.update(u=u, d=d, tt=tt, D=D, L=d[i] * np.exp(-np.r_[0, np.cumsum((q[1:] + q[:-1]) / 2 / 480)]))
    if t <= JOIN: c = sp.crossing(t); q = sun(c); return np.array(c["m"], float), c["scale"], c["open"], (q[0] / -q[2], q[1] / -q[2])
    D = float(np.interp(t - JOIN, _near["tt"], _near["D"])); k = _near["d"] > .3; c = sp.crossing(float(np.interp(-max(D, .4), -_near["d"][k], _near["u"][k]))); m = np.array(c["m"], float); q = sun(c); in_ = 1 - clock.smoother(JOIN, JOIN + .75, t); at = np.array([q[0] / -q[2], q[1] / -q[2]]); to = at * in_; m[:2, 3] += (to - at) * -q[2]; m[2, 3] += -q[2] - D
    return m, c["scale"], sp.crossing(min(t, 35.6))["open"], tuple(to)


LEAVE = (2146 / 60, 2160 / 60)          # in this time the flower stops shading, mirroring and warming what lies behind it (our eyes go on seeing it): when it is taken away at T_END nothing changes any more
PROPS = ("hole", "hx", "hy", "sun", "lit")
# object properties of the flower and of the light: hole = half the hole's width in the picture, hx, hy = its middle, sun = radius of the little sun there, lit = how far its light has swollen (it grows brighter for a moment before it opens)


def iris(g):
    """What both share: distance from the middle, the hole, its uneven edge, how soft that is, how much of the light there is, and folds of light (0 to 1) that travel outwards faster than the hole grows, like the throat of a flower that opens."""
    x, y, z = g.sep(g.out(g.node("ShaderNodeTexCoord"), "Camera")); z = g.max(g.abs(z), .01); dx, dy = x / z - g.attr("hx", "OBJECT"), y / z - g.attr("hy", "OBJECT"); r = g.math("SQRT", dx * dx + dy * dy + 1e-9); R = g.attr("hole", "OBJECT")
    ln = lambda v: g.math("LOGARITHM", g.max(v, .004), math.e); ax, ay = dx / r, dy / r; young = g.step(.30, .08, R); fibre = .65 + g.noise(g.xyz(ax, ay, 0.0), 13.0, 2, .7) * .7
    edge = R * (1.0 + (g.noise(g.xyz(ax, ay, ln(R) * .55), 1.7, 1) - .5) * .30); soft = R * (.17 + young * .85) * fibre + .003 + young * .006; fold = g.step(.34, .66, g.noise(g.xyz(ax * 1.15, ay * 1.15, ln(r) * 1.5 - ln(R) * 2.3), 1.5, 1))
    return r, R, young, edge, soft, fibre, fold, g.attr("lit", "OBJECT") * g.step(1.35, .95, R)


def window(m):
    """A copy of one of their materials with a round hole: cut along our line of sight through all layers at once, so it is one clean opening from its first moment, with our sky and the ribbon in it; round it a soft rim of gold. While the hole is small its edge hides behind light()."""
    from tm_nodes import G
    m = m.copy(); m.name = "time " + m.name; t = m.node_tree; g = G(t); o = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL"); old = o.inputs[0].links[0].from_socket; ball = not any(n.type.startswith("BSDF") and n.type != "BSDF_TRANSPARENT" for n in t.nodes); r, R, young, edge, soft, fibre, fold, share = iris(g); on = g.step(0.0, .008, R)
    k = g.step(0.0, 1.0, (r - edge - soft * .80) / (soft * .22)); out_ = g.max(r - edge, 0.0); near = g.math("EXPONENT", out_ / (R * .13 + .008) * -1.0); wide = g.math("EXPONENT", out_ / (R * .42 + .03) * -1.0); m_ = g.clamp(near * .95 + wide * .30) * on
    gold = g.ramp(near, [(0, (.80, .26, .05)), (.35, (1.0, .42, .09)), (.75, (1.0, .62, .22)), (1, (1.0, .80, .46))]); lit = g.node("ShaderNodeEmission", gold, .9 + near * near * 1.8); a = t.nodes.new("ShaderNodeMixShader"); g.put(a.inputs[0], m_); t.links.new(old, a.inputs[1]); t.links.new(lit.outputs[0], a.inputs[2])
    whole = 1.0 - (1.0 - k) * on
    if ball: whole = whole * g.step(.11, .04, R)                                # the little sun goes while the light covers it
    whole = whole * (1.0 - g.attr("left", "OBJECT") * (1.0 - g.out(g.node("ShaderNodeLightPath"), "Is Camera Ray")))
    mix = t.nodes.new("ShaderNodeMixShader"); g.put(mix.inputs[0], whole); t.links.new(t.nodes.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1]); t.links.new(a.outputs[0], mix.inputs[2]); t.links.new(mix.outputs[0], o.inputs[0]); return m


def light():
    """The light that opens: one sheet right before our eyes, so that its soft edge is really soft (up to eight layers of petals lie behind one another, and eight soft edges on top of one another are a hard one). From the hole outwards: rose and gold that shine into the hole along fine uneven fibres, white-hot, then a halo that thins out over the petals, so that nowhere there is the edge of a disc."""
    from tm_nodes import G, material, mesh, obj, grid_faces
    def f(g):
        r, R, young, edge, soft, fibre, fold, share = iris(g); sun = g.max(g.attr("sun", "OBJECT"), .01); full = g.step(0.0, .006, R); k = 1.0 - (1.0 - g.step(0.0, 1.0, (r - edge) / soft)) * full; out_ = g.max(r - edge, 0.0); late = 1.0 - young
        ref = g.max(sun * .86, (edge + soft) * 1.02); halo = g.math("EXPONENT", g.max(r / ref - 1.0, 0.0) * (late * 2.0 + 2.3) * -1.0); hot = g.max(g.step(0.0, 1.0, out_ / (g.max(sun - R, 0.0) * .55 + R * .16 + .004)), g.step(.035, .003, R))
        calm = g.step(.02, .16, R); wave = 1.0 - calm * (1.0 - fold) * .62                    # the folds come as the hole opens; before that the light is whole
        c = g.mix(hot, g.mix(k, (1.0, .34, .40), (1.0, .60, .27)), g.mix(halo * wave, (1.0, .46, .20), (1.0, .82, .56))); force = g.math("ADD", hot * 5.5, 4.5) * (.12 + halo * .88) / (k * .8 + .2) * (1.0 - g.step(.05, .30, R) * .66) * wave * (1.0 + (fibre - 1.0) * calm * .5)
        m = g.t.nodes.new("ShaderNodeMixShader"); g.put(m.inputs[0], k * g.clamp(halo * 1.25 * (1.0 - calm * (1.0 - fold) * .22)) * share); g.t.links.new(g.t.nodes.new("ShaderNodeBsdfTransparent").outputs[0], m.inputs[1]); g.t.links.new(g.node("ShaderNodeEmission", c, force).outputs[0], m.inputs[2]); return m.outputs[0]
    o = obj("time_last_flower_light", mesh("time_last_flower_light", np.array([(-1, -.6, 0), (1, -.6, 0), (-1, .6, 0), (1, .6, 0)], float), grid_faces(2, 2), material("time_last_flower_light", f), {}))
    for p in PROPS: o[p] = 0.0
    for k in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission"): setattr(o, k, False)
    return o


def alone(o):
    """Its petals, all round us, kept our suns off the wings, and when it was taken away at T_END the light fell on them at once (film 2420/2422). So the suns of tm_sky neither see it nor are stopped by it, and it has suns of its own, the same lamps once more, which shine on nothing else: it looks as before."""
    not_it, it = (bpy.data.collections.new(n) for n in ("time all but the last flower", "time only the last flower"))
    for c in (not_it, it): c.objects.link(o)
    not_it.collection_objects[0].light_linking.link_state = "EXCLUDE"
    for n in ("time_key", "time_fill", "time_low"):
        a = bpy.data.objects[n]; b = bpy.data.objects.new(n + "_flower", a.data); bpy.context.scene.collection.objects.link(b); b.parent = a; b.light_linking.receiver_collection = it; a.light_linking.receiver_collection = not_it; a.light_linking.blocker_collection = not_it


def build(q="final"):
    import parts
    fl = parts.get("space", "spflower"); o = fl.star_flower(0, 5, "hero", name="time_last_flower", soft=22.0); o["hole"] = o["hx"] = o["hy"] = o["lit"] = o["left"] = 0.0; o["sun"] = .1
    for i, m in enumerate(list(o.data.materials)): o.data.materials[i] = window(m)
    alone(o)
    return dict(o=o, fl=fl, light=light())


def animate(h, f0, f1):
    from mathutils import Matrix
    if not h: return
    import parts, clock
    sp = parts.get("space", "sppath"); F = np.arange(f0 - 1, f1 + 2); P, Q, S, O, H = [], [], [], [], []
    for f in F:
        t = f / 60; c, size, op, mid = approach(sp, min(t, T_END)); m = Matrix((np.array(tm_path.path(t)["m"]) @ c).tolist()); q = m.to_quaternion(); P.append(m.to_translation()[:]); Q.append(tuple(-q) if Q and np.dot(Q[-1], q) < 0 else tuple(q)); S.append([size * (1 - .9999 * clock.smoother(T_END, GONE, t))] * 3); O.append(op); H.append((hole(t), *mid, SUN * size / max(.3, float(np.interp(t - JOIN, _near["tt"], _near["L"]))), clock.smoother(2103 / 60, 2113 / 60, t)))
    o = h["o"]; o.rotation_mode = "QUATERNION"; look.keys(o, "location", f0 - 1, np.array(P)); look.keys(o, "rotation_quaternion", f0 - 1, np.array(Q)); look.keys(o, "scale", f0 - 1, np.array(S)); h["fl"].key_open(o, list(map(int, F)), O)
    look.keys(o, '["left"]', f0 - 1, [clock.smoother(*LEAVE, f / 60) for f in F]); v = h["light"]
    for i, k in enumerate(PROPS): [look.keys(q, f'["{k}"]', f0 - 1, [x[i] for x in H]) for q in (o, v)]
    # the sheet of light hangs .8 m before our eyes and fills the view; outside its time it is clear and lies far away
    v.rotation_mode = "QUATERNION"; C = [np.array(tm_path.path(f / 60)["m"], float) for f in F]; q = [Matrix(c.tolist()).to_quaternion() for c in C]; look.keys(v, "location", f0 - 1, [c[:3, 3] - c[:3, 2] * .8 for c in C]); look.keys(v, "rotation_quaternion", f0 - 1, [tuple(x) for x in q]); look.keys(v, "scale", f0 - 1, [[.74 if x[4] > 0 and x[0] < 1.4 else 1e-5] * 3 for x in H])
