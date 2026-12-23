"""The veil alone in front of a finished picture: a few seconds on a card.
  tools/b light worlds2/veiltest.py -- <behind.jpg> <first> <last> <hfov> <out prefix> [every nth frame] [WxH]"""
import sys; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/worlds2"]
import bpy, look, parts
import math
from kit import G, mesh
import numpy as np
a = look.args(); behind, first, last, fov, out = a[0], int(a[1]), int(a[2]), float(a[3]), a[4]; nth = int(a[5]) if len(a) > 5 else 4; res = tuple(map(int, a[6].split("x"))) if len(a) > 6 else (640, 360)
look.empty(); cam = look.camera(); look.aim(cam, dict(m=np.eye(4), hfov=fov)); w = math.tan(math.radians(fov / 2)) * 5; h = w * 9 / 16; m = bpy.data.materials.new("p"); m.node_tree.nodes.clear(); g = G(m.node_tree); im = bpy.data.images.load("/root/work/wideopen/" + behind); t = g.n("ShaderNodeTexImage", {"Vector": g.uv()}); t.n.image = im; g.n("ShaderNodeOutputMaterial", {"Surface": g.glow(t[0], .8)})
o = mesh("p", np.array([(-w, -h, -5), (w, -h, -5), (w, h, -5), (-w, h, -5)], float), np.array([[0, 1, 2, 3]]), m, np.array([(0, 0), (1, 0), (1, 1), (0, 1)], float)); bpy.context.scene.collection.objects.link(o) if not o.users_collection else None
s = look.setup(res, 16, blur=True); parts.get("worlds2").veil(cam, first=float(first), last=float(last))
for f in range(first - 1, last + 2, nth):
    look.shoot(f"{out}{f}.jpg", f)
print(f"VEIL done, memory {look.memory():.1f} GB")
