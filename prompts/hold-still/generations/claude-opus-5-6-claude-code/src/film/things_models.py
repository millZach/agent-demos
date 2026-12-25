"""prepare the two free models for things.py:  blender -b -P src/things_models.py      dl/df10edff.glb (car), dl/cf8404e8.glb (wagon) -> share/things_models.blend
car: length 3.75 m, front to +Y, origin on the ground in the middle, folding roof taken off. wagon: box 3.3 m, front to +Y, origin on the ground between the axles.
objects: car_body, car_glass, car_wheel_0..3, wagon_body, wagon_cloth, wagon_wheel_0..3 (origin of a wheel = its axle)"""
import bpy, sys, os, math, numpy as np, bmesh
from mathutils import Matrix, Vector
D = "/root/work/holdstill/"; bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene


def load(f):
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f); bpy.context.view_layer.update(); new = [o for o in bpy.data.objects if o not in old]; M = [o for o in new if o.type == "MESH"]
    for o in M: w = o.matrix_world.copy(); o.parent = None; o.data.transform(w); o.matrix_world = Matrix()
    for o in new:
        if o.type != "MESH": bpy.data.objects.remove(o)
    return M


def box(o): c = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", c); c = c.reshape(-1, 3); return c.min(0), c.max(0)
def join(L, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in L: o.select_set(True)
    bpy.context.view_layer.objects.active = L[0]
    if len(L) > 1: bpy.ops.object.join()
    o = L[0]; o.name = name; o.data.name = name; return o
def origin(o, c): o.data.transform(Matrix.Translation(-Vector(c))); o.location = c


# --- car: x is its length, front at +x
C = load(D + "trunk/dl/df10edff.glb"); B = [box(o) for o in C]; lo = np.min([b[0] for b in B], 0); hi = np.max([b[1] for b in B], 0); s = float((hi - lo)[0]); mid = (lo + hi) / 2; keep = []; wheels = [[], [], [], []]; glass = []
for o, (a, b) in zip(C, B):
    c = (a + b) / 2 / s; z = (b - a) / s; k = int(o.name.split(".")[-1]) if "." in o.name else 0
    if k in (10, 11, 12, 13, 14, 15, 16, 17, 19): bpy.data.objects.remove(o); continue                # the folding roof
    if abs(abs(c[0]) - .37) < .03 and abs(abs(c[1]) - .21) < .03 and z[1] < .08 and c[2] < .14: wheels[(0 if c[0] > 0 else 2) + (0 if c[1] > 0 else 1)].append(o); continue
    (glass if any(m and m.name.startswith("Glass") for m in o.data.materials) else keep).append(o)
print("car wheels", [len(w) for w in wheels], "glass", len(glass)); R = Matrix.Rotation(math.pi / 2, 4, "Z") @ Matrix.Scale(3.75 / s, 4) @ Matrix.Translation(-Vector((mid[0], mid[1], lo[2])))
out = [join(keep, "car_body")] + ([join(glass, "car_glass")] if glass else [])
for o in out: o.data.transform(R)
for i, w in enumerate(wheels): o = join(w, f"car_wheel_{i}"); o.data.transform(R); a, b = box(o); origin(o, (a + b) / 2); out.append(o); print(o.name, np.round((a + b) / 2, 3), "size", np.round(b - a, 3))
# --- wagon: x is its length, pole at +x
W = load(D + "trunk/dl/cf8404e8.glb"); o = join(W, "wagon"); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.verts.ensure_lookup_table(); n = len(bm.verts); lab = np.full(n, -1); co = np.array([v.co for v in bm.verts]); k = 0
for v in bm.verts:
    if lab[v.index] >= 0: continue
    st = [v]; lab[v.index] = k
    while st:
        x = st.pop()
        for e in x.link_edges:
            y = e.other_vert(x)
            if lab[y.index] < 0: lab[y.index] = k; st.append(y)
    k += 1
LO = np.full((k, 3), 1e9); HI = np.full((k, 3), -1e9); np.minimum.at(LO, lab, co); np.maximum.at(HI, lab, co); SZ = HI - LO; ce = (LO + HI) / 2; print("wagon pieces", k, "size", co.min(0).round(2), co.max(0).round(2))
rim = [i for i in range(k) if SZ[i, 0] > 2.5 and abs(SZ[i, 0] - SZ[i, 2]) < .12 * SZ[i, 0] and SZ[i, 1] < 1.2]; print("round pieces", [(i, ce[i].round(2).tolist(), SZ[i].round(2).tolist()) for i in rim])
big = [i for i in range(k) if SZ[i].max() > 6]; print("long pieces", [(i, ce[i].round(1).tolist(), SZ[i].round(1).tolist(), int((lab == i).sum())) for i in big][:40])
axles = []
for i in sorted(rim, key=lambda i: -SZ[i, 0]):
    if not any(np.hypot(ce[i, 0] - a[0][0], ce[i, 1] - a[0][1]) < 1.5 for a in axles): axles.append((ce[i], SZ[i, 0] / 2))
print("axles", [(a[0].round(2).tolist(), round(a[1], 2)) for a in axles]); wl = np.full(k, -1)
for i in range(k):
    for j, (a, r) in enumerate(axles):
        if np.hypot(max(abs(LO[i, 0] - a[0]), abs(HI[i, 0] - a[0])), 0) < r * 1.03 and max(abs(LO[i, 2] - a[2]), abs(HI[i, 2] - a[2])) < r * 1.03 and abs(ce[i, 1] - a[1]) < .55 and SZ[i, 1] < 1.4: wl[i] = j
cl = [i for i in range(k) if SZ[i, 0] > 8 and HI[i, 2] > 8]; print("cloth", cl, [int((wl == j).sum()) for j in range(len(axles))])
gr = np.zeros(k, int); gr[cl] = 1
for j in range(len(axles)): gr[wl == j] = 2 + j
bm.to_mesh(o.data); bm.free(); vg = gr[lab]; q = 3.05 / 12.1; ax = np.array([a[0] for a in axles]) if axles else np.zeros((1, 3)); cx = float(ax[:, 0].mean()); R = Matrix.Rotation(math.pi / 2, 4, "Z") @ Matrix.Scale(q, 4) @ Matrix.Translation(-Vector((cx, 0, float(co[:, 2].min()))))
for g, nm in [(0, "wagon_body"), (1, "wagon_cloth")] + [(2 + j, f"wagon_wheel_{j}") for j in range(len(axles))]:
    if not (vg == g).any(): continue
    m = o.data.copy(); b = bmesh.new(); b.from_mesh(m); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.verts[i] for i in np.nonzero(vg != g)[0]], context="VERTS"); b.to_mesh(m); b.free(); p = bpy.data.objects.new(nm, m); S.collection.objects.link(p); m.transform(R); out.append(p); a, b = box(p)
    if g > 1: origin(p, (a + b) / 2)
    print(nm, len(m.polygons), "from", a.round(2), "to", b.round(2))
bpy.data.objects.remove(o)
for i in bpy.data.images: i.pack() if not i.packed_file else None; print(i.name, tuple(i.size))
bpy.data.libraries.write(D + "share/things_models.blend", set(out), compress=True); print("saved", round(os.path.getsize(D + "share/things_models.blend") / 1e6, 1), "MB")
