"""tools/b light time/test_beasts.py -- name        the animals, the feather leaf and the wing blossom, one by one, in the light of the vine"""
import sys, math
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/time"]
import look, tm_sky, tm_beasts, tm_us, eyes, numpy as np
from tm_nodes import *
tag = look.args()[0]; look.empty(); tm_sky.world(); L = tm_sky.lights(); st = col("store", hidden=True); A = tm_beasts.animals(st); lm, fm = tm_beasts.featherleaf_mat(), tm_beasts.wingflower_mat(); n = 0
def show(o, p, sc, yaw=0):
    q = o.copy(); bpy.context.scene.collection.objects.link(q); q.location = p; q.scale = (sc,) * 3; q.rotation_euler = (0, 0, math.radians(yaw)); q["wave"] = 0.0; q["rnd"] = .3; return q
for i in range(4):
    show(A["jaguar"][i * 3], (i * 2.6, 0, 0), 1.0, 90); show(A["macaw"][i * 3], (i * 2.6, 0, 2.2), 1.5, 90 if i % 2 else 150); show(A["whale"][i * 3], (i * 2.6, 0, 4.6), .23, 90 if i % 2 else 140)
show(tm_beasts.featherleaf(lm, 0) and obj("l", bpy.data.meshes["time_featherleaf0"], st), (10.6, 0, 1.0), 2.2, 0).rotation_euler = (1.2, 0, 0); show(obj("f", tm_beasts.wingflower(fm, 0), st), (10.8, 0, 4.2), 1.3).rotation_euler = (1.1, 0, 0)
tm_sky.animate(L, 2450, 2450); s = look.setup((1920, 1080), 40); s.frame_set(2450); cam = look.camera()
def view(p, to, fov, nm):
    e = np.array(to, float) - p; look.aim(cam, dict(m=eyes.matrix(np.array(p, float), math.degrees(math.atan2(e[0], e[1])), math.degrees(math.atan2(e[2], math.hypot(e[0], e[1])))), hfov=fov, focus=None)); look.shoot(f"look/time/{tag}_{nm}.jpg")
view((5.2, -9, 2.6), (5.2, 0, 2.6), 74, "all"); view((1.4, -3.6, 1.0), (1.4, 0, .7), 60, "jaguar")
