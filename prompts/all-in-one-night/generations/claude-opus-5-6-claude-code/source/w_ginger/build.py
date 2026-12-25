"""gingerbread town, world k = 2: python3 static.py, then nice -n 10 blender -b --factory-startup --python-exit-code 3 -P build.py"""
import sys, glob; sys.path[:0] = ["/root/work/christmas/w_ginger", "/root/work/christmas/common"]
from static import *
from kit import *
from parts import *
from geo import T
import mats
s0 = clean(); W = coll("WORLD"); q = CM @ np.array([0, -.055, .150, 1]); mats.lampat(q[:3], CM[:3, :3] @ np.array([0, -1.0, 0]) / 1.2); MAT = mats.make()
for f in sorted(glob.glob(HERE + "/*.npz")):
    d = np.load(f)
    for k in {q.split("|")[0] for q in d.files}: b = B(k); v_ = d[k + "|V"]; r_ = np.linalg.norm(v_, axis=1); b.V.append((v_ * np.minimum(1, .7846 / np.maximum(r_, 1e-6))[:, None]).astype(np.float32)); b.F.append(d[k + "|F"] + b.n); b.n += len(b.V[-1]); b.E.append(d[k + "|E"]); b.R.append(d[k + "|R"]); b.C.append(d[k + "|C"])
say("read")
exec(open("/root/work/christmas/w_ginger/moving.py").read())
tot = sum(len(o.data.polygons) for o in W.all_objects if o.type == "MESH"); print("BIG", sorted(((sum(len(p.vertices) - 2 for p in o.data.polygons) // 1000, o.name) for o in W.all_objects if o.type == "MESH"), reverse=True)[:14]); say("triangles", tot, "objects", len(W.all_objects))
bpy.ops.wm.save_as_mainfile(filepath="/root/work/christmas/w_ginger/new.blend", compress=False); os.replace("/root/work/christmas/w_ginger/new.blend", "/root/work/christmas/w_ginger/world.blend"); say("saved")
