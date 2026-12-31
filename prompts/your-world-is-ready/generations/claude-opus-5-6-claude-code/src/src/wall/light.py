"""The wall lighter, looking the same: every room only as fine as its picture. Nobody's files are touched, everything happens in memory after a room is built (scene.load).

  loose things    crumbs, beetles, flakes, straw ... are copies (scatter). Cycles places every copy again for every box: 2.4 million at 21.4 s. Where it is cheaper (`cheaper`) they become one mesh per room, each thing with as many triangles as it has picture points
  meshes          triangles smaller than about 1.2 points of the final picture (2560 wide) are put together (Decimate: flat places first)
  hair            fewer and thicker hairs, the same cover
  seeds           the three copies of a room store what is the same only once, mesh and material
What was made lies in cache/wall/light (made when missing). A hair or a mesh that moves is made lighter before it is hung on its bones (Body.hang).

    ./W -m 5 -t 3 src/wall/light.py make [heron mole ...]        makes all missing files, room by room
    WALL_FINE=auto   on, by the table STEPS     WALL_FINE=8.8   this fineness (mm per picture point) whatever second it is     without it: rooms as they were built"""
import hashlib
import os
import re
import sys

import bpy
import numpy as np

from wallb import move as W

DIR = "/root/worlds/cache/wall/light"
STEPS = ((19.62, 5.0), (20.09, 8.8), (20.82, 18.0))                  # from this second on: mm of the front plane in one point of a picture 2560 wide. Fixed seconds, so that a run that starts again in the middle gets the same rooms
FINE = 1.2                                                           # side of a triangle in picture points
LOOSE = 1.55                                                         # the same for crumbs and beetles
BIG = 5000                                                           # smaller meshes stay
MM = None
TOLD = {}
_mesh, _mat, _known = {}, {}, set()


def fineness(t):
    e = os.environ.get("WALL_FINE", "0")                             # off until it has been looked at (2026-12-30 02:04)
    if e != "auto":
        return float(e) or None
    s = [mm for a, mm in STEPS if t >= a]
    return s[-1] if s else None


def tell(k, a, b):
    x = TOLD.setdefault(k, [0, 0])
    x[0] += a
    x[1] += b


# ------------------------------------------------------------ meshes as arrays
def get(A, k, n, d="f4"):
    v = np.empty(len(A) * n, d)
    A.foreach_get(k, v)
    return v.reshape(-1, n) if n > 1 else v


KIND = {"FLOAT": ("value", 1), "FLOAT_VECTOR": ("vector", 3), "FLOAT_COLOR": ("color", 4)}


def take(me):
    """everything the picture needs of a mesh, in triangles"""
    me.calc_loop_triangles()
    T = me.loop_triangles
    z = dict(V=get(me.vertices, "co", 3), F=get(T, "vertices", 3, "i4"), mat=get(T, "material_index", 1, "i4").astype("i2"), smooth=np.zeros(len(T), bool))
    poly = get(T, "polygon_index", 1, "i4")
    z["smooth"] = get(me.polygons, "use_smooth", 1, bool)[poly]
    for a in me.attributes:
        if a.domain == "POINT" and a.data_type in KIND and a.name != "position":
            z["a:" + a.name] = get(a.data, *KIND[a.data_type])
    L = get(T, "loops", 3, "i4").ravel()
    for u in me.uv_layers:
        z["uv:" + u.name] = get(u.data, "uv", 2)[L]
    return z


def give(name, z, mats):
    me = bpy.data.meshes.new(name)
    V, F = z["V"], z["F"]
    me.vertices.add(len(V)); me.loops.add(F.size); me.polygons.add(len(F))
    me.vertices.foreach_set("co", V.astype("f4").ravel())
    me.loops.foreach_set("vertex_index", F.astype("i4").ravel())
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype="i4"))
    me.update(calc_edges=True)
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", z["mat"].astype("i4"))
    me.polygons.foreach_set("use_smooth", z["smooth"].astype(bool))
    for k in z:
        if k.startswith("a:") and k != "a:_anchor":
            a = z[k]
            t = {1: "FLOAT", 3: "FLOAT_VECTOR", 4: "FLOAT_COLOR"}[1 if a.ndim == 1 else a.shape[1]]
            me.attributes.new(k[2:], t, "POINT").data.foreach_set(KIND[t][0], a.astype("f4").ravel())
        elif k.startswith("uv:"):
            me.uv_layers.new(name=k[3:]).data.foreach_set("uv", z[k].astype("f4").ravel())
    return me


def key_of(*arrays):
    h = hashlib.md5()
    for a in arrays:
        h.update(np.ascontiguousarray(a).tobytes() if isinstance(a, np.ndarray) else str(a).encode())
    return h.hexdigest()[:16]


def stored(name, key, make):
    """from the folder, or made now"""
    f = f"{DIR}/{re.sub('[^A-Za-z0-9]+', '_', name)}_{key}.npz"
    if os.path.exists(f):
        with np.load(f) as z:
            return {k: z[k] for k in z.files}
    z = make()
    os.makedirs(DIR, exist_ok=True)
    np.savez(f"{f}.{os.getpid()}.npz", **z)
    os.replace(f"{f}.{os.getpid()}.npz", f)
    tell("files made", 0, 1)
    return z


def decimate(me, ratio):
    """Blender's own way: takes away the points that change the shape least. Values at the points are mixed"""
    sc = bpy.data.scenes.get("LIGHT") or bpy.data.scenes.new("LIGHT")
    ob = bpy.data.objects.new("LIGHT", me)
    sc.collection.objects.link(ob)
    m = ob.modifiers.new("d", "DECIMATE")
    m.ratio, m.use_collapse_triangulate = float(ratio), True
    with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        out = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    bpy.data.objects.remove(ob)
    z = take(out)
    bpy.data.meshes.remove(out)
    return z


def areas(V, F):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    return .5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)


def scale_of(ob):
    from wall import screen
    return float(abs(np.linalg.det(np.array(screen._basis(ob))[:3, :3])) ** (1 / 3))


def lighter(ob, anchor=None):
    """arrays of a lighter mesh, or None when it is light already. anchor (n,3): goes with the points"""
    me = ob.data
    n = len(me.loops) - 2 * len(me.polygons)
    if n < BIG:
        return None
    V = get(me.vertices, "co", 3)
    me.calc_loop_triangles()
    F = get(me.loop_triangles, "vertices", 3, "i4")
    A0 = .433 * (FINE * MM / 1000 / max(scale_of(ob), 1e-6)) ** 2
    ratio = max(float(np.minimum(areas(V, F) / A0, 1).sum()) / n, .06, 1500 / n)       # a triangle that is large enough counts whole, a small one as its share
    if ratio > .75:
        return None
    key = key_of(V, F, MM, FINE, *(sorted(a.name for a in me.attributes)), *([np.asarray(anchor, "f4")] if anchor is not None else []))

    def make():
        q = me
        if anchor is not None:
            q = me.copy()
            q.attributes.new("_anchor", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.broadcast_to(np.asarray(anchor, "f4"), (len(V), 3)).ravel())
        z = decimate(q, ratio)
        if q is not me:
            bpy.data.meshes.remove(q)
        return z
    z = stored(ob.name.split(".")[0], key, make)
    tell("triangles of meshes", n, len(z["F"]))
    return z


# ------------------------------------------------------------ hair
def thin(ob):
    """fewer, thicker hairs"""
    d = ob.data
    n, N_ = len(d.curves), len(d.points)
    if N_ < 15000 or N_ % n:
        return d
    k = N_ // n
    P, r = get(d.points, "position", 3).reshape(n, k, 3), get(d.points, "radius", 1).reshape(n, k)
    s = scale_of(ob) * 1000
    dia = 2 * float(np.median(r.max(1))) * s
    f = float(np.clip(dia / (.16 * MM), .25, 1))                      # a hair may be a sixth of a picture point wide
    long = float(np.median(np.linalg.norm(np.diff(P, axis=1), axis=2).sum(1))) * s / MM      # points of the picture
    k2 = int(np.clip(np.ceil(long / 3) + 2, 3, k))
    if f > .8 and k2 == k:
        return d
    f = 1.0 if f > .8 else f
    keep = np.sort(np.random.default_rng(5).permutation(n)[:max(int(n * f), 1)])
    at = np.unique(np.linspace(0, k - 1, k2).round().astype(int))
    c = bpy.data.hair_curves.new(d.name)
    c.add_curves([len(at)] * len(keep))
    c.points.foreach_set("position", P[keep][:, at].astype("f4").ravel())
    c.points.foreach_set("radius", (r[keep][:, at] / f).astype("f4").ravel())
    for a in d.attributes:
        if a.data_type in KIND and a.name not in ("position", "radius"):
            v = get(a.data, *KIND[a.data_type])
            v = v[keep] if a.domain == "CURVE" else v.reshape(n, k, -1)[keep][:, at]
            c.attributes.new(a.name, a.data_type, a.domain).data.foreach_set(KIND[a.data_type][0], v.astype("f4").ravel())
    for m in d.materials:
        c.materials.append(m)
    tell("points of hair", N_, len(keep) * len(at))
    return c


# ------------------------------------------------------------ loose things
def natural(s):
    return [int(x) if x.isdigit() else x.lower() for x in re.split(r"(\d+)", s)]


def alone(m):
    """the material for things that lie joined in one mesh: what it asked of its copy (tone, place in the copy) now stands at the points"""
    if m.get("alone"):
        return bpy.data.materials[m["alone"]]
    q = m.copy()
    n = q.node_tree
    for x in list(n.nodes):
        if x.type == "ATTRIBUTE" and x.attribute_type == "INSTANCER" and x.attribute_name != "lit":
            x.attribute_type = "GEOMETRY"
    links = [l for x in n.nodes if x.type == "TEX_COORD" and not x.object for l in x.outputs["Object"].links]
    if links:
        a = n.nodes.new("ShaderNodeAttribute")
        a.attribute_name = "rest"
        for to in [l.to_socket for l in links]:
            n.links.new(a.outputs["Vector"], to)
    m["alone"] = q.name
    return q


def turned(q):
    q = q / np.linalg.norm(q, axis=1, keepdims=True)
    w, x, y, z = q.T
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], 1), np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], 1),
                     np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], 1)], 1).astype("f4")


LADDER = (8, 14, 24, 40, 70, 120, 200, 350, 600, 1000, 2000)
COPIES = ((8, 1), (15, 3), (1e9, 10))                                # fineness up to this many mm: how often one room stands in the picture there, about


def cheaper(n, tri, moves):
    """one mesh or copies as before? In seconds and GB of one picture, as measured on 29 December: a million copies 6.9 s and 1.7 GB, a million triangles .2 GB, and .31 s more when they move.
    Crumbs smaller than a picture point: one mesh. Beetles and mushrooms, large enough to need hundreds of triangles each: copies, until they are small"""
    copies = next(c for mm, c in COPIES if MM <= mm)
    return tri * (.51 if moves else .2) < n * copies * 8.6


def joined(coll, ob):
    """a scatter becomes one mesh"""
    g = next(m.node_group for m in ob.modifiers if m.type == "NODES")
    ci = next(n for n in g.nodes if n.bl_idname == "GeometryNodeCollectionInfo")
    protos = sorted(ci.inputs[0].default_value.objects, key=lambda o: natural(o.name))
    me = ob.data
    P = get(me.vertices, "co", 3)
    A = {a.name: get(a.data, *{"QUATERNION": ("value", 4), "INT": ("value", 1)}.get(a.data_type) or KIND[a.data_type], *(["i4"] if a.data_type == "INT" else [])) for a in me.attributes if a.name in ("q", "s", "k") or a.data_type == "FLOAT"}
    size = scale_of(ob)
    mats = list(dict.fromkeys(m for p in protos for m in p.data.materials))
    raw = [take(p.data) for p in protos]
    want = np.empty(len(P), int)                                     # triangles for every thing
    for j, z in enumerate(raw):
        on = A["k"] % len(protos) == j
        area = float(areas(z["V"], z["F"]).sum()) * (A["s"][on] * size * 1000 / MM) ** 2      # surface in square points of the picture. Not the width: legs and feelers make a beetle wide, not large
        want[on] = np.minimum(np.array(LADDER + (10 ** 9,))[np.searchsorted(LADDER, area / (.433 * LOOSE ** 2))], len(z["F"]))
    if not cheaper(len(P), int(want.sum()), bool(me.get("moved"))):
        tell("things that stay copies", len(P), len(P))
        return None
    key = key_of(A["q"], A["s"], A["k"], MM, LOOSE, LADDER, "area", *[z["V"] for z in raw], *[z["F"] for z in raw], *[v for k, v in sorted(A.items()) if k not in "qsk"])

    def make():
        out, base = [], 0
        for j, z in enumerate(raw):
            on = np.nonzero(A["k"] % len(protos) == j)[0]
            if not len(on):
                continue
            full = len(z["F"])
            a0 = areas(z["V"], z["F"]).sum()
            for e in np.unique(want[on]):
                q = on[want[on] == e]
                y = z
                if e < .75 * full:
                    y = decimate(protos[j].data, e / full)
                    c = y["V"].mean(0)
                    y = dict(y, V=(y["V"] - c) * np.clip(np.sqrt(a0 / max(areas(y["V"], y["F"]).sum(), 1e-12)), 1, 1.2) + c, rest=y["V"])      # few triangles cut corners: as large as before
                n, m = len(y["V"]), len(q)
                V = np.einsum("nij,vj->nvi", turned(A["q"][q]), y["V"].astype("f4")) * A["s"][q][:, None, None]
                d = dict(off=V.reshape(-1, 3), idx=np.repeat(q, n).astype("i4"), F=(y["F"][None] + (np.arange(m) * n)[:, None, None]).reshape(-1, 3) + base, smooth=np.tile(y["smooth"], m),
                         mat=np.tile(np.array([mats.index(x) for x in protos[j].data.materials] or [0], "i2")[y["mat"]], m))
                d["a:rest"] = np.tile(y.get("rest", y["V"]), (m, 1)).astype("f4")
                for k in y:
                    if k.startswith("a:"):
                        d[k] = np.tile(y[k], (m,) + (1,) * (y[k].ndim - 1))
                for k, v in A.items():
                    if k not in ("q", "s", "k"):
                        d["a:" + k] = np.repeat(v[q], n)
                out.append(d)
                base += n * m
        return {k: np.concatenate([d[k] for d in out]) for k in out[0]}
    z = stored(ob.name.split(".")[0], key, make)
    off, idx = z.pop("off"), z.pop("idx")
    z["V"] = off + P[idx]
    new = bpy.data.objects.new(ob.name.split(".")[0] + "_ONE", give(ob.name.split(".")[0] + "_ONE", z, [alone(m) for m in mats]))
    new.parent, new.matrix_parent_inverse, new.matrix_basis = ob.parent, ob.matrix_parent_inverse.copy(), ob.matrix_basis.copy()
    for k in ("visible_camera", "visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
        setattr(new, k, getattr(ob, k))
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    coll.objects.link(new)
    new.data["joined"] = 1                                           # has its fineness already
    if me.get("moved"):                                              # its points go on moving, out of sight, and take their things with them
        new.data["moved"] = 1

        def f(t):
            W.put(new, off + W.rest_of(ob)[0][idx])
        W.MOVES[coll.name].append(f)
    tell("loose things", len(P), 1)
    tell("triangles of loose things", 0, len(z["F"]))
    return new


# ------------------------------------------------------------ the same thing only once
DULL = {"select", "location", "location_absolute", "width", "height", "dimensions", "label", "color", "use_custom_color", "show_options", "show_preview", "show_texture", "hide", "mute", "warning_propagation", "bl_idname", "bl_label", "bl_description", "bl_icon", "bl_static_type",
        "bl_width_default", "bl_width_min", "bl_width_max", "bl_height_default", "bl_height_min", "bl_height_max", "rna_type", "type", "parent", "internal_links", "inputs", "outputs", "image_user", "texture_mapping", "color_mapping"}


def face_of(m):
    """everything that makes a material look as it does, as one word"""
    if m is None:
        return ""
    v = [m.displacement_method, m.cycles.emission_sampling, m.volume_intensity if hasattr(m, "volume_intensity") else 0]
    n = m.node_tree
    if n is None:
        return key_of(m.name)
    for x in n.nodes:
        v += [x.name, x.bl_idname]
        for p in x.bl_rna.properties:
            if p.identifier in DULL:
                continue
            y = getattr(x, p.identifier)
            if p.type == "POINTER":
                if y is None:
                    continue
                if hasattr(y, "elements"):
                    v += [(e.position, tuple(e.color)) for e in y.elements] + [y.interpolation, y.color_mode]
                elif hasattr(y, "curves"):
                    v += [tuple(q.location) for c in y.curves for q in c.points]
                else:
                    v.append(getattr(y, "name", ""))
            elif p.type != "COLLECTION":
                v.append(tuple(y) if getattr(p, "is_array", False) else y)
        for i in x.inputs:
            if hasattr(i, "default_value") and not i.is_linked:
                d = i.default_value
                v.append(tuple(d) if hasattr(d, "__len__") and not isinstance(d, str) else d if isinstance(d, (int, float, str, bool)) else getattr(d, "name", ""))
    v += [(l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier) for l in n.links]
    return key_of(repr(v))


def things(coll):
    return [o for o in coll.all_objects if o.type in ("MESH", "CURVES")]


def faces(coll):
    return {m.name: face_of(m) for m in {s.material for o in things(coll) for s in o.material_slots if s.material}}


def once(coll, still):
    """materials and resting meshes that another copy of this room has too are taken from there. still = names of materials that do not change with time"""
    for o in things(coll):
        d = o.data
        for i, m in enumerate(d.materials):
            if m is not None and m.name in still:
                q = _mat.setdefault(still[m.name], m)
                _known.add(q.name)
                if q is not m:
                    d.materials[i] = q
                    tell("materials", 1, 0)
                else:
                    tell("materials", 0, 0)
        if d.get("moved") or o.modifiers or any(m is not None and m.name not in still and m.name not in _known for m in d.materials):
            continue
        P = get(d.vertices, "co", 3) if o.type == "MESH" else get(d.points, "position", 3)
        if not len(P):
            continue
        k = (o.type, key_of(P, *(sorted(a.name for a in d.attributes)), *[get(a.data, *KIND[a.data_type]) for a in d.attributes if a.data_type in KIND and a.name not in ("position", "rest")], *([get(d.loops, "vertex_index", 1, "i4")] if o.type == "MESH" else [])), tuple(m.name if m else "" for m in d.materials))
        q = _mesh.setdefault(k, d)
        if q is not d:
            o.data = q
            tell("points stored once", len(P), 0)


# ------------------------------------------------------------ for scene.load
def begin(mm):
    """before the first room is built"""
    global MM
    MM = mm
    TOLD.clear(); _mesh.clear(); _mat.clear(); _known.clear()
    if MM and not hasattr(W.Body, "hang_"):
        W.Body.hang_ = W.Body.hang

        def hang(self, name, anchor=None, before=None, bone=None, tag=""):
            ob = name if not isinstance(name, str) else self.room.find(name)
            if MM and ob is not None and before is None and not ob.modifiers:
                if ob.type == "MESH":
                    z = lighter(ob, anchor)
                    if z is not None:
                        anchor = z.get("a:_anchor") if anchor is not None else None
                        ob.data = give(ob.data.name + " light", z, list(ob.data.materials))
                elif anchor is None:
                    ob.data = thin(ob)
            return self.hang_(ob if ob is not None else name, anchor, before, bone, tag)
        W.Body.hang = hang


def room(coll):
    """after build, tidy, dress and gain"""
    if not MM:
        return coll
    where, still = {}, None
    for t in (20.25, 21.6, 19.9):                                    # what really changes with time, forms and materials. Snow, spores, dust and leaves move without Body.hang and carry no mark
        W.move(coll, t)
        b = faces(coll)
        still = b if still is None else {k: v for k, v in still.items() if b.get(k) == v}
        for o in things(coll):
            where.setdefault(o.name, set()).add(key_of(*([get(o.data.vertices, "co", 3)] if o.type == "MESH" else [get(o.data.points, "position", 3)])))
    for o in things(coll):
        if len(where[o.name]) > 1 and not o.data.get("moved"):
            if o.data.users > 1:
                raise RuntimeError(f"{o.name} moves but shares its form")
            o.data["moved"] = 1
            tell("found moving by itself", 0, 1)
    for o in things(coll):
        if any(m.type == "NODES" for m in o.modifiers):
            joined(coll, o)
    for o in things(coll):
        d = o.data
        if d.get("moved") or o.modifiers or d.get("joined"):
            continue
        if o.type == "CURVES":
            o.data = thin(o)
            continue
        z = lighter(o)
        if z is not None:
            o.data = give(d.name + " light", z, list(d.materials))
    once(coll, still)
    return coll


def end():
    """what no room uses any more goes"""
    if not MM:
        return
    n = 0
    for B in (bpy.data.meshes, bpy.data.hair_curves):
        for d in list(B):
            if not d.users:
                B.remove(d)
                n += 1
    print(f"LIGHT {MM} mm:", ", ".join(f"{k} {a:,} -> {b:,}" for k, (a, b) in TOLD.items()), f"({n} old ones gone)", flush=True)


if __name__ == "__main__":
    import importlib
    import time

    from common import look
    from wall import life, light, scene                              # `light` as the others see it, not this __main__
    a = sys.argv[sys.argv.index("--") + 1:]
    names = [x for x in a[1:] if "=" not in x]
    for who, r in [(v[0], v[1]) for v in scene.HOME.values()]:
        if names and r not in names:
            continue
        for mm in [mm for _, mm in STEPS]:
            t0 = time.time()
            look.fresh()
            light.begin(mm)
            for s in range(1 if r == "hare" else scene.SEEDS):
                c = importlib.import_module(f"{who}.room_{r}").build(19.9, "draft", s)
                scene.tidy(c, r, False)
                life.dress(c, who, r, s)
                scene.gain(c, scene.factor(r, s))
                light.room(c)
            print(f"MADE {r} {mm} mm in {time.time() - t0:.0f} s", flush=True)
            light.end()
