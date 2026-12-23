import sys, math; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/worlds"]
import bpy, look, clock, wkit, flower, numpy as np
from mathutils import Matrix, Vector
A = look.args(); times = [float(x) for x in A[0].split(",")]; res = tuple(int(x) for x in (A[1] if len(A) > 1 else "960x540").split("x")); spp = int(A[2]) if len(A) > 2 else 32; tag = A[3] if len(A) > 3 else "fl"
look.empty(); bpy.context.scene.world = bpy.data.worlds.new("w"); bpy.context.scene.world.color = (0, 0, 0)
rng = np.random.default_rng(1)
for n, (c1, c2, az) in {1: ((.05, .55, .75), (.85, .95, 1), 40), 2: ((.95, .45, .40), (1, .85, .7), -60), 3: ((.10, .06, .35), (.35, .25, .75), 20)}.items():
    col = wkit.collection(f"w{n}"); wkit.sky(n, col, [(-1, c1), (-.02, c2), (.05, c2), (1, c1)], 1.0); wkit.sun(n, col, az, 35)
    bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 0, -2)); o = bpy.context.object; bpy.context.scene.collection.objects.unlink(o); col.objects.link(o); o.data.materials.append(wkit.surface("g", c1)[0])
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=.6, depth=3); q = bpy.context.object; me = q.data; bpy.data.objects.remove(q); me.materials.append(wkit.surface("c", c2)[0])
    for k in range(80):
        o = bpy.data.objects.new("c", me); col.objects.link(o); o.location = (rng.uniform(-25, 25), rng.uniform(4, 70), -.5); o.scale = [rng.uniform(.6, 2)] * 3
    wkit.put(n, col)
S = flower.build(); fr = [round(t * 60) for t in times]; flower.animate(S, min(fr), max(fr))
rt = 43.5
for p in S.petals:
    c = flower.centre(p, max(rt, 42.04 + (p["ring"] - 3) / 3.55 + .6)); eye = Vector((0, -2.6, 0)); a = (c - eye).normalized(); n = 1 + (p["ring"] + p["i"] % 2) % 3; rad = Vector((c.x, 0, c.z)).normalized()
    yaw = math.degrees(math.atan2(a.x, a.y)); pit = math.degrees(math.asin(a.z)); V = wkit.at(n, wkit.pose((rng.uniform(-10, 10), 0, rng.uniform(-.5, 1.5)), rng.uniform(-20, 20)))
    X = wkit.jump(wkit.pose(c, yaw, pit, math.degrees(math.atan2(rad.x, rad.z)) * .5), V); wkit.aim_window(p["ob"], X, c, eye, k=3.2); 
s = look.setup(res, spp); cam = look.camera(); cam.data.lens = 18 / math.tan(math.radians(76) / 2); 
for t, f in zip(times, fr):
    d = 1.45 + 1.15 * clock.smooth(42.0, 42.9, t); m = wkit.pose((0, -d, 0)) @ Matrix.Rotation(math.pi / 2, 4, "X"); cam.location = m.to_translation(); cam.rotation_quaternion = m.to_quaternion(); look.shoot(f"look/worlds/{tag}/{t:.2f}.jpg", f)
