"""Turns hands/tex/*.npz into Blender objects (armature + skin) and saves assets/hands.blend.
  tools/b light hands/build.py -- save            builds everything and saves the asset
Other scripts import it:  import build; arm = build.hand("R")"""
import math, os, sys
sys.path[:0] = ["/root/work/wideopen/hands", "/root/work/wideopen/src"]
import bpy, mathutils
import numpy as np
import skel, look

HERE = os.path.dirname(os.path.abspath(__file__))
SIZE = {"R": (1.0, 1.0), "L": (1.0, .985), "S": (1.065, 1.12)}


def coll(name="hands"):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c


def mesh(name, v, f, mats=(), index=None, attrs=None, smooth=True, to=None):
    """v (n,3), f (m,4) or a list of (k,4)/(k,3) arrays."""
    f = [f] if isinstance(f, np.ndarray) else f; m = bpy.data.meshes.new(name); m.vertices.add(len(v)); m.vertices.foreach_set("co", np.asarray(v, np.float32).ravel())
    loops = np.concatenate([a.ravel() for a in f]); sizes = np.concatenate([np.full(len(a), a.shape[1]) for a in f]); m.loops.add(len(loops)); m.loops.foreach_set("vertex_index", loops.astype(np.int32))
    m.polygons.add(len(sizes)); m.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32))
    for a in mats:
        m.materials.append(a)
    if index is not None:
        m.polygons.foreach_set("material_index", index.astype(np.int32))
    m.polygons.foreach_set("use_smooth", np.full(len(sizes), smooth))
    for k, a in (attrs or {}).items():
        a = np.asarray(a, np.float32); t = "FLOAT" if a.ndim == 1 else "FLOAT_VECTOR"; m.attributes.new(k, t, "POINT").data.foreach_set("value" if a.ndim == 1 else "vector", a.ravel())
    m.update(); m.validate(); o = bpy.data.objects.new(name, m); (to or coll()).objects.link(o); return o


def armature(name, side, H, to=None):
    """Bones lie exactly in the frames of skel.Hand.rest(), so a joint angle there is a bone rotation here."""
    d = bpy.data.armatures.new(name); o = bpy.data.objects.new(name, d); (to or coll()).objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode="EDIT"); R = H.rest()
    for b in skel.BONES:
        m = R[b] if side == "R" else skel.mirror(R[b]); e = d.edit_bones.new(b); e.head = m[:3, 3]; e.tail = m[:3, 3] + m[:3, 1] * H.length[b]; e.align_roll(mathutils.Vector(m[:3, 2]))
        if skel.PARENT[b]:
            e.parent = d.edit_bones[skel.PARENT[b]]
    bpy.ops.object.mode_set(mode="OBJECT"); o.select_set(False)
    for b in o.pose.bones:
        b.rotation_mode = "QUATERNION"
    o.hide_render = False; return o


def skin(o, arm, wi, wv):
    """Weights: wi (n,5) bone numbers, wv (n,5)."""
    n = len(wi)
    for b in skel.BONES:
        o.vertex_groups.new(name=b)
    # one call per bone and weight step of 1/255 would be slow: write through bmesh's deform layer
    import bmesh
    b = bmesh.new(); b.from_mesh(o.data); lay = b.verts.layers.deform.verify(); b.verts.ensure_lookup_table(); wi, wv = wi.tolist(), wv.tolist()
    for v in b.verts:
        d = v[lay]
        for g, w in zip(wi[v.index], wv[v.index]):
            if w > 0:
                d[g] = w
    b.to_mesh(o.data); b.free(); m = o.modifiers.new("Bones", "ARMATURE"); m.object = arm; m.use_deform_preserve_volume = True; o.parent = arm


def shape(name):
    """The sculpted hand (tex/<name>.npz). The stranger's upper arm gets slimmer from the elbow up: `face`'s sleeve is made for a radius of 40 mm."""
    z = dict(np.load(f"{HERE}/tex/{name}.npz"))
    if name == "S":
        k = np.clip((-.245 - z["v"][:, 1]) / .095, 0, 1); z["v"] = z["v"] * np.stack([1 - .26 * k * k * (3 - 2 * k), 1 + 0 * k, 1 - .26 * k * k * (3 - 2 * k)], 1)
    return z


def longer(z, to=-.505, rows=12):
    """Goes on from the open upper end of the arm to y = to and closes it. Gives points, the ring point each one copies its paint and weights from, and the faces for a given number of the first new point."""
    v, f = z["v"], z["f"]; e = np.concatenate([f[:, [i, (i + 1) % 4]] for i in range(4)]); c = np.sort(e, 1); c = c[:, 0].astype(np.int64) * len(v) + c[:, 1]; _, inv, cnt = np.unique(c, return_inverse=True, return_counts=True); e = e[(cnt[inv.ravel()] == 1) & (e[:, 0] != e[:, 1])]
    nxt = dict(e[(v[e][:, :, 1] < v[:, 1].min() + .012).all(1)].tolist()); a = min(nxt); ring = [a]
    while nxt.get(ring[-1], a) != a and len(ring) <= len(nxt):
        ring.append(nxt[ring[-1]])
    print("upper arm: ring of", len(ring), "of", len(nxt), flush=True); assert nxt.get(ring[-1]) == a, "upper end of the arm is not one closed ring"
    ring = np.array(ring); m = len(ring); r = v[ring]; mid = r.mean(0); u = np.arange(1, rows + 1) / rows; P = []
    for x in u:
        k = math.sqrt(max(1 - max(0, (x - .72) / .28) ** 2, .0004)) * (1 - .06 * x); p = mid + (r - mid) * k; p[:, 1] = r[:, 1] * (1 - x) + to * x; P.append(p)
    P = np.concatenate(P); q = np.tile(ring, rows)

    def faces(n):
        at = lambda j: ring if j == 0 else n + (j - 1) * m + np.arange(m)
        return np.concatenate([np.stack([np.roll(at(j), -1), at(j), at(j + 1), np.roll(at(j + 1), -1)], 1) for j in range(rows)])
    return P, q, faces


def hand(name, mats=None, to=None):
    side = "R" if name == "R" else "L"; H = skel.Hand(*SIZE[name]); z = shape(name); arm = armature(f"hands_{name}_bones", side, H, to)
    v, f, wi, wv = [z["v"]], [z["f"]], [z["wi"]], [z["wv"]]; at = {k: [z[k]] for k in ("rest", "m1", "m2", "m3", "m4")}; at["thin"] = [z["thin"]]; ix = [np.zeros(len(z["f"]))]; n = len(v[0])
    for i in range(5):
        a, b, m = z[f"nail{i}_v"], z[f"nail{i}_f"], z[f"nail{i}_m"]; v.append(a); f.append(b + n); n += len(a); ix.append(np.ones(len(b))); w = np.zeros((len(a), 5), np.int16); w[:, 0] = skel.BONES.index(f"dp{i + 1}"); wi.append(w); q = np.zeros((len(a), 5), np.float32); q[:, 0] = 1; wv.append(q)
        for k in at:
            at[k].append(m if k == "m1" else a if k == "rest" else np.full(len(a), 9.0) if k == "thin" else np.zeros_like(a))
    if name == "S":                                                        # the sculpted arm stops half way up; the rest goes on into his sleeve and is closed at the shoulder
        p, q, new = longer(z); v.append(p); f.append(new(n)); ix.append(np.zeros(len(f[-1]))); wi.append(z["wi"][q]); wv.append(z["wv"][q])
        for k in at:
            at[k].append(p if k == "rest" else z[k][q])
    v, f = np.concatenate(v), np.concatenate(f)
    if side == "L":
        v = v * [-1, 1, 1]; f = f[:, ::-1]
    o = mesh(f"hands_{name}_skin", v, f, mats or [], np.concatenate(ix), {k: np.concatenate(a) for k, a in at.items()}, to=to); skin(o, arm, np.concatenate(wi), np.concatenate(wv)); print(name, "points", len(v), flush=True); return arm


def pose(arm, side, world, H, frame=None, rests=None):
    """world: bone -> 4x4 in armature space, as for a right hand if side is R, else already mirrored back to the left. Sets (and keys) the bones."""
    R = rests or {b: (m if side == "R" else skel.mirror(m)) for b, m in H.rest().items()}
    for b in skel.BONES:
        p = skel.PARENT[b]; q = arm.pose.bones[b]
        if p is None:
            m = np.linalg.inv(R[b]) @ world[b]; q.location = m[:3, 3]
            if frame is not None:
                q.keyframe_insert("location", frame=frame)
        else:
            m = np.linalg.inv(np.linalg.inv(R[p]) @ R[b]) @ (np.linalg.inv(world[p]) @ world[b])
        a = mathutils.Quaternion(skel.quat(m))
        if a.dot(q.rotation_quaternion) < 0:
            a = -a
        q.rotation_quaternion = a
        if frame is not None:
            q.keyframe_insert("rotation_quaternion", frame=frame)


def place(arm, side, H, hand, pose_, shoulder=(.18, -.03, .58), pole=(.55, -.35, -.75), frame=None):
    """hand: 4x4 of the wrist in the world. For a left hand everything is worked out in the mirror."""
    if side == "L":
        w = H.all(skel.mirror(hand), pose_, np.array(shoulder) * [-1, 1, 1], np.array(pole) * [-1, 1, 1]); w = {b: skel.mirror(m) for b, m in w.items()}
    else:
        w = H.all(hand, pose_, shoulder, pole)
    pose(arm, side, w, H, frame); return w


if __name__ == "__main__":
    import assets; assets.main()
