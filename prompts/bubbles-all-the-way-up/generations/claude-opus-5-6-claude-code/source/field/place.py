"""field: haze, atom, bead, chain, the field of soap, the storm in it that is the storm of the planet. 9.4 to 15.5 s. Unit: 0.1 nanometre, our atom is the origin.

Everything hangs on one empty, "field": its z is the way the stalks point (tips up), its x points towards the side the camera stands on. turned(t) says how it lies in front of the camera: first we see the
stalks from the side, at the end we look straight down on them.
  haze()    smoke lit by the ember: a volume that only gives light, the same at every size (noise over direction and logarithm of the distance), further out it has the shape of four lobes
  near.py   the stalks. All stand in the same places, have the same beads and are moved by the same nodes (sway() + near.lean()), whatever draws them:
              until 14.05 s   meshes of real wax, from 13.5 s on their light goes over into that of the simple wax seen from far
              until 15.42 s   balls (from 15.05 s on only the top ones). Out of the dark between them rises sheet(), the storm's own colour in the planet's own light, and they shrink into it while they get finer than a pixel
  storm.py  the pattern of the planet's storm, nailed to the field
From 15.05 to 15.42 s one looks through to the planet, which shows the same thing in the same place. The changes happen at these seconds whatever the piece of film is"""
from world import *
import json, numpy as np, path, stage, near, storm
from events import WHEN
PLACE = "field"; SPP = 96; BOUNCES = 6; EXPOSURE = 0.; S = stage.smooth
PITCH, THICK, GAP = 2.85, 1.85, 4.7                                           # beads along a stalk, its radius, distance between stalks
TOP, FOOT, HEAD, HEAD_R = 2 * PITCH + THICK * .97, -4 * PITCH, -4 * PITCH - 2.7, 2.9      # our atom is the third bead from the tip
LOW = HEAD - HEAD_R; LONG = TOP - LOW
SUN_AT = Vector((-.74, .50, .46)).normalized()                                # in the frame of the field: low, from behind and from the side
GUSTS = [(WHEN["gust_1"], 205., 55., 170.)]                                      # when it passes the middle, direction in the field (degrees), width, speed. After it the great storm: storm.py
LIT = lambda t: S(t, 12.55, 13.5)                                             # the light of the evening, before that there is only the ember
CALM = lambda t: 1 - .25 * S(t, 13.3, 13.6) * (1 - S(t, 13.75, 14.3))         # the evening is held back a little while the wax is at its brightest, so that the light does not swell and fall again
CLOSE = lambda t: S(t, 12.2, 12.9)                                            # haze -> wax
BALLS, TOPS = 14.05, 15.05                                                    # meshes -> balls -> only the top balls
RISE = (14.3, 15.1)                                                           # the sheet comes up between them
FINE = (14.95, 15.36)                                                         # while the balls get smaller than a pixel they sink into the sheet

# ---------------------------------------------------------------- small helpers
def n4(g, v, w, scale=1., detail=1., rough=.5):
    x = g.add("ShaderNodeTexNoise", noise_dimensions="4D")
    for k, q in (("Vector", v), ("W", w), ("Scale", scale), ("Detail", detail), ("Roughness", rough)): g.put(x.inputs[k], q)
    return x.outputs[0], x.outputs[1]
def step(g, v, a, b, lo=0., hi=1., mode="SMOOTHSTEP"):
    x = g.add("ShaderNodeMapRange", interpolation_type=mode)
    for i, q in enumerate((v, a, b, lo, hi)): g.put(x.inputs[i], q)
    return x.outputs[0]
def link(o, dad=None):
    st_ = bpy.context.scene; st_.collection.objects.link(o)
    if dad: o.parent = dad
    return o
def hide(st, o, t):
    """not there before t"""
    if st.t0 < t: n = round(t * st.fps); o.hide_render = True; o.keyframe_insert("hide_render", frame=n - 1); o.hide_render = False; o.keyframe_insert("hide_render", frame=n)
def only(st, things, a, b):
    """there from a to b (seconds)"""
    n, m = round(a * st.fps), round(b * st.fps)
    for o in things:
        if st.t0 < a: o.hide_render = True; o.keyframe_insert("hide_render", frame=n - 1); o.hide_render = False; o.keyframe_insert("hide_render", frame=n)
        if st.t1 > b: o.hide_render = False; o.keyframe_insert("hide_render", frame=m - 1); o.hide_render = True; o.keyframe_insert("hide_render", frame=m)
def layer(st):
    c = st.cam.data; D = c.dof.focus_distance; return "back" if c.clip_start > .5 * D else ("front" if c.clip_end < 2 * D else "all")

# ---------------------------------------------------------------- how the field lies in front of the camera
def _frames():
    r = math.radians(path.roll(13.1)); right, up = Vector((math.cos(r), 0, math.sin(r))), Vector((-math.sin(r), 0, math.cos(r))); a = math.radians(90 + 20); w = right * math.cos(a) + up * math.sin(a)      # on the picture the stalks lean 20 degrees to the left
    c, th = Vector((0, -1, 0)), math.radians(57); n = c * math.cos(th) + w * math.sin(th); x = c * math.sin(th) - w * math.cos(th); A = Matrix((x, n.cross(x), n)).transposed()
    m = stage.camera_matrix(PLACE, 15.5).translation.normalized()                             # at the end we look straight down on the tips: then the picture of the field and that of the planet shrink alike, up to the corners
    return A.to_quaternion(), (n.rotation_difference(m).to_matrix() @ A).to_quaternion()
QA, QB = _frames()
def turned(t):
    u = min(max((t - 12.75) / 2.75, 0), 1); return QA.slerp(QB, u * u * u * (u * (6 * u - 15) + 10))
def frame(st):
    e = link(bpy.data.objects.new("field", None)); e.rotation_mode = "QUATERNION"; st.key(e, "rotation_quaternion", turned); return e
def seen(q, t, m=1.12):
    """which points (field frame) are inside the picture at t"""
    M = stage.camera_matrix(PLACE, t).inverted() @ turned(t).to_matrix().to_4x4(); M = np.array(M); p = q @ M[:3, :3].T + M[:3, 3]; z = -p[:, 2]; k = .5 * 36 / path.lens(t); pad = 9.
    return (z > -pad) & (np.abs(p[:, 0]) < k * m * np.maximum(z, 0) + pad) & (np.abs(p[:, 1]) < k * m * 9 / 16 * np.maximum(z, 0) + pad)

# ---------------------------------------------------------------- the stalks: where they stand, how they move
OPENING = (14.2, 0., 13.6, 7.4)                                                # middle and half axes
def make_room(a):
    c, e = np.array(OPENING[:2]), np.array(OPENING[2:]); home = np.hypot(*a.T) > 56; v = (a - c) / e; r = np.linalg.norm(v, axis=1, keepdims=True) + 1e-6; b = c + v / r * np.sqrt(r ** 2 + 1) * e; b[0] = 0; b[home] = a[home]
    for it in range(400):
        d = b[:, None] - b[None]; l = np.sqrt((d * d).sum(2)) + np.eye(len(b)) * 99; f = (np.clip(4.45 - l, 0, None) / l)[:, :, None] * d; m = f.sum(1) * .28; v = (b - c) / e; r = np.linalg.norm(v, axis=1, keepdims=True); m += np.clip(1.0 - r, 0, None) * v / (r + 1e-6) * e * .5; m[0] = 0; m[home] = 0; b += m
    return b
def roots(st, t0, t1):
    """-> closed (N, 2), opened (N, 2). The first one is ours, at 0, 0"""
    D = path.distance(PLACE, t1); R = max(80., 1.05 * D + 60) if t1 > 14.3 else max(80., 2.4 * D + 40); n = int(R / GAP) + 2; i, j = np.meshgrid(np.arange(-n, n + 1), np.arange(-n, n + 1)); q = np.c_[(i + .5 * (j % 2)).ravel() * GAP, j.ravel() * GAP * .866].astype(np.float64)
    q = q[np.hypot(*q.T) < R]; q = q[np.argsort(np.hypot(*q.T), kind="stable")]; h = np.abs(np.sin(q @ np.array([[12.9898, 39.346], [78.233, 11.135]])) * 43758.5453) % 1; q[1:] += (h[1:] - .5) * .30 * GAP          # every stalk keeps its place, whatever the piece
    keep = np.hypot(*q.T) < (80 if t0 < 14.6 else 0)
    for t in np.linspace(t0, t1, 9): keep |= seen(np.c_[q, np.full(len(q), TOP)].astype(np.float64), t)
    keep[0] = True; q = q[keep]; o = q.copy()
    if t0 < 14.5:                                                             # the opening: push everybody out of an egg in front of our stalk, then let them find room again. Always the same, so it is kept in a file
        k = np.hypot(*q.T) < 62; a = q[k].copy(); f = f"{ROOT}/out/field/opening_{abs(hash((round(GAP, 3), OPENING, len(a)))) % 10 ** 9}.npy"
        if not os.path.exists(f): os.makedirs(os.path.dirname(f), exist_ok=True); np.save(f"{f[:-4]}_{os.getpid()}.npy", make_room(a)); os.replace(f"{f[:-4]}_{os.getpid()}.npy", f)
        o[k] = np.load(f)
    return q, o
def noise2(g, q, w, scale, amp):
    _, c = n4(g, g.v("SCALE", q, scale=scale), w); return g.v("SCALE", g.v("SUBTRACT", c, (.5, .5, .5)), scale=amp)
def sway(g, q, t):
    """how far the tip of a stalk standing at q is pushed at time t (vector in the plane of the field)"""
    q = g.v("MULTIPLY", q, (1, 1, 0)); s = g.v("ADD", noise2(g, q, g.m("MULTIPLY", t, 1.7), .19, 3.4), noise2(g, q, g.m("MULTIPLY_ADD", t, .8, 5.), .021, step(g, t, 14.0, 14.8, 11., 4.)))
    for k, (tk, deg, lam, v) in enumerate(GUSTS):
        d = (math.cos(math.radians(deg)), math.sin(math.radians(deg)), 0); f, _ = n4(g, g.v("SCALE", q, scale=.5 / lam), 3.3 * k + 1.7, 1., 2.)
        x = g.m("DIVIDE", g.m("SUBTRACT", g.m("MULTIPLY", g.m("SUBTRACT", t, tk), v), g.v("DOT_PRODUCT", q, d)), lam); x = g.m("ADD", x, g.m("MULTIPLY", g.m("SUBTRACT", f, .5), 3.2)); x = g.m("MINIMUM", g.m("MAXIMUM", x, -1.), 14.)
        e = g.m("MULTIPLY", step(g, x, -.15, .5), g.m("EXPONENT", g.m("MULTIPLY", x, -.62))); e = g.m("MULTIPLY", e, g.m("MULTIPLY_ADD", g.m("SINE", g.m("MULTIPLY", x, 5.)), .38, 1.)); v_ = g.add("ShaderNodeVectorMath", operation="SCALE"); v_.inputs[0].default_value = d; g.put(v_.inputs["Scale"], g.m("MULTIPLY", e, step(g, t, tk + .45, tk + 1.15, 12., 0.))); s = g.v("ADD", s, v_.outputs[0])
    if STORM: s = g.v("ADD", s, storm.push(g, q, t, storm.matrix(turned)))
    return g.v("MULTIPLY", s, (1, 1, 0))
STORM = []                                                                     # not empty when this piece of film reaches the storm
def catch(g, s, base):
    """how the tips catch the light when they lean by s: pale towards the light, copper away from it, slate to the side"""
    h = SUN_AT.xy.normalized(); a, b = g.m("MULTIPLY", g.v("DOT_PRODUCT", s, (h.x, h.y, 0)), -.1), g.m("MULTIPLY", g.v("DOT_PRODUCT", s, (-h.y, h.x, 0)), .1); c = g.mix(step(g, a, -.1, -1.1), base, (.62, .33, .13)); c = g.mix(step(g, b, .25, 1.3, 0., .75), c, (.42, .46, .50)); c = g.mix(step(g, a, .2, 1.2, 0., .6), c, (.93, .88, .76)); return g.v("SCALE", c, scale=g.m("MAXIMUM", g.m("MULTIPLY_ADD", a, .42, 1.), .25))
def tinted(g, st, e, push, base):
    """wax as the wind shows it, then the colours of the storm"""
    c = catch(g, push, base)
    if not STORM: return c
    col, k = storm.colour(g, st, g.add("ShaderNodeTexCoord", object=e).outputs["Object"], storm.matrix(turned)); return g.mix(k, c, col)
# ---------------------------------------------------------------- what things are made of
THROUGH = lambda t: S(t, 15.05, 15.42)                                          # from here on one looks through to the planet, which shows the same storm in the same place
def see_through(g, st, s):
    """a hole in the picture, not glass: what lies behind it in the field does not show either"""
    if st.t1 <= 15.05 or not THROUGH(15.3): return s
    w = g.add("ShaderNodeMixShader"); g.put(w.inputs[0], st.value(g.t, THROUGH)); g.l.new(s, w.inputs[1]); g.l.new(g.shader("ShaderNodeHoldout"), w.inputs[2]); return w.outputs[0]
LIGHT = dict(A=(.33, .34, .36), B=(0., 0., 0.), beads=(1., 1., 1.))
_f = f"{ROOT}/field/planet.json"
if os.path.exists(_f): LIGHT.update(json.load(open(_f)))                       # measured by field/try/match.py: light of the planet = A * colour + B, and what makes the beads as bright as that
WAXY = (1.27, 1.32, 1.20)                                                      # measured at 13.7 s: what the simple wax needs to be as bright as the real one (and near.GLOW). It goes away slowly, no longer needed when the storm is there
gain = lambda i, t: 1 + (WAXY[i] - 1) * (1 - S(t, *near.DIM)) + (LIGHT["beads"][i] - 1) * S(t, 14.3, 14.88)
def sheet(st, e):
    """all that is finer than a pixel: the storm itself, in the planet's own light. As long as the balls are large it is the deep shade between them"""
    m, g = material("sheet"); col, k = storm.colour(g, st, g.add("ShaderNodeTexCoord", object=e).outputs["Object"], storm.matrix(turned)); col = g.v("ADD", g.v("MULTIPLY", g.mix(k, (.70, .57, .38), col), LIGHT["A"]), LIGHT["B"]); g.out(see_through(g, st, g.shader("ShaderNodeEmission", Color=col, Strength=st.value(g.t, DEEP)))); m.cycles.emission_sampling = "NONE"; return m
DEEP = lambda t: S(t, 14.3, 15.25)
def plane(name, e, z, half, m):
    me = bpy.data.meshes.new(name); me.from_pydata([(-half, -half, z), (half, -half, z), (half, half, z), (-half, half, z)], [], [(0, 1, 2, 3)]); me.materials.append(m); return link(bpy.data.objects.new(name, me), e)

# ---------------------------------------------------------------- haze and ember
def lobes():
    """the four ways the atom reaches out: two along the stalk (they become the bonds), two across. Field frame"""
    return [Vector(v).normalized() for v in ((.50, .0, .86), (.50, .0, -.86), (-.42, .90, .0), (-.42, -.90, .0))]
HAZE = dict(amp=.13, fall=1.65, thin=32., lo=.52, hi=.72, cell=2.1, floor=.05, lobe=.17, edge=0.)          # edge=1.6: NOT TESTED YET, a test word. The smoke then ends inside our own bead (it begins at 1.8). A ray that starts within the shell of the smoke carries it along, 256 steps each time: probably why 12.0 to 12.9 s costs three times as much
def haze(st, e):
    """smoke lit by the ember. Direction and logarithm of the distance are its coordinates, so it looks alike at every size and streams past while we fall back"""
    h = HAZE; side = layer(st); m, g = material("haze"); p = g.add("ShaderNodeTexCoord", object=e).outputs["Object"]; r = g.m("MAXIMUM", g.v("LENGTH", p), 1e-7); d = g.v("SCALE", p, scale=g.m("DIVIDE", 1., r)); l = g.m("LOGARITHM", r, math.e); t = st.value(g.t, lambda t: t)
    w = g.m("MULTIPLY_ADD", t, .22, l); f, c = n4(g, d, w, 1.35, 1.); wp = g.v("SCALE", g.v("SUBTRACT", c, (.5, .5, .5)), scale=1.5); d1, w1 = g.v("ADD", d, wp), g.m("ADD", w, g.m("MULTIPLY", g.m("SUBTRACT", f, .5), 1.2))
    a, _ = n4(g, d1, w1, h["cell"], 3., .52); veil = g.m("POWER", g.m("SUBTRACT", 1., g.m("MULTIPLY", g.m("ABSOLUTE", g.m("SUBTRACT", a, .5)), 2.)), h["thin"]); b, _ = n4(g, d, g.m("MULTIPLY_ADD", w, .8, 11.), 1.2, 1.); smoke = g.m("MULTIPLY", step(g, b, h["lo"], h["hi"], .015, 1.), g.m("MULTIPLY_ADD", veil, 1.6, h["floor"]))
    s = 0.
    for v in lobes(): s = g.m("ADD", s, g.m("POWER", g.m("MAXIMUM", g.v("DOT_PRODUCT", d, tuple(v)), 0.), 5.))
    breath = st.value(g.t, lambda t: 1.62 * (1 + .055 * math.sin(2 * math.pi * 1.05 * t))); u = g.m("DIVIDE", r, g.m("MULTIPLY", breath, g.m("POWER", g.m("ADD", s, .01), .5))); body = step(g, u, .12, 1.15, 1., 0.); body = g.m("MULTIPLY", body, body); body = g.m("MULTIPLY", body, step(g, r, .75 * h["edge"], h["edge"], 1., 0.)) if h["edge"] else body; inside = step(g, r, .12, .45, 1., 0.); soft = g.m("MULTIPLY", g.m("MULTIPLY", body, g.m("POWER", g.m("MAXIMUM", g.m("DIVIDE", r, .3), 1.), .75)), g.m("MULTIPLY_ADD", smoke, .55, h["lobe"])); k = g.m("ADD", g.m("MULTIPLY", inside, smoke), g.m("MULTIPLY", g.m("SUBTRACT", 1., inside), soft))
    fall = h["fall"]; amp = st.value(g.t, lambda t: h["amp"] * path.distance(PLACE, min(t, 11.75)) ** (fall - 1) * S(t, 9.37, 9.74) * (1.02 + .18 * S(t, 10.2, 11.2) + 1.9 * S(t, 11.2, 11.9)) * (1 - S(t, 12.3, 12.9))); far = st.value(g.t, lambda t: path.distance(PLACE, t)); q = g.m("MULTIPLY", g.m("MULTIPLY", k, amp), g.m("POWER", g.m("ADD", r, g.m("MULTIPLY", far, .012)), -fall)); tone = g.mix(step(g, g.m("DIVIDE", r, far), .02, .5), (1., .50, .20), (.80, .64, .50))
    if side != "all": zd = g.m("DIVIDE", g.add("ShaderNodeCameraData").outputs["View Z Depth"], far); q = g.m("MULTIPLY", q, g.m("GREATER_THAN", zd, 1.) if side == "back" else g.m("LESS_THAN", zd, 1.))
    g.out(vol=g.shader("ShaderNodeEmission", Color=tone, Strength=q)); m.cycles.emission_sampling = "NONE"; m.cycles.volume_step_rate = h.get("step", .7)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.); o = bpy.context.object; o.name = "haze"; o.data.materials.append(m); st.key(o, "scale", lambda t: (min(2.2 * path.distance(PLACE, t), h["edge"] + .02 if h["edge"] else 2.6),) * 3); o.visible_shadow = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False          # only for the eye: the candle lights the wax
    # visible_shadow:         # without this its shell keeps the candle in as soon as the haze is gone: everything round our stalk went dark at 12.9 s
    if st.t1 > 12.9: n = round(12.9 * st.fps); o.hide_render = False; o.keyframe_insert("hide_render", frame=n - 1); o.hide_render = True; o.keyframe_insert("hide_render", frame=n)
    if side == "front": st.key(st.cam.data, "clip_end", lambda t: path.distance(PLACE, t) * 1e5)          # smoke whose far side lies behind the end of the camera's sight is not added up at all. The mask above already keeps to the front
    return o
def ember(st, e):
    """a candle seen from far away. The nucleus itself is made by core until it is a few pixels wide"""
    m, g = material("ember"); g.out(g.shader("ShaderNodeEmission", Color=(1., .50, .18), Strength=st.value(g.t, lambda t: 14. * S(t, 10.8, 11.25) * (1 - S(t, 12.25, 12.6))))); m.cycles.emission_sampling = "NONE"; bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.); o = bpy.context.object; o.name = "ember"; o.data.materials.append(m); o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons)); hide(st, o, 10.8); st.key(o, "scale", lambda t: (max(2e-4, .0011 * path.width(PLACE, t)),) * 3); return o

def build(st, **kw):
    global THROUGH, DEEP; on = lambda k: kw.get(k, "1") != "0"
    if not on("through"): THROUGH = lambda t: 0.                               # tests: our own picture alone, to compare it with the planet
    if "shift" in kw: storm.SHIFT[:] = [float(x) for x in kw["shift"].split(",")]
    if "raw" in kw: LIGHT.update(A=(1., 1., 1.), B=(0., 0., 0.), beads=(1., 1., 1.)); DEEP = lambda t: float(kw["raw"])          # field/try/match.py: raw=1 the bare colours, raw=0 the balls over black
    HAZE.update({k: float(v) for k, v in kw.items() if k in HAZE or k == "step"}); sc = st.scene; c = sc.cycles; c.volume_biased = True; c.volume_max_steps = 256; sc.cycles_curves.shape = "THICK"; sc.cycles_curves.subdivisions = 3; t0, t1 = st.t0, st.t1; e = frame(st)
    side = layer(st)
    if t0 < 12.9 and on("haze"): haze(st, e)
    if t0 < 12.8 and on("ember") and side != "front": ember(st, e)
    if t1 <= 12.01 or t0 >= 15.5: return                                      # after that only the planet is left
    STORM[:] = [1] if t1 > storm.BLOW[0] else []
    # light: a low sun behind the field and a cool evening sky. Both come up while the ember fades
    l = bpy.data.lights.new("evening", "SUN"); l.color = (1., .87, .68); l.angle = math.radians(6); o = link(bpy.data.objects.new("evening", l), e); o.rotation_euler = (-SUN_AT).to_track_quat("-Z", "Y").to_euler(); st.key(l, "energy", lambda t: float(kw.get("sun", 5.4)) * LIT(t) * CALM(t))
    b = sc.world.node_tree.nodes["Background"]; b.inputs[0].default_value = (.36, .43, .55, 1); st.key(b.inputs[1], "default_value", lambda t: float(kw.get("sky", .28)) * LIT(t) * CALM(t)); sc.world.cycles_visibility.camera = False
    if t0 < 13.9: l = bpy.data.lights.new("candle", "POINT"); l.color = (1., .50, .20); l.shadow_soft_size = 1.; link(bpy.data.objects.new("candle", l)); st.key(l, "energy", lambda t: (60. * S(t, 12., 12.36) + 30. * S(t, 12.2, 12.6) + 420. * S(t, 12.6, 13.0)) * (1 - S(t, 13.0, 13.8)))
    if t0 < 14.2 and on("lamp"): l = bpy.data.lights.new("in the opening", "AREA"); l.shape = "DISK"; l.size = 7.; l.color = (1., .86, .68); o = link(bpy.data.objects.new("in the opening", l), e); at = Vector([float(x) for x in kw.get("lampat", "15,-1.5,12").split(",")]); o.location = at; o.rotation_euler = (Vector((0, 0, 0)) - at).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = False; st.key(l, "energy", lambda t: float(kw.get("lampw", 250.)) * S(t, 12.9, 13.35) * (1 - S(t, 13.6, 14.15)))
    paint = lambda g, push, base: tinted(g, st, e, push, base); glass = lambda g, sh: see_through(g, st, sh)
    if on("only") and kw.get("only") == "sheet": s = plane("sheet", e, TOP - 2.3, 6 * path.distance(PLACE, t1), sheet(st, e)); return
    if t0 < BALLS:                                                             # from near: real wax, meshes
        q, o = roots(st, max(t0, 12.0), min(t1, BALLS)); glow = lambda t: float(kw.get("glow", .62)) * S(t, 11.9, 12.7) * (1 - S(t, 12.75, 13.35)); tau = lambda t: 0. if t < 12.0 else .06 * S(t, 12.0, 12.3) * math.exp(6.2 * S(t, 12.25, 12.95))
        x = near.build(st, e, q, o, turned, sway, paint, gain, n4, step, link, glow, tau, kw); only(st, x, 12.0, BALLS); own = x[0]; n = round(13.3 * st.fps); own.visible_shadow = st.t0 >= 13.3          # the candle burns inside our own bead: until then our stalk throws no shadow, afterwards its shadow fades in (near.wax)
        if st.t0 < 13.3 < st.t1: own.visible_shadow = False; own.keyframe_insert("visible_shadow", frame=n - 1); own.visible_shadow = True; own.keyframe_insert("visible_shadow", frame=n)
    if t0 < TOPS: m, g = material("deep"); g.out(g.shader("ShaderNodeBsdfDiffuse", Color=(.012, .014, .013))); only(st, [plane("deep", e, near.LOW - 2.5, 6 * path.distance(PLACE, min(t1, TOPS)) + 300, m)], 0., TOPS)
    for a, b, n in ((BALLS, TOPS, 5), (TOPS, 15.5, 1)):
        if t0 >= min(b, FINE[1]) or t1 <= a: continue
        q, o = roots(st, max(t0, a), min(t1, b, FINE[1])); print(f"balls {len(q)} x {2 * n - 1}", flush=True); T = near.lean(sway, n4, step, near.standing(f"roots {n}", q, o, link)); x = near.beads(q, n, link, e, T, near.far_wax(f"wax {n}", st, paint, gain, glass)); t1 > FINE[0] and sink(x); only(st, [x], a, b)
    if t1 > RISE[0]:
        x = plane("sheet", e, 0., 6 * path.distance(PLACE, t1), sheet(st, e)); x.visible_shadow = x.visible_diffuse = x.visible_glossy = False; st.key(x, "location", lambda t: -9. + (TOP - 2.3 + 9.) * S(t, *RISE), index=2); only(st, [x], RISE[0], 99.)
def sink(o):
    T = bpy.data.node_groups.new("sink", "GeometryNodeTree"); [T.interface.new_socket("Geometry", in_out=d, socket_type="NodeSocketGeometry") for d in ("INPUT", "OUTPUT")]; g = G(T); a, b = g.add("NodeGroupInput"), g.add("NodeGroupOutput"); x = g.add("GeometryNodeSetPointRadius"); g.l.new(a.outputs[0], x.inputs[0]); g.put(x.inputs["Radius"], g.m("MULTIPLY", g.add("GeometryNodeInputRadius").outputs[0], step(g, g.add("GeometryNodeInputSceneTime").outputs["Seconds"], *FINE, 1., 0.))); g.l.new(x.outputs[0], b.inputs[0]); o.modifiers.new("sink", "NODES").node_group = T
