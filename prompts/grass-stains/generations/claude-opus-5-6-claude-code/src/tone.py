"""Colour and brightness of the grass in front of the robot, drawn (linear) and as the phone shows it.  python src/tone.py <exr folder> <png folder> <from> <to> <step>"""
import os, sys; os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"
import cv2, numpy as np, OpenEXR
e, p, a, b, s = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6])
for f in range(a, b, s):
    ch = OpenEXR.File(f"{e}/{f:04d}.exr").channels(); x = np.asarray(next(iter(ch.values())).pixels, float)[..., :3] if len(ch) == 1 else np.stack([np.asarray(ch[k].pixels, float) for k in "RGB"], -1)
    y = cv2.imread(f"{p}/{f:04d}.png")[..., ::-1].astype(float); H, W = x.shape[:2]; h, w = y.shape[:2]; r = lambda i, H, W: i[int(.72 * H):int(.95 * H), int(.42 * W):int(.62 * W)].mean((0, 1)); q, z = r(x, H, W), r(y, h, w)
    print(f"{f} linear {q.round(3)}  r/g {q[0] / q[1]:.2f}   shown {z.round(0)}  whole linear {x.mean():.3f} shown {y.mean():.0f}")
