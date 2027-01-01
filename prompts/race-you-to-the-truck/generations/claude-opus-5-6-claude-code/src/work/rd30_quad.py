"""rd30_quad.py: raw surface -> even four-sided mesh with clean borders (Blender, no card)"""
import bpy, bmesh, sys, numpy as np, time; from mathutils import Vector
D = "/root/collie/cache/rd30/"; who, what = sys.argv[sys.argv.index("--") + 1:][:2]; edge = float(sys.argv[sys.argv.index("--") + 3]); z = np.load(D + "raw_%s_%s.npz" % (who, what)); bpy.ops.wm.read_factory_settings(use_empty=True); t0 = time.time()
V, T = z["v"], z["t"]; me = bpy.data.meshes.new("g"); me.from_pydata(V.tolist(), [], T.tolist()); o = bpy.data.objects.new("g", me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0004)
hem, waist = float(z["hem"]), float(z["waist"])
def cut(co, no, near=None):
    g = [f for f in bm.faces if near is None or (f.calc_center_median() - Vector(near)).length < .20]; vs = {v for f in g for v in f.verts}; es = {e for f in g for e in f.edges}
    r = bmesh.ops.bisect_plane(bm, geom=g + list(vs) + list(es), plane_co=co, plane_no=no, clear_outer=False); bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.calc_center_median() - Vector(co)).dot(Vector(no)) > 0 and (near is None or (f.calc_center_median() - Vector(near)).length < .20)], context="FACES")
if what == "jacket":
    c = z["cuts"]; cut(c[0, :3], c[0, 3:], c[0, :3]); cut(c[1, :3], c[1, 3:], c[1, :3]); cut(c[2, :3], c[2, 3:], c[2, :3])
    XC, w1, w2 = .002, .010, .008; fr = [v.co.z for v in bm.verts if v.is_boundary and v.co.y > .03 and abs(v.co.x) < .012 and v.co.z > c[0, 2] - .09]; zt = max(fr); zv = zt - (.056 if who == "woman" else .068); print("zip open from %.3f to %.3f" % (zv, zt))
    for wd in (w1, -w2):
        g = [f for f in bm.faces if f.calc_center_median().y > 0 and abs(f.calc_center_median().x) < .06 and f.calc_center_median().z > zv - .012]; bmesh.ops.bisect_plane(bm, geom=g + list({v for f in g for v in f.verts}) + list({e for f in g for e in f.edges}), plane_co=(XC, 0, zv), plane_no=(zt - zv, 0, -wd))
    def inv(q): t = (q.z - zv) / (zt - zv); return q.y > 0 and t > 0 and -w2 * t < q.x - XC < w1 * t
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if inv(f.calc_center_median())], context="FACES"); import math
    for v in bm.verts:                                                     # the two sides fall open, not alike
        t = min(1.1, max(0, (v.co.z - zv) / (zt - zv))) ** 1.4 * (v.co.y > 0) * math.exp(-((v.co.x - XC) / .042) ** 2); r_ = v.co.x > XC; v.co.x += (.011 if r_ else -.007) * t; v.co.y += (.009 if r_ else .004) * t; v.co.z -= (.004 if r_ else .001) * t
    s = .045 / .14; hemf = lambda p: hem - .055 * max(0, min(1, (-p.y + .02) / .14))
    for v in bm.verts: v.co.z -= hemf(v.co) - hem                        # straighten the hem, cut, bend back
    cut((0, 0, hem), (0, 0, -1))
    for v in bm.verts: v.co.z += hemf(v.co) - hem
elif what == "shoe": c = z["cuts"]; cut(c[0, :3], c[0, 3:]); cut((0, 0, hem), (0, 0, -1))
else: cut((0, 0, waist), (0, 0, 1)); cut((0, 0, hem), (0, 0, -1))
seen, isl = set(), []
for f in bm.faces:
    if f in seen: continue
    st, g = [f], []; seen.add(f)
    while st:
        q = st.pop(); g.append(q)
        for e in q.edges:
            for n in e.link_faces:
                if n not in seen: seen.add(n); st.append(n)
    isl.append(g)
isl.sort(key=len); bmesh.ops.delete(bm, geom=[f for g in isl[:-1] for f in g], context="FACES"); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS"); bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=.0009); bmesh.ops.triangulate(bm, faces=bm.faces)
for it in range(12):                                                       # nothing that is not a clean sheet
    bad = {v for v in bm.verts if not v.is_manifold and sum(e.is_boundary for e in v.link_edges) != 2} | {v for e in bm.edges if len(e.link_faces) > 2 for v in e.verts}
    if not bad: break
    bmesh.ops.delete(bm, geom=list({f for v in bad for f in v.link_faces}), context="FACES"); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS"); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=14); bmesh.ops.triangulate(bm, faces=bm.faces); print("cleaned", len(bad))
bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=24); bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
for _ in range(3): bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if not v.is_boundary], factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
def rims(bm):
    out, seen = [], set()
    for e in bm.edges:
        if e.is_boundary and e not in seen:
            k, st = 0, [e]; seen.add(e)
            while st:
                x = st.pop(); k += 1
                for vv in x.verts:
                    for y in vv.link_edges:
                        if y.is_boundary and y not in seen: seen.add(y); st.append(y)
            out.append(k)
    return out
print(who, what, "rims before", rims(bm)); bm.to_mesh(me); area = sum(p.area for p in me.polygons); n = int(area / edge ** 2); print("islands", len(isl), "area", round(area, 3), "target faces", n)
r = bpy.ops.object.quadriflow_remesh(mode="FACES", target_faces=n, use_preserve_boundary=True, use_preserve_sharp=False, use_mesh_symmetry=False, seed=3); me = o.data; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); vol = sum(f.normal.dot(f.calc_center_median() - Vector((0, 0, f.calc_center_median().z))) for f in bm.faces)
if vol < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
bm.to_mesh(me); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); q = [tuple(p.vertices) for p in me.polygons]; L = np.array([e.calc_length() for e in bm.edges]); bl = []; seen = set()
for e in bm.edges:
    if e.is_boundary and e not in seen:
        k, st = 0, [e]; seen.add(e)
        while st:
            x = st.pop(); k += 1
            for vv in x.verts:
                for y in vv.link_edges:
                    if y.is_boundary and y not in seen: seen.add(y); st.append(y)
        bl.append(k)
np.savez(D + "quad_%s_%s.npz" % (who, what), v=v.reshape(-1, 3), f4=np.array([p for p in q if len(p) == 4], np.int32).reshape(-1, 4), f3=np.array([p for p in q if len(p) == 3], np.int32).reshape(-1, 3)); print(who, what, r, "verts", len(me.vertices), "quads", sum(len(p) == 4 for p in q), "tris", sum(len(p) == 3 for p in q), "edge mm", np.percentile(L * 1000, [2, 50, 98]).round(1), "borders", bl, "%.1f s" % (time.time() - t0))
