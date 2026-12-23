"""Do neighbouring pictures at 60 a second move in even steps, and does anything flicker between them?
  python take/even.py out/t60/F/png out/t60/B/png ...
Step: how far the points of the picture go from one picture to the next, in points of 1920 (middle, and the fast part). Uneven: how much that differs from the step before, for the same point.
Rest: what is left of the difference in brightness after the second picture is moved back by its step, in steps of 255 (grain, flicker, things that pop); still: the same only where nothing moves."""
import pathlib, sys
import cv2, numpy as np
for d in sys.argv[1:]:
    fs = sorted(q for q in pathlib.Path(d).glob("[0-9]*.png") if q.stem.isdigit()); I = [cv2.cvtColor(cv2.imread(str(q)), cv2.COLOR_BGR2GRAY) for q in fs]
    if len(I) < 3: print(d, "only", len(I), "pictures"); continue
    h, w = I[0].shape; k = 1920 / w; D = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); C = [cv2.createCLAHE(4, (8, 8)).apply(q) for q in I]; F = [D.calc(a, b, None) for a, b in zip(C, C[1:])]; y, x = np.mgrid[0:h, 0:w].astype("f4"); print(f"{d}: pictures {fs[0].stem} to {fs[-1].stem}, {w} wide, brightness " + " ".join(f"{q.mean():.2f}" for q in I))
    for n, f in enumerate(F):
        v = np.hypot(f[..., 0], f[..., 1]) * k; back = cv2.remap(I[n + 1], x + f[..., 0], y + f[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype("f4"); r = np.abs(cv2.GaussianBlur(back - I[n], (0, 0), 1.2)); s = f"   {fs[n].stem} -> {fs[n + 1].stem}: step {np.median(v):.1f}, fast part {np.percentile(v, 95):.1f}; rest middle {np.median(r):.2f}, 99 % under {np.percentile(r, 99):.1f}"
        if (v < 1).mean() > .02: s += f"; still places ({(v < 1).mean() * 100:.0f} %) 99 % under {np.percentile(r[v < 1], 99):.1f}"
        if n:
            g = cv2.remap(f, x + F[n - 1][..., 0], y + F[n - 1][..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); u = cv2.GaussianBlur(np.hypot(*np.moveaxis(g - F[n - 1], 2, 0)) * k, (0, 0), 6 * w / 960); s += f"; uneven middle {np.median(u):.2f}, 95 % under {np.percentile(u, 95):.1f}"
        print(s)
