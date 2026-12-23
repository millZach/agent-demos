import os; os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"
import sys; sys.path[:0] = ["src"]
import cv2, numpy as np, finish as F
A, B = (np.clip(F.finish(F.read(f"look/eye/win/{n}.exr"), 55.0, bars=False), 0, 1)[..., ::-1] for n in ("old", "new")); d = np.abs(A - B); print("window: mean difference %.4f" % d.mean(), "largest %.2f" % d.max()); cv2.imwrite("look/eye/win/cmp.jpg", (np.hstack([A, B, np.clip(d * 3, 0, 1)]) * 255).astype(np.uint8))
