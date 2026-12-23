"""The small living and drifting things. Inside Blender, with the project folder and src on sys.path:

    from air import api as air
    air.load()                                  once, after the land
    air.set_time(t, eye)                        before every frame: puts everything where the eye sees it at film second t (each thing as late as its own distance says)

It makes a few objects called "air ...". Their shadows are cast by hidden doubles standing where the shadow says the thing was.
Turn on Cycles motion blur (scene.render.use_motion_blur, shutter .5, 30 fps): every point carries its own speed, so wings and paths blur by themselves without extra frames.
set_time(t, eye, width=1920, lens=18, shutter=.5, move=None): width and lens of the picture (threads never get thinner than the picture can hold), move = the eye's own speed in m/s if you know it."""
import math, pathlib, sys
import bpy, numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent
for q in (str(ROOT / "src"), str(ROOT), str(ROOT / "air")):
    if q not in sys.path: sys.path.insert(0, q)
import world, slowlight as SL
import flight as L, forms as F, crew as W, drift as D, herd as H, life as Z, beasts as B      # herd.ON: whether the giants' company is in the film
TAU, C = 2 * math.pi, world.C
TOSUN = -L.SUN; ESUN = np.array([5.2, 4.6, 3.72])                                                          # what reaches a small thing here: straight sun,
ESHADE, EBOUNCE = np.array([.16, .24, .33]), np.array([.47, .32, .19])                                      # the sky alone where it is in shade, and what the sunlit clay round it throws up as well where the sun reaches (measured: tex/sky.exr with look.FILL, and finished raws)
now = None
try: import clouds as CL; CLOUD = np.load(ROOT / "tex" / "clouds.npz")["m"].astype("f4")
except Exception as x: CL = CLOUD = None; print("air: no cloud shade:", repr(x))
def clear(P):
    """How much of the sun the clouds let through at points (..., 3): the same picture that src/clouds.py hangs over the land."""
    P = np.asarray(P, float)
    if CLOUD is None: return np.ones(P.shape[:-1])
    q = P[..., :2] + CL.LEAN * (P[..., 2:3] - CL.FLOOR); x, y = np.clip((q[..., 0] - CL.X0) / CL.STEP, 0, CLOUD.shape[1] - 1.001), np.clip((q[..., 1] - CL.Y0) / CL.STEP, 0, CLOUD.shape[0] - 1.001); i, j = x.astype(int), y.astype(int); u, v = x - i, y - j; return (CLOUD[j, i] * (1 - u) + CLOUD[j, i + 1] * u) * (1 - v) + (CLOUD[j + 1, i] * (1 - u) + CLOUD[j + 1, i + 1] * u) * v

# ------------------------------------------------------------------------------------------------ materials
def body_material():
    m = bpy.data.materials.new("air body"); m.use_nodes = True; m.node_tree.nodes.clear(); k = SL.Nodes(m.node_tree); out = k.new("ShaderNodeOutputMaterial"); M, S = k.m, k.step; ca = k.new("ShaderNodeAttribute", attribute_name="col", attribute_type="GEOMETRY"); col, solid = ca.outputs["Color"], ca.outputs["Alpha"]; thin, rough, silk = k.sep(k.attr("make", "Vector")); u, v, kind = k.sep(k.attr("pat", "Vector")); rest = k.attr("rest", "Vector")
    is_ = lambda n: M("COMPARE", kind, float(n), .1); tri = lambda x: M("MULTIPLY", M("ABSOLUTE", M("SUBTRACT", M("FRACT", x), .5)), 2.0)                       # tri: 1 on a rib, 0 halfway between two
    n1 = k.noise(rest, 420, 4, .6); n2 = k.noise(rest, 1500, 3, .6); fur = k.noise(k.v("MULTIPLY", rest, (2600, 420, 1700)), 1.0, 3, .65); hairy = is_(5); skirt = M("ADD", M("MULTIPLY", S(tri(v), .84, .97), .9), M("MULTIPLY", S(tri(M("ADD", M("MULTIPLY", v, 3.0), M("MULTIPLY", n1, .5))), .86, 1.0), M("MULTIPLY", S(u, .25, .6), .45)))
    fan = M("ADD", M("MULTIPLY", v, M("SUBTRACT", 7.0, M("MULTIPLY", u, 2.5))), M("MULTIPLY", u, 2.6)); blade = M("MULTIPLY", S(tri(M("ADD", fan, M("MULTIPLY", n1, .25))), .82, .98), .8); sail = M("ADD", M("MULTIPLY", S(tri(v), .86, .98), .9), M("MULTIPLY", S(tri(M("ADD", M("MULTIPLY", u, 6.0), M("MULTIPLY", n1, .8))), .88, 1.0), .35))
    rib = M("ADD", M("ADD", M("MULTIPLY", skirt, M("ADD", is_(1), is_(4))), M("MULTIPLY", blade, is_(2))), M("MULTIPLY", sail, is_(3))); vn = k.noise(k.v("ADD", k.xyz(M("MULTIPLY", v, 1.7), M("MULTIPLY", u, 3.2), 0.0), rest), 2.1, 3, .55); vein = M("MULTIPLY", M("MULTIPLY", S(M("ABSOLUTE", M("SUBTRACT", vn, .5)), .030, .004), is_(4)), S(u, .10, .35)); rib = M("MINIMUM", M("MAXIMUM", rib, M("MULTIPLY", vein, .75)), 1.0); dash = M("MULTIPLY", M("MULTIPLY", S(M("ABSOLUTE", M("SUBTRACT", u, .80)), .035, .015), S(tri(M("MULTIPLY", v, 1.0)), .55, .35)), is_(1))
    c = k.mix(M("MULTIPLY", rib, .72), col, k.v("MULTIPLY", col, (.30, .24, .22))); c = k.mix(M("MULTIPLY", dash, .55), c, (.55, .47, .38, 1)); c = k.v("MULTIPLY", c, k.mix(n1, (.72, .72, .74, 1), (1.28, 1.26, 1.22, 1))); c = k.mix(M("MULTIPLY", S(n2, .56, .70), M("MULTIPLY", M("SUBTRACT", 1.0, M("MAXIMUM", thin, M("MULTIPLY", hairy, .75))), .28)), c, (.42, .35, .27, 1)); c = k.mix(M("MULTIPLY", hairy, .75), c, k.v("MULTIPLY", c, k.mix(S(fur, .30, .70), (.42, .40, .42, 1), (1.62, 1.56, 1.46, 1))))                                          # clay dust caught on the body
    al = M("MINIMUM", M("ADD", solid, M("MULTIPLY", M("SUBTRACT", 1.0, solid), M("ADD", M("MULTIPLY", rib, .75), M("MULTIPLY", dash, .4)))), 1.0)
    bp = k.new("ShaderNodeBump"); k.put(bp.inputs["Height"], M("ADD", M("ADD", M("MULTIPLY", n1, .5), M("MULTIPLY", n2, .5)), M("MULTIPLY", M("MULTIPLY", fur, hairy), 2.2))); bp.inputs["Distance"].default_value = .0004; bp.inputs["Strength"].default_value = .5
    b = k.new("ShaderNodeBsdfPrincipled"); k.put(b.inputs["Base Color"], c); k.put(b.inputs["Roughness"], rough); k.put(b.inputs["Sheen Weight"], silk); b.inputs["Sheen Roughness"].default_value = .4; b.inputs["Specular IOR Level"].default_value = .4; k.put(b.inputs["Normal"], bp.outputs[0])
    t = k.new("ShaderNodeBsdfTranslucent"); k.put(t.inputs[0], k.v("MULTIPLY", c, (1.12, 1.0, .86))); x = k.new("ShaderNodeMixShader"); k.put(x.inputs[0], M("MULTIPLY", thin, .55)); k.put(x.inputs[1], b.outputs[0]); k.put(x.inputs[2], t.outputs[0]); tr = k.new("ShaderNodeBsdfTransparent"); y = k.new("ShaderNodeMixShader"); k.put(y.inputs[0], al); k.put(y.inputs[1], tr.outputs[0]); k.put(y.inputs[2], x.outputs[0]); k.put(out.inputs["Surface"], y.outputs[0]); return m
def _free(k, rc):
    """1 where the ray to the sun gets away. A see-through thing often meets itself first: that does not count."""
    return k.m("SUBTRACT", 1.0, k.m("MULTIPLY", rc.outputs["Is Hit"], k.m("SUBTRACT", 1.0, rc.outputs["Self Hit"])))
def light_material():
    """For threads and specks smaller than a pixel: their light is worked out here (sun on them or not is asked with one ray), so they carry no grain and cannot flicker."""
    m = bpy.data.materials.new("air speck"); m.use_nodes = True; m.node_tree.nodes.clear(); m.cycles.emission_sampling = "NONE"; k = SL.Nodes(m.node_tree); out = k.new("ShaderNodeOutputMaterial"); M = k.m; ca = k.new("ShaderNodeAttribute", attribute_name="lit", attribute_type="GEOMETRY"); lit, al = ca.outputs["Color"], ca.outputs["Alpha"]; dim = k.attr("dim"); q = k.attr("pat", "Vector"); x, y, kind = k.sep(q)
    rc = k.new("ShaderNodeRaycast"); k.put(rc.inputs["Position"], k.new("ShaderNodeNewGeometry").outputs["Position"]); k.put(rc.inputs["Direction"], tuple(TOSUN)); rc.inputs["Length"].default_value = 45; e = k.v("ADD", k.v("SCALE", lit, scale=_free(k, rc)), dim)
    r2 = M("ADD", M("MULTIPLY", x, x), M("MULTIPLY", M("MULTIPLY", y, y), kind)); w = M("MAXIMUM", M("SUBTRACT", 1.0, r2), 0.0); w = M("MULTIPLY", w, k.new("ShaderNodeMix", data_type="FLOAT").outputs[0]) if False else M("POWER", w, M("ADD", 1.0, kind)); a = M("MULTIPLY", w, al)
    em = k.new("ShaderNodeEmission"); k.put(em.inputs[0], e); tr = k.new("ShaderNodeBsdfTransparent"); mx = k.new("ShaderNodeMixShader"); k.put(mx.inputs[0], a); k.put(mx.inputs[1], tr.outputs[0]); k.put(mx.inputs[2], em.outputs[0]); k.put(out.inputs["Surface"], mx.outputs[0]); return m

def _light(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); m.cycles.emission_sampling = "NONE"; k = SL.Nodes(m.node_tree); out = k.new("ShaderNodeOutputMaterial"); ca = k.new("ShaderNodeAttribute", attribute_name="lit", attribute_type="GEOMETRY"); g = k.new("ShaderNodeNewGeometry").outputs; rc = k.new("ShaderNodeRaycast"); k.put(rc.inputs["Position"], g["Position"]); k.put(rc.inputs["Direction"], tuple(TOSUN)); rc.inputs["Length"].default_value = 45; e = k.v("ADD", k.v("SCALE", ca.outputs["Color"], scale=_free(k, rc)), k.attr("dim")); return m, k, out, ca.outputs["Alpha"], e, g
def _glow(k, out, e, a): em = k.new("ShaderNodeEmission"); k.put(em.inputs[0], e); tr = k.new("ShaderNodeBsdfTransparent"); mx = k.new("ShaderNodeMixShader"); k.put(mx.inputs[0], a); k.put(mx.inputs[1], tr.outputs[0]); k.put(mx.inputs[2], em.outputs[0]); k.put(out.inputs["Surface"], mx.outputs[0])
def small_material():
    """Little flyers a few pixels large: one small body and the faint blur of its wings on one square."""
    m, k, out, al, e, _ = _light("air small"); M, S = k.m, k.step; x, y, _k = k.sep(k.attr("pat", "Vector")); ax = M("ABSOLUTE", x); el = lambda cx, cy, rx, ry, q: M("ADD", M("POWER", M("DIVIDE", M("SUBTRACT", q, cx), rx), 2.0), M("POWER", M("DIVIDE", M("SUBTRACT", y, cy), ry), 2.0)); body = S(el(0.0, -.05, .19, .60, ax), 1.25, .55); wing = M("MULTIPLY", S(el(.40, .12, .52, .34, ax), 1.1, .20), .26); a = M("MULTIPLY", M("MAXIMUM", body, wing), al); _glow(k, out, k.v("SCALE", e, scale=M("SUBTRACT", 1.0, M("MULTIPLY", body, .62))), a); return m
def soft_material():
    """Dust, breath and vapour: a soft torn cloudlet on a square that faces us. Its light and shade are worked out in drift.py; what it takes away from the light behind it goes by "adds" (1: nothing, it only adds light); it thins out towards the ground ("high": metres above it), so the square never cuts a line into the clay."""
    m = bpy.data.materials.new("air soft"); m.use_nodes = True; m.node_tree.nodes.clear(); m.cycles.emission_sampling = "NONE"; k = SL.Nodes(m.node_tree); out = k.new("ShaderNodeOutputMaterial"); M, S = k.m, k.step; ca = k.new("ShaderNodeAttribute", attribute_name="lit", attribute_type="GEOMETRY"); x, y, _k = k.sep(k.attr("pat", "Vector")); sx, sy, sz = k.sep(k.attr("seed", "Vector")); high, even, adds = k.sep(k.attr("high", "Vector")); r2 = M("ADD", M("MULTIPLY", x, x), M("MULTIPLY", y, y)); n = k.noise(k.v("ADD", k.xyz(x, y, 0.0), k.xyz(sx, sy, sz)), 1.35, 4, .58)
    shape = M("MULTIPLY", M("POWER", M("MAXIMUM", M("SUBTRACT", 1.0, r2), 0.0), 1.6), M("MAXIMUM", even, S(M("SUBTRACT", n, M("MULTIPLY", r2, .16)), .30, .66))); a = M("MULTIPLY", M("MULTIPLY", shape, ca.outputs["Alpha"]), S(high, 0.0, 1.0)); left = M("SUBTRACT", 1.0, M("MULTIPLY", a, M("SUBTRACT", 1.0, adds)))
    em = k.new("ShaderNodeEmission"); k.put(em.inputs[0], k.v("ADD", ca.outputs["Color"], k.attr("dim"))); k.put(em.inputs[1], a); tr = k.new("ShaderNodeBsdfTransparent"); k.put(tr.inputs[0], k.xyz(left, left, left)); add = k.new("ShaderNodeAddShader"); k.put(add.inputs[0], tr.outputs[0]); k.put(add.inputs[1], em.outputs[0]); k.put(out.inputs["Surface"], add.outputs[0]); return m
def track_material():
    """Two rows of small soft dents pressed into the dust, none quite like the next."""
    m, k, out, al, e, _ = _light("air tracks"); M, S = k.m, k.step; x, y, _k = k.sep(k.attr("pat", "Vector")); w = k.noise(k.xyz(M("MULTIPLY", x, 1.3), M("MULTIPLY", y, 1.7), 0.0), 2.0, 3, .6); side = M("SIGN", x); u = M("DIVIDE", M("SUBTRACT", M("ABSOLUTE", x), M("ADD", .56, M("MULTIPLY", M("SUBTRACT", w, .5), .22))), .30); v = M("DIVIDE", M("SUBTRACT", M("FRACT", M("ADD", y, M("ADD", M("MULTIPLY", side, .10), M("MULTIPLY", M("SUBTRACT", w, .5), .5)))), .5), .30); r = M("ADD", M("MULTIPLY", u, u), M("MULTIPLY", v, v)); _glow(k, out, e, M("MULTIPLY", M("MULTIPLY", S(r, 1.0, .15), M("ADD", .45, M("MULTIPLY", w, .75))), al)); return m

# ------------------------------------------------------------------------------------------------ meshes that are refilled every frame
class Skin:
    def __init__(s, name, faces, n, mat, floats=(), **look):
        me = bpy.data.meshes.new(name); me.vertices.add(n); me.loops.add(faces.size); me.loops.foreach_set("vertex_index", faces.astype("i4").ravel()); me.polygons.add(len(faces)); me.polygons.foreach_set("loop_start", np.arange(0, faces.size, 4, dtype="i4")); me.polygons.foreach_set("use_smooth", np.ones(len(faces), bool)); me.update(); me.attributes.new("velocity", "FLOAT_VECTOR", "POINT"); me.materials.append(mat); s.me, s.n = me, n; s.o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(s.o); [setattr(s.o, "visible_" + a, b) for a, b in look.items()]
    def put(s, name, v, kind="FLOAT_VECTOR"):
        a = s.me.attributes.get(name) or s.me.attributes.new(name, kind, "POINT"); a.data.foreach_set("color" if kind == "FLOAT_COLOR" else "vector", np.ascontiguousarray(v, "f4").ravel())
    def points(s, P, V): s.me.vertices.foreach_set("co", np.ascontiguousarray(P, "f4").ravel()); s.put("velocity", V); s.me.update(); s.o.update_tag()
def strips(n, k):
    """Faces for n ribbons of k points each, two edges."""
    a = np.arange(k - 1)[None] + np.arange(n)[:, None] * k; a = a.ravel() * 2; return np.stack([a, a + 1, a + 3, a + 2], -1)

# ------------------------------------------------------------------------------------------------ the one on our arm
class Rider:
    """A gnat on our raised forearm just below the bracelet. It walks a little, feeling its way with its long feelers. It feels the tendons pull before the fist shuts, and is off. Its place is read from the skin of the real hand; without that hand it stays away."""
    OFF, SIZE = 4.02, 1.45; AT = np.array([[85.5, -3.337, 134.833], [86.197, -3.026, 133.906], [85.324, -2.546, 134.831]])          # on the skin, towards the hand, to the side: rest places of the body, cm
    RIGHT, AWAY = np.array([.956, -.292, 0]), np.array([.292, .956, 0])                             # as we look at that moment
    def __init__(s): s.skin = None; s.i = None
    def seat(s):
        """Middle, along the arm and out of the skin, as the arm is posed now."""
        o = bpy.data.objects.get(s.skin) if s.skin else next((o for o in bpy.data.objects if "hand_R" in o.name and o.name.endswith(".skin") and not o.name.startswith(("our image", "our shadow")) and "rest" in o.data.attributes), None)
        if o is None: s.skin = None; return None
        me = o.data
        if s.skin is None or s.i is None: r = np.empty(len(me.vertices) * 3, "f4"); me.attributes["rest"].data.foreach_get("vector", r); r = r.reshape(-1, 3); s.i = [int(((r - q.astype("f4")) ** 2).sum(1).argmin()) for q in s.AT]; s.skin = o.name; s.round = s._round(r)
        M = np.array(o.matrix_world); P = np.array([M[:3, :3] @ np.array(me.vertices[k].co) + M[:3, 3] for k in s.i]); f = P[1] - P[0]; f /= np.linalg.norm(f); g = P[2] - P[0]; n = np.cross(f, g); n /= np.linalg.norm(n); return P[0], f, n
    def _round(s, r):
        """Radius of the arm under it, in metres: a circle through the skin near by, looked at along the arm."""
        a, b, c = s.AT; f = (b - a) / np.linalg.norm(b - a); q = r - a; near = (np.abs(q @ f) < .5) & (np.linalg.norm(q, axis=1) < 2.2); q = q[near]; g = c - a; g = g - (g @ f) * f; g /= np.linalg.norm(g); n = np.cross(f, g); x, y = q @ g, q @ n; k = np.linalg.lstsq(np.stack([x, y, np.ones(len(x))], 1), x * x + y * y, rcond=None)[0]; return float(np.clip(np.sqrt(max(k[2] + (k[0] ** 2 + k[1] ** 2) / 4, 1e-4)), 1.0, 4.0)) / 100
    def wrap(s, Q, at, eye):
        """Bends it round the arm, so that all feet stand on the skin, and sets it a little towards us from the edge."""
        A, f, n = at; g = np.cross(f, n); v = eye - A; o = Q - A; x, y, z = o @ g, o @ f, o @ n; r = s.round; a = (x + math.copysign(.0045, v @ g)) / r; return A + np.outer((r + z) * np.sin(a), g).reshape(Q.shape) + np.outer(y, f).reshape(Q.shape) + np.outer((r + z) * np.cos(a) - r, n).reshape(Q.shape)
    def stand(s, t, at):
        """Place, turning, walk (turns), and whether it is in the air yet. It is so near that seen and own time are the same."""
        A, f, n = at; g = np.cross(f, n); walk = .010 * float(F.smooth(t, 1.9, 2.5)) + .007 * float(F.smooth(t, 3.0, 3.45)); turn = -.5 + .55 * float(F.smooth(t, 1.7, 2.1)) + .25 * float(F.smooth(t, 3.0, 3.2)); u = max(t - s.OFF, 0.0); P = A + f * (walk - .004); fw = f * math.cos(turn) + g * math.sin(turn); up = n
        if u > 0: go = u - .16 * (1 - math.exp(-u / .16)); P = P + n * .035 * float(F.smooth(u, 0, .2)) + (s.RIGHT * .60 + np.array([0, 0, .85]) + s.AWAY * .15) * go * 1.25; k = float(F.smooth(u, 0, .25)); up = n * (1 - k) + np.array([0, 0, 1.0]) * k; w = fw * (1 - k) + (s.RIGHT + s.AWAY * .3) * k; fw = w
        return P[None], F.frame(up[None], fw[None]), walk / (.0060 / .62 * s.SIZE), u > 0
# ------------------------------------------------------------------------------------------------ the whole company
class Air:
    def __init__(s, dust=1.0):
        s.flyers, s.hoppers, s.walkers, s.swarms, s.loose, s.dust = Z.Flyers(), Z.Hoppers(), Z.Walkers(), H.Swarms(), W.Loose(), W.Dust(); s.fast, s.drops, s.grit, s.soft = D.Fast(), D.Drops(), D.Grit(), D.Soft(); s.rider = Rider(); s.seat = None; s.dust_k = dust
        f, col, make, uv, rest, n = [], [], [], [], [], 0; s.sets = [("flyer", B.FLYER, s.flyers.n), ("fast", B.FLYER, 2), ("hopper", B.HOPPER, s.hoppers.n), ("walker", B.WALKER, s.walkers.n), ("gnat", B.GNATS, 1), ("gnat off", B.GNATS_AIR, 1)]; rr = np.random.default_rng(77)
        for _, q, m in s.sets:
            for i in range(m): t = rr.uniform(.82, 1.18) * np.array([rr.uniform(.95, 1.05), 1, rr.uniform(.95, 1.05)]); f.append(q.F + n); c = q.Cc.copy(); c[:, :3] *= t; col.append(c); make.append(q.Pp); uv.append(q.U); rest.append(q.V + rr.uniform(0, 5, 3)); n += len(q.V)
        f, col, make, uv, rest = (np.concatenate(x) for x in (f, col, make, uv, rest)); bm = body_material(); s.body = Skin("air bodies", f, n, bm, shadow=False, glossy=False, raycast=False); s.shade = Skin("air shadows", f, n, bm, camera=False, glossy=False, diffuse=False, transmission=False, volume_scatter=False, raycast=False)
        for q in (s.body, s.shade): q.put("col", col, "FLOAT_COLOR"); q.put("make", make); q.put("pat", uv); q.put("rest", rest)
        s.lm = light_material(); hide = dict(shadow=False, glossy=False, diffuse=False, transmission=False, volume_scatter=False, raycast=False)
        s.lk = 16; s.ln = sum(m * q.lines(1)[0].shape[1] for _, q, m in s.sets); s.line = Skin("air threads", strips(s.ln, s.lk), s.ln * s.lk * 2, s.lm, **hide); e = np.tile(np.array([[-1, 0, 0], [1, 0, 0]], "f4"), (s.ln * s.lk, 1)); s.line.put("pat", e)
        four = lambda n: np.arange(n)[:, None] * 4 + np.arange(4)[None]; pat = lambda n: np.tile(np.array([[-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]], "f4"), (n, 1)); s.sn = s.dust.n + s.drops.n + s.grit.n; s.speck = Skin("air specks", four(s.sn), s.sn * 4, s.lm, **hide); s.speck.put("pat", pat(s.sn)); s.mn = s.swarms.n + s.loose.n; s.small = Skin("air small", four(s.mn), s.mn * 4, small_material(), **hide); s.small.put("pat", pat(s.mn)); s.roll = np.random.default_rng(78).uniform(0, TAU, (s.mn, 3)); s.fn = 420; s.puff = Skin("air soft", four(s.fn), s.fn * 4, soft_material(), **hide); s.puff.put("pat", pat(s.fn)); s._tracks(hide)
    def _tracks(s, hide):
        X, f, q, s.when, s.mid = [], [], [], [], []; n = 0
        for a, b, v, w in s.walkers.tracks(): k = len(a); X.append(np.stack([a, b], 1).reshape(-1, 3)); i = np.arange(k - 1) * 2 + n; f.append(np.stack([i, i + 1, i + 3, i + 2], 1)); q.append(np.stack([np.stack([-1 + 0 * v, v, 0 * v], 1), np.stack([1 + 0 * v, v, 0 * v], 1)], 1).reshape(-1, 3)); s.when.append(np.repeat(w, 2)); n += 2 * k
        s.tx, s.when = np.concatenate(X), np.concatenate(s.when); s.track = Skin("air tracks", np.concatenate(f), n, track_material(), **hide); s.track.points(s.tx, 0 * s.tx); s.track.put("pat", np.concatenate(q)); s.tone, s.sunny = np.where(s.tx[:, 2:] < -3, .72, 1.0), clear(s.tx)[:, None]; s.track.put("dim", np.concatenate([s.tone * (.013, .017, .020), np.ones((n, 1))], 1), "FLOAT_COLOR")      # about .6 of the clay round it, in the sun and in the shade
    # -------------------------------------------- bodies
    def tau(s, pos, n, t, eye, shade): return L.shade_time(pos, W.ground, t, eye, n)[0] if shade else L.seen(pos, t, eye, n)
    def late(s, Q, P, pos, tau, eye, shade):
        """Light from the far side of a body left a little earlier than light from its near side: slides every point along the body's own path."""
        if shade: return Q
        v = (pos(tau + .004) - pos(tau - .004)) / .008; r = P - eye; r /= np.linalg.norm(r, axis=1, keepdims=True); o = Q - P[:, None]; k = np.einsum("nvi,ni->nv", o, r) / (C + (v * r).sum(1))[:, None]; return Q - v[:, None] * k[..., None]
    def bodies(s, t, eye, shade=False, px=1 / 960):
        """All bodies as points, and for the seen ones their whiskers and feelers as (lines, k, 3), width, colour. Nothing gets thinner than about 1.2 points of the picture: finer parts are drawn a little thicker, the finest ones draw in."""
        o, ln = [], ([], [], [])
        def add(kind, P, R, size, pos, tau, after=None, **pose):
            n = len(P); size = np.broadcast_to(np.asarray(size, float), (n,)); thin = .62 * px * np.linalg.norm(P - eye, axis=1) / size; fix = lambda Q: (after or (lambda X: X))(F.place(Q, R, P, size)) if pos is None else s.late(F.place(Q, R, P, size), P, pos, tau, eye, shade); o.append(fix(kind(n, thin=thin, **pose)).reshape(-1, 3))
            if not shade: l, w, c = kind.lines(n, s.lk, **pose); m = l.shape[1]; ln[0].append(fix(l.reshape(n, -1, 3)).reshape(-1, s.lk, 3)); ln[1].append((w[None] * size[:, None, None]).reshape(-1, s.lk)); ln[2].append(np.tile(c[None, :, None], (n, 1, s.lk, 1)).reshape(-1, s.lk, 3))
        away = lambda kind, n: add(kind, np.zeros((n, 3)) + (0, 0, -80.0), np.tile(np.eye(3), (n, 1, 1)), 1.0, None, None)
        own = lambda g: s.tau(g.pos, g.n, t, eye, shade); turn = lambda q: F.frame(q[:, 3:6], q[:, 6:9])
        g = s.flyers; tau, on = g.shade_time(t, eye) if shade else (own(g), np.ones(g.n, bool)); q = g.t.at(tau); q[~on, :3] = (0, 0, -80); add(B.FLYER, q[:, :3], turn(q), g.size, g.pos, tau, ph=q[:, 9], amp=np.clip(q[:, 10], 0, 1), fold=np.clip(q[:, 11], 0, 1), t=tau + 7 * np.arange(g.n), look=q[:, 12], ear=q[:, 13], leg=np.clip(q[:, 14], 0, 1))
        # The flyer that outruns its own light is switched off (22 Dec): at 12.4 s it only showed as a brown streak over the sky. `no = ~np.isfinite(tau) | bool(shade)` brings it back.
        g = s.fast; tau = g.images(t, eye); no = np.ones(2, bool); tau = np.where(no, 0.0, tau); q = g.tab.at(tau, np.zeros(2, int)); q[no, :3] = (0, 0, -80); pos = lambda ta: np.where(no[:, None], (0, 0, -80.0), g.tab.at(ta, np.zeros(2, int))[:, :3]); add(B.FLYER, q[:, :3], turn(q), g.size, pos, tau, ph=q[:, 9], amp=np.clip(q[:, 10], 0, 1), t=tau + 90)
        g = s.hoppers; tau, on = g.shade_time(t, eye) if shade else (own(g), np.ones(g.n, bool)); q = g.t.at(tau); q[~on, :3] = (0, 0, -80); R = turn(q); c, z = np.cos(q[:, 13])[:, None], np.sin(q[:, 13])[:, None]; R = np.stack([R[..., 0], R[..., 1] * c + R[..., 2] * z, R[..., 2] * c - R[..., 1] * z], -1); add(B.HOPPER, q[:, :3], R, g.size, g.pos, tau, leap=np.clip(q[:, 9], 0, 1), crouch=np.clip(q[:, 10], 0, 1), look=q[:, 11], ear=q[:, 12], wag=q[:, 14], t=tau + 5 * np.arange(g.n))
        g = s.walkers; tau = own(g); q = g.t.at(tau); add(B.WALKER, q[:, :3], turn(q), g.size, g.pos, tau, ph=q[:, 9], feel=q[:, 10], t=tau + 3 * np.arange(g.n))
        if s.seat is None or t > Rider.OFF + 1.6: away(B.GNATS, 1); away(B.GNATS_AIR, 1)
        else:
            P, R, w, up = s.rider.stand(t, s.seat)
            if up: away(B.GNATS, 1); add(B.GNATS_AIR, P, R, Rider.SIZE, None, None, t=t, open_=1)
            else: add(B.GNATS, P, R, Rider.SIZE, None, None, after=lambda Q: s.rider.wrap(Q, s.seat, eye), t=t, ph=w); away(B.GNATS_AIR, 1)
        return np.concatenate(o), tuple(np.concatenate(x) for x in ln) if not shade else None
    def ribbon(s, P, w, col, eye, px):
        """Ribbons that face the eye, never narrower than the picture can hold: thinner threads get fainter instead."""
        T = np.gradient(P, axis=1); T /= np.linalg.norm(T, axis=2, keepdims=True) + 1e-12; V = eye - P; d = np.linalg.norm(V, axis=2, keepdims=True); V /= d; side = np.cross(T, V); side /= np.linalg.norm(side, axis=2, keepdims=True) + 1e-9; hw = np.maximum(w * .75, .95 * d[..., 0] * px); al = np.minimum(w / (4 / 3 * hw), 1); co = (T * TOSUN).sum(2); cv = (T * V).sum(2); sl, sv = np.sqrt(np.maximum(1 - co ** 2, 0)), np.sqrt(np.maximum(1 - cv ** 2, 0)); spec = np.maximum(sl * sv - co * cv, 0) ** 28; lit = ESUN * (col * (sl / math.pi * .85)[..., None] + (.16 * spec)[..., None]) + EBOUNCE * col / math.pi; lit = lit * clear(P)[..., None]; dim = ESHADE * col / math.pi; X = np.stack([P - side * hw[..., None], P + side * hw[..., None]], 2).reshape(-1, 3); r = lambda a: np.repeat(a.reshape(-1, a.shape[-1]), 2, 0); return X, np.concatenate([r(lit), r(al[..., None])], 1), np.concatenate([r(dim), np.ones((len(X), 1))], 1)
    # -------------------------------------------- specks
    def little(s, t, eye):
        """The small flyers further off: middle, half width, turn."""
        g = s.swarms; gt = L.seen(g.pos, t, eye, g.n); lo = s.loose; lt = L.seen(lo.pos, t, eye, lo.n); ta = np.concatenate([gt, lt]); return np.concatenate([g.pos(gt), lo.pos(lt)]), np.concatenate([.021 * g.size, .023 * lo.size]), .7 * np.sin(.7 * ta + s.roll[:, 0]) + .5 * np.sin(1.9 * ta + s.roll[:, 1])
    def specks(s, t, eye, fwd):
        """Middle, true radius, how solid, colour: dust, drops, grit."""
        du = s.dust; du.centre(eye, fwd); dp, dk, _ = du.now(t, eye); dr = s.drops; ta = L.seen(dr.pos, t, eye, dr.n); rp = dr.pos(ta); gp, on = s.grit.now(t, eye)
        return np.concatenate([dp, rp, gp]), np.concatenate([du.size, dr.R, s.grit.R]), np.concatenate([np.where(du.down, .38, .9) * dk * s.dust_k, .50 * dr.there(ta, rp), on]), np.concatenate([np.where(du.down[:, None], (.72, .68, .60), (.55, .47, .38)) * du.tone[:, None], np.tile((.46, .48, .52), (dr.n, 1)), np.array([.34, .26, .20]) * s.grit.tone[:, None]])
    def view(s, t):
        p = getattr(L.plan, "_path", None)
        if p: m = p.matrix(t); return m[:3, 0], m[:3, 1], -m[:3, 2]
        _, y, a = L.eye_at(t); return L.axes(y, a)
    def quads(s, P, R, A, col, eye, px, turn=None, wide=1.25, least=1.35, thin=3.0):
        V = eye - P; d = np.linalg.norm(V, axis=1, keepdims=True); V /= d; side = np.cross(V, (0, 0, 1.0)); side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9; up = np.cross(side, V); r = np.maximum(R * wide, least * d[:, 0] * px); al = np.minimum(A * np.minimum(thin * R ** 2 / r ** 2, 1), 1)
        if turn is not None: c, z = np.cos(turn)[:, None], np.sin(turn)[:, None]; side, up = side * c + up * z, up * c - side * z
        ph = np.arccos(np.clip(V @ TOSUN, -1, 1)); lam = (np.sin(ph) + (math.pi - ph) * np.cos(ph)) / math.pi; lit = col * (ESUN * (.62 * lam)[:, None] + EBOUNCE) / math.pi * clear(P)[:, None]; dim = col * ESHADE / math.pi; X = np.stack([P + (a * side + b * up) * r[:, None] for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1).reshape(-1, 3); r4 = lambda a: np.repeat(a, 4, 0); return X, np.concatenate([r4(lit), r4(al[:, None])], 1), np.concatenate([r4(dim), np.ones((len(X), 1))], 1)
    # --------------------------------------------
    def set_time(s, t, eye, width=1920, lens=18.0, shutter=.5, move=None):
        eye = np.asarray(eye, float); px = 36.0 / lens / width; h = shutter / 30 / 2; e0, yaw, tilt = L.eye_at(t); fwd = L.axes(yaw, tilt)[2]; s.seat = s.rider.seat() if t < Rider.OFF + 1.4 else None; mv = np.asarray(move, float) if move is not None else (L.eye_at(t + .02)[0] - L.eye_at(t - .02)[0]) / .04; A = []
        for k in (-1, 1): tt, e = t + k * h, eye + mv * k * h; b, ln = s.bodies(tt, e, False, px); sh, _ = s.bodies(tt, e, True, px); sm = s.little(tt, e); sp = s.specks(tt, e, fwd); A.append((b, sh, ln, sp, sm))
        (b0, h0, l0, s0, m0), (b1, h1, l1, s1, m1) = A; v = len(B.FLYER.V); a = s.flyers.n; n = slice(a * v, (a + 2) * v); k = 6; w = slice(k * a, k * (a + 2)); lost = np.abs(b1[n] - b0[n]).reshape(2, -1).max(1) > 1.0
        for i in np.flatnonzero(lost): b0[n][i * v:(i + 1) * v] = b1[n][i * v:(i + 1) * v] = (0, 0, -80); l0[0][w][i * k:(i + 1) * k] = l1[0][w][i * k:(i + 1) * k] = (0, 0, -80)      # its two images have just met: gone
        mid = lambda a, b: ((a + b) / 2, (b - a) / (2 * h)); calm = lambda P, V, most=30: (P, np.where(np.abs(V).max(1, keepdims=True) > most, 0, V)); s.body.points(*calm(*mid(b0, b1))); s.shade.points(*calm(*mid(h0, h1), 45)); four = lambda v: np.repeat(v, 4, 0); light = lambda k, lit, dim: (k.put("lit", lit, "FLOAT_COLOR"), k.put("dim", dim, "FLOAT_COLOR"))
        dl = l1[0] - l0[0]; dl[np.abs(dl).max((1, 2)) > 1.0] = 0; X, lit, dim = s.ribbon((l0[0] + l1[0]) / 2, (l0[1] + l1[1]) / 2, l0[2], eye, px); s.line.points(X, np.repeat((dl / (2 * h)).reshape(-1, 3), 2, 0)); light(s.line, lit, dim)
        dp = s1[0] - s0[0]; far = (np.linalg.norm(dp, axis=1) > .6) | (np.minimum(s0[2], s1[2]) < .004); dp[far] = 0; P = np.where(far[:, None], s0[0], (s0[0] + s1[0]) / 2); X, lit, dim = s.quads(P, s0[1], np.minimum(s0[2], s1[2]), s0[3], eye, px); s.speck.points(X, four(dp / (2 * h))); light(s.speck, lit, dim)
        q = (m0[0] + m1[0]) / 2; X, lit, dim = s.quads(q, m0[1], F.smooth(np.linalg.norm(q - eye, axis=1), 1.2, 2.4), np.tile((.50, .42, .33), (s.mn, 1)), eye, px, m0[2], 1.0, 1.7, 1.0); s.small.points(X, four((m1[0] - m0[0]) / (2 * h))); light(s.small, lit, dim)      # they are drawn to be a few points large: one that comes within arm's reach fades out, else it is a smear of 100 points (8.0 s)
        got = s.soft.all(t, eye, s.view(t)); k = min(len(got[1]), s.fn); o = np.argsort(-got[2])[:k] if len(got[1]) > k else np.arange(k); P, R, a, c, seed, base, sun, adds = (v[o] for v in got); wide = lambda v, x: np.concatenate([v, np.full((s.fn - k, *v.shape[1:]), x)]); Q, r, al, co, sd, base, sun, adds = wide(P, 0.0), wide(R, 1e-4), wide(a, 0.0), wide(c, 0.0), wide(seed, 0.0), wide(base, 0.0), wide(sun, 1.0), wide(adds, 1.0); Q[k:] = (0, 0, -80)
        X, lit, dim = s.quads(Q, r, al, co, eye, px, sd * 1.7, 1.0, 1.0, 1.0); even = sun > 5; lit[:, :3] *= four(np.minimum(sun, 1))[:, None]; s.puff.points(X, 0 * X); light(s.puff, lit, dim); s.puff.put("seed", four(np.stack([sd * 3.7 % 97, sd * 1.3 % 89, sd * .7 % 83 + .22 * t], 1))); s.puff.put("high", np.stack([(X[:, 2] - four(base)) / (.04 + .55 * four(r)), four(even * 1.0), four(adds)], 1))
        there = F.smooth(t - np.linalg.norm(s.tx - eye, axis=1) / C - s.when, 0, .25); far_ = np.linalg.norm(s.tx - eye, axis=1); al = .62 * there * (1 - F.smooth(far_, 4.5, 9)); s.track.put("lit", np.concatenate([s.tone * s.sunny * (.215, .155, .100), al[:, None]], 1), "FLOAT_COLOR"); s.t = t; return s
    def clear(s):
        for q in (s.body, s.shade, s.line, s.speck, s.small, s.puff, s.track): bpy.data.objects.remove(q.o)
class Part:
    """The way take/film.py builds its other parts: make it with the film's Copies before link(), then set(t) once per frame after us and the giants."""
    def __init__(s, c=None, **k):
        load(**k)
        if c is not None: c.seen += seen(); c.late += late()
    def set(s, t, eye=None): sc = bpy.context.scene; now.set_time(t, L.eye_at(t)[0] if eye is None else eye, width=sc.render.resolution_x * sc.render.resolution_percentage // 100, lens=sc.camera.data.lens if sc.camera else 18.0, shutter=sc.render.motion_blur_shutter if sc.render.use_motion_blur else .5)
def load(**k):
    global now
    now = Air(**k); return now
def set_time(t, eye, **k):
    if now is None: load()
    return now.set_time(t, eye, **k)
def seen():
    """The object to hand to moments.link as seen."""
    return [now.body.o]
def late():
    """The object that only throws the late shadows."""
    return [now.shade.o]
