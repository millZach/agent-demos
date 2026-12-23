"""tools/b light folk/silk.py -- [tag] [1920x860]     ourselves at four ages the way `time` calls them, dark space, a ribbon through every hand (from folk.hands): proves names, kinds, beats and hand places -> look/folk/<tag>_0.jpg, _1.jpg"""
import sys, math; sys.path[:0] = ["/root/work/wideopen/src"]
import bpy, numpy as np, look, parts
A = sys.argv[sys.argv.index("--") + 1:]; tag = A[0] if A else "silk"; res = tuple(int(x) for x in (A[1] if len(A) > 1 else "1920x860").split("x")); look.empty(); w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.060, .035, .16, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.0; folk = parts.get("folk"); col = bpy.data.collections.new("c"); bpy.context.scene.collection.children.link(col); s = look.setup(res, 64, blur=True); cam = look.camera(); cam.rotation_mode = "XYZ"; cam.location = (0, 8, 1.25); cam.rotation_euler = (math.pi / 2, 0, math.pi); cam.data.lens = 36 / 7.0 * 8
for nm, at, to, e, c, sz in (("key", (4, 7, 5), (0, 0, 1), 900, (1, .80, .60), 2.5), ("rim", (-5, -5, 4), (0, 0, 1), 1500, (1, .55, .35), 3), ("fill", (-5, 6, 1), (0, 0, 1), 260, (.55, .65, 1), 4)):
    L = bpy.data.lights.new(nm, "AREA"); L.energy = e; L.color = c; L.size = sz; l = bpy.data.objects.new(nm, L); l.location = at; d = np.array(to, float) - at; l.rotation_euler = (math.acos(-d[2] / np.linalg.norm(d)), 0, math.atan2(d[1], d[0]) - math.pi / 2); bpy.context.scene.collection.objects.link(l)
m = bpy.data.materials.new("silk"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs[0].default_value = (1, .50, .16, 1); b.inputs["Emission Color"].default_value = (1, .45, .15, 1); b.inputs["Emission Strength"].default_value = .5
for j, f in enumerate((100, 152)):
    for o in list(col.objects):
        bpy.data.objects.remove(o)
    pts = []
    for i, (nm, kind, z, ph) in enumerate((("time_us6", "jump", .40, .0), ("time_us14", "wave", .12, .1), ("time_us30", "jump", .25, .45), ("time_us75", "open", .0, .3))):
        o = folk.person(nm, col, kind=kind, size=dict(us6=.70, us14=.96, us30=1., us75=.98)[nm[5:]]); o.location = (2.75 - i * 1.85 + (.25 if i == 0 else 0), 0, z); o.rotation_euler = (0, 0, math.radians((12, -8, 8, -12)[i])); fr = np.arange(f - 2, f + 3); folk.person_keys(o, fr, fr / 60, ph, 4); bpy.context.view_layer.update(); M = np.array(o.matrix_world); H = folk.hands(o, [f / 60], ph, 4)[0] @ M[:3, :3].T + M[:3, 3]; pts += [H[2], H[0], H[1], H[3]]; print(nm, kind, len(o.data.vertices), "palms", H[:2].round(2).tolist())
    P = np.array(pts)                                         # from the finger tips of one to those of the next
    for a, b_ in ((P[3], P[4]), (P[7], P[8]), (P[11], P[12])) :
        for q in range(9):
            t = np.linspace(0, 1, 40)[:, None]; sag = np.sin(np.pi * t) * (.10 + .06 * q) * np.array([0, .15 * math.sin(q), -1]) + .05 * np.sin(t * 9 + q) * np.sin(np.pi * t) * np.array([0, 1, .4]); X = a * (1 - t) + b_ * t + sag; c = bpy.data.curves.new("r", "CURVE"); c.dimensions = "3D"; sp = c.splines.new("POLY"); sp.points.add(39); sp.points.foreach_set("co", np.c_[X, np.ones(40)].astype(np.float32).ravel()); c.bevel_depth = .003; c.materials.append(m); bpy.context.scene.collection.objects.link(bpy.data.objects.new(f"rib{j}{q}", c))
    look.shoot(f"look/folk/{tag}_{j}.jpg", f)
    for o in [x for x in bpy.data.objects if x.name.startswith("rib")]:
        bpy.data.objects.remove(o)
