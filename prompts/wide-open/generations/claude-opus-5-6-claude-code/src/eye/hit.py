"""What does the camera look at? tools/b light eye/hit.py (about 1 GB, nothing is rendered) -- <t> x,y x,y ... (pixels of a 1280 wide picture). Straight rays; the bending at the surface is worked out, the brew's own objects are skipped."""
import sys, os, math
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")]
import bpy, look
from mathutils import Vector
A = sys.argv[sys.argv.index("--") + 1:]; t = float(A[0]); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as E, cup as K
S = E.build("final"); f = round(t * 60); E.animate(S, f, f); sc = bpy.context.scene; sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); cam = sc.camera.evaluated_get(dg); M = cam.matrix_world; F = 640 / math.tan(cam.data.angle_x / 2)
for o in sorted(bpy.data.objects, key=lambda o: o.name):
    if o.type == "MESH" and ("shirt" in o.name or "collar" in o.name or "neck" in o.name or "body" in o.name): print("OBJ", o.name, o.hide_render, [round(v, 3) for v in o.dimensions])
for p in A[1:]:
    x, y = map(float, p.split(",")); d = (M.to_3x3() @ Vector(((x - 640) / F, -(y - 360) / F, -1))).normalized(); o = M.translation.copy(); s = (K.CUP[2] - o.z) / d.z; o = o + d * s; k = 1.33; h = Vector((d.x, d.y, 0)) * k; d = Vector((h.x, h.y, math.sqrt(max(0, 1 - h.length_squared)))); o = o + d * .002; seen = []
    for i in range(6):
        ok, loc, n, idx, ob, _ = sc.ray_cast(dg, o, d)
        if not ok: break
        seen.append((ob.name, tuple(round(v, 3) for v in loc))); o = loc + d * .0005
    print("HIT", p, seen[:4])
