"""Clay view of the whole circle from our seat. tools/b light people/circle.py -- in.npz out.jpg t [yaw pitch fov] ..."""
import sys; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/people"]
import bpy, numpy as np, look, eyes, clay
a = look.args(); d = np.load(a[0]); look.empty(); mats = [clay.clay("skin", (.45, .30, .22)), clay.clay("hair", (.05, .04, .035)), clay.clay("shirt", (.60, .56, .48), .8), clay.clay("trousers", (.25, .27, .32), .8), clay.clay("eye", (.05, .03, .02), .1)]
for i in range(8):
    clay.mesh(f"o{i}", d[f"v{i}"], d[f"f{i}"], d[f"k{i}"], mats)
bpy.ops.mesh.primitive_plane_add(size=60); bpy.context.object.data.materials.append(clay.clay("floor", (.25, .2, .15))); clay.light((62, 150), .55); look.setup((1280, 720), 24); c = look.camera(); v = a[2:]
for j in range(0, len(v), 3):
    y, p, f = map(float, v[j:j + 3]); look.aim(c, dict(m=eyes.matrix((0, .045, .82), y, p), hfov=f)); look.shoot(a[1].replace(".jpg", f"_{j // 3}.jpg"))
if "top" in a[1]:
    pass
