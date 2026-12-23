"""Faces from our own eyes, close, in the river's light. tools/b light people/faces.py -- out.jpg size spp seat@t[:width of the picture in metres] ...      all on one sheet, 4 in a row
FILL=1.0 brightens the world a little (the real room is lighter than the open test ground at 58 to 63 s)."""
import sys; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen", "/root/work/wideopen/people"]
import bpy, look, eyes, parts, os, math, numpy as np, cast, subprocess; from body import IX
a = look.args(); out, size, spp = a[0], int(a[1]), int(a[2]); J = []
for x in a[3:]:
    s, r = x.split("@"); t, _, w = r.partition(":"); J.append((int(s), float(t), float(w or .34)))
look.empty(); fs = [round(t * 60) for _, t, _ in J]; look.RANGE = (min(fs), max(fs)); river = parts.get("river"); people = parts.get("people"); river.light(None, min(fs), max(fs)); h = people.load("final", seats=tuple(sorted({s for s, _, _ in J} | {int(x) for x in os.environ.get("ALSO", "").split(",") if x})))
bpy.ops.mesh.primitive_plane_add(size=15); m = bpy.data.materials.new("floor"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.17, .10, .06, 1); bpy.context.object.data.materials.append(m)
if os.environ.get("TINT"):                                                    # which part is it? gum blue, tongue green
    for m in bpy.data.materials:
        for k, col in (("people_gum", (.02, .05, .8, 1)), ("people_tongue", (.02, .8, .05, 1))):
            if m.name.startswith(k) and "Principled BSDF" in m.node_tree.nodes: m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = col
look.setup((size, size), spp); c = look.camera(); n = []
for i, ((s, t, w), f) in enumerate(zip(J, fs)):
    people.animate(h, f, f); people.hearts(h, f, f); e = eyes.eye(t); W = cast.world(s, t)[IX["head"]]; p = cast.person(s); q = W[:3, :3] @ (p.hc + np.array([0, .03, -.005])) + W[:3, 3]; d = q - np.array(e["pos"]); D = np.linalg.norm(d); yaw = math.degrees(math.atan2(d[0], d[1])); pit = math.degrees(math.asin(d[2] / D))
    look.aim(c, dict(e, m=eyes.matrix(e["pos"], yaw, pit), hfov=2 * math.degrees(math.atan(w / 2 / D)), focus=D, fstop=8.)); g = f"out/people/face_{i}.jpg"; look.shoot(g, f); n.append((g, f"{s} at {t:g}"))
subprocess.run(["py/bin/python", "-c", "import cv2,sys,numpy as np\no=sys.argv[1]; a=sys.argv[2:]; r=[]\nfor g,x in zip(a[::2],a[1::2]):\n    I=cv2.imread(g); cv2.putText(I,x,(8,24),0,.7,(0,0,0),4); cv2.putText(I,x,(8,24),0,.7,(120,255,255),1); r.append(I)\nr+=[r[0]*0]*(-len(r)%4); cv2.imwrite(o,np.vstack([np.hstack(r[i:i+4]) for i in range(0,len(r),4)]),[1,90])", out] + [y for x in n for y in x], env={k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}); print("FACES", out, flush=True)
