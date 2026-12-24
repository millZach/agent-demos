"""The whirl through which the film backs out of the great storm, 14.2 to 17.4 s. Three arms of cloud wind into its eye and look alike at every size (a logarithmic spiral), so while we back away there is always the same calm whirl,
always shrinking; from 15.6 s on one sees where its arms end, and then it gets small in the middle of the eye. The same formula for the field (its wind, 14.2 s on) and for the planet (near.py), so both lie exactly on each other.

    (a, b)                 a place on the globe, in radians from the point the camera backs away from (the storm's middle): a to the right (east), b up (north) in the giant's map. Projection: giant/FROM_SKIN.md
    J = picture(t)         2 x 2 matrix, only inside Blender: (a, b) = J @ (x, y);  x, y = place in the picture from its middle, right and up, in widths of the picture (x -.5 to .5, y -.28 to .28). For every t from 14 to about 16.4 s
    c = cloud(a, b)        numpy: 0 = open blue, 1 = thick cloud
    u, v = wind(a, b)      numpy: direction of the wind there, unit vector (counterclockwise in the map, a little inwards along the arms)
    c, colour = nodes(g, a, b)      the same in a shader (g = kit.G), torn into cloud, with an end (detail=0: smooth and endless, exactly cloud()); colour in linear light as in the giant's map: slate blue to cream
The storm turns counterclockwise; going outwards along an arm one bends clockwise.

For the field: the pattern belongs to the field, so give it one fixed matrix from your own plane (u, v): take J = picture(15.5) and your own way from (u, v) to picture places (x, y) at 15.5 s, when your field lies exactly as the film does. Then it shrinks and turns with
your stalks by itself and at 15.0 to 15.6 s lies on the planet's whirl to within a pixel of 640 (checked for smooth arms, detail=0, at 15.2, 15.4 and 15.6 s). Lean: wind(a, b), then back through the inverse of that matrix. Tests without the field: WHIRL=0 gives the planet smooth arms, WHIRL=none takes them away."""
import math, numpy as np
SINK = (4.0e-5, 2.8e-4)                                          # the whirl stays where it is with its real size and gets small because we back away. Its light sinks into the blue while a pixel (of 2560) grows from the first (16.0 s) to the second (17.4 s)
END, DRAIN = (.185, .31), .6                                    # its real size: whole up to the first distance from its middle (half axes of the storm; just outside the corners of the picture at 15.4 s), the arms run out until the second (the eye's wall stands at .37); while it sinks they end nearer in, by e^DRAIN at last
DEEP = (7e-6, 2.4e-5)                                            # and between it one sees plain blue at first (15.2 s), then the depth of the eye itself (15.7 s)
AXES, EYE = (.136, .082), .36                                    # half width and height of the storm in radians, edge of its clear eye in parts of that (giant/belts.py, giant/sim.py: hold)
MID = (.0001495, -.0000072)                                      # the exact point the camera backs away from, seen from the middle of the close-up maps; near.py takes it off before it asks
AT = (.13, -.10)                                                 # the eye's own middle beside the storm's, in half axes
SHIFT = (.065, -.05)                                             # how far the whirl's middle goes over towards it as it gets larger: only half way, or the clouds on the right would be drawn out
PITCH, PHASE = 2.6, 6.2 * math.log(.36)                          # how tightly the arms are wound inside the eye; at its edge they meet the arms of the map
MEANDER, SPIKE = .055, (0.01405, -0.01201, .0032)               # how far cloud leaves the smooth arm, in parts of its distance from the middle; and one place (middle, reach) where that drew out a spike and is held back. It is outside the picture until 15.4 s
WOB = ((.30, 1, .9, .8), (.14, 2, -1.2, 2.1), (.05, 3, 1.9, .4))          # the arms are not drawn with a compass: size, times round, per e-fold outwards, start
ARMS, GAINS = (.30, 2.30, 4.55, .30 + 2 * math.pi), (1., .66, .86)          # where each arm begins and how thick it is
BLUE, CREAM, SUNK = (.093, .168, .262), (.845, .795, .690), (.40, .48, .56)             # open blue, cloud, cloud whose light has sunk; linear light, before the giant's own light falls on it
_s = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
def _place(a, b):
    x, y = np.asarray(a, float) / AXES[0], np.asarray(b, float) / AXES[1]; d = np.hypot(x, y); h = _s(d, .04, .36) * (1 - _s(d, .30, 1.)); x, y = x - SHIFT[0] * h, y - SHIFT[1] * h; f = np.arctan2(y, x); l = np.log(np.maximum(np.hypot(x, y), 1e-12) / EYE); return x, y, f, l
def _arm(ph):
    """0 to 1 across the three arms: a steep edge, then it slopes down to the foot of the next one"""
    ph = (np.asarray(ph) - ARMS[0]) % (2 * math.pi) + ARMS[0]; r = np.zeros(ph.shape)
    for i, k in enumerate(GAINS): u = (ph - ARMS[i]) / (ARMS[i + 1] - ARMS[i]); r = np.where((u >= 0) & (u < 1), k * _s(u, 0., .16) * (1 - _s(u, .10, 1.02) ** .8), r)
    return r
def cloud(a, b): x, y, f, l = _place(a, b); return _arm(f + PITCH * l + PHASE + sum(k * np.sin(n * f + q * l + s) for k, n, q, s in WOB))
def wind(a, b):
    x, y, f, l = _place(a, b); t = f + math.pi / 2 + .18; u, v = np.cos(t) * AXES[0], np.sin(t) * AXES[1]; n = np.hypot(u, v); return u / n, v / n
def nodes(g, a, b, detail=1., less=0., ground=BLUE):
    m = g.m; clampmap = lambda x, p, q: _step(g, x, p, q); x, y = m("MULTIPLY", a, 1 / AXES[0]), m("MULTIPLY", b, 1 / AXES[1]); hyp = lambda x, y: m("SQRT", m("MULTIPLY_ADD", x, x, m("MULTIPLY", y, y)))
    d = hyp(x, y); h = m("MULTIPLY", clampmap(d, .04, .36), m("SUBTRACT", 1., clampmap(d, .30, 1.))); x, y = m("MULTIPLY_ADD", h, -SHIFT[0], x), m("MULTIPLY_ADD", h, -SHIFT[1], y); f = m("ARCTAN2", y, x); l = m("LOGARITHM", m("DIVIDE", m("MAXIMUM", hyp(x, y), 1e-9), EYE), math.e)
    def phase(f, l):
        ph = m("MULTIPLY_ADD", l, PITCH, m("ADD", f, PHASE))
        for k, n, q, s in WOB: ph = m("MULTIPLY_ADD", m("SINE", m("MULTIPLY_ADD", f, float(n), m("MULTIPLY_ADD", l, q, s))), k, ph)
        return ph
    def across(ph): u = np.linspace(0, 1, 31); return g.ramp(m("FRACT", m("DIVIDE", m("SUBTRACT", ph, ARMS[0]), 2 * math.pi)), [(float(p), float(v)) for p, v in zip(u, _arm(ARMS[0] + u * 2 * math.pi - 1e-9 * (u == 1)))], "LINEAR")
    if not detail: arm = across(phase(f, l)); return arm, g.mix(arm, ground, CREAM)
    ring = lambda q, r, k, o, l=l: g.xyz(m("MULTIPLY", m("COSINE", q), r), m("MULTIPLY", m("SINE", q), r), m("MULTIPLY_ADD", l, k, o))          # noise in angle and size instead of right and up: alike at every size
    z = lambda v, n, o=.58: m("MULTIPLY", m("SUBTRACT", g.noise(v, 1., n, o)[0], .5), 8.)                                                  # about -1 to 1
    sway = m("MULTIPLY", _step(g, hyp(m("SUBTRACT", a, SPIKE[0]), m("SUBTRACT", b, SPIKE[1])), .2 * SPIKE[2], SPIKE[2]), MEANDER * detail); F, l_ = m("MULTIPLY_ADD", z(ring(f, 1.7, 1.7, 3.1), 3), sway, f), m("MULTIPLY_ADD", z(ring(f, 1.7, 1.7, 17.7), 3), sway, l); ph = phase(F, l_); arm = across(ph)          # the arms meander a little
    heap = lambda f, l: z(ring(f, 3.4, 3.4, 12.3, l), 5, .60); lump = heap(F, l_); sun = m("SUBTRACT", lump, heap(m("MULTIPLY_ADD", m("SINE", f), -.10, F), m("MULTIPLY_ADD", m("COSINE", f), .10, l_)))          # heaps of cloud as long as they are wide, and which of their sides looks to the sun (it stands to the right in the map)
    big, fine = z(ring(f, 1.1, 1.0, 5.2), 2), z(ring(ph, 1.9, 1.5, 1.7), 4)
    r, q = m("ARCTAN2", b, a), m("LOGARITHM", m("MAXIMUM", hyp(a, b), 1e-9), math.e)          # the lens is closed here, everything is sharp. The fine cloud is round, not drawn out with the storm's oval, so its angle and size are taken in (a, b) itself
    fray = z(ring(m("MULTIPLY_ADD", z(ring(r, 9., 9., 23.9, q), 2), .012, r), 26., 26., 47.1, m("MULTIPLY_ADD", z(ring(r, 9., 9., 71.3, q), 2), .012, q)), 4, .60)          # small torn wisps at the edges,
    def puffs(f, l): return many(g, "ADD", *(m("MULTIPLY", m("ABSOLUTE", z(ring(f, k, k, o, l), 1)), w) for k, o, w in ((11., 31.7, .60), (27., 53.3, .34), (66., 13.9, .19))))          # and on the large heaps round lumps with creases between them, in three finer sizes,
    lump2 = puffs(r, q); sun2 = m("SUBTRACT", lump2, puffs(m("MULTIPLY_ADD", m("SINE", r), -.017, r), m("MULTIPLY_ADD", m("COSINE", r), .017, q)))          # each with its light and its shaded side
    veil = clampmap(z(ring(ph, 2.3, 1.9, 9.7), 2), -.35, .75); streak = z(ring(ph, 8., 3.4, 61.3), 4)          # and in places a thin veil over them, drawn out into streaks along the arms
    end = clampmap(many(g, "ADD", l, m("MULTIPLY", big, .11), m("MULTIPLY", less, DRAIN)), math.log(END[0] / EYE), math.log(END[1] / EYE)); stay = m("MULTIPLY", m("SUBTRACT", 1., end), m("SUBTRACT", 1., less))
    torn = m("MULTIPLY", many(g, "ADD", m("MULTIPLY", fine, .20 * detail), m("MULTIPLY", lump, .40 * detail), m("MULTIPLY", m("SUBTRACT", lump2, .55), .26 * detail), m("MULTIPLY", fray, .11 * detail)), m("MULTIPLY_ADD", less, -.75, 1.))
    c = _step(g, many(g, "ADD", m("MULTIPLY", m("SUBTRACT", arm, .47), 1.5), m("MULTIPLY", big, .18), torn, m("MULTIPLY", end, -.62), m("MULTIPLY", less, -.25)), -.50, .85); c = m("MULTIPLY", c, m("MULTIPLY", m("SUBTRACT", 1., clampmap(end, .05, .95)), m("SUBTRACT", 1., less)))
    light = m("MINIMUM", m("MAXIMUM", many(g, "ADD", m("MULTIPLY", sun, .30 * detail), m("MULTIPLY", lump, .10 * detail), m("MULTIPLY", c, .22), .76), .45), 1.08); light = m("MULTIPLY", light, m("MAXIMUM", many(g, "ADD", m("MULTIPLY", many(g, "ADD", m("MULTIPLY", m("MINIMUM", m("MAXIMUM", sun2, -.5), .4), .85 * detail), m("MULTIPLY", m("MINIMUM", m("SUBTRACT", lump2, .55), .25), .32 * detail)), m("MULTIPLY_ADD", veil, -.72, 1.)), m("MULTIPLY", m("MULTIPLY", streak, veil), .10 * detail), 1.), .3))
    return c, g.mix(m("MULTIPLY", c, .95), g.v("SCALE", ground, scale=m("MULTIPLY_ADD", m("MULTIPLY_ADD", fine, .08, -.08), stay, 1.)), g.v("SCALE", g.mix(less, CREAM, SUNK), scale=light))
def many(g, op, *v):
    r = v[0]
    for x in v[1:]: r = g.m(op, r, x)
    return r
def lay(g, a, b, foot, col, detail=1.):
    """for near.py: lays it into the storm's eye. It does not fade away: it stays where it is and gets small with everything else; from 16.0 s on its light sinks, and after 17.2 s nothing of it is left"""
    m = g.m; a, b = m("SUBTRACT", a, MID[0]), m("SUBTRACT", b, MID[1]); lg = m("LOGARITHM", m("MULTIPLY", foot, _pixels() / 2560.), 10.); d = m("SQRT", m("ADD", m("POWER", m("MULTIPLY_ADD", a, 1 / AXES[0], -AT[0]), 2.), m("POWER", m("MULTIPLY_ADD", b, 1 / AXES[1], -AT[1]), 2.))); less = _step(g, lg, *(math.log10(x) for x in SINK))
    c, colour = nodes(g, a, b, detail, less=less, ground=g.mix(_step(g, lg, *(math.log10(x) for x in DEEP)), BLUE, col)); return g.mix(m("SUBTRACT", 1., _step(g, d, .28, .46)), col, colour)
def _pixels(): import bpy; r = bpy.context.scene.render; return r.resolution_x * r.resolution_percentage / 100          # foot = width of a pixel; the moments must be the same in a small and in a large picture
def _step(g, x, a, b):
    n = g.add("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); g.put(n.inputs["Value"], x); n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = a, b; return n.outputs["Result"]
def picture(t):
    """2 x 2: place in the picture (widths of the picture, right and up) -> (a, b), with the film's true mirrored rays. field and planet shrink together (3 parts in 100 a second apart), so a pattern that is fixed to the field stays on the planet too"""
    F = _film(); st, path = F.stage, F.path
    if t < 15.2: r = math.radians(path.roll(t) - path.roll(15.2)); return picture(15.2) @ np.array([[math.cos(r), -math.sin(r)], [math.sin(r), math.cos(r)]]) * (path.width("room", t) / path.width("room", 15.2))          # further in even the lens of 30 m would brake: just go on with the field
    at, look = st.room_camera(t); at, look = F.V3(at), F.V3(look); f = F.unit(look - at); Q = np.array(st.camera_matrix("room", t).to_3x3()); k = path.width("room", t) / path.distance("room", t); h = .05
    q = lambda x, y: on_globe(F, F.meet(at, F.unit(f + k * (x * Q[:, 0] + y * Q[:, 1])), t)[1]); return np.stack([(q(h, 0) - q(-h, 0)) / (2 * h), (q(0, h) - q(0, -h)) / (2 * h)], 1)
def on_globe(F, d):
    """mirrored ray -> (a, b) round the point of giant/FROM_SKIN.md, not yet round MID"""
    if not hasattr(F, "WHIRL"):
        P = F.V3(F.PLANET_DIR); side = F.unit(np.cross(P, (0, 0, 1.))); up = F.unit(np.cross(side, P)); tip = math.radians(3.); z = F.unit(up * math.cos(tip) - P * math.sin(tip) + side * .17); x = F.unit(-P - z * (-P @ z)); F.WHIRL = np.stack([x, np.cross(x, z), z])          # x = the meridian in the middle of the map, y = to the right in it, z = its north
    c = F.V3(F.PLANET_DIR) * F.PLANET_D; b = d @ c; p = F.WHIRL @ ((d * (b - math.sqrt(b * b - c @ c + F.PLANET_R ** 2)) - c) / F.PLANET_R); L, B = math.radians(32.075), math.radians(5.263)
    C, E, N = np.array([math.cos(B) * math.cos(L), math.cos(B) * math.sin(L), math.sin(B)]), np.array([-math.sin(L), math.cos(L), 0.]), np.array([-math.sin(B) * math.cos(L), -math.sin(B) * math.sin(L), math.cos(B)]); return np.array([p @ E, p @ N]) * 2 / (1 + p @ C)
def _film():
    global _F
    if "_F" not in globals():
        import importlib.util, os, sys; R = os.environ.get("PLANCK", "."); sys.path += [x for x in (f"{R}/lead", f"{R}/src") if x not in sys.path]; s = importlib.util.spec_from_file_location("skin_film_for_whirl", f"{R}/skin/film.py"); _F = importlib.util.module_from_spec(s); s.loader.exec_module(_F)
    return _F
if __name__ == "__main__":                                       # tools/b cpu skin/whirl.py       prints what near.py and the text above need
    import json, os, bpy; F = _film(); mid = lambda t: on_globe(F, F.meet(*F.ray(t), t)[1]); print("MID", [mid(t).tolist() for t in (14.2, 15., 15.6)]); out = {}
    for t in np.arange(14., 16.81, .2): J = picture(t); w = math.sqrt(abs(np.linalg.det(J))); u, z, v = np.linalg.svd(J); out[f"{t:.1f}"] = J.tolist(); print(f"{t:5.1f}  foot {F.foot(t):.2e}  width {np.linalg.norm(J[:, 0]):.5f}  J / {w:.3e} = {np.round(J / w, 4).tolist()}  squeezed {z[1] / z[0]:.3f}")
    os.makedirs(f"{F.ROOT}/out/skin", exist_ok=True); json.dump(out, open(f"{F.ROOT}/out/skin/whirl.json", "w"))
