"""Does anything flicker?  py/bin/python tools/flicker.py out/final/room 330 336 [look/lead/flick.jpg]     raw frames (exr) or finished ones (png, jpg)
For every frame between two others: both neighbours are moved onto it along the picture's own motion; what then still differs from both in the same direction is flicker.
Prints the share of pixels that flicker by more than 4 and 10 of 255 and writes a map (bright = bad)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import cv2, numpy as np, finish
d, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); out = sys.argv[4] if len(sys.argv) > 4 else None; cv2.setNumThreads(4)
def get(f):
    for e in ("exr", "png", "jpg"):
        p = f"{d}/{f:04d}.{e}"
        if os.path.exists(p):
            x = finish.read(p)
            if e == "exr":
                x = np.ascontiguousarray(np.maximum(x, 0)); finish.tone().applyRGB(x)
            x = np.clip(x, 0, 1) * 255; k = 1280 / x.shape[1]; return cv2.resize(x, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else x
fr = [get(f) for f in range(a, b + 1)]; g = [cv2.cvtColor(x.astype(np.uint8), cv2.COLOR_RGB2GRAY) for x in fr]; flow = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); worst = None
for i in range(1, len(fr) - 1):
    h, w = g[i].shape; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); W = []
    for j in (i - 1, i + 1):
        fl = flow.calc(g[i], g[j], None); W.append(cv2.remap(fr[j], xx + fl[..., 0], yy + fl[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))
    p, n = fr[i] - W[0], fr[i] - W[1]; f = np.where(np.sign(p) == np.sign(n), np.minimum(np.abs(p), np.abs(n)), 0).max(-1); f = cv2.GaussianBlur(f, (0, 0), 1.5)
    print(f"{a + i}: over 4: {(f > 4).mean() * 100:.2f} %, over 10: {(f > 10).mean() * 100:.2f} %, strongest {f.max():.0f}"); worst = f if worst is None else np.maximum(worst, f)
if out:
    cv2.imwrite(out, np.hstack([fr[len(fr) // 2][..., ::-1], cv2.cvtColor(np.clip(worst * 12, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)]))
