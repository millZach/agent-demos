"""Heads with skin, hair and eyes in the room's evening light, as large as wanted.
tools/b light people/portrait.py -- out.jpg seat,seat t px yaw[,yaw] [muscle=value ...] [/ muscle=value ...]      after each / the next picture of the row"""
import sys, math; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import bpy, mathutils, os, numpy as np, look, parts; sys.path.insert(0, "/root/work/wideopen/people"); import mats, clay
a = look.args(); ks = [int(x) for x in a[1].split(",")]; t = float(a[2]); px = int(a[3]); yaw = [float(x) for x in a[4].split(",")] if len(a) > 4 else [0]; sets = [dict((q.split("=")[0], float(q.split("=")[1])) for q in s.split()) for s in " ".join(a[5:]).split("/")]; look.empty(); f = round(t * 60); look.RANGE = (f, f); parts.get("river").light(None, f, f); C = bpy.context.scene.collection; jobs = [(k, y, e) for k in ks for e in sets for y in yaw]
for i, (k, yw, ex) in enumerate(jobs):
    if 'act' in ex:
        import cast; ex = cast.face(k, ex['act'])
    d = np.load(f"/root/work/wideopen/people/cache/fullhead{k}.npz"); names = [str(x) for x in d["keys"]]; go = lambda V, K: V + sum(np.asarray(K[names.index(n)]) * v for n, v in ex.items() if n in names); V = go(d["v"], d["k"]); Te = d["tv"] + d["dt"] * ex.get("jaw", 0)
    R = mathutils.Matrix.Rotation(math.pi + math.radians(-yw), 4, "Z"); R.translation = (i * .32, 3.7, .75); O = []; import cast as ct; m = mats.face(f"face{k}_{i}", k); ln = ct.lines({**dict(smile_r=0, smile_l=0, squint=0, brow_r=0), **ex}); m.node_tree.nodes["smile_lines"].outputs[0].default_value = ln[0]; m.node_tree.nodes["brow_lines"].outputs[0].default_value = ln[1]
    O.append(mats.mesh("h", V, d["f"], dict(rest=d["rest"]), [m], uv=d["uv"])); O += [mats.mesh("e", d["ev"][j], d["ef"], dict(ang=d["ea"], rest=d["ev"][j]), [mats.eye(f"eye{k}", mats.IRIS[k])]) for j in (0, 1)]; O.append(mats.mesh("t", Te, d["tf"], None, [mats.plain("tooth", (.34, .27, .185) if k in (5, 7, 9) else (.43, .375, .30), .30, .25, .35), mats.plain("gum", (.36, .10, .085), .3, .3, .4), mats.plain("tongue", (.36, .11, .10), .35, .3, .3)], d["tk"][d["tf"][:, 0]]))
    for n in ("brows", "lashes", "beard"):
        if f"b_{n}_v" in d.files:
            O.append(mats.mesh(n, go(d[f"b_{n}_v"], d[f"b_{n}_k"]), d[f"b_{n}_f"], dict(own=d[f"b_{n}_o"]), [mats.tubehair(f"{n}{k}", mats.BROW[k] if n != "lashes" else ((.008, .005, .004), (.02, .012, .008)))]))
    q = f"/root/work/wideopen/people/cache/hair{k}.npz"
    if os.path.exists(q) and not os.environ.get("BALD"):
        H = np.load(q); hm = mats.hairmat(f"hair{k}", **mats.HAIR[k])
        for j in range(sum(q.startswith("s") for q in H.files)):
            if str(H[f"n{j}"]) not in ("brows", "beard", "moustache"):
                O.append(mats.curves("c", H[f"s{j}"], H[f"r{j}"], H[f"c{j}"], hm))
    for o in O:
        C.objects.link(o); o.matrix_world = R
bpy.ops.mesh.primitive_plane_add(size=15); bpy.context.object.data.materials.append(clay.clay("floor", (.17, .10, .06))); n = len(jobs); look.setup((int(px * n * .32 / .36), px), 64); c = look.camera(); clay.cam_at(c, ((n - 1) * .16, .05, .82), ((n - 1) * .16, 3.7, .745), 2 * math.degrees(math.atan(.16 * n / 3.65))); look.shoot(a[0], f)
