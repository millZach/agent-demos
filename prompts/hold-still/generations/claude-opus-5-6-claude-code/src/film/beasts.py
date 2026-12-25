"""The grizzly (twice, the same animal) and the cattle of 1864.
    import beasts; beasts.film(t)          # every picture, t = film second, before S.frame_set(1): loads once, puts them in place and pose with their movement in the open shutter, hides the rest
    beasts.push(t)                         # how the bear's shoulder bends our young tree: (compass it bends to, metres at one metre of height); 0 before 4.70 s, swings out until about 5.2 s
    beasts.HERD = "both"                   # "both": the herd parts round tree and slab, "beyond": only behind them, "front": only between slab and camera
Needs share/beasts.npz (src/beasts_models.py). Times: bear 4.50-5.02 and 31.76-32.88 s, cattle 21.90-22.45 s, their dust with them (snow falls from 22.3 s on). H = one picture of the film in seconds (as in folk.py)."""
import bpy, math, os, sys, time
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import beasts_rig as R, ground
SHARE = "/root/work/holdstill/share/"; H = 1 / 30.; HERD = "both"; _c = {}; sm = R.sm
unit = lambda a: np.asarray(a, float) / np.linalg.norm(a)
comp = lambda a: np.array([math.sin(math.radians(a)), math.cos(math.radians(a))])


# (their names begin with folk_ so that weather.snowable leaves them free of snow)
# --- materials ------------------------------------------------------------------------------------------------------------------------------
class M:
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.b = next(n for n in s.t.nodes if n.type == "BSDF_PRINCIPLED"); s.out = next(n for n in s.t.nodes if n.type == "OUTPUT_MATERIAL")
    def n(s, k, **kw):
        q = s.t.nodes.new(k)
        for a, v in kw.items(): setattr(q, a, v)
        return q
    def put(s, sock, v):
        if hasattr(v, "is_output"): s.t.links.new(v, sock)
        else: sock.default_value = (*v, 1.) if isinstance(v, tuple) and len(v) == 3 and sock.type == "RGBA" else v
    def attr(s, name, out="Color", kind="GEOMETRY"): return s.n("ShaderNodeAttribute", attribute_name=name, attribute_type=kind).outputs[out]
    def noise(s, scale, det=3, rough=.55, co=None):
        q = s.n("ShaderNodeTexNoise"); q.inputs["Scale"].default_value = scale; q.inputs["Detail"].default_value = det; q.inputs["Roughness"].default_value = rough
        if co is not None: s.t.links.new(co, q.inputs["Vector"])
        return q.outputs["Fac"]
    def step(s, x, a, b, lo=0., hi=1.):
        q = s.n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); s.put(q.inputs[0], x); [s.put(q.inputs[i], v) for i, v in ((1, a), (2, b), (3, lo), (4, hi))]; return q.outputs[0]
    def math(s, op, a, b=0.): q = s.n("ShaderNodeMath", operation=op); s.put(q.inputs[0], a); s.put(q.inputs[1], b); return q.outputs[0]
    def mix(s, f, a, b, op="MIX"): q = s.n("ShaderNodeMix", data_type="RGBA", blend_type=op); s.put(q.inputs[0], f); s.put(q.inputs[6], a); s.put(q.inputs[7], b); return q.outputs[2]
    def set(s, **kw): [s.put(s.b.inputs[k.replace("_", " ")], v) for k, v in kw.items()]; return s.m


def fur_mat():
    """dark brown at the root, honey coloured at the tip, more so on hump and back"""
    m = M("folk_beast_fur"); h = m.n("ShaderNodeHairInfo"); i = h.outputs["Intercept"]; t = m.attr("tone", "Fac"); root = (.030, .0165, .0092); mid = (.092, .049, .026); tip = m.mix(t, (.135, .073, .037), (.52, .335, .175)); c = m.mix(m.step(i, .05, .55), root, mid); c = m.mix(m.step(i, .35, 1.), c, tip); m.set(Base_Color=c, Roughness=.46, Specular_IOR_Level=.38); return m.m


def bear_mat():
    m = M("folk_beast_bear"); k = m.attr("kind", "Fac")
    def eq(v): q = m.n("ShaderNodeMath", operation="COMPARE"); m.put(q.inputs[0], k); q.inputs[1].default_value = v; q.inputs[2].default_value = .3; return q.outputs[0]
    c = m.mix(eq(1.), (.034, .020, .012), (.010, .008, .008)); c = m.mix(eq(2.), c, (.012, .006, .003)); c = m.mix(eq(3.), c, (.105, .078, .052)); r = m.math("SUBTRACT", .85, m.math("ADD", m.math("MULTIPLY", eq(1.), .45), m.math("ADD", m.math("MULTIPLY", eq(2.), .78), m.math("MULTIPLY", eq(3.), .42)))); m.set(Base_Color=c, Roughness=r); return m.m


def cow_mat():
    """short coat; colour of each animal = the object's colour, its share of white in the fourth number"""
    m = M("folk_beast_cow"); k = m.attr("kind", "Fac"); p = m.attr("rest", "Vector"); oi = m.n("ShaderNodeObjectInfo"); base, wh = oi.outputs["Color"], oi.outputs["Alpha"]
    def eq(v): q = m.n("ShaderNodeMath", operation="COMPARE"); m.put(q.inputs[0], k); q.inputs[1].default_value = v; q.inputs[2].default_value = .3; return q.outputs[0]
    sh = m.n("ShaderNodeVectorMath", operation="ADD"); cx = m.n("ShaderNodeCombineXYZ"); [m.put(cx.inputs[i], m.math("MULTIPLY", oi.outputs["Random"], v)) for i, v in enumerate((37., 91., 53.))]; m.t.links.new(p, sh.inputs[0]); m.t.links.new(cx.outputs[0], sh.inputs[1]); q = sh.outputs[0]; xyz = m.n("ShaderNodeSeparateXYZ"); m.t.links.new(p, xyz.inputs[0]); z = xyz.outputs[2]
    c = m.mix(m.step(m.noise(9., 5, .65, q), .30, .72), m.mix(1., base, (.60, .55, .52), "MULTIPLY"), m.mix(1., base, (1.30, 1.25, 1.18), "MULTIPLY")); c = m.mix(m.math("MULTIPLY", m.step(z, .75, .25), .55), c, m.mix(1., base, (.38, .33, .30), "MULTIPLY")); c = m.mix(m.math("MULTIPLY", m.step(m.noise(150., 3, .6, q), .35, .75), .35), c, m.mix(1., c, (.55, .5, .48), "MULTIPLY"))
    spot = m.step(m.math("ADD", m.noise(2.6, 4, .5, q), m.math("MULTIPLY", wh, .62)), .80, .83); c = m.mix(spot, c, (.32, .265, .20)); c = m.mix(m.math("MULTIPLY", m.step(z, .55, .05), .45), c, (.20, .145, .095))
    c = m.mix(eq(1.), c, (.028, .020, .016)); c = m.mix(eq(2.), c, (.008, .005, .004)); c = m.mix(eq(3.), c, (.030, .023, .018)); horn = m.mix(m.step(m.math("ABSOLUTE", xyz.outputs[0]), .32, .60), (.42, .35, .25), (.045, .034, .026)); c = m.mix(eq(4.), c, horn); c = m.mix(eq(5.), c, m.mix(1., base, (.35, .3, .28), "MULTIPLY"))
    b = m.n("ShaderNodeBump"); b.inputs["Distance"].default_value = .006; m.put(b.inputs["Height"], m.math("ADD", m.noise(24., 4, .6, q), m.math("MULTIPLY", m.noise(170., 2, .6, q), .25))); m.set(Base_Color=c, Roughness=m.math("SUBTRACT", .72, m.math("MULTIPLY", m.math("ADD", eq(2.), eq(4.)), .38)), Normal=b.outputs[0], Sheen_Weight=.03, Sheen_Roughness=.5, Specular_IOR_Level=.35); return m.m


DUST = (.034, .0255, .0175)                                   # light that comes from a thick cloud of dust (sun and shade of that afternoon mixed)
def dust_mat():
    """a puff: a card with a soft, torn edge, thinner with the object's fourth number"""
    m = M("folk_beast_dust"); o = m.n("ShaderNodeObjectInfo"); tc = m.n("ShaderNodeTexCoord"); p = tc.outputs["Object"]; g = m.n("ShaderNodeVectorMath", operation="LENGTH"); m.t.links.new(p, g.inputs[0]); q = m.n("ShaderNodeVectorMath", operation="ADD"); cx = m.n("ShaderNodeCombineXYZ"); [m.put(cx.inputs[i], m.math("MULTIPLY", o.outputs["Random"], v)) for i, v in enumerate((41., 23., 67.))]; m.t.links.new(p, q.inputs[0]); m.t.links.new(cx.outputs[0], q.inputs[1])
    d = m.math("SUBTRACT", 1., g.outputs["Value"]); a = m.step(m.math("ADD", d, m.math("MULTIPLY", m.math("SUBTRACT", m.noise(1.5, 5, .62, q.outputs[0]), .5), 1.5)), .05, 1.25); a = m.math("MULTIPLY", m.math("MULTIPLY", a, m.step(d, 0., .35)), o.outputs["Alpha"]); em, tr, mx = m.n("ShaderNodeEmission"), m.n("ShaderNodeBsdfTransparent"), m.n("ShaderNodeMixShader"); em.inputs[0].default_value = (*DUST, 1.); m.put(mx.inputs[0], a); m.t.links.new(tr.outputs[0], mx.inputs[1]); m.t.links.new(em.outputs[0], mx.inputs[2]); m.t.links.new(mx.outputs[0], m.out.inputs[0]); return m.m


# --- things of the scene -------------------------------------------------------------------------------------------------------------------
def data():
    if "d" not in _c: f = np.load(SHARE + "beasts.npz"); _c["d"] = {k: f[k] for k in f.files}
    return _c["d"]


def col():
    if "col" not in _c: _c["col"] = bpy.data.collections.new("beasts"); bpy.context.scene.collection.children.link(_c["col"])
    return _c["col"]


def make_mesh(name, v, F, k, mat):
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.astype(np.float32).ravel()); me.loops.add(len(F) * 3); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(len(F), dtype=np.int32) * 3); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.update(calc_edges=True)
    a = me.attributes.new("kind", "FLOAT", "POINT"); a.data.foreach_set("value", k.astype(np.float32)); a = me.attributes.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", v.astype(np.float32).ravel()); me.attributes.new("velocity", "FLOAT_VECTOR", "POINT"); me.materials.append(mat); return me


def obj(name, me, parent=None): o = bpy.data.objects.new(name, me); col().objects.link(o); o.parent = parent; o.hide_render = True; return o


def curves_of(o):
    a = o.animation_data.action
    try: return list(a.fcurves)
    except AttributeError: return [c for l in a.layers for st in l.strips for b in st.channelbags for c in b.fcurves]


def keys(o, ms):
    """three places (4 x 4): one picture before, now, one after, on frames 0, 1, 2"""
    o.animation_data_clear(); o.rotation_mode = "QUATERNION"; last = None
    for f, m in enumerate(ms):
        l, q, s = m.decompose(); q = -q if last is not None and last.dot(q) < 0 else q; last = q; o.location, o.rotation_quaternion, o.scale = l, q, s; o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f)
    for c in curves_of(o):
        for k in c.keyframe_points: k.interpolation = "LINEAR"


SH = .25                                                    # half of the open shutter in pictures (shutter .5, centred): the bodies move on a straight line between its two ends
def bent(n, W, v, ph, dph):
    """skin at phase ph and its speed in metres a second (Blender's `velocity`); dph = phase per picture"""
    a, q, b = (R.skin(R.mats(n, ph + s * SH * dph), W, v)[0] for s in (-1, 0, 1)); return q, (b - a) / (2 * SH) * bpy.context.scene.render.fps


def set_points(d, v, vel): d.attributes["position"].data.foreach_set("vector", v.astype(np.float32).ravel()); d.attributes["velocity"].data.foreach_set("vector", vel.astype(np.float32).ravel()); d.update() if hasattr(d, "update") else d.update_tag()


class Path:
    """a way over the ground: soft line through points, by its length in metres"""
    def __init__(s, pts, flat=None):
        p = np.asarray(pts, float); u = np.linspace(0, len(p) - 1, 60 * len(p)); i = np.arange(len(p)); q = np.stack([np.interp(u, i, p[:, k]) for k in (0, 1)], 1); w = 55
        if len(p) > 2: e = np.pad(q, ((w, w), (0, 0)), "reflect", reflect_type="odd"); k = np.hanning(2 * w + 1); k /= k.sum(); q = np.stack([np.convolve(e[:, j], k, "valid") for j in (0, 1)], 1)
        s.q, s.s, s.flat = q, np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))], flat
    def at(s, d):
        """place, direction; straight on beyond both ends"""
        L = s.s[-1]; e = np.clip(d, 0, L); f = lambda x: np.array([np.interp(x, s.s, s.q[:, 0]), np.interp(x, s.s, s.q[:, 1])]); a, b = f(max(e - .25, 0)), f(min(e + .25, L)); t = unit(b - a); return f(e) + t * (d - e), t
    def near(s, xy): i = np.linalg.norm(s.q - np.asarray(xy), axis=1).argmin(); return s.s[i]
    def z(s, x, y): g = float(ground.height(x, y)); return g * float(sm(.8, 7., math.hypot(x, y))) if s.flat else g
    def frame(s, d, side=0., size=(1, 1, 1), long=.8, up=0.):
        """matrix of a body that looks along -Y: tilted with the ground under fore and hind feet"""
        p, t = s.at(d); n = np.array([t[1], -t[0]]); p = p + n * side; za, zb = s.z(*(p + t * long / 2)), s.z(*(p - t * long / 2)); f = Vector((t[0] * long, t[1] * long, za - zb)).normalized(); r = Vector((-t[1], t[0], 0.)); u = f.cross(r); u = u if u.z > 0 else -u; m = Matrix((r, -f, u)).transposed().to_4x4(); m.translation = (p[0], p[1], (za + zb) / 2 + up); return m @ Matrix.Diagonal((*size, 1.))


# --- the grizzly --------------------------------------------------------------------------------------------------------------------------
BIG = 1.12                                                  # size against the model (hump at 1.28 m): a big old California grizzly, hump at 1.43 m
_side = lambda a: comp(227.) * (.51 + .070 * float(sm(-.25, .62, a))) + comp(317.) * a      # its hips are wider than its shoulders: it veers off a little once the shoulder is past
#                                  # its middle line runs this far behind our stem
def _behind():
    """past our tree as before; from 2.4 m on it bears off to the left, away from us, and goes out of sight behind the young sequoia that stands 11 m out in the second film second 5.9 (it was put out in the open at 5.03 s)"""
    P = [_side(a) for a in np.arange(-9., 2.41, .25)]; e = unit(P[-1] - P[-2]); p = np.array(P[-1], float); n = np.array([-e[1], e[0]])
    for k in range(1, 64): w = math.radians(48.) * float(sm(4.5, 10.2, k * .25)); p = p + .25 * (e * math.cos(w) + n * math.sin(w)); P.append(p.copy())
    return P
PASS = dict(young=dict(path=Path(_behind(), flat=True), t0=4.72, at=-.26, v=9.6, a=4.50, b=6.08, ph=.30),
            dusk=dict(path=Path([(8.35, -9.), (8.3, -5.), (8.2, -1.), (8.1, 2.4), (7.9, 5.6), (7.3, 9.), (6.3, 12.5), (4.8, 16.)]), t0=32.06, at=None, v=14., a=31.76, b=32.88, ph=.0))


def ease(p, t): return p["v"] * (t - p["t0"])


def bear(t):
    p = next((q for q in PASS.values() if q["a"] <= t <= q["b"]), None); d = data() if p else None
    if p is None:
        for k in ("bear_o", "fur_o"):
            if k in _c: _c[k].hide_render = True
        return
    if "bear" not in _c:
        e = _c["bear"] = obj("beast_bear_way", None); me = make_mesh("beast_bear", d["bear_v"], d["bear_F"], d["bear_k"], bear_mat()); _c["bear_o"] = obj("beast_bear", me, e); n, k = d["fur_p"].shape[:2]; h = bpy.data.hair_curves.new("beast_fur"); h.add_curves([k] * n); a = h.attributes.new("velocity", "FLOAT_VECTOR", "POINT"); a = h.attributes.get("radius") or h.attributes.new("radius", "FLOAT", "POINT"); a.data.foreach_set("value", (d["fur_r"][:, None] * np.array([1.25, 1.15, .95, .65, .18], np.float32)).ravel()); a = h.attributes.new("tone", "FLOAT", "CURVE"); a.data.foreach_set("value", d["fur_t"]); h.materials.append(fur_mat()); _c["fur_o"] = obj("beast_fur", h, e)
    if "start" not in p: p["start"] = p["path"].near((0., 0.)) + p["at"] if p["at"] is not None else p["path"].near((8.25, -2.6))
    s = lambda q: p["start"] + ease(p, q); S = R.GAIT["bear"]["S"] * BIG; ph = s(t) / S + p["ph"]; dph = (s(t + H) - s(t - H)) / 2 / S; keys(_c["bear"], [p["path"].frame(s(q), size=(BIG,) * 3) for q in (t - H, t, t + H)]); v, vel = bent("bear", d["bear_W"], d["bear_v"], ph, dph); me = _c["bear_o"].data; set_points(me, v, vel)
    P, w = d["fur_p"], d["fur_w"]; n, k = P.shape[:2]; r = []
    for q in (-1, 0, 1): m = (w @ R.mats("bear", ph + q * SH * dph).reshape(-1, 12)).reshape(-1, 3, 4); r.append(np.einsum("nij,nkj->nki", m[:, :, :3], P) + m[:, None, :, 3])
    set_points(_c["fur_o"].data, r[1], (r[2] - r[0]) / (2 * SH) * bpy.context.scene.render.fps); _c["bear_o"].hide_render = _c["fur_o"].hide_render = False


def push(t):
    """our young tree gives way to the shoulder, leans back on the flank and swings free: (compass, metres at one metre of height)"""
    x = t - 4.72
    if x < -.022 or x > .60: return 47., 0.
    a = .085 * float(sm(-.022, .006, x)); return (47. - 40. * float(sm(-.02, .03, x)) if x < .07 else 7.), a * (1 - .35 * float(sm(.01, .07, x))) if x < .085 else .055 * math.exp(-(x - .085) / .13) * math.cos(2 * math.pi * 5.2 * (x - .085))


# --- the herd of 1864 ---------------------------------------------------------------------------------------------------------------------
BODIES = [("cowa", .0), ("cowb", .27), ("cowa", .55), ("cowb", .80)]; SPEED = 11.          # metres a second, a real gallop (it was 46: in the one-shot film they were a brown smear)
# (herd() darkens them: in full sun and from 36 m they looked pale like sheep)
COATS = [(.085, .046, .026, .0), (.105, .058, .031, .0), (.055, .032, .020, .0), (.020, .017, .015, .0), (.140, .088, .048, .0), (.095, .052, .028, .30), (.075, .038, .020, .0), (.060, .034, .021, .0), (.045, .026, .017, .0), (.110, .062, .034, .27)]
WAYS = dict(front=Path([(-7.3, -12.), (-7.7, -7.), (-8.0, -3.), (-8.13, .5), (-7.92, 3.5), (-7.85, 7.), (-8.0, 11.)]), beyond=Path([(-6., -15.), (0.5, -12.), (6.2, -7.5), (8.6, -1.5), (8.2, 4.), (5.2, 9.5), (0., 14.), (-6., 18.)]))
#        way, rows beside it, animals in a row, metres from one to the next, where the middle of the group is on its way at 22.15 s, from where to where it is shown.
#        Behind the tree there are two groups: one runs in from the right and is taken away while the trunk hides it (its middle at 18.7 m), the other starts there and comes out on the left. So nothing pops.
GROUPS = [("front", (.26, -.46), 5, 2.70, None, -99., 99.), ("beyond", (-1.2, .0, 1.2), 4, 2.90, -1.9 + SPEED * .25, -99., 18.7), ("beyond", (-1.2, .0, 1.2), 4, 2.90, 18.7 + SPEED * .16, 18.7, 99.)]


def middle(g, t):
    """metres on its way where the middle of group g is"""
    w = WAYS[g[0]]; return (w.near((-8.1, 2.4)) if g[4] is None else g[4]) + SPEED * (t - 22.15)


def herd(t):
    on = 21.72 <= t <= 22.60; L = _c.get("herd")
    if not on:
        for o, *_ in L or []: o.hide_render = True
        return
    d = data()
    if L is None:
        m = cow_mat(); ME = _c["cows"] = [make_mesh(f"beast_{n}_{i}", d[n + "_v"], d[n + "_F"], d[n + "_k"], m) for i, (n, _) in enumerate(BODIES)]; g = np.random.default_rng(1864); L = _c["herd"] = []; j = 0
        for gr in GROUPS:
            way, rows, n, gap = gr[:4]
            if HERD not in ("both", way): continue
            for r, row in enumerate(rows):
                for i in range(n):
                    o = obj(f"beast_cow_{j:02d}", ME[(j * 3 + i // 2 + r) % 4]); o.color = [c * k for c, k in zip(COATS[(j * 7 + r) % len(COATS)] if j % 9 else COATS[g.integers(10)], (.46, .40, .36, 1.))]; L.append((o, gr, row + g.uniform(-.03, .03) * (1 if way == "front" else 4), (i - (n - 1) / 2 + .5 * (r % 2)) * gap + g.uniform(-.06, .10), (g.uniform(.93, 1.06), 1., g.uniform(.94, 1.06)))); j += 1
    S = R.GAIT["cow"]["S"]
    for me, (n, a) in zip(_c["cows"], BODIES): v, vel = bent(n, d[n + "_W"], d[n + "_v"], a + SPEED * t / S, SPEED * H / S); set_points(me, v, vel)
    for o, gr, side, back, size in L:
        c = middle(gr, t) - (back if gr is GROUPS[2] else 0.); o.hide_render = not gr[5] <= c < gr[6]          # each animal of the last group by itself: as a group they stood beside the trunk all at once
        if not o.hide_render: keys(o, [WAYS[gr[0]].frame(middle(gr, q) - back, side, size, long=1.4) for q in (t - H, t, t + H)])


def dust(t):
    """little clouds that the hooves leave behind, they swell, drift and thin out"""
    on = 21.80 <= t <= 22.60; L = _c.get("dust"); C = bpy.context.scene.cycles
    if on and "tmin" not in _c: _c["tmin"] = C.min_transparent_bounces
    if "tmin" in _c: C.min_transparent_bounces = 12 if on else _c["tmin"]             # else Cycles drops rays in the clouds by chance: white specks
    if not on:
        for o, *_ in L or []: o.hide_render = True
        return
    if L is None:
        me = bpy.data.meshes.new("beast_dust"); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]); me.materials.append(dust_mat()); L = _c["dust"] = []; g = np.random.default_rng(5)
        for gr, n, a, b, r in ((GROUPS[0], 44, -7., 7., .72), (GROUPS[1], 20, 3., 13., 1.05), (GROUPS[2], 20, 24.5, 34., 1.05)):
            if HERD not in ("both", gr[0]): continue
            w = WAYS[gr[0]]
            for i in range(n):
                s = a + (b - a) * (i + g.random()) / n + (middle(gr, 22.15) if gr[0] == "front" else 0.); p, tt = w.at(s); p = p + np.array([tt[1], -tt[0]]) * g.uniform(-.6, 1.4); o = obj(f"beast_dust_{len(L):02d}", me); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
                L.append((o, p, tt, 22.15 + (s - middle(gr, 22.15)) / SPEED + g.uniform(-.09, .16), r * g.uniform(.7, 1.3), g.uniform(.6, 1.)))
    eye = np.array(_c["eye"](t)) if "eye" in _c else np.array([-11.4, 4.9, 1.45])
    for o, p, tt, t0, r, k in L:
        x = (t - t0) / .30; o.hide_render = not 0 < x < 1
        if o.hide_render: continue
        q = p + tt * .5 * x; s = r * (.45 + .75 * x ** .6); z = float(ground.height(*q)) + s * .42; m = Vector((eye[0] - q[0], eye[1] - q[1], eye[2] - z)).to_track_quat("Z", "Y").to_matrix().to_4x4(); m.translation = (q[0], q[1], z); o.matrix_world = m @ Matrix.Diagonal((s * 1.5, s * .8, 1, 1)); o.color = (1, 1, 1, min(1., .85 * k) * float(sm(0, .12, x) * (1 - sm(.35, 1., x)) * (1 - sm(22.38, 22.59, t))))


def film(t):
    a = time.time()
    for f in (bear, herd, dust): f(t)
    _c["s"] = time.time() - a
