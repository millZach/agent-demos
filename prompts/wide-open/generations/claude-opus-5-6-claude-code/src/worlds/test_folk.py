import sys, math; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/worlds"]
import bpy, look, wkit, folk, fawn, numpy as np, time
look.empty(); c = bpy.context.scene.collection; w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.color = (.5, .6, .8); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.55, .7, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .8
l = bpy.data.lights.new("s", "SUN"); l.energy = 4.5; l.angle = .01; o = bpy.data.objects.new("s", l); c.objects.link(o); o.rotation_euler = (.9, 0, 2.6); bpy.ops.mesh.primitive_plane_add(size=60); bpy.context.object.data.materials.append(wkit.surface("g", (.7, .5, .4))[0])
t0 = time.time(); P = []
for i, (k, tone, cl) in enumerate((("jump", (.36, .19, .11), ((.95, .42, .10), (1, .85, .6))), ("wave", (.60, .36, .24), ((.05, .45, .45), (.95, .9, .8))), ("hug", (.12, .058, .034), ((.85, .10, .28), (1, .75, .2))), ("jump", (.48, .28, .18), ((.92, .90, .84), (.9, .3, .3))))):
    p = folk.person(f"p{i}", c, i, tone, cloth=cl, kind=k, size=1 if i < 3 else .72, curly=(1, .2, 1.4, .6)[i], skirt=(1, .3, 1, .1)[i]); p.location = (i * 1.3 - 2, 0, 0); P.append(p)
print("built", time.time() - t0, len(P[0].data.vertices)); s = look.setup((1280, 720), 48); cam = look.camera(); cam.location = (0, 5.2, 1.5); cam.rotation_quaternion = (0, 0, .707, .707); cam.data.lens = 30
for f in (13,):
    for i, p in enumerate(P):
        folk.person_keys(p, np.arange(f - 1, f + 2), np.arange(f - 1, f + 2) / 60, i * .2)
    look.shoot(f"look/worlds/folk/{f}.jpg", f)
cam.location = (-1.95, 1.7, 1.55); cam.data.lens = 40; look.shoot("look/worlds/folk/near.jpg", 13)
for i in range(2):
    a = fawn.fawn(f"fw{i}", c, i, size=1.1); a.location = (20 + 1.5 * i, 0, 0); a.rotation_euler = (0, 0, .5 - i * 1.4); folk.person_keys(a, np.arange(12, 15), np.arange(12, 15) / 60, i * .4)
cam.location = (20.6, 3.6, 1.0); cam.data.lens = 34; look.shoot("look/worlds/folk/fawn.jpg", 13)
