"""tools/b light folk/shot.py -- <tag> key=value ...     pictures of the people in plain daylight, through api.py, the way a world calls it
who=ama_jump,yara_jump  ph=0,.2,.5  yaw=0,30  res=960x540 spp=48 sun=40,45 zoom=1 (2 = nearer) at=1.0 (height looked at) blur=0"""
import sys, math, time; sys.path[:0] = ["/root/work/wideopen/src"]
import bpy, numpy as np, look, clock, parts
A = sys.argv[sys.argv.index("--") + 1:]; tag = A[0]; K = dict(who="ama_jump", ph="0,.25", yaw="0", res="960x540", spp="48", sun="40,42", zoom="1", at="1.05", blur="0", gap="1.35", lead="0"); K.update(a.split("=") for a in A[1:]); f_ = lambda s: [float(x) for x in s.split(",")]
look.empty(); w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.42, .58, .78, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .75; t0 = time.time(); folk = parts.get("folk"); api = folk._m if hasattr(folk, "_m") else folk; col = bpy.data.collections.new("people"); bpy.context.scene.collection.children.link(col); P = []; who = K["who"].split(","); phs = f_(K["ph"]); yaws = f_(K["yaw"])
for i, k in enumerate(who):
    api.CAST[f"x{i}"] = k; kind = k.split("_")[1]; o = folk.person(f"x{i}" + ("_" + k.split("_")[0] if k.startswith("us") else ""), col, i, (.4, .2, .1), kind=kind, size={"mila": .8, "beni": .68, "us6": .7, "us14": .96}.get(k.split("_")[0], 1.)); o.location = ((i - (len(who) - 1) / 2) * float(K["gap"]), 0, 0); o.rotation_euler = (0, 0, math.radians(yaws[i % len(yaws)])); P.append(o)
print("LOADED %.1f s" % (time.time() - t0), sum(len(o.data.vertices) for o in P), "points")
m = bpy.data.meshes.new("floor"); m.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)]); g = bpy.data.objects.new("floor", m); mt = bpy.data.materials.new("floor"); mt.use_nodes = True; mt.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (.30, .34, .20, 1); m.materials.append(mt); bpy.context.scene.collection.objects.link(g)
az, el = f_(K["sun"]); L = bpy.data.lights.new("sun", "SUN"); L.energy = 4.2; L.angle = .012; L.color = (1, .93, .82); l = bpy.data.objects.new("sun", L); l.rotation_euler = (math.radians(90 - el), 0, math.radians(180 - az)); bpy.context.scene.collection.objects.link(l)
res = tuple(int(x) for x in K["res"].split("x")); s = look.setup(res, int(K["spp"]), blur=K["blur"] == "1"); cam = look.camera(); d = 6.5; cam.location = (0, d, float(K["at"])); cam.rotation_mode = "XYZ"; cam.rotation_euler = (math.radians(90), 0, math.radians(180)); cam.data.lens = 36 / (max(2.6 * res[0] / res[1], len(who) * float(K["gap"])) / float(K["zoom"])) * d
for j, p in enumerate(phs):
    fr = 100 + 10 * j
    for i, o in enumerate(P):
        T = np.arange(fr - 1, fr + 2) / 60; folk.person_keys(o, np.arange(fr - 1, fr + 2), T, p + i * float(K["lead"]) - fr / 60 / (2 * clock.BEAT))
    t = time.time(); look.shoot(f"look/folk/{tag}_{j}.jpg", fr); print("PICTURE %.1f s" % (time.time() - t))
look.memory() if hasattr(look, "memory") else None
