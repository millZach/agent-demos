"""dog blanket: a worn woollen throw, dropped and pushed together by a dog on the ribbed floor of the bed; cloth simulation on the processor -> lib/tw30_blanket.npz"""
import sys; sys.path.insert(0, "/root/collie/work"); import bpy, numpy as np, math, time
from tw30_lib import *
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; n = 111; u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n)); u, v = u.ravel(), v.ravel(); LX, LY = .98, .88; CX, CY = -.195, 1.83
rib = lambda x, per, a, b: sm(np.abs((x / per) % 1 - .5), a, b)
# start: loosely gathered, more on one side, one corner turned in
p = np.stack([u * 3, v * 3, 0 * u], -1); wx = u - .5; wy = v - .5; x = CX + wx * LX * (.86 + .07 * np.sin(4 * v + 1)) + .07 * fbm(p * .6, 3, 2); y = CY + wy * LY * (.90 + .05 * np.sin(4 * u)) + .06 * fbm(p * .6, 4, 2); z = .945 + .040 * fbm(np.stack([u * 2.6 + v * 1.1, v * 1.3 - u * .4, 0 * u], -1), 15, 2) + .030 * np.sin(u * 8 + 6 * v + 4 * fbm(p * .5, 5, 2)) * np.clip(.4 + 1.6 * fbm(p * .5, 9, 2), 0, 1)
a = -.13; X = np.stack([CX + (x - CX) * math.cos(a) - (y - CY) * math.sin(a), CY + (x - CX) * math.sin(a) + (y - CY) * math.cos(a), z], -1)
me = bpy.data.meshes.new("b"); me.from_pydata(np.stack([(u - .5) * LX, (v - .5) * LY, 0 * u], -1).tolist(), [], quads(n, n).tolist()); o = bpy.data.objects.new("b", me); sc.collection.objects.link(o); o.shape_key_add(name="Basis"); k = o.shape_key_add(name="start"); k.data.foreach_set("co", X.ravel()); k.value = 1
def solid(name, v_, f_, fr=22): m = bpy.data.meshes.new(name); m.from_pydata([tuple(map(float, q)) for q in v_], [], [tuple(map(int, q)) for q in f_]); q = bpy.data.objects.new(name, m); sc.collection.objects.link(q); c = q.modifiers.new("c", "COLLISION"); q.collision.thickness_outer = .004; q.collision.cloth_friction = fr; q.collision.damping = .7; return q
gx = np.linspace(-.85, .85, 341); gy = np.linspace(.6, 2.5, 20); GX, GY = np.meshgrid(gx, gy); solid("floor", np.stack([GX.ravel(), GY.ravel(), .8635 + .0085 * rib(GX.ravel(), .125, .15, .24)], -1), quads(341, 20))
for sg in (-1, 1): solid("well%d" % sg, [(sg * .80, .97, .87), (sg * .60, .97, .87), (sg * .62, 1.15, 1.09), (sg * .80, 1.15, 1.09), (sg * .80, 2.03, .87), (sg * .60, 2.03, .87), (sg * .62, 1.85, 1.09), (sg * .80, 1.85, 1.09)], [(0, 1, 2, 3), (1, 5, 6, 2), (5, 4, 7, 6), (3, 2, 6, 7)])
m = o.modifiers.new("cl", "CLOTH"); s = m.settings; s.quality = 6; s.mass = .30; s.tension_stiffness = s.compression_stiffness = 14; s.shear_stiffness = 3; s.bending_stiffness = .35; s.bending_damping = .6; s.air_damping = 1.; c = m.collision_settings; c.use_collision = True; c.collision_quality = 3; c.distance_min = .004; c.use_self_collision = True; c.self_distance_min = .006; c.self_friction = 10; c.friction = 18; m.point_cache.frame_end = 90; t0 = time.time()
for f in range(1, 56):
    sc.frame_set(f)
    if time.time() - t0 > 200: print("late", f); break
dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg).data; q = np.empty(n * n * 3, np.float32); e.vertices.foreach_get("co", q); q = q.reshape(-1, 3); print("SAVED blanket", q.min(0), q.max(0), "height quantiles", np.quantile(q[:, 2] - .872, [.05, .25, .5, .75, .9, .98]).round(3), "%.0f s" % (time.time() - t0)); np.savez_compressed("/root/collie/lib/tw30_blanket.npz", v=q, uv=np.stack([u * LX, v * LY], -1).astype(np.float32), n=n)
