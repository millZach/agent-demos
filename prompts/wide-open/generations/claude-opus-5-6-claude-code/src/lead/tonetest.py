"""Same light, two ways: Blender's own picture against finish.py's tone curve."""
import sys; sys.path.insert(0, "/root/work/wideopen/src")
import finish, cv2, numpy as np
a = cv2.imread("/root/work/wideopen/out/tone/room/0330.png")[..., ::-1].astype(np.float32); x = finish.read("/root/work/wideopen/out/tone/room/0330.exr"); y = np.ascontiguousarray(np.maximum(x, 0)); finish.tone().applyRGB(y); y = np.clip(y, 0, 1) * 255
d = np.abs(a - y); m = x.max(-1) > 0; print("sizes", a.shape, y.shape, "mean difference", d[m].mean().round(3), "99.9 %", np.percentile(d[m], 99.9).round(2), "of 255; brightest light", x.max().round(1))
