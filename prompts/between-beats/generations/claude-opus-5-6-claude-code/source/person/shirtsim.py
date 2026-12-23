"""Drapes the shirt over her trunk (processor only, no card):  blender -b --factory-startup -t 8 -P person/shirtsim.py   -> person/out/shirt.npz (neutral trunk coordinates)"""
import sys, time; sys.path[:0] = ["/root/work/beats/src", "/root/work/beats/person"]
import bpy, bmesh, numpy as np, ictface, pose, mathutils
OUT = f"{ictface.HERE}/out"; bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; z = np.load(f"{OUT}/shirtform.npz"); K = .1      # metres-ish for the solver


def obj(n, v, f):
    m = bpy.data.meshes.new(n); m.from_pydata(v.tolist(), [], [list(map(int, q)) for q in f]); o = bpy.data.objects.new(n, m); s.collection.objects.link(o); return o


V = ictface.mix(pose.ids(), {}).astype(float); body = obj("body", z["body_v"] * K, z["body_f"]); neck = obj("neck", V[:11248] * K, [f for f in ictface.faces(0, 11144) if V[f, 1].max() < -6])
for o in (body, neck):
    m = o.modifiers.new("c", "COLLISION"); o.collision.thickness_outer = .012; o.collision.cloth_friction = 12
v = z["cloth_v"].astype(float); f = z["cloth_f"]; x, y, zz = v.T; zc = -2.6; rr = np.hypot(x / 7.4, (zz - zc) / 7.4); ph = np.arctan2(x, zz - zc)                    # the neck hole; ph = 0 in front
hole = (rr < 1.0) & (y > -20); vee = (np.abs(x + .4) < np.clip((y + 17.6) * .62, 0, 4.2)) & (zz > 1) & (y > -17.6); end = (y < -50); kill = hole | vee | end; keep = ~kill[f].any(1); f = f[keep]; use = np.unique(f); mp = -np.ones(len(v), int); mp[use] = np.arange(len(use)); f = mp[f]; v = v[use]
v[:, 0] *= 1.0; g = np.random.default_rng(3); o = obj("cloth", v * K, f); bm = bmesh.new(); bm.from_mesh(o.data); [bmesh.ops.smooth_vert(bm, verts=[q for q in bm.verts if not q.is_boundary], factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True) for _ in range(5)]
for _ in range(3):                                             # clean edges: the torn border of the grid is laid onto the cut line and evened out
    for q in bm.verts:
        if q.is_boundary and q.co.y > -2.6:
            nb_ = [e.other_vert(q).co for e in q.link_edges if e.is_boundary]; q.co = q.co * .4 + sum(nb_, mathutils.Vector()) / len(nb_) * .6; r = np.hypot(q.co.x / .74, (q.co.z - zc * K) / .74)
            if r < 1.12 and not (q.co.z > .1 and abs(q.co.x) < .42): q.co.x /= r; q.co.z = zc * K + (q.co.z - zc * K) / r
bm.to_mesh(o.data); o.data.vertices.foreach_get("co", (w0 := np.empty(len(v) * 3))); v = w0.reshape(-1, 3) / K
pin = o.vertex_groups.new(name="pin"); rr = np.hypot(v[:, 0] / 7.4, (v[:, 2] - zc) / 7.4); [pin.add([int(i)], float(np.clip((1.28 - rr[i]) / .22, 0, 1)), "REPLACE") for i in np.where((rr < 1.28) & (v[:, 1] > -20))[0]]
c = o.modifiers.new("Cloth", "CLOTH"); q = c.settings; q.quality = 7; q.mass = .12; q.tension_stiffness = q.compression_stiffness = 14; q.shear_stiffness = 4; q.bending_stiffness = 3.5; q.tension_damping = 8; q.air_damping = 2; q.use_dynamic_mesh = False; q.shrink_min = q.shrink_max = -.006; q.vertex_group_mass = 'pin'; q.pin_stiffness = 2; c.collision_settings.collision_quality = 3; c.collision_settings.distance_min = .010; c.collision_settings.use_self_collision = True; c.collision_settings.self_distance_min = .010
c.point_cache.frame_start = 1; c.point_cache.frame_end = 46; s.use_gravity = True; d = pose.frame()["B"].T @ -pose.UP; s.gravity = tuple(d * 9.8 * .8); print("down in the trunk", d, "verts", len(v)); t = time.time()
for k in range(1, 47):
    s.frame_set(k)
    if k % 9 == 0:
        print(k, f"{time.time() - t:.0f} s", flush=True)
e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); w = np.empty(len(e.vertices) * 3); e.vertices.foreach_get("co", w); w = w.reshape(-1, 3) / K; print("moved", np.abs(w - v).max(), w.min(0), w.max(0)); np.savez(f"{OUT}/shirtsim.npz", v=w.astype(np.float32), f=f.astype(np.int32))
