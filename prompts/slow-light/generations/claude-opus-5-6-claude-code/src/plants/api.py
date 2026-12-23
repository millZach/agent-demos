"""Plants for the shots. Inside Blender, with the project folder on sys.path:

    from plants import api
    api.scatter(night=.22)                                  every plant of tex/plants.npz, as a few point clouds with instances
    api.scatter("knee tall", max_distance=300, eye=path)    only some kinds; eye may be a list of places the camera passes, the nearest one counts
    i = api.near("clencher", 1.2, 14, 2.0)                  numbers of the plants around a place
    api.scatter(skip={"clencher": i}); o = api.live("clencher", i)       take those out of the crowd and get them as single objects that can move
    api.shut(o[0], .7, frame=40)                            clench a live clencher (0 open .. 1 fist) or roll a live sail (0 open .. 1 scroll)
    c = api.grip(i, te - start, open)                       how far each of them is shut at its own time after the runner's tremor has reached it
    api.plant("tall", 4, opening=.35, at=(3, 9, -6), turn=3.0)           any one plant at any opening, built on the spot
    api.wind(1.5)                                           strength of the wind for everything scattered, 1 = the light air of the film
    api.time(t, eye)                                        film time in seconds and where the eye is: every plant sways as it did when its light left it. Call it for every frame
    api.load("knee", "near")                                the plain collections, if you want to place things yourself

Nothing here needs textures. Materials are made fresh by plants/mats.py, so they use the SlowLight group that is in the scene."""
import bpy, math, pathlib, sys
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent
for q in (str(ROOT / "src"), str(ROOT)):
    if q not in sys.path: sys.path.insert(0, q)
import world
from plants import mats, veil
LIB, PLACES, MARKS = ROOT / "assets" / "plants.blend", ROOT / "tex" / "plants.npz", ROOT / "tex" / "plants_marks.npz"
# how far each level reaches, in metres from the eye (for a picture 1920 wide with a 90 degree lens; `fine` stretches it)
LEVELS = dict(knee=(("near", 7), ("half", 32), ("mid", 110), ("far", 1e9)), tall=(("near", 40), ("half", 140), ("mid", 430), ("far", 1e9)), clencher=(("near", 6), ("half", 22), ("mid", 70), ("far", 150)), horn=(("near", 30), ("half", 75), ("mid", 1e9)),
              trembler=(("near", 14), ("mid", 70), ("far", 1e9)), tuner=(("near", 14), ("mid", 70), ("far", 1e9)), jack=(("near", 14), ("mid", 70), ("far", 1e9)), scribe=(("near", 16), ("half", 44), ("mid", 130), ("far", 1e9)), bob=(("near", 16), ("half", 44), ("mid", 130), ("far", 1e9)), tuft=(("near", 16), ("mid", 90)), litter=(("near", 80),))
SWAY = dict(knee=1.0, tall=.30, tuner=.5)             # how much each kind gives in the wind; the others are stiff (scribes and their balls: class Tremor)
SAILS, FISTS = (0, .25, .5, .75, 1), (1, .8, .55); STEPS = {("knee", "mid"): SAILS, ("knee", "far"): SAILS, ("tall", "mid"): SAILS, ("tall", "far"): SAILS} | {("clencher", v): FISTS for v in ("near", "half", "mid", "far")}          # openings each variant comes in, in the order of the collection
WIND = (-.29, -.957)                                   # it blows from the mountains towards us, a little from the right
_places = _veil = _tremor = None
LITE = 4.4
WAKE = 34.0                                            # degrees a knee-high sail right beside the runner's lane is thrown over

def places():
    global _places
    if _places is None: z = np.load(PLACES); _places = {k: z[k] for k in z.files}
    return _places
def load(kinds="all", detail="all", night=.22):
    """Append collections from the library: {"knee_near": collection, ...}. They are not linked to the scene. Already loaded ones are reused."""
    kinds = list(LEVELS) if kinds == "all" else kinds.replace(",", " ").split() if isinstance(kinds, str) else list(kinds); detail = ("near", "half", "mid", "far") if detail == "all" else (detail,) if isinstance(detail, str) else detail; names = [f"{k}_{d}" for k in kinds for d in detail]; todo = [n for n in names if not (n in bpy.data.collections and bpy.data.collections[n].get("plants"))]
    if todo:
        with bpy.data.libraries.load(str(LIB), link=False) as (src, dst): dst.collections = [n for n in src.collections if n in todo]
        for c in dst.collections: c["plants"] = 1
        finish(dst.collections, night)
    return {n: bpy.data.collections[n] for n in names if n in bpy.data.collections}
def finish(c, night=.22):
    """Swap the named stand-ins for the real materials. c: a collection, or all that were loaded together: they share stand-ins (litter and horns, canes and balls), so none may go before every collection has its own."""
    objects = [o for q in ([c] if hasattr(c, "all_objects") else c) for o in q.all_objects]; old = {s.material for o in objects for s in o.material_slots if s.material and not s.material.get("plants")}; new = {}
    for m in old: new[m] = m.name.split(".")[0].removeprefix("plant "); m.name = "stand-in"
    for m, n in new.items(): new[m] = _finished(n, night)
    for o in objects:
        for s in o.material_slots:
            if s.material in new: s.material = new[s.material]
    for m in old: bpy.data.materials.remove(m)
    bare = sorted({o.name for o in objects for s in o.material_slots if not s.material}); bare and print("PLANTS WITHOUT A MATERIAL (they render white):", bare[:12])
def _finished(n, night):
    key = "done " + n
    if key not in bpy.data.materials: m = mats.get(n.removesuffix(" far"), n.endswith(" far"), night); m.name = key; m["plants"] = 1
    return bpy.data.materials[key]

# ---------------------------------------------------------------- many at once
def _group():
    """Points with pick, rot, size, tone, frost -> instances. The wind leans them: gusts come down from the mountains at 5 m/s, and we see each place as late as its light arrives.
    The sway is a pure function of place, Time and Eye (time() sets both), nothing is taken from the frame number."""
    if "Plants" in bpy.data.node_groups: return bpy.data.node_groups["Plants"]
    g = bpy.data.node_groups.new("Plants", "GeometryNodeTree"); I = g.interface; I.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); I.new_socket("Shapes", in_out="INPUT", socket_type="NodeSocketCollection"); I.new_socket("Sway", in_out="INPUT", socket_type="NodeSocketFloat"); I.new_socket("Time", in_out="INPUT", socket_type="NodeSocketFloat"); I.new_socket("Eye", in_out="INPUT", socket_type="NodeSocketVector"); I.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); L = g.links.new; x = [0]
    def N(t, **k):
        n = g.nodes.new(t); x[0] += 160; n.location = (x[0], 0); [setattr(n, a, b) for a, b in k.items()]; return n
    def put(n, i, v): L(v, n.inputs[i]) if isinstance(v, bpy.types.NodeSocket) else setattr(n.inputs[i], "default_value", v)
    def m(op, *a): n = N("ShaderNodeMath", operation=op); [put(n, i, v) for i, v in enumerate(a)]; return n.outputs[0]
    def at(name, kind): n = N("GeometryNodeInputNamedAttribute", data_type=kind); n.inputs["Name"].default_value = name; return n.outputs[0]
    i, o = N("NodeGroupInput"), N("NodeGroupOutput"); ci = N("GeometryNodeCollectionInfo"); L(i.outputs[1], ci.inputs[0]); ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True; ip = N("GeometryNodeInstanceOnPoints"); ip.inputs["Pick Instance"].default_value = True
    P = N("GeometryNodeInputPosition").outputs[0]; D = N("ShaderNodeVectorMath", operation="DISTANCE"); put(D, 0, P); L(i.outputs[4], D.inputs[1]); t = m("SUBTRACT", i.outputs[3], m("DIVIDE", D.outputs["Value"], world.C)); s = N("ShaderNodeSeparateXYZ"); put(s, 0, P); tone = at("tone", "FLOAT")
    gust = N("ShaderNodeTexNoise", noise_dimensions="4D"); c = N("ShaderNodeCombineXYZ"); put(c, 0, m("SUBTRACT", s.outputs[0], m("MULTIPLY", t, 5 * WIND[0]))); put(c, 1, m("SUBTRACT", s.outputs[1], m("MULTIPLY", t, 5 * WIND[1]))); put(gust, "Vector", c.outputs[0]); put(gust, "W", m("MULTIPLY", t, .16)); put(gust, "Scale", .13); put(gust, "Detail", 2.0); push = m("MAXIMUM", m("MULTIPLY", m("SUBTRACT", gust.outputs[0], .34), 9.0), 0.0)
    ph = m("MULTIPLY", tone, 41.0); own = m("MULTIPLY", m("SINE", m("ADD", m("MULTIPLY", t, m("ADD", 5.2, m("MULTIPLY", tone, 2.6))), ph)), m("ADD", .22, m("MULTIPLY", push, .28))); a = m("MULTIPLY", i.outputs[2], m("MULTIPLY", m("ADD", push, own), math.radians(1.0))); b = m("MULTIPLY", i.outputs[2], m("MULTIPLY", m("SINE", m("ADD", m("MULTIPLY", t, m("ADD", 3.1, tone)), m("MULTIPLY", tone, 97.0))), m("MULTIPLY", m("ADD", .3, push), math.radians(.9))))
    A = N("FunctionNodeAxisAngleToRotation"); put(A, 0, (-WIND[1], WIND[0], 0)); put(A, 1, a); B = N("FunctionNodeAxisAngleToRotation"); put(B, 0, (0, 0, 1)); put(B, 1, b); e = N("FunctionNodeEulerToRotation"); L(at("rot", "FLOAT_VECTOR"), e.inputs[0]); r1 = N("FunctionNodeRotateRotation", rotation_space="LOCAL"); L(e.outputs[0], r1.inputs[0]); L(B.outputs[0], r1.inputs[1]); r2 = N("FunctionNodeRotateRotation", rotation_space="GLOBAL"); L(r1.outputs[0], r2.inputs[0]); L(A.outputs[0], r2.inputs[1])
    # the runner's wake: it throws the leaves beside its lane over, along its way and away from it, they swing back in a second. In each leaf's own time, so the wave runs through the plants with both of its images, to the right and to the left
    import plan; R = plan.RUNNER; u = m("MAXIMUM", m("SUBTRACT", t, m("ADD", R["passes"], m("DIVIDE", m("SUBTRACT", s.outputs[0], R["x"]), R["v"]))), 0.0); off = m("SUBTRACT", s.outputs[1], R["y"]); by = m("MINIMUM", m("EXPONENT", m("DIVIDE", m("SUBTRACT", 1.3, m("ABSOLUTE", off)), 1.8)), 1.0); fade = m("EXPONENT", m("DIVIDE", u, m("SUBTRACT", -.36, m("MULTIPLY", tone, .12)))); swing = m("SINE", m("MULTIPLY", u, m("ADD", 6.4, m("MULTIPLY", tone, 2.4))))
    W = N("FunctionNodeAxisAngleToRotation"); ax = N("ShaderNodeCombineXYZ"); put(ax, 0, m("MULTIPLY", m("SIGN", off), -.62)); put(ax, 1, .78); L(ax.outputs[0], W.inputs[0]); put(W, 1, m("MULTIPLY", m("MULTIPLY", i.outputs[2], math.radians(WAKE)), m("MULTIPLY", m("MULTIPLY", by, 1.5), m("MULTIPLY", fade, swing)))); r3 = N("FunctionNodeRotateRotation", rotation_space="GLOBAL"); L(r2.outputs[0], r3.inputs[0]); L(W.outputs[0], r3.inputs[1])
    L(i.outputs[0], ip.inputs["Points"]); L(ci.outputs[0], ip.inputs["Instance"]); L(at("pick", "INT"), ip.inputs["Instance Index"]); L(r3.outputs[0], ip.inputs["Rotation"]); L(at("size", "FLOAT"), ip.inputs["Scale"]); L(ip.outputs[0], o.inputs[0]); return g
def seed(at):
    """A number between 0 and 1 for each plant, from its place alone: the same in every section of the film, scattered or live."""
    a = np.atleast_2d(np.asarray(at, float)); return np.clip((np.sin(np.round(a[:, 0], 3) * 12.9898 + np.round(a[:, 1], 3) * 78.233) * 43758.5453) % 1.0, 1e-4, 1.0)
def points(name, at, rot, size, pick, tone, frost, shapes, sway=0.0, clay=None):
    me = bpy.data.meshes.new(name); me.vertices.add(len(at)); me.vertices.foreach_set("co", np.ascontiguousarray(at, "f4").ravel())
    for n, t, v in (("rot", "FLOAT_VECTOR", rot), ("size", "FLOAT", size), ("pick", "INT", pick), ("tone", "FLOAT", tone), ("frost", "FLOAT", frost), ("seed", "FLOAT", seed(at))): me.attributes.new(n, t, "POINT").data.foreach_set("vector" if t == "FLOAT_VECTOR" else "value", np.ascontiguousarray(v, "i4" if t == "INT" else "f4").ravel())
    if clay is not None: me.attributes.new("clay", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.ascontiguousarray(clay, "f4").ravel())
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o["plants"] = 1; o["sway"] = float(sway); md = o.modifiers.new("plants", "NODES"); md.node_group = _group(); _set(md, "Shapes", shapes); _set(md, "Sway", float(sway)); _set(md, "Eye", tuple(world.EYE)); return o
def _set(md, name, v): key = next(s.identifier for s in md.node_group.interface.items_tree if s.name == name and s.in_out == "INPUT"); getattr(md.properties.inputs, key).value = v
def time(t, eye=None):
    """Film time in seconds and the place of the eye. The same pair gives the same picture, in any order."""
    for o in bpy.data.objects:
        if o.get("plants") and "plants" in o.modifiers and o["sway"]: md = o.modifiers["plants"]; _set(md, "Time", float(t)); _set(md, "Eye", tuple(float(q) for q in (world.EYE if eye is None else eye))); o.update_tag()
    if _tremor: _tremor.pose(float(t), world.EYE if eye is None else eye)
    if _veil: _veil.pose(float(t), world.EYE if eye is None else eye)          # the beards in the gap part before our face
def wind(k=1.0):
    """Strength of the wind for everything scattered."""
    for o in bpy.data.objects:
        if o.get("plants") and "plants" in o.modifiers: _set(o.modifiers["plants"], "Sway", o["sway"] * k); o.update_tag()

def _euler(R):
    """Matrices (n,3,3) to x, y, z angles as Blender counts them."""
    return np.stack([np.arctan2(R[:, 2, 1], R[:, 2, 2]), -np.arcsin(np.clip(R[:, 2, 0], -1, 1)), np.arctan2(R[:, 1, 0], R[:, 0, 0])], -1)
def _matrix(e):
    (sx, sy, sz), (cx, cy, cz) = np.sin(e).T, np.cos(e).T; o, l = np.zeros(len(e)), np.ones(len(e)); X = np.stack([l, o, o, o, cx, -sx, o, sx, cx], -1).reshape(-1, 3, 3); Y = np.stack([cy, o, sy, o, l, o, -sy, o, cy], -1).reshape(-1, 3, 3); Z = np.stack([cz, -sz, o, sz, cz, o, o, o, l], -1).reshape(-1, 3, 3); return Z @ Y @ X
def spread(kind):
    """Places of one kind as at, rot, size, number of the shape, opening, tone, frost and which entry of the file each came from. Horn clusters become their single horns and bases."""
    p = places(); g = lambda k: p[f"{kind}_{k}"]; at, rot, size, kd, op, tone, frost = g("at").astype(float), np.concatenate([g("lean"), g("turn")[:, None]], 1).astype(float), g("size").astype(float), g("kind").astype(int), g("open").astype(float), g("tone"), g("frost"); who = np.arange(len(at))
    if kind != "horn": return at, rot, size, kd, op, tone, frost, who
    from plants import horn
    one = kd < 10; out = [[a[one]] for a in (at, rot, size, kd, op, tone, frost, who)]; M = _matrix(rot)
    for j in range(3):
        q = np.flatnonzero(kd == 10 + j)
        if not len(q): continue
        for i, D in horn.placed(j) + [(6 + j, np.eye(4))]:
            k = np.linalg.norm(D[:3, 0]); R = M[q] @ (D[:3, :3] / k); T = at[q] + (M[q] @ D[:3, 3]) * size[q][:, None]; [o.append(v) for o, v in zip(out, (T, _euler(R), size[q] * k, np.full(len(q), 7 + i), op[q], (tone[q] + i * .37) % 1, frost[q], q))]
    return [np.concatenate(o) for o in out]
def _rest(c, kind):
    """Near shapes for the crowd: without shape keys. Clenchers also get two half-shut copies each."""
    for o in list(c.all_objects):
        if o.type != "MESH" or not o.data.shape_keys: continue
        if kind == "clencher":
            K = o.data.shape_keys.key_blocks; n = len(o.data.vertices); co = lambda k: (lambda a: (K[k].data.foreach_get("co", a), a)[1])(np.empty(3 * n, "f4")); A = {a: co(a) for a in ("c02", "c04", "c06")}
            for t, v in (("a", A["c02"]), ("b", .75 * A["c04"] + .25 * A["c06"])): q = o.copy(); q.data = o.data.copy(); q.shape_key_clear(); q.data.vertices.foreach_set("co", v); q.data.update(); q.name = f"{o.name}_{t}"; c.objects.link(q)
        o.shape_key_clear()
def scatter(what="all", max_distance=1e9, eye=None, night=.22, sway=1.0, skip=None, fine=1.0, min_distance=0.0):
    """Every plant of tex/plants.npz up to max_distance metres from the eye. Returns the objects. fine > 1 keeps the good shapes further out (long lens, large picture)."""
    global _veil, _tremor
    try: _tremor = Tremor() if sway and "scribe_at" in places() else None
    except Exception as e: import traceback; traceback.print_exc(); print("the scribes stand still:", type(e).__name__, e); _tremor = None
    E = np.atleast_2d(np.array(world.EYE if eye is None else eye, float)); kinds = [k for k in LEVELS if f"{k}_at" in places()] if what == "all" else what.replace(",", " ").split() if isinstance(what, str) else list(what); out = []; count = {}
    for kind in kinds:
        at, rot, size, kd, op, tone, frost, who = spread(kind); d = np.min([np.linalg.norm(at - e, axis=1) for e in E], 0); ok = (d <= max_distance) & (d >= min_distance)
        if skip and kind in skip: ok &= ~np.isin(who, skip[kind])
        if kind == "tuft" and veil.GAP.exists():                          # the gap has its own rock and its own beards, which move (plants/veil.py)
            ok &= ~veil.inside(at[:, 0], at[:, 1])
            if np.linalg.norm(E - (1.3, 8.3, -1.5), axis=1).min() < min(20, max_distance):
                try: _veil = veil.Veil(night); out += _veil.o
                except Exception as e: import traceback; traceback.print_exc(); print("beards in the gap are missing:", type(e).__name__, e); _veil = None
        lo = 0.0
        for level, far in LEVELS[kind]:
            hi = far * fine; q = ok & (d >= lo) & (d < hi); lo = hi
            if not q.any(): continue
            c = load(kind, level, night)[f"{kind}_{level}"]; st = STEPS.get((kind, level)); pick = kd[q] * len(st) + np.abs(op[q][:, None] - np.array(st)).argmin(1) if st else kd[q]
            if level == "near": _rest(c, kind)
            o = points(f"{kind} {level}", at[q], rot[q], size[q], pick, tone[q], frost[q], c, sway * SWAY.get(kind, 0), places()[f"{kind}_clay"][who[q]] if f"{kind}_clay" in places() else None); _tremor.add(kind, o, who[q], rot[q]) if kind in ("scribe", "bob") and _tremor else None; o.visible_diffuse = level in ("near", "half") or lo <= 116; out.append(o); count[f"{kind} {level}"] = int(q.sum())
    if "scribe" in kinds and MARKS.exists() and min_distance < 48: out += writing(night)
    print("plants:", ", ".join(f"{k} {v}" for k, v in count.items())); return out
def writing(night=.22):
    """The pans of dust under the scribes' balls with all they have written (plants/marks.py)."""
    try:
        z = np.load(MARKS); v, t = z["co"], z["tri"]; me = bpy.data.meshes.new("scribe pans"); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel()); me.loops.add(t.size); me.loops.foreach_set("vertex_index", t.ravel()); me.polygons.add(len(t)); me.polygons.foreach_set("loop_start", np.arange(0, t.size, 3, dtype="i4")); me.polygons.foreach_set("use_smooth", np.ones(len(t), bool)); me.attributes.new("col", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", z["col"].ravel()); me.attributes.new("groove", "FLOAT", "POINT").data.foreach_set("value", z["groove"]); me.update(); me.materials.append(_finished("scribe pan", night)); o = bpy.data.objects.new("scribe pans", me); bpy.context.collection.objects.link(o); return [o]
    except Exception as e: import traceback; traceback.print_exc(); print("no writing under the scribes:", type(e).__name__, e); return []

class Tremor:
    """The scribes feel the ground: a cane quivers when the runner goes by, its ball lags behind and then swings slowly to rest. Between times the light air rocks the balls a little. Pure functions of each plant's own time."""
    def __init__(s):
        import plan
        from plants import scribe
        p = places(); s.o = []; a, k = p["scribe_at"].astype(float), p["scribe_kind"].astype(int); R = _matrix(np.concatenate([p["scribe_lean"], p["scribe_turn"][:, None]], 1).astype(float)); b, m, d = p["bob_at"].astype(float), p["bob_kind"].astype(int), p["bob_size"].astype(float); tips = np.array([q["tip"] for q in scribe.BOBS]); own = np.array([q["i"] for q in scribe.BOBS]); s.foot = a; s.owner = np.zeros(len(b), int)
        for i in range(len(b)): j = np.flatnonzero(k == own[m[i]]); T = a[j] + np.einsum("nij,j->ni", R[j], tips[m[i]]) * p["scribe_size"][j][:, None]; s.owner[i] = j[np.argmin(np.linalg.norm(T - b[i], axis=1))]
        D = np.array([q["D"] for q in scribe.BOBS])[m] * d; r = np.random.default_rng(66); s.w = np.sqrt(9.81 / np.maximum(D, .4)); s.ph = r.uniform(0, 6.283, (len(b), 4)); s.b = b; s.t0 = plan.RUNNER["passes"] + (a[:, 0] - plan.RUNNER["x"]) / plan.RUNNER["v"]; s.amp = np.minimum(1, (5.0 / np.maximum(np.abs(a[:, 1] - plan.RUNNER["y"]), .5)) ** 1.1); s.f = r.uniform(1.7, 2.5, len(a)); s.side = r.uniform(-.6, .6, len(a)); s.last = None
    def add(s, kind, o, who, rot): s.o.append((kind, o, who, _matrix(rot)))
    def pose(s, t, eye):
        key = (float(t), *(float(q) for q in eye))
        if key == s.last: return
        s.last = key; te = t - np.linalg.norm(s.foot + (0, 0, 1.6) - np.asarray(eye, float), axis=1) / world.C; u = te - s.t0; up = lambda x, a: np.clip(x / a, 0, 1) ** 2 * (3 - 2 * np.clip(x / a, 0, 1))
        q = np.radians(.62) * s.amp * up(u + .7, .7) * np.exp(-np.maximum(u, 0) / 1.9) * np.sin(6.283 * s.f * u); turn = lambda x, y: _matrix(np.stack([x, y, 0 * x], -1)); C = turn(q, q * s.side); i = s.owner; v, g = u[i], s.amp[i]; A = np.radians(6.5) * g * up(v, .9) * np.exp(-np.maximum(v, 0) / 7.5); still = np.radians(.55) * (np.sin(s.w * te[i] + s.ph[:, 0]) + .7 * np.sin(.91 * s.w * te[i] + s.ph[:, 1])); still2 = np.radians(.45) * (np.sin(s.w * te[i] + s.ph[:, 2]) + .7 * np.sin(1.08 * s.w * te[i] + s.ph[:, 3]))
        B = turn(A * np.sin(s.w * v) + still, .45 * A * np.sin(s.w * v * .97 + 1.1) * up(v, 2.0) + still2); top = s.foot[i] + np.einsum("nij,nj->ni", C[i], s.b - s.foot[i])
        for kind, o, who, R in s.o:
            e = _euler((C if kind == "scribe" else B)[who] @ R).astype("f4"); o.data.attributes["rot"].data.foreach_set("vector", e.ravel())
            if kind == "bob": o.data.vertices.foreach_set("co", top[who].astype("f4").ravel())
            o.data.update(); o.update_tag()

# ---------------------------------------------------------------- one at a time
def near(kind, x, y, r):
    """Numbers of the plants of a kind within r metres of a place, nearest first."""
    a = places()[f"{kind}_at"]; d = np.hypot(a[:, 0] - x, a[:, 1] - y); i = np.flatnonzero(d < r); return i[np.argsort(d[i])]
def live(kind, numbers, night=.22):
    """Single objects with shape keys for some of the scattered plants (sails and clenchers), standing where the scatter had them.
    Clenchers farther than LITE metres from the place where we stop get a mesh with a fifth of the points: a hundred of them move at once."""
    p = places(); out = []; numbers = np.atleast_1d(numbers); level = {int(i): "near" for i in numbers}
    if kind == "clencher": import plan; a = p["clencher_at"][numbers]; level = {int(i): "lite" if d > LITE else "near" for i, d in zip(numbers, np.linalg.norm(a - (*plan.STAND, a[:, 2].mean() + 2.7), axis=1))}
    with bpy.data.libraries.load(str(LIB), link=False) as (src, dst): have = set(src.objects); level = {i: v if f"{kind}_{v}_00" in have else "near" for i, v in level.items()}; dst.objects = sorted({f"{kind}_{v}_{int(p[f'{kind}_kind'][i]):02d}" for i, v in level.items()} & have)
    got = {tuple(o.name.split(".")[0].split("_")[1:]): o for o in dst.objects}; tmp = bpy.data.collections.new("tmp"); [tmp.objects.link(o) for o in got.values()]; finish(tmp, night); bpy.data.collections.remove(tmp)
    for i in numbers:
        s = got[level[int(i)], f"{int(p[f'{kind}_kind'][i]):02d}"]; o = s.copy(); o.data = s.data.copy(); o.name = f"{kind} live {i}"; bpy.context.collection.objects.link(o); o.location = p[f"{kind}_at"][i]; o.rotation_euler = (*p[f"{kind}_lean"][i], p[f"{kind}_turn"][i]); o.scale = (float(p[f"{kind}_size"][i]),) * 3; o["number"] = int(i); o["seed"] = float(seed(p[f"{kind}_at"][i])[0]); o["tone"] = float(p[f"{kind}_tone"][i]); out.append(o)
        if f"{kind}_clay" in p: o["clay"] = [float(q) for q in p[f"{kind}_clay"][i]]
        if kind in ("knee", "tall"): shut(o, 1 - float(p[f"{kind}_open"][i]))
    return out
def shut(o, c, frame=None):
    """0 open .. 1 shut, for a live clencher or sail. With a frame number it is keyed there. In between two built poses the points move straight, so key a fast clench in a few steps: fist(o, start)."""
    ks = [k for k in o.data.shape_keys.key_blocks if k.name != "Basis"]; at = np.array([0.0] + [int(k.name[1:]) / 10 if k.name[0] == "c" else 1 - int(k.name[1:]) / 100 for k in ks]); c = float(np.clip(c, 0, 1)); j = int(np.clip(np.searchsorted(at, c) - 1, 0, len(at) - 2)); f = (c - at[j]) / (at[j + 1] - at[j])
    for n, k in enumerate(ks, 1): k.value = f if n == j + 1 else 1 - f if n == j else 0.0; k.keyframe_insert("value", frame=frame) if frame is not None else None
def grip(who, after, open=0.0):
    """How far each clencher of a crowd is shut when the ground trembles, 0 open .. 1 fist. who: their numbers, after: seconds since the tremor reached each of them (its own time, minus the moment it feels the runner), open: how far shut each was before.
    No two do the same: small ones snap in a sixth of a second, big ones need twice as long; they hold at 0.6 to 1; towards the rim of the crowd (7 m from where we stand) more and more only twitch. A second or two later one in three loosens again, and after half a minute all have opened. A pure function of its input."""
    import plan
    p = places(); who, after = np.atleast_1d(who).astype(int), np.atleast_1d(after).astype(float); n = len(p["clencher_at"]); D = np.random.default_rng(3107).random((n, 6))[who]; at, size = p["clencher_at"][who], p["clencher_size"][who].astype(float); ease = lambda x: np.clip(x, 0, 1) ** 3 * (10 - 15 * np.clip(x, 0, 1) + 6 * np.clip(x, 0, 1) ** 2)
    d = np.hypot(at[:, 0] - plan.STAND[0], at[:, 1] - plan.STAND[1]); calm = D[:, 0] < ease((d - 3.6) / 3.6) * .92; hold = np.where(calm, .08 + .22 * D[:, 1], .60 + .40 * D[:, 1] ** .7); u = np.clip(after / np.clip(.12 + .17 * size, .15, .42), 0, 1); c = open + np.maximum(hold - open, 0) * (1 - (1 - u) ** 2.6 * np.cos(2.4 * u))
    slack = np.where(D[:, 2] < .36, .14 + .20 * D[:, 3], .05 * D[:, 3]) * ease((after - 1.1 - 1.0 * D[:, 4]) / (1.3 + 1.4 * D[:, 5])); return c - np.minimum(slack, np.maximum(c - open, 0)) - np.maximum(c - open - slack, 0) * ease((after - 7 - 9 * D[:, 4]) / 16)
def fist(o, start, fps=world.FPS, seconds=.28, hold=1.0):
    """A clencher snapping shut from frame `start`: fast, a little too far, then settling."""
    n = max(3, int(round(seconds * fps)))
    for i in range(n + 1): u = i / n; shut(o, hold * (1 - (1 - u) ** 2.6 * math.cos(u * 2.4)), start + i)
def plant(kind, i, opening=1.0, at=(0, 0, 0), turn=None, size=1.0, detail="near", night=.22):
    """Build one plant at any opening (clenchers: 1 open .. 0 fist) and put it in the scene. turn in radians; sails look at the sun if you leave it out."""
    from plants import geo, sail, clencher, horn, extra, litter
    M = dict(knee=lambda q: sail.sail(sail.KNEE[i], opening, getattr(sail, q)), tall=lambda q: sail.sail(sail.TALL[i], opening, getattr(sail, q)), clencher=lambda q: clencher.clencher(i, 1 - opening, getattr(clencher, q)), horn=lambda q: horn.horn(i, getattr(horn, q)) if i < 6 else horn.broken(getattr(horn, q)), trembler=lambda q: extra.trembler(i, getattr(extra, q)), tuner=lambda q: extra.tuner(i, getattr(extra, q)), jack=lambda q: extra.jack(i, getattr(extra, q)), litter=lambda q: litter.litter(i, getattr(litter, q)))[kind](detail.upper()); far = detail in ("mid", "far"); mt = []
    for n in mats.SETS[dict(knee="sail").get(kind, kind)][:int(M.mat.max()) + 1]:
        mt.append(_finished(n + (" far" if far else ""), night))
    o = bpy.data.objects.new(f"{kind} {i}", geo.to_blender(M, f"{kind} {i}", mt)); bpy.context.collection.objects.link(o); o.location = at; o.rotation_euler = (0, 0, (math.radians(180 - world.SUN_AZ) if kind in ("knee", "tall") else 0.0) if turn is None else turn); o.scale = (size,) * 3; return o
