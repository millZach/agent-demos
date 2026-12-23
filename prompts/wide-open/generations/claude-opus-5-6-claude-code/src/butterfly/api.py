"""The blue morpho. In Blender on the farm:

  import parts; bf = parts.get("butterfly")
  h = bf.load(q, lod=0)            the hero (238,000 points + 205,000 hair points, about .6 GB). A run that never comes near it (look.RANGE outside CLOSE) gets lod 1 by itself. q "rough" drops the short fur. lod=1 (1574 points) or 2 (150): body and two wings
  bf.animate(h, f0, f1)            the whole performance in the room: 5.3 to 24.6 s and 62.3 to 70.0 s; scaled to 0 outside. Any lod. May be called for several stretches
  bf.focus(t)                      -> (distance, f-stop) that keeps its wings sharp in our eyes: use it from 6.3 to 9.4 s, 22.9 to 24.95 s and 67.3 to 69.5 s
  bf.flock(h, f0, f1, n=3000)      58.3 to 64.3 s: thousands bursting from our eyes. No keyframes (it reads the clock itself). h may be None
  bf.phases(lod=2, n=24)           -> n objects, each a whole butterfly (one mesh) at wing-beat phase i / n: 0 = wings up, .5 = down. Origin between the wings, +y = head, +z = back. Not in the scene: instance them
  bf.at_phase(p, lod=1)            -> one mesh at any phase p. bf.angle(p) = the wing angle there (degrees, 0 = flat, 90 = shut above the back)
  g = bf.giant(q); bf.animate_giant(g, f0, f1, place)    the ship with galaxies in its wings. place(t) -> dict(pos, ahead, up, span (metres)); one wing beat a bar
"""
import math, os, sys
_me = os.path.dirname(os.path.abspath(__file__))
for _p in (_me, os.path.join(os.path.dirname(_me), "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import bpy, numpy as np
import clock, eyes, look
import perform

FILE = f"{look.HERE}/assets/butterfly.blend"; HINGE = (2.6, 0.0, 1.2)      # mm, of the light versions' wings
angle = perform.flap; focus = perform.focus


class Handle:
    pass


def _fetch(name):
    c = bpy.data.collections.get(name)
    if not c:
        with bpy.data.libraries.load(FILE, link=False) as (a, b):
            b.collections = [name]
        c = b.collections[0]
    return c


CLOSE = ((5.2, 28.9), (65.0, 70.1))        # film seconds when it is near enough to our eyes to need every scale


def load(q="final", lod=0, collection=None):
    """lod=0 is the hero, but a run (look.RANGE) that never comes near it gets the light one by itself: 1.1 GB less. It is out of view from 63.0 to 65.2 s, so nobody sees the change."""
    run = getattr(look, "RANGE", None)
    if lod == 0 and run and not any(run[0] / 60 <= b and run[1] / 60 >= a for a, b in CLOSE):
        lod = 1
    h = Handle(); h.lod, h.q, s = lod, q, collection or bpy.context.scene.collection
    if lod == 0:
        c = _fetch("butterfly"); s.children.link(c); h.collection = c; h.parts = {o.name.replace("butterfly_", "").split(".")[0]: o for o in c.objects}; h.root = h.parts.pop("root")
        if q == "rough":
            for k in ("fur_abdomen", "fur_waist", "fur_head", "fur_palps"):
                o = h.parts.pop(k, None)
                if o:
                    bpy.data.objects.remove(o)
    else:
        src = _fetch("butterfly_light"); c = bpy.data.collections.new(f"butterfly_lod{lod}"); s.children.link(c); h.collection = c; h.root = bpy.data.objects.new("butterfly_root", None); c.objects.link(h.root); h.root.rotation_mode = "QUATERNION"; h.parts = {}
        for k in ("body", "wing_R", "wing_L"):
            o = src.objects[f"butterfly_{lod}_{k}"].copy(); c.objects.link(o); o.parent = h.root; o.rotation_mode = "QUATERNION"; h.parts[k] = o; o.location = (0, 0, 0) if k == "body" else np.array(HINGE) * [1 if k[-1] == "R" else -1, 1, 1] * .001
    return h


def _kick(h):
    """A small soft light that only the wings can feel, placed where the blue scales mirror it to our eyes: it stands in for the bright patch of evening sky a real morpho would catch."""
    l = bpy.data.lights.new("butterfly_kick", "AREA"); l.shape = "DISK"; l.size = .30; l.color = (1.0, .97, .92); l.energy = 0; o = bpy.data.objects.new("butterfly_kick", l); h.collection.objects.link(o); o.rotation_mode = "QUATERNION"; o.visible_camera = False
    c = bpy.data.collections.new("butterfly_kick_wings")
    for k, w in h.parts.items():
        if k[:2] in ("F_", "H_") or k.startswith("wing"):
            c.objects.link(w)
    o.light_linking.receiver_collection = c; h.kick = o


def _behind(h, f0, T, rows):
    """The moment over our eyes: the bright opening of the roof stands behind the wings and shines through them."""
    S = clock.smooth; on = [S(22.5, 23.3, t) * (1 - S(24.45, 24.6, t)) for t in T]; b = getattr(h, "behind", None)
    if not b:
        l = bpy.data.lights.new("butterfly_behind", "AREA"); l.shape = "DISK"; l.size = .34; l.color = (1.0, .92, .80); l.energy = 0; b = h.behind = bpy.data.objects.new("butterfly_behind", l); h.collection.objects.link(b); b.visible_camera = False; b.light_linking.receiver_collection = h.kick.light_linking.receiver_collection
        c = bpy.data.collections.new("butterfly_behind_blockers"); b.light_linking.blocker_collection = c                      # the wings do not shade each other: shut wings glow like open ones. Only the body stays dark
        for k, o in h.parts.items():
            if k[:2] not in ("F_", "H_") and o.type == "MESH":
                c.objects.link(o)
    look.keys(b, "location", f0 - 1, [r["root"][:3, 3] + np.array([.05, .07, .46]) for r in rows]); look.keys(b.data, "energy", f0 - 1, [2.7 * k * (1 + .6 * S(23.86, 23.95, t)) * (1 - .85 * S(24.04, 24.08, t) * (1 - S(24.17, 24.23, t))) for k, t in zip(on, T)])          # an area light looks down by itself
    for m in {w.data.materials[0].name: w.data.materials[0] for k, w in h.parts.items() if k[:2] in ("F_", "H_")}.values():
        look.keys(m.node_tree, 'nodes["lit"].outputs[0].default_value', f0 - 1, on)


def write(h, f0, rows):
    """Keys a list of poses (perform.pose dicts, with an optional size) from film frame f0 on."""
    def rot(name, ms):
        q = np.array([perform.quat(m[:3, :3] / np.linalg.norm(m[:3, 0])) for m in ms])
        for i in range(1, len(q)):
            if q[i] @ q[i - 1] < 0:
                q[i] = -q[i]
        old = getattr(h, "last", {}).get((name, f0 - 1))
        if old is not None and old @ q[0] < 0:
            q = -q
        return q
    look.keys(h.root, "location", f0, [r["root"][:3, 3] for r in rows]); look.keys(h.root, "rotation_quaternion", f0, rot("root", [r["root"] for r in rows])); look.keys(h.root, "scale", f0, [[r.get("size", 1.0)] * 3 for r in rows])
    for k, o in h.parts.items():
        src = k if k in rows[0]["parts"] else {"wing_R": "F_R", "wing_L": "F_L"}.get(k)
        if not src:
            continue
        look.keys(o, "rotation_quaternion", f0, rot(k, [r["parts"][src] for r in rows]))
        if k.startswith("leg"):
            look.keys(o, "location", f0, [r["parts"][src][:3, 3] for r in rows])
        for n, _ in (rows[0]["keys"].get(k) or {}).items():
            look.keys(o.data.shape_keys, f'key_blocks["{n}"].value', f0, [r["keys"][k][n] for r in rows])


def _hold(t):
    """The pose at t, or the nearest one it has, shrunk to nothing."""
    p = perform.pose(t)
    if p is None:
        near = min((x for ab in perform.THERE for x in ab), key=lambda x: abs(x - t)); p = dict(perform.pose(near)); p["size"] = 0.0
    return p


def animate(h, f0, f1, kick=1.0):
    """kick: strength of the small helper light on the wings while it sits on the cup (0 = none)."""
    T = [f / 60 for f in range(f0 - 1, f1 + 2)]; rows = [_hold(t) for t in T]; write(h, f0 - 1, rows)
    if kick and h.lod == 0:
        if not hasattr(h, "kick"):
            _kick(h)
        S = clock.smooth; loc, rot, power = [], [], []
        for t, r in zip(T, rows):
            p = r["root"][:3, 3]; n = r["root"][:3, 2]; k = S(7.0, 7.09, t) if t < 40 else S(63.88, 64.02, t); n = perform.unit(n * k + (r["root"] @ r["parts"]["F_L"])[:3, 2] * (1 - k)) if k < 1 and (t < 20 or t > 60) else n; v = perform.unit(eyes.eye(t)["pos"] - p); d = perform.unit(2 * (n @ v) * n - v); loc.append(p + d * .42); rot.append(perform.quat(perform.frame([d[1], -d[0], 1e-3], d)))
            power.append(kick * .55 * (S(6.88, 6.95, t) * (1 + 1.0 * S(6.92, 7.0, t) * (1 - S(7.2, 7.9, t))) * (1 - S(13.3, 13.6, t)) + 2.0 * S(23.98, 24.05, t) * (1 - S(24.20, 24.31, t)) if t < 40 else S(63.6, 63.94, t) * (1 - S(69.05, 69.5, t))))
        rot = np.array(rot)
        for i in range(1, len(rot)):
            rot[i] = -rot[i] if rot[i] @ rot[i - 1] < 0 else rot[i]
        look.keys(h.kick, "location", f0 - 1, loc); look.keys(h.kick, "rotation_quaternion", f0 - 1, rot); look.keys(h.kick.data, "energy", f0 - 1, power)
        if f1 >= 22.4 * 60 and f0 <= 24.7 * 60:
            _behind(h, f0, T, rows)


# ---------------------------------------------------------------- the light versions
def at_phase(p, lod=1, deep=1.0, name=None):
    """One mesh object of the whole butterfly at wing-beat phase p (0 to 1). Not linked to the scene."""
    src = _fetch("butterfly_light"); phi = perform.flap(p, deep); V, F, U, B, o = [], [], [], [], 0
    for k in ("body", "wing_R", "wing_L"):
        m = src.objects[f"butterfly_{lod}_{k}"].data; v = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", v); v = v.reshape(-1, 3); sg = {"body": 0, "wing_R": 1, "wing_L": -1}[k]
        if sg:
            bendy = np.abs(v[:, 0]) / .066; v = v + np.c_[0 * bendy, 0 * bendy, .0085 * math.sin(2 * math.pi * p) * bendy**2]; v = v @ perform.ry(-phi * sg).T + np.array(HINGE) * [sg, 1, 1] * .001
        lv = np.empty(len(m.loops), int); m.loops.foreach_get("vertex_index", lv); n = np.empty(len(m.polygons), int); m.polygons.foreach_get("loop_total", n); uv = np.empty(len(m.loops) * 2); m.uv_layers[0].data.foreach_get("uv", uv); V.append(v); F.append((lv + o, n)); U.append(uv); B.append(np.full(len(v), float(sg == 0))); o += len(v)
    r = bpy.data.meshes.new(name or f"butterfly_{lod}_p{int(round(p * 1000)):04d}"); V = np.vstack(V); lv, n = np.concatenate([f[0] for f in F]), np.concatenate([f[1] for f in F]); r.vertices.add(len(V)); r.vertices.foreach_set("co", V.ravel()); r.loops.add(len(lv)); r.loops.foreach_set("vertex_index", lv); r.polygons.add(len(n)); r.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(n)[:-1]]); r.polygons.foreach_set("use_smooth", np.ones(len(n), bool))
    r.uv_layers.new(name="UVMap").data.foreach_set("uv", np.concatenate(U)); r.attributes.new("body", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(B)); r.update(calc_edges=True); r.materials.append(src.objects[f"butterfly_{lod}_body"].data.materials[0]); return bpy.data.objects.new(r.name, r)


def phases(lod=2, n=24, deep=1.0):
    c = bpy.data.collections.get(f"butterfly_phases_{lod}_{n}")
    if not c:
        c = bpy.data.collections.new(f"butterfly_phases_{lod}_{n}"); c.use_fake_user = True
        for i in range(n):
            c.objects.link(at_phase(i / n, lod, deep, f"butterfly_{lod}_{n}_phase_{i:02d}"))
    return list(c.objects)


def flock(h, f0, f1, n=3000):
    import flock as _f
    if f1 / 60 < 57.9 or f0 / 60 > 64.7:
        return None
    return _f.make(_fetch("butterfly_light"), n)


# ---------------------------------------------------------------- as big as a ship
def giant(q="final"):
    import nodes, galaxies
    h = load(q, 0); h.collection.name = "butterfly_giant"
    for k in ("F_R", "F_L", "H_R", "H_L"):
        h.parts[k].data.materials[0] = nodes.wing(k[0] + k[2], k[2] == "L", galaxies.inside)
    return h


def animate_giant(h, f0, f1, place):
    """place(t) -> dict(pos, ahead, up, span): where it is (metres), where its head points, its back, and the width of its open wings (metres)."""
    rows = []
    for f in range(f0 - 1, f1 + 2):
        t = f / 60; w = place(t); x = 2 * math.pi * t / clock.BAR; vel = -math.sin(x - .22 * math.sin(x)); phi = 9 + 27 * math.cos(x - .22 * math.sin(x)); R = perform.frame(w["ahead"], w["up"]) @ perform.rx(3.5 * math.sin(x + .5)); parts, keys = {}, {}; k_ = w["span"] / .14
        for sd, m in (("R", 1), ("L", -1)):
            for k, lag in (("F", 0.), ("H", 7.)):
                f_ = phi + (3.4 if k == "F" else 0) + lag * vel; sw = (-7 + 5 * math.cos(x)) * (1 if k == "F" else -.25); parts[f"{k}_{sd}"] = perform.mat(perform.ry(-f_ * m) @ perform.rz(sw * m) @ perform.rx(-3 * vel), [0, 0, 0]); keys[f"{k}_{sd}"] = dict(bend=-.9 * vel + .2, twist=-.8 * vel, ripple=.6 * math.sin(x + 1))
            parts[f"antenna_{sd}"] = perform.mat(perform.rz(-m * 20) @ perform.rx(22 + 3 * math.sin(x + 1)), [0, 0, 0]); keys[f"antenna_{sd}"] = dict(bend=.2 + .3 * math.sin(x + .4), side=0.)
            for k in (0, 1, 2):
                claw, back = [np.array(v, float) * [m, 1, 1] for v in perform.TUCK[k]]
                for part, M in zip(("femur", "tibia", "foot"), perform.leg(k, sd, claw, back)):
                    parts[f"leg{k}_{part}_{sd}"] = M
        parts["head"] = perform.mat(perform.rx(-4 + 2 * math.sin(x)), [0, 0, 0]); parts["abdomen"] = perform.mat(perform.rx(-4 + 3 * math.sin(x + 2.2)), [0, 0, 0]); keys["abdomen"] = dict(curl=.15 + .2 * math.sin(x + 1.6)); rows.append(dict(root=perform.mat(R, w["pos"]), parts=parts, keys=keys, size=k_))
    write(h, f0 - 1, rows)
